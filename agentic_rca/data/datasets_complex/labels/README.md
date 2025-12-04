# Complex Dataset Labels

## Files

1. **window_labels.csv** - Window-level labels (60-second windows)
2. **second_by_second_labels.csv** - Second-level labels (every timestamp)
3. **service_exposure.csv** - Which services affected by which faults

## Window Labels Format

- `window_id`: Sequential window number
- `start_time`, `end_time`: Window time range
- `start_idx`, `end_idx`: Index range in metrics data
- `is_anomaly`: Boolean (True if any fault active)
- `num_faults`: Number of concurrent faults
- `fault_ids`: List of active fault IDs
- `fault_types`: List of fault types
- `fault_categories`: List of categories (functional/non-functional)

## Usage Example

```python
import pandas as pd

# Load window labels
labels = pd.read_csv('datasets_complex/labels/window_labels.csv')

# Filter normal windows
normal_windows = labels[~labels['is_anomaly']]

# Filter anomaly windows
anomaly_windows = labels[labels['is_anomaly']]

# Get windows for specific fault
fault_0_windows = labels[labels['fault_ids'].str.contains('0')]
```

## Statistics

- Total windows: 2,880
- Normal windows: 2,705 (93.9%)
- Anomaly windows: 175 (6.1%)
- Total faults: 10
- Services affected: 12/20
