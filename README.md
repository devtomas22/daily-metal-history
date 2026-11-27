# daily-metal-history

Multi-source DAILY gold & silver price history (USD/troy oz), stitched from
four independent sources. This is a mixed-provenance research dataset: every
row carries its source (`source` column), raw per-source files are committed,
full rights status below — **no redistribution license is granted by this
repo**; per-source terms are linked in [ATTRIBUTION.md](ATTRIBUTION.md).

## Merged files

- `data/silver_daily.csv` — date,usd_per_oz,source — 1968-01-02 → present
- `data/gold_daily.csv`  — date,usd_per_oz,source —  1975-01-02 → present

Source precedence (a date keeps its higher-priority source; no per-cell mixing):

| source | metal | coverage | quality |
|---|---|---|---|
| `lbma_silver_fix` | silver | 1968-01-02 → 2013-01-23 | London Silver Fix (official daily fix) |
| `perth_mint_spot` | silver, gold | 1991-06-21 → 2021-12-31 | Perth Mint spot: mid of USD High bid/ask (pre-1991 rows are AUD-only upstream, not used) |
| `currencyapi_spot` | silver, gold | 2024-03-02 → now | global daily XAU/XAG snapshot |

## Known gaps

- silver & gold: **2022-01-01 → 2024-03-01** — no keyless daily source found
  (LBMA portal login-gated; Nasdaq Data Link paid/retired; Stooq/IMF/FRED
  unreachable from build host). Flagged, not interpolated.
- gold before 1991-06-21: no keyless USD daily source (Perth Mint quotes are
  AUD-only before 1991; USGS annual since 1900 and World Bank monthly since
  1960 live in separate repos).
- silver micro-gaps inherent to the fix feed: 1971-08-13→1971-08-23 and
  1973-03-01→1973-03-12 (Nixon-shock era, missing in the upstream file).
- Perth Mint quotes are dealer spot (bid/ask), not the LBMA fix.

## Per-source raw files (committed)

- `lbma_silver_fix.csv` — from about.ag
- `perth_silver_historic.csv`, `perth_gold_historic.csv`,
  `perth_silver_2016_2021.csv`, `perth_gold_2016_2021.csv` — date,usd_bid,usd_ask,usd_mid
- `currencyapi_silver.csv`, `currencyapi_gold.csv`

## Update

    python3 fetch.py [--push]

Downloads all sources fresh (currency-api only fetches missing dates), rewrites
the CSVs and commits `data/`. Weekly via GitHub Action
(`.github/workflows/fetch.yml`).

## Related local-only repos (same license rule)

- worldbank-metal-prices (CC BY 4.0, monthly 1960→) — published
- usgs-metal-prices (public domain, annual 1900→) — published
- currency-api-metal-spot (upstream unlicensed) — local only
