"""Run the whole analysis: data -> DuckDB -> indicators -> tests -> forecasts -> report.

Usage:  python run_pipeline.py
Put the MoSPI CPI CSV file(s) in data/raw/ first.
"""
import json
import sys
import time
from pathlib import Path

import duckdb
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent / "src"))

from iil import events as events_mod, forecast, global_cpi, gold, indicators, ingest, llm, official, report, stats_tests  # noqa: E402
from iil.config import DB_PATH, OUT_DIR  # noqa: E402


def main():
    t0 = time.time()
    OUT_DIR.mkdir(exist_ok=True)
    say = lambda m: print(f"[{time.time() - t0:6.1f}s] {m}", flush=True)

    say("Reading MoSPI files and running data checks ...")
    long, checks = ingest.to_long(ingest.read_raw())
    checks = pd.DataFrame(checks)
    failed = checks[checks.status == "fail"]
    if len(failed):
        print(failed.to_string(index=False))
        sys.exit("Data checks failed. Fix the input file and run again.")

    say("Building indicators, pressure index and anomaly flags ...")
    ind = indicators.build_indicators(long)
    pres_detail = indicators.pressure_index(ind)

    say("Adding official MoSPI figures Feb 2024 - Nov 2026 (old and new CPI series) ...")
    link = official.linked_index(ind["headline_index"])
    head = official.headline_table(ind)
    head["linked_index"] = link
    head["momentum_3m_saar"] = indicators.momentum(link)
    head["gap_to_target"] = head["headline_yoy"] - 4
    head["repo_rate"] = official.repo_monthly(head.index)
    head["real_repo_rate"] = head["repo_rate"] - head["headline_yoy"]
    pres = indicators.pressure_index(head, ["gap_to_target", "food_yoy", "momentum_3m_saar"])
    divs = official.divisions()
    newg = official.new_general().set_index("date")["index"]
    divs["index_year_ago"] = divs["index"] / (1 + divs["yoy"] / 100)
    divs["contribution_pts"] = (divs["weight"] / 100 * (divs["index"] - divs["index_year_ago"])
                                / divs["date"].map(lambda d: newg[d - pd.DateOffset(years=1)]) * 100)
    nf = divs[divs.code != 1].assign(wi=lambda d: d.weight * d["index"], wa=lambda d: d.weight * d.index_year_ago)
    nf = nf.groupby("date")[["wi", "wa"]].sum()
    head["nonfood_yoy"] = 100 * (nf.wi / nf.wa - 1)
    anom = indicators.anomalies(long)
    w = indicators.wide_index(long)
    subs = [c for c in w.columns if c.count(".") == 2]
    names = long.drop_duplicates("series_code").set_index("series_code")["series_name"]
    sub_yoy = (indicators.yoy(w[subs]).stack().rename("yoy").reset_index()
               .rename(columns={"level_1": "series_code"}))
    sub_yoy.columns = ["date", "series_code", "yoy"]
    sub_yoy["series_name"] = sub_yoy["series_code"].map(names)

    say("Running statistical tests (SciPy, Statsmodels) ...")
    tests, coefs = stats_tests.run_all(ind)

    fc = forecast.run(link, log=say)

    glob = global_cpi.run(ind["headline_yoy"], log=say)
    if glob:
        checks = pd.concat([checks, pd.DataFrame(glob["checks"])], ignore_index=True)

    say("Gold vs inflation ...")
    g = gold.load()
    gold_tables, gold_facts = {}, None
    if g is not None:
        gd = gold.with_cpi(g, link)
        gt = gold.growth_table(gd)
        gold_tables = {"gold": gd, "gold_growth": gt, "gold_yearly": gold.yearly(gd)}
        gold_facts = gold.facts(gd, gt)

    say("Writing DuckDB database ...")
    if DB_PATH.exists():
        DB_PATH.unlink()
    con = duckdb.connect(str(DB_PATH))
    tables = {
        "cpi": long.drop(columns=["source_file"]),
        "quality_checks": checks,
        "indicators": ind.reset_index(names="date"),
        "subgroup_yoy": sub_yoy.dropna(),
        "pressure": pres.reset_index(names="date"),
        "pressure_detail": pres_detail.reset_index(names="date"),
        "headline": head.reset_index(),
        "divisions_2026": divs,
        "top_items_2026": official.top_items(),
        "repo_decisions": official.repo_rate(),
        "nifty_yearly": official.nifty(),
        "events": pd.DataFrame(events_mod.event_rows()),
        "anomalies": anom,
        "stat_tests": tests,
        "regression_coefs": coefs,
        "forecast_scores": fc["scores"],
        "backtests": fc["backtests"],
        "forecasts": fc["forecasts"],
        "stability": fc["stability"],
    }
    if glob:
        tables.update({"global_latest": glob["latest"], "global_yoy": glob["yoy_long"],
                       "global_pressure": glob["pressure"], "global_sync": glob["sync"],
                       "global_clusters": glob["clusters"], "global_spillovers": glob["spillovers"],
                       "global_forecasts": glob["forecasts"], "global_scores": glob["scores"]})
    tables.update(gold_tables)
    for name, df in tables.items():
        con.register("tmp_df", df)
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM tmp_df")
        con.unregister("tmp_df")
    con.execute("""CREATE VIEW subgroup_latest AS SELECT * FROM subgroup_yoy
                   WHERE date = (SELECT max(date) FROM subgroup_yoy)""")
    meta = {**fc["meta"], "pressure": pres.attrs, "built_seconds": round(time.time() - t0, 1),
            "global": glob["meta"] if glob else None, "gold": gold_facts}
    con.execute("CREATE TABLE meta AS SELECT ? AS json", [json.dumps(meta, default=str)])
    facts = llm.build_facts(con)
    con.close()

    say("Writing charts and FINDINGS.md ...")
    report.make_figures(ind, pres_detail, sub_yoy.dropna(), fc)
    report.write_findings(facts, llm.rule_based_explanation(facts), checks, tests, fc, pres_detail.attrs, anom, glob)

    say(f"Done. Best model: {fc['meta']['best_model']}. Open outputs/FINDINGS.md "
        "or run: streamlit run streamlit_app.py")


if __name__ == "__main__":
    main()
