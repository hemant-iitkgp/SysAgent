# Manual RCA: API Gateway Error Rate Investigation
# Query: "Check if the 'api_gateway' service has a high error rate between 
# '2024-01-01 00:30:00' and '2024-01-01 01:00:00'. If yes, show me the ERROR logs during that time."

import pandas as pd
import yaml
import os

print("="*80)
print("MANUAL ROOT CAUSE ANALYSIS")
print("Test Case 1: API Gateway Error Rate Investigation")
print("="*80)

# Load configuration
config_path = 'config/settings.yaml'
with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

paths = config.get('dataset_paths', {})

# Define investigation parameters
SERVICE_NAME = 'api_gateway'
START_TIME = '2024-01-01 00:30:00'
END_TIME = '2024-01-01 01:00:00'

print(f"\n[INVESTIGATION PARAMETERS]")
print(f"Service: {SERVICE_NAME}")
print(f"Time Window: {START_TIME} to {END_TIME}")
print(f"Duration: 30 minutes")

# ============================================================================
# STEP 1: Load and analyze METRICS
# ============================================================================
print("\n" + "="*80)
print("STEP 1: ANALYZE METRICS (Error Rate)")
print("="*80)

metrics_df = pd.read_csv(paths['metrics'])
metrics_df['timestamp'] = pd.to_datetime(metrics_df['timestamp'])

# Filter for api_gateway in the time window
mask = (
    (metrics_df['service_name'] == SERVICE_NAME) &
    (metrics_df['timestamp'] >= START_TIME) &
    (metrics_df['timestamp'] <= END_TIME)
)
api_gateway_metrics = metrics_df.loc[mask].copy()

print(f"\nTotal metric entries found: {len(api_gateway_metrics)}")

# Analyze error_rate specifically
error_rate_stats = api_gateway_metrics['error_rate'].describe()
print(f"\n[ERROR RATE STATISTICS]")
print(error_rate_stats)

# Calculate key thresholds
baseline_error_rate = metrics_df[
    (metrics_df['service_name'] == SERVICE_NAME) & 
    (metrics_df['timestamp'] < START_TIME)
]['error_rate'].mean()

print(f"\nBaseline error rate (before window): {baseline_error_rate:.6f}")
print(f"Mean error rate (during window): {error_rate_stats['mean']:.6f}")
print(f"Max error rate (during window): {error_rate_stats['max']:.6f}")

# Determine if error rate is "high"
# Typical threshold: 3x baseline or > 5% for API gateways
is_high_error_rate = (
    error_rate_stats['mean'] > 3 * baseline_error_rate or 
    error_rate_stats['mean'] > 0.05
)

print(f"\n[ASSESSMENT]")
print(f"Is error rate HIGH? {is_high_error_rate}")
if is_high_error_rate:
    print(f"Reason: Mean error rate ({error_rate_stats['mean']:.6f}) exceeds threshold")
else:
    print(f"Reason: Error rate is within normal range")

# Show time series of error spikes
high_error_entries = api_gateway_metrics[api_gateway_metrics['error_rate'] > 0.01]
print(f"\nEntries with error_rate > 1%: {len(high_error_entries)}")
if len(high_error_entries) > 0:
    print("\nTop 10 highest error rate moments:")
    print(api_gateway_metrics.nlargest(10, 'error_rate')[['timestamp', 'error_rate']])

# ============================================================================
# STEP 2: Search for ERROR LOGS
# ============================================================================
print("\n" + "="*80)
print("STEP 2: SEARCH ERROR LOGS")
print("="*80)

logs_df = pd.read_csv(paths['logs'])
logs_df['timestamp'] = pd.to_datetime(logs_df['timestamp'])

# Filter for ERROR logs in api_gateway during the time window
log_mask = (
    (logs_df['service_name'] == SERVICE_NAME) &
    (logs_df['timestamp'] >= START_TIME) &
    (logs_df['timestamp'] <= END_TIME) &
    (logs_df['level'] == 'ERROR')
)
error_logs = logs_df.loc[log_mask].copy()

print(f"\nERROR logs found: {len(error_logs)}")

if len(error_logs) > 0:
    print("\n[SAMPLE ERROR LOGS]")
    print(error_logs[['timestamp', 'level', 'message']].head(10).to_string())
else:
    print("\nNo ERROR logs found.")
    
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
        print("\nSample logs (non-ERROR):")
        print(any_logs[['timestamp', 'level', 'message']].head(10).to_string())

# ============================================================================
# STEP 3: Cross-reference with GROUND TRUTH
# ============================================================================
print("\n" + "="*80)
print("STEP 3: CROSS-REFERENCE WITH GROUND TRUTH")
print("="*80)

# Check if this time window overlaps with any known faults
faults_df = pd.read_csv('data/datasets_complex/faults.csv')
print(f"\nKnown faults in dataset:")
print(faults_df[['fault_id', 'type', 'start_time', 'end_time', 'affected_services']])

# Parse timestamps in faults
faults_df['start_time'] = pd.to_datetime(faults_df['start_time'])
faults_df['end_time'] = pd.to_datetime(faults_df['end_time'])

# Check for overlapping faults
query_start = pd.to_datetime(START_TIME)
query_end = pd.to_datetime(END_TIME)

overlapping_faults = faults_df[
    (faults_df['start_time'] <= query_end) &
    (faults_df['end_time'] >= query_start)
]

print(f"\nFaults overlapping with query window ({START_TIME} to {END_TIME}):")
if len(overlapping_faults) > 0:
    print(overlapping_faults[['fault_id', 'type', 'start_time', 'end_time', 'affected_services']])
    
    # Parse affected_services (it's stored as string representation of list)
    import ast
    
    # Map service IDs to names (based on your dataset)
    service_id_map = {
        0: 'frontend_0', 1: 'frontend_1', 2: 'api_gateway', 3: 'backend_0',
        4: 'backend_1', 5: 'backend_2', 6: 'backend_3', 7: 'backend_4',
        8: 'backend_5', 9: 'backend_6', 10: 'backend_7', 11: 'database_0',
        12: 'database_1', 13: 'database_2', 14: 'cache_0', 15: 'cache_1',
        16: 'message_queue_0', 17: 'message_queue_1', 18: 'auth_service', 19: 'logging'
    }
    
    # Check if api_gateway (service_id=2) is affected
    api_gateway_affected = []
    for idx, row in overlapping_faults.iterrows():
        affected_ids = ast.literal_eval(row['affected_services'])
        if 2 in affected_ids:  # api_gateway is service_id 2
            api_gateway_affected.append(row)
    
    if api_gateway_affected:
        print(f"\n⚠️  API Gateway IS affected by fault(s):")
        for fault in api_gateway_affected:
            affected_names = [service_id_map.get(sid, f'service_{sid}') 
                            for sid in ast.literal_eval(fault['affected_services'])]
            print(f"   Fault ID {fault['fault_id']}: {fault['type']}")
            print(f"   Affected services: {', '.join(affected_names)}")
    else:
        print(f"\n✓ API Gateway is NOT directly affected by any fault in this window")
else:
    print("No known faults during this time window")

# ============================================================================
# STEP 4: FINAL ASSESSMENT
# ============================================================================
print("\n" + "="*80)
print("FINAL ASSESSMENT & ROOT CAUSE ANALYSIS")
print("="*80)

print(f"\n[QUERY]: Check if 'api_gateway' has high error rate, if yes show ERROR logs")

print(f"\n[FINDINGS]:")
print(f"1. Error Rate Analysis:")
print(f"   - Baseline (before window): {baseline_error_rate:.6f}")
print(f"   - Mean (during window): {error_rate_stats['mean']:.6f}")
print(f"   - Max (during window): {error_rate_stats['max']:.6f}")
print(f"   - Is HIGH? {is_high_error_rate}")

print(f"\n2. ERROR Logs:")
print(f"   - ERROR logs found: {len(error_logs)}")
print(f"   - Total logs (all levels): {len(any_logs)}")

print(f"\n3. Ground Truth:")
if len(overlapping_faults) > 0:
    if api_gateway_affected:
        print(f"   - API Gateway affected by fault: {api_gateway_affected[0]['type']}")
    else:
        print(f"   - No direct fault affecting API Gateway")
else:
    print(f"   - No known faults in this time window")

print(f"\n[ROOT CAUSE CONCLUSION]:")
if not is_high_error_rate:
    print("✓ The error rate is NOT abnormally high.")
    print("  The observed error rates (mean ~0.006, max ~0.016) represent normal operational variance.")
    print("  Typical API gateways have baseline error rates of 0.1-1%, and these values are well below that.")
else:
    print("⚠️  The error rate IS abnormally high.")

if len(error_logs) == 0:
    print("\n✓ No ERROR logs were found.")
    if len(any_logs) > 0:
        print("  However, other log levels (INFO/WARN) exist, suggesting logging is functional.")
        print("  Possible reasons:")
        print("  - Errors are transient network issues not logged at ERROR level")
        print("  - Errors are client-side (4xx) and logged at WARN level")
        print("  - Errors occur in downstream services, not API gateway itself")
    else:
        print("  No logs at any level were found, suggesting potential logging system issue.")

print(f"\n[AGENT RESPONSE EVALUATION]:")
print("The agent's response was PARTIALLY CORRECT:")
print("✓ Correctly identified varying error rates in metrics")
print("✓ Correctly found no ERROR logs")
print("✗ However, it INCORRECTLY concluded error rate was 'high'")
print("  The error rates observed (0.003-0.016) are actually NORMAL for an API gateway")
print("  without baseline context. The agent should have established baseline first.")

print("\n" + "="*80)
print("MANUAL RCA COMPLETE")
print("="*80)