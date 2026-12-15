"""Tests for data checks, indicators, forecasting helpers and the LLM safety layer.

Run: pytest -q   (needs outputs/inflation.duckdb from run_pipeline.py for the last tests)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from iil import forecast, indicators, ingest, llm  # noqa: E402
from iil.config import DB_PATH  # noqa: E402


@pytest.fixture(scope="module")
def long():
    df, checks = ingest.to_long(ingest.read_raw())
    assert all(c["status"] != "fail" for c in checks)
    return df


def test_weights_rebuild_general_index(long):
    w = indicators.wide_index(long)
    from iil.config import GROUP_WEIGHTS
    rebuilt = sum(w[g] * v for g, v in GROUP_WEIGHTS.items()) / 100
    assert (rebuilt - w["GEN"]).abs().max() < 0.6


def test_duplicates_are_removed():
    raw = ingest.read_raw()
    doubled = pd.concat([raw, raw], ignore_index=True)
    df, checks = ingest.to_long(doubled)
    single, _ = ingest.to_long(raw)
    assert len(df) == len(single)
    assert any("duplicate rows found" in c["detail"] and not c["detail"].startswith("0") for c in checks)


def test_missing_month_is_caught():
    raw = ingest.read_raw()
    gap = raw[~((raw["Year"] == "2018") & (raw["Month"] == "June"))]
    _, checks = ingest.to_long(gap)
    month_check = next(c for c in checks if c["check"] == "No missing months")
    assert month_check["status"] == "fail"


def test_headline_yoy_matches_known_value(long):
    ind = indicators.build_indicators(long)
    # MoSPI reported 7.79% for April 2022 (combined, final).
    assert abs(ind.loc["2022-04-01", "headline_yoy"] - 7.79) < 0.05


def test_pressure_index_is_standardised(long):
    p = indicators.pressure_index(indicators.build_indicators(long))
    assert abs(p["pressure_index"].mean()) < 1e-9
    assert p.attrs["equal_vs_pca_corr"] > 0.9


def test_yoy_path_uses_base_year_values():
    idx = pd.Series(np.arange(100, 124, dtype=float),
                    index=pd.date_range("2020-01-01", periods=24, freq="MS"))
    fc = np.full(12, 130.0)
    path = forecast.yoy_path(idx, fc)
    assert np.isclose(path[0], 100 * (130 / 112 - 1))


@pytest.mark.parametrize("sql", [
    "DROP TABLE cpi", "select 1; drop table cpi", "SELECT * FROM read_csv('x.csv')",
    "INSERT INTO cpi VALUES (1)", "COPY cpi TO 'x.csv'",
    "ATTACH 'other.db'", "select getenv('HOME')"])
def test_unsafe_sql_is_blocked(sql):
    ok, _ = llm.is_safe_select(sql)
    assert not ok


def test_safe_select_is_allowed():
    assert llm.is_safe_select("WITH a AS (SELECT 1 AS x) SELECT x FROM a")[0]


def test_grounding_rejects_invented_numbers():
    facts = {"headline": 5.1, "core": 3.53}
    assert llm._grounded("Inflation is 5.1% and core is 3.53%.", facts)
    assert not llm._grounded("Inflation will reach 7.2% soon.", facts)


@pytest.mark.skipif(not DB_PATH.exists(), reason="run run_pipeline.py first")
def test_rule_based_fallback_answers_without_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setattr(llm, "_api_key", lambda: None)
    res = llm.ask("What is the forecast?")
    assert res["source"] == "rule-based" and len(res["table"]) == 12


@pytest.mark.skipif(not DB_PATH.exists(), reason="run run_pipeline.py first")
def test_unsafe_llm_sql_falls_back(monkeypatch):
    monkeypatch.setattr(llm, "_api_key", lambda: "fake")
    monkeypatch.setattr(llm, "_gemini", lambda *a, **k: "DROP TABLE cpi")
    res = llm.ask("which categories are rising fastest")
    assert res["source"] == "rule-based" and "could not run" in res["note"]


@pytest.mark.skipif(not DB_PATH.exists(), reason="run run_pipeline.py first")
def test_llm_sql_path_runs_read_only(monkeypatch):
    answers = iter(["SELECT round(max(headline_yoy),2) AS peak FROM indicators",
                    "The peak was 999 percent."])
    monkeypatch.setattr(llm, "_api_key", lambda: "fake")
    monkeypatch.setattr(llm, "_gemini", lambda *a, **k: next(answers))
    res = llm.ask("what was the peak inflation?")
    assert res["source"] == "gemini" and res["table"].shape == (1, 1)
    assert res["note"]  # the invented 999 was caught and hidden


# ---------------- global module (uses a SYNTHETIC file in FRED's format; not real data) ----------------
from iil import global_cpi  # noqa: E402

FIX = Path(__file__).parent / "fixtures"


def test_fred_file_is_parsed():
    idx, checks = global_cpi.read_fred(FIX / "fredgraph_synthetic.csv")
    assert {"USA", "CHN", "IND"} <= set(idx.columns)
    assert checks[0]["status"] == "pass"


def test_global_run_produces_all_outputs(long):
    ind = indicators.build_indicators(long)
    out = global_cpi.run(ind["headline_yoy"], log=lambda m: None, folder=FIX)
    assert len(out["latest"]) >= 9 and (out["latest"].country == "India").any()
    assert out["latest"].loc[out["latest"].country == "India", "source"].iloc[0] == "MoSPI"
    assert 2 <= out["meta"]["clusters"]["k"] <= 5
    assert set(out["forecasts"].h) == set(range(1, 13))
    assert out["pressure"]["share_above_target"].between(0, 100).all()
