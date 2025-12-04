import pandas as pd
import yaml
import os
from tqdm import tqdm
from sklearn.metrics import precision_score, recall_score, f1_score
from sklearn.ensemble import IsolationForest

def find_optimal_threshold(config_path='config/settings.yaml'):
    """
    Uses an Isolation Forest model on multiple metrics to find the optimal
    anomaly score threshold by comparing against ground truth labels.
    """
    print("==================================================")
    print("      Starting Optimal Threshold Finder (Isolation Forest)")
    print("==================================================")

    # --- 1. Load Datasets ---
    print("\n--- Phase 1: Loading Datasets ---")
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        paths = config.get('dataset_paths', {})
        
        metrics_path = paths.get('metrics')
        labels_path = paths.get('labels')

        print(f"Loading metrics from '{metrics_path}'...")
        metrics_df = pd.read_csv(metrics_path)
        metrics_df['timestamp'] = pd.to_datetime(metrics_df['timestamp'])
        
        print(f"Loading ground truth labels from '{labels_path}'...")
        labels_df = pd.read_csv(labels_path)
        labels_df['start_time'] = pd.to_datetime(labels_df['start_time'])
        
    except FileNotFoundError as e:
        print(f"Error loading files: {e}")
        return

    # --- 2. Prepare Data for Modeling ---
    print("\n--- Phase 2: Preparing Multi-Metric Data ---")
    
    # Select the features (metrics) we want the model to look at
    features_to_use = ['cpu_percent', 'memory_mb', 'latency_ms', 'error_rate', 'request_rate']
    print(f"Using features: {features_to_use}")
    
    # Resample the data into 60-second windows for all services
    metrics_df.set_index('timestamp', inplace=True)
    window_avg_metrics = metrics_df.groupby('service_name').resample('60S')[features_to_use].mean().reset_index()
    window_avg_metrics.fillna(0, inplace=True) # Fill any empty windows with 0

    # --- 3. Train Isolation Forest and Get Anomaly Scores ---
    print("\n--- Phase 3: Training Isolation Forest and Calculating Scores ---")
    
    # The model will be trained on all the data to learn what "normal" looks like
    model = IsolationForest(contamination='auto', random_state=42)
    
    # We only need the feature columns for training
    training_data = window_avg_metrics[features_to_use]
    
    print("Training the model...")
    model.fit(training_data)
    
    # decision_function gives a score where lower values are more anomalous
    # We invert it so that higher scores mean more anomalous
    anomaly_scores = -model.decision_function(training_data)
    
    scores_df = window_avg_metrics.copy()
    scores_df['anomaly_score'] = anomaly_scores
    print("Anomaly scores calculated for all time windows.")

    # --- 4. Prepare Ground Truth and Find Optimal Threshold ---
    print("\n--- Phase 4: Preparing Ground Truth and Finding Optimal Threshold ---")
    true_anomalies = set()
    for _, row in labels_df[labels_df['is_anomaly']].iterrows():
        for service in metrics_df['service_name'].unique():
             true_anomalies.add((row['start_time'], service))

    scores_df['is_true_anomaly'] = scores_df.apply(
        lambda row: (row['timestamp'], row['service_name']) in true_anomalies, axis=1
    )
    y_true = scores_df['is_true_anomaly'].astype(int)
    
    potential_thresholds = [i * 0.01 for i in range(0, 101)] # Test thresholds from 0.0 to 1.0
    best_f1 = -1
    best_threshold = -1
    
    for threshold in tqdm(potential_thresholds, desc="Testing Thresholds"):
        y_pred = (scores_df['anomaly_score'] > threshold).astype(int)
        f1 = f1_score(y_true, y_pred, zero_division=0)
        
        if f1 > best_f1:
            best_f1 = f1
            best_threshold = threshold

    # --- 5. Report the Results ---
    print("\n==================================================")
    print("      Optimal Threshold Analysis Report")
    print("==================================================")
    
    if best_threshold!= -1:
        y_pred_best = (scores_df['anomaly_score'] > best_threshold).astype(int)
        precision = precision_score(y_true, y_pred_best, zero_division=0)
        recall = recall_score(y_true, y_pred_best, zero_division=0)

        print(f"The optimal anomaly score threshold is: {best_threshold:.2f}")
        print(f"At this threshold, the model achieves:")
        print(f"  - F1-score:  {best_f1:.4f}")
        print(f"  - Precision: {precision:.4f}")
        print(f"  - Recall:    {recall:.4f}")
        print("\nRecommendation: We will use this multi-metric approach in our main anomaly detector.")
    else:
        print("Could not determine an optimal threshold. The model may need further tuning.")

if __name__ == '__main__':
    import warnings
    warnings.filterwarnings("ignore", category=FutureWarning)
    find_optimal_threshold()