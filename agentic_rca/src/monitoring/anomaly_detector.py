import pandas as pd
from data_tools import metrics_reader
from tqdm import tqdm
from sklearn.ensemble import IsolationForest

def run_detection_cycle(datasets: dict, config: dict):
    """
    Simulates a monitoring cycle, scans metrics for anomalies using a multi-metric
    Isolation Forest model, and generates alerts.

    Args:
        datasets (dict): The dictionary of pre-loaded DataFrames from the loader.
        config (dict): The application's configuration dictionary.

    Returns:
        list: A list of dictionaries, where each dictionary is a structured alert.
    """
    print("\n--- Starting Phase 2: Anomaly Detection Cycle (Isolation Forest) ---")
    
    metrics_df = datasets.get('metrics')
    if metrics_df is None or metrics_df.empty:
        print("Metrics DataFrame is not available. Skipping anomaly detection.")
        return

    detection_config = config.get('anomaly_detection', {})
    window_seconds = detection_config.get('monitoring_window_seconds', 60)
    anomaly_threshold = detection_config.get('anomaly_score_threshold', 0.0)
    latency_threshold = detection_config.get('latency_ms_threshold', 1000.0)

    # Use a temporary DataFrame for training to avoid modifying the original
    temp_metrics_df_for_training = metrics_df.copy()
    temp_metrics_df_for_training.set_index('timestamp', inplace=True)

    print("Preparing data and training the Isolation Forest model...")
    
    features_to_use = ['cpu_percent', 'memory_mb', 'latency_ms', 'error_rate', 'request_rate']
    print(f"Using features for detection: {features_to_use}")
    
    training_df = temp_metrics_df_for_training.groupby('service_name').resample('60S')[features_to_use].mean().reset_index()
    training_df.fillna(0, inplace=True)
    
    model = IsolationForest(contamination='auto', random_state=42)
    model.fit(training_df[features_to_use])
    print("Model training complete.")

    start_time = metrics_df['timestamp'].min()
    end_time = metrics_df['timestamp'].max()
    all_services = metrics_df['service_name'].unique()
    
    print(f"\nMonitoring time range from {start_time} to {end_time}")
    print(f"Using a monitoring window of {window_seconds} seconds.")
    print(f"Alerting if anomaly_score > {anomaly_threshold} or avg_latency_ms > {latency_threshold}\n")
    
    generated_alerts =[]
    current_time = start_time
    
    total_steps = int((end_time - start_time).total_seconds() / window_seconds) + 1
    
    with tqdm(total=total_steps, desc="Analyzing Time Windows", unit="minute") as pbar:
        while current_time < end_time:
            window_start = current_time
            window_end = current_time + pd.Timedelta(seconds=window_seconds)

            for service in all_services:
                service_metrics_window = metrics_reader.query_metrics(
                    metrics_df=metrics_df,
                    service_name=service,
                    start_time=window_start,
                    end_time=window_end,
                    metrics_to_query=features_to_use
                )

                if not service_metrics_window.empty:
                    current_features = service_metrics_window[features_to_use].mean().to_frame().T
                    current_features.fillna(0, inplace=True)

                    anomaly_score_array = -model.decision_function(current_features)

                    # --- THIS IS THE CORRECTED BLOCK ---
                    # Extract the single float value from the numpy array
                    anomaly_score = anomaly_score_array
                    # --- END OF CORRECTION ---

                    if anomaly_score > anomaly_threshold:
                        alert = {
                            "timestamp": window_start,
                            "service_name": service,
                            "symptom": "Multi-Metric Anomaly Detected (Isolation Forest)",
                            "details": f"Anomaly score of {anomaly_score[0]:.4f} exceeded threshold of {anomaly_threshold}."
                        }
                        generated_alerts.append(alert)
                        pbar.write(f"\n(!) ALERT generated at {window_start}: Multi-Metric Anomaly on '{service}'")

                    if 'latency_ms' in service_metrics_window.columns:
                        avg_latency = service_metrics_window['latency_ms'].mean()
                        if not pd.isna(avg_latency) and avg_latency > latency_threshold:
                            alert = {
                                "timestamp": window_start,
                                "service_name": service,
                                "symptom": "High Latency (Static Threshold)",
                                "details": f"Average latency was {avg_latency:.2f}ms, exceeding threshold of {latency_threshold}ms."
                            }
                            generated_alerts.append(alert)
                            pbar.write(f"\n(!) ALERT generated at {window_start}: High Latency on '{service}'")

            current_time = window_end
            pbar.update(1)
        
    print(f"\n--- Anomaly Detection Cycle Complete. Found {len(generated_alerts)} potential anomalies. ---")
    return generated_alerts