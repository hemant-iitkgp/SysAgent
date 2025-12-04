# import pandas as pd
# import yaml
# import os

# def load_datasets(config_path='config/settings.yaml'):
#     """
#     Loads and pre-processes all required datasets from the paths specified in the config file.

#     This function is designed to be called once at the start of the application to load
#     all data into memory for efficient querying.

#     Args:
#         config_path (str): The path to the main configuration YAML file.

#     Returns:
#         dict: A dictionary containing the loaded and pre-processed pandas DataFrames.
#               Keys are 'metrics', 'logs', 'traces', 'syscalls'.
#     """
#     print("--- Loading and Pre-processing Datasets ---")
    
#     # Load configuration
#     if not os.path.exists(config_path):
#         raise FileNotFoundError(f"Configuration file not found at: {config_path}")
        
#     with open(config_path, 'r') as f:
#         config = yaml.safe_load(f)
    
#     paths = config.get('dataset_paths', {})
    
#     # Dictionary to hold the dataframes
#     datasets = {}

#     # --- Load Metrics ---
#     metrics_path = paths.get('metrics')
#     if metrics_path and os.path.exists(metrics_path):
#         print(f"Loading metrics from '{metrics_path}'...")
#         datasets['metrics'] = pd.read_csv(metrics_path)
#         datasets['metrics']['timestamp'] = pd.to_datetime(datasets['metrics']['timestamp'])
#         print(f"-> Loaded {len(datasets['metrics'])} metric entries.")
#     else:
#         print(f"Warning: Metrics file not found at '{metrics_path}'.")

#     # --- Load Logs ---
#     logs_path = paths.get('logs')
#     if logs_path and os.path.exists(logs_path):
#         print(f"Loading logs from '{logs_path}'...")
#         datasets['logs'] = pd.read_csv(logs_path)
#         datasets['logs']['timestamp'] = pd.to_datetime(datasets['logs']['timestamp'])
#         print(f"-> Loaded {len(datasets['logs'])} log entries.")
#     else:
#         print(f"Warning: Logs file not found at '{logs_path}'.")

#     # --- Load Traces ---
#     traces_path = paths.get('traces')
#     if traces_path and os.path.exists(traces_path):
#         print(f"Loading traces from '{traces_path}'...")
#         datasets['traces'] = pd.read_csv(traces_path)
#         datasets['traces']['start_time'] = pd.to_datetime(datasets['traces']['start_time'])
#         # Calculate the end time for each span, which is crucial for correlation
#         datasets['traces']['end_time'] = datasets['traces']['start_time'] + pd.to_timedelta(datasets['traces']['duration_ms'], unit='ms')
#         print(f"-> Loaded {len(datasets['traces'])} trace spans and calculated end times.")
#     else:
#         print(f"Warning: Traces file not found at '{traces_path}'.")

#     # --- Load Syscalls ---
#     syscalls_path = paths.get('syscalls')
#     if syscalls_path and os.path.exists(syscalls_path):
#         print(f"Loading syscalls from '{syscalls_path}'...")
#         datasets['syscalls'] = pd.read_csv(syscalls_path)
#         datasets['syscalls']['timestamp'] = pd.to_datetime(datasets['syscalls']['timestamp'])
#         print(f"-> Loaded {len(datasets['syscalls'])} syscall entries.")
#     else:
#         print(f"Warning: Syscalls file not found at '{syscalls_path}'.")
        
#     print("--- Dataset loading complete. ---")
#     return datasets

# if __name__ == '__main__':
#     # This allows you to test the loader directly
#     # Run 'python src/data_tools/loader.py' from the root 'agentic_rca' directory
#     project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
#     config_file_path = os.path.join(project_root, 'config/settings.yaml')
    
#     loaded_data = load_datasets(config_path=config_file_path)
    
#     for name, df in loaded_data.items():
#         print(f"\n--- {name.capitalize()} DataFrame Sample ---")
#         print(df.head())
#         print(df.info())
import pandas as pd
import yaml
import os

def load_datasets(config_path='config/settings.yaml'):
    """
    Loads and pre-processes all required datasets from the paths specified in the config file.
    For large datasets, loads a subset for testing.
    """
    print("--- Loading and Pre-processing Datasets ---")
    
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file not found at: {config_path}")
        
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    paths = config.get('dataset_paths', {})
    datasets = {}

    # --- Load Metrics (SUBSET) ---
    metrics_path = paths.get('metrics')
    if metrics_path and os.path.exists(metrics_path):
        print(f"Loading metrics from '{metrics_path}'")
        # datasets['metrics'] = pd.read_csv(metrics_path, nrows=100000)
        # datasets['metrics'] = pd.read_csv(metrics_path, nrows=200000)
        datasets['metrics'] = pd.read_csv(metrics_path)
        datasets['metrics']['timestamp'] = pd.to_datetime(datasets['metrics']['timestamp'])
        # ADD THIS DIAGNOSTIC:
        print("\n=== METRICS DATA DIAGNOSTIC ===")
        print(f"Total rows loaded: {len(datasets['metrics'])}")
        print(f"\nRows per service:")
        for service in sorted(datasets['metrics']['service_name'].unique()):
            count = len(datasets['metrics'][datasets['metrics']['service_name'] == service])
            min_time = datasets['metrics'][datasets['metrics']['service_name'] == service]['timestamp'].min()
            max_time = datasets['metrics'][datasets['metrics']['service_name'] == service]['timestamp'].max()
            print(f"  {service}: {count} rows, {min_time} to {max_time}")
        print("=" * 40)
        print(f"-> Loaded {len(datasets['metrics'])} metric entries.")
    else:
        print(f"Warning: Metrics file not found at '{metrics_path}'.")

    # --- Load Logs (FULL) ---
    logs_path = paths.get('logs')
    if logs_path and os.path.exists(logs_path):
        print(f"Loading logs from '{logs_path}'...")
        datasets['logs'] = pd.read_csv(logs_path)
        datasets['logs']['timestamp'] = pd.to_datetime(datasets['logs']['timestamp'])
        print(f"-> Loaded {len(datasets['logs'])} log entries.")
    else:
        print(f"Warning: Logs file not found at '{logs_path}'.")

    # --- Load Traces (FULL) ---
    traces_path = paths.get('traces')
    if traces_path and os.path.exists(traces_path):
        print(f"Loading traces from '{traces_path}'...")
        datasets['traces'] = pd.read_csv(traces_path)
        datasets['traces']['start_time'] = pd.to_datetime(datasets['traces']['start_time'])
        datasets['traces']['end_time'] = datasets['traces']['start_time'] + pd.to_timedelta(datasets['traces']['duration_ms'], unit='ms')
        print(f"-> Loaded {len(datasets['traces'])} trace spans.")
    else:
        print(f"Warning: Traces file not found at '{traces_path}'.")

    # --- Load Syscalls (SUBSET) ---
    syscalls_path = paths.get('syscalls')
    if syscalls_path and os.path.exists(syscalls_path):
        # print(f"Loading syscalls from '{syscalls_path}' (first 10k rows)...")
        # datasets['syscalls'] = pd.read_csv(syscalls_path, nrows=10000)
        datasets['syscalls'] = pd.read_csv(syscalls_path)
        datasets['syscalls']['timestamp'] = pd.to_datetime(datasets['syscalls']['timestamp'])
        print(f"-> Loaded {len(datasets['syscalls'])} syscall entries.")
    else:
        print(f"Warning: Syscalls file not found at '{syscalls_path}'.")
        
    print("--- Dataset loading complete. ---")
    return datasets