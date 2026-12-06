"""Stage 1 Load and Stage 2 Standardize."""
import pandas as pd
from .config import DATA_ORIG, PONDS

KEYS = {"temperature": "temp", "turbidity": "turb", "do": "oxygen",
        "ph": "ph", "ammonia": "ammon", "nitrate": "nitrat"}


def load_raw():
    """Read each pond CSV exactly as shipped and tag it with its pond name."""
    frames = []
    for pond, fname in PONDS.items():
        df = pd.read_csv(DATA_ORIG / fname, low_memory=False)
        df["pond"] = pond
        frames.append(df)
    return frames


def standardize(frames):
    """Map the per-file column names to one schema and parse timestamps."""
    out = []
    for df in frames:
        ren = {}
        for std, key in KEYS.items():
            col = next(c for c in df.columns if key in c.lower())
            ren[col] = std
        tcol = next(c for c in df.columns if "creat" in c.lower())
        ren[tcol] = "raw_time"
        d = df.rename(columns=ren)[["pond", "raw_time"] + list(KEYS)].copy()
        s = d["raw_time"].astype(str).str.strip()
        d["date_only"] = s.str.len() <= 10          # e.g. "29/1/2022" summary rows
        s = s.str.replace(r"\s*(CET|UTC)$", "", regex=True)
        # ISO strings (2021-06-19 ...) must NOT be read day-first or 2021-07-01 becomes 7 Jan.
        iso = s.str.match(r"^\d{4}-\d{2}-\d{2}")
        d["time"] = pd.NaT
        d.loc[iso, "time"] = pd.to_datetime(s[iso], format="%Y-%m-%d %H:%M:%S", errors="coerce")
        d.loc[~iso, "time"] = pd.to_datetime(s[~iso], format="mixed", dayfirst=True, errors="coerce")
        d["time"] = pd.to_datetime(d["time"])
        out.append(d)
    return pd.concat(out, ignore_index=True)
