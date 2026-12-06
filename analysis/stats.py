"""Stage 5 Analyze. Core statistics use NumPy only."""
import numpy as np
import pandas as pd
from .config import VARS, LOW_DO


def describe(x):
    """Sample statistics (ddof=1: data are a sample of the pond's continuous process)."""
    x = np.asarray(x, dtype=float)
    return {"count": int(x.size), "mean": float(np.mean(x)), "median": float(np.median(x)),
            "std": float(np.std(x, ddof=1)), "variance": float(np.var(x, ddof=1)),
            "min": float(x.min()), "max": float(x.max())}


def skewness(x):
    """Moment skewness g1 = m3 / m2**1.5 with population moments (divisor n)."""
    x = np.asarray(x, dtype=float)
    d = x - x.mean()
    m2 = np.mean(d ** 2)
    return float(np.mean(d ** 3) / m2 ** 1.5) if m2 > 0 else float("nan")


def spread(x):
    x = np.asarray(x, dtype=float)
    q1, q3 = np.percentile(x, [25, 75])
    return {"range": float(x.max() - x.min()), "q1": float(q1), "q3": float(q3), "iqr": float(q3 - q1)}


def outliers(x):
    x = np.asarray(x, dtype=float)
    s = spread(x)
    lo, hi = s["q1"] - 1.5 * s["iqr"], s["q3"] + 1.5 * s["iqr"]
    return {"lower_fence": float(lo), "upper_fence": float(hi),
            "n_low": int((x < lo).sum()), "n_high": int((x > hi).sum()),
            "pct": float(100 * ((x < lo) | (x > hi)).mean())}


def pearson(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if np.std(a) == 0 or np.std(b) == 0:
        return float("nan")          # constant variable: undefined, never report 0
    return float(np.corrcoef(a, b)[0, 1])


def spearman(a, b):
    return pearson(pd.Series(a).rank().to_numpy(), pd.Series(b).rank().to_numpy())


def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    va, vb = np.var(a, ddof=1), np.var(b, ddof=1)
    se = np.sqrt(va / a.size + vb / b.size)
    sp = np.sqrt(((a.size - 1) * va + (b.size - 1) * vb) / (a.size + b.size - 2))
    return {"mean_diff": float(a.mean() - b.mean()), "t": float((a.mean() - b.mean()) / se),
            "cohens_d": float((a.mean() - b.mean()) / sp)}


def low_do_events(h):
    """Runs of consecutive hours whose mean DO is below LOW_DO."""
    rows = []
    for pond, g in h.groupby("pond"):
        g = g.sort_values("time")
        low = (g["do"] < LOW_DO).to_numpy()
        gap = (g["time"].diff() != pd.Timedelta("1h")).to_numpy()
        run = 0
        n_ev, longest, hours = 0, 0, int(low.sum())
        for lo, gp in zip(low, gap):
            if lo and (run > 0 and not gp):
                run += 1
            elif lo:
                run, n_ev = 1, n_ev + 1
            else:
                run = 0
            longest = max(longest, run)
        rows.append({"pond": pond, "hours_observed": int(len(g)), "low_do_hours": hours,
                     "pct_low": 100 * hours / len(g), "events": n_ev, "longest_hours": longest})
    return pd.DataFrame(rows)


def risk_by_hour(h):
    r = h.assign(low=(h["do"] < LOW_DO).astype(float)).groupby(["pond", "hour"])["low"].mean() * 100
    return r.unstack(0)


def lead_indicator(h):
    """Does this hour's DO/temperature predict a low-DO next hour? (simple screening)"""
    rows = []
    for pond, g in h.groupby("pond"):
        g = g.sort_values("time").reset_index(drop=True)
        ok = g["time"].shift(-1) - g["time"] == pd.Timedelta("1h")
        nxt = (g["do"].shift(-1) < LOW_DO).astype(float)[ok]
        cur = g[ok]
        rows.append({"pond": pond, "n_pairs": int(ok.sum()),
                     "next_low_rate_pct": float(100 * nxt.mean()),
                     "spearman_do_now_vs_next_low": spearman(cur["do"], nxt),
                     "spearman_temp_now_vs_next_low": spearman(cur["temperature"], nxt),
                     "hit_rate_if_do_now_below_4_pct": float(100 * nxt[cur["do"] < 4].mean()) if (cur["do"] < 4).any() else float("nan")})
    return pd.DataFrame(rows)


def analyze(df, h):
    res = {"descriptive": [], "distribution": [], "outliers": [], "correlation": {}, "groups": {}}
    for pond, g in list(df.groupby("pond")) + [("Both", df)]:
        for v in ["do", "temperature", "ph", "turbidity"]:
            x = g[v].dropna().to_numpy()
            res["descriptive"].append({"pond": pond, "variable": v, **describe(x)})
            res["distribution"].append({"pond": pond, "variable": v, "skewness": skewness(x), **spread(x)})
            res["outliers"].append({"pond": pond, "variable": v, **outliers(x)})
    for pond, g in df.groupby("pond"):
        cols = ["do", "temperature", "ph", "turbidity"]
        res["correlation"][pond] = {a: {b: _sp(g, a, b) for b in cols} for a in cols}
    a, b = [g["do"].to_numpy() for _, g in df.groupby("pond")]
    names = sorted(df["pond"].unique())
    res["groups"] = {"a": names[0], "b": names[1], "n_a": int(a.size), "n_b": int(b.size), **welch(a, b)}
    ev = low_do_events(h)
    res["events"] = ev.to_dict("records")
    res["lead"] = lead_indicator(h).to_dict("records")
    return res


def _sp(g, a, b):
    if a == b:
        return 1.0 if g[a].nunique() > 1 else float("nan")
    s = g[[a, b]].dropna()
    return spearman(s[a], s[b]) if len(s) > 2 else float("nan")
