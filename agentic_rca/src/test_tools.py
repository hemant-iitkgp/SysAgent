# This script is for manually testing our tools without involving the AI.
# It ensures our data loading and tool functions are working correctly.

from src.data_tools.loader import load_datasets
from src.agent.tools import Toolbelt

def run_manual_test():
    """
    Loads data and allows us to call a tool function directly.
    """
    # --- 1. Load Data ---
    # This uses your existing loader and the settings.yaml file.
    datasets = load_datasets(config_path='config/settings.yaml')
    if not datasets:
        print("Could not load datasets. Aborting test.")
        return

    # --- 2. Initialize the Toolbelt ---
    # This makes all our data and tools available.
    toolbelt = Toolbelt(datasets)

    # --- 3. Manually Call a Tool ---
    # Here, we are acting as the agent. We decide which tool to call
    # and what inputs to provide.
    
    print("\n--- Starting Manual Tool Test ---")
    
    # Example: Let's test the 'search_logs' tool
    service = "database_service"
    start = "2024-01-01 12:00:00"
    end = "2024-01-01 12:02:00"
    log_level = "ERROR"
    
    # Execute the tool directly
    # result = toolbelt.search_logs.invoke({
    #     "service_name"=service,
    #     "start_time"=start,
    #     "end_time"=end,
    #     "level"=log_level
    # })
    result = toolbelt.search_logs.invoke({
        "service_name": service,
        "start_time": start,
        "end_time": end,
        "level": log_level,
    })
    
    print("\n--- Tool Result ---")
    print(result)
    print("\n--- Manual Test Complete ---")


if __name__ == '__main__':
    run_manual_test()

