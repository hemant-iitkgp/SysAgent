# src/main.py

import yaml
from src.data_tools import loader
# We are temporarily commenting out the anomaly detector as we focus on the agent
# from src.monitoring import anomaly_detector
from DUMP.react_agent import ReActAgent
from DUMP.tool_interface import ToolManager

def main():
    """
    Main function to run the Agentic RCA System.
    For now, it initializes the agent and runs a pre-defined test query.
    """
    print("=" * 50)
    print("      Starting Agentic Root Cause Analysis System")
    print("=" * 50)

    # Load configuration
    with open('config/settings.yaml', 'r') as f:
        config = yaml.safe_load(f)

    # --- Phase 1: Data Loading ---
    print("\n--- Loading and Pre-processing Datasets ---")
    datasets = loader.load_all_datasets(config['dataset_paths'])
    print("--- Dataset loading complete. ---")

    # --- Phase 2: Anomaly Detection is currently SKIPPED ---
    # We will manually provide tasks to the agent in this phase.
    
    # --- Phase 3: Interactive Diagnostic Agent ---
    print("\n--- Initializing Diagnostic Agent ---")
    tool_manager = ToolManager(datasets)
    agent = ReActAgent(tool_manager)

    print("\n--- Starting Manual Diagnostic Session ---")
    
    # This is our pre-defined test case to check the agent's tool-using ability.
    # The MockLLM is specifically scripted to handle this exact query.
    test_query = "what happened to the 'database_0' service around '2024-01-01 03:25:00'?"
    print(f"\nRunning test query: '{test_query}'\n")
    agent.run(test_query)

    # In the future, you can use this loop for a fully interactive session
    # print("\nType 'exit' to quit.")
    # while True:
    #     user_query = input("\nEnter your query for SysAgent: ")
    #     if user_query.lower() == 'exit':
    #         break
    #     agent.run(user_query)

    print("\n" + "=" * 50)
    print("      System Run Complete")
    print("=" * 50)


if __name__ == "__main__":
    main()
