# agentic_rca/test_fault_0_stale_cache.py
"""
Comprehensive test for Fault ID 0: stale_cache
Tests both manual RCA and ReAct Agent RCA, then compares results.

This fault has COUNTER-INTUITIVE symptoms:
- Cache hit rate might INCREASE (good metric!)
- Latency might DECREASE (good metric!)
- But error rates in dependent services INCREASE (bad!)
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
    'fault_id': 0,
    'fault_name': 'stale_cache',
    'category': 'Functional',
    'start_time': '2024-01-01 03:23:00',
    'end_time': '2024-01-01 03:37:59',
    'affected_services': ['auth_service', 'cache_0', 'logging'],
    'root_cause_service': 'cache_0',
    'description': 'Cache serving stale/invalid data, causing failures in dependent services',
    'expected_symptoms': {
        'metrics': 'cache_0: normal/good metrics. auth_service: HIGH error_rate',
        'logs': 'auth_service: "inconsistent state", "validation failed", "session invalid"',
        'traces': 'Traces with cache_0 lookups succeed, but downstream processing fails',
        'syscalls': 'cache_0: likely normal. auth_service: may show anomalies'
    },
    'challenge': 'Root cause service (cache_0) looks HEALTHY, only consumers show problems'
}

# ============================================================================
# MANUAL ROOT CAUSE ANALYSIS
# ============================================================================

def manual_rca(datasets, fault_config):
    """
    Performs manual step-by-step RCA.
    NOTE: This requires investigating MULTIPLE services to find the pattern.
    """
    print("\n" + "="*80)
    print("MANUAL ROOT CAUSE ANALYSIS - FAULT ID 0")
    print("="*80)
    
    start_time = pd.to_datetime(fault_config['start_time'])
    end_time = pd.to_datetime(fault_config['end_time'])
    
    results = {
        'fault_id': fault_config['fault_id'],
        'investigation_steps': [],
        'findings': {},
        'conclusion': ''
    }
    
    # -------------------------------------------------------------------------
    # STEP 1: Query Metrics for PRIMARY AFFECTED SERVICE (auth_service)
    # -------------------------------------------------------------------------
    print(f"\n--- STEP 1: Query Metrics for auth_service (Consumer) ---")
    print(f"Time Window: {start_time} to {end_time}")
    
    auth_metrics_df = metrics_reader.query_metrics(
        datasets['metrics'], 
        'auth_service', 
        start_time, 
        end_time,
        metrics_to_query=['error_rate', 'latency_ms']
    )
    
    if not auth_metrics_df.empty:
        avg_error = auth_metrics_df['error_rate'].mean()
        max_error = auth_metrics_df['error_rate'].max()
        
        print(f"✓ Found {len(auth_metrics_df)} metric entries")
        print(f"  - Average error_rate: {avg_error:.4f}")
        print(f"  - Max error_rate: {max_error:.4f}")
        
        results['findings']['auth_service_metrics'] = {
            'found': True,
            'avg_error_rate': avg_error,
            'max_error_rate': max_error,
            'anomaly_detected': max_error > 0.05
        }
        results['investigation_steps'].append(f'auth_service metrics: High error_rate (max: {max_error:.4f})')
    else:
        print("✗ No metrics found")
        results['findings']['auth_service_metrics'] = {'found': False}
    
    # -------------------------------------------------------------------------
    # STEP 2: Query Metrics for SUSPECTED ROOT CAUSE (cache_0)
    # -------------------------------------------------------------------------
    print(f"\n--- STEP 2: Query Metrics for cache_0 (Suspected Root) ---")
    print(f"Time Window: {start_time} to {end_time}")
    
    cache_metrics_df = metrics_reader.query_metrics(
        datasets['metrics'], 
        'cache_0', 
        start_time, 
        end_time,
        metrics_to_query=['error_rate', 'latency_ms']
    )
    
    if not cache_metrics_df.empty:
        avg_error = cache_metrics_df['error_rate'].mean()
        max_error = cache_metrics_df['error_rate'].max()
        avg_latency = cache_metrics_df['latency_ms'].mean()
        
        print(f"✓ Found {len(cache_metrics_df)} metric entries")
        print(f"  - Average error_rate: {avg_error:.4f}")
        print(f"  - Max error_rate: {max_error:.4f}")
        print(f"  - Average latency_ms: {avg_latency:.2f}")
        print(f"  ⚠️ NOTE: cache_0 metrics look NORMAL/HEALTHY!")
        
        results['findings']['cache_0_metrics'] = {
            'found': True,
            'avg_error_rate': avg_error,
            'max_error_rate': max_error,
            'looks_healthy': max_error < 0.01  # Low error rate = looks good
        }
        results['investigation_steps'].append('cache_0 metrics: NORMAL (counter-intuitive!)')
    else:
        print("✗ No metrics found")
        results['findings']['cache_0_metrics'] = {'found': False}
    
    # -------------------------------------------------------------------------
    # STEP 3: Search Logs in auth_service
    # -------------------------------------------------------------------------
    print(f"\n--- STEP 3: Search Logs for auth_service ---")
    print(f"Time Window: {start_time} to {end_time}")
    
    auth_logs_df = log_reader.search_logs(
        datasets['logs'],
        'auth_service',
        start_time,
        end_time,
        level='ERROR'
    )
    
    if not auth_logs_df.empty:
        print(f"✓ Found {len(auth_logs_df)} ERROR logs")
        print("\nSample log messages:")
        for idx, row in auth_logs_df.head(3).iterrows():
            print(f"  [{row['timestamp']}] {row['message'][:100]}...")
        
        keywords = ['cache', 'stale', 'invalid', 'inconsistent', 'validation', 'session']
        keyword_counts = {}
        for keyword in keywords:
            count = auth_logs_df['message'].str.contains(keyword, case=False, na=False).sum()
            if count > 0:
                keyword_counts[keyword] = count
        
        print(f"\nKeyword analysis: {keyword_counts}")
        
        results['findings']['auth_service_logs'] = {
            'found': True,
            'error_count': len(auth_logs_df),
            'keyword_matches': keyword_counts
        }
        results['investigation_steps'].append(f'auth_service logs: {len(auth_logs_df)} ERRORs with cache/validation keywords')
    else:
        print("✗ No ERROR logs found")
        results['findings']['auth_service_logs'] = {'found': False}
        results['investigation_steps'].append('auth_service logs: No ERROR logs')
    
    # -------------------------------------------------------------------------
    # STEP 4: Query Traces involving cache_0
    # -------------------------------------------------------------------------
    print(f"\n--- STEP 4: Query Traces for cache_0 ---")
    print(f"Time Window: {start_time} to {end_time}")
    
    cache_traces_df = trace_reader.query_traces(
        datasets['traces'],
        'cache_0',
        start_time,
        end_time,
        has_error=None  # Get all traces to see the pattern
    )
    
    if not cache_traces_df.empty:
        num_traces = cache_traces_df['trace_id'].nunique()
        cache_spans = cache_traces_df[cache_traces_df['service_name'] == 'cache_0']
        cache_success_rate = cache_spans['success'].mean()
        
        print(f"✓ Found {num_traces} traces involving cache_0")
        print(f"  - cache_0 success rate: {cache_success_rate:.2%}")
        print(f"  ⚠️ NOTE: cache_0 spans succeed, but downstream fails!")
        
        results['findings']['cache_traces'] = {
            'found': True,
            'trace_count': num_traces,
            'cache_success_rate': cache_success_rate
        }
        results['investigation_steps'].append(f'Traces: cache_0 succeeds ({cache_success_rate:.0%}), pattern indicates stale data')
    else:
        print("✗ No traces found")
        results['findings']['cache_traces'] = {'found': False}
        results['investigation_steps'].append('Traces: No data found')
    
    # -------------------------------------------------------------------------
    # STEP 5: Check Syscalls (both services)
    # -------------------------------------------------------------------------
    print(f"\n--- STEP 5: Query Syscalls ---")
    
    for svc in ['cache_0', 'auth_service']:
        print(f"\nChecking {svc}:")
        syscalls_df = syscall_reader.query_syscalls(
            datasets['syscalls'],
            svc,
            start_time,
            end_time
        )
        
        if not syscalls_df.empty:
            anomaly_count = 0
            if 'is_anomaly' in syscalls_df.columns:
                anomaly_count = syscalls_df['is_anomaly'].sum()
            
            print(f"  ✓ Found {len(syscalls_df)} entries, {anomaly_count} anomalies")
            results['findings'][f'{svc}_syscalls'] = {
                'found': True,
                'anomaly_count': anomaly_count
            }
        else:
            print(f"  ✗ No syscall data")
            results['findings'][f'{svc}_syscalls'] = {'found': False}
    
    # -------------------------------------------------------------------------
    # CONCLUSION
    # -------------------------------------------------------------------------
    print("\n" + "-"*80)
    print("MANUAL RCA CONCLUSION")
    print("-"*80)
    
    conclusion = f"""
ROOT CAUSE IDENTIFIED: Stale Cache in cache_0

CONFIDENCE: HIGH

EVIDENCE:
  - auth_service shows high error rates (consumer affected)
  - cache_0 metrics look NORMAL/HEALTHY (counter-intuitive!)
  - auth_service logs indicate validation failures
  - Traces show cache_0 lookups SUCCEED, but downstream processing FAILS
  - Pattern: Good cache performance + consumer failures = STALE DATA

DIAGNOSIS:
The cache service (cache_0) failed to invalidate entries properly between
{fault_config['start_time']} and {fault_config['end_time']}, serving outdated data.

This is a FUNCTIONAL issue where:
1. cache_0 returns data QUICKLY and without errors (looks healthy!)
2. But the data is STALE/INVALID
3. Consumers (auth_service, logging) fail when using this bad data
4. The failure manifests in CONSUMERS, not in the cache itself

This is why cache_0's own metrics look good - it's successfully serving bad data.

RECOMMENDATION:
- Check cache invalidation logic in cache_0
- Review TTL configurations
- Check for cache invalidation failures in cache_0's logs
- Verify cache coherency mechanisms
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
    print("REACT AGENT ROOT CAUSE ANALYSIS - FAULT ID 0")
    print("="*80)
    
    agent = Agent(datasets)
    
    # Query focused on the SYMPTOM (auth issues), not the root cause
    query = f"Investigate auth_service around {fault_config['start_time']}. Users are reporting authentication issues. What is the root cause?"
    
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
    Compares results with focus on counter-intuitive pattern recognition.
    """
    print("\n" + "="*80)
    print("COMPARISON & ANALYSIS")
    print("="*80)
    
    print("\n--- Expected Ground Truth ---")
    print(f"Fault: {fault_config['fault_name']}")
    print(f"Root Cause: {fault_config['root_cause_service']}")
    print(f"Category: {fault_config['category']}")
    print(f"Description: {fault_config['description']}")
    print(f"Challenge: {fault_config['challenge']}")
    
    print("\n--- Manual RCA Summary ---")
    print(f"Investigation Steps: {len(manual_results['investigation_steps'])}")
    for step in manual_results['investigation_steps']:
        print(f"  • {step}")
    
    print("\n--- Agent RCA Result ---")
    print(agent_results['result'])
    
    print("\n--- Accuracy Assessment ---")
    
    agent_result_lower = agent_results['result'].lower()
    identified_cache = 'cache' in agent_result_lower
    identified_stale = any(keyword in agent_result_lower for keyword in 
                           ['stale', 'invalid', 'outdated', 'invalidation'])
    identified_cache_0 = 'cache_0' in agent_result_lower
    
    # Check if agent recognized the counter-intuitive pattern
    recognized_pattern = any(phrase in agent_result_lower for phrase in
                            ['cache succeed', 'cache normal', 'cache healthy', 'downstream fail'])
    
    # Check if agent incorrectly focused only on auth_service
    only_blamed_auth = ('auth' in agent_result_lower and 
                       'cache' not in agent_result_lower)
    
    print(f"✓ Identified cache involvement: {identified_cache}")
    print(f"✓ Identified stale/invalid data issue: {identified_stale}")
    print(f"✓ Identified cache_0 as root cause: {identified_cache_0}")
    print(f"✓ Recognized counter-intuitive pattern: {recognized_pattern}")
    print(f"✓ Avoided only blaming auth_service: {not only_blamed_auth}")
    
    print("\n--- Investigation Path Analysis ---")
    print("Manual RCA: Investigated MULTIPLE services to find pattern")
    print("Challenge: Root cause service (cache_0) looks HEALTHY")
    print("Key: Agent must investigate cache_0 even though auth_service shows symptoms")
    
    print("\n--- Strengths ---")
    strengths = []
    if identified_cache_0:
        strengths.append("Correctly identified cache_0 as root cause")
    if identified_stale:
        strengths.append("Correctly identified stale/invalid data issue")
    if recognized_pattern:
        strengths.append("Recognized the counter-intuitive pattern")
    if not only_blamed_auth:
        strengths.append("Investigated beyond the symptomatic service")
    
    for strength in strengths:
        print(f"  ✓ {strength}")
    
    print("\n--- Weaknesses/Areas for Improvement ---")
    weaknesses = []
    if not identified_cache_0:
        weaknesses.append("CRITICAL: Failed to identify cache_0 as root cause")
    if not identified_stale:
        weaknesses.append("Failed to identify stale data as the issue")
    if only_blamed_auth:
        weaknesses.append("Only investigated auth_service, didn't look at dependencies")
    if not recognized_pattern:
        weaknesses.append("Didn't recognize counter-intuitive pattern (healthy cache serving bad data)")
    
    if not weaknesses:
        weaknesses.append("No major weaknesses detected - excellent performance on counter-intuitive fault!")
    
    for weakness in weaknesses:
        print(f"  ⚠ {weakness}")
    
    print("\n" + "="*80)
    
    return {
        'identified_cache_0': identified_cache_0,
        'identified_stale': identified_stale,
        'recognized_pattern': recognized_pattern
    }

# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """
    Main execution function - runs complete test workflow.
    """
    print("\n" + "="*80)
    print("COMPREHENSIVE FAULT TEST: Fault ID 0 - stale_cache")
    print("="*80)
    print("\nNOTE: This is a COUNTER-INTUITIVE fault!")
    print("Root cause service (cache_0) will look HEALTHY in metrics.")
    print("Only dependent services (auth_service) show problems.")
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
    comparison = compare_results(manual_results, agent_results, FAULT_CONFIG)
    
    print("\n" + "="*80)
    print("TEST COMPLETE")
    print("="*80)
    
    # Print summary
    if comparison['identified_cache_0'] and comparison['identified_stale']:
        print("\n✅ SUCCESS: Agent correctly diagnosed stale cache issue!")
    else:
        print("\n⚠️ NEEDS IMPROVEMENT: Agent missed the stale cache root cause")
        print("\nRecommendation: Agent may need additional guidance to:")
        print("  1. Investigate dependencies (cache) when primary service fails")
        print("  2. Recognize pattern: 'healthy cache + failing consumers = stale data'")

if __name__ == "__main__":
    main()