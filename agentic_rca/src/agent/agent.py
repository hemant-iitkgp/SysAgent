# agentic_rca/src/agent/agent.py

from langchain_openai import ChatOpenAI
from langchain.agents import AgentExecutor
from langchain.agents.format_scratchpad import format_log_to_str
from langchain.agents.output_parsers import ReActSingleInputOutputParser
from langchain_core.tools import StructuredTool
from langchain_core.agents import AgentAction, AgentFinish
from typing import Dict, Optional, List, Union
import traceback
import json
import re

from .prompts import REACT_PROMPT
from .tools import (
    query_metrics, search_logs, query_traces, query_syscalls,
    QueryMetricsInput, SearchLogsInput, QueryTracesInput, QuerySyscallsInput
)

class CustomReActParser(ReActSingleInputOutputParser):
    """Custom parser that properly extracts JSON from Action Input."""
    
    def parse(self, text: str) -> Union[AgentAction, AgentFinish]:
        print(f"\n[PARSER DEBUG] Parsing text:\n{text}\n")
        
        # Check if this is a final answer
        if "Final Answer:" in text:
            return AgentFinish(
                return_values={"output": text.split("Final Answer:")[-1].strip()},
                log=text,
            )
        
        # Extract Action
        action_match = re.search(r"Action:\s*(.*?)(?:\n|$)", text, re.DOTALL)
        if not action_match:
            raise ValueError(f"Could not parse action from: {text}")
        action = action_match.group(1).strip()
        
        # Extract Action Input - handle both same-line and next-line JSON
        action_input_match = re.search(
            r"Action Input:\s*(\{.*?\})", 
            text, 
            re.DOTALL
        )
        
        if not action_input_match:
            raise ValueError(f"Could not parse action input from: {text}")
        
        action_input_str = action_input_match.group(1).strip()
        
        # Parse the JSON string into a dict
        try:
            action_input = json.loads(action_input_str)
        except json.JSONDecodeError as e:
            raise ValueError(f"Could not parse JSON from action input: {action_input_str}. Error: {e}")
        
        agent_action = AgentAction(tool=action, tool_input=action_input, log=text)
        print(f"[PARSER DEBUG] Returning AgentAction: tool={action}, tool_input={action_input}\n")
        
        return agent_action

class Agent:
    def __init__(self, datasets: dict):
        # Configure LLM to stop after Action Input
        self.llm = ChatOpenAI(
            model="gpt-4-turbo-preview", 
            temperature=0.0,
            model_kwargs={
                "stop": ["\nObservation:", "Observation:"]
            }
        )
        self.datasets = datasets

        # Create wrapped versions of the functions that have datasets pre-bound
        def query_metrics_wrapper(
            service_name: str,
            start_time: str,
            end_time: str,
            metrics: Optional[List[str]] = None
        ) -> str:
            # """
            # Queries metrics data for a specific service within a time window.
            # Use this to get high-level statistics like 'error_rate' or 'latency_ms'.
            # """
            # """
            # Queries metrics data for a specific service within a time window.
            # Use this to get high-level statistics like 'error_rate', 'latency_ms', 
            # 'cpu_percent' (CPU usage), 'memory_mb' (memory usage), and 'request_rate'.
            
            # **IMPORTANT:** This is the ONLY tool that provides CPU and memory usage data.
            # For CPU investigation, use metrics: ["cpu_percent"]
            # For memory investigation, use metrics: ["memory_mb"]
            # """
            """
            Queries metrics data for a specific service within a time window.
            Use this to get high-level statistics like 'error_rate', 'latency_ms', 
            'cpu_percent' (CPU usage), 'memory_mb' (memory usage), and 'request_rate'.
    
            **IMPORTANT:** This is the ONLY tool that provides CPU and memory usage data.
            For CPU investigation, use metrics: ["cpu_percent"]
            For memory investigation, use metrics: ["memory_mb"]
    
            **DEPENDENCY INVESTIGATION:**
            When a service shows errors but no clear internal cause (no logs/traces),
            use this tool to check its dependencies (cache_0, database_X).
            Pattern to look for: LOW error rate + LOW latency in dependency = possible STALE DATA.
            """

            print(f"\n[WRAPPER CALLED] query_metrics_wrapper with args: service_name={service_name}, start_time={start_time}, end_time={end_time}, metrics={metrics}\n")
            result = query_metrics(datasets, service_name, start_time, end_time, metrics)
            print(f"\n[TOOL OUTPUT - query_metrics]:\n{result}\n")
            return result

        def search_logs_wrapper(
            service_name: str,
            start_time: str,
            end_time: str,
            level: Optional[str] = None,
            keyword: Optional[str] = None
        ) -> str:
            """
            Searches log data for a specific service within a time window, with optional filters.
            Use this to find specific error messages or keywords.
            
            Parameters:
            - service_name: The service to search logs for
            - start_time: Start of time window (format: 'YYYY-MM-DD HH:MM:SS')
            - end_time: End of time window (format: 'YYYY-MM-DD HH:MM:SS')
            - level: Optional log level filter (use 'ERROR', 'WARN', or 'INFO')
            - keyword: Optional keyword to search in log messages
            """
            print(f"\n[WRAPPER CALLED] search_logs_wrapper with args: service_name={service_name}, start_time={start_time}, end_time={end_time}, level={level}, keyword={keyword}\n")
            result = search_logs(datasets, service_name, start_time, end_time, level, keyword)
            print(f"\n[TOOL OUTPUT - search_logs]:\n{result}\n")
            return result

        def query_traces_wrapper(
            service_name: str,
            start_time: str,
            end_time: str,
            has_error: Optional[bool] = None
        ) -> str:
            """
            Retrieves full request traces that passed through a specific service.
            Use this to understand request flow and see which downstream service call failed.
            
            Parameters:
            - service_name: The service to get traces for
            - start_time: Start of time window (format: 'YYYY-MM-DD HH:MM:SS')
            - end_time: End of time window (format: 'YYYY-MM-DD HH:MM:SS')
            - has_error: Optional boolean - IMPORTANT: use "has_error": true (not "error") to get only failed traces, false for successful traces, or omit for all traces
            
            Example for error traces: {"service_name": "backend_0", "start_time": "...", "end_time": "...", "has_error": true}
            """
            print(f"\n[WRAPPER CALLED] query_traces_wrapper with args: service_name={service_name}, start_time={start_time}, end_time={end_time}, has_error={has_error}\n")
            result = query_traces(datasets, service_name, start_time, end_time, has_error)
            print(f"\n[TOOL OUTPUT - query_traces]:\n{result}\n")
            return result

        def query_syscalls_wrapper(
            service_name: str,
            start_time: str,
            end_time: str
        ) -> str:
            # """
            # Queries low-level system call (syscall) data for a service.
            # Use this for deep investigation if metrics/logs/traces are not enough.
            # """
            # """
            # Queries low-level system call (syscall) data for a service.
            # Use this for deep investigation of system-level operations like file I/O,
            # network activity, and system call errors.
            # **NOTE:** This does NOT provide CPU or memory usage. 
            # For CPU/memory metrics, use query_metrics instead.
            # """
            """
            Queries low-level system call (syscall) data for a service.
            Use this for deep investigation of system-level operations.
    
            **INTERPRETING SYSCALL RESULTS:**
    
            HIGH anomaly count (>50% entries) + HIGH error rate (>0.07):
            - With high I/O errors → Disk I/O saturation OR data corruption
            - With normal I/O → Thread pool exhaustion OR deadlock
            - Check: Are MULTIPLE services affected?
              YES → Disk I/O saturation (shared disk)
              NO → Thread pool exhaustion OR data corruption
    
            **IMPORTANT:** Use the FAULT PATTERN RECOGNITION guide to translate
            syscall findings into specific fault types!
            """

            print(f"\n[WRAPPER CALLED] query_syscalls_wrapper with args: service_name={service_name}, start_time={start_time}, end_time={end_time}\n")
            result = query_syscalls(datasets, service_name, start_time, end_time)
            print(f"\n[TOOL OUTPUT - query_syscalls]:\n{result}\n")
            return result

        # Create StructuredTool instances using from_function
        self.tools = [
            StructuredTool.from_function(
                func=query_metrics_wrapper,
                name="query_metrics",
                description=query_metrics_wrapper.__doc__,
                args_schema=QueryMetricsInput,
                return_direct=False
            ),
            StructuredTool.from_function(
                func=search_logs_wrapper,
                name="search_logs",
                description=search_logs_wrapper.__doc__,
                args_schema=SearchLogsInput,
                return_direct=False
            ),
            StructuredTool.from_function(
                func=query_traces_wrapper,
                name="query_traces",
                description=query_traces_wrapper.__doc__,
                args_schema=QueryTracesInput,
                return_direct=False
            ),
            StructuredTool.from_function(
                func=query_syscalls_wrapper,
                name="query_syscalls",
                description=query_syscalls_wrapper.__doc__,
                args_schema=QuerySyscallsInput,
                return_direct=False
            )
        ]
        
        print(f"\n[INIT] Created {len(self.tools)} tools: {[t.name for t in self.tools]}\n")
        
        # Create custom output parser
        output_parser = CustomReActParser()
        
        # Build the agent manually with custom parser
        # Format tools for the prompt
        tool_strings = "\n".join([
            f"{tool.name}: {tool.description}" for tool in self.tools
        ])
        tool_names = ", ".join([tool.name for tool in self.tools])
        
        # Create the prompt with tool info
        prompt = REACT_PROMPT.partial(
            tools=tool_strings,
            tool_names=tool_names
        )
        
        # Create the agent chain manually
        agent = (
            {
                "input": lambda x: x["input"],
                "agent_scratchpad": lambda x: format_log_to_str(x.get("intermediate_steps", [])),
            }
            | prompt
            | self.llm
            | output_parser
        )

        self.executor = AgentExecutor(
            agent=agent,
            tools=self.tools,
            verbose=True,
            handle_parsing_errors=True,
            max_iterations=10,
            return_intermediate_steps=True
        )

    def run(self, user_query: str):
        """
        Runs the agent executor for a given user query.
        """
        print(f"\n--- New Query --- \nUser: {user_query}")
        
        try:
            response = self.executor.invoke({"input": user_query})
            final_answer = response.get("output", "No output found.")
            print(f"\n--- Investigation Complete --- \nFinal Answer: {final_answer}")
            return final_answer
        except Exception as e:
            error_details = traceback.format_exc()
            print(f"An error occurred while running the agent: {e}")
            print(f"\nFull traceback:\n{error_details}")
            return f"Error: {e}"