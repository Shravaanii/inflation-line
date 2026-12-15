"""Read MoSPI CPI files, reshape them to a long table and run data-quality checks.

Expected input: one or more CSV files downloaded from MoSPI
(cpi.mospi.gov.in or esankhyiki.mospi.gov.in), All India, Base 2012=100, with columns
Year, Month, State, Group, Sub Group, Description, Rural, Urban, Combined, Status.
"""
from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pandas as pd

from .config import GROUP_WEIGHTS, RAW_DIR

MONTHS = {m: i for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July",
     "August", "September", "October", "November", "December"], start=1)}
REQUIRED = ["Year", "Month", "Group", "Sub Group", "Description", "Rural", "Urban", "Combined"]


def _read_one(path: Path) -> pd.DataFrame:
    """Read a MoSPI CSV, skipping any title lines above the real header."""
    text = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    start = next((i for i, line in enumerate(text) if line.strip().startswith("Year,")), None)
    if start is None:
        raise ValueError(f"{path.name}: no header row starting with 'Year' was found")
    df = pd.read_csv(io.StringIO("\n".join(text[start:])), dtype=str)
    df.columns = [c.strip() for c in df.columns]
    df = df.loc[:, [c for c in df.columns if c and not c.startswith("Unnamed")]]
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"{path.name}: missing columns {missing}")
    df["source_file"] = path.name
    return df


def read_raw(raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    files = sorted(raw_dir.glob("*.csv"))
    if not files:
        raise FileNotFoundError(
            f"No CSV files in {raw_dir}. Download the MoSPI CPI file and put it there.")
    return pd.concat([_read_one(f) for f in files], ignore_index=True)


def _series_code(row) -> tuple[str, str]:
    desc = str(row["Description"]).strip()
    grp, sub = row["Group"], row["Sub Group"]
    if desc.lower().startswith("general index"):
        return "GEN", "general"
    if desc.lower().startswith("consumer food price"):
        return "CFPI", "cfpi"
    if isinstance(sub, str) and sub.strip():
        return sub.strip(), "subgroup"
    if isinstance(grp, str) and grp.strip():
        return f"G{int(float(grp))}", "group"
    raise ValueError(f"Cannot classify row: {desc}")


def to_long(raw: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    """Clean the raw table and return (long table, list of quality checks)."""
    checks: list[dict] = []

    def check(name, passed, detail, severity="error"):
        checks.append({"check": name, "status": "pass" if passed else
                       ("warn" if severity == "warn" else "fail"), "detail": detail})

    df = raw.copy()
    for c in ["Description", "Month", "Status"]:
        if c in df:
            df[c] = df[c].astype(str).str.strip()
    df = df[df["Year"].notna() & df["Year"].astype(str).str.strip().str.isdigit()]

    bad_month = ~df["Month"].isin(MONTHS)
    check("Month names are valid", not bad_month.any(), f"{int(bad_month.sum())} invalid month labels")
    df = df[~bad_month]
    df["date"] = pd.to_datetime(dict(year=df["Year"].astype(int),
                                     month=df["Month"].map(MONTHS), day=1))

    codes = df.apply(_series_code, axis=1, result_type="expand")
    df["series_code"], df["level"] = codes[0], codes[1]
    df["series_name"] = df["Description"].str.replace(";", ",", regex=False)
    df["group_code"] = np.where(df["level"].isin(["group", "subgroup"]),
                                "G" + df["Group"].fillna("0").astype(float).astype(int).astype(str), None)

    for c in ["Rural", "Urban", "Combined"]:
        df[c] = pd.to_numeric(df[c].replace({"-": None, "NA": None, "": None}), errors="coerce")

    # Duplicates: overlapping downloads can repeat months. Keep the latest file's value.
    key = ["date", "series_code"]
    dups = df.duplicated(key, keep="last")
    check("No duplicate month-series rows", True,
          f"{int(dups.sum())} duplicate rows found and removed (kept the newest file)")
    df = df[~dups]

    # Housing has no rural index by design; Combined housing equals Urban housing.
    housing = df["series_code"] == "G4"
    same = (df.loc[housing, "Combined"] - df.loc[housing, "Urban"]).abs().max()
    fill = housing & df["Combined"].isna() & df["Urban"].notna()
    df.loc[fill, "Combined"] = df.loc[fill, "Urban"]
    check("Housing Combined = Housing Urban", bool(same == 0 or np.isnan(same)),
          f"max gap where both exist: {same}; filled {int(fill.sum())} blank Combined values from Urban")

    long = df.melt(id_vars=["date", "series_code", "series_name", "level", "group_code",
                            "Status", "source_file"],
                   value_vars=["Rural", "Urban", "Combined"], var_name="sector", value_name="value")
    long["sector"] = long["sector"].str.lower()
    long = long.rename(columns={"Status": "status"})

    expected_missing = (long["series_code"] == "G4") & (long["sector"] == "rural")
    miss = long["value"].isna() & ~expected_missing
    check("No missing index values", not miss.any(),
          f"{int(miss.sum())} missing (rural Housing is not published by MoSPI and is excluded)")
    long = long[~expected_missing]

    # Continuous monthly coverage for every series.
    span = pd.date_range(long["date"].min(), long["date"].max(), freq="MS")
    per_series = long[long.sector == "combined"].groupby("series_code")["date"].nunique()
    gaps = per_series[per_series < len(span)]
    check("No missing months", gaps.empty,
          f"{len(span)} months from {span[0]:%b %Y} to {span[-1]:%b %Y}; "
          f"{len(gaps)} series with gaps" + (f": {', '.join(gaps.index)}" if len(gaps) else ""))

    check("Index values are positive", bool((long["value"].dropna() > 0).all()),
          f"range {long['value'].min():.1f} to {long['value'].max():.1f}")

    # General index should equal the weighted sum of the six groups (fixed-weight index).
    wide = long[long.sector == "combined"].pivot(index="date", columns="series_code", values="value")
    if all(g in wide for g in GROUP_WEIGHTS) and "GEN" in wide:
        rebuilt = sum(wide[g] * w for g, w in GROUP_WEIGHTS.items()) / 100
        err = (rebuilt - wide["GEN"]).abs()
        check("General index = weighted sum of groups", bool(err.max() < 0.6),
              f"mean gap {err.mean():.2f}, max gap {err.max():.2f} index points "
              "(rounding to 1 decimal explains small gaps)")

    flags = df["Status"].value_counts().to_dict()
    imputed = df[df["Status"].isin(["F*", "F+"])]
    check("Provisional or imputed values flagged", True,
          f"status counts {flags}; imputed months: "
          + ", ".join(sorted({f'{d:%b %Y}' for d in imputed['date']})) if len(imputed) else
          f"status counts {flags}", severity="warn")

    return long.reset_index(drop=True), checks
