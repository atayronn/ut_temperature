import pandas as pd
from copy import deepcopy
import numpy as np

def _info(single: str) -> list[str]:
    """Creates a list of panel's info"""
    sensor_info = single.split("_")
    for ch in sensor_info[1]:
        if ch.isdigit():
            sensor_info[0] = f"{sensor_info[0]}_{sensor_info[1].replace(ch, "")}"
            sensor_info[1] = f"{ch}_{sensor_info[2]}"
            sensor_info.pop(2)
    return sensor_info

def _check(info: str) -> str:
    """Check which hv file belongs to which panel"""
    hv_file = "unknown"

    match info:
        case _ if info in ["1_S1E", "1_S1W"]:
            hv_file = "HV1"
        case _ if info in ["1_M1E", "1_M1W"]:
            hv_file = "HV2"
        case _ if info in ["1_S2E", "1_S2W"]:
            hv_file = "HV3"
        case _ if info in ["2_M1E", "2_M1W"]:
            hv_file = "HV4"
        case _ if info in ["2_S1E", "2_S1W"]:
            hv_file = "HV5"
        case _ if info in ["3_M1"]:
            hv_file = "HV6"
        case _ if info in ["4_M1", "5_M1"]:
            hv_file = "HV7"
        # Added "9_M1" here
        case _ if info in ["6_M1", "7_M1", "8_M1", "9_M1"]:
            hv_file = "HV8"
        case _ if info in ["1_M2", "2_M2"]:
            hv_file = "HV9"
        case _ if info in ["3_S1"]:
            hv_file = "HV10"
        case _ if info in ["4_S1", "5_S1", "4_M2", "3_M2", "4_S2"]:
            hv_file = "HV11"
        # Added "9_S1" here
        case _ if info in ["7_S1", "6_S1", "5_M2", "6_M2", "9_S1"]:
            hv_file = "HV12"
        case _ if info in ["8_S1", "8_M2", "7_M2", "7_S2", "9_M2", "9_S2", "9_M3", "9_S3"]:
            hv_file = "HV13"
        case _ if info in ["2_S2", "1_S3", "1_M3"]:
            hv_file = "HV14"
        case _ if info in ["4_M3", "3_M3", "2_M3", "3_S2", "4_S3", "5_S2"]:
            hv_file = "HV15"
        case _ if info in ["5_M3", "6_M3", "7_M3", "8_M3", "8_S2", "6_S2", "7_S3"]:
            hv_file = "HV16"
        case _ if info in ["4_M4", "3_M4", "2_M4", "1_M4", "3_S3", "2_S3", "1_S4"]:
            hv_file = "HV17"
        case _ if info in ["5_M4", "6_M4", "7_M4", "8_M4", "9_M4", "5_S3", "6_S3", "8_S3"]:
            hv_file = "HV18"

    return hv_file


def imon(df_panels: dict[str, dict[str, pd.DataFrame]], df_hv: dict[str, dict[str, pd.DataFrame]]) -> dict[str, dict[str, pd.DataFrame]]:
    """
    Build a dict of dicts of DataFrames with imon and temperature between to periodes of time

    :param df_panels: dict of identifiers (key:global sensor name, value: dicts of panels (key:sensor name, value: pd.Series of temperature))
    :param df_hv: dict of dicts of DataFrames with hv files

    :return same structure with mean, max, min of temperature for each imon of panel
    """
    pure = deepcopy(df_panels)
    for panel, singles in df_panels.items():
        for single in singles:
            sensor_info = _info(single)
            hv_file = _check(sensor_info[1])
            mean = []
            min = []
            max = []
            rms = []
            for imon in df_hv[sensor_info[0]][hv_file].iterrows():
                temp = df_panels[panel][single].loc[imon[1]["t1"]:imon[1]["t2"]]
                if len(temp) == 0:
                    mean.append(np.nan)
                    min.append(np.nan)
                    max.append(np.nan)
                    rms.append(np.nan)
                else:
                    high_threshold = (sum(temp) / len(temp))+3
                    low_threshold = (sum(temp) / len(temp))-3
                    temp = temp[(temp >= low_threshold) & (temp <= high_threshold)]
                    mean.append(temp.mean())
                    max.append(temp.max())
                    min.append(temp.min())
                    square_temp = []
                    for unit in temp:
                        square_temp.append(unit**2)
                    mean_sq_temp = sum(square_temp) / len(square_temp)
                    rms.append(mean_sq_temp**0.5)

            columns = [
                df_hv[sensor_info[0]][hv_file],
                pd.Series(mean, name=f"mean", index=df_hv[sensor_info[0]][hv_file].index),
                pd.Series(max, name=f"max", index=df_hv[sensor_info[0]][hv_file].index),
                pd.Series(min, name=f"min", index=df_hv[sensor_info[0]][hv_file].index),
                pd.Series(rms, name=f"rms", index=df_hv[sensor_info[0]][hv_file].index)
            ]

            pure[panel][single] = pd.concat(columns, axis=1).dropna()


    return pure