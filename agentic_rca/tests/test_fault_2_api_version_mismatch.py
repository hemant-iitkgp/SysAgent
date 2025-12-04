# agentic_rca/test_fault_2_api_version_mismatch.py
"""
Test for Fault ID 2: api_version_mismatch
Medium difficulty - Multiple services, 4xx errors

KEY SYMPTOMS:
- HTTP 4xx errors (400 Bad Request, 404, etc.)
- High error rate on services calling the API
- Logs mentioning schema/validation errors
- API service itself may look fine
"""

import os
import pandas as pd
from datetime import datetime, timedelta
from dotenv import load_dotenv
from src.data_tools.loader import load_datasets
from src.agent.agent import Agent
from src.data_tools import metrics_reader, log_reader, trace_reader, syscall_reader

FAULT_CONFIG = {
    'fault_id': 2,
    'fault_name': 'api_version_mismatch',
    'category': 'Functional',
    'start_time': '2024-01-01 05:24:00',
    'end_time': '2024-01-01 05:36:59',
    'affected_services': ['auth_service', 'backend_6', 'database_1', 'database_2'],
    'root_cause_service': 'backend_6',
    'description': 'API version incompatibility causing validation failures',
    'expected_symptoms': {
        'metrics': 'High error_rate (HTTP 4xx), on callers of backend_6',
        'logs': 'Errors: "API call failed", "schema validation", "unexpected format", 4xx codes',
        'traces': 'Failed API calls with 4xx status codes',
        'syscalls': 'May be normal'
    }
}

def manual_rca(datasets, fault_config):
    print("\n" + "="*80)
    print("MANUAL ROOT CAUSE ANALYSIS - FAULT ID 2")
    print("="*80)
    
    start_time = pd.to_datetime(fault_config['start_time'])
    end_time = pd.to_datetime(fault_config['end_time'])
    
    results = {'fault_id': 2, 'investigation_steps': [], 'findings': {}}
    
    # Check all affected services
    print(f"\n--- Checking Affected Services ---")
    for service in fault_config['affected_services']:
        print(f"\n{service}:")
        metrics_df = metrics_reader.query_metrics(
            datasets['metrics'], service, start_time, end_time,
            metrics_to_query=['error_rate']
        )
        if not metrics_df.empty:
            max_error = metrics_df['error_rate'].max()
            print(f"  Max error rate: {max_error:.4f}")
            results['findings'][service] = {'error_rate': max_error}
    
    # Focus on root cause (backend_6)
    root = fault_config['root_cause_service']
    print(f"\n--- Root Cause: {root} ---")
    
    # Logs are key for API mismatch!
    print(f"\n--- Logs for affected services ---")
    for service in ['auth_service', 'backend_6']:
        logs_df = log_reader.search_logs(datasets['logs'], service, start_time, end_time, level='ERROR')
        if not logs_df.empty:
            api_keywords = ['api', 'schema', 'validation', 'format', '400', '404', 'version']
            matches = sum(logs_df['message'].str.contains(kw, case=False, na=False).sum() for kw in api_keywords)
            print(f"{service}: {len(logs_df)} ERRORs ({matches} API-related)")
    
    # Traces
    print(f"\n--- Traces for {root} ---")
    traces_df = trace_reader.query_traces(datasets['traces'], root, start_time, end_time, has_error=True)
    if not traces_df.empty:
        print(f"✓ Found {traces_df['trace_id'].nunique()} failed traces")
        results['findings']['traces'] = {'found': True}
    else:
        print("✗ No failed traces")
    
    conclusion = f"""
ROOT CAUSE: API Version Mismatch in {root}

Evidence:
- Multiple services calling {root} show high error rates
- 4xx HTTP errors (client errors) indicate incompatibility
- Logs mention API/schema/validation failures

Pattern: {root} updated API → callers use old API format → server rejects with 4xx → 
callers retry → high error rate

This is a COMPATIBILITY issue, not a performance issue.
"""
    results['conclusion'] = conclusion
    print("\n" + conclusion)
    return results

def agent_rca(datasets, fault_config):
    print("\n" + "="*80)
    print("REACT AGENT ROOT CAUSE ANALYSIS - FAULT ID 2")
    print("="*80)
    
    agent = Agent(datasets)
    query = f"Investigate backend_6 around {fault_config['start_time']}. Multiple services (auth_service, backend_6, database_1, database_2) are reporting API call failures and high error rates. What is the root cause?"
    print(f"\nQuery: {query}\n")
    result = agent.run(query)
    return {'query': query, 'result': result}

def compare_results(manual_results, agent_results, fault_config):
    print("\n" + "="*80)
    print("COMPARISON & ANALYSIS")
    print("="*80)
    
    print(f"\n--- Ground Truth ---")
    print(f"Fault: {fault_config['fault_name']}")
    print(f"Root: {fault_config['root_cause_service']}")
    print(f"Affected: {fault_config['affected_services']}")
    
    print(f"\n--- Agent Result ---")
    print(agent_results['result'])
    
    agent_result_lower = agent_results['result'].lower()
    identified_service = fault_config['root_cause_service'] in agent_result_lower
    identified_api_issue = any(kw in agent_result_lower for kw in ['api', 'version', 'mismatch', 'compatibility', 'schema', '4xx', '400'])
    
    print(f"\n--- Accuracy ---")
    print(f"✓ Identified {fault_config['root_cause_service']}: {identified_service}")
    print(f"✓ Identified API/version issue: {identified_api_issue}")
    
    print(f"\n--- Strengths ---")
    if identified_service:
        print("  ✓ Correct service")
    if identified_api_issue:
        print("  ✓ Identified API compatibility issue")
    
    print(f"\n--- Weaknesses ---")
    if not identified_service or not identified_api_issue:
        print("  ⚠ Missed key aspects")
    else:
        print("  No major weaknesses!")

def main():
    print("\n" + "="*80)
    print("FAULT TEST: ID 2 - api_version_mismatch")
    print("="*80)
    
    load_dotenv()
    if not os.getenv("OPENAI_API_KEY"):
        print("Error: OPENAI_API_KEY not found")
        return
    
    print("\nLoading datasets...")
    datasets = load_datasets(config_path='config/settings.yaml')
    print("✓ Loaded\n")
    
    manual_results = manual_rca(datasets, FAULT_CONFIG)
    agent_results = agent_rca(datasets, FAULT_CONFIG)
    compare_results(manual_results, agent_results, FAULT_CONFIG)
    
    print("\n" + "="*80)
    print("TEST COMPLETE")
    print("="*80)

if __name__ == "__main__":
    main()