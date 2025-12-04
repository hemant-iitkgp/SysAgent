import pandas as pd

def query_syscalls(syscalls_df: pd.DataFrame, service_name: str, start_time: pd.Timestamp, end_time: pd.Timestamp):
    """
    Queries system call data for a specific service within a given time window.

    Args:
        syscalls_df (pd.DataFrame): The pre-loaded syscalls DataFrame.
        service_name (str): The name of the service to query.
        start_time (pd.Timestamp): The start of the time window.
        end_time (pd.Timestamp): The end of the time window.

    Returns:
        pd.DataFrame: A DataFrame containing the syscall data for the service in the time window.
    """
    if syscalls_df is None:
        return pd.DataFrame()

    mask = (
        (syscalls_df['service_name'] == service_name) &
        (syscalls_df['timestamp'] >= start_time) &
        (syscalls_df['timestamp'] <= end_time)
    )
    
    return syscalls_df.loc[mask]