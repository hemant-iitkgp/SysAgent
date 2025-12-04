# agentic_rca/main.py

import os
from dotenv import load_dotenv
from src.data_tools.loader import load_datasets
from src.agent.agent import Agent

def main():
    """
    Main function to run the SysAgent application.
    """
    load_dotenv()
    if not os.getenv("OPENAI_API_KEY"):
        print("Error: OPENAI_API_KEY not found in .env file.")
        return

    try:
        datasets = load_datasets(config_path='config/settings.yaml')
    except FileNotFoundError as e:
        print(f"Error loading datasets: {e}")
        return

    # Initialize the LangChain Agent, passing the loaded datasets
    sys_agent = Agent(datasets)

    print("\n--- LangChain SysAgent Initialized ---")
    print("Welcome! You can now ask SysAgent to investigate issues.")
    print("Type 'exit' to quit.")

    while True:
        user_query = input("\nYour request: ")
        if user_query.lower() == 'exit':
            break
        
        sys_agent.run(user_query)

if __name__ == "__main__":
    main()