"""Paths and fixed settings used across the project."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
OUT_DIR = ROOT / "outputs"
FIG_DIR = OUT_DIR / "figures"
DB_PATH = OUT_DIR / "inflation.duckdb"

# MoSPI CPI (Base 2012=100) group weights for the Combined sector, in percent.
# Source: MoSPI CPI press release, Annexure I (weights column, Combined).
GROUP_WEIGHTS = {
    "G1": 45.86,  # Food and beverages
    "G2": 2.38,   # Pan, tobacco and intoxicants
    "G3": 6.53,   # Clothing and footwear
    "G4": 10.07,  # Housing
    "G5": 6.84,   # Fuel and light
    "G6": 28.32,  # Miscellaneous
}

# RBI's inflation target is 4% with a tolerance band of 2% to 6%.
RBI_TARGET = 4.0
RBI_UPPER = 6.0
RBI_LOWER = 2.0

SECTORS = ("rural", "urban", "combined")
MAIN_SECTOR = "combined"

# Forecast settings
FORECAST_HORIZON = 12        # months ahead
BACKTEST_ORIGINS = 24        # rolling forecast origins at the end of the sample
STABILITY_SEEDS = (0, 1, 2, 3, 4)
OPTUNA_TRIALS = 30

# Gemini model: "latest" alias so the app keeps working when Google retires a version.
GEMINI_MODEL_DEFAULT = "gemini-flash-latest"
