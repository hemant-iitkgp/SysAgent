import pandas as pd
import yaml
import os
import ast # For checking list-like strings

# --- Configuration ---
CONFIG_PATH = 'config/settings.yaml'
# Keys expected in settings.yaml OR default paths will be used
LABELS_WINDOW_FILE_KEY = 'labels_window'
SERVICE_EXPOSURE_FILE_KEY = 'labels_service_exposure'
FAULTS_FILE_KEY = 'faults'

# Fallback paths relative to data directory if not in config
BASE_DATA_DIR_FALLBACK = 'data/datasets_complex'
LABELS_DIR_FALLBACK = os.path.join(BASE_DATA_DIR_FALLBACK, 'labels')

# --- Helper Functions --- (Copied from analyze_anomalies.py for path resolution)
def get_config(config_path):
    """Loads dataset paths from the config file and applies fallbacks."""
    paths = {}
    base_data_dir = BASE_DATA_DIR_FALLBACK
    labels_dir = LABELS_DIR_FALLBACK # Use fallback initially

    if os.path.exists(config_path):
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        paths = config.get('dataset_paths', {})
        # Infer base dir
        known_path = next((p for p in paths.values() if isinstance(p, str) and os.path.sep in p), None)
        if known_path:
             potential_base_dir = os.path.dirname(known_path)
             if os.path.basename(potential_base_dir) == 'labels':
                 potential_base_dir = os.path.dirname(potential_base_dir)
             if os.path.isdir(potential_base_dir):
                 base_data_dir = potential_base_dir
                 labels_dir = os.path.join(base_data_dir, 'labels')
    # else: print("Warning: Configuration file not found...")

    expected_paths = {
        LABELS_WINDOW_FILE_KEY: os.path.join(labels_dir, 'window_labels.csv'),
        SERVICE_EXPOSURE_FILE_KEY: os.path.join(labels_dir, 'service_exposure.csv'),
        FAULTS_FILE_KEY: os.path.join(base_data_dir, 'faults.csv')
    }

    final_paths = {}
    print("--- Resolving File Paths ---")
    for key, default_path in expected_paths.items():
        config_path_val = paths.get(key)
        chosen_path = default_path
        source = "Default/Inferred"
        if config_path_val and os.path.exists(config_path_val):
            chosen_path = config_path_val
            source = "Config"

        final_paths[key] = chosen_path

        if final_paths[key] and os.path.exists(final_paths[key]):
             print(f"  {key}: '{final_paths[key]}' (Source: {source}) - Found")
        else:
             print(f"  {key}: '{final_paths[key]}' (Source: {source}) - NOT FOUND")
             final_paths[key] = None
    print("----------------------------")
    return final_paths


def load_csv_no_parse(file_path, file_key):
    """Loads a specific CSV file WITHOUT datetime parsing."""
    if not file_path:
        print(f"Skipping inspection for {file_key}: File not found.")
        return None
    print(f"\n--- Inspecting: {os.path.basename(file_path)} ---")
    try:
        df = pd.read_csv(file_path)
        print(f"-> Loaded {len(df)} entries.")
        return df
    except Exception as e:
        print(f"Error loading {os.path.basename(file_path)}: {e}")
        return None

def inspect_dataframe(df, df_name):
    """Prints head, info, and details about fault_id column."""
    if df is None:
        return

    print(f"\n--- {df_name} ---")
    print("\n* First 5 rows:")
    print(df.head())
    print("\n* Column Info (dtypes, non-null counts):")
    df.info()

    # Specific check for fault_id or related columns
    fault_col = None
    if 'fault_id' in df.columns:
        fault_col = 'fault_id'
    elif 'fault_ids' in df.columns:
        fault_col = 'fault_ids' # For window_labels

    if fault_col:
        print(f"\n* Details for '{fault_col}' column:")
        print(f"  - Data Type: {df[fault_col].dtype}")
        print(f"  - Number of Unique Values: {df[fault_col].nunique()}")
        print(f"  - Example Values (first 5 unique): {df[fault_col].unique()[:5]}")
        # Check if it looks like a list string (relevant for window_labels)
        if fault_col == 'fault_ids' and df[fault_col].dtype == 'object':
             is_list_string = df[fault_col].astype(str).str.match(r'^\[.*\]$').any()
             print(f"  - Appears to contain list-like strings (e.g., '[0]'): {is_list_string}")

# --- Main Execution ---

def main():
    paths = get_config(CONFIG_PATH)

    df_window = load_csv_no_parse(paths.get(LABELS_WINDOW_FILE_KEY), LABELS_WINDOW_FILE_KEY)
    inspect_dataframe(df_window, "Window Labels (window_labels.csv)")

    df_exposure = load_csv_no_parse(paths.get(SERVICE_EXPOSURE_FILE_KEY), SERVICE_EXPOSURE_FILE_KEY)
    inspect_dataframe(df_exposure, "Service Exposure (service_exposure.csv)")

    df_faults = load_csv_no_parse(paths.get(FAULTS_FILE_KEY), FAULTS_FILE_KEY)
    inspect_dataframe(df_faults, "Faults (faults.csv)")

    print("\n--- Inspection Complete ---")

if __name__ == "__main__":
    main()
