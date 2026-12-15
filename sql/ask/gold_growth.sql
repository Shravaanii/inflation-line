-- What Rs 10,000 in gold and in a piggy bank became, from each starting year
SELECT strftime(start, '%Y')               AS from_year,
       round(gold_rise_pct, 1)              AS gold_rise_pct,
       round(price_rise_pct, 1)             AS prices_rise_pct,
       CAST(round(gold_value) AS INT)       AS gold_rs,
       CAST(round(cash_real) AS INT)        AS piggy_bank_rs
FROM gold_growth
ORDER BY start
