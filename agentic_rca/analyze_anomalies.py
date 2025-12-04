import pandas as pd
import yaml
import os
import pickle # To potentially load architecture.pkl for service names
import ast # For safely parsing list-like strings

# --- Configuration ---
CONFIG_PATH = 'config/settings.yaml'
# Keys expected in settings.yaml OR default paths will be used
LABELS_WINDOW_FILE_KEY = 'labels_window'
SERVICE_EXPOSURE_FILE_KEY = 'labels_service_exposure'
FAULTS_FILE_KEY = 'faults'
ARCHITECTURE_PKL_KEY = 'architecture_pkl' # Keep trying, but fallback is ready

# Fallback paths relative to data directory if not in config
BASE_DATA_DIR_FALLBACK = 'data/datasets_complex'
LABELS_DIR_FALLBACK = os.path.join(BASE_DATA_DIR_FALLBACK, 'labels')

# --- Helper Functions ---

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
                 # print(f"Inferred base data directory: {base_data_dir}") # Optional debug print
             # else: print("Warning: Could not robustly infer base data directory...")
    # else: print("Warning: Configuration file not found...")

    expected_paths = {
        LABELS_WINDOW_FILE_KEY: os.path.join(labels_dir, 'window_labels.csv'),
        SERVICE_EXPOSURE_FILE_KEY: os.path.join(labels_dir, 'service_exposure.csv'),
        FAULTS_FILE_KEY: os.path.join(base_data_dir, 'faults.csv'),
        ARCHITECTURE_PKL_KEY: os.path.join(base_data_dir, 'architecture.pkl')
    }

    final_paths = {}
    print("--- Resolved File Paths ---")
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
    print("---------------------------")
    return final_paths


def load_csv(file_path, file_key):
    """Loads a specific CSV file, converting timestamps."""
    if not file_path: return None
    print(f"Loading '{os.path.basename(file_path)}'...")
    try:
        df = pd.read_csv(file_path)
        print(f"-> Loaded {len(df)} entries.")
        for col in ['start_time', 'end_time', 'timestamp']:
             if col in df.columns:
                 try: df[col] = pd.to_datetime(df[col], errors='coerce')
                 except Exception as e: print(f"Warning: DateTime parse failed for {col}: {e}")
        return df
    except Exception as e:
        print(f"Error loading {os.path.basename(file_path)}: {e}")
        return None

def get_service_mapping():
    """Returns the fallback service ID->Name mapping."""
    # Simplified: Always use fallback since pickle loading is problematic
    print("Using fallback service ID->Name mapping based on documentation.")
    return {
        0: 'frontend_0', 1: 'frontend_1', 2: 'api_gateway', 3: 'backend_0', 4: 'backend_1',
        5: 'backend_2', 6: 'backend_3', 7: 'backend_4', 8: 'backend_5', 9: 'backend_6',
        10: 'backend_7', 11: 'database_0', 12: 'database_1', 13: 'database_2', 14: 'cache_0',
        15: 'cache_1', 16: 'message_queue_0', 17: 'message_queue_1', 18: 'auth_service', 19: 'logging'
    }

# --- Safely parse list-like strings ---
# Included ALL necessary helper functions here
def safe_parse_list_int(text):
    """Parses strings like '[0]' or '[1, 2]' into a list of integers."""
    try:
        if isinstance(text, str) and text.startswith('[') and text.endswith(']'):
            parsed_list = ast.literal_eval(text)
            return [int(item) for item in parsed_list]
        elif pd.isna(text):
             return []
        else: # Try converting directly if not a list string
             return [int(text)]
    except (ValueError, SyntaxError, TypeError):
        # Keep this warning for debugging list parsing issues
        # print(f"Warning: Could not parse integer list: {text}. Returning empty list.")
        return []

def safe_parse_first_item_int(text):
    """Parses strings like '[0]' into the integer 0."""
    try:
        if isinstance(text, str) and text.startswith('[') and text.endswith(']'):
            parsed_list = ast.literal_eval(text)
            return int(parsed_list[0]) if parsed_list else None # Try converting ID to int
        elif pd.isna(text):
            return None
        else:
            return int(text) # Assume direct int/str conversion possible
    except (ValueError, SyntaxError, IndexError, TypeError):
        # Keep this warning for debugging ID parsing issues
        # print(f"Warning: Could not parse fault ID: {text}. Returning None.")
        return None # Return None if any error occurs


def safe_parse_first_item_str(text):
    """Parses strings like '['stale_cache']' into 'stale_cache'."""
    try:
        if isinstance(text, str) and text.startswith('[') and text.endswith(']'):
            parsed_list = ast.literal_eval(text)
            return str(parsed_list[0]) if parsed_list else None
        elif pd.isna(text): return None
        else: return str(text)
    except (ValueError, SyntaxError, IndexError, TypeError):
        # print(f"Warning: Could not parse list item string: {text}. Using raw value.")
        return str(text) # Fallback

# --- Main Analysis ---

def main():
    print("--- Analyzing Injected Anomalies (Ground Truth Labels) ---")
    paths = get_config(CONFIG_PATH)
    service_mapping = get_service_mapping() # Directly use fallback

    print("-" * 60)

    # Load the label files
    df_window_labels = load_csv(paths.get(LABELS_WINDOW_FILE_KEY), LABELS_WINDOW_FILE_KEY)
    df_service_exposure = load_csv(paths.get(SERVICE_EXPOSURE_FILE_KEY), SERVICE_EXPOSURE_FILE_KEY)
    df_faults = load_csv(paths.get(FAULTS_FILE_KEY), FAULTS_FILE_KEY)

    print("-" * 60)

    if df_window_labels is None:
        print("CRITICAL ERROR: Cannot proceed without window labels file.")
        return

    # --- Step 1: Process Window Labels ---
    print("Processing window labels...")
    anomaly_windows = df_window_labels[df_window_labels['is_anomaly']].copy()

    # Use the corrected safe_parse_first_item_int function
    anomaly_windows['fault_id'] = anomaly_windows['fault_ids'].apply(safe_parse_first_item_int)
    anomaly_windows = anomaly_windows.dropna(subset=['fault_id']) # Remove rows where ID parsing failed
    if anomaly_windows.empty:
         print("CRITICAL ERROR: No valid anomaly windows found after parsing fault IDs.")
         return
    anomaly_windows['fault_id'] = anomaly_windows['fault_id'].astype(int) # Ensure integer type

    anomaly_windows['Fault_Type'] = anomaly_windows['fault_types'].apply(safe_parse_first_item_str)
    anomaly_windows['Category'] = anomaly_windows['fault_categories'].apply(safe_parse_first_item_str)

    # Aggregate per parsed fault_id
    anomaly_agg = anomaly_windows.groupby('fault_id').agg(
         Start_Time=('start_time', 'min'),
         End_Time=('end_time', 'max'),
         Fault_Type=('Fault_Type', 'first'),
         Category=('Category', 'first')
    ).reset_index() # fault_id is now integer index/column

    print(f"-> Aggregated {len(anomaly_agg)} unique anomalies from window labels.")

    # --- Step 2: Process Service Exposure ---
    affected_services_map = {} # {fault_id (int): [service_name1, ...]}
    if df_service_exposure is not None:
         print("Processing service exposure...")
         try:
            # Iterate through service exposure rows (one row per service)
            for index, row in df_service_exposure.iterrows():
                service_id = int(row['service_id'])
                service_name = service_mapping.get(service_id, f"ID_{service_id}")
                # Parse the list of fault IDs affecting this service using safe_parse_list_int
                fault_ids_for_service = safe_parse_list_int(row['fault_ids'])

                # Add this service to the map for each fault that affects it
                for fault_id in fault_ids_for_service:
                    # fault_id from safe_parse_list_int is already an integer
                    if fault_id not in affected_services_map:
                        affected_services_map[fault_id] = []
                    if service_name not in affected_services_map[fault_id]: # Avoid duplicates
                        affected_services_map[fault_id].append(service_name)

            # Sort the service lists within the map
            for fault_id in affected_services_map:
                affected_services_map[fault_id].sort()

            print("-> Successfully built fault_id -> [affected_service_names] map.")

         except Exception as e:
              print(f"Warning: Failed processing service exposure data: {e}. Affected services may be inaccurate.")
              affected_services_map = {} # Reset map on error
    else:
        print("Warning: Service exposure file missing or unloadable.")


    # Map affected services to the main summary table using the integer fault_id
    # This creates the 'Affected_Services_List' column containing lists or the error string
    anomaly_agg['Affected_Services_List'] = anomaly_agg['fault_id'].map(affected_services_map)
    anomaly_agg['Affected_Services_List'] = anomaly_agg['Affected_Services_List'].fillna('Exposure Info Missing/Error')


    # --- Step 3: Process Fault Descriptions ---
    description_map = {}
    if df_faults is not None:
         print("Processing fault descriptions...")
         try:
             # Ensure fault_id is integer
             df_faults['fault_id'] = pd.to_numeric(df_faults['fault_id'], errors='coerce')
             df_faults = df_faults.dropna(subset=['fault_id'])
             df_faults['fault_id'] = df_faults['fault_id'].astype(int)
             description_map = df_faults.set_index('fault_id')['description'].to_dict()
             print("-> Successfully processed fault descriptions.")
         except Exception as e:
              print(f"Warning: Failed processing fault descriptions data: {e}. Descriptions might be inaccurate.")
              description_map = {}
    else:
         print("Warning: Faults file missing or unloadable.")

    # Map descriptions to the main summary table
    anomaly_agg['Description'] = anomaly_agg['fault_id'].map(description_map)
    anomaly_agg['Description'] = anomaly_agg['Description'].fillna('Desc. Missing/Error')


    # --- Step 4: Display Final Table ---
    print("\n--- Summary of Injected Anomalies ---")

    # Create the string version for display directly IN a NEW column
    anomaly_agg['Affected_Services_Display'] = anomaly_agg['Affected_Services_List'].apply(
         lambda x: ', '.join(x) if isinstance(x, list) else str(x)
    )

    # Define the columns we want to display using the FINAL column names
    display_cols = ['fault_id', 'Fault_Type', 'Category', 'Start_Time', 'End_Time', 'Affected_Services_Display', 'Description']
    # Filter just in case any column wasn't created due to errors
    display_cols = [col for col in display_cols if col in anomaly_agg.columns]

    # Rename the display column header for clarity in the output
    display_df = anomaly_agg[display_cols].rename(columns={'Affected_Services_Display': 'Affected_Services'})

    # Set display options
    pd.set_option('display.max_colwidth', None)
    pd.set_option('display.width', 1000)      # Wider display if needed

    # Print using the final DataFrame and correct display columns
    print(display_df.sort_values(by='Start_Time').to_string(index=False))

    print("-" * 60)
    print("Analysis Complete. This table provides the ground truth for each anomaly.")


if __name__ == "__main__":
    main()

