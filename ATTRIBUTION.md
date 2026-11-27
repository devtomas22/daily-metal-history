# ATTRIBUTION

Every row carries its source in `silver_daily.csv` / `gold_daily.csv`.
Retrieved 2026-11-27.

## 1. London Silver Fix — `lbma_silver_fix.csv` (`lbma_silver_fix`)

- Coverage: 1968-01-02 → 2013-01-23 (11,383 rows)
- Fetcher URL: https://about.ag/data/csv/DailySilverFix.htm
- Attribution: "London Silver Fix data reproduced from about.ag (www.about.ag)";
  underlying data © London Silver Market plc / LBMA, reproduced there "by kind
  permission" — **no explicit redistribution license from upstream**. Use for
  reference; commercial redistribution requires the data owner's permission.

## 2. Perth Mint Spot — `perth_silver_historic.csv`, `perth_gold_historic.csv`,
##    `perth_silver_2016_2021.csv`, `perth_gold_2016_2021.csv` (`perth_mint_spot`)

- Coverage: 1991-06-21 → 2021-12-31 (rows in the upstream files exist from
  1968, but before 1991-06-21 they carry AUD quotes only — no USD column —
  so only the 1991-06-21 onward rows are used)
- Fetcher URLs (The Perth Mint "Historical metal prices" page):
  https://www.perthmint.com/globalassets/assets/metal-prices---csvs/historical-metals-page/csvs-archived-data-1968-2015/historic-silver-prices.csv
  https://www.perthmint.com/globalassets/assets/metal-prices---csvs/historical-metals-page/csvs-archived-data-1968-2015/historic-daily-gold-prices-1975-2015.csv
  (page: https://www.perthmint.com/invest/information-for-investors/metal-prices/historical-metal-prices/)
- Definition: USD High Bid & Ask (fallback: USD Average pair); merged files
  carry the midpoint `(bid+ask)/2`. Thousands separators stripped on parse.
- Attribution: "Data: The Perth Mint. Perth Mint Spot prices". No redistribution
  license stated upstream — reference use only.

## 3. @fawazahmed0/currency-api — `currencyapi_silver.csv`, `currencyapi_gold.csv` (`currencyapi_spot`)

- Coverage: 2024-03-02 → present (daily snapshots)
- Fetcher URL: https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@<date|latest>/v1/currencies/xag.json (xau.json)
- Attribution: "Data: fawazahmed0/currency-api (github.com/fawazahmed0/currency-api) via jsDelivr".
- License status: **none declared upstream** (GitHub repo license null, npm
  license null) — treat as unlicensed; do not commercialize.

## 4. Cross-checks used at creation

- World Bank Commodity Markets Pink Sheet monthly (CC BY 4.0):
  silver 2026-10 = 57.0, gold 2026-10 = 4105 (USD/troy oz)
- USGS Data Series 140 annual unit values (public domain):
  silver 2021 ≈ 25.22 USD/oz (nominal $/t / 32150.746575)
- Sanity checks at stitch date: silver 2 Jan 1975 fix ≈ 3.18–3.74 USD
  (Perth bid/ask); gold 2 Jan 1975 Perth ≈ 130.98–132.30 USD (dealer quote,
  below the LBMA PM fix of ~175 — Perth quotes kept as-is, no correction).

## What this repo does NOT grant

- No overall license over the merged data; upstream owners retain their rights.
- Code in this repository (`fetch.py`) is MIT-licensed.
