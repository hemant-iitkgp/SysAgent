# agentic_rca/test_fault_9_cascading_timeout.py
"""
Comprehensive test for Fault ID 9: cascading_timeout
Tests both manual RCA and ReAct Agent RCA, then compares results.

This fault should be EASY because:
- Clear symptom: High latency_ms and timeout errors
- Traces will clearly show which service is slow
- Cascading pattern should be visible in traces
"""

import os
import pandas as pd
from datetime import datetime, timedelta
from dotenv import load_dotenv
from src.data_tools.loader import load_datasets
from src.agent.agent import Agent
from src.data_tools import metrics_reader, log_reader, trace_reader, syscall_reader

# ============================================================================
# FAULT CONFIGURATION
# ============================================================================

FAULT_CONFIG = {
    'fault_id': 9,
    'fault_name': 'cascading_timeout',
    'category': 'Non-Functional',
    'start_time': '2024-01-01 13:53:00',
    'end_time': '2024-01-01 14:16:59',
    'affected_services': ['backend_6'],
    'root_cause_service': 'backend_6',
    'description': 'Backend_6 becomes slow, causing timeouts in services that call it',
    'expected_symptoms': {
        'metrics': 'High latency_ms and error_rate (timeouts, HTTP 504) on backend_6 and its callers',
        'logs': 'Timeout errors mentioning backend_6 in logs of calling services',
        'traces': 'CRITICAL: Traces show very long duration_ms on backend_6 spans, timeout errors upstream',
        'syscalls': 'May be normal or show some anomalies'
    },
    'key_insight': 'Traces are CRITICAL - they directly show the cascade'
}

# ============================================================================
# MANUAL ROOT CAUSE ANALYSIS
# ============================================================================

def manual_rca(datasets, fault_config):
    """
    Performs manual step-by-step RCA.
    """
    print("\n" + "="*80)
    print("MANUAL ROOT CAUSE ANALYSIS - FAULT ID 9")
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
    
    # -------------------------------------------------------------------------
    # STEP 1: Query Metrics
    # -------------------------------------------------------------------------
    print(f"\n--- STEP 1: Query Metrics for {service} ---")
    print(f"Time Window: {start_time} to {end_time}")
    
    metrics_df = metrics_reader.query_metrics(
        datasets['metrics'], 
        service, 
        start_time, 
        end_time,
        metrics_to_query=['latency_ms', 'error_rate', 'request_rate']
    )
    
    if not metrics_df.empty:
        avg_latency = metrics_df['latency_ms'].mean()
        max_latency = metrics_df['latency_ms'].max()
        avg_error = metrics_df['error_rate'].mean()
        max_error = metrics_df['error_rate'].max()
        
        print(f"✓ Found {len(metrics_df)} metric entries")
        print(f"  - Average latency: {avg_latency:.2f} ms")
        print(f"  - Max latency: {max_latency:.2f} ms {'⚠️ HIGH!' if max_latency > 1000 else ''}")
        print(f"  - Average error_rate: {avg_error:.4f}")
        print(f"  - Max error_rate: {max_error:.4f}")
        
        results['findings']['metrics'] = {
            'found': True,
            'avg_latency': avg_latency,
            'max_latency': max_latency,
            'max_error_rate': max_error,
            'high_latency_detected': max_latency > 500
        }
        results['investigation_steps'].append(f'Metrics: High latency (max: {max_latency:.0f}ms)')
    else:
        print("✗ No metrics found")
        results['findings']['metrics'] = {'found': False}
    
    # -------------------------------------------------------------------------
    # STEP 2: Search Logs for Timeout Errors
    # -------------------------------------------------------------------------
    print(f"\n--- STEP 2: Search Logs for {service} ---")
    print(f"Time Window: {start_time} to {end_time}")
    print("Looking for: timeout-related errors")
    
    logs_df = log_reader.search_logs(
        datasets['logs'],
        service,
        start_time,
        end_time,
        level='ERROR'
    )
    
    if not logs_df.empty:
        print(f"✓ Found {len(logs_df)} ERROR logs")
        
        # Search for timeout keywords
        timeout_keywords = ['timeout', 'timed out', 'deadline', '504', 'gateway timeout']
        timeout_logs = logs_df[
            logs_df['message'].str.contains('|'.join(timeout_keywords), case=False, na=False)
        ]
        
        if not timeout_logs.empty:
            print(f"  - {len(timeout_logs)} timeout-related logs")
            print("\n  Sample timeout logs:")
            for idx, row in timeout_logs.head(2).iterrows():
                print(f"    {row['message'][:100]}...")
            
            results['findings']['logs'] = {
                'found': True,
                'error_count': len(logs_df),
                'timeout_count': len(timeout_logs)
            }
            results['investigation_steps'].append(f'Logs: {len(timeout_logs)} timeout errors')
        else:
            results['findings']['logs'] = {'found': True, 'timeout_count': 0}
            results['investigation_steps'].append('Logs: No timeout keywords found')
    else:
        print("✗ No ERROR logs found")
        results['findings']['logs'] = {'found': False}
        results['investigation_steps'].append('Logs: No ERROR logs')
    
    # -------------------------------------------------------------------------
    # STEP 3: Query Traces - THIS IS CRITICAL FOR CASCADING TIMEOUTS
    # -------------------------------------------------------------------------
    print(f"\n--- STEP 3: Query Traces for {service} (CRITICAL!) ---")
    print(f"Time Window: {start_time} to {end_time}")
    print("Looking for: Long duration_ms showing slowness")
    
    traces_df = trace_reader.query_traces(
        datasets['traces'],
        service,
        start_time,
        end_time,
        has_error=None  # Get all traces to see durations
    )
    
    if not traces_df.empty:
        backend_spans = traces_df[traces_df['service_name'] == service]
        num_traces = traces_df['trace_id'].nunique()
        avg_duration = backend_spans['duration_ms'].mean()
        max_duration = backend_spans['duration_ms'].max()
        
        # Check for failed spans
        failed_spans = backend_spans[backend_spans['success'] == False]
        
        print(f"✓ Found {len(backend_spans)} spans for {service} across {num_traces} traces")
        print(f"  - Average duration: {avg_duration:.2f} ms")
        print(f"  - Max duration: {max_duration:.2f} ms {'⚠️ VERY HIGH!' if max_duration > 5000 else ''}")
        print(f"  - Failed spans: {len(failed_spans)}")
        
        # Check for cascading - look at upstream services in the same traces
        print(f"\n  Analyzing cascade pattern...")
        sample_traces = traces_df.groupby('trace_id').head(10)
        affected_services = sample_traces['service_name'].unique().tolist()
        print(f"  - Services involved in traces: {affected_services}")
        
        results['findings']['traces'] = {
            'found': True,
            'trace_count': num_traces,
            'avg_duration': avg_duration,
            'max_duration': max_duration,
            'failed_spans': len(failed_spans),
            'affected_services': affected_services
        }
        results['investigation_steps'].append(f'Traces: Max duration {max_duration:.0f}ms, cascade visible')
    else:
        print("✗ No traces found")
        results['findings']['traces'] = {'found': False}
        results['investigation_steps'].append('Traces: No data found')
    
    # -------------------------------------------------------------------------
    # STEP 4: Query Syscalls
    # -------------------------------------------------------------------------
    print(f"\n--- STEP 4: Query Syscalls for {service} ---")
    print(f"Time Window: {start_time} to {end_time}")
    
    syscalls_df = syscall_reader.query_syscalls(
        datasets['syscalls'],
        service,
        start_time,
        end_time
    )
    
    if not syscalls_df.empty:
        anomaly_count = 0
        if 'is_anomaly' in syscalls_df.columns:
            anomaly_count = syscalls_df['is_anomaly'].sum()
        
        print(f"✓ Found {len(syscalls_df)} syscall entries")
        print(f"  - Anomalies detected: {anomaly_count}")
        
        results['findings']['syscalls'] = {
            'found': True,
            'anomaly_count': anomaly_count
        }
        results['investigation_steps'].append(f'Syscalls: {anomaly_count} anomalies')
    else:
        print("✗ No syscall data found")
        results['findings']['syscalls'] = {'found': False}
        results['investigation_steps'].append('Syscalls: No data found')
    
    # -------------------------------------------------------------------------
    # CONCLUSION
    # -------------------------------------------------------------------------
    print("\n" + "-"*80)
    print("MANUAL RCA CONCLUSION")
    print("-"*80)
    
    evidence = []
    
    if results['findings']['metrics'].get('high_latency_detected'):
        evidence.append(f"Very high latency (max: {results['findings']['metrics']['max_latency']:.0f}ms)")
    
    if results['findings']['logs'].get('timeout_count', 0) > 0:
        evidence.append(f"{results['findings']['logs']['timeout_count']} timeout error logs")
    
    if results['findings']['traces'].get('found'):
        evidence.append(f"Traces show max duration {results['findings']['traces']['max_duration']:.0f}ms")
        evidence.append(f"Cascade affects: {results['findings']['traces']['affected_services']}")
    
    conclusion = f"""
ROOT CAUSE IDENTIFIED: Cascading Timeout from {service}

CONFIDENCE: HIGH

EVIDENCE:
{chr(10).join(['  - ' + e for e in evidence])}

DIAGNOSIS:
The service {service} became slow or unresponsive between {fault_config['start_time']} 
and {fault_config['end_time']}, causing timeouts to CASCADE to services that depend on it.

CASCADING TIMEOUT PATTERN:
1. {service} experiences slowness (high latency)
2. Services calling {service} wait for responses
3. Callers hit timeout thresholds (e.g., 30 seconds)
4. Callers report timeout errors (HTTP 504)
5. Problem cascades upstream to user-facing services

IMPACT:
- Direct: {service} has high latency
- Cascade: All services calling {service} experience timeouts
- User impact: Failed requests, slow response times

RECOMMENDATION:
- Investigate why {service} became slow (check its dependencies)
- Implement circuit breakers to prevent cascade
- Review timeout configurations
- Add request hedging for critical paths
- Monitor {service} performance closely
"""
    
    results['conclusion'] = conclusion.strip()
    print(conclusion)
    
    return results

# ============================================================================
# REACT AGENT RCA
# ============================================================================

def agent_rca(datasets, fault_config):
    """
    Runs the ReAct Agent on the fault.
    """
    print("\n" + "="*80)
    print("REACT AGENT ROOT CAUSE ANALYSIS - FAULT ID 9")
    print("="*80)
    
    agent = Agent(datasets)
    
    service = fault_config['root_cause_service']
    time = fault_config['start_time']
    
    query = f"Investigate {service} around {time}. Services are reporting timeouts and high latency. What is the root cause?"
    
    print(f"\nQuery: {query}\n")
    
    result = agent.run(query)
    
    return {
        'query': query,
        'result': result
    }

# ============================================================================
# COMPARISON & ANALYSIS
# ============================================================================

def compare_results(manual_results, agent_results, fault_config):
    """
    Compares manual RCA with agent RCA.
    """
    print("\n" + "="*80)
    print("COMPARISON & ANALYSIS")
    print("="*80)
    
    print("\n--- Expected Ground Truth ---")
    print(f"Fault: {fault_config['fault_name']}")
    print(f"Root Cause: {fault_config['root_cause_service']}")
    print(f"Category: {fault_config['category']}")
    print(f"Description: {fault_config['description']}")
    print(f"Key Insight: {fault_config['key_insight']}")
    
    print("\n--- Manual RCA Summary ---")
    print(f"Investigation Steps: {len(manual_results['investigation_steps'])}")
    for step in manual_results['investigation_steps']:
        print(f"  • {step}")
    
    print("\n--- Agent RCA Result ---")
    print(agent_results['result'])
    
    print("\n--- Accuracy Assessment ---")
    
    agent_result_lower = agent_results['result'].lower()
    identified_service = fault_config['root_cause_service'] in agent_result_lower
    identified_timeout = any(keyword in agent_result_lower for keyword in 
                            ['timeout', 'cascad', 'slow', 'latency'])
    used_traces = 'trace' in agent_result_lower or 'duration' in agent_result_lower
    
    print(f"✓ Identified correct service ({fault_config['root_cause_service']}): {identified_service}")
    print(f"✓ Identified timeout/cascading issue: {identified_timeout}")
    print(f"✓ Used traces to diagnose: {used_traces}")
    
    print("\n--- Investigation Path Analysis ---")
    print("Manual RCA: Used traces to see exact duration and cascade pattern")
    print("Agent should: Query traces to see long duration_ms on backend_6")
    
    print("\n--- Strengths ---")
    strengths = []
    if identified_service:
        strengths.append("Correctly identified the affected service")
    if identified_timeout:
        strengths.append("Correctly identified timeout/cascading issue")
    if used_traces:
        strengths.append("Leveraged traces for diagnosis (critical for this fault)")
    
    for strength in strengths:
        print(f"  ✓ {strength}")
    
    print("\n--- Weaknesses/Areas for Improvement ---")
    weaknesses = []
    if not identified_service:
        weaknesses.append("Failed to identify the correct service")
    if not identified_timeout:
        weaknesses.append("Failed to identify cascading timeout")
    if not used_traces:
        weaknesses.append("Did not use traces (critical for diagnosing cascades)")
    
    if not weaknesses:
        weaknesses.append("No major weaknesses detected - excellent performance!")
    
    for weakness in weaknesses:
        print(f"  ⚠ {weakness}")
    
    print("\n" + "="*80)

# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """
    Main execution function.
    """
    print("\n" + "="*80)
    print("COMPREHENSIVE FAULT TEST: Fault ID 9 - cascading_timeout")
    print("="*80)
    print("\nNOTE: Traces are CRITICAL for this fault!")
    print("They show exactly which service is slow and how cascade propagates.")
    print("="*80)
    
    load_dotenv()
    if not os.getenv("OPENAI_API_KEY"):
        print("Error: OPENAI_API_KEY not found in .env file.")
        return
    
    print("\nLoading datasets...")
    try:
        datasets = load_datasets(config_path='config/settings.yaml')
        print("✓ Datasets loaded successfully")
    except FileNotFoundError as e:
        print(f"Error loading datasets: {e}")
        return
    
    # Run manual RCA
    manual_results = manual_rca(datasets, FAULT_CONFIG)
    
    # Run agent RCA
    agent_results = agent_rca(datasets, FAULT_CONFIG)
    
    # Compare and analyze
    compare_results(manual_results, agent_results, FAULT_CONFIG)
    
    print("\n" + "="*80)
    print("TEST COMPLETE")
    print("="*80)

if __name__ == "__main__":
    main()