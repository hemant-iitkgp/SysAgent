# agentic_rca/test_fault_8_thread_pool_exhaustion.py
"""
Test for Fault ID 8: thread_pool_exhaustion
Medium difficulty - Single service, clear symptoms

KEY SYMPTOMS:
- Very high latency (threads blocked/queuing)
- High error rate (timeouts, 503 errors)
- CPU might be LOW (threads waiting, not processing)
- Request queue builds up
"""

import os
import pandas as pd
from datetime import datetime, timedelta
from dotenv import load_dotenv
from src.data_tools.loader import load_datasets
from src.agent.agent import Agent
from src.data_tools import metrics_reader, log_reader, trace_reader, syscall_reader

FAULT_CONFIG = {
    'fault_id': 8,
    'fault_name': 'thread_pool_exhaustion',
    'category': 'Non-Functional',
    'start_time': '2024-01-02 17:16:00',
    'end_time': '2024-01-02 17:39:59',
    'affected_services': ['backend_2'],
    'root_cause_service': 'backend_2',
    'description': 'Thread pool exhaustion causing request queuing and timeouts',
    'expected_symptoms': {
        'metrics': 'Massive latency spike, high error_rate (503/timeout), request_rate may drop',
        'logs': 'Errors about "thread pool exhausted", "task queue full", timeout errors',
        'traces': 'Very long duration_ms, timeout errors on callers',
        'syscalls': 'May show waiting/blocking patterns'
    }
}

def manual_rca(datasets, fault_config):
    print("\n" + "="*80)
    print("MANUAL ROOT CAUSE ANALYSIS - FAULT ID 8")
    print("="*80)
    
    service = fault_config['root_cause_service']
    start_time = pd.to_datetime(fault_config['start_time'])
    end_time = pd.to_datetime(fault_config['end_time'])
    
    results = {
        'fault_id': fault_config['fault_id'],
        'service': service,
        'investigation_steps': [],
        'findings': {},
        'conclusion': ''
    }
    
    # STEP 1: Metrics
    print(f"\n--- STEP 1: Query Metrics for {service} ---")
    metrics_df = metrics_reader.query_metrics(
        datasets['metrics'], service, start_time, end_time,
        metrics_to_query=['latency_ms', 'error_rate', 'cpu_percent', 'request_rate']
    )
    
    if not metrics_df.empty:
        avg_latency = metrics_df['latency_ms'].mean()
        max_latency = metrics_df['latency_ms'].max()
        avg_error = metrics_df['error_rate'].mean()
        max_error = metrics_df['error_rate'].max()
        avg_cpu = metrics_df['cpu_percent'].mean()
        
        print(f"✓ Found {len(metrics_df)} entries")
        print(f"  - Avg latency: {avg_latency:.2f}ms, Max: {max_latency:.2f}ms")
        print(f"  - Avg error: {avg_error:.4f}, Max: {max_error:.4f}")
        print(f"  - Avg CPU: {avg_cpu:.2f}%")
        
        results['findings']['metrics'] = {
            'found': True,
            'max_latency': max_latency,
            'max_error': max_error,
            'avg_cpu': avg_cpu
        }
        results['investigation_steps'].append(f'Metrics: High latency {max_latency:.0f}ms')
    else:
        results['findings']['metrics'] = {'found': False}
    
    # STEP 2: Logs
    print(f"\n--- STEP 2: Search Logs ---")
    logs_df = log_reader.search_logs(datasets['logs'], service, start_time, end_time, level='ERROR')
    
    if not logs_df.empty:
        keywords = ['thread', 'pool', 'queue', 'timeout', 'exhausted', '503']
        matches = sum(logs_df['message'].str.contains(kw, case=False, na=False).sum() for kw in keywords)
        print(f"✓ Found {len(logs_df)} ERROR logs ({matches} thread/queue related)")
        results['findings']['logs'] = {'found': True, 'count': len(logs_df)}
    else:
        print("✗ No ERROR logs")
        results['findings']['logs'] = {'found': False}
    
    # STEP 3: Traces
    print(f"\n--- STEP 3: Query Traces ---")
    traces_df = trace_reader.query_traces(datasets['traces'], service, start_time, end_time, has_error=None)
    
    if not traces_df.empty:
        spans = traces_df[traces_df['service_name'] == service]
        print(f"✓ Found {len(spans)} spans, Avg duration: {spans['duration_ms'].mean():.2f}ms")
        results['findings']['traces'] = {'found': True}
    else:
        print("✗ No traces")
        results['findings']['traces'] = {'found': False}
    
    # STEP 4: Syscalls
    print(f"\n--- STEP 4: Query Syscalls ---")
    syscalls_df = syscall_reader.query_syscalls(datasets['syscalls'], service, start_time, end_time)
    
    if not syscalls_df.empty:
        anomalies = syscalls_df['is_anomaly'].sum() if 'is_anomaly' in syscalls_df.columns else 0
        print(f"✓ Found {len(syscalls_df)} entries, {anomalies} anomalies")
        results['findings']['syscalls'] = {'found': True, 'anomalies': anomalies}
    else:
        print("✗ No syscalls")
        results['findings']['syscalls'] = {'found': False}
    
    # Conclusion
    conclusion = f"""
ROOT CAUSE: Thread Pool Exhaustion in {service}

Evidence: High latency ({results['findings']['metrics'].get('max_latency', 0):.0f}ms), 
high errors, indicates all threads blocked/busy, new requests queuing.

Pattern: Threads waiting on I/O, locks, or slow downstream → pool exhausted → requests queue → timeouts
"""
    results['conclusion'] = conclusion
    print("\n" + conclusion)
    return results

def agent_rca(datasets, fault_config):
    print("\n" + "="*80)
    print("REACT AGENT ROOT CAUSE ANALYSIS - FAULT ID 8")
    print("="*80)
    
    agent = Agent(datasets)
    query = f"Investigate {fault_config['root_cause_service']} around {fault_config['start_time']}. Services are reporting severe slowness and timeout errors. What is the root cause?"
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
    
    print(f"\n--- Agent Result ---")
    print(agent_results['result'])
    
    agent_result_lower = agent_results['result'].lower()
    identified_service = fault_config['root_cause_service'] in agent_result_lower
    identified_thread_pool = any(kw in agent_result_lower for kw in ['thread', 'pool', 'exhausted', 'queuing'])
    
    print(f"\n--- Accuracy ---")
    print(f"✓ Identified {fault_config['root_cause_service']}: {identified_service}")
    print(f"✓ Identified thread pool issue: {identified_thread_pool}")
    
    print(f"\n--- Strengths ---")
    if identified_service:
        print("  ✓ Correct service")
    if identified_thread_pool:
        print("  ✓ Identified thread pool exhaustion")
    
    print(f"\n--- Weaknesses ---")
    if not identified_service or not identified_thread_pool:
        print("  ⚠ Missed key aspects")
    else:
        print("  No major weaknesses!")

def main():
    print("\n" + "="*80)
    print("FAULT TEST: ID 8 - thread_pool_exhaustion")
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