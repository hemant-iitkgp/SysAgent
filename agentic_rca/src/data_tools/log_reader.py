import pandas as pd

def search_logs(logs_df: pd.DataFrame, service_name: str, start_time: pd.Timestamp, end_time: pd.Timestamp, level: str = None, keyword: str = None):
    """
    Searches log data for a specific service within a time window, with optional filters.

    Args:
        logs_df (pd.DataFrame): The pre-loaded logs DataFrame.
        service_name (str): The name of the service to query.
        start_time (pd.Timestamp): The start of the time window.
        end_time (pd.Timestamp): The end of the time window.
        level (str, optional): Filter by log level (e.g., 'ERROR', 'WARN'). Defaults to None.
        keyword (str, optional): Filter by a keyword in the log message (case-insensitive). Defaults to None.

    Returns:
        pd.DataFrame: A DataFrame containing the matching log entries.
    """
    if logs_df is None:
        return pd.DataFrame()

    # Base filter for service and time
    mask = (
        (logs_df['service_name'] == service_name) &
        (logs_df['timestamp'] >= start_time) &
        (logs_df['timestamp'] <= end_time)
    )

    # Apply optional filters
    if level:
        mask &= (logs_df['level'] == level.upper())
    
    if keyword:
        mask &= logs_df['message'].str.contains(keyword, case=False, na=False)

    return logs_df.loc[mask]