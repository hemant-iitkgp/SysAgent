# Manual RCA: Database_0 Latency Investigation
# Query: "Find ERROR logs in 'database_0' between '2024-01-01 01:00:00' and 
# '2024-01-01 02:00:00', then check if there was a corresponding spike in latency."

import pandas as pd
import yaml
import os

print("="*80)
print("MANUAL ROOT CAUSE ANALYSIS")
print("Test Case 2: Database_0 Latency Investigation")
print("="*80)

# Load configuration
config_path = 'config/settings.yaml'
with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

paths = config.get('dataset_paths', {})

# Define investigation parameters
SERVICE_NAME = 'database_0'
START_TIME = '2024-01-01 01:00:00'
END_TIME = '2024-01-01 02:00:00'

print(f"\n[INVESTIGATION PARAMETERS]")
print(f"Service: {SERVICE_NAME}")
print(f"Time Window: {START_TIME} to {END_TIME}")
print(f"Duration: 60 minutes")

# ============================================================================
# STEP 1: Search for ERROR LOGS (as requested in query)
# ============================================================================
print("\n" + "="*80)
print("STEP 1: SEARCH ERROR LOGS")
print("="*80)

logs_df = pd.read_csv(paths['logs'])
logs_df['timestamp'] = pd.to_datetime(logs_df['timestamp'])

# Filter for ERROR logs
log_mask = (
    (logs_df['service_name'] == SERVICE_NAME) &
    (logs_df['timestamp'] >= START_TIME) &
    (logs_df['timestamp'] <= END_TIME) &
    (logs_df['level'] == 'ERROR')
)
error_logs = logs_df.loc[log_mask].copy()

print(f"\nERROR logs found: {len(error_logs)}")

if len(error_logs) > 0:
    print("\n[ERROR LOGS]")
    print(error_logs[['timestamp', 'level', 'message']].to_string())
else:
    print("\n✓ No ERROR logs found.")
    
    # Check if there are ANY logs for this service during this time
    any_log_mask = (
        (logs_df['service_name'] == SERVICE_NAME) &
        (logs_df['timestamp'] >= START_TIME) &
        (logs_df['timestamp'] <= END_TIME)
    )
    any_logs = logs_df.loc[any_log_mask]
    print(f"\nTotal logs (all levels) for {SERVICE_NAME} during this window: {len(any_logs)}")
    
    if len(any_logs) > 0:
        print("\nLog level distribution:")
        print(any_logs['level'].value_counts())

# ============================================================================
# STEP 2: Check for LATENCY SPIKE (correlation check)
# ============================================================================
print("\n" + "="*80)
print("STEP 2: ANALYZE LATENCY (Check for Spike)")
print("="*80)

metrics_df = pd.read_csv(paths['metrics'])
metrics_df['timestamp'] = pd.to_datetime(metrics_df['timestamp'])

# Calculate baseline latency (1 hour before)
baseline_start = pd.to_datetime(START_TIME) - pd.Timedelta(hours=1)
baseline_end = pd.to_datetime(START_TIME)

baseline_mask = (
    (metrics_df['service_name'] == SERVICE_NAME) &
    (metrics_df['timestamp'] >= baseline_start) &
    (metrics_df['timestamp'] < baseline_end)
)
baseline_latency = metrics_df.loc[baseline_mask]['latency_ms']

# Get latency during investigation window
window_mask = (
    (metrics_df['service_name'] == SERVICE_NAME) &
    (metrics_df['timestamp'] >= START_TIME) &
    (metrics_df['timestamp'] <= END_TIME)
)
window_latency = metrics_df.loc[window_mask, 'latency_ms']

print(f"\nTotal latency entries in window: {len(window_latency)}")

# Calculate statistics
baseline_stats = baseline_latency.describe()
window_stats = window_latency.describe()

print(f"\n[LATENCY COMPARISON]")
print(f"{'Metric':<20} {'Baseline (ms)':<20} {'Window (ms)':<20} {'Change':<15}")
print("-" * 75)
print(f"{'Mean':<20} {baseline_stats['mean']:>19.2f} {window_stats['mean']:>19.2f} {((window_stats['mean'] - baseline_stats['mean']) / baseline_stats['mean'] * 100):>14.1f}%")
print(f"{'Median (p50)':<20} {baseline_stats['50%']:>19.2f} {window_stats['50%']:>19.2f} {((window_stats['50%'] - baseline_stats['50%']) / baseline_stats['50%'] * 100):>14.1f}%")
print(f"{'p95':<20} {baseline_stats['75%']:>19.2f} {window_stats['75%']:>19.2f} {((window_stats['75%'] - baseline_stats['75%']) / baseline_stats['75%'] * 100):>14.1f}%")
print(f"{'Max':<20} {baseline_stats['max']:>19.2f} {window_stats['max']:>19.2f} {((window_stats['max'] - baseline_stats['max']) / baseline_stats['max'] * 100):>14.1f}%")

# Determine if latency is elevated
# Threshold: >20% increase in mean OR >50% increase in p95
mean_increase_pct = ((window_stats['mean'] - baseline_stats['mean']) / baseline_stats['mean'] * 100)
p95_increase_pct = ((window_stats['75%'] - baseline_stats['75%']) / baseline_stats['75%'] * 100)

is_latency_spike = (mean_increase_pct > 20) or (p95_increase_pct > 50)

print(f"\n[ASSESSMENT]")
print(f"Mean increase: {mean_increase_pct:.1f}%")
print(f"P95 increase: {p95_increase_pct:.1f}%")
print(f"Is latency ELEVATED? {is_latency_spike}")

if is_latency_spike:
    print(f"Reason: Latency increased significantly above baseline")
else:
    print(f"Reason: Latency is within normal variance of baseline")

# Show top latency spikes
database_metrics = metrics_df.loc[window_mask].copy()
print(f"\nTop 10 highest latency moments:")
print(database_metrics.nlargest(10, 'latency_ms')[['timestamp', 'latency_ms']])

# ============================================================================
# STEP 3: CORRELATION ANALYSIS
# ============================================================================
print("\n" + "="*80)
print("STEP 3: CORRELATION ANALYSIS")
print("="*80)

if len(error_logs) > 0 and is_latency_spike:
    print("✓ Both ERROR logs AND latency spike detected")
    print("  Strong correlation suggests errors caused latency increase")
elif len(error_logs) > 0 and not is_latency_spike:
    print("⚠️  ERROR logs found but NO latency spike")
    print("  Errors may be functional without performance impact")
elif len(error_logs) == 0 and is_latency_spike:
    print("⚠️  Latency spike found but NO ERROR logs")
    print("  Performance degradation not reflected in error logging")
    print("  Possible causes: resource contention, slow queries, I/O saturation")
else:
    print("✓ Neither ERROR logs nor latency spike detected")
    print("  System appears healthy during this period")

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
    # Check if database_0 (service_id=11) is affected
    database_affected = []
    for idx, row in overlapping_faults.iterrows():
        affected_ids = ast.literal_eval(row['affected_services'])
        if 11 in affected_ids:  # database_0 is service_id 11
            database_affected.append(row)
    
    if len(database_affected) > 0:
        print(f"\n⚠️  Database_0 IS affected by fault(s):")
        for fault in database_affected:
            affected_names = [service_id_map.get(sid, f'service_{sid}') 
                            for sid in ast.literal_eval(fault['affected_services'])]
            print(f"   Fault ID {fault['fault_id']}: {fault['type']}")
            print(f"   Time: {fault['start_time']} to {fault['end_time']}")
            print(f"   Affected services: {', '.join(affected_names)}")
    else:
        print(f"\n✓ Database_0 is NOT directly affected by any fault")
else:
    print("No known faults during this time window")
    database_affected = []  # Initialize for later use

# ============================================================================
# STEP 5: FINAL ASSESSMENT
# ============================================================================
print("\n" + "="*80)
print("FINAL ASSESSMENT & ROOT CAUSE ANALYSIS")
print("="*80)

print(f"\n[QUERY]: Find ERROR logs, then check for latency spike")

print(f"\n[FINDINGS]:")
print(f"1. ERROR Logs:")
print(f"   - ERROR logs found: {len(error_logs)}")

print(f"\n2. Latency Analysis:")
print(f"   - Baseline mean: {baseline_stats['mean']:.2f} ms")
print(f"   - Window mean: {window_stats['mean']:.2f} ms")
print(f"   - Change: {mean_increase_pct:.1f}%")
print(f"   - Is ELEVATED? {is_latency_spike}")

print(f"\n3. Correlation:")
if len(error_logs) > 0 and is_latency_spike:
    print(f"   - Strong correlation: Errors + Latency spike")
elif len(error_logs) == 0 and is_latency_spike:
    print(f"   - Weak correlation: Latency spike without errors")
elif len(error_logs) > 0 and not is_latency_spike:
    print(f"   - Weak correlation: Errors without latency impact")
else:
    print(f"   - No correlation: Neither present")

print(f"\n4. Ground Truth:")
if len(database_affected) > 0:
    print(f"   - Database_0 affected by: {database_affected[0]['type']}")
else:
    print(f"   - No known faults affecting database_0")

print(f"\n[ROOT CAUSE CONCLUSION]:")
if len(error_logs) == 0 and not is_latency_spike:
    print("✓ Database_0 operated normally during this period")
    print("  No ERROR logs and latency remained stable")
elif len(error_logs) == 0 and is_latency_spike:
    print("⚠️  Latency spike without ERROR logs suggests:")
    print("  - Performance degradation (resource contention, slow queries)")
    print("  - I/O saturation or network issues")
    print("  - Non-error-level issues not captured in logs")
elif len(error_logs) > 0 and not is_latency_spike:
    print("⚠️  ERROR logs without latency impact suggests:")
    print("  - Functional errors (validation, constraint violations)")
    print("  - Errors handled quickly without performance impact")
else:
    print("⚠️  Both ERROR logs and latency spike detected:")
    print("  - Strong correlation suggests error condition caused performance degradation")

print(f"\n[AGENT RESPONSE EVALUATION]:")
agent_correct = True
if len(error_logs) == 0:
    print("✓ Agent correctly identified no ERROR logs")
else:
    print("⚠️  Agent should have shown the ERROR logs")
    agent_correct = False

if is_latency_spike:
    print("⚠️  Agent should have identified the latency spike")
    agent_correct = False
else:
    print("✓ Agent correctly identified no significant latency spike")

if agent_correct:
    print("\n✅ AGENT RESPONSE: CORRECT")
else:
    print("\n❌ AGENT RESPONSE: NEEDS IMPROVEMENT")

print("\n" + "="*80)
print("MANUAL RCA COMPLETE")
print("="*80)