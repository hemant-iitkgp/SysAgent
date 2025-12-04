# Complex Anomaly Dataset for OmniRCA

## Overview

Enhanced dataset with **10 realistic, complex anomalies** designed to challenge anomaly detection systems:
- **6 FUNCTIONAL anomalies** (60%) - Business logic failures, data integrity issues
- **4 NON-FUNCTIONAL anomalies** (40%) - Performance degradation, resource exhaustion

These anomalies are significantly more complex than simple performance spikes, featuring:
- Gradual degradation patterns
- Intermittent failures
- Cascading impacts
- Data integrity violations
- Multi-service propagation

---

## 🎯 Why More Complex Anomalies?

### Previous Dataset Limitations
The original dataset had **simple, easy-to-detect anomalies**:
- High CPU → obvious spike
- High memory → clear increase
- Network delay → simple latency increase

### Real-World Reality
Production systems experience **complex, subtle anomalies**:
- Authentication failures that cascade through entire system
- Race conditions that appear intermittently
- Memory leaks that grow gradually over hours
- Data corruption causing downstream validation errors
- Deadlocks with retry storms

---

## 📊 Dataset Statistics

### Scale
- **Metrics**: 3,456,000 rows (48 hours × 20 services)
- **Logs**: 34,560 entries
- **Traces**: 5,301 spans (864 unique traces)
- **Faults**: 10 complex scenarios
- **Services**: 20 microservices
- **Dependencies**: 68 edges

### Anomaly Distribution
- **FUNCTIONAL**: 6 faults (business logic failures)
- **NON-FUNCTIONAL**: 4 faults (performance/resource issues)
- **Duration**: 5-30 minutes per fault
- **Severity**: 0.60-0.90 (high severity)
- **Gap between faults**: Minimum 30 minutes

---

## 🔴 FUNCTIONAL ANOMALIES (6)

### 1. **Data Corruption** ⚠️
**Category**: Functional
**Impact**: Correctness, Data Integrity
**Severity**: 0.81

**Description**: Corrupted data in processing pipeline causing validation failures and retries.

**Symptoms**:
- Sudden spike in validation errors (40% error rate)
- Increased retry attempts
- Data inconsistency alerts
- Downstream service failures

**Metrics Impact**:
- Error rate: +40%
- Latency: 5x increase (due to retries)
- CPU: +30% (error handling overhead)
- Request rate: 30% drop (throughput reduction)

**Why Complex**:
- Not just a simple error spike
- Causes cascading validation failures
- Requires data lineage tracing
- Intermittent corruption patterns

---

### 2. **Authentication Failure** 🔒
**Category**: Functional
**Impact**: Availability, Security
**Severity**: 0.83

**Description**: Authentication service fails, blocking ALL dependent services.

**Symptoms**:
- 95% of requests fail with 401/403 errors
- User login failures across entire system
- Token validation failures
- Immediate request rejections

**Metrics Impact**:
- Error rate: +95% (CRITICAL!)
- Latency: 2x (fast failures)
- Request rate: 90% drop
- CPU: -20% (not processing requests)

**Why Complex**:
- Single point of failure
- Cascades to ALL services
- Hard to distinguish from network issues
- Requires service dependency understanding

**Affected Services**: Auth service + all dependents

---

### 3. **Stale Cache** 🗄️
**Category**: Functional
**Impact**: Data Consistency
**Severity**: 0.64

**Description**: Cache serves stale/invalid data leading to inconsistent responses.

**Symptoms**:
- Data inconsistency between services (60%)
- Stale read errors
- Cache invalidation failures
- Version mismatch errors

**Metrics Impact**:
- Error rate: +25% (intermittent)
- Latency: **0.5x** (faster but WRONG!)
- Cache hit rate: 95% (high but stale!)
- Inconsistency rate: 60%

**Why Complex**:
- **Counter-intuitive**: System appears faster but serves wrong data
- No obvious performance degradation
- Requires cross-service data validation
- Hard to detect without correctness checks

**Affected Services**: Cache + 2 downstream services

---

### 4. **Transaction Deadlock** 🔄
**Category**: Functional
**Impact**: Correctness, Availability
**Severity**: 0.89

**Description**: Database deadlocks causing transaction failures and rollbacks.

**Symptoms**:
- Deadlock detection errors (35%)
- Transaction rollbacks
- Lock timeout errors
- Increased transaction latency

**Metrics Impact**:
- Error rate: +35%
- Latency: 8x (retries and rollbacks)
- CPU: +40% (retry logic overhead)
- Transaction rollback rate: 50%
- Lock contention: 80%

**Why Complex**:
- Requires understanding of transaction isolation
- Retry storms can amplify problem
- Affects multiple database consumers
- Needs lock contention analysis

**Affected Services**: Database + 2 main consumers

---

### 5. **API Version Mismatch** 🔀
**Category**: Functional
**Impact**: Compatibility, Correctness
**Severity**: 0.65

**Description**: API version incompatibility between services causing schema validation failures.

**Symptoms**:
- 400 Bad Request errors (45%)
- Schema validation failures
- Missing required fields
- Type mismatch errors

**Metrics Impact**:
- Error rate: +45%
- Latency: 1.5x
- Schema validation failures: 60%
- Request rate: 40% drop

**Why Complex**:
- Requires API contract understanding
- Not all requests fail (version-dependent)
- Needs schema evolution tracking
- Hard to distinguish from client errors

**Affected Services**: Service + 3 API consumers

---

### 6. **Data Race Condition** 🏁
**Category**: Functional
**Impact**: Correctness, State Consistency
**Severity**: 0.85

**Description**: Race condition from concurrent access causing incorrect state updates.

**Symptoms**:
- Intermittent calculation errors (20%)
- State inconsistency
- Concurrent modification exceptions
- Phantom read/write issues

**Metrics Impact**:
- Error rate: +20% (INTERMITTENT!)
- Latency variance: 3x (high unpredictability)
- CPU: +25%
- Concurrency errors: 40%
- Pattern: **Intermittent** (hardest to detect!)

**Why Complex**:
- **Intermittent**: Doesn't happen consistently
- Timing-dependent
- High latency variance makes detection hard
- Requires concurrency analysis
- Only appears under load

**Affected Services**: Single service (concurrency issue)

---

## 🟡 NON-FUNCTIONAL ANOMALIES (4)

### 7. **Memory Leak** 💧
**Category**: Non-Functional
**Impact**: Performance, Availability
**Severity**: 0.62

**Description**: Gradual memory leak leading to OOM crashes.

**Symptoms**:
- Gradual memory increase over time
- Frequent garbage collection
- GC pause time increase
- Eventually OOM crash

**Metrics Impact**:
- Memory: +150MB (severe leak)
- Memory growth rate: +5 MB/minute
- GC frequency: 4x increase
- CPU: +35% (GC overhead)
- Latency: 6x (GC pauses)
- Pattern: **GRADUAL** degradation

**Why Complex**:
- **Gradual**: Not a sudden spike
- Takes time to manifest
- GC patterns mask root cause
- Requires trend analysis
- Death spiral pattern

**Affected Services**: Single service

---

### 8. **Thread Pool Exhaustion** 🧵
**Category**: Non-Functional
**Impact**: Performance, Throughput
**Severity**: 0.66

**Description**: Thread pool exhaustion causing request queuing and timeouts.

**Symptoms**:
- Request queue buildup (1000+ deep)
- Thread pool at capacity (99%)
- Increased wait times
- Connection pool exhaustion

**Metrics Impact**:
- Latency: **12x increase!**
- Thread utilization: 99%
- Queue depth: +1000 requests
- CPU: -10% (waiting, not processing)
- Request rate: 70% drop
- Timeout rate: +30%

**Why Complex**:
- Counterintuitive: CPU drops while latency spikes
- Requires queue depth monitoring
- Cascades to upstream services
- Hard to distinguish from backend slowness

**Affected Services**: Service + 2 upstream (waiting)

---

### 9. **Disk I/O Saturation** 💾
**Category**: Non-Functional
**Impact**: Performance
**Severity**: 0.64

**Description**: Disk I/O bottleneck slowing all read/write operations.

**Symptoms**:
- High disk I/O wait (90%)
- Disk queue depth saturation (500+)
- Slow read/write operations
- Database query slowdowns

**Metrics Impact**:
- Latency: 10x slower
- Disk I/O wait: 90%
- Disk queue depth: +500
- CPU: -25% (idle, waiting for I/O)
- Throughput: 80% drop
- Read latency: 8x
- Write latency: 10x

**Why Complex**:
- CPU drops while latency spikes (counterintuitive)
- Affects all I/O operations
- Cascades to database consumers
- Requires I/O subsystem monitoring

**Affected Services**: Database + 3 downstream

---

### 10. **Cascading Timeout** ⏱️
**Category**: Non-Functional
**Impact**: Availability, Reliability
**Severity**: 0.80

**Description**: Timeouts propagating through entire service dependency chain.

**Symptoms**:
- Connection timeout errors
- Read timeout errors
- Circuit breakers opening
- Request timeouts cascading upstream

**Metrics Impact**:
- Latency: **15x** (waiting for timeout)
- Error rate: +50% (timeout errors)
- Timeout rate: 70%
- CPU: -30% (idle, waiting)
- Request rate: 85% drop
- Propagation depth: **Multiple levels**

**Why Complex**:
- Cascades through entire call chain
- Affects services multiple hops away
- Circuit breaker interactions
- Requires dependency graph understanding
- Amplification effect

**Affected Services**: Root + ALL upstream services (cascades)

---

## 🎨 Complexity Features

### 1. **Gradual Degradation**
- **Memory leak**: Grows over 15 minutes
- **Not detectable with simple thresholds**
- Requires trend analysis

### 2. **Intermittent Patterns**
- **Race condition**: Only 20-50% of time windows affected
- **Timing-dependent**: Appears/disappears
- Requires statistical anomaly detection

### 3. **Counter-Intuitive Behaviors**
- **Stale cache**: Latency DECREASES but data is WRONG
- **Thread exhaustion**: CPU DROPS while latency SPIKES
- **I/O saturation**: CPU IDLE but system SLOW

### 4. **Cascading Impacts**
- **Auth failure**: Blocks entire system
- **Cascading timeout**: Propagates through chain
- **Deadlock**: Affects multiple consumers

### 5. **Multi-Service Propagation**
- **Transaction deadlock**: 3 services affected
- **API mismatch**: 4 services involved
- **Cascading timeout**: Entire dependency path

---

## 📈 Challenge Levels

| Anomaly | Detection Difficulty | Root Cause Analysis Difficulty | Reason |
|---------|---------------------|--------------------------------|--------|
| **Data Race Condition** | ⚠️⚠️⚠️⚠️⚠️ HARDEST | ⚠️⚠️⚠️⚠️⚠️ HARDEST | Intermittent, timing-dependent |
| **Stale Cache** | ⚠️⚠️⚠️⚠️ VERY HARD | ⚠️⚠️⚠️⚠️ VERY HARD | Counter-intuitive (faster but wrong) |
| **Memory Leak** | ⚠️⚠️⚠️⚠️ VERY HARD | ⚠️⚠️⚠️ HARD | Gradual degradation |
| **Cascading Timeout** | ⚠️⚠️⚠️ HARD | ⚠️⚠️⚠️⚠️ VERY HARD | Multi-hop propagation |
| **Auth Failure** | ⚠️⚠️ MEDIUM | ⚠️⚠️⚠️⚠️ VERY HARD | Single point, but cascades everywhere |
| **Thread Exhaustion** | ⚠️⚠️⚠️ HARD | ⚠️⚠️⚠️ HARD | Counter-intuitive (low CPU) |
| **Transaction Deadlock** | ⚠️⚠️⚠️ HARD | ⚠️⚠️⚠️ HARD | Requires transaction understanding |
| **Disk I/O Saturation** | ⚠️⚠️ MEDIUM | ⚠️⚠️⚠️ HARD | Counter-intuitive (low CPU) |
| **API Mismatch** | ⚠️⚠️ MEDIUM | ⚠️⚠️⚠️ HARD | Partial failures |
| **Data Corruption** | ⚠️⚠️ MEDIUM | ⚠️⚠️⚠️ HARD | Cascading validation errors |

---

## 🔬 Detection Requirements

To successfully detect these anomalies, a system needs:

### For Functional Anomalies:
✅ **Data validation monitoring** (corruption, staleness)
✅ **API contract checking** (version mismatches)
✅ **Transaction monitoring** (deadlocks, rollbacks)
✅ **Authentication flow tracking** (auth failures)
✅ **Concurrency pattern analysis** (race conditions)

### For Non-Functional Anomalies:
✅ **Trend analysis** (memory leaks)
✅ **Resource utilization correlation** (thread pools, disk I/O)
✅ **Queue depth monitoring** (thread exhaustion)
✅ **Multi-hop dependency tracking** (cascading timeouts)
✅ **Counter-intuitive pattern detection** (low CPU + high latency)

---

## 🎯 Why This Tests OmniRCA Better

### Previous Dataset (Too Easy):
- Simple spikes: high_cpu, high_memory
- Obvious patterns
- Single-metric anomalies
- No cascading effects

### New Dataset (Realistic):
- **Complex patterns**: Gradual, intermittent, cascading
- **Multiple metrics involved**: CPU + memory + latency + errors
- **Counter-intuitive**: Some metrics improve while system degrades
- **Cross-service dependencies**: Requires graph understanding
- **Functional correctness**: Not just performance

---

## 📊 Expected Detection Performance

### Simple Anomaly Detector (Threshold-Based):
- **Would detect**: 3-4 out of 10 (30-40%)
- **Would miss**: Race conditions, stale cache, gradual leaks, cascading timeouts

### Advanced ML Model (Supervised):
- **Would detect**: 6-7 out of 10 (60-70%)
- **Would struggle with**: Intermittent patterns, counter-intuitive behaviors

### OmniRCA (Unsupervised + Graph-Based):
- **Target**: 8-9 out of 10 (80-90%)
- **Advantages**: Graph propagation, multi-modal features, reconstruction-based

---

## 🚀 Using the Complex Dataset

### Train with Normal Data:
```bash
cd CODE

# Use complex dataset
./venv/bin/python train_unsupervised.py --data_dir datasets_complex

# Generate detailed analysis
./venv/bin/python src/evaluation/detailed_anomaly_analysis.py --data_dir datasets_complex
```

### Expected Improvements:
1. **Better generalization** - More diverse anomaly patterns
2. **Robustness** - Handles edge cases (intermittent, gradual)
3. **Root cause accuracy** - Multi-service propagation understanding
4. **Real-world readiness** - Complex patterns similar to production

---

## 📁 File Structure

```
CODE/
├── datasets_complex/           # Complex anomaly dataset
│   ├── metrics.csv            # 3.4M rows
│   ├── logs.csv               # 34K entries
│   ├── traces.csv             # 5.3K spans
│   ├── faults.csv             # 10 complex faults
│   └── architecture.pkl
│
├── src/data/
│   ├── complex_fault_injector.py  # NEW! Complex fault generator
│   └── microservice_generator.py  # Base architecture
│
└── generate_complex_dataset.py    # NEW! Dataset generation script
```

---

## 🎓 Anomaly Taxonomy

### By Impact:
- **Correctness**: Data corruption, race conditions, stale cache, API mismatch, deadlock
- **Availability**: Auth failure, cascading timeout
- **Performance**: Memory leak, thread exhaustion, disk I/O saturation

### By Pattern:
- **Sudden**: Auth failure, data corruption, deadlock
- **Gradual**: Memory leak
- **Intermittent**: Race condition
- **Cascading**: Auth failure, cascading timeout
- **Sustained**: Disk I/O saturation, thread exhaustion

### By Root Cause:
- **Code bugs**: Race condition, memory leak
- **Resource limits**: Thread exhaustion, disk I/O saturation
- **Infrastructure**: Cascading timeout
- **Configuration**: API version mismatch
- **Data quality**: Data corruption, stale cache
- **Dependencies**: Auth failure, transaction deadlock

---

## 🔍 Validation Checklist

A good anomaly detection system should:

✅ **Detect gradual degradation** (memory leak over 15 min)
✅ **Catch intermittent failures** (race condition 30-50% of time)
✅ **Identify counter-intuitive patterns** (stale cache, thread exhaustion)
✅ **Track cascading impacts** (auth failure, timeout propagation)
✅ **Distinguish functional vs performance** issues
✅ **Provide accurate root cause** (identify primary service)
✅ **Work without labeled data** (unsupervised learning)

---

## 🎉 Summary

**10 Complex Anomalies:**
- 6 FUNCTIONAL (business logic)
- 4 NON-FUNCTIONAL (performance)

**Key Features:**
- Gradual patterns
- Intermittent failures
- Counter-intuitive behaviors
- Multi-service propagation
- Realistic production scenarios

**Challenge Level:** HARD → Tests true anomaly detection capability!

---

**Generated**: 2025-10-06
**Dataset Size**: 392 MB
**Anomaly Duration**: 5-30 minutes each
**Total Faults**: 10 complex scenarios
**Complexity**: Production-grade realistic patterns
