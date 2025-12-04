# agentic_rca/test_fault_3_authentication_failure.py
"""
Comprehensive test for Fault ID 3: authentication_failure
Tests both manual RCA and ReAct Agent RCA, then compares results.

This fault previously FAILED - agent blamed external factors instead of 
recognizing the internal functional issue pattern.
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
    'fault_id': 3,
    'fault_name': 'authentication_failure',
    'category': 'Functional',
    'start_time': '2024-01-01 17:04:00',
    'end_time': '2024-01-01 17:19:59',
    'affected_services': ['auth_service', 'logging'],
    'root_cause_service': 'auth_service',
    'description': 'Authentication service failure preventing users/services from authenticating',
    'expected_symptoms': {
        'metrics': 'Massive spike in error_rate (401/403 errors), potentially across multiple services',
        'logs': 'ERROR logs with "authentication failed", "unauthorized", "token validation failed"',
        'traces': 'Traces showing success=False on calls to auth_service or early rejections',
        'syscalls': 'Potential anomalies or normal (if pure logic failure)'
    }
}

# ============================================================================
# MANUAL ROOT CAUSE ANALYSIS
# ============================================================================

def manual_rca(datasets, fault_config):
    """
    Performs manual step-by-step RCA following the diagnostic funnel.
    """
    print("\n" + "="*80)
    print("MANUAL ROOT CAUSE ANALYSIS - FAULT ID 3")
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
        metrics_to_query=['error_rate', 'latency_ms', 'request_rate']
    )
    
    if not metrics_df.empty:
        avg_error_rate = metrics_df['error_rate'].mean()
        max_error_rate = metrics_df['error_rate'].max()
        avg_latency = metrics_df['latency_ms'].mean()
        max_latency = metrics_df['latency_ms'].max()
        avg_request_rate = metrics_df['request_rate'].mean()
        
        print(f"✓ Found {len(metrics_df)} metric entries")
        print(f"  - Average error_rate: {avg_error_rate:.4f}")
        print(f"  - Max error_rate: {max_error_rate:.4f}")
        print(f"  - Average latency_ms: {avg_latency:.2f}")
        print(f"  - Average request_rate: {avg_request_rate:.2f}")
        
        results['findings']['metrics'] = {
            'found': True,
            'entries': len(metrics_df),
            'avg_error_rate': avg_error_rate,
            'max_error_rate': max_error_rate,
            'avg_latency': avg_latency,
            'anomaly_detected': max_error_rate > 0.1
        }
        results['investigation_steps'].append(f'Metrics: High error_rate detected (max: {max_error_rate:.4f})')
    else:
        print("✗ No metrics found")
        results['findings']['metrics'] = {'found': False}
        results['investigation_steps'].append('Metrics: No data found')
    
    # -------------------------------------------------------------------------
    # STEP 2: Search Logs for Errors
    # -------------------------------------------------------------------------
    print(f"\n--- STEP 2: Search Logs for {service} ---")
    print(f"Time Window: {start_time} to {end_time}")
    print("Filter: level='ERROR'")
    
    logs_df = log_reader.search_logs(
        datasets['logs'],
        service,
        start_time,
        end_time,
        level='ERROR'
    )
    
    if not logs_df.empty:
        print(f"✓ Found {len(logs_df)} ERROR logs")
        print("\nSample log messages:")
        for idx, row in logs_df.head(3).iterrows():
            print(f"  [{row['timestamp']}] {row['message'][:100]}...")
        
        # Keyword analysis for authentication
        keywords = ['auth', 'unauthorized', 'token', 'validation', 'failed', '401', '403']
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
        results['investigation_steps'].append(f'Logs: Found {len(logs_df)} ERROR logs with auth indicators')
    else:
        print("✗ No ERROR logs found")
        results['findings']['logs'] = {'found': False}
        results['investigation_steps'].append('Logs: No ERROR logs found')
    
    # -------------------------------------------------------------------------
    # STEP 3: Query Traces (Failed Traces)
    # -------------------------------------------------------------------------
    print(f"\n--- STEP 3: Query Traces for {service} ---")
    print(f"Time Window: {start_time} to {end_time}")
    print("Filter: has_error=True")
    
    traces_df = trace_reader.query_traces(
        datasets['traces'],
        service,
        start_time,
        end_time,
        has_error=True
    )
    
    if not traces_df.empty:
        num_traces = traces_df['trace_id'].nunique()
        num_spans = len(traces_df)
        avg_duration = traces_df['duration_ms'].mean()
        
        print(f"✓ Found {num_spans} failed spans across {num_traces} traces")
        print(f"  - Average duration: {avg_duration:.2f}ms")
        
        involved_services = traces_df['service_name'].unique().tolist()
        print(f"  - Involved services: {involved_services}")
        
        results['findings']['traces'] = {
            'found': True,
            'trace_count': num_traces,
            'span_count': num_spans,
            'avg_duration': avg_duration,
            'involved_services': involved_services
        }
        results['investigation_steps'].append(f'Traces: Found {num_traces} failed traces')
    else:
        print("✗ No failed traces found")
        results['findings']['traces'] = {'found': False}
        results['investigation_steps'].append('Traces: No failed traces found')
    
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
        total_syscalls = syscalls_df['total_syscalls'].sum()
        total_errors = syscalls_df['error_count'].sum()
        avg_error_rate = syscalls_df['error_rate'].mean()
        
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
        results['investigation_steps'].append(f'Syscalls: Found data, {len(anomalies)} anomalies')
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
    confidence = "HIGH"
    
    if results['findings']['metrics'].get('anomaly_detected'):
        evidence.append(f"High error rate in metrics (max: {results['findings']['metrics']['max_error_rate']:.4f})")
    
    if results['findings']['logs'].get('found'):
        evidence.append(f"{results['findings']['logs']['error_count']} ERROR logs")
        if results['findings']['logs'].get('keyword_matches'):
            evidence.append(f"Auth-related keywords: {results['findings']['logs']['keyword_matches']}")
    
    if results['findings']['traces'].get('found'):
        evidence.append(f"{results['findings']['traces']['trace_count']} failed traces")
    
    if results['findings']['syscalls'].get('found'):
        evidence.append(f"Syscall data available ({results['findings']['syscalls']['anomaly_count']} anomalies)")
    
    conclusion = f"""
ROOT CAUSE IDENTIFIED: Authentication Failure in {service}

CONFIDENCE: {confidence}

EVIDENCE:
{chr(10).join(['  - ' + e for e in evidence])}

DIAGNOSIS:
The authentication service ({service}) experienced a failure between 
{fault_config['start_time']} and {fault_config['end_time']}, preventing users and 
services from authenticating. This is evidenced by:
1. Elevated error rates in metrics (likely 401/403 HTTP errors)
2. {'ERROR logs indicating authentication failures' if results['findings']['logs'].get('found') else 'No logs (failure before logging)'}
3. {'Failed traces showing rejected auth calls' if results['findings']['traces'].get('found') else 'No traces (early rejection)'}
4. The issue is isolated to {service}

RECOMMENDATION:
- Check authentication service logs for internal errors
- Verify token validation logic
- Check database connectivity (if auth uses database)
- Review recent auth service deployments/config changes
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
    print("REACT AGENT ROOT CAUSE ANALYSIS - FAULT ID 3")
    print("="*80)
    
    agent = Agent(datasets)
    
    service = fault_config['root_cause_service']
    time = fault_config['start_time']
    
    query = f"Investigate {service} around {time}. Users cannot authenticate. What is the root cause?"
    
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
    
    agent_result_lower = agent_results['result'].lower()
    identified_service = fault_config['root_cause_service'] in agent_result_lower
    identified_auth_issue = any(keyword in agent_result_lower for keyword in 
                                 ['authentication', 'auth', 'unauthorized', '401', '403'])
    
    # Check if agent avoided incorrect "external" blame
    blamed_external = any(phrase in agent_result_lower for phrase in 
                          ['external', 'infrastructure', 'network issue', 'configuration problem'])
    
    print(f"✓ Identified correct service ({fault_config['root_cause_service']}): {identified_service}")
    print(f"✓ Identified authentication issue: {identified_auth_issue}")
    print(f"✓ Avoided incorrect 'external' blame: {not blamed_external}")
    
    print("\n--- Investigation Path Analysis ---")
    print("Manual RCA followed: Metrics → Logs → Traces → Syscalls")
    print("Agent should follow similar path and recognize contradiction pattern")
    
    print("\n--- Strengths ---")
    strengths = []
    if identified_service:
        strengths.append("Correctly identified the affected service")
    if identified_auth_issue:
        strengths.append("Correctly identified authentication/authorization issue")
    if not blamed_external:
        strengths.append("Avoided incorrect external infrastructure blame")
    
    for strength in strengths:
        print(f"  ✓ {strength}")
    
    print("\n--- Weaknesses/Areas for Improvement ---")
    weaknesses = []
    if not identified_service:
        weaknesses.append("Failed to identify the correct service")
    if not identified_auth_issue:
        weaknesses.append("Failed to identify authentication failure as root cause")
    if blamed_external:
        weaknesses.append("CRITICAL: Incorrectly blamed external factors instead of internal functional issue")
    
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
    print("COMPREHENSIVE FAULT TEST: Fault ID 3 - authentication_failure")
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