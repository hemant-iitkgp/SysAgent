# Manual RCA: Backend_1 Traces & CPU Investigation
# Query: "Get traces for 'backend_1' between '2024-01-01 00:30:00' and 
# '2024-01-01 01:30:00' and check if the service had high CPU usage during that time."

import pandas as pd
import yaml
import os

print("="*80)
print("MANUAL ROOT CAUSE ANALYSIS")
print("Test Case 3: Backend_1 Traces & CPU Investigation")
print("="*80)

# Load configuration
config_path = 'config/settings.yaml'
with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

paths = config.get('dataset_paths', {})

# Define investigation parameters
SERVICE_NAME = 'backend_1'
START_TIME = '2024-01-01 00:30:00'
END_TIME = '2024-01-01 01:30:00'

print(f"\n[INVESTIGATION PARAMETERS]")
print(f"Service: {SERVICE_NAME}")
print(f"Time Window: {START_TIME} to {END_TIME}")
print(f"Duration: 60 minutes")

# ============================================================================
# STEP 1: Check CPU USAGE (as requested in query)
# ============================================================================
print("\n" + "="*80)
print("STEP 1: ANALYZE CPU USAGE")
print("="*80)

metrics_df = pd.read_csv(paths['metrics'])
metrics_df['timestamp'] = pd.to_datetime(metrics_df['timestamp'])

# Calculate baseline CPU (1 hour before)
baseline_start = pd.to_datetime(START_TIME) - pd.Timedelta(hours=1)
baseline_end = pd.to_datetime(START_TIME)

baseline_mask = (
    (metrics_df['service_name'] == SERVICE_NAME) &
    (metrics_df['timestamp'] >= baseline_start) &
    (metrics_df['timestamp'] < baseline_end)
)
baseline_cpu = metrics_df.loc[baseline_mask]['cpu_percent']

# Get CPU during investigation window
window_mask = (
    (metrics_df['service_name'] == SERVICE_NAME) &
    (metrics_df['timestamp'] >= START_TIME) &
    (metrics_df['timestamp'] <= END_TIME)
)
window_cpu = metrics_df.loc[window_mask, 'cpu_percent']

print(f"\nTotal CPU metric entries in window: {len(window_cpu)}")

# Calculate statistics
baseline_stats = baseline_cpu.describe()
window_stats = window_cpu.describe()

print(f"\n[CPU USAGE COMPARISON]")
print(f"{'Metric':<20} {'Baseline (%)':<20} {'Window (%)':<20} {'Change':<15}")
print("-" * 75)
print(f"{'Mean':<20} {baseline_stats['mean']:>19.2f} {window_stats['mean']:>19.2f} {((window_stats['mean'] - baseline_stats['mean']) / baseline_stats['mean'] * 100):>14.1f}%")
print(f"{'Median (p50)':<20} {baseline_stats['50%']:>19.2f} {window_stats['50%']:>19.2f} {((window_stats['50%'] - baseline_stats['50%']) / baseline_stats['50%'] * 100):>14.1f}%")
print(f"{'p75':<20} {baseline_stats['75%']:>19.2f} {window_stats['75%']:>19.2f} {((window_stats['75%'] - baseline_stats['75%']) / baseline_stats['75%'] * 100):>14.1f}%")
print(f"{'Max':<20} {baseline_stats['max']:>19.2f} {window_stats['max']:>19.2f} {((window_stats['max'] - baseline_stats['max']) / baseline_stats['max'] * 100):>14.1f}%")

# Determine if CPU is high
# Thresholds: >70% mean is high, >80% sustained is critical
mean_increase_pct = ((window_stats['mean'] - baseline_stats['mean']) / baseline_stats['mean'] * 100)

is_high_cpu = (window_stats['mean'] > 70) or (mean_increase_pct > 50)

print(f"\n[CPU ASSESSMENT]")
print(f"Mean CPU: {window_stats['mean']:.2f}%")
print(f"Change from baseline: {mean_increase_pct:.1f}%")
print(f"Is CPU HIGH? {is_high_cpu}")

if is_high_cpu:
    print(f"Reason: Mean CPU > 70% or increased >50% from baseline")
else:
    print(f"Reason: CPU usage is within normal operational range (<70%)")

# Show CPU timeline
backend_metrics = metrics_df.loc[window_mask].copy()
print(f"\nTop 10 highest CPU moments:")
print(backend_metrics.nlargest(10, 'cpu_percent')[['timestamp', 'cpu_percent']])

# ============================================================================
# STEP 2: Retrieve TRACES (as requested in query)
# ============================================================================
print("\n" + "="*80)
print("STEP 2: RETRIEVE TRACES")
print("="*80)

traces_df = pd.read_csv(paths['traces'])
traces_df['start_time'] = pd.to_datetime(traces_df['start_time'])

# Filter for traces involving backend_1
trace_mask = (
    (traces_df['service_name'] == SERVICE_NAME) &
    (traces_df['start_time'] >= START_TIME) &
    (traces_df['start_time'] <= END_TIME)
)
backend_traces = traces_df.loc[trace_mask].copy()

print(f"\nTraces found for {SERVICE_NAME}: {len(backend_traces)} spans")

if len(backend_traces) > 0:
    # Get unique trace IDs
    unique_traces = backend_traces['trace_id'].nunique()
    print(f"Unique traces: {unique_traces}")
    
    # Analyze trace characteristics
    print(f"\n[TRACE STATISTICS]")
    print(f"Total spans: {len(backend_traces)}")
    print(f"Mean duration: {backend_traces['duration_ms'].mean():.2f} ms")
    print(f"Max duration: {backend_traces['duration_ms'].max():.2f} ms")
    print(f"Success rate: {backend_traces['success'].mean()*100:.1f}%")
    
    # Show sample traces
    print(f"\nSample traces (first 10 spans):")
    print(backend_traces[['trace_id', 'span_id', 'start_time', 'duration_ms', 'success']].head(10).to_string())
    
    # Check for failures
    failed_traces = backend_traces[~backend_traces['success']]
    if len(failed_traces) > 0:
        print(f"\n⚠️  Found {len(failed_traces)} failed spans:")
        print(failed_traces[['trace_id', 'span_id', 'start_time', 'duration_ms']].head().to_string())
else:
    print("\n✓ No traces found for this service during the time window")
    print("  Possible reasons:")
    print("  - Service was not processing requests")
    print("  - Trace collection issue")
    print("  - Service was idle/in maintenance")

# ============================================================================
# STEP 3: CORRELATION ANALYSIS
# ============================================================================
print("\n" + "="*80)
print("STEP 3: CORRELATION ANALYSIS (CPU vs Traces)")
print("="*80)

if len(backend_traces) > 0 and is_high_cpu:
    print("⚠️  High CPU with active traces detected")
    print("  High load: traces show active request processing causing CPU usage")
    
    # Calculate request rate from traces
    trace_count = len(backend_traces)
    duration_hours = (pd.to_datetime(END_TIME) - pd.to_datetime(START_TIME)).total_seconds() / 3600
    request_rate = trace_count / duration_hours
    print(f"  Request rate: ~{request_rate:.0f} traces/hour")
    
elif len(backend_traces) > 0 and not is_high_cpu:
    print("✓ Normal CPU with active traces")
    print("  Service processing requests efficiently without high CPU load")
    
elif len(backend_traces) == 0 and is_high_cpu:
    print("⚠️  High CPU without traces is unusual")
    print("  Possible causes:")
    print("  - Background processing (batch jobs, cleanup)")
    print("  - Trace collection failure")
    print("  - Internal loops or deadlocks")
    
else:
    print("✓ Low CPU and no traces")
    print("  Service appears idle or not receiving traffic")

# ============================================================================
# STEP 4: Cross-reference with GROUND TRUTH
# ============================================================================
print("\n" + "="*80)
print("STEP 4: CROSS-REFERENCE WITH GROUND TRUTH")
print("="*80)

faults_df = pd.read_csv('data/datasets_complex/faults.csv')
faults_df['start_time'] = pd.to_datetime(faults_df['start_time'])
faults_df['end_time'] = pd.to_datetime(faults_df['end_time'])

# Map service IDs to names
service_id_map = {
    0: 'frontend_0', 1: 'frontend_1', 2: 'api_gateway', 3: 'backend_0',
    4: 'backend_1', 5: 'backend_2', 6: 'backend_3', 7: 'backend_4',
    8: 'backend_5', 9: 'backend_6', 10: 'backend_7', 11: 'database_0',
    12: 'database_1', 13: 'database_2', 14: 'cache_0', 15: 'cache_1',
    16: 'message_queue_0', 17: 'message_queue_1', 18: 'auth_service', 19: 'logging'
}

# Check for overlapping faults
query_start = pd.to_datetime(START_TIME)
query_end = pd.to_datetime(END_TIME)

overlapping_faults = faults_df[
    (faults_df['start_time'] <= query_end) &
    (faults_df['end_time'] >= query_start)
]

print(f"\nFaults overlapping with query window:")
if len(overlapping_faults) > 0:
    print(overlapping_faults[['fault_id', 'type', 'start_time', 'end_time', 'affected_services']])
    
    import ast
    # Check if backend_1 (service_id=4) is affected
    backend_affected = []
    for idx, row in overlapping_faults.iterrows():
        affected_ids = ast.literal_eval(row['affected_services'])
        if 4 in affected_ids:  # backend_1 is service_id 4
            backend_affected.append(row)
    
    if len(backend_affected) > 0:
        print(f"\n⚠️  Backend_1 IS affected by fault(s):")
        for fault in backend_affected:
            affected_names = [service_id_map.get(sid, f'service_{sid}') 
                            for sid in ast.literal_eval(fault['affected_services'])]
            print(f"   Fault ID {fault['fault_id']}: {fault['type']}")
            print(f"   Time: {fault['start_time']} to {fault['end_time']}")
            print(f"   Affected services: {', '.join(affected_names)}")
    else:
        print(f"\n✓ Backend_1 is NOT directly affected by any fault")
else:
    print("No known faults during this time window")
    backend_affected = []  # Initialize for later use

# ============================================================================
# STEP 5: FINAL ASSESSMENT
# ============================================================================
print("\n" + "="*80)
print("FINAL ASSESSMENT & ROOT CAUSE ANALYSIS")
print("="*80)

print(f"\n[QUERY]: Get traces and check if service had high CPU usage")

print(f"\n[FINDINGS]:")
print(f"1. CPU Usage:")
print(f"   - Baseline mean: {baseline_stats['mean']:.2f}%")
print(f"   - Window mean: {window_stats['mean']:.2f}%")
print(f"   - Is HIGH? {is_high_cpu}")

print(f"\n2. Traces:")
print(f"   - Spans found: {len(backend_traces)}")
if len(backend_traces) > 0:
    print(f"   - Unique traces: {backend_traces['trace_id'].nunique()}")
    print(f"   - Success rate: {backend_traces['success'].mean()*100:.1f}%")
    print(f"   - Mean duration: {backend_traces['duration_ms'].mean():.2f} ms")

print(f"\n3. Correlation:")
if len(backend_traces) > 0 and is_high_cpu:
    print(f"   - Active traces with high CPU load")
elif len(backend_traces) == 0 and not is_high_cpu:
    print(f"   - No traces, normal CPU (idle state)")
elif len(backend_traces) > 0 and not is_high_cpu:
    print(f"   - Active traces with normal CPU (efficient processing)")
else:
    print(f"   - No traces but high CPU (unusual - background work?)")

print(f"\n4. Ground Truth:")
if len(backend_affected) > 0:
    print(f"   - Backend_1 affected by: {backend_affected[0]['type']}")
else:
    print(f"   - No known faults affecting backend_1")

print(f"\n[ROOT CAUSE CONCLUSION]:")
if len(backend_traces) == 0 and not is_high_cpu:
    print("✓ Backend_1 appears idle during this period")
    print("  No request traces and CPU usage is normal")
    print("  This is expected behavior - service not receiving traffic")
elif len(backend_traces) > 0 and not is_high_cpu:
    print("✓ Backend_1 processing requests normally")
    print("  Traces present with healthy CPU levels (<70%)")
    print("  No performance issues detected")
elif len(backend_traces) == 0 and is_high_cpu:
    print("⚠️  High CPU without traces is unusual:")
    print("  - Possible background processing or batch jobs")
    print("  - Trace collection may be failing")
    print("  - Internal deadlock or infinite loop")
else:
    print("⚠️  High CPU with active traces:")
    print("  - Service under heavy load")
    print(f"  - Processing {backend_traces['trace_id'].nunique()} traces")
    print("  - May indicate resource-intensive operations or inefficient code")

print(f"\n[AGENT RESPONSE EVALUATION]:")
agent_issues = []

# Check traces retrieval
if len(backend_traces) == 0:
    if window_stats['mean'] > 20:  # CPU was active
        print("⚠️  Agent correctly found no traces")
        print("  But should have questioned WHY (CPU active but no traces)")
        agent_issues.append("Missed correlation analysis")
    else:
        print("✓ Agent correctly identified no traces (service idle)")
else:
    print("⚠️  Agent should have shown trace details")
    agent_issues.append("Should show trace statistics")

# Check CPU assessment
if is_high_cpu:
    print("⚠️  Agent should have flagged HIGH CPU usage")
    agent_issues.append("Missed high CPU detection")
else:
    print("✓ Agent correctly identified normal CPU levels")

# Check correlation
if len(backend_traces) == 0 and not is_high_cpu:
    print("✓ Agent correctly correlated idle state (no traces + normal CPU)")
else:
    print("⚠️  Agent should have correlated CPU and trace activity")
    agent_issues.append("Weak correlation analysis")

if len(agent_issues) == 0:
    print("\n✅ AGENT RESPONSE: CORRECT")
else:
    print(f"\n❌ AGENT RESPONSE: NEEDS IMPROVEMENT")
    print("Issues found:")
    for issue in agent_issues:
        print(f"  - {issue}")

print("\n" + "="*80)
print("MANUAL RCA COMPLETE")
print("="*80)