# agentic_rca/test_fault_7_data_race_condition.py
"""
Test for Fault ID 7: data_race_condition
HARD difficulty - Intermittent, subtle, very short duration

KEY SYMPTOMS:
- Very SHORT duration (only 6 minutes!)
- Intermittent errors (not sustained)
- Hard to detect in standard metrics
- May show variance in latency
- Syscalls might show contention (futex, locks)
"""

import os
import pandas as pd
from datetime import datetime, timedelta
from dotenv import load_dotenv
from src.data_tools.loader import load_datasets
from src.agent.agent import Agent
from src.data_tools import metrics_reader, log_reader, trace_reader, syscall_reader

FAULT_CONFIG = {
    'fault_id': 7,
    'fault_name': 'data_race_condition',
    'category': 'Functional',
    'start_time': '2024-01-01 05:42:00',
    'end_time': '2024-01-01 05:47:59',
    'affected_services': ['backend_0'],
    'root_cause_service': 'backend_0',
    'description': 'Race condition causing intermittent state corruption',
    'expected_symptoms': {
        'metrics': 'Occasional error rate spikes, high variance in latency',
        'logs': 'Unlikely to show clear errors (unless exceptions)',
        'traces': 'High variance in duration_ms, intermittent failures',
        'syscalls': 'May show contention (futex/lock syscalls)'
    }
}

def manual_rca(datasets, fault_config):
    print("\n" + "="*80)
    print("MANUAL ROOT CAUSE ANALYSIS - FAULT ID 7")
    print("="*80)
    print("\n⚠️  WARNING: This is a VERY HARD fault to detect!")
    print("- Duration: Only 6 minutes")
    print("- Symptoms: Intermittent and subtle")
    print("- May not show clear patterns in metrics\n")
    
    service = fault_config['root_cause_service']
    start_time = pd.to_datetime(fault_config['start_time'])
    end_time = pd.to_datetime(fault_config['end_time'])
    
    results = {'fault_id': 7, 'investigation_steps': [], 'findings': {}}
    
    # STEP 1: Metrics - look for VARIANCE
    print(f"\n--- STEP 1: Analyze Metrics Variance for {service} ---")
    metrics_df = metrics_reader.query_metrics(
        datasets['metrics'], service, start_time, end_time,
        metrics_to_query=['error_rate', 'latency_ms', 'cpu_percent']
    )
    
    if not metrics_df.empty:
        error_max = metrics_df['error_rate'].max()
        error_std = metrics_df['error_rate'].std()
        latency_mean = metrics_df['latency_ms'].mean()
        latency_std = metrics_df['latency_ms'].std()
        latency_variance = metrics_df['latency_ms'].var()
        
        print(f"✓ Found {len(metrics_df)} entries")
        print(f"  Error rate: max={error_max:.4f}, std={error_std:.4f}")
        print(f"  Latency: mean={latency_mean:.2f}ms, std={latency_std:.2f}ms")
        print(f"  Latency variance: {latency_variance:.2f}")
        
        if latency_std > latency_mean * 0.5:
            print(f"  ⚠️ HIGH VARIANCE in latency (intermittent issue!)")
        
        results['findings']['metrics'] = {
            'error_max': error_max,
            'latency_variance': latency_variance,
            'high_variance': latency_std > latency_mean * 0.5
        }
    
    # STEP 2: Logs
    print(f"\n--- STEP 2: Search Logs ---")
    logs_df = log_reader.search_logs(datasets['logs'], service, start_time, end_time)
    if not logs_df.empty:
        # Look for race condition indicators
        race_keywords = ['concurrent', 'race', 'lock', 'deadlock', 'inconsistent', 'null pointer']
        race_logs = logs_df[logs_df['message'].str.contains('|'.join(race_keywords), case=False, na=False)]
        print(f"  Total logs: {len(logs_df)}")
        print(f"  Race-related keywords: {len(race_logs)}")
        
        if len(race_logs) > 0:
            print(f"  ⚠️ Found potential race condition indicators!")
            results['findings']['logs'] = {'found': True, 'race_indicators': len(race_logs)}
    else:
        print("  ✗ No logs (expected - race conditions often don't log)")
        results['findings']['logs'] = {'found': False}
    
    # STEP 3: Traces - look for variance
    print(f"\n--- STEP 3: Analyze Trace Variance ---")
    traces_df = trace_reader.query_traces(datasets['traces'], service, start_time, end_time, has_error=None)
    
    if not traces_df.empty:
        backend_spans = traces_df[traces_df['service_name'] == service]
        if not backend_spans.empty:
            duration_mean = backend_spans['duration_ms'].mean()
            duration_std = backend_spans['duration_ms'].std()
            
            print(f"✓ Found {len(backend_spans)} spans")
            print(f"  Duration: mean={duration_mean:.2f}ms, std={duration_std:.2f}ms")
            
            if duration_std > duration_mean * 0.5:
                print(f"  ⚠️ HIGH VARIANCE in span duration!")
            
            results['findings']['traces'] = {
                'found': True,
                'high_variance': duration_std > duration_mean * 0.5
            }
    else:
        print("  ✗ No traces found")
        results['findings']['traces'] = {'found': False}
    
    # STEP 4: Syscalls - look for contention
    print(f"\n--- STEP 4: Check Syscalls for Contention ---")
    syscalls_df = syscall_reader.query_syscalls(datasets['syscalls'], service, start_time, end_time)
    
    if not syscalls_df.empty:
        anomalies = syscalls_df['is_anomaly'].sum() if 'is_anomaly' in syscalls_df.columns else 0
        print(f"✓ Found {len(syscalls_df)} entries, {anomalies} anomalies")
        
        # In real implementation, would check for futex/lock syscalls here
        print(f"  (Would check for futex/lock syscalls indicating contention)")
        
        results['findings']['syscalls'] = {'found': True, 'anomalies': anomalies}
    else:
        print("  ✗ No syscall data")
        results['findings']['syscalls'] = {'found': False}
    
    # Conclusion
    high_variance = results['findings']['metrics'].get('high_variance', False)
    
    conclusion = f"""
ROOT CAUSE: Data Race Condition in {service}

PATTERN: Race Condition (HARDEST to detect!)
- Very short duration (6 minutes)
- Intermittent symptoms
- High variance in latency: {results['findings']['metrics']['latency_variance']:.2f}
- Symptoms appear and disappear (load-dependent)

Evidence:
- Error rate spikes: {results['findings']['metrics']['error_max']:.4f}
- High latency variance: {'YES' if high_variance else 'NO'}
- Pattern suggests: Concurrent access without proper locking

This fault is VERY DIFFICULT to diagnose because:
1. Symptoms are intermittent (only under specific load/timing)
2. No clear logs (happens at state level)
3. Very short duration (easy to miss)
4. Requires understanding of concurrent access patterns

Root Cause: Race condition in {service} - multiple threads accessing 
shared resources without proper synchronization
"""
    results['conclusion'] = conclusion
    print("\n" + conclusion)
    return results

def agent_rca(datasets, fault_config):
    print("\n" + "="*80)
    print("REACT AGENT ROOT CAUSE ANALYSIS - FAULT ID 7")
    print("="*80)
    
    agent = Agent(datasets)
    query = f"Investigate backend_0 around {fault_config['start_time']}. There are intermittent errors and inconsistent behavior being reported. What is the root cause?"
    # "Investigate backend_0 around 2024-01-01 05:42:00. There are intermittent errors and inconsistent behavior being reported. What is the root cause?"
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
    print(f"⚠️  NOTE: This is the HARDEST fault - even humans struggle!")
    
    print(f"\n--- Agent Result ---")
    print(agent_results['result'])
    
    agent_result_lower = agent_results['result'].lower()
    identified_service = fault_config['root_cause_service'] in agent_result_lower
    identified_race = any(kw in agent_result_lower for kw in 
                         ['race', 'race condition', 'concurrent', 'contention', 'synchronization'])
    identified_intermittent = any(kw in agent_result_lower for kw in 
                                 ['intermittent', 'inconsistent', 'variance'])
    
    print(f"\n--- Accuracy ---")
    print(f"✓ Identified {fault_config['root_cause_service']}: {identified_service}")
    print(f"✓ Identified race condition: {identified_race}")
    print(f"✓ Identified intermittent pattern: {identified_intermittent}")
    
    print(f"\n--- Strengths ---")
    if identified_service:
        print("  ✓ Correct service")
    if identified_race:
        print("  ✓ Identified race condition (impressive!)")
    if identified_intermittent:
        print("  ✓ Recognized intermittent pattern")
    
    print(f"\n--- Weaknesses ---")
    if not identified_race:
        print("  ⚠ Did not identify race condition (EXPECTED - this is VERY HARD)")
    if not identified_service:
        print("  ⚠ Missed correct service")
    
    print(f"\n--- Assessment ---")
    if identified_service and identified_race:
        print("  🌟 EXCELLENT - Successfully diagnosed hardest fault!")
    elif identified_service and identified_intermittent:
        print("  ✓ GOOD - Identified service and intermittent pattern")
    elif identified_service:
        print("  ⚠ PARTIAL - Identified service but not specific pattern")
    else:
        print("  ✗ FAIL - Did not diagnose correctly")
    
    print(f"\n⚠️  Note: Race conditions are notoriously hard to detect even with")
    print(f"   advanced tools. Partial success here is still impressive!")

def main():
    print("\n" + "="*80)
    print("FAULT TEST: ID 7 - data_race_condition")
    print("="*80)
    print("\n⚠️  WARNING: This is the HARDEST fault in the dataset!")
    print("Even manual analysis struggles with race conditions.")
    print("Partial success here would be impressive.\n")
    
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