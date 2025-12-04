import pandas as pd
from typing import List

# We will use LangChain's 'tool' decorator to give our functions
# clear descriptions that the AI can understand.
# from langchain.tools import tool
# from langchain_core.tools import tool
from langchain_core.tools import tool
# Import the data reading functions you've already built
from src.data_tools import log_reader, metrics_reader, syscall_reader, trace_reader

class Toolbelt:
    """
    A class that holds the data and provides the agent with its tools.
    This is important because it ensures our large data files are loaded into memory
    only ONCE at the start, making the tools fast and efficient.
    """
    def __init__(self, datasets: dict):
        """Initializes the Toolbelt with the pre-loaded dataframes."""
        print(f"--- Toolbelt OBJECT IS BEING INITIALIZED FROM THIS FILE: {__file__} ---")
        self.metrics_df = datasets.get('metrics')
        self.logs_df = datasets.get('logs')
        self.traces_df = datasets.get('traces')
        self.syscalls_df = datasets.get('syscalls')
        print("--- Toolbelt Initialized. Ready to serve tools. ---")

    @tool
    def query_metrics(self, service_name: str, start_time: str, end_time: str, metrics_to_query: List[str]) -> str:
        """
        Queries high-level performance metrics for a specific service in a time range.
        Use this first to get a general health overview and spot anomalies like high error rates or latency.
        Valid metrics_to_query are: ['cpu_usage', 'memory_usage_mb', 'latency_ms', 'request_count', 'error_count', 'is_anomaly'].
        """
        print(f"\n>> EXECUTING query_metrics for '{service_name}'...")
        start_ts = pd.to_datetime(start_time)
        end_ts = pd.to_datetime(end_time)
        result_df = metrics_reader.query_metrics(self.metrics_df, service_name, start_ts, end_ts, metrics_to_query)
        return result_df.to_string()

    @tool
    def search_logs(self, service_name: str, start_time: str, end_time: str, level: str = None, keyword: str = None) -> str:
        """
        Searches logs for a service in a time range. Can filter by level ('INFO', 'WARN', 'ERROR') and a keyword.
        Use this after finding an anomaly with `query_metrics` to find the specific error messages.
        """
        print(f"\n>> EXECUTING search_logs for '{service_name}'...")
        start_ts = pd.to_datetime(start_time)
        end_ts = pd.to_datetime(end_time)
        result_df = log_reader.search_logs(self.logs_df, service_name, start_ts, end_ts, level, keyword)
        return result_df.to_string()

    @tool
    def query_traces(self, service_name: str, start_time: str, end_time: str, has_error: bool = None) -> str:
        """
        Retrieves full request traces that passed through a specific service in a time range to analyze dependencies and latency.
        Set has_error=True to see only the traces that failed. This is useful for understanding how a failure in one service impacts others.
        """
        print(f"\n>> EXECUTING query_traces for '{service_name}'...")
        start_ts = pd.to_datetime(start_time)
        end_ts = pd.to_datetime(end_time)
        trace_ids = trace_reader.find_traces_by_service(self.traces_df, service_name, start_ts, end_ts, has_error)
        
        if not trace_ids:
            return "No matching traces found."
            
        # For brevity, get details for the first 3 traces
        sample_traces = [trace_reader.get_trace_by_id(self.traces_df, trace_id) for trace_id in trace_ids[:3]]
        
        if not sample_traces:
            return "Found trace IDs but could not retrieve trace details."

        result_df = pd.concat(sample_traces)
        return result_df.to_string()

    @tool
    def query_syscalls(self, service_name: str, start_time: str, end_time: str) -> str:
        """
        Gets low-level system call data for a deep-dive analysis of OS-level issues.
        Use this as an advanced tool when application-level data (logs, metrics) is not sufficient to find the root cause.
        """
        print(f"\n>> EXECUTING query_syscalls for '{service_name}'...")
        start_ts = pd.to_datetime(start_time)
        end_ts = pd.to_datetime(end_time)
        result_df = syscall_reader.query_syscalls(self.syscalls_df, service_name, start_ts, end_ts)
        return result_df.to_string()

    def get_all_tools(self) -> list:
        """Returns a list of all tool methods for the agent."""
        return [
            self.query_metrics,
            self.search_logs,
            self.query_traces,
            self.query_syscalls,
        ]

