import pandas as pd
import yaml
import os

# --- Configuration ---
CONFIG_PATH = 'config/settings.yaml'
TARGET_SERVICE = 'api_gateway'
START_TIME_STR = '2024-01-01 00:30:00'
END_TIME_STR = '2024-01-01 01:00:00'
# Define what constitutes a "high" error rate for this manual check
# This is subjective, let's use > 5% (0.05) as an example threshold
HIGH_ERROR_RATE_THRESHOLD = 0.05

# --- Helper Functions --- (Simplified loading for this specific test)

def get_config(config_path):
    """Loads dataset paths from the config file."""
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Config not found: {config_path}")
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    return config.get('dataset_paths', {})

def load_csv_manual(file_path, file_key):
    """Loads a specific CSV file with basic checks."""
    if not file_path or not os.path.exists(file_path):
        print(f"Error: {file_key} file not found at '{file_path}'. Cannot proceed.")
        return None
    print(f"Loading '{os.path.basename(file_path)}'...")
    try:
        df = pd.read_csv(file_path)
        # Convert timestamp immediately after loading
        if 'timestamp' in df.columns:
            df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
            df = df.dropna(subset=['timestamp']) # Drop rows where conversion failed
        elif 'start_time' in df.columns: # Handle traces specifically if needed later
             df['start_time'] = pd.to_datetime(df['start_time'], errors='coerce')
             df = df.dropna(subset=['start_time'])
        print(f"-> Loaded {len(df)} entries.")
        return df
    except Exception as e:
        print(f"Error loading {os.path.basename(file_path)}: {e}")
        return None

# --- Manual RCA Steps ---

def main():
    print("--- Manual RCA for Test 1 ---")
    print(f"Query: Check '{TARGET_SERVICE}' error rate ({START_TIME_STR} to {END_TIME_STR}), show ERROR logs if high.")
    print(f"Using High Error Rate Threshold: > {HIGH_ERROR_RATE_THRESHOLD*100}%")
    print("-" * 60)

    try:
        paths = get_config(CONFIG_PATH)
    except FileNotFoundError as e:
        print(e)
        return

    # Load required data (FULL datasets)
    df_metrics = load_csv_manual(paths.get('metrics'), 'Metrics')
    df_logs = load_csv_manual(paths.get('logs'), 'Logs')

    if df_metrics is None or df_logs is None:
        print("Required data files could not be loaded. Aborting analysis.")
        return

    print("-" * 60)

    # --- Step 1: Check Error Rate ---
    print(f"Step 1: Analyzing 'error_rate' for '{TARGET_SERVICE}'...")
    start_ts = pd.to_datetime(START_TIME_STR)
    end_ts = pd.to_datetime(END_TIME_STR)

    metrics_subset = df_metrics[
        (df_metrics['service_name'] == TARGET_SERVICE) &
        (df_metrics['timestamp'] >= start_ts) &
        (df_metrics['timestamp'] <= end_ts)
    ].copy() # Use .copy() to avoid SettingWithCopyWarning

    if metrics_subset.empty:
        print("  Result: No metrics found for this service in the specified time window.")
        is_error_rate_high = False
    else:
        print(f"  Found {len(metrics_subset)} metric entries.")
        max_error_rate = metrics_subset['error_rate'].max()
        avg_error_rate = metrics_subset['error_rate'].mean()
        print(f"  Max Error Rate: {max_error_rate:.4f} ({max_error_rate*100:.2f}%)")
        print(f"  Avg Error Rate: {avg_error_rate:.4f} ({avg_error_rate*100:.2f}%)")

        # Check against threshold
        is_error_rate_high = max_error_rate > HIGH_ERROR_RATE_THRESHOLD
        if is_error_rate_high:
             print(f"  Conclusion: High error rate DETECTED (Max rate > {HIGH_ERROR_RATE_THRESHOLD*100}%).")
        else:
             print(f"  Conclusion: High error rate NOT detected (Max rate <= {HIGH_ERROR_RATE_THRESHOLD*100}%).")

    print("-" * 60)

    # --- Step 2: Conditional Log Check ---
    print("Step 2: Checking for ERROR logs...")
    if is_error_rate_high:
        print(f"  Condition MET: High error rate was detected. Searching for ERROR logs...")
        logs_subset = df_logs[
            (df_logs['service_name'] == TARGET_SERVICE) &
            (df_logs['timestamp'] >= start_ts) &
            (df_logs['timestamp'] <= end_ts) &
            (df_logs['level'] == 'ERROR')
        ]
        if logs_subset.empty:
            print("  Result: No ERROR logs found for this service in the specified time window.")
            log_findings = "No ERROR logs found."
        else:
            print(f"  Result: Found {len(logs_subset)} ERROR log entries:")
            print(logs_subset[['timestamp', 'message']].to_string(index=False))
            log_findings = f"Found {len(logs_subset)} ERROR log(s)." # Summarize for final answer
    else:
        print(f"  Condition NOT MET: High error rate was not detected. Skipping ERROR log search as per query.")
        log_findings = "ERROR logs not checked as error rate was not considered high."

    print("-" * 60)

    # --- Step 3 & 4: Formulate Conclusion and Final Response ---
    print("Step 3 & 4: Manual RCA Conclusion")

    final_response = ""
    if metrics_subset.empty:
        final_response = f"No metrics data was found for '{TARGET_SERVICE}' between {START_TIME_STR} and {END_TIME_STR}. Cannot determine error rate."
    elif is_error_rate_high:
        final_response = (f"A high error rate (max: {max_error_rate*100:.2f}%) was detected for '{TARGET_SERVICE}' "
                          f"between {START_TIME_STR} and {END_TIME_STR}. Investigation found: {log_findings}")
    else: # Error rate not high
        final_response = (f"A high error rate was NOT detected for '{TARGET_SERVICE}' (max: {max_error_rate*100:.2f}%) "
                          f"between {START_TIME_STR} and {END_TIME_STR}. {log_findings}")

    print(f"\nConcrete Final Response:\n{final_response}")
    print("-" * 60)

    # Comparison with Agent's finding (based on the log you provided)
    agent_final_answer = "The 'api_gateway' service showed varying error rates between '2024-01-01 00:30:00' and '2024-01-01 01:00:00', indicating potential issues. However, a search for ERROR logs within the same timeframe returned no results, suggesting a possible logging issue or misconfiguration that prevented error logging. Without ERROR logs, it's difficult to pinpoint the exact nature or cause of the errors. It's recommended to verify the logging configuration for the `api_gateway` service and ensure it's correctly set up to capture and store ERROR logs for future incidents."
    print("Comparison with Agent's Final Answer:")
    print(f"  Agent: {agent_final_answer}")
    # You would manually compare the 'final_response' from this script to the 'agent_final_answer'
    print("\nManual analysis complete.")

if __name__ == "__main__":
    main()
