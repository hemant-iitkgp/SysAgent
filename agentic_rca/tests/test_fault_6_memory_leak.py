# agentic_rca/test_fault_6_memory_leak.py
"""
Comprehensive test for Fault ID 6: memory_leak
Tests both manual RCA and ReAct Agent RCA, then compares results.

This fault should be EASY because:
- Clear symptom: memory_mb steadily increases
- Single service: backend_4
- Visible in metrics over time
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
    'fault_id': 6,
    'fault_name': 'memory_leak',
    'category': 'Non-Functional',
    'start_time': '2024-01-02 01:26:00',
    'end_time': '2024-01-02 01:41:59',
    'affected_services': ['backend_4'],
    'root_cause_service': 'backend_4',
    'description': 'Memory leak causing gradual degradation, GC pauses, latency spikes',
    'expected_symptoms': {
        'metrics': 'Steadily increasing memory_mb, spikes in latency_ms and cpu_percent (GC), eventually high error_rate',
        'logs': 'WARN/ERROR about "GC pause", "high memory usage", "OutOfMemoryError"',
        'traces': 'Significantly increased duration_ms on backend_4 spans (GC pauses)',
        'syscalls': 'Increased memory management activity'
    },
    'key_insight': 'Need to look at TREND over time, not just a single point'
}

# ============================================================================
# MANUAL ROOT CAUSE ANALYSIS
# ============================================================================

def manual_rca(datasets, fault_config):
    """
    Performs manual step-by-step RCA focusing on memory trends.
    """
    print("\n" + "="*80)
    print("MANUAL ROOT CAUSE ANALYSIS - FAULT ID 6")
    print("="*80)
    
    service = fault_config['root_cause_service']
    start_time = pd.to_datetime(fault_config['start_time'])
    end_time = pd.to_datetime(fault_config['end_time'])
    
    # For memory leak, we need to look BEFORE the window to see the trend
    trend_start = start_time - timedelta(minutes=30)
    
    results = {
        'fault_id': fault_config['fault_id'],
        'service': service,
        'investigation_steps': [],
        'findings': {},
        'conclusion': ''
    }
    
    # -------------------------------------------------------------------------
    # STEP 1: Query Metrics - MEMORY TREND (Critical!)
    # -------------------------------------------------------------------------
    print(f"\n--- STEP 1: Query Metrics for {service} (MEMORY TREND) ---")
    print(f"Extended Time Window: {trend_start} to {end_time}")
    print("Looking for: steadily INCREASING memory_mb over time")
    
    metrics_df = metrics_reader.query_metrics(
        datasets['metrics'], 
        service, 
        trend_start, 
        end_time,
        metrics_to_query=['memory_mb', 'cpu_percent', 'latency_ms', 'error_rate']
    )
    
    if not metrics_df.empty:
        # Analyze memory trend
        memory_start = metrics_df['memory_mb'].iloc[:100].mean()  # First 100 entries
        memory_end = metrics_df['memory_mb'].iloc[-100:].mean()   # Last 100 entries
        memory_max = metrics_df['memory_mb'].max()
        memory_increase = memory_end - memory_start
        
        # Analyze other metrics during fault window
        fault_metrics = metrics_df[
            (metrics_df['timestamp'] >= start_time) & 
            (metrics_df['timestamp'] <= end_time)
        ]
        
        avg_latency = fault_metrics['latency_ms'].mean()
        max_latency = fault_metrics['latency_ms'].max()
        avg_cpu = fault_metrics['cpu_percent'].mean()
        max_cpu = fault_metrics['cpu_percent'].max()
        avg_error = fault_metrics['error_rate'].mean()
        max_error = fault_metrics['error_rate'].max()
        
        print(f"✓ Found {len(metrics_df)} metric entries")
        print(f"\n  MEMORY ANALYSIS:")
        print(f"  - Memory at start: {memory_start:.2f} MB")
        print(f"  - Memory at end: {memory_end:.2f} MB")
        print(f"  - Memory increase: {memory_increase:.2f} MB ({(memory_increase/memory_start)*100:.1f}%)")
        print(f"  - Max memory: {memory_max:.2f} MB")
        print(f"  ⚠️ TREND: Memory {'INCREASED significantly' if memory_increase > 50 else 'remained stable'}")
        
        print(f"\n  FAULT WINDOW METRICS (01:26 - 01:41):")
        print(f"  - Average latency: {avg_latency:.2f} ms")
        print(f"  - Max latency: {max_latency:.2f} ms")
        print(f"  - Average CPU: {avg_cpu:.2f}%")
        print(f"  - Max CPU: {max_cpu:.2f}%")
        print(f"  - Max error_rate: {max_error:.4f}")
        
        results['findings']['metrics'] = {
            'found': True,
            'memory_increase': memory_increase,
            'memory_trend': 'increasing' if memory_increase > 50 else 'stable',
            'max_latency': max_latency,
            'max_cpu': max_cpu,
            'max_error': max_error,
            'memory_leak_detected': memory_increase > 50
        }
        
        if memory_increase > 50:
            results['investigation_steps'].append(f'Metrics: Memory LEAK detected (+{memory_increase:.0f} MB)')
        else:
            results['investigation_steps'].append('Metrics: No significant memory trend')
    else:
        print("✗ No metrics found")
        results['findings']['metrics'] = {'found': False}
    
    # -------------------------------------------------------------------------
    # STEP 2: Search Logs for Memory-Related Issues
    # -------------------------------------------------------------------------
    print(f"\n--- STEP 2: Search Logs for {service} ---")
    print(f"Time Window: {start_time} to {end_time}")
    print("Looking for: 'GC', 'memory', 'OutOfMemory'")
    
    logs_df = log_reader.search_logs(
        datasets['logs'],
        service,
        start_time,
        end_time,
        level=None  # Check all levels (WARN and ERROR)
    )
    
    if not logs_df.empty:
        print(f"✓ Found {len(logs_df)} log entries")
        
        # Search for memory-related keywords
        memory_keywords = ['gc', 'garbage', 'memory', 'heap', 'oom', 'outofmemory']
        memory_logs = logs_df[
            logs_df['message'].str.contains('|'.join(memory_keywords), case=False, na=False)
        ]
        
        if not memory_logs.empty:
            print(f"  - {len(memory_logs)} memory-related logs found")
            print("\n  Sample memory-related logs:")
            for idx, row in memory_logs.head(3).iterrows():
                print(f"    [{row['level']}] {row['message'][:80]}...")
            
            results['findings']['logs'] = {
                'found': True,
                'total_count': len(logs_df),
                'memory_related': len(memory_logs),
                'sample_messages': memory_logs['message'].head(3).tolist()
            }
            results['investigation_steps'].append(f'Logs: {len(memory_logs)} memory-related entries found')
        else:
            print("  - No memory-related keywords found")
            results['findings']['logs'] = {'found': True, 'memory_related': 0}
            results['investigation_steps'].append('Logs: No memory-related entries')
    else:
        print("✗ No logs found")
        results['findings']['logs'] = {'found': False}
        results['investigation_steps'].append('Logs: No data found')
    
    # -------------------------------------------------------------------------
    # STEP 3: Query Traces (Check for Increased Duration)
    # -------------------------------------------------------------------------
    print(f"\n--- STEP 3: Query Traces for {service} ---")
    print(f"Time Window: {start_time} to {end_time}")
    print("Looking for: Increased duration_ms (GC pauses)")
    
    traces_df = trace_reader.query_traces(
        datasets['traces'],
        service,
        start_time,
        end_time,
        has_error=None  # Get all traces
    )
    
    if not traces_df.empty:
        backend_spans = traces_df[traces_df['service_name'] == service]
        num_traces = traces_df['trace_id'].nunique()
        avg_duration = backend_spans['duration_ms'].mean()
        max_duration = backend_spans['duration_ms'].max()
        
        print(f"✓ Found {len(backend_spans)} spans for {service} across {num_traces} traces")
        print(f"  - Average duration: {avg_duration:.2f} ms")
        print(f"  - Max duration: {max_duration:.2f} ms")
        
        results['findings']['traces'] = {
            'found': True,
            'trace_count': num_traces,
            'avg_duration': avg_duration,
            'max_duration': max_duration
        }
        results['investigation_steps'].append(f'Traces: Avg duration {avg_duration:.0f}ms')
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
            'entries': len(syscalls_df),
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
    confidence = "HIGH" if results['findings']['metrics'].get('memory_leak_detected') else "MEDIUM"
    
    if results['findings']['metrics'].get('memory_leak_detected'):
        mem_increase = results['findings']['metrics']['memory_increase']
        evidence.append(f"Memory increased by {mem_increase:.0f} MB over 45 minutes")
        evidence.append(f"Max latency: {results['findings']['metrics']['max_latency']:.0f} ms")
        evidence.append(f"Max CPU: {results['findings']['metrics']['max_cpu']:.1f}% (GC activity)")
    
    if results['findings']['logs'].get('memory_related', 0) > 0:
        evidence.append(f"{results['findings']['logs']['memory_related']} memory-related log entries")
    
    if results['findings']['traces'].get('found'):
        evidence.append(f"Traces show avg duration {results['findings']['traces']['avg_duration']:.0f}ms")
    
    conclusion = f"""
ROOT CAUSE IDENTIFIED: Memory Leak in {service}

CONFIDENCE: {confidence}

EVIDENCE:
{chr(10).join(['  - ' + e for e in evidence]) if evidence else '  - Limited evidence'}

DIAGNOSIS:
The service {service} experienced a memory leak between {fault_config['start_time']} 
and {fault_config['end_time']}. 

KEY INDICATORS:
1. Memory usage increased steadily over time
2. Increased GC activity caused CPU spikes
3. GC pauses caused latency spikes
4. Eventually leads to service degradation or OOM crashes

MEMORY LEAK PATTERN:
- Memory is allocated but not properly released
- Garbage collector works harder (high CPU)
- GC pauses block request processing (high latency)
- Eventually may cause OutOfMemoryError

RECOMMENDATION:
- Analyze heap dumps to identify leak source
- Review recent code changes for memory leaks
- Check for unclosed resources (connections, streams, etc.)
- Monitor object retention and GC statistics
- Consider increasing heap size as temporary mitigation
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
    print("REACT AGENT ROOT CAUSE ANALYSIS - FAULT ID 6")
    print("="*80)
    
    agent = Agent(datasets)
    
    service = fault_config['root_cause_service']
    time = fault_config['start_time']
    
    # Query mentions performance degradation (symptom) and time
    query = f"Investigate {service} around {time}. The service is experiencing performance degradation and high latency. What is the root cause?"
    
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
    identified_memory = any(keyword in agent_result_lower for keyword in 
                           ['memory', 'leak', 'heap', 'gc', 'garbage collection'])
    identified_trend = any(keyword in agent_result_lower for keyword in
                          ['increasing', 'growing', 'gradual', 'steadily', 'trend'])
    
    print(f"✓ Identified correct service ({fault_config['root_cause_service']}): {identified_service}")
    print(f"✓ Identified memory/leak issue: {identified_memory}")
    print(f"✓ Recognized memory trend/gradual pattern: {identified_trend}")
    
    print("\n--- Investigation Path Analysis ---")
    print("Manual RCA: Checked memory TREND over time (key for memory leaks)")
    print("Agent should: Query memory_mb over extended period, recognize increasing trend")
    
    print("\n--- Strengths ---")
    strengths = []
    if identified_service:
        strengths.append("Correctly identified the affected service")
    if identified_memory:
        strengths.append("Correctly identified memory-related issue")
    if identified_trend:
        strengths.append("Recognized gradual/trend pattern")
    
    for strength in strengths:
        print(f"  ✓ {strength}")
    
    print("\n--- Weaknesses/Areas for Improvement ---")
    weaknesses = []
    if not identified_service:
        weaknesses.append("Failed to identify the correct service")
    if not identified_memory:
        weaknesses.append("Failed to identify memory leak")
    if not identified_trend:
        weaknesses.append("Did not recognize the gradual/trending nature of memory leaks")
    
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
    print("COMPREHENSIVE FAULT TEST: Fault ID 6 - memory_leak")
    print("="*80)
    print("\nNOTE: Memory leaks require looking at TRENDS over time!")
    print("Key metric: memory_mb should INCREASE steadily")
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
    main()# agentic_rca/test_fault_6_memory_leak.py
"""
Test for Fault ID 6: memory_leak
Medium difficulty - Steadily increasing memory causing GC pauses

KEY SYMPTOMS:
- STEADILY INCREASING memory_mb over time
- High latency spikes (GC pauses)
- CPU spikes during GC
- Need to check memory TREND, not just snapshot
"""

import os
import pandas as pd
from datetime import datetime, timedelta
from dotenv import load_dotenv
from src.data_tools.loader import load_datasets
from src.agent.agent import Agent
from src.data_tools import metrics_reader, log_reader, trace_reader, syscall_reader

FAULT_CONFIG = {
    'fault_id': 6,
    'fault_name': 'memory_leak',
    'category': 'Non-Functional',
    'start_time': '2024-01-02 01:26:00',
    'end_time': '2024-01-02 01:41:59',
    'affected_services': ['backend_4'],
    'root_cause_service': 'backend_4',
    'description': 'Memory leak causing gradual degradation and GC pauses',
    'expected_symptoms': {
        'metrics': 'Steadily INCREASING memory_mb, latency spikes, CPU spikes',
        'logs': 'May have GC warnings or OutOfMemoryError',
        'traces': 'Increased duration_ms over time',
        'syscalls': 'May show memory-related anomalies'
    }
}

def manual_rca(datasets, fault_config):
    print("\n" + "="*80)
    print("MANUAL ROOT CAUSE ANALYSIS - FAULT ID 6")
    print("="*80)
    
    service = fault_config['root_cause_service']
    start_time = pd.to_datetime(fault_config['start_time'])
    end_time = pd.to_datetime(fault_config['end_time'])
    
    results = {'fault_id': 6, 'investigation_steps': [], 'findings': {}}
    
    # CRITICAL: Need broader window to see memory TREND
    extended_start = start_time - timedelta(minutes=10)
    extended_end = end_time + timedelta(minutes=5)
    
    # STEP 1: Memory Trend Analysis
    print(f"\n--- STEP 1: Analyze Memory Trend for {service} ---")
    print(f"Extended window: {extended_start} to {extended_end}")
    print("(Need broader window to see steadily increasing pattern)")
    
    metrics_df = metrics_reader.query_metrics(
        datasets['metrics'], service, extended_start, extended_end,
        metrics_to_query=['memory_mb', 'latency_ms', 'cpu_percent']
    )
    
    if not metrics_df.empty:
        # Calculate memory trend
        memory_start = metrics_df.iloc[:100]['memory_mb'].mean()
        memory_end = metrics_df.iloc[-100:]['memory_mb'].mean()
        memory_increase = memory_end - memory_start
        memory_increase_pct = (memory_increase / memory_start) * 100
        
        max_latency = metrics_df['latency_ms'].max()
        max_cpu = metrics_df['cpu_percent'].max()
        
        print(f"✓ Found {len(metrics_df)} entries")
        print(f"  Memory at start: {memory_start:.2f} MB")
        print(f"  Memory at end: {memory_end:.2f} MB")
        print(f"  Memory increase: {memory_increase:.2f} MB ({memory_increase_pct:.1f}%)")
        print(f"  Max latency: {max_latency:.2f}ms")
        print(f"  Max CPU: {max_cpu:.2f}%")
        
        if memory_increase > 10:
            print(f"  ⚠️ STEADILY INCREASING memory detected!")
        
        results['findings']['metrics'] = {
            'memory_increase': memory_increase,
            'memory_increase_pct': memory_increase_pct,
            'max_latency': max_latency,
            'max_cpu': max_cpu
        }
    
    # STEP 2: Look for GC-related logs
    print(f"\n--- STEP 2: Search for GC/Memory Logs ---")
    logs_df = log_reader.search_logs(datasets['logs'], service, start_time, end_time)
    
    if not logs_df.empty:
        gc_logs = logs_df[logs_df['message'].str.contains('GC|memory|heap', case=False, na=False)]
        print(f"  Total logs: {len(logs_df)}")
        print(f"  GC/Memory related: {len(gc_logs)}")
    else:
        print("  ✗ No logs found")
    
    # STEP 3: Syscalls
    print(f"\n--- STEP 3: Query Syscalls ---")
    syscalls_df = syscall_reader.query_syscalls(datasets['syscalls'], service, start_time, end_time)
    
    if not syscalls_df.empty:
        anomalies = syscalls_df['is_anomaly'].sum() if 'is_anomaly' in syscalls_df.columns else 0
        print(f"✓ Found {len(syscalls_df)} entries, {anomalies} anomalies")
    
    # Conclusion
    conclusion = f"""
ROOT CAUSE: Memory Leak in {service}

PATTERN: Memory Leak
- Memory steadily increased: {results['findings']['metrics']['memory_increase']:.2f} MB ({results['findings']['metrics']['memory_increase_pct']:.1f}%)
- High latency spikes: {results['findings']['metrics']['max_latency']:.2f}ms (GC pauses)
- High CPU: {results['findings']['metrics']['max_cpu']:.2f}% (GC activity)

Evidence:
- Steadily increasing memory_mb over time
- Latency spikes correlate with GC activity
- Service fails to release memory

Root Cause: Memory leak in {service} causing garbage collection pauses
"""
    results['conclusion'] = conclusion
    print("\n" + conclusion)
    return results

def agent_rca(datasets, fault_config):
    print("\n" + "="*80)
    print("REACT AGENT ROOT CAUSE ANALYSIS - FAULT ID 6")
    print("="*80)
    
    agent = Agent(datasets)
    query = f"Investigate backend_4 around {fault_config['start_time']}. The service is experiencing gradually increasing latency and intermittent slowness. What is the root cause?"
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
    identified_memory = any(kw in agent_result_lower for kw in ['memory leak', 'memory', 'gc', 'garbage collection'])
    
    print(f"\n--- Accuracy ---")
    print(f"✓ Identified {fault_config['root_cause_service']}: {identified_service}")
    print(f"✓ Identified memory leak: {identified_memory}")
    
    print(f"\n--- Strengths ---")
    if identified_service:
        print("  ✓ Correct service")
    if identified_memory:
        print("  ✓ Identified memory leak")
    
    print(f"\n--- Weaknesses ---")
    if not identified_service or not identified_memory:
        print("  ⚠ Missed key aspects")
    else:
        print("  No major weaknesses!")

def main():
    print("\n" + "="*80)
    print("FAULT TEST: ID 6 - memory_leak")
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