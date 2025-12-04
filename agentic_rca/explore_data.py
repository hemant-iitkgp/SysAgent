import pandas as pd
import yaml
import os

# --- Configuration ---
CONFIG_PATH = 'config/settings.yaml'
# Use the same subset sizes as loader.py for consistency
METRICS_ROWS = 100000
SYSCALLS_ROWS = 10000

# --- Helper Functions ---

def get_config(config_path):
    """Loads dataset paths from the config file."""
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file not found at: {config_path}")
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    return config.get('dataset_paths', {})

def load_and_preprocess(file_path, timestamp_col, nrows=None, extra_preprocess=None):
    """Loads a CSV, converts timestamp, handles subsetting and extra steps."""
    if not file_path or not os.path.exists(file_path):
        print(f"Warning: File not found at '{file_path}'. Skipping.")
        return None
    print(f"Loading {'first '+str(nrows) if nrows else 'all'} rows from '{os.path.basename(file_path)}'...")
    try:
        df = pd.read_csv(file_path, nrows=nrows, low_memory=False)
        if timestamp_col in df.columns:
             df[timestamp_col] = pd.to_datetime(df[timestamp_col])
        else:
             print(f"Warning: Timestamp column '{timestamp_col}' not found in {os.path.basename(file_path)}.")
             return None # Cannot proceed without timestamp

        if extra_preprocess:
            df = extra_preprocess(df)

        print(f"-> Loaded {len(df)} entries.")
        return df
    except MemoryError:
        print(f"Error: Ran out of memory trying to load {os.path.basename(file_path)}. Consider reducing nrows.")
        return None
    except Exception as e:
        print(f"Error loading {os.path.basename(file_path)}: {e}")
        return None

def preprocess_traces(df):
    """Calculate end_time for traces."""
    if 'start_time' in df.columns and 'duration_ms' in df.columns:
        # Ensure start_time is datetime before calculation
        df['start_time'] = pd.to_datetime(df['start_time'])
        df['end_time'] = df['start_time'] + pd.to_timedelta(df['duration_ms'], unit='ms')
    return df

# --- Main Analysis ---

def main():
    print("--- Starting Data Exploration for Query Building ---")
    try:
        paths = get_config(CONFIG_PATH)
    except FileNotFoundError as e:
        print(f"Error: {e}")
        return

    print("-" * 50)

    # 1. Analyze Metrics Subset
    df_metrics = load_and_preprocess(paths.get('metrics'), 'timestamp', nrows=METRICS_ROWS)
    if df_metrics is not None and not df_metrics.empty:
        print("\n--- Metrics Analysis (Top 5 Max Values) ---")
        # Find highest error rates
        top_errors = df_metrics.nlargest(5, 'error_rate')[['timestamp', 'service_name', 'error_rate']]
        print("\n* Highest Error Rates:")
        print(top_errors.to_string())

        # Find highest latencies
        top_latency = df_metrics.nlargest(5, 'latency_ms')[['timestamp', 'service_name', 'latency_ms']]
        print("\n* Highest Latencies (ms):")
        print(top_latency.to_string())
        del df_metrics # Free memory
    print("-" * 50)


    # 2. Analyze Logs (Full)
    df_logs = load_and_preprocess(paths.get('logs'), 'timestamp')
    if df_logs is not None and not df_logs.empty:
        print("\n--- Logs Analysis ---")
        # Find and list ERROR logs
        error_logs = df_logs[df_logs['level'] == 'ERROR']
        if not error_logs.empty:
            print(f"\n* Found {len(error_logs)} ERROR Logs (showing first 10):")
            print(error_logs[['timestamp', 'service_name', 'message']].head(10).to_string())
            print("\n  Common ERROR messages:")
            print(error_logs['message'].value_counts().to_string())
        else:
            print("\n* No ERROR Logs found in the dataset.")

        # Find common WARN logs
        warn_logs = df_logs[df_logs['level'] == 'WARN']
        if not warn_logs.empty:
             print(f"\n* Found {len(warn_logs)} WARN Logs. Common messages:")
             print(warn_logs['message'].value_counts().head(5).to_string())
        else:
            print("\n* No WARN Logs found in the dataset.")
        del df_logs # Free memory
    print("-" * 50)


    # 3. Analyze Traces (Full)
    df_traces = load_and_preprocess(paths.get('traces'), 'start_time', extra_preprocess=preprocess_traces)
    if df_traces is not None and not df_traces.empty:
        print("\n--- Traces Analysis ---")
        # Find failed spans (success=False)
        failed_spans = df_traces[~df_traces['success']]
        if not failed_spans.empty:
            print(f"\n* Found {len(failed_spans)} Failed Spans (success=False) across {failed_spans['trace_id'].nunique()} traces.")
            print("  Services involved in failed spans (first 10):")
            print(failed_spans[['start_time', 'service_name', 'trace_id', 'span_id', 'duration_ms']].head(10).to_string())
        else:
            print("\n* No Failed Spans (success=False) found.")

        # Find longest duration spans
        long_spans = df_traces.nlargest(5, 'duration_ms')
        print("\n* Longest Duration Spans (ms):")
        print(long_spans[['start_time', 'service_name', 'trace_id', 'span_id', 'duration_ms']].to_string())
        del df_traces # Free memory
    print("-" * 50)


    # 4. Analyze Syscalls Subset
    df_syscalls = load_and_preprocess(paths.get('syscalls'), 'timestamp', nrows=SYSCALLS_ROWS)
    if df_syscalls is not None and not df_syscalls.empty:
        print("\n--- Syscalls Analysis (Top 5 Max Values in Subset) ---")
        # Find highest error counts
        top_syscall_errors = df_syscalls.nlargest(5, 'error_count')[['timestamp', 'service_name', 'error_count', 'error_rate']]
        print("\n* Highest Syscall Error Counts:")
        print(top_syscall_errors.to_string())

        # Find anomalous entries
        anomalies = df_syscalls[df_syscalls['is_anomaly'] == True]
        if not anomalies.empty:
             print(f"\n* Found {len(anomalies)} Anomalous Syscall Entries (is_anomaly=True):")
             print(anomalies[['timestamp', 'service_name', 'avg_duration_us', 'error_rate']].head(10).to_string())
        else:
             print("\n* No Anomalous Syscall Entries found in the subset.")
        del df_syscalls # Free memory
    print("-" * 50)

    print("\nExploration Complete. Use the timestamps and service names above to craft ground truth queries.")

if __name__ == "__main__":
    main()
