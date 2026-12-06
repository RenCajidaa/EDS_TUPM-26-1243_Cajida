"""Fixed study settings for AQU-01 Anoxic Event Prediction."""
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA_ORIG = BASE / "data" / "original"
DATA_CLEAN = BASE / "data" / "cleaned"
OUT_STATIC = BASE / "outputs" / "static"
OUT_ANIM = BASE / "outputs" / "animations"
OUT_TABLES = BASE / "outputs" / "tables"

TOPIC_ID = "AQU-01"
TITLE = "Anoxic Event Prediction in Aquaponics Catfish Ponds"
DATASET_URL = "https://www.kaggle.com/datasets/ogbuokiriblessing/sensor-based-aquaponics-fish-pond-datasets"
LICENSE = "CC BY 4.0"

PONDS = {"Pond 3": "IoTPond3.csv", "Pond 4": "IoTPond4.csv"}

# Plausibility ranges used in the Clean stage (see README / paper Section IV).
VALID = {
    "temperature": (15.0, 40.0),   # deg C
    "turbidity": (0.0, 3000.0),    # NTU (sensor range)
    "do": (0.0, 20.0),             # mg/L, labelled g/ml in the source
    "ph": (5.0, 10.0),      # plausible pond range; probe glitches (e.g. 0.08, 15) removed
    "ammonia": (0.0, 1000.0),
    "nitrate": (0.0, 1000.0),
}
LOW_DO = 3.0  # mg/L, hypoxic-stress threshold (Boyd & Hanson 2010; MSU Extension)
VARS = ["temperature", "turbidity", "do", "ph", "ammonia", "nitrate"]
LABELS = {"temperature": "Temperature (C)", "turbidity": "Turbidity (NTU)",
          "do": "Dissolved oxygen (mg/L)", "ph": "pH", "ammonia": "Ammonia",
          "nitrate": "Nitrate"}
