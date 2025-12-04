# agentic_rca/src/agent/tools.py

import json
import pandas as pd
# Remove: from langchain.tools import tool
from typing import List, Optional, Dict
from pydantic.v1 import BaseModel, Field

from ..data_tools import metrics_reader, log_reader, trace_reader, syscall_reader

# --- Pydantic Schemas (these are correct, keep them as-is) ---

class QueryMetricsInput(BaseModel):
    """Input schema for query_metrics tool."""
    service_name: str = Field(description="The name of the service to query.")
    start_time: str = Field(description="The start of the time window, format 'YYYY-MM-DD HH:MM:SS'.")
    end_time: str = Field(description="The end of the time window, format 'YYYY-MM-DD HH:MM:SS'.")
    metrics: Optional[List[str]] = Field(default=None, description="Optional list of specific metric names to retrieve.")

class SearchLogsInput(BaseModel):
    """Input schema for search_logs tool."""
    service_name: str = Field(description="The name of the service to query.")
    start_time: str = Field(description="The start of the time window, format 'YYYY-MM-DD HH:MM:SS'.")
    end_time: str = Field(description="The end of the time window, format 'YYYY-MM-DD HH:MM:SS'.")
    level: Optional[str] = Field(default=None, description="Optional log level to filter by (e.g., 'ERROR', 'WARN').")
    keyword: Optional[str] = Field(default=None, description="Optional keyword to search for in log messages (case-insensitive).")

class QueryTracesInput(BaseModel):
    """Input schema for query_traces tool."""
    service_name: str = Field(description="The name of the service involved in the traces.")
    start_time: str = Field(description="The start of the time window, format 'YYYY-MM-DD HH:MM:SS'.")
    end_time: str = Field(description="The end of the time window, format 'YYYY-MM-DD HH:MM:SS'.")
    has_error: Optional[bool] = Field(default=None, description="If True, only return traces that contain a failure.")

class QuerySyscallsInput(BaseModel):
    """Input schema for query_syscalls tool."""
    service_name: str = Field(description="The name of the service to query.")
    start_time: str = Field(description="The start of the time window, format 'YYYY-MM-DD HH:MM:SS'.")
    end_time: str = Field(description="The end of the time window, format 'YYYY-MM-DD HH:MM:SS'.")

# --- TOOL FUNCTIONS (Remove @tool decorator) ---

def query_metrics(datasets: Dict, service_name: str, start_time: str, end_time: str, metrics: Optional[List[str]] = None) -> str:
    """
    Queries metrics data for a specific service within a time window.
    Use this to get high-level statistics like 'error_rate' or 'latency_ms'.
    """
    try:
        start_ts = pd.to_datetime(start_time)
        end_ts = pd.to_datetime(end_time)
    except Exception as e:
        return f"Error: Invalid timestamp format. Please use 'YYYY-MM-DD HH:MM:SS'. Details: {e}"

    result_df = metrics_reader.query_metrics(
        datasets['metrics'], service_name, start_ts, end_ts, metrics_to_query=metrics
    )

    if result_df.empty:
        return "No metrics found for the given criteria."
    summary = f"Found {len(result_df)} metric entries. Here are the first 5:\n"
    summary += result_df.head().to_string()
    return summary

def search_logs(datasets: Dict, service_name: str, start_time: str, end_time: str, level: Optional[str] = None, keyword: Optional[str] = None) -> str:
    """
    Searches log data for a specific service within a time window, with optional filters.
    Use this to find specific error messages or keywords.
    """
    try:
        start_ts = pd.to_datetime(start_time)
        end_ts = pd.to_datetime(end_time)
    except Exception as e:
        return f"Error: Invalid timestamp format. Please use 'YYYY-MM-DD HH:MM:SS'. Details: {e}"

    result_df = log_reader.search_logs(
        datasets['logs'], service_name, start_ts, end_ts, level, keyword
    )
    if result_df.empty:
        return "No logs found for the given criteria."
    summary = f"Found {len(result_df)} log entries. Here are the first 5:\n"
    summary += result_df.head().to_string()
    return summary

def query_traces(datasets: Dict, service_name: str, start_time: str, end_time: str, has_error: Optional[bool] = None) -> str:
    """
    Retrieves full request traces that passed through a specific service.
    Use this to understand request flow and see which downstream service call failed.
    """
    try:
        start_ts = pd.to_datetime(start_time)
        end_ts = pd.to_datetime(end_time)
    except Exception as e:
        return f"Error: Invalid timestamp format. Please use 'YYYY-MM-DD HH:MM:SS'. Details: {e}"

    result_df = trace_reader.query_traces(
        datasets['traces'], service_name, start_ts, end_ts, has_error
    )
    if result_df.empty:
        return "No traces found for the given criteria."
    summary = f"Found {len(result_df)} trace spans across {result_df['trace_id'].nunique()} traces. Here are the first 5 spans:\n"
    summary += result_df.head().to_string()
    return summary

# def query_syscalls(datasets: Dict, service_name: str, start_time: str, end_time: str) -> str:
#     """
#     Queries low-level system call (syscall) data for a service.
#     Use this for deep investigation if metrics/logs/traces are not enough.
#     """
#     try:
#         start_ts = pd.to_datetime(start_time)
#         end_ts = pd.to_datetime(end_time)
#     except Exception as e:
#         return f"Error: Invalid timestamp format. Please use 'YYYY-MM-D HH:MM:SS'. Details: {e}"

#     result_df = syscall_reader.query_syscalls(
#         datasets['syscalls'], service_name, start_ts, end_ts
#     )
#     if result_df.empty:
#         return "No syscalls found for the given criteria."
    
#     summary_df = result_df.groupby('syscall').agg(
#         count=('syscall', 'size'),
#         avg_duration_ms=('duration_ms', 'mean')
#     ).reset_index().sort_values(by='count', ascending=False)
    
#     summary = f"Found {len(result_df)} total syscall entries, summarized by count:\n"
#     summary += summary_df.head().to_string()
#     return summary
# In tools.py, replace the query_syscalls function:

def query_syscalls(datasets: Dict, service_name: str, start_time: str, end_time: str) -> str:
    """
    Queries low-level system call (syscall) data for a service.
    Use this for deep investigation if metrics/logs/traces are not enough.
    """
    try:
        start_ts = pd.to_datetime(start_time)
        end_ts = pd.to_datetime(end_time)
    except Exception as e:
        return f"Error: Invalid timestamp format. Please use 'YYYY-MM-DD HH:MM:SS'. Details: {e}"

    result_df = syscall_reader.query_syscalls(
        datasets['syscalls'], service_name, start_ts, end_ts
    )
    
    if result_df.empty:
        return "No syscalls found for the given criteria."
    
    # Calculate key statistics
    total_syscalls = result_df['total_syscalls'].sum()
    total_errors = result_df['error_count'].sum()
    avg_error_rate = result_df['error_rate'].mean()
    avg_duration_us = result_df['avg_duration_us'].mean()
    
    # CRITICAL: Check for anomalies
    anomaly_count = 0
    if 'is_anomaly' in result_df.columns:
        anomaly_count = result_df['is_anomaly'].sum()
    
    # Build summary with CLEAR anomaly indication
    summary = f"Found {len(result_df)} syscall entries for {service_name}.\n\n"
    summary += f"=== SUMMARY STATISTICS ===\n"
    summary += f"Total syscalls: {total_syscalls}\n"
    summary += f"Total errors: {total_errors}\n"
    summary += f"Average error rate: {avg_error_rate:.4f}\n"
    summary += f"Average duration (us): {avg_duration_us:.2f}\n"
    
    # HIGHLIGHT ANOMALIES
    if anomaly_count > 0:
        summary += f"\n⚠️ ANOMALIES DETECTED: {anomaly_count} out of {len(result_df)} entries flagged as anomalous!\n"
        summary += "This indicates ABNORMAL system-level behavior during this period.\n"
        
        # Show anomalous entries specifically
        anomalous_entries = result_df[result_df['is_anomaly'] == True]
        summary += f"\nAnomalous entries (showing first 3):\n"
        summary += anomalous_entries.head(3)[['timestamp', 'error_count', 'error_rate', 'is_anomaly']].to_string()
    else:
        summary += f"\n✓ No anomalies detected (is_anomaly=False for all entries)\n"
    
    summary += f"\n\n=== FIRST 5 ENTRIES (All Data) ===\n"
    summary += result_df.head().to_string()
    
    return summary

def get_service_dependencies_wrapper(service_name: str) -> str:
    """
    Returns the list of services that the given service depends on.
    Use this to identify which cache/database to investigate when a service fails.
    """
    from .service_dependencies import get_service_info
    
    info = get_service_info(service_name)
    deps = info['dependencies']
    desc = info['description']
    
    if not deps:
        return f"{service_name} has no dependencies (it's a leaf service like cache or database)."
    
    return f"{service_name} depends on: {', '.join(deps)}. {desc}"