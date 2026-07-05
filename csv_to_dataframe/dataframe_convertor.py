from copy import deepcopy
import pandas as pd

if __name__ == "__main__":
    from csv_compilate import *
else:
    from .csv_compilate import *

def _fix_time_column(df: pd.DataFrame) -> pd.DatetimeIndex:
    """Convert dot-separated date strings to ISO format and parse as DatetimeIndex."""
    fixed = df["time"].str.replace(r"^(\d+)\.(\d+)\.(\d+)", r"\1-\2-\3", regex=True)
    return pd.to_datetime(fixed)


def make_dataframe(path: str) -> dict[str, dict[str, pd.Series]]:
    """
    Build a dict of dicts of time-indexed Series, with info of csv files.
    :param  path: path to all folders of global sensors

    :return Same structure but with pd.Series values instead of file name strings.
    """
    result: dict[str, dict[str, pd.Series]] = {}

    for layer in os.listdir(path):
        if "." not in layer:
            for stave in os.listdir(f"{path}/{layer}"):
                stave_dict: dict[str, pd.Series] = {}
                if "." not in stave:
                    result.update({f"{stave}": {}})
                    for sensor in os.listdir(f"{path}/{layer}/{stave}"):
                        if "." not in sensor:
                            fill_file(f"{path}/{layer}/{stave}", sensor)

                            df = pd.read_csv(f"{sensor}_files.csv")

                            time_index = _fix_time_column(df)

                            df = df["temperature"]
                            df.index = time_index
                            df = df.sort_index()
                            df = df.dropna()
                            df = df.rename(sensor)

                            stave_dict[sensor] = df

                result[stave] = stave_dict

    return result

def anomalies(panels_dict: dict[str, dict[str, pd.Series]]) -> dict[str, dict[str, pd.Series]]:
    """Return only anomalous readings: values outside [-15, 20] excluding sentinel -999999."""
    pure = deepcopy(panels_dict)
    for panel, singles in pure.items():
        for single, series in singles.items():
            pure[panel][single] = series[
                (series != -999_999) & ((series <= -15) | (series >= 25))
            ]
    return pure


def remove_anomalies(panels_dict: dict[str, dict[str, pd.Series]]) -> dict[str, dict[str, pd.Series]]:
    """Return only clean readings: values strictly in (-15, 20), sentinel removed."""
    pure = deepcopy(panels_dict)
    for panel, singles in pure.items():
        for single, series in singles.items():
            pure[panel][single] = series[
                (series > -15) & (series < 25) & (series != -999_999)
            ]
    return pure

def make_hv_dataframe(path: str) -> dict[str, dict[str, pd.DataFrame]]:
    """
    Build a dict of dicts of Dataframes, with info of hv csv files.

    :param  path: [path] -> path of folders

    :return dict fo dicts of Dataframes, with info of hv csv files.
    """
    hv_df = {}
    for ut in os.listdir(path):
        if "." not in ut:
            for part in os.listdir(f"{path}/{ut}"):
                if "." not in part:
                    hv_df.update({f"{ut}_{part}": {}})
                    for hv in os.listdir(f"{path}/{ut}/{part}"):
                        if ".csv" in hv:
                            with open(f"{path}/{ut}/{part}/{hv}", "r") as file:
                                hv_info = pd.read_csv(file)
                            hv_info.columns = hv_info.columns.str.strip()
                            hv_info.index = hv_info["#fill"]
                            hv_info = hv_info[['t1', 't2', "<imon>"]].copy()
                            hv_df[f"{ut}_{part}"].update({f"{hv}".replace(".csv", ""):hv_info})
    return hv_df
