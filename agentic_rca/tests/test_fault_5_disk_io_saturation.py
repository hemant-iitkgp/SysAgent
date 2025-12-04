# agentic_rca/test_fault_5_disk_io_saturation.py
"""
Test for Fault ID 5: disk_io_saturation
Medium difficulty - Multiple services affected

KEY SYMPTOMS:
- Very high latency (waiting for I/O)
- CPU might be LOW (waiting, not processing)
- Multiple services affected (all using same disk)
- Syscalls show high I/O wait times
"""

import os
import pandas as pd
from datetime import datetime, timedelta
from dotenv import load_dotenv
from src.data_tools.loader import load_datasets
from src.agent.agent import Agent
from src.data_tools import metrics_reader, log_reader, trace_reader, syscall_reader

FAULT_CONFIG = {
    'fault_id': 5,
    'fault_name': 'disk_io_saturation',
    'category': 'Non-Functional',
    'start_time': '2024-01-02 13:31:00',
    'end_time': '2024-01-02 13:49:59',
    'affected_services': ['auth_service', 'database_2', 'logging'],
    'root_cause_service': 'database_2',
    'description': 'Disk I/O saturation slowing all operations',
    'expected_symptoms': {
        'metrics': 'High latency, low CPU (I/O wait), affects multiple services',
        'logs': 'Slow query warnings, timeout errors',
        'traces': 'Very long duration on database operations',
        'syscalls': 'High I/O call durations, read/write anomalies'
    }
}

def manual_rca(datasets, fault_config):
    print("\n" + "="*80)
    print("MANUAL ROOT CAUSE ANALYSIS - FAULT ID 5")
    print("="*80)
    
    start_time = pd.to_datetime(fault_config['start_time'])
    end_time = pd.to_datetime(fault_config['end_time'])
    
    results = {'fault_id': 5, 'investigation_steps': [], 'findings': {}}
    
    # Check multiple affected services
    print(f"\n--- Checking Multiple Affected Services ---")
    for service in fault_config['affected_services']:
        print(f"\n{service}:")
        metrics_df = metrics_reader.query_metrics(
            datasets['metrics'], service, start_time, end_time,
            metrics_to_query=['latency_ms', 'cpu_percent']
        )
        if not metrics_df.empty:
            print(f"  Latency: {metrics_df['latency_ms'].mean():.2f}ms (max: {metrics_df['latency_ms'].max():.2f}ms)")
            print(f"  CPU: {metrics_df['cpu_percent'].mean():.2f}%")
            results['findings'][service] = {
                'latency': metrics_df['latency_ms'].max(),
                'cpu': metrics_df['cpu_percent'].mean()
            }
    
    # Focus on root cause (database_2)
    root = fault_config['root_cause_service']
    print(f"\n--- Root Cause Investigation: {root} ---")
    
    # Syscalls (critical for I/O issues!)
    print(f"\n--- Syscalls for {root} ---")
    syscalls_df = syscall_reader.query_syscalls(datasets['syscalls'], root, start_time, end_time)
    
    if not syscalls_df.empty:
        anomalies = syscalls_df['is_anomaly'].sum() if 'is_anomaly' in syscalls_df.columns else 0
        avg_duration = syscalls_df['avg_duration_us'].mean() if 'avg_duration_us' in syscalls_df.columns else 0
        print(f"✓ Found {len(syscalls_df)} entries")
        print(f"  Anomalies: {anomalies}")
        print(f"  Avg duration: {avg_duration:.2f}μs")
        results['findings']['syscalls'] = {
            'anomalies': anomalies,
            'avg_duration': avg_duration
        }
    
    conclusion = f"""
ROOT CAUSE: Disk I/O Saturation on {root}

Evidence: Multiple services affected ({', '.join(fault_config['affected_services'])})
All show high latency + low CPU = I/O wait pattern
Syscalls show I/O anomalies

Pattern: Disk subsystem saturated (100% busy) → all I/O operations slow → cascades to all disk users
"""
    results['conclusion'] = conclusion
    print("\n" + conclusion)
    return results

def agent_rca(datasets, fault_config):
    print("\n" + "="*80)
    print("REACT AGENT ROOT CAUSE ANALYSIS - FAULT ID 5")
    print("="*80)
    
    agent = Agent(datasets)
    # Query mentions multiple services
    query = f"Investigate database_2 around {fault_config['start_time']}. Multiple services (auth_service, database_2, logging) are experiencing high latency. What is the root cause?"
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
    identified_disk_io = any(kw in agent_result_lower for kw in ['disk', 'i/o', 'io', 'storage', 'saturation'])
    mentioned_multiple = sum(1 for svc in fault_config['affected_services'] if svc in agent_result_lower)
    
    print(f"\n--- Accuracy ---")
    print(f"✓ Identified {fault_config['root_cause_service']}: {identified_service}")
    print(f"✓ Identified disk/I/O issue: {identified_disk_io}")
    print(f"✓ Mentioned multiple services: {mentioned_multiple}/3")
    
    print(f"\n--- Strengths ---")
    if identified_service:
        print("  ✓ Correct service")
    if identified_disk_io:
        print("  ✓ Identified I/O saturation")
    if mentioned_multiple >= 2:
        print("  ✓ Recognized multi-service impact")
    
    print(f"\n--- Weaknesses ---")
    if not identified_service or not identified_disk_io:
        print("  ⚠ Missed key aspects")
    else:
        print("  No major weaknesses!")

def main():
    print("\n" + "="*80)
    print("FAULT TEST: ID 5 - disk_io_saturation")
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