# test_all_functions.py (Corrected)

import os
import sys
import pandas as pd

# --- Setup: Add the 'src' directory to the Python path ---
# sys.path.insert(0, os.path.abspath('src'))

# --- Import all the modules we need to test ---
from src.data_tools import loader, metrics_reader, log_reader, trace_reader, syscall_reader
from src.agent import tools as agent_tools

def main():
    """
    Main function to run a series of tests on all data handling and tool functions.
    """
    print("--- Starting Full System Functionality Test ---")

    # === 1. Test the Dataset Loader ===
    print("\n[1] Testing data_tools.loader.load_datasets...")
    try:
        datasets = loader.load_datasets(config_path='config/settings.yaml')
        if not datasets:
            print("❌ ERROR: No datasets were loaded. Cannot proceed with tests. Exiting.")
            return
        expected_keys = ['metrics', 'logs', 'traces', 'syscalls']
        assert all(key in datasets for key in expected_keys)
        print("✅ SUCCESS: All datasets loaded and keys are present.")
    except Exception as e:
        print(f"❌ ERROR: Failed to load datasets: {e}")
        return

    # === 2. Define Test Parameters (Updated with a known anomaly time) ===
    TEST_SERVICE = "api_gateway"
    TEST_START_TIME_STR = "2024-01-01 08:00:00"  # Window around a known error
    TEST_END_TIME_STR = "2024-01-01 09:02:00"
    
    TEST_START_TS = pd.to_datetime(TEST_START_TIME_STR)
    TEST_END_TS = pd.to_datetime(TEST_END_TIME_STR)

    print("\n--- Testing with the following parameters ---")
    print(f"Service: {TEST_SERVICE}")
    print(f"Time Window: {TEST_START_TIME_STR} to {TEST_END_TIME_STR}")
    print("---------------------------------------------\n")

    # === 3. Test the Core Reader Functions ===
    print("[2] Testing data_tools.metrics_reader.query_metrics...")
    metrics_result = metrics_reader.query_metrics(datasets['metrics'], TEST_SERVICE, TEST_START_TS, TEST_END_TS)
    print(f"-> Found {len(metrics_result)} metric entries.")
    assert not metrics_result.empty, "Metrics reader should return data."
    print(f"✅ SUCCESS: metrics_reader returned data.\n{metrics_result.head().to_string()}\n")

    print("[3] Testing data_tools.log_reader.search_logs...")
    logs_result = log_reader.search_logs(datasets['logs'], TEST_SERVICE, TEST_START_TS, TEST_END_TS)
    print(f"-> Found {len(logs_result)} ERROR log entries.")
    assert not logs_result.empty, "Log reader should find error logs."
    print(f"✅ SUCCESS: log_reader returned data.\n{logs_result.head().to_string()}\n")

    print("[4] Testing data_tools.trace_reader.query_traces...")
    traces_result = trace_reader.query_traces(datasets['traces'], TEST_SERVICE, TEST_START_TS, TEST_END_TS)
    print(f"-> Found {len(traces_result)} trace spans in traces with errors.")
    assert not traces_result.empty, "Trace reader should find traces with errors."
    print(f"✅ SUCCESS: trace_reader returned data.\n{traces_result.head().to_string()}\n")

    print("[5] Testing data_tools.syscall_reader.query_syscalls...")
    syscalls_result = syscall_reader.query_syscalls(datasets['syscalls'], TEST_SERVICE, TEST_START_TS, TEST_END_TS)
    print(f"-> Found {len(syscalls_result)} syscall entries.")
    assert not syscalls_result.empty, "Syscall reader should return data."
    print(f"✅ SUCCESS: syscall_reader returned data.\n{syscalls_result.head().to_string()}\n")

    # === 4. Test the Agent-Facing Tool Functions (Corrected Calls) ===
    print("--- Now testing the agent-facing tools from agent/tools.py ---\n")

    print("[6] Testing agent_tools.query_metrics...")
    tool_metrics_str = agent_tools.query_metrics.invoke({
        "service_name": TEST_SERVICE, "start_time": TEST_START_TIME_STR, "end_time": TEST_END_TIME_STR, "datasets": datasets
    })
    print("-> Tool returned a string for metrics.")
    assert "No metrics found" not in tool_metrics_str
    print(f"✅ SUCCESS: query_metrics tool returned valid output.\n")

    print("[7] Testing agent_tools.search_logs...")
    tool_logs_str = agent_tools.search_logs.invoke({
        "service_name": TEST_SERVICE, "start_time": TEST_START_TIME_STR, "end_time": TEST_END_TIME_STR, "datasets": datasets
    })
    print("-> Tool returned a string for logs.")
    assert "No logs found" not in tool_logs_str
    print(f"✅ SUCCESS: search_logs tool returned valid output.\n")
    
    print("[8] Testing agent_tools.query_traces...")
    tool_traces_str = agent_tools.query_traces.invoke({
        "service_name": TEST_SERVICE, "start_time": TEST_START_TIME_STR, "end_time": TEST_END_TIME_STR, "has_error": False, "datasets": datasets
    })
    print("-> Tool returned a string for traces.")
    assert "No traces found" not in tool_traces_str
    print(f"✅ SUCCESS: query_traces tool returned valid output.\n")

    print("[9] Testing agent_tools.query_syscalls...")
    tool_syscalls_str = agent_tools.query_syscalls.invoke({
        "service_name": TEST_SERVICE, "start_time": TEST_START_TIME_STR, "end_time": TEST_END_TIME_STR, "datasets": datasets
    })
    print("-> Tool returned a string for syscalls.")
    assert "No syscall data found" not in tool_syscalls_str
    print(f"✅ SUCCESS: query_syscalls tool returned valid output.\n")

    print("--- 🎉 All tests completed successfully! ---")

if __name__ == "__main__":
    main()