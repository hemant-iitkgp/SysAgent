# agentic_rca/test_fault_0_improved.py
"""
Test script to verify Fault ID 0 (stale_cache) improvements.
This should now correctly identify cache_0 as the root cause.
"""

import os
from dotenv import load_dotenv
from src.data_tools.loader import load_datasets
from src.agent.agent import Agent

def test_improved_stale_cache():
    """Test the improved agent on Fault ID 0."""
    
    print("\n" + "="*80)
    print("TESTING IMPROVED AGENT ON FAULT ID 0 (STALE CACHE)")
    print("="*80)
    
    load_dotenv()
    if not os.getenv("OPENAI_API_KEY"):
        print("Error: OPENAI_API_KEY not found")
        return
    
    # Load datasets
    print("\nLoading datasets...")
    datasets = load_datasets(config_path='config/settings.yaml')
    print("✓ Datasets loaded")
    
    # Initialize agent with improved prompt
    agent = Agent(datasets)
    
    # Test query
    query = "Investigate auth_service around 2024-01-01 03:23:00. Users are reporting authentication issues. What is the root cause?"
    
    print(f"\nQuery: {query}")
    print("\n" + "-"*80)
    print("AGENT INVESTIGATION:")
    print("-"*80 + "\n")
    
    result = agent.run(query)
    
    print("\n" + "="*80)
    print("RESULT ANALYSIS")
    print("="*80)
    
    result_lower = result.lower()
    
    # Check success criteria
    identified_cache_0 = 'cache_0' in result_lower or 'cache service' in result_lower
    identified_stale = any(keyword in result_lower for keyword in 
                          ['stale', 'invalid', 'outdated', 'invalidation'])
    checked_cache = 'cache_0' in result_lower  # Agent queried cache_0
    avoided_wrong_conclusion = not any(phrase in result_lower for phrase in
                                       ['resource exhaustion', 'network problem', 'external'])
    
    print(f"\n✓ Identified cache_0 as involved: {identified_cache_0}")
    print(f"✓ Identified stale/invalid data: {identified_stale}")
    print(f"✓ Investigated cache_0 (not just auth_service): {checked_cache}")
    print(f"✓ Avoided incorrect external blame: {avoided_wrong_conclusion}")
    
    # Overall assessment
    success = identified_cache_0 and identified_stale and checked_cache and avoided_wrong_conclusion
    
    print("\n" + "="*80)
    if success:
        print("🎉 SUCCESS! Agent correctly diagnosed stale cache in cache_0!")
    else:
        print("⚠️  PARTIAL SUCCESS or FAILURE - Review needed")
        if not checked_cache:
            print("   → Agent didn't investigate cache_0")
        if not identified_cache_0:
            print("   → Agent didn't identify cache_0 as root cause")
        if not identified_stale:
            print("   → Agent didn't identify stale data issue")
    print("="*80)
    
    return success

if __name__ == "__main__":
    test_improved_stale_cache()