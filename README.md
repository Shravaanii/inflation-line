# Inflation Line

**Prices don't just rise. They run.**

### ▶ Live app: [inflation-line.streamlit.app](https://inflation-line.streamlit.app/)

Inflation Line is an interactive data story about prices in India from January 2014 to November 2026, built on official CPI data from MoSPI, including the new CPI series (base 2024) that India started using in February 2026. You move along a red line of piggy banks: every stop is one chapter, and every chapter shows the numbers through something you can drag, hover or tap.

Medium article: [Prices don't just rise. They run.](https://medium.com/@shravanichavan308/prices-dont-just-rise-they-run-c03ceaad4cb1)

![Inflation Line: the ride and a turning-point story](assets/demo_preview.gif)

Full walkthrough (6 minutes): [assets/demo.mp4](assets/demo.mp4)

## The chapters

| # | Chapter | What it shows |
|---|---|---|
| – | Home | What the project is about. No numbers or charts yet. |
| 01 | The ride | Inflation from 2014 to Nov 2026 as one red line, with 11 turning points. Click any ticket for a newspaper-style story: what happened, why prices moved, key numbers, who gained, who lost, what the RBI did, and the year's other big headlines. |
| 02 | The basket | The new 2026 basket: 12 spending divisions sized by weight and coloured by inflation, how many points each adds to the headline number, and each month's five fastest-rising and five fastest-falling items. |
| 03 | The shocks | 2013–2024: every month a category moved far more than usual for that time of year. 2026: the biggest riser and faller each month (onion +118%, silver jewellery +160%). |
| 04 | The needle | A gauge with the RBI's 2–6% band, key counts since the MPC began, and a chart of the repo rate against inflation with every RBI decision and the real interest rate. |
| 05 | The reins | Yearly averages as a rearing arrow, plus the trading floor: the Nifty 50's return each year against that year's inflation. |
| 06 | Gold | ₹10,000 in a piggy bank vs ₹10,000 in gold, from any starting year. Gold vs everyday prices on one chart. |
| 07 | The world | India against major economies. Shown only when the OECD data file is added (see below). |
| 08 | Next stop | A 12-month forecast with an 80% range, and how each model did in testing. |
| 09 | Your inflation | Upload a bank or UPI statement (CSV). The expected columns and all categories are shown up front; you can map your own columns. Each payment is sorted into a category and you get your own inflation rate compared with India's, using the latest official prices. |
| 10 | Toolkit | **Did my raise beat inflation?** Type an old and a new monthly salary with their dates and get your raise after prices, plus the salary you'd need just to keep up. |
| 11 | Ask | Ask a question in plain English. The answer is printed as a receipt with the SQL query used. |
| 12 | Newsroom | The latest Indian inflation headlines (title, source, date, link), refreshed every 2 days by a GitHub Action. |

## What is under the hood

- **Pipeline (`run_pipeline.py`)**: loads MoSPI CPI data, runs 8 data-quality checks, builds indicators (headline, food, core, momentum, breadth), a Pressure Index, anomaly detection, statistical tests and forecasts, and writes everything into one **DuckDB** database. The app only reads from it.
- **Statistics (SciPy, Statsmodels)**: Mann-Whitney U test (inflation before 2020 vs from 2020), fuel and food pass-through regressions into core inflation, STL seasonal adjustment.
- **Forecasting**: naive baseline, SARIMA, Holt-Winters and gradient boosting tuned with **Optuna**. Every model is tested by rolling-origin backtesting over 24 months (each test only uses data available at that time). The tuning is repeated with 5 seeds to check the result is stable.
  - Trained on the official series through Nov 2026. Best model: SARIMA, average error 1.14 points, 40% better than the naive baseline. The test window (Dec 2024–Nov 2026) was unusually hard: inflation fell to a record low, then rose above 6%.
- **Personal inflation (scikit-learn)**: bank narrations are cleaned first (UPI ids, reference numbers and bank codes removed). Then about 500 rules for known Indian merchants and spending words sort what they can, and a classifier (TF-IDF on words and character pieces + logistic regression, trained on ~3,000 generated bank-style lines) sorts the rest. Unclear rows are marked "Uncategorised", and the user can fix any row.
  - On a separate test set of 86 realistic bank lines from shops that are in neither the rules nor the training data, the sorter got **85%** right and left 6% as unclear. (I looked at the first run's mistakes and removed six ambiguous rule words, such as "premium", so treat the figure as a little optimistic.) The classifier alone, on merchants held out from training, gets about 48%, which is why the rules matter.
- **Ask (Gemini, optional)**: the question becomes a SQL query (with worked examples in the prompt; if the query fails, Gemini gets one retry with the error). The query is checked to be a single read-only SELECT on known tables before it runs. Every number in the answer is checked against the query result. Without an API key, about 30 built-in question types answer in plain sentences (inflation now, any month or year, comparisons, food, the RBI, gold, the Nifty, onion and other items, each turning point's story, the forecast). It refuses investment advice and shows the data instead.
- **Front end**: Streamlit with custom HTML/SVG and plain JavaScript panels. Fonts: Inter and Noto Serif Display (SIL Open Font License, see `static/fonts/LICENSES.txt`).

## Run it on your computer

1. Install Python 3.11 or newer.
2. Open a terminal in this folder.
3. Create and activate a virtual environment:
   ```
   python -m venv .venv
   .venv\Scripts\activate          (Windows)
   source .venv/bin/activate       (Mac/Linux)
   ```
4. Install the libraries:
   ```
   pip install -r requirements.txt
   ```
5. Build the database (takes about 3–5 minutes, mostly Optuna tuning):
   ```
   python run_pipeline.py
   ```
6. Start the app:
   ```
   streamlit run streamlit_app.py
   ```
   It opens at http://localhost:8501.

7. Optional, run the tests: `pytest -q`

### Optional: turn on Gemini for the Ask chapter

Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and put your key in it. `secrets.toml` is in `.gitignore`, so it is never uploaded. Never paste the key into code or into a commit.

New keys from Google AI Studio start with `AQ.`. That is the current format and works with the `google-genai` library (version 3 or newer, already in `requirements.txt`). The app tries `gemini-flash-latest` and then a few other current Flash models. If the key is rejected, the Ask page shows the reason (for example "rejected the key (401)" or "free-tier limit reached (429)") and uses built-in answers.

### Optional: add the world chapter

1. Open this link in a browser. It downloads `fredgraph.csv`:
   `https://fred.stlouisfed.org/graph/fredgraph.csv?id=USACPIALLMINMEI,GBRCPIALLMINMEI,DEUCPIALLMINMEI,FRACPIALLMINMEI,ITACPIALLMINMEI,JPNCPIALLMINMEI,CANCPIALLMINMEI,KORCPIALLMINMEI,CHNCPIALLMINMEI,BRACPIALLMINMEI,ZAFCPIALLMINMEI,IDNCPIALLMINMEI,MEXCPIALLMINMEI,INDCPIALLMINMEI&cosd=2012-01-01`
2. Put the file in `data/global/`.
3. Run `python run_pipeline.py` again. "The world" appears in the piggy-bank line.

## Deploy (Streamlit Community Cloud)

1. Push this folder to a public GitHub repository. Include `outputs/inflation.duckdb`, since the cloud app reads it and does not run the pipeline.
2. Go to share.streamlit.io → **Create app** → pick the repository, branch `main`, main file `streamlit_app.py`.
3. Optional: in **Advanced settings → Secrets**, add `GEMINI_API_KEY = "..."`.
4. Click **Deploy**.

## The Newsroom (automatic headlines)

`scripts/fetch_news.py` collects headlines from Google News search results for Indian inflation topics and saves only the title, source, date and link to `data/news/news.json`. `.github/workflows/news.yml` runs it every 2 days and commits the file, and Streamlit Cloud redeploys automatically after each commit.

After you push the repo to GitHub, start it once by hand:
1. Open the repository on GitHub and click the **Actions** tab.
2. If GitHub asks, click **I understand my workflows, go ahead and enable them**.
3. Click **Newsroom headlines** on the left, then **Run workflow** → **Run workflow**.
4. Wait about 1 minute for a green tick. The headlines are now in the app.

Until it runs once, the Newsroom page says the press hasn't run yet.

## Data sources and notes

- **CPI, Jan 2013 – Jan 2024 (detailed)**: MoSPI CPI base 2012=100, combined, with all groups and subgroups.
- **CPI, Feb 2024 – Nov 2026 (official headline, food, divisions, top items)**: copied from MoSPI's monthly press releases and checked. For example, the 12 division indices, weighted, reproduce the published all-India index exactly. See `data/official/SOURCES.md`.
- **The CPI change of 2026**: India moved from base 2012 to base 2024 on 12 Feb 2026 (new basket and weights, 12 COICOP divisions). Charts show the official rate as published: base 2012 up to Dec 2025, base 2024 from Jan 2026. For anything that needs a price level (forecasts, the raise checker, gold in real terms), the two indices are joined in Jan 2025, so every 2026 rate matches the official one.
- **RBI repo rate**: every decision since 2014, from RBI policy statements (2025–26 decisions checked against news reports).
- **Nifty 50**: year-end closing values (NSE); 2026 uses the close on 11 Dec 2026. Price index only, without dividends.
- **Gold**: World Bank Commodity Price Data (Pink Sheet), via the `datasets/gold-prices` repository. **Rupee rate**: US Federal Reserve H.10, via `datasets/exchange-rates`. Gold is shown as the international price converted to rupees per 10 g. Prices at Indian jewellers are higher because of import duty, GST and making charges.
- **Event stories**: written for this project in plain language, from MoSPI and PIB releases, RBI statements and news coverage of each event.
- **Newsroom**: the first edition (4–15 Dec 2026) was collected by hand; later editions come from the GitHub Action.
- **World (optional)**: OECD consumer prices via FRED.
- April–May 2020 CPI values were partly estimated by MoSPI because of the lockdown.
- `tests/fixtures/fredgraph_synthetic.csv` is **synthetic** test data, used only by the tests.
- Uploaded statements are processed only in the user's session and are never saved.
- Nothing in this app is financial advice.

## Languages used

| Language | What it does here |
|---|---|
| **Python** | Data pipeline, statistics, forecasting, the transaction sorter and the Streamlit app |
| **SQL** | Every number in the app comes from a DuckDB query in `sql/`: chapter data (`sql/app`), the Ask page's built-in answers (`sql/ask`), the summary facts (`sql/facts`) and the database views (`sql/views.sql`) |
| **JavaScript** | The interactive charts (`src/iil/story_js/`) |
| **HTML** | Panel layouts (`src/iil/web/html/`) |
| **CSS** | The look of the site: piggy-bank navigation, paper style, receipt, cards (`src/iil/web/css/`) |
| YAML, TOML | The every-2-days news job (GitHub Actions) and Streamlit settings |

## Project structure

```
streamlit_app.py        the app: piggy-bank navigation and 13 pages
run_pipeline.py         builds outputs/inflation.duckdb
src/iil/
  ingest.py             loading and quality checks
  indicators.py         headline, core, momentum, breadth, Pressure Index, anomalies
  stats_tests.py        SciPy / Statsmodels tests
  forecast.py           models, backtest, Optuna tuning, stability check
  official.py           the 2024–2026 official figures and the joined index
  events.py             the turning-point stories
  gold.py               gold vs inflation
  personal.py           transaction classifier and personal inflation rate
  global_cpi.py         optional world comparison
  tools.py              Toolkit: raise vs inflation
  llm.py                Ask: Gemini text-to-SQL with checks, and built-in queries
  appdata.py            cached read-only queries for the app (SQL in sql/app)
  sqlfiles.py           loads the .sql files
  pages.py, story.py, theme.py   the pages and their illustrated panels
  story_js/             JavaScript for the interactive charts
  web/css, web/html     styles and panel layouts
sql/                    all SQL queries and views
scripts/fetch_news.py   Newsroom headline fetcher
.github/workflows/      the every-2-days news job
data/official/          official figures 2024–2026, repo rate, Nifty (with SOURCES.md)
tests/                  pytest tests
```

Built by Shravani Chavan · [GitHub](https://github.com/Shravaanii) · [LinkedIn](https://linkedin.com/in/shravani-chavan-)
