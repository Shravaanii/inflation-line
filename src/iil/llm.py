"""Plain-English explanations and questions over the data, using the Gemini API.

Safety and control:
* The model only sees a small JSON of facts computed by the pipeline, and is told to use
  only those numbers. Any number in its answer that is not in the facts makes us reject
  the answer and use the rule-based explanation instead.
* Questions are answered with SQL that must be a single read-only SELECT. The query runs on
  a DuckDB connection opened in read-only mode, with a row limit.
* With no API key, or if Gemini fails, rule-based fallbacks answer instead.
"""
from __future__ import annotations

import json
import os
import re

import duckdb
import pandas as pd

from .config import DB_PATH, GEMINI_MODEL_DEFAULT, RBI_TARGET, RBI_UPPER

# ---------------- Gemini client ----------------

def _api_key() -> str | None:
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if key:
        return key
    try:
        import streamlit as st
        return st.secrets.get("GEMINI_API_KEY")
    except Exception:
        return None


GEMINI_MODELS = ["gemini-flash-latest", "gemini-3.5-flash", "gemini-3.6-flash", "gemini-3.1-flash-lite",
                 "gemini-2.5-flash"]
LAST_ERROR: dict = {"text": None}


def _explain_error(e: Exception) -> str:
    s = str(e)
    if "401" in s or "UNAUTHENTICATED" in s or "API key not valid" in s or "API_KEY_INVALID" in s:
        return ("Gemini rejected the key (401). Check that the key in secrets.toml is the full key, with no "
                "spaces, and that it hasn't been deleted in AI Studio.")
    if "429" in s or "RESOURCE_EXHAUSTED" in s:
        return "Gemini's free-tier limit was reached for now (429). Built-in answers are used until it resets."
    if "blocked" in s.lower() or "proxy" in s.lower():
        return "A network or firewall is blocking Google's Gemini servers. Try another Wi-Fi or turn off the VPN."
    if "403" in s or "PERMISSION_DENIED" in s:
        return "This key's project isn't allowed to use Gemini (403). Create the key in Google AI Studio."
    return "Gemini could not be reached: " + s[:160]


def _gemini(prompt: str, system: str, max_tokens: int = 400) -> str | None:
    key = _api_key()
    if not key:
        return None
    try:
        from google import genai
        from google.genai import types
    except ImportError:
        LAST_ERROR["text"] = "The google-genai package is not installed (pip install -r requirements.txt)."
        return None
    client = genai.Client(api_key=key.strip())
    models = [os.environ["GEMINI_MODEL"]] if os.environ.get("GEMINI_MODEL") else GEMINI_MODELS
    for model in models:
        try:
            resp = client.models.generate_content(
                model=model, contents=prompt,
                config=types.GenerateContentConfig(system_instruction=system, temperature=0.1,
                                                   max_output_tokens=max_tokens))
            LAST_ERROR["text"] = None
            return (resp.text or "").strip() or None
        except Exception as e:  # unknown model -> try the next one; auth or quota -> stop
            msg = str(e)
            LAST_ERROR["text"] = _explain_error(e)
            if not ("404" in msg or "NOT_FOUND" in msg or "not found" in msg.lower() or "not supported" in msg.lower()):
                return None
    return None


def gemini_available() -> bool:
    return _api_key() is not None


# ---------------- facts ----------------

def build_facts(con: duckdb.DuckDBPyConnection) -> dict:
    h = con.execute("""SELECT date, headline_yoy, food_yoy, nonfood_yoy, momentum_3m_saar, repo_rate, series
                       FROM headline WHERE headline_yoy IS NOT NULL ORDER BY date DESC LIMIT 13""").df()
    now, yr = h.iloc[0], h.iloc[12] if len(h) > 12 else h.iloc[-1]
    p = con.execute("SELECT pressure_index, regime FROM pressure ORDER BY date DESC LIMIT 1").fetchone()
    best = con.execute("SELECT model, mae_all FROM forecast_scores ORDER BY mae_all LIMIT 1").fetchone()
    fc = con.execute("""SELECT date, forecast_yoy, lower_80, upper_80 FROM forecasts
                        WHERE is_best ORDER BY h""").df()
    top = con.execute("""SELECT division, yoy FROM divisions_2026 WHERE date = (SELECT max(date) FROM divisions_2026)
                         ORDER BY yoy DESC LIMIT 3""").df()
    items = con.execute("""SELECT item, yoy FROM top_items_2026 WHERE side='high'
                           AND date = (SELECT max(date) FROM top_items_2026) ORDER BY rank LIMIT 3""").df()
    r = lambda x: None if x is None or pd.isna(x) else round(float(x), 2)
    facts = {
        "latest_month": f"{now['date']:%B %Y}",
        "cpi_series": "base 2024=100 (new series from January 2026)" if now["series"] == "base 2024" else "base 2012=100",
        "headline_inflation_pct": r(now["headline_yoy"]),
        "headline_a_year_earlier_pct": r(yr["headline_yoy"]),
        "food_inflation_pct": r(now["food_yoy"]),
        "nonfood_inflation_pct": r(now["nonfood_yoy"]),
        "momentum_3m_annualised_pct": r(now["momentum_3m_saar"]),
        "repo_rate_pct": r(now["repo_rate"]),
        "rbi_target_pct": RBI_TARGET, "rbi_upper_band_pct": RBI_UPPER,
        "pressure_index": r(p[0]), "pressure_regime": p[1],
        "fastest_rising_divisions": {row.division: r(row.yoy) for row in top.itertuples()},
        "fastest_rising_items": {row.item: r(row.yoy) for row in items.itertuples()},
        "best_forecast_model": best[0], "best_model_backtest_mae_pts": r(best[1]),
        "forecast_in_6_months_pct": r(fc.iloc[5]["forecast_yoy"]) if len(fc) > 5 else None,
        "forecast_in_12_months_pct": r(fc.iloc[-1]["forecast_yoy"]) if len(fc) else None,
        "forecast_12m_range_80pct": [r(fc.iloc[-1]["lower_80"]), r(fc.iloc[-1]["upper_80"])] if len(fc) else None,
        "forecast_12m_month": f"{fc.iloc[-1]['date']:%B %Y}" if len(fc) else None,
    }
    tables = {r_[0] for r_ in con.execute("SELECT table_name FROM information_schema.tables").fetchall()}
    if "global_latest" in tables:
        g = con.execute("SELECT country, yoy, gap_to_target, latest_month FROM global_latest "
                        "ORDER BY gap_to_target DESC").df()
        facts["global_countries_compared"] = len(g)
        facts["global_share_above_own_target_pct"] = r(100 * (g.gap_to_target > 0).mean())
    return facts


# ---------------- explanation ----------------

EXPLAIN_SYSTEM = """You explain India's retail (CPI) inflation to a busy business client.
Rules:
- Use ONLY the numbers in FACTS. Never invent, round differently or estimate other numbers.
- Write exactly 3 bullet points, each one sentence, plain English, no jargon.
- Bullet 1: where inflation is now versus the RBI target. Bullet 2: what is driving it.
  Bullet 3: what the forecast suggests, mentioning its uncertainty range.
- Under 90 words in total. No headings, no advice, no predictions beyond the forecast given."""


def _numbers(text: str) -> set[float]:
    return {abs(float(n)) for n in re.findall(r"-?\d+(?:\.\d+)?", text.replace(",", ""))}


def _numbers_ok(answer: str, source_text: str, extra=(1, 2, 3, 4, 6, 12, 80)) -> bool:
    """True if every number in the answer appears in the source (or is a small count/year)."""
    allowed = _numbers(source_text) | set(map(float, extra))
    for n in _numbers(answer):
        if 2000 <= n <= 2100:
            continue
        if not any(abs(n - a) < 0.006 for a in allowed):
            return False
    return True


def _grounded(answer: str, facts: dict) -> bool:
    return _numbers_ok(answer, json.dumps(facts))


def rule_based_explanation(f: dict) -> str:
    level = ("above the RBI's 6% upper limit" if f["headline_inflation_pct"] > RBI_UPPER else
             "above the RBI's 4% target but within its band" if f["headline_inflation_pct"] > RBI_TARGET else
             "at or below the RBI's 4% target")
    nf = f.get("nonfood_inflation_pct")
    driver = ("food prices" if nf is not None and f["food_inflation_pct"] - nf > 1 else
              "non-food prices" if nf is not None and nf - f["food_inflation_pct"] > 1 else "food and non-food prices")
    items = ", ".join(list(f.get("fastest_rising_items") or {})[:2])
    lines = [
        f"- In {f['latest_month']}, retail inflation was {f['headline_inflation_pct']}%, {level} "
        f"(a year earlier it was {f['headline_a_year_earlier_pct']}%).",
        f"- It is mainly driven by {driver}: food inflation is {f['food_inflation_pct']}%"
        + (f" and the rest of the basket {nf}%" if nf is not None else "") + (f", with {items} rising fastest." if items else "."),
    ]
    if f.get("forecast_in_12_months_pct") is not None:
        lo, hi = f["forecast_12m_range_80pct"]
        lines.append(f"- The {f['best_forecast_model']} model expects about {f['forecast_in_12_months_pct']}% by "
                     f"{f['forecast_12m_month']}, likely between {lo}% and {hi}%.")
    return "\n".join(lines)


def explain(facts: dict) -> tuple[str, str]:
    """Return (text, source) where source is 'gemini' or 'rule-based'."""
    ans = _gemini("FACTS:\n" + json.dumps(facts, indent=1), EXPLAIN_SYSTEM, 300)
    if ans and _grounded(ans, facts):
        return ans, "gemini"
    return rule_based_explanation(facts), "rule-based"


# ---------------- questions with read-only SQL ----------------

SCHEMA = """DuckDB tables. Inflation numbers are yearly % changes unless the column says index.
headline(date DATE, headline_yoy, food_yoy, nonfood_yoy, series ['base 2012','base 2024'], linked_index,
         momentum_3m_saar, repo_rate, real_repo_rate)
    -- official all-India retail inflation, Jan 2014 to the latest month. USE THIS for any question about
       headline or food inflation in any year. nonfood_yoy exists only from Jan 2026.
divisions_2026(date DATE, code, division, weight, index, yoy, contribution_pts)
    -- the 12 spending divisions of the new CPI (base 2024), monthly in 2026. contribution_pts = points
       each division adds to headline inflation. Divisions: 'Food and beverages', 'Transport',
       'Restaurants and accommodation services', 'Education services', 'Health', 'Housing, water, electricity,
       gas and other fuels', 'Clothing and footwear', 'Information and communication', etc.
top_items_2026(date DATE, side ['high','low'], rank, item, yoy)
    -- the 5 items with the highest and lowest yearly inflation each month of 2026 (onion, silver jewellery...)
repo_decisions(date DATE, repo_rate, change_bps, note)  -- every RBI repo rate change since 2014
nifty_yearly(year, close, return_pct, partial BOOLEAN, note)  -- Nifty 50 yearly price return; 2026 is partial
events(month, name, headline, what, why, rbi, gained, lost, numbers, year_headlines)
    -- the story of each turning point (demonetisation, GST, lockdown, tomato summer, record low, ...)
subgroup_yoy(date DATE, series_code, series_name, yoy)  -- 20 old-series subgroups, 2014 to Jan 2024 only
anomalies(date DATE, series_name, mom_change, usual_for_month, robust_z, direction)  -- 2013 to Jan 2024
forecasts(model, date DATE, h, forecast_yoy, lower_80, upper_80, is_best BOOLEAN)
forecast_scores(model, mae_all, rmse_all, mae_h1, mae_h3, mae_h6, mae_h12)
pressure(date DATE, pressure_index, regime)
gold(date DATE, usd_per_oz, inr_per_usd, inr_per_10g, cpi, gold_yoy)   -- international gold price in rupees per 10 g
gold_yearly(year, gold_change_pct, partial BOOLEAN)
gold_growth(start DATE, "end" DATE, gold_value, gold_real, cash_real, price_rise_pct, gold_rise_pct)
global_latest(iso3, country, latest_month, yoy, target, gap_to_target)  -- may not exist"""

SQL_EXAMPLES = """Examples:
Q: When was food inflation highest?
SELECT strftime(date,'%b %Y') AS month, round(food_yoy,2) AS food_inflation FROM headline ORDER BY food_yoy DESC LIMIT 5
Q: Average inflation each year
SELECT year(date) AS year, round(avg(headline_yoy),2) AS avg_inflation, count(*) AS months FROM headline GROUP BY 1 ORDER BY 1
Q: What pushed inflation up in November 2026?
SELECT division, round(yoy,2) AS inflation, round(contribution_pts,2) AS points_added FROM divisions_2026 WHERE date='2026-11-01' ORDER BY contribution_pts DESC
Q: How did onion prices move in 2026?
SELECT strftime(date,'%b %Y') AS month, round(yoy,1) AS onion_inflation FROM top_items_2026 WHERE item='Onion' ORDER BY date
Q: What happened during demonetisation?
SELECT name, headline, what, why, rbi FROM events WHERE name ILIKE '%demonet%'"""

SQL_SYSTEM = f"""You write one DuckDB SQL query that answers a question about India's prices.
{SCHEMA}
{SQL_EXAMPLES}
Rules: output ONLY the SQL, no explanation, no code fences. A single SELECT (WITH is fine).
Never modify data. Use strftime(date, '%b %Y') to show months. Round numbers to 2 decimals.
Return at most 24 rows. For 'why' or 'what happened' questions, select from events."""

FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|attach|detach|copy|export|import|install|load|"
    r"pragma|set|call|checkpoint|vacuum|replace|truncate|grant)\b|read_\w+\s*\(|\bglob\s*\(|"
    r"http|getenv|;\s*\S", re.I)


def is_safe_select(sql: str) -> tuple[bool, str]:
    s = sql.strip().rstrip(";").strip()
    if not re.match(r"^(select|with)\b", s, re.I):
        return False, "Only SELECT queries are allowed."
    if FORBIDDEN.search(s):
        return False, "The query uses a blocked keyword or function."
    return True, s


def run_safe_sql(sql: str, db_path=DB_PATH, limit: int = 200) -> pd.DataFrame:
    ok, s = is_safe_select(sql)
    if not ok:
        raise ValueError(s)
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        return con.execute(f"SELECT * FROM ({s}) AS q LIMIT {limit}").df()
    finally:
        con.close()


# ---------------- built-in answers (no API key needed) ----------------

MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
ADVICE = re.compile(r"\b(should i|shall i|is it (a )?good (time )?to|worth (buying|investing)|recommend|"
                    r"which (stock|fund|share)|buy or sell|invest in|good investment)\b", re.I)
EVENT_WORDS = {"demonet": "Demonetisation", "note ban": "Demonetisation", "gst 2": "Record low", "gst cut": "Record low",
               "gst": "GST", "onion crisis": "Onion crisis", "lockdown": "Lockdown", "covid": "Lockdown",
               "pandemic": "Lockdown", "war": "War & fuel", "ukraine": "War & fuel", "tomato": "Tomato summer",
               "record low": "Record low", "new series": "New basket", "base year": "New basket",
               "new basket": "New basket", "monsoon": "Above six again", "iran": "Above six again",
               "rate hike": "Above six again", "2014": "Where it begins"}
DIVISION_WORDS = {"transport": "Transport", "petrol": "Transport", "diesel": "Transport", "fuel": "Transport",
                  "education": "Education services", "school": "Education services", "health": "Health",
                  "medic": "Health", "restaurant": "Restaurants and accommodation services",
                  "eating out": "Restaurants and accommodation services", "rent": "Housing, water, electricity, gas and other fuels",
                  "housing": "Housing, water, electricity, gas and other fuels", "electric": "Housing, water, electricity, gas and other fuels",
                  "cloth": "Clothing and footwear", "phone": "Information and communication",
                  "internet": "Information and communication", "mobile": "Information and communication",
                  "jewel": "Personal care, social protection and miscellaneous"}


def _month_in(q: str):
    m = re.search(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(20[12]\d)\b", q)
    return (int(m.group(2)), MONTHS[m.group(1)]) if m else None


def rule_based_query(question: str) -> tuple[str, str]:
    q = question.lower()
    years = re.findall(r"\b(20[12]\d)\b", q)
    mon = _month_in(q)

    story_q = any(w in q for w in ("why", "what happened", "what was", "story", "explain", "cause", "reason",
                                   "tell me about", "about the"))
    if story_q:
        if "onion" in q and "2019" not in q:
            return ("The story: Above six again", "SELECT name, headline, what, why, rbi, numbers FROM events WHERE name = 'Above six again'")
        for k, name in EVENT_WORDS.items():
            if k in q and not (k == "2014" and len(years) != 1):
                return (f"The story: {name}", f"SELECT name, headline, what, why, rbi, numbers FROM events WHERE name = '{name}'")
        if len(years) == 1:
            return (f"The story of {years[0]}", f"SELECT name, headline, what, why, rbi, numbers FROM events "
                    f"WHERE (month LIKE '{years[0]}%' OR (month = 'LATEST' AND '{years[0]}' = "
                    f"(SELECT strftime(max(date),'%Y') FROM headline)))")
    if any(w in q for w in ("demonet", "note ban", "lockdown", "tomato summer", "onion crisis", "ukraine")):
        for k, name in EVENT_WORDS.items():
            if k in q:
                return (f"The story: {name}", f"SELECT name, headline, what, why, rbi, numbers FROM events WHERE name = '{name}'")
    if any(w in q for w in ("event", "turning point", "milestone")):
        return ("Every turning point on the line", "SELECT month, name, headline FROM events ORDER BY month")

    if any(w in q for w in ("now", "current", "latest", "today", "this month")) and \
            not any(w in q for w in ("repo", "rbi", "gold", "nifty", "onion", "rate")):
        return ("Inflation right now",
                "SELECT strftime(date,'%b %Y') AS month, round(headline_yoy,2) AS inflation_pct, round(food_yoy,2) AS food_pct, "
                "(SELECT repo_rate FROM repo_decisions ORDER BY date DESC LIMIT 1) AS repo_now, "
                "(SELECT strftime(max(date),'%d %b %Y') FROM repo_decisions) AS repo_since FROM headline ORDER BY date DESC LIMIT 3")
    if any(w in q for w in ("repo", "interest rate", "rate hike", "rate cut", "rbi", "emi")):
        yf = f" WHERE year(date) IN ({','.join(sorted(set(years)))})" if years else ""
        return ("RBI repo rate decisions" + (f" in {', '.join(sorted(set(years)))}" if years else " since 2014"),
                "SELECT strftime(date,'%d %b %Y') AS decided_on, repo_rate, change_bps, note FROM repo_decisions"
                f"{yf} ORDER BY date DESC")
    if any(w in q for w in ("nifty", "sensex", "stock", "share market", "market return")):
        return ("Nifty 50 yearly return vs inflation",
                "SELECT n.year, round(n.return_pct,1) AS nifty_return_pct, round(avg(h.headline_yoy),2) AS avg_inflation, "
                "round(n.return_pct - avg(h.headline_yoy),1) AS beat_inflation_by FROM nifty_yearly n "
                "JOIN headline h ON year(h.date)=n.year GROUP BY n.year, n.return_pct ORDER BY n.year DESC")
    if "gold" in q:
        return ("Gold vs everyday prices: what ₹10,000 became from each starting year",
                "SELECT strftime(start,'%Y') AS from_year, round(gold_rise_pct,1) AS gold_rise_pct, "
                "round(price_rise_pct,1) AS prices_rise_pct, CAST(round(gold_value) AS INT) AS gold_rs, "
                "CAST(round(cash_real) AS INT) AS piggy_bank_rs FROM gold_growth ORDER BY start")
    if any(w in q for w in ("silver", "onion", "garlic", "ginger", "tomato", "potato", "sugar", "lemon")):
        it = next(w for w in ("silver", "onion", "garlic", "ginger", "tomato", "potato", "sugar", "lemon") if w in q)
        return (f"{it.title()} in the monthly top-five lists of 2026",
                f"SELECT strftime(date,'%b %Y') AS month, item, side, round(yoy,1) AS inflation_pct FROM top_items_2026 "
                f"WHERE item ILIKE '%{it}%' ORDER BY date")
    for k, div in DIVISION_WORDS.items():
        if k in q:
            return (f"{div}: inflation each month of 2026",
                    f"SELECT strftime(date,'%b %Y') AS month, round(yoy,2) AS inflation_pct, round(contribution_pts,2) AS points_added "
                    f"FROM divisions_2026 WHERE division LIKE '{div}%' ORDER BY date")
    if any(w in q for w in ("country", "countries", "global", "world", "usa", "america", "china", "japan")) and not years:
        if True:
            return ("Latest inflation by country vs its central-bank target",
                    "SELECT country, round(yoy,2) AS inflation_pct, target, round(gap_to_target,2) AS gap FROM global_latest "
                    "ORDER BY gap DESC")
    if any(w in q for w in ("accura", "model", "error", "trust")):
        return ("How accurate each forecasting model was in testing",
                "SELECT model, round(mae_all,2) AS avg_error_pts, round(mae_h1,2) AS one_month, round(mae_h12,2) AS twelve_months "
                "FROM forecast_scores ORDER BY mae_all")
    if any(w in q for w in ("forecast", "predict", "next year", "next month", "future", "expect", "will inflation")):
        return ("Forecast from the best model, next 12 months",
                "SELECT strftime(date,'%b %Y') AS month, round(forecast_yoy,2) AS forecast_pct, round(lower_80,2) AS low_80, "
                "round(upper_80,2) AS high_80 FROM forecasts WHERE is_best ORDER BY h")
    if any(w in q for w in ("what pushed", "driving", "drivers", "contribut", "which part", "basket", "divisions", "biggest")):
        return ("What is adding to inflation right now (latest month)",
                "SELECT division, round(weight,2) AS weight, round(yoy,2) AS inflation_pct, round(contribution_pts,2) AS points_added "
                "FROM divisions_2026 WHERE date=(SELECT max(date) FROM divisions_2026) ORDER BY contribution_pts DESC")
    if any(w in q for w in ("fastest", "rising", "costliest", "expensive", "cheapest", "falling", "which item", "top item")):
        return ("Items with the biggest price changes, latest month",
                "SELECT item, side, round(yoy,1) AS inflation_pct FROM top_items_2026 "
                "WHERE date=(SELECT max(date) FROM top_items_2026) ORDER BY yoy DESC")
    if any(w in q for w in ("highest", "peak", "maximum", "worst", "lowest", "minimum", "record")):
        low = any(w in q for w in ("lowest", "minimum"))
        col, label = ("food_yoy", "food") if "food" in q else ("headline_yoy", "headline")
        return (f"{'Lowest' if low else 'Highest'} months for {label} inflation since 2014",
                f"SELECT strftime(date,'%b %Y') AS month, round({col},2) AS inflation_pct FROM headline "
                f"ORDER BY {col} {'ASC' if low else 'DESC'} LIMIT 5")
    if any(w in q for w in ("above 6", "breach", "over 6", "above six", "outside")):
        return ("Months when inflation was above the RBI's 6% limit",
                "SELECT strftime(date,'%b %Y') AS month, round(headline_yoy,2) AS inflation_pct FROM headline "
                "WHERE headline_yoy > 6 ORDER BY date DESC")
    if "pressure" in q:
        return ("Inflation Pressure Index, last 24 months",
                "SELECT strftime(date,'%b %Y') AS month, round(pressure_index,2) AS pressure_index, regime FROM pressure "
                "ORDER BY date DESC LIMIT 24")
    if mon:
        y, m = mon
        return (f"Inflation in {['', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][m]} {y}",
                f"SELECT strftime(date,'%b %Y') AS month, round(headline_yoy,2) AS inflation_pct, round(food_yoy,2) AS food_pct, "
                f"repo_rate FROM headline WHERE year(date)={y} AND month(date)={m}")
    if len(years) >= 2:
        ys = ",".join(sorted(set(years)))
        return (f"Average inflation in {', '.join(sorted(set(years)))}",
                f"SELECT year(date) AS year, round(avg(headline_yoy),2) AS avg_inflation, round(avg(food_yoy),2) AS avg_food, "
                f"round(max(headline_yoy),2) AS highest_month FROM headline WHERE year(date) IN ({ys}) GROUP BY 1 ORDER BY 1")
    if len(years) == 1:
        y = years[0]
        return (f"Monthly inflation in {y}",
                f"SELECT strftime(date,'%b %Y') AS month, round(headline_yoy,2) AS inflation_pct, round(food_yoy,2) AS food_pct, "
                f"repo_rate FROM headline WHERE year(date)={y} ORDER BY date")
    if "food" in q:
        return ("Food vs headline inflation, last 24 months",
                "SELECT strftime(date,'%b %Y') AS month, round(headline_yoy,2) AS headline, round(food_yoy,2) AS food "
                "FROM headline ORDER BY date DESC LIMIT 24")
    if any(w in q for w in ("average", "each year", "yearly", "per year")):
        return ("Average inflation each year",
                "SELECT year(date) AS year, round(avg(headline_yoy),2) AS avg_inflation, count(*) AS months FROM headline "
                "GROUP BY 1 ORDER BY 1")
    return DEFAULT_RULE


DEFAULT_RULE = ("Headline and food inflation, last 12 months",
                "SELECT strftime(date,'%b %Y') AS month, round(headline_yoy,2) AS headline, round(food_yoy,2) AS food "
                "FROM headline ORDER BY date DESC LIMIT 12")


def _summarise(title: str, table: pd.DataFrame) -> str:
    """A plain sentence from a built-in query's result, no model needed."""
    if table.empty:
        return "Nothing in the data matches that question."
    cols = list(table.columns)
    first, last = table.iloc[0], table.iloc[-1]
    if "what" in cols:
        return f"{first['headline']}. {first['what']} {first['why']}"
    if "headline" in cols and "name" in cols:
        return f"{len(table)} turning points, from {table.iloc[0]['name']} to {table.iloc[-1]['name']}."
    if "decided_on" in cols:
        hikes, cuts = int((table.change_bps > 0).sum()), int((table.change_bps < 0).sum())
        return (f"The latest change: {first['change_bps']:+d} basis points on {first['decided_on']}, taking the repo rate "
                f"to {first['repo_rate']:.2f}%. This list has {hikes} hike(s) and {cuts} cut(s).")
    if "nifty_return_pct" in cols:
        full = table[table.year != table.year.max()] if len(table) > 1 else table
        beat = int((full.beat_inflation_by > 0).sum())
        return (f"In {beat} of {len(full)} full years since 2014, the Nifty 50 rose by more than that year's inflation. "
                f"In {int(first['year'])} so far it is at {first['nifty_return_pct']}%, while inflation has averaged "
                f"{first['avg_inflation']}%.")
    if "forecast_pct" in cols:
        return (f"The best model expects {first['forecast_pct']}% in {first['month']} and {last['forecast_pct']}% in "
                f"{last['month']}, most likely between {last['low_80']}% and {last['high_80']}%. Treat it as a rough guide.")
    if "avg_error_pts" in cols:
        return f"{first['model']} was the most accurate, off by {first['avg_error_pts']} points on average in testing."
    if "points_added" in cols and "division" in cols:
        return f"{first['division']} adds the most: {first['points_added']} points, with its prices up {first['inflation_pct']}%."
    if "points_added" in cols and "month" in cols:
        name = title.split(":")[0]
        return (f"{name} inflation was {last['inflation_pct']}% in {last['month']}, compared with "
                f"{first['inflation_pct']}% in {first['month']}.")
    if "item" in cols and "month" in cols:
        return (f"{first['item']} appeared in the monthly lists {len(table)} times in 2026: {first['inflation_pct']:+}% in "
                f"{first['month']} and {last['inflation_pct']:+}% in {last['month']}.")
    if "item" in cols and "side" in cols:
        lo = table.iloc[-1]
        return f"{first['item']} rose fastest ({first['inflation_pct']:+}%), while {lo['item']} fell most ({lo['inflation_pct']:+}%)."
    if "avg_inflation" in cols and "year" in cols and "avg_food" in cols:
        return " ".join(f"{int(r.year)} averaged {r.avg_inflation}% (highest month {r.highest_month}%)." for r in table.itertuples())
    if "avg_inflation" in cols and "months" in cols:
        hi = table.loc[table.avg_inflation.idxmax()]
        return f"The highest yearly average was {int(hi['year'])} at {hi['avg_inflation']}%."
    if title == "Inflation right now":
        return (f"In {first['month']}, retail inflation was {first['inflation_pct']}% and food inflation "
                f"{first['food_pct']}%. The repo rate is {first['repo_now']:.2f}%, set on {first['repo_since']}.")
    if title.startswith("Monthly inflation in"):
        v = pd.to_numeric(table.inflation_pct)
        hi = table.loc[v.idxmax()]
        return (f"Inflation averaged {v.mean():.2f}% over these {len(table)} months, highest in {hi['month']} at "
                f"{hi['inflation_pct']}%.")
    if title.startswith("Months when"):
        return f"{len(table)} months were above 6% since 2014. The most recent was {first['month']} at {first['inflation_pct']}%."
    if "inflation_pct" in cols and "month" in cols and len(table) == 1:
        extra = f", food {first['food_pct']}%" if "food_pct" in cols and pd.notna(first.get("food_pct")) else ""
        return f"Retail inflation in {first['month']} was {first['inflation_pct']}%{extra}."
    if title.startswith(("Highest", "Lowest")):
        return f"{title}: {first['month']} at {first[cols[1]]}%."
    if "gold_rise_pct" in cols:
        row = table[table.from_year == "2014"].iloc[0] if (table.from_year == "2014").any() else first
        return (f"From {row['from_year']}, gold rose {row['gold_rise_pct']}% while everyday prices rose "
                f"{row['prices_rise_pct']}%. ₹10,000 in gold became ₹{row['gold_rs']:,}.")
    if "headline" in cols and "food" in cols:
        return f"In {first['month']}, inflation was {first['headline']}% and food inflation {first['food']}%."
    return title + "."


ANSWER_SYSTEM = """You answer a question about India's prices using ONLY the query RESULT given.
Write 2-3 short sentences in plain English for a non-economist. Quote numbers exactly as they appear in
RESULT, with % where it is a percentage. If the result cannot answer the question, say so in one sentence.
Never give investment, buying or selling advice."""

FIX_SYSTEM = SQL_SYSTEM + "\nThe previous query failed. Fix it using the error message. Output only SQL."


def ask(question: str, db_path=DB_PATH) -> dict:
    """Answer a question. Returns dict(answer, sql, table, source, note, title)."""
    question = question.strip()[:300]
    if ADVICE.search(question):
        title, sql = rule_based_query(question)
        try:
            table = run_safe_sql(sql, db_path)
        except Exception:
            title, sql = DEFAULT_RULE
            table = run_safe_sql(sql, db_path)
        return {"answer": "I can't tell you whether to buy, sell or invest. That depends on your own money and goals, "
                          "and a registered adviser is the right person to ask. Here is what the data shows instead.",
                "sql": sql, "table": table, "source": "rule-based", "note": "Advice questions get data, not advice.",
                "title": title}
    note = None
    if gemini_available():
        sql = _gemini(f"Question: {question}", SQL_SYSTEM, 500)
        for attempt in range(2):
            if not sql:
                break
            sql = re.sub(r"^```(?:sql)?|```$", "", sql.strip(), flags=re.I | re.M).strip()
            try:
                table = run_safe_sql(sql, db_path)
            except Exception as e:  # one retry with the error message
                if attempt == 0 and "Only SELECT" not in str(e) and "blocked" not in str(e):
                    sql = _gemini(f"Question: {question}\nFailed query: {sql}\nError: {str(e)[:300]}", FIX_SYSTEM, 500)
                    continue
                note = f"Gemini's query could not run ({str(e)[:120]}); a built-in query answered instead."
                break
            if len(table):
                ans = _gemini(f"Question: {question}\nRESULT:\n{table.head(24).to_string(index=False)}", ANSWER_SYSTEM, 260)
                nums_ok = bool(ans) and _numbers_ok(ans, table.to_string() + " " + question)
                return {"answer": ans if nums_ok else _summarise("Answer", table), "sql": sql, "table": table,
                        "source": "gemini", "title": None,
                        "note": None if nums_ok else "Gemini's wording was replaced because it quoted a number not in the table."}
            note = "Gemini's query found no rows; a built-in query answered instead."
            break
        else:
            pass
        if note is None:
            note = LAST_ERROR["text"] or "Gemini did not respond; a built-in query answered instead."
    title, sql = rule_based_query(question)
    try:
        table = run_safe_sql(sql, db_path)
    except Exception:  # e.g. the global tables are not built yet
        title, sql = DEFAULT_RULE
        table = run_safe_sql(sql, db_path)
    return {"answer": _summarise(title, table), "sql": sql, "table": table, "source": "rule-based", "note": note,
            "title": title}


def gemini_status() -> tuple[str, str]:
    """('off' | 'ok' | 'error', message) after a tiny test call."""
    if not gemini_available():
        return "off", "No Gemini key set. Built-in answers are used."
    out = _gemini("Reply with the single word OK.", "You are a health check.", 5)
    if out:
        return "ok", "Gemini is connected."
    return "error", LAST_ERROR["text"] or "Gemini did not answer."
