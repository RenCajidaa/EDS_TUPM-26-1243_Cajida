"""Stage 3 Filter and Stage 4 Clean. Every removal is counted for the report."""
import pandas as pd
from .config import VALID, VARS


def filter_rows(df):
    log = {"rows_loaded": int(len(df))}
    keep = (~df["date_only"]) & df["time"].notna()
    log["excluded_bad_timestamp"] = int((~keep).sum())
    return df[keep].copy(), log


def clean(df, log):
    d = df.copy()
    conv = 0
    for v in VARS:
        before = d[v].isna().sum()
        d[v] = pd.to_numeric(d[v], errors="coerce")
        conv += int(d[v].isna().sum() - before)
    log["values_coerced_to_nan"] = conv
    log["missing_do_before"] = int(d["do"].isna().sum())
    dup = d.duplicated(subset=["pond", "time"], keep="first")
    log["duplicates_removed"] = int(dup.sum())
    d = d[~dup]
    bad = {}
    for v, (lo, hi) in VALID.items():
        m = d[v].notna() & ((d[v] < lo) | (d[v] > hi))
        bad[v] = int(m.sum())
        d.loc[m, v] = float("nan")
    log["out_of_range_set_missing"] = bad
    d = d.dropna(subset=["do"]).sort_values(["pond", "time"]).reset_index(drop=True)
    log["rows_final"] = int(len(d))
    log["rows_final_by_pond"] = {k: int(v) for k, v in d.groupby("pond").size().items()}
    return d, log


def hourly(df):
    """Hourly means per pond; basis of event detection and the animations."""
    h = (df.set_index("time").groupby("pond")[VARS].resample("1h").mean()
         .dropna(subset=["do"]).reset_index())
    h["hour"] = h["time"].dt.hour
    h["date"] = h["time"].dt.date
    return h
