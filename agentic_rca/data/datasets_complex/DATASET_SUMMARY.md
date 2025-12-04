# OmniRCA Dataset Summary

## Complete Multi-Modal Dataset

The OmniRCA project now includes a complete **4-modality dataset** for microservice anomaly detection:

### Dataset Location
```
CODE/datasets_complex/
```

### Dataset Contents

| Modality | File | Size | Records | Description |
|----------|------|------|---------|-------------|
| **1. Metrics** | `metrics.csv` | ~300 MB | 3,456,000 | Performance metrics (CPU, memory, latency, etc.) sampled every 1 second |
| **2. Logs** | `logs.csv` | ~15 MB | 34,560 | Application logs with varying levels (INFO, WARN, ERROR) |
| **3. Traces** | `traces.csv` | ~2 MB | 5,280 | Distributed traces showing request flows across services |
| **4. System Calls** | `syscalls.csv` | 17.72 MB | 57,600 | System call statistics (read, write, socket, etc.) sampled every 1 minute |

### Dataset Characteristics

**Duration**: 48 hours (2024-01-01 00:00:00 to 2024-01-02 23:59:00)

**Services**: 20 microservices
- 2 frontends
- 8 backends
- 3 databases
- 2 caches
- 2 message queues
- 1 API gateway
- 1 auth service
- 1 logging service

**Anomalies**: 10 complex fault scenarios
- **6 Functional Faults**: data_corruption, authentication_failure, stale_cache, transaction_deadlock, api_version_mismatch, data_race_condition
- **4 Non-Functional Faults**: memory_leak, thread_pool_exhaustion, disk_io_saturation, cascading_timeout

**Normal vs Anomaly Distribution**:
- **Metrics**: 99.4% normal, 0.6% anomaly
- **Syscalls**: 99.4% normal, 0.6% anomaly

---

## System Call Data Details

### Sampling Strategy
- **Frequency**: Every 60 seconds (1 minute intervals)
- **Coverage**: All 20 services
- **Total Records**: 57,600 (2,880 timestamps × 20 services)

### System Call Statistics

**Total System Calls**: 345,610,170 calls over 48 hours

**Distribution by Call Type**:
```
read    : 102,102,423 calls (29.5%)
write   :  83,093,385 calls (24.0%)
open    :  25,898,822 calls (7.5%)
close   :  25,898,822 calls (7.5%)
socket  :  23,482,259 calls (6.8%)
send    : ~20,000,000 calls
recv    : ~19,000,000 calls
fsync   :  ~8,000,000 calls
mmap    :  ~7,000,000 calls
```

### Error Rates
- **Normal Operation**: 1.0% error rate (~3.5M errors)
- **During Anomalies**: 15.0% error rate (15x increase)

### Metrics Captured Per Record

For each service at each timestamp:

**Aggregate Metrics**:
- `total_syscalls`: Total system calls in the 60-second window
- `error_count`: Number of failed calls (return code < 0)
- `error_rate`: Proportion of failed calls
- `avg_duration_us`: Average call duration in microseconds
- `p95_duration_us`: 95th percentile duration
- `p99_duration_us`: 99th percentile duration
- `is_anomaly`: Boolean flag indicating if service had a fault at this time

**Per-Syscall Breakdown** (for each of 9 syscall types):
- `syscall_{type}_count`: Number of calls of this type
- `syscall_{type}_errors`: Number of errors for this type
- `syscall_{type}_avg_duration`: Average duration for this type

**Tracked System Calls**: read, write, open, close, socket, send, recv, fsync, mmap

---

## Data Schema

### metrics.csv
```csv
timestamp,service_id,service_name,cpu_usage,memory_usage_mb,latency_ms,
request_count,error_count,network_bytes_in,network_bytes_out,is_anomaly
```

### logs.csv
```csv
timestamp,service_id,service_name,level,message,is_anomaly
```

### traces.csv
```csv
trace_id,span_id,parent_span_id,service_id,service_name,operation,
start_time,duration_ms,status,is_anomaly
```

### syscalls.csv
```csv
timestamp,service_id,service_name,total_syscalls,error_count,error_rate,
avg_duration_us,p95_duration_us,p99_duration_us,is_anomaly,
syscall_read_count,syscall_read_errors,syscall_read_avg_duration,
syscall_write_count,syscall_write_errors,syscall_write_avg_duration,
...
(continues for all 9 syscall types)
```

---

## Anomaly Patterns

The system call data exhibits distinct patterns during anomalies:

### Normal Operation
- **Error rate**: ~1%
- **Avg duration**: 30-80 μs
- **Variance**: Low (consistent performance)

### During Anomalies
- **Error rate**: ~15% (15x increase)
- **Avg duration**: 250-1000 μs (5-20x slower)
- **Variance**: High (unstable performance)

### Example Anomaly Signatures

**Memory Leak** (gradual degradation):
- Increasing `mmap` calls over time
- Rising average durations
- Growing error rates

**Thread Pool Exhaustion**:
- Spike in `socket`, `send`, `recv` errors
- Long tail in p99 durations
- Sudden error rate jump

**Disk I/O Saturation**:
- High `read`, `write`, `fsync` errors
- Extreme p99 latencies (100x normal)
- Cascading to dependent services

**Authentication Failure**:
- Concentrated errors in auth_service syscalls
- Ripple effect to all services making auth calls
- Network syscall (socket, send, recv) failures

---

## Usage Examples

### Loading System Call Data

```python
import pandas as pd

# Load syscall data
syscalls = pd.read_csv('datasets_complex/syscalls.csv')
syscalls['timestamp'] = pd.to_datetime(syscalls['timestamp'])

# Filter anomalous periods
anomalies = syscalls[syscalls['is_anomaly'] == True]

# Analyze error rates
print(f"Normal error rate: {syscalls[~syscalls['is_anomaly']]['error_rate'].mean():.3f}")
print(f"Anomaly error rate: {syscalls[syscalls['is_anomaly']]['error_rate'].mean():.3f}")

# Check specific service
auth_service = syscalls[syscalls['service_name'] == 'auth_service']
print(f"Auth service syscalls: {auth_service['total_syscalls'].sum():,}")
```

### Correlating with Other Modalities

```python
import pandas as pd

# Load all modalities
metrics = pd.read_csv('datasets_complex/metrics.csv', parse_dates=['timestamp'])
logs = pd.read_csv('datasets_complex/logs.csv', parse_dates=['timestamp'])
traces = pd.read_csv('datasets_complex/traces.csv', parse_dates=['start_time'])
syscalls = pd.read_csv('datasets_complex/syscalls.csv', parse_dates=['timestamp'])

# Find anomalies in all modalities at a specific time
anomaly_time = pd.Timestamp('2024-01-01 12:30:00')
window = pd.Timedelta('5 minutes')

metrics_anom = metrics[
    (metrics['timestamp'] >= anomaly_time - window) &
    (metrics['timestamp'] <= anomaly_time + window) &
    (metrics['is_anomaly'] == True)
]

syscalls_anom = syscalls[
    (syscalls['timestamp'] >= anomaly_time - window) &
    (syscalls['timestamp'] <= anomaly_time + window) &
    (syscalls['is_anomaly'] == True)
]

print(f"Services affected in metrics: {metrics_anom['service_name'].unique()}")
print(f"Services affected in syscalls: {syscalls_anom['service_name'].unique()}")
```

---

## Related Documentation

- **[FAULT_ENCYCLOPEDIA.md](FAULT_ENCYCLOPEDIA.md)**: Detailed description of all 10 fault types with real-world examples
- **[PLOT_INDEX.md](PLOT_INDEX.md)**: Location and description of all visualization plots
- **[MASTER_INDEX.md](MASTER_INDEX.md)**: Complete project navigation guide
- **[datasets_complex/labels/](datasets_complex/labels/)**: Anomaly labels at window and second-level granularity

---

## Generation Scripts

- **[generate_complex_dataset.py](generate_complex_dataset.py)**: Generates metrics, logs, and traces
- **[add_syscalls_fast.py](add_syscalls_fast.py)**: Generates system call data (optimized version)

---

## Dataset Statistics Summary

```
Total Size:        ~335 MB
Total Records:     3,553,440
Time Range:        48 hours
Services:          20
Anomaly Scenarios: 10
Modalities:        4 (metrics, logs, traces, syscalls)
Sampling Rates:    1s (metrics), variable (logs), per-request (traces), 60s (syscalls)
```

**Key Insight**: The multi-modal nature allows the anomaly detection model to learn complementary patterns:
- **Metrics**: High-level resource usage patterns
- **Logs**: Application-level error messages
- **Traces**: Request flow and dependency patterns
- **Syscalls**: Low-level OS interaction patterns

This comprehensive dataset enables robust unsupervised anomaly detection for zero-day fault identification in microservice architectures.
