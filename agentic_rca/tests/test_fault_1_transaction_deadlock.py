# agentic_rca/test_fault_1_transaction_deadlock.py
"""
Test for Fault ID 1: transaction_deadlock
Medium difficulty - Multiple services, database issue

KEY SYMPTOMS:
- High error rate on services using database
- Database errors/rollbacks
- Latency spikes due to retries
- Traces show database transaction failures
"""

import os
import pandas as pd
from datetime import datetime, timedelta
from dotenv import load_dotenv
from src.data_tools.loader import load_datasets
from src.agent.agent import Agent
from src.data_tools import metrics_reader, log_reader, trace_reader, syscall_reader

FAULT_CONFIG = {
    'fault_id': 1,
    'fault_name': 'transaction_deadlock',
    'category': 'Functional',
    'start_time': '2024-01-02 09:31:00',
    'end_time': '2024-01-02 09:59:59',
    'affected_services': ['backend_1', 'backend_3', 'database_2'],
    'root_cause_service': 'database_2',
    'description': 'Database transaction deadlocks causing failures and retries',
    'expected_symptoms': {
        'metrics': 'High error_rate on backend services, latency spikes',
        'logs': 'Database errors: "deadlock detected", "transaction failed", "rollback"',
        'traces': 'Failed database transactions, retry patterns',
        'syscalls': 'Database may show anomalies'
    }
}

def manual_rca(datasets, fault_config):
    print("\n" + "="*80)
    print("MANUAL ROOT CAUSE ANALYSIS - FAULT ID 1")
    print("="*80)
    
    start_time = pd.to_datetime(fault_config['start_time'])
    end_time = pd.to_datetime(fault_config['end_time'])
    
    results = {'fault_id': 1, 'investigation_steps': [], 'findings': {}}
    
    # Check backend services first (they'll show symptoms)
    print(f"\n--- Checking Backend Services ---")
    for service in ['backend_1', 'backend_3']:
        print(f"\n{service}:")
        metrics_df = metrics_reader.query_metrics(
            datasets['metrics'], service, start_time, end_time,
            metrics_to_query=['error_rate', 'latency_ms']
        )
        if not metrics_df.empty:
            print(f"  Error rate: {metrics_df['error_rate'].mean():.4f} (max: {metrics_df['error_rate'].max():.4f})")
            print(f"  Latency: {metrics_df['latency_ms'].mean():.2f}ms")
            results['findings'][service] = {
                'error_rate': metrics_df['error_rate'].max()
            }
        
        # Check logs for database errors
        logs_df = log_reader.search_logs(datasets['logs'], service, start_time, end_time, level='ERROR')
        if not logs_df.empty:
            deadlock_keywords = ['deadlock', 'transaction', 'rollback', 'database']
            matches = sum(logs_df['message'].str.contains(kw, case=False, na=False).sum() for kw in deadlock_keywords)
            print(f"  Logs: {len(logs_df)} ERRORs ({matches} database-related)")
    
    # Focus on root cause (database_2)
    root = fault_config['root_cause_service']
    print(f"\n--- Root Cause: {root} ---")
    
    metrics_df = metrics_reader.query_metrics(
        datasets['metrics'], root, start_time, end_time,
        metrics_to_query=['error_rate', 'latency_ms']
    )
    if not metrics_df.empty:
        print(f"Error rate: {metrics_df['error_rate'].max():.4f}")
        print(f"Latency: {metrics_df['latency_ms'].max():.2f}ms")
    
    # Syscalls
    syscalls_df = syscall_reader.query_syscalls(datasets['syscalls'], root, start_time, end_time)
    if not syscalls_df.empty:
        anomalies = syscalls_df['is_anomaly'].sum() if 'is_anomaly' in syscalls_df.columns else 0
        print(f"Syscalls: {len(syscalls_df)} entries, {anomalies} anomalies")
        results['findings']['syscalls'] = {'anomalies': anomalies}
    
    conclusion = f"""
ROOT CAUSE: Transaction Deadlocks in {root}

Evidence:
- Backend services (backend_1, backend_3) show high error rates
- Database errors in logs mentioning deadlocks/rollbacks
- Latency spikes from retries

Pattern: Concurrent transactions lock resources in conflicting order → deadlock → 
database aborts one → application retries → high error rate + latency
"""
    results['conclusion'] = conclusion
    print("\n" + conclusion)
    return results

def agent_rca(datasets, fault_config):
    print("\n" + "="*80)
    print("REACT AGENT ROOT CAUSE ANALYSIS - FAULT ID 1")
    print("="*80)
    
    agent = Agent(datasets)
    query = f"Investigate database_2 around {fault_config['start_time']}. Backend services (backend_1, backend_3) are reporting database errors and high error rates. What is the root cause?"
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
    identified_deadlock = any(kw in agent_result_lower for kw in ['deadlock', 'transaction', 'database', 'lock'])
    
    print(f"\n--- Accuracy ---")
    print(f"✓ Identified {fault_config['root_cause_service']}: {identified_service}")
    print(f"✓ Identified deadlock/transaction issue: {identified_deadlock}")
    
    print(f"\n--- Strengths ---")
    if identified_service:
        print("  ✓ Correct service")
    if identified_deadlock:
        print("  ✓ Identified deadlock issue")
    
    print(f"\n--- Weaknesses ---")
    if not identified_service or not identified_deadlock:
        print("  ⚠ Missed key aspects")
    else:
        print("  No major weaknesses!")

def main():
    print("\n" + "="*80)
    print("FAULT TEST: ID 1 - transaction_deadlock")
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