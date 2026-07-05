# temperature

Tools for correlating detector panel **temperature** readings with **high-voltage (HV) run intervals**, built for UT-style silicon tracker monitoring (panels named like `UTbV_1AT_S1E`, `UTbV_1AB_M1W`, etc.).

The package reads raw per-sensor CSV logs, cleans and indexes them by time, maps each panel to the HV supply file that powered it, and computes mean/min/max/RMS temperature over each HV "imon" (current-monitoring) interval — ready to plot or export.

## What it does

1. **Ingests raw sensor CSVs** from a nested folder structure (`layer / stave / sensor`) and concatenates them per sensor (`csv_compilate.py`).
2. **Builds time-indexed DataFrames** per panel, fixes malformed timestamps, drops sentinel/anomalous values (`dataframe_convertor.py`).
3. **Loads HV run-interval CSVs** (`t1`, `t2`, `<imon>` columns) into a matching dict structure.
4. **Maps each panel to its HV file** using the panel's column/row naming convention, then computes temperature statistics (mean, max, min, RMS) within each HV interval (`hv_df.py`).
5. **Plots** the resulting series (`df_graph.py`).
6. **Orchestrates and caches** the whole pipeline to a pickle file so repeated notebook runs don't recompute everything (`temperature.py`).

## Project layout

```
temperature/
├── csv_to_dataframe/
│   ├── __init__.py            # re-exports dataframe_convertor and hv_df
│   ├── csv_compilate.py        # raw CSV discovery + concatenation
│   ├── dataframe_convertor.py   # DataFrame building, anomaly filtering, HV CSV loading
│   └── hv_df.py                 # panel-name parsing, HV-file mapping, imon statistics
├── df_graph.py               # plotting helpers
├── temperature.py            # pipeline entry point + pickle caching
├── temperature.ipynb          # exploratory analysis / usage examples
└── requirements.txt
```

## Requirements

Python 3.14, and the packages pinned in `requirements.txt` (notably `pandas`, `numpy`, `matplotlib`). Install with:

```bash
pip install -r requirements.txt
```

## Expected data layout

The pipeline expects two directory trees, read from environment-derived paths in `temperature.py::compute()`:

- **Sensor temperature data:** `$HOME/work/cern/sensors/<layer>/<stave>/<sensor>/*.csv`, each CSV with `time,temperature` columns.
- **HV run data:** `$HOME/work/cern/ut_data/<ut>/<part>/<hv>.csv`, each CSV with (at least) `#fill`, `t1`, `t2`, `<imon>` columns.

Adjust these paths in `compute()` if your data lives elsewhere.

## Usage

Run the full pipeline once to build and cache the DataFrames:

```bash
python temperature.py
```

This writes `../df_variables.pkl` containing `hv_df`, `df_panels`, `panels_anomalies`, and `panels_temperature`.

Then, in a notebook (see `temperature.ipynb` for a working example):

```python
from temperature.temperature import *
from temperature.df_graph import *

# Raw temperature over a date range, resampled to monthly means
plot_temp = [
    panels_temperature["UTbV_1AB"]["UTbV_1AB_S1E"],
    panels_temperature["UTbV_1AB"]["UTbV_1AB_M1E"],
    panels_temperature["UTbV_1AB"]["UTbV_1AB_M1W"],
    panels_temperature["UTbV_1AB"]["UTbV_1AB_S1W"],
]
period = ["2023-02-22 17:51:31.148", "2024"]
resample = "ME"

plot_show_time(plot_temp, period, resample)

# Single-panel imon plot (mean/max/min/rms)
plot_single(df_panels["UTbV_1AT"]["UTbV_1AT_S1E"])

# Compare several panels' imon means over time (no resampling)
plot_AB = [
    df_panels["UTbV_1AB"]["UTbV_1AB_S1E"]["mean"].rename("UTbV_1AB_S1E"),
    df_panels["UTbV_1AB"]["UTbV_1AB_M1E"]["mean"].rename("UTbV_1AB_M1E"),
    df_panels["UTbV_1AB"]["UTbV_1AB_M1W"]["mean"].rename("UTbV_1AB_M1W"),
    df_panels["UTbV_1AB"]["UTbV_1AB_S1W"]["mean"].rename("UTbV_1AB_S1W"),
]
plot_show(plot_AB)
```

If `../df_variables.pkl` already exists, importing `temperature` loads the cached results instead of recomputing them.

## Known issues / things to double-check

- **RMS computation:** the RMS loop is a fine, straightforward implementation, but for large HV interval counts a vectorized version (`(temp**2).mean()**0.5`) would be considerably faster.

## See also

`DOCUMENTATION.md` for a function-by-function reference.
