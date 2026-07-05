from csv_to_dataframe import *
import pickle
import os

if __name__ == "__main__" and os.path.exists("../df_variables.pkl"):
    os.remove("../df_variables.pkl")

def compute():
    path_hv = f"{os.getenv("HOME")}/work/cern/ut_data"
    hv_df = make_hv_dataframe(path_hv)

    path_temp = f"{os.getenv("HOME")}/work/cern/sensors"
    _df_panels = make_dataframe(path_temp)

    panels_anomalies = anomalies(_df_panels)
    panels_temperature = remove_anomalies(_df_panels)
    df_panels = imon(panels_temperature, hv_df)

    variables = {
        "hv_df": hv_df,
        "df_panels": df_panels,
        "panels_anomalies": panels_anomalies,
        "panels_temperature": panels_temperature,
    }

    with open("../df_variables.pkl", "wb") as f:
        pickle.dump(variables, f)

    return variables

if __name__ == "__main__":
    compute()
else:
    try:
        with open("../df_variables.pkl", "rb") as f:
            results = pickle.load(f)
        hv_df = results["hv_df"]
        df_panels = results["df_panels"]
        panels_anomalies = results["panels_anomalies"]
        panels_temperature = results["panels_temperature"]
    except FileNotFoundError:
        pass