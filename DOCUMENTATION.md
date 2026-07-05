# Documentation

Detailed reference for each module and function in the `temperature` package.

---

## `csv_to_dataframe/csv_compilate.py`

Low-level CSV discovery and concatenation for a single sensor's raw log files.

### `process_file(path) -> str`
Opens one CSV file and returns its raw text content.

### `scan_folder(parent, main_file)`
Lists every `.csv` file directly inside `parent`, reads them in parallel with a
`multiprocessing.Pool`, and writes each file's content into the already-open
`main_file` handle, one after another.

### `fill_file(path: str, folder: str)`
Creates (overwriting) `<folder>_files.csv` in the current working directory,
writes a `time,temperature` header, then calls `scan_folder` to append the
contents of every raw CSV found in `path/folder`. This is the per-sensor
concatenation step used by `make_dataframe`.

---

## `csv_to_dataframe/dataframe_convertor.py`

Turns the raw, per-sensor CSV concatenations into clean, time-indexed pandas
objects, and loads the HV run-interval CSVs.

### `_fix_time_column(df) -> pd.DatetimeIndex`
The raw timestamp strings use `.` as a date separator (e.g. `2026.03.04...`).
This rewrites the first three dot-separated groups as `YYYY-MM-DD` and parses
the result with `pd.to_datetime`.

### `make_dataframe(path) -> dict[str, dict[str, pd.Series]]`
Walks `path/<layer>/<stave>/<sensor>`, skipping anything with a `.` in its
name (i.e. files, not folders). For each sensor it:
1. Concatenates that sensor's raw CSVs via `fill_file`.
2. Loads the result and fixes the time column.
3. Keeps only the `temperature` values, indexed by time, sorted, with NaNs
   dropped, and named after the sensor.

Returns a nested dict: `{stave_name: {sensor_name: pd.Series}}`.

### `anomalies(panels_dict) -> dict[str, dict[str, pd.Series]]`
Deep-copies the input and, for every series, keeps only readings that are
**outside** the "normal" range — below −15 °C or at/above 25 °C — while still
excluding the `-999999` sentinel value used for invalid readings.

### `remove_anomalies(panels_dict) -> dict[str, dict[str, pd.Series]]`
The complement of `anomalies`: keeps only readings strictly between −15 °C and
25 °C, with the sentinel excluded. This is the "clean" data used downstream.

> Note the boundary asymmetry: `anomalies` treats 25 °C as anomalous
> (`>= 25`), while `remove_anomalies` treats anything `< 25` as clean. So a
> reading of exactly 25.0 is anomalous, and readings just under 25 are clean —
> together the two functions do cover the full range consistently, but it's
> worth being aware of when filtering by hand elsewhere.

### `make_hv_dataframe(path) -> dict[str, dict[str, pd.DataFrame]]`
Walks `path/<ut>/<part>/<hv>.csv`. For each HV CSV file, it strips whitespace
from column names, sets the index to `#fill`, and keeps only the `t1`, `t2`,
and `<imon>` columns. Returns `{ "<ut>_<part>": { "<hv_filename>": DataFrame } }`
(with the `.csv` extension stripped from the inner key).

---

## `csv_to_dataframe/hv_df.py`

The core panel-to-HV mapping logic and the imon statistics computation.

### Panel naming convention

Sensor names follow the pattern `<prefix>_<column-row>`, e.g.
`UTbV_1AT_S1E`, where:

- `UTbV_1AT` (or `..._1AB`, `..._1CT`, etc.) identifies the **hardware group**
  — column number embedded in a `xAT`/`xAB`/`xCT`-style token.
- `S1E` / `M1W` / `M4` etc. is the **row label** — a letter (`S` = short type,
  `M` = middle/main type, etc.), a row number, and an optional side (`E`/`W`).

### `_info(single: str) -> list[str]`
Splits a full sensor name like `UTbV_1AT_S1E` on `_` and re-groups it into
`[group_id, "column_row"]`, e.g. `["UTbV_1AT", "1_S1E"]`. It does this by
finding the digit(s) in the middle segment (the column number) and moving them
into the row segment, producing the `column_row` key used for the HV lookup
below.

### `_check(info: str) -> str`
Takes a `"column_row"` string (e.g. `"1_M4"`) and returns which HV file
(`"HV1"`–`"HV18"`) supplies that panel, via a `match`/`case` block. Returns
`"unknown"` if no case matches.

Current mapping (grouped by HV file):

| HV file | `column_row` values |
|---|---|
| HV1  | `1_S1E`, `1_S1W` |
| HV2  | `1_M1E`, `1_M1W` |
| HV3  | `1_S2E`, `1_S2W` |
| HV4  | `2_M1E`, `2_M1W` |
| HV5  | `2_S1E`, `2_S1W` |
| HV6  | `3_M1` |
| HV7  | `4_M1`, `5_M1` |
| HV8  | `6_M1`, `7_M1`, `8_M1`, `9_M1` |
| HV9  | `1_M2`, `2_M2` |
| HV10 | `3_S1` |
| HV11 | `4_S1`, `5_S1`, `4_M2`, `3_M2`, `4_S2` |
| HV12 | `7_S1`, `6_S1`, `5_M2`, `6_M2`, `9_S1` |
| HV13 | `8_S1`, `8_M2`, `7_M2`, `7_S2`, `9_M2`, `9_S2`, `9_M3`, `9_S3` |
| HV14 | `2_S2`, `1_S3`, `1_M3` |
| HV15 | `4_M3`, `3_M3`, `2_M3`, `3_S2`, `4_S3`, `5_S2` |
| HV16 | `5_M3`, `6_M3`, `7_M3`, `8_M3`, `8_S2`, `6_S2`, `7_S3` |
| HV17 | `4_M4`, `3_M4`, `2_M4`, `1_M4`, `3_S3`, `2_S3`, `1_S4` |
| HV18 | `5_M4`, `6_M4`, `7_M4`, `8_M4`, `9_M4`, `5_S3`, `6_S3`, `8_S3` |

`9_M1` and `9_S1` were later additions to HV8 and HV12 respectively, added
once column 9 came into scope — both are confirmed correct and the code
handles them normally.

### `imon(df_panels, df_hv) -> dict[str, dict[str, pd.DataFrame]]`
For every panel:
1. Parses its name with `_info` and looks up its HV file with `_check`.
2. Iterates each row (`t1`, `t2`, `<imon>`) of that HV file's interval table.
3. Slices the panel's temperature series to `[t1:t2]`.
4. If the slice is empty, records `NaN` for mean/min/max/RMS.
5. Otherwise, computes a rough ±3° trim around the interval mean (dropping
   outliers within the window), then computes mean, max, min, and RMS on the
   trimmed values.
6. Assembles a DataFrame per panel: original HV columns (`t1`, `t2`, `<imon>`)
   plus `mean`, `max`, `min`, `rms`, with rows lacking any of those dropped.

Returns the same `{panel: {sensor: DataFrame}}` structure as the input, but
each DataFrame now holds per-interval temperature statistics instead of raw
temperature.

---

## `df_graph.py`

Plotting helpers built on pandas' `.plot.line()`.

### `plot_show_time(all_panel, period=None, resample="5min") -> pd.DataFrame`
Outer-merges a list of Series on their time index, optionally restricts to
`period = [start, end]`, resamples to the given frequency (mean-aggregated),
and plots the result.

### `plot_single(panel_imon)`
Plots the `mean`, `max`, `min`, `rms` columns of a single panel's imon
DataFrame (the output of `hv_df.imon` for one sensor).

### `plot_show(all_panel, period=None) -> pd.DataFrame`
Like `plot_show_time`, but without resampling — plots the raw outer-merged
series directly.

---

## `temperature.py`

Pipeline entry point.

### `compute() -> dict`
1. Builds `hv_df` from `$HOME/work/cern/ut_data` via `make_hv_dataframe`.
2. Builds raw panel temperature Series from `$HOME/work/cern/sensors` via
   `make_dataframe`.
3. Splits those into `panels_anomalies` (out-of-range readings) and
   `panels_temperature` (clean readings).
4. Computes `df_panels` — the per-HV-interval statistics — via `hv_df.imon`.
5. Pickles all four objects to `../df_variables.pkl` and returns them.

### Module-level behavior
- If run as `__main__` and a stale `../df_variables.pkl` exists, it's deleted
  before recomputing.
- If run as `__main__`, `compute()` runs unconditionally.
- If imported (not `__main__`), it tries to load `../df_variables.pkl` and
  bind `hv_df`, `df_panels`, `panels_anomalies`, `panels_temperature` at
  module level; if the pickle doesn't exist yet, it silently does nothing
  (you'd need to run `python temperature.py` first).

The `from csv_to_dataframe import *` at the top of the file pulls in
`dataframe_convertor` and `hv_df` via the `csv_to_dataframe` subpackage's
`__init__.py`.

---

## `csv_to_dataframe/__init__.py`

Re-exports everything from `dataframe_convertor` and `hv_df`, using an
absolute import when run as `__main__` and a relative import otherwise —
so `from csv_to_dataframe import *` gives you `make_dataframe`, `anomalies`,
`remove_anomalies`, `make_hv_dataframe`, `imon`, `_info`, and `_check`
directly. `csv_compilate.py`, `dataframe_convertor.py`, and `hv_df.py` all
live inside this `csv_to_dataframe/` subpackage; `df_graph.py` and
`temperature.py` sit at the top level of `temperature/`.
