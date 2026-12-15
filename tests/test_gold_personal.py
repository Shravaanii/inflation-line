import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from iil import gold, personal  # noqa: E402


def test_gold_price_conversion():
    g = gold.load()
    row = g.iloc[-1]
    assert abs(row.inr_per_10g - row.usd_per_oz * row.inr_per_usd / 31.1035 * 10) < 1


def test_sample_transactions_sort_and_rate():
    tx = personal.categorise(personal.read_transactions(personal.sample_csv()))
    assert len(tx) > 100
    assert (tx.category == "Uncategorised").mean() < 0.1
    assert {"Rent", "Groceries"} <= set(tx.category)


def test_negative_amounts_are_spending():
    csv = b"date,description,amount\n2024-01-03,SWIGGY ORDER,-450\n2024-01-05,SALARY CREDIT,50000\n"
    tx = personal.read_transactions(csv)
    assert len(tx) == 1 and tx.amount.iloc[0] == 450


def test_raise_check_matches_cpi():
    import duckdb
    import pandas as pd
    from iil import tools
    db = Path(__file__).resolve().parents[1] / "outputs" / "inflation.duckdb"
    w = tools.index_table(duckdb.connect(str(db), read_only=True)
                          .execute("SELECT date, series_code, value FROM cpi WHERE sector='combined'").df())
    r = tools.raise_check(w, 30000, pd.Timestamp("2021-01-01"), 30000, pd.Timestamp("2024-01-01"))
    assert r["nominal"] == 0 and r["real"] < 0 and r["needed"] > 30000


def test_sorter_on_unseen_merchants_is_reported_honestly():
    q = personal.model_quality()
    assert q["unseen_test_rows"] >= 80
    assert q["unseen_test_accuracy"] > 0.75          # full sorter on shops it never saw
    assert 0 <= q["unseen_test_share_uncategorised"] < 0.15


def test_upi_narration_cleaning_and_rules():
    assert personal.rule_category(personal.clean("UPI/DR/412398765432/SWIGGY/YESB/swiggy@ybl")) == "Eating out"
    assert personal.rule_category(personal.clean("ACH D- HDFC BANK HOME LOAN EMI-88231")) == "Not a price"
    assert personal.rule_category(personal.clean("POS 4521XXXX DMART THANE")) == "Groceries"


def test_statement_with_header_lines_and_debit_column():
    raw = ("Account holder: TEST\nStatement period: Nov 2026\n\nDate,Narration,Withdrawal Amt,Deposit Amt\n"
           "05/11/2026,UPI/DR/1/SWIGGY/YESB,349.00,\n06/11/2026,SALARY CREDIT,,50000\n")
    tx = personal.read_transactions(raw)
    assert len(tx) == 1 and tx.amount.iloc[0] == 349 and tx.date.iloc[0].month == 11


def test_ask_refuses_advice_but_shows_data():
    from iil import llm
    r = llm.ask("Should I buy gold now?")
    assert "can't tell you whether to buy" in r["answer"] and len(r["table"]) > 0
