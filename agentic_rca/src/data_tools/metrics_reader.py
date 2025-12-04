import pandas as pd

def query_metrics(metrics_df: pd.DataFrame, service_name: str, start_time: pd.Timestamp, end_time: pd.Timestamp, metrics_to_query: list = None):
    """
    Queries metric data for a specific service within a given time window.

    Args:
        metrics_df (pd.DataFrame): The pre-loaded metrics DataFrame.
        service_name (str): The name of the service to query (e.g., 'auth_service').
        start_time (pd.Timestamp): The start of the time window.
        end_time (pd.Timestamp): The end of the time window.
        metrics_to_query (list, optional): A list of specific metric columns to return. 
                                           If None, returns all metric columns. Defaults to None.

    Returns:
        pd.DataFrame: A DataFrame containing the requested metrics for the service in the time window.
    """
    if metrics_df is None:
        return pd.DataFrame()

    # Filter by service name and time window
    mask = (
        (metrics_df['service_name'] == service_name) &
        (metrics_df['timestamp'] >= start_time) &
        (metrics_df['timestamp'] <= end_time)
    )
    
    result_df = metrics_df.loc[mask]

    # If specific metrics are requested, select only those columns
    if metrics_to_query:
        # Ensure timestamp is always included
        columns_to_select = ['timestamp'] + [col for col in metrics_to_query if col in result_df.columns]
        return result_df[columns_to_select]
    return result_df