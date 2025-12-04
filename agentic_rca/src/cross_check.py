import pandas as pd
import yaml
import os
from data_tools import metrics_reader, log_reader, trace_reader, syscall_reader

def get_config(config_path='config/settings.yaml'):
    """Loads dataset paths from the config file."""
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file not found at: {config_path}")
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    return config.get('dataset_paths', {})

def main():
    """
    This script runs the *exact same queries* as your agent, but loads
    and deletes each dataset one-by-one to conserve system memory.
    """
    print("--- Starting Memory-Efficient Cross-Checking ---")
    
    try:
        paths = get_config(config_path='config/settings.yaml')
    except FileNotFoundError as e:
        print(f"Error: {e}")
        return

    print("-" * 40)

    # --- Test 1: Metrics Query ---
    metrics_path = paths.get('metrics')
    if metrics_path and os.path.exists(metrics_path):
        try:
            print(f"Loading metrics from '{metrics_path}' (first 100k rows)...")
            df_metrics = pd.read_csv(metrics_path, nrows=100000, low_memory=False)
            df_metrics['timestamp'] = pd.to_datetime(df_metrics['timestamp'])
            
            df1 = metrics_reader.query_metrics(
                df_metrics,
                service_name='frontend_0',
                start_time=pd.to_datetime('2024-01-01 00:00:00'),
                end_time=pd.to_datetime('2024-01-01 00:05:00'),
                metrics_to_query=['error_rate', 'latency_ms']
            )
            print(f"Test 1 (Metrics): query_metrics('frontend_0', ...)")
            print(f"  -> Result: Found {len(df1)} entries.")
            print(f"  -> Agent's Log: 'Found 301 metric entries.'")
            print(f"  -> MATCH: {len(df1) == 301}\n")
            
            del df_metrics # Free memory
            del df1        # Free memory

        except Exception as e:
            print(f"Test 1 (Metrics): FAILED - {e}\n")
    else:
        print("Test 1 (Metrics): SKIPPED - File not found.\n")


    # --- Test 2 & 3: Logs Queries ---
    logs_path = paths.get('logs')
    if logs_path and os.path.exists(logs_path):
        try:
            print(f"Loading logs from '{logs_path}'...")
            df_logs = pd.read_csv(logs_path, low_memory=False)
            df_logs['timestamp'] = pd.to_datetime(df_logs['timestamp'])

            # Test 2
            df2 = log_reader.search_logs(
                df_logs,
                service_name='api_gateway',
                start_time=pd.to_datetime('2024-01-01 00:00:00'),
                end_time=pd.to_datetime('2024-01-01 01:00:00'),
                level='ERROR',
                keyword=None
            )
            print(f"Test 2 (Logs - Level): search_logs('api_gateway', level='ERROR', ...)")
            print(f"  -> Result: Found {len(df2)} entries.")
            print(f"  -> Agent's Log: 'No logs found for the given criteria.'")
            print(f"  -> MATCH: {len(df2) == 0}\n")

            # Test 3
            df3 = log_reader.search_logs(
                df_logs,
                service_name='database_0',
                start_time=pd.to_datetime('2024-01-01 00:00:00'),
                end_time=pd.to_datetime('2024-01-02 00:00:00'),
                level=None,
                keyword='timeout'
            )
            print(f"Test 3 (Logs - Keyword): search_logs('database_0', keyword='timeout', ...)")
            print(f"  -> Result: Found {len(df3)} entries.")
            print(f"  -> Agent's Log: 'No logs found for the given criteria.'")
            print(f"  -> MATCH: {len(df3) == 0}\n")
            
            del df_logs # Free memory
            del df2     # Free memory
            del df3     # Free memory

        except Exception as e:
            print(f"Tests 2 & 3 (Logs): FAILED - {e}\n")
    else:
        print("Tests 2 & 3 (Logs): SKIPPED - File not found.\n")


    # --- Test 4 & 5: Traces Queries ---
    traces_path = paths.get('traces')
    if traces_path and os.path.exists(traces_path):
        try:
            print(f"Loading traces from '{traces_path}'...")
            df_traces = pd.read_csv(traces_path, low_memory=False)
            df_traces['start_time'] = pd.to_datetime(df_traces['start_time'])
            df_traces['end_time'] = df_traces['start_time'] + pd.to_timedelta(df_traces['duration_ms'], unit='ms')

            # Test 4
            df4 = trace_reader.query_traces(
                df_traces,
                service_name='auth_service',
                start_time=pd.to_datetime('2024-01-01 00:00:00'),
                end_time=pd.to_datetime('2024-01-01 01:00:00'),
                has_error=None
            )
            print(f"Test 4 (Traces - All): query_traces('auth_service', has_error=None, ...)")
            print(f"  -> Result: Found {len(df4)} spans.")
            print(f"  -> Agent's Log: 'Found 98 trace spans...'")
            print(f"  -> MATCH: {len(df4) == 98}\n")

            # Test 5
            df5 = trace_reader.query_traces(
                df_traces,
                service_name='backend_0',
                start_time=pd.to_datetime('2024-01-01 00:00:00'),
                end_time=pd.to_datetime('2024-01-02 00:00:00'),
                has_error=True
            )
            print(f"Test 5 (Traces - Error): query_traces('backend_0', has_error=True, ...)")
            print(f"  -> Result: Found {len(df5)} spans.")
            print(f"  -> Agent's Log: 'No traces found for the given criteria.'")
            print(f"  -> MATCH: {len(df5) == 0}\n")
            
            del df_traces # Free memory
            del df4       # Free memory
            del df5       # Free memory

        except Exception as e:
            print(f"Tests 4 & 5 (Traces): FAILED - {e}\n")
    else:
        print("Tests 4 & 5 (Traces): SKIPPED - File not found.\n")
        

    # --- Test 6: Syscalls Query ---
    syscalls_path = paths.get('syscalls')
    if syscalls_path and os.path.exists(syscalls_path):
        try:
            print(f"Loading syscalls from '{syscalls_path}' (first 10k rows)...")
            df_syscalls = pd.read_csv(syscalls_path, nrows=10000, low_memory=False)
            df_syscalls['timestamp'] = pd.to_datetime(df_syscalls['timestamp'])
            
            df6 = syscall_reader.query_syscalls(
                df_syscalls,
                service_name='frontend_1',
                start_time=pd.to_datetime('2024-01-01 00:00:00'),
                end_time=pd.to_datetime('2024-01-01 01:00:00')
            )
            print(f"Test 6 (Syscalls): query_syscalls('frontend_1', ...)")
            print(f"  -> Result: Found {len(df6)} entries.")
            print(f"  -> Agent's Log: 'Found 61 syscall entries...'")
            print(f"  -> MATCH: {len(df6) == 61}\n")
            
            del df_syscalls # Free memory
            del df6         # Free memory
            
        except Exception as e:
            print(f"Test 6 (Syscalls): FAILED - {e}\n")
    else:
        print("Test 6 (Syscalls): SKIPPED - File not found.\n")

    print("-" * 40)
    print("Validation Complete. Check 'MATCH' status for all tests.")


if __name__ == "__main__":
    main()
