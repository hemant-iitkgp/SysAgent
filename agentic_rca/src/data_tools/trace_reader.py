import pandas as pd

def query_traces(traces_df: pd.DataFrame, service_name: str, start_time: pd.Timestamp, end_time: pd.Timestamp, has_error: bool = None):
    """
    Retrieves full request traces that passed through a specific service in a time range.

    This is the primary, agent-facing tool for trace analysis. It abstracts the
    process of finding trace IDs and then fetching the full trace data.

    Args:
        traces_df (pd.DataFrame): The pre-loaded traces DataFrame.
        service_name (str): The name of the service involved in the traces.
        start_time (pd.Timestamp): The start of the time window.
        end_time (pd.Timestamp): The end of the time window.
        has_error (bool, optional): If True, only return traces that contain a failure.
                                    Defaults to None (return all traces).

    Returns:
        pd.DataFrame: A DataFrame containing all spans for the matching traces,
                      sorted by trace_id and start_time.
    """
    # Step 1: Find the unique IDs of traces matching the criteria
    matching_trace_ids = _find_traces_by_service(
        traces_df, service_name, start_time, end_time, has_error
    )

    if not matching_trace_ids:
        return pd.DataFrame()

    # Step 2: Retrieve all spans for those trace IDs
    result_df = traces_df[traces_df['trace_id'].isin(matching_trace_ids)].copy()
    
    # Sort for readability
    return result_df.sort_values(by=['trace_id', 'start_time'])


def _find_traces_by_service(traces_df: pd.DataFrame, service_name: str, start_time: pd.Timestamp, end_time: pd.Timestamp, has_error: bool = None):
    """
    (Internal Helper) Finds all unique trace_ids that involve a specific service.
    """
    if traces_df is None:
        return []

    mask = (
        (traces_df['service_name'] == service_name) &
        (traces_df['start_time'] >= start_time) &
        (traces_df['start_time'] <= end_time)
    )

    if has_error is not None:
        # Based on your check.py, the column is named 'success' and is boolean.
        # This logic correctly finds traces where the specified service had an error.
        mask &= (traces_df['success'] == (not has_error))

    return traces_df.loc[mask]['trace_id'].unique().tolist()


def get_trace_by_id(traces_df: pd.DataFrame, trace_id: int):
    """
    (Retained for potential direct debugging) Retrieves all spans for a given trace_id.
    """
    if traces_df is None:
        return pd.DataFrame()
        
    trace_spans = traces_df[traces_df['trace_id'] == trace_id].copy()
    return trace_spans.sort_values(by='start_time')