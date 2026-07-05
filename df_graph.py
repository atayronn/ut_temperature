import pandas as pd

def plot_show_time(all_panel: list[pd.Series], period:list[str] = None, resample: str = "5min") -> pd.DataFrame:
    """
    Creates a graph from list of multiple time-indexed Series

    :param all_panel: list of Series added to graph
    :param period: period of the graph -> Not needed
    :param resample: re-indexing data to certain frequency -> Default: 5min

    :return: Dataframe of Series with plotline
    """
    merged = all_panel[0].to_frame()
    for panel in all_panel[1:]:
        merged = merged.merge(panel, left_index=True, right_index=True, how="outer")
    if period:
        merged = merged.loc[period[0]:period[1]]
    return merged.resample(resample).mean().plot.line()

def plot_single(panel_imon):
    plot = panel_imon[['mean', 'max', "min", "rms"]].copy()
    plot.plot.line()

def plot_show(all_panel: list[pd.Series], period:list[str] = None) -> pd.DataFrame:
    merged = all_panel[0].to_frame()
    for panel in all_panel[1:]:
        merged = merged.merge(panel, left_index=True, right_index=True, how="outer")
    if period:
        merged = merged.loc[period[0]:period[1]]
    return merged.plot.line()