"""Eight-stage pipeline: Load, Standardize, Filter, Clean, Analyze, Visualize, Present, Export."""
import json, time
import pandas as pd
from . import loader, cleaner, stats, visuals
from .config import *

STAGES = ["Load", "Standardize", "Filter", "Clean", "Analyze", "Visualize", "Present", "Export"]


def run_pipeline():
    for d in (DATA_CLEAN, OUT_STATIC, OUT_ANIM, OUT_TABLES):
        d.mkdir(parents=True, exist_ok=True)
    timing, t0 = {}, time.perf_counter()

    def tick(name, t):
        timing[name] = round(time.perf_counter() - t, 3)

    t = time.perf_counter(); raw = loader.load_raw(); tick("Load", t)
    t = time.perf_counter(); std = loader.standardize(raw); tick("Standardize", t)
    t = time.perf_counter(); flt, log = cleaner.filter_rows(std); tick("Filter", t)
    t = time.perf_counter(); df, log = cleaner.clean(flt, log); h = cleaner.hourly(df); tick("Clean", t)
    t = time.perf_counter(); res = stats.analyze(df, h); tick("Analyze", t)
    t = time.perf_counter()
    visuals.graph_hist(df); visuals.graph_box(df); visuals.graph_risk(h)
    visuals.anim_daily_profile(h); visuals.anim_do_temp(h); visuals.frame_png(h)
    tick("Visualize", t)
    t = time.perf_counter()
    pre = df.head(10).assign(time=lambda x: x["time"].astype(str)).round(3).to_dict("records")
    tick("Present", t)
    t = time.perf_counter()
    df.to_csv(DATA_CLEAN / "cleaned_ponds_3_4.csv", index=False)
    h.drop(columns=["date"]).to_csv(DATA_CLEAN / "hourly_ponds_3_4.csv", index=False)
    pd.DataFrame(res["descriptive"]).to_csv(OUT_TABLES / "table_descriptive.csv", index=False)
    pd.DataFrame(res["distribution"]).to_csv(OUT_TABLES / "table_distribution.csv", index=False)
    pd.DataFrame(res["outliers"]).to_csv(OUT_TABLES / "table_outliers.csv", index=False)
    pd.DataFrame(res["events"]).to_csv(OUT_TABLES / "table_events.csv", index=False)
    pd.DataFrame(res["lead"]).to_csv(OUT_TABLES / "table_lead_indicator.csv", index=False)
    out = {"title": TITLE, "topic_id": TOPIC_ID, "dataset_url": DATASET_URL, "license": LICENSE,
           "subset": "Ponds 3 and 4 (identical sensor layout)", "n_obs": log["rows_final"],
           "log": log, "results": res, "preview": pre,
           "period": [str(df["time"].min()), str(df["time"].max())],
           "generated": time.strftime("%Y-%m-%d %H:%M:%S")}
    tick("Export", t)
    timing["Total"] = round(time.perf_counter() - t0, 3)
    out["timing"] = timing
    (OUT_TABLES / "results.json").write_text(json.dumps(out, indent=2, default=str))
    return out


if __name__ == "__main__":
    r = run_pipeline()
    print(json.dumps({k: r[k] for k in ("n_obs", "log", "timing")}, indent=2, default=str))
