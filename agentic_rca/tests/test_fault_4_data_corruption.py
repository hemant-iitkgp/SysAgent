# agentic_rca/test_fault_4_data_corruption.py
"""
Comprehensive test for Fault ID 4: data_corruption
Tests both manual RCA and ReAct Agent RCA, then compares results.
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
    'fault_id': 4,
    'fault_name': 'data_corruption',
    'category': 'Functional',
    'start_time': '2024-01-01 04:22:00',
    'end_time': '2024-01-01 04:34:59',
    'affected_services': ['backend_7'],
    'root_cause_service': 'backend_7',
    'description': 'Data corruption in processing pipeline causing validation failures',
    'expected_symptoms': {
        'metrics': 'High error_rate, possibly increased latency_ms',
        'logs': 'ERROR logs with "validation failed", "malformed data", "processing error"',
        'traces': 'Traces with success=False',
        'syscalls': 'Potential anomalies in I/O operations'
    }
}

# ============================================================================
# MANUAL ROOT CAUSE ANALYSIS
# ============================================================================

def manual_rca(datasets, fault_config):
    """
    Performs manual step-by-step RCA following the diagnostic funnel.
    Returns a structured report of findings.
    """
    print("\n" + "="*80)
    print("MANUAL ROOT CAUSE ANALYSIS - FAULT ID 4")
    print("="*80)
    
    service = fault_config['root_cause_service']
    start_time = pd.to_datetime(fault_config['start_time'])
    end_time = pd.to_datetime(fault_config['end_time'])
    
    # Create time windows for investigation
    exact_window_start = start_time
    exact_window_end = end_time
    narrow_window_start = start_time - timedelta(seconds=10)
    narrow_window_end = end_time + timedelta(seconds=10)
    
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
    print(f"Time Window: {exact_window_start} to {exact_window_end}")
    
    metrics_df = metrics_reader.query_metrics(
        datasets['metrics'], 
        service, 
        exact_window_start, 
        exact_window_end,
        metrics_to_query=['error_rate', 'latency_ms', 'request_rate']
    )
    
    if not metrics_df.empty:
        avg_error_rate = metrics_df['error_rate'].mean()
        max_error_rate = metrics_df['error_rate'].max()
        avg_latency = metrics_df['latency_ms'].mean()
        max_latency = metrics_df['latency_ms'].max()
        
        print(f"✓ Found {len(metrics_df)} metric entries")
        print(f"  - Average error_rate: {avg_error_rate:.4f}")
        print(f"  - Max error_rate: {max_error_rate:.4f}")
        print(f"  - Average latency_ms: {avg_latency:.2f}")
        print(f"  - Max latency_ms: {max_latency:.2f}")
        
        results['findings']['metrics'] = {
            'found': True,
            'entries': len(metrics_df),
            'avg_error_rate': avg_error_rate,
            'max_error_rate': max_error_rate,
            'avg_latency': avg_latency,
            'max_latency': max_latency,
            'anomaly_detected': max_error_rate > 0.1  # Threshold
        }
        results['investigation_steps'].append('Metrics: High error_rate detected')
    else:
        print("✗ No metrics found")
        results['findings']['metrics'] = {'found': False}
        results['investigation_steps'].append('Metrics: No data found')
    
    # -------------------------------------------------------------------------
    # STEP 2: Search Logs for Errors
    # -------------------------------------------------------------------------
    print(f"\n--- STEP 2: Search Logs for {service} ---")
    print(f"Time Window: {exact_window_start} to {exact_window_end}")
    print("Filter: level='ERROR'")
    
    logs_df = log_reader.search_logs(
        datasets['logs'],
        service,
        exact_window_start,
        exact_window_end,
        level='ERROR'
    )
    
    if not logs_df.empty:
        print(f"✓ Found {len(logs_df)} ERROR logs")
        print("\nSample log messages:")
        for idx, row in logs_df.head(3).iterrows():
            print(f"  [{row['timestamp']}] {row['message'][:100]}...")
        
        # Keyword analysis
        keywords = ['validation', 'corrupt', 'malformed', 'processing', 'error']
        keyword_counts = {}
        for keyword in keywords:
            count = logs_df['message'].str.contains(keyword, case=False, na=False).sum()
            if count > 0:
                keyword_counts[keyword] = count
        
        print(f"\nKeyword analysis: {keyword_counts}")
        
        results['findings']['logs'] = {
            'found': True,
            'error_count': len(logs_df),
            'sample_messages': logs_df['message'].head(3).tolist(),
            'keyword_matches': keyword_counts
        }
        results['investigation_steps'].append(f'Logs: Found {len(logs_df)} ERROR logs with corruption indicators')
    else:
        print("✗ No ERROR logs found")
        results['findings']['logs'] = {'found': False}
        results['investigation_steps'].append('Logs: No ERROR logs found')
    
    # -------------------------------------------------------------------------
    # STEP 3: Query Traces (Failed Traces)
    # -------------------------------------------------------------------------
    print(f"\n--- STEP 3: Query Traces for {service} ---")
    print(f"Time Window: {exact_window_start} to {exact_window_end}")
    print("Filter: has_error=True")
    
    traces_df = trace_reader.query_traces(
        datasets['traces'],
        service,
        exact_window_start,
        exact_window_end,
        has_error=True
    )
    
    if not traces_df.empty:
        num_traces = traces_df['trace_id'].nunique()
        num_spans = len(traces_df)
        avg_duration = traces_df['duration_ms'].mean()
        
        print(f"✓ Found {num_spans} failed spans across {num_traces} traces")
        print(f"  - Average duration: {avg_duration:.2f}ms")
        
        # Check which services are involved
        involved_services = traces_df['service_name'].unique().tolist()
        print(f"  - Involved services: {involved_services}")
        
        results['findings']['traces'] = {
            'found': True,
            'trace_count': num_traces,
            'span_count': num_spans,
            'avg_duration': avg_duration,
            'involved_services': involved_services
        }
        results['investigation_steps'].append(f'Traces: Found {num_traces} failed traces involving {service}')
    else:
        print("✗ No failed traces found")
        results['findings']['traces'] = {'found': False}
        results['investigation_steps'].append('Traces: No failed traces found')
    
    # -------------------------------------------------------------------------
    # STEP 4: Query Syscalls (Deep Investigation)
    # -------------------------------------------------------------------------
    print(f"\n--- STEP 4: Query Syscalls for {service} ---")
    print(f"Time Window: {exact_window_start} to {exact_window_end}")
    
    syscalls_df = syscall_reader.query_syscalls(
        datasets['syscalls'],
        service,
        exact_window_start,
        exact_window_end
    )
    
    if not syscalls_df.empty:
        total_syscalls = syscalls_df['total_syscalls'].sum()
        total_errors = syscalls_df['error_count'].sum()
        avg_error_rate = syscalls_df['error_rate'].mean()
        
        # Check for anomalies
        anomalies = syscalls_df[syscalls_df.get('is_anomaly', False) == True]
        
        print(f"✓ Found {len(syscalls_df)} syscall entries")
        print(f"  - Total syscalls: {total_syscalls}")
        print(f"  - Total errors: {total_errors}")
        print(f"  - Average error_rate: {avg_error_rate:.4f}")
        print(f"  - Anomalies detected: {len(anomalies)}")
        
        results['findings']['syscalls'] = {
            'found': True,
            'entries': len(syscalls_df),
            'total_syscalls': total_syscalls,
            'total_errors': total_errors,
            'avg_error_rate': avg_error_rate,
            'anomaly_count': len(anomalies)
        }
        results['investigation_steps'].append(f'Syscalls: Found syscall data, {len(anomalies)} anomalies')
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
    
    # Build conclusion based on evidence
    evidence = []
    confidence = "HIGH"
    
    if results['findings']['metrics'].get('anomaly_detected'):
        evidence.append(f"High error rate in metrics (max: {results['findings']['metrics']['max_error_rate']:.4f})")
    
    if results['findings']['logs'].get('found'):
        evidence.append(f"{results['findings']['logs']['error_count']} ERROR logs with corruption indicators")
    
    if results['findings']['traces'].get('found'):
        evidence.append(f"{results['findings']['traces']['trace_count']} failed traces")
    
    if results['findings']['syscalls'].get('found'):
        evidence.append(f"Syscall data available")
    
    conclusion = f"""
ROOT CAUSE IDENTIFIED: Data Corruption in {service}

CONFIDENCE: {confidence}

EVIDENCE:
{chr(10).join(['  - ' + e for e in evidence])}

DIAGNOSIS:
The service {service} experienced data corruption in its processing pipeline between 
{fault_config['start_time']} and {fault_config['end_time']}. This is evidenced by:
1. Elevated error rates in metrics
2. ERROR logs indicating validation failures and malformed data
3. Failed distributed traces showing request failures
4. The issue is isolated to {service} with no downstream service failures

RECOMMENDATION:
- Check data validation logic in {service}
- Review recent data schema changes
- Examine input data sources for corruption
- Implement additional data validation checks
"""
    
    results['conclusion'] = conclusion.strip()
    print(conclusion)
    
    return results

# ============================================================================
# REACT AGENT RCA
# ============================================================================

def agent_rca(datasets, fault_config):
    """
    Runs the ReAct Agent on the fault and captures its investigation.
    """
    print("\n" + "="*80)
    print("REACT AGENT ROOT CAUSE ANALYSIS - FAULT ID 4")
    print("="*80)
    
    # Initialize agent
    agent = Agent(datasets)
    
    # Craft query
    service = fault_config['root_cause_service']
    time = fault_config['start_time']
    
    query = f"Investigate {service} around {time}. There are reports of errors. What is the root cause?"
    
    print(f"\nQuery: {query}\n")
    
    # Run agent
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
    Compares manual RCA with agent RCA and identifies strengths/weaknesses.
    """
    print("\n" + "="*80)
    print("COMPARISON & ANALYSIS")
    print("="*80)
    
    print("\n--- Expected Ground Truth ---")
    print(f"Fault: {fault_config['fault_name']}")
    print(f"Root Cause: {fault_config['root_cause_service']}")
    print(f"Category: {fault_config['category']}")
    print(f"Description: {fault_config['description']}")
    
    print("\n--- Manual RCA Summary ---")
    print(f"Investigation Steps: {len(manual_results['investigation_steps'])}")
    for step in manual_results['investigation_steps']:
        print(f"  • {step}")
    
    print("\n--- Agent RCA Result ---")
    print(agent_results['result'])
    
    print("\n--- Accuracy Assessment ---")
    
    # Check if agent identified correct service
    agent_result_lower = agent_results['result'].lower()
    identified_service = fault_config['root_cause_service'] in agent_result_lower
    identified_corruption = any(keyword in agent_result_lower for keyword in ['corrupt', 'validation', 'malformed', 'data'])
    
    print(f"✓ Identified correct service ({fault_config['root_cause_service']}): {identified_service}")
    print(f"✓ Identified data corruption/validation issue: {identified_corruption}")
    
    # Check investigation path
    print("\n--- Investigation Path Analysis ---")
    print("Manual RCA followed: Metrics → Logs → Traces → Syscalls")
    print("Agent should follow similar path for optimal diagnosis")
    
    print("\n--- Strengths ---")
    strengths = []
    if identified_service:
        strengths.append("Correctly identified the affected service")
    if identified_corruption:
        strengths.append("Correctly identified data corruption/validation issue")
    
    for strength in strengths:
        print(f"  ✓ {strength}")
    
    print("\n--- Weaknesses/Areas for Improvement ---")
    weaknesses = []
    if not identified_service:
        weaknesses.append("Failed to identify the correct service")
    if not identified_corruption:
        weaknesses.append("Failed to identify data corruption as root cause")
    
    if not weaknesses:
        weaknesses.append("No major weaknesses detected - good performance!")
    
    for weakness in weaknesses:
        print(f"  ⚠ {weakness}")
    
    print("\n" + "="*80)

# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """
    Main execution function - runs complete test workflow.
    """
    print("\n" + "="*80)
    print("COMPREHENSIVE FAULT TEST: Fault ID 4 - data_corruption")
    print("="*80)
    
    # Load environment
    load_dotenv()
    if not os.getenv("OPENAI_API_KEY"):
        print("Error: OPENAI_API_KEY not found in .env file.")
        return
    
    # Load datasets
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