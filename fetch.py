#!/usr/bin/env python3
"""
Build a multi-source DAILY gold & silver price history into data/.

Merged series: data/silver_daily.csv, data/gold_daily.csv
(date,usd_per_oz,source). On overlapping dates the higher-priority source
wins (never silently mixed within one cell):

  silver: lbma_silver_fix (about.ag, 1968-01-02..2013-01-23)
        > perth_mint_spot (Perth Mint spot, 1975..2021-12-31)
        > currencyapi_spot (2024-03-02..now)
  gold:   perth_mint_spot > currencyapi_spot

Raw per-source files are committed into data/ for transparency.
Known gaps are flagged in README.md.

Usage: python3 fetch.py [--push]
"""
import csv
import datetime as dt
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

UA = ('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/124.0 Safari/537.36')
ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'

ABOUTAG_SILVER = 'https://about.ag/data/csv/DailySilverFix.htm'
PERTH = 'https://www.perthmint.com'
PERTH_BASE = PERTH + '/globalassets/assets/metal-prices---csvs/historical-metals-page/'
PERTH_FILES = [
    # (metal, output stem, URL)
    ('silver', 'perth_silver_historic',
     PERTH_BASE + 'csvs-archived-data-1968-2015/historic-silver-prices.csv'),
    ('gold', 'perth_gold_historic',
     PERTH_BASE + 'csvs-archived-data-1968-2015/historic-daily-gold-prices-1975-2015.csv'),
    ('silver', 'perth_silver_2016_2021',
     PERTH_BASE + 'csvs-archived-data-2016-2021/daily-silver-prices-01-01-2016-to-31-12-2021.csv'),
    ('gold', 'perth_gold_2016_2021',
     PERTH_BASE + 'csvs-archived-data-2016-2021/daily-gold-prices-01-01-2016-to-31-12-2021.csv'),
]
CURAPI = 'https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@{}/v1/currencies/{}.json'
CURAPI_START = dt.date(2024, 1, 1)


def http_get(url: str) -> bytes:
    req = Request(url, headers={'User-Agent': UA})
    with urlopen(req, timeout=180) as resp:
        return resp.read()


# ---------------------------------------------------------------- about.ag
def parse_aboutag(text: str) -> dict:
    out = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        d_s, price_s = line.split(',', 1)
        try:
            d = dt.datetime.strptime(d_s.strip(), '%m/%d/%Y').date()
            p = float(price_s.strip().lstrip('$').replace(',', ''))
        except ValueError:
            continue
        out[d.isoformat()] = f'{p:g}'
    return out


# ------------------------------------------------------------- Perth Mint
def iso_date(d_s: str):
    try:
        d_, m_, y_ = [int(x) for x in d_s.strip().strip('"').split('/')]
    except ValueError:
        return None
    if y_ <= 26:
        year = 2000 + y_
    elif y_ < 100:
        year = 1900 + y_
    else:
        year = y_          # 4-digit year (gold 2016-2021 file)
    try:
        return dt.date(year, m_, d_)
    except ValueError:
        return None


def parse_perth(path: Path) -> dict:
    """Header groups: cols 1-2 = USD High bid/ask, 3-4 = AUD, 5-6 = JPY,
    7-12 = Low copies, 13-18 = Average copies (Average group only from
    1991-06). Rows before 1991-06-21 are AUD-only -> skipped (no USD).
    Thousands separators ('1,058.35') must be stripped."""
    out = {}
    rows = list(csv.reader(path.open(encoding='utf-8-sig')))
    for r in rows[5:]:
        if len(r) < 5:
            continue
        d = iso_date(r[0])
        if d is None:
            continue
        def pair(col_a, col_b):
            try:
                a = float(r[col_a].replace(',', ''))
                b = float(r[col_b].replace(',', ''))
            except (ValueError, IndexError):
                return None
            return (a, b) if 0 < a and 0 < b else None
        bidask = pair(1, 2) or pair(13, 14)
        if bidask is None:
            continue
        bid, ask = bidask
        mid = round((bid + ask) / 2, 4)
        out[d.isoformat()] = (f'{bid:g}', f'{ask:g}', f'{mid:g}')
    return out


# ------------------------------------------------------------ currency-api
def fetch_one(metal: str, day: dt.date):
    for attempt in (1, 2):
        try:
            req = Request(CURAPI.format(day.isoformat(), metal),
                          headers={'User-Agent': 'daily-metal-history/1.0'})
            with urlopen(req, timeout=60) as resp:
                return metal, json.load(resp), day
        except HTTPError as e:
            if e.code == 404:
                return metal, None, day
            if attempt == 2:
                raise
        except Exception:
            if attempt == 2:
                raise
            time.sleep(1.0)
    raise RuntimeError('unreachable')


def fetch_currencyapi(metal: str, last: str | None) -> dict:
    today = dt.datetime.now(dt.timezone.utc).date()
    start = CURAPI_START if not last else max(CURAPI_START,
                                              dt.date.fromisoformat(last) + dt.timedelta(days=1))
    if start > today:
        return {}
    days = [start + dt.timedelta(days=n) for n in range((today - start).days + 1)]
    out = {}
    with ThreadPoolExecutor(8) as ex:
        futs = {ex.submit(fetch_one, metal, d): d for d in days}
        for f in as_completed(futs):
            _, js, day = f.result()
            val = (js or {}).get(metal, {}).get('usd')
            if val is not None:
                out[day.isoformat()] = f'{val:g}'
    try:
        req = Request(CURAPI.format('latest', metal), headers={'User-Agent': 'daily-metal-history/1.0'})
        with urlopen(req, timeout=60) as resp:
            js = json.load(resp)
        day, val = js.get('date'), (js.get(metal) or {}).get('usd')
        if day and val and (not out or day >= max(out)):
            out[day] = f'{val:g}'
    except Exception as e:
        print(f'warn: latest fetch failed: {e}')
    return out


# ------------------------------------------------------------------- io
def load_simple(path: Path) -> dict:
    series = {}
    if path.exists():
        for line in path.read_text().splitlines()[1:]:
            parts = line.split(',', 1)
            if len(parts) == 2 and parts[0]:
                series[parts[0]] = parts[1]
    return series


def write_simple(path: Path, series: dict, header: str) -> None:
    with path.open('w', newline='') as fh:
        fh.write(header + '\n')
        for d in sorted(series):
            fh.write(f'{d},{series[d]}\n')


def write_ba(path: Path, series: dict) -> None:
    with path.open('w', newline='') as fh:
        fh.write('date,usd_bid,usd_ask,usd_mid\n')
        for d in sorted(series):
            bid, ask, mid = series[d]
            fh.write(f'{d},{bid},{ask},{mid}\n')


def merge_series(named: list) -> dict:
    out = {}
    for src, series in named:
        for d, v in sorted(series.items()):
            if v and d not in out:
                out[d] = (v, src)
    return out


def write_merged(path: Path, merged: dict) -> None:
    with path.open('w', newline='') as fh:
        fh.write('date,usd_per_oz,source\n')
        for d in sorted(merged):
            v, src = merged[d]
            fh.write(f'{d},{v},{src}\n')


def commit(msg: str) -> None:
    subprocess.run(['git', 'add', 'data'], cwd=ROOT, check=False)
    status = subprocess.run(['git', 'status', '--porcelain', 'data'], cwd=ROOT,
                            capture_output=True, text=True)
    dirty = bool(status.stdout.strip())
    if dirty:
        subprocess.run(['git', 'commit', '-m', msg], cwd=ROOT, check=False)
        print(f'git: committed "{msg}"')
    else:
        print('git: no data changes')
    if dirty and '--push' in sys.argv:
        subprocess.run(['git', 'push'], cwd=ROOT, check=False)


def main() -> None:
    # 1) about.ag London Silver Fix (1968..2013)
    try:
        text = http_get(ABOUTAG_SILVER).decode('utf-8', errors='replace')
        fix = parse_aboutag(text)
        print(f'about.ag london silver fix: {len(fix)} rows, {min(fix)}..{max(fix)}'
              if fix else 'about.ag: EMPTY')
        write_simple(DATA / 'lbma_silver_fix.csv', fix, 'date,usd_per_oz')
    except Exception as e:
        fix = {}
        print(f'warn: about.ag failed: {e}')

    # 2) Perth Mint spot (4 files)
    perth = {'silver': {}, 'gold': {}}
    for metal, stem, url in PERTH_FILES:
        try:
            raw = http_get(url)
            tmp = DATA / f'_{stem}.download'
            tmp.write_bytes(raw)
            series = parse_perth(tmp)
            print(f'perth {stem}: {len(series)} rows, {min(series)}..{max(series)}'
                  if series else f'perth {stem}: EMPTY')
            write_ba(DATA / f'{stem}.csv', series)
            tmp.unlink()
            for d, v in series.items():          # union per metal, later file wins on overlap
                perth[metal][d] = v
        except Exception as e:
            print(f'warn: perth {stem} failed: {e}')

    # 3) currency-api snapshots (2024-03-02..now)
    curapi = {}
    for metal_name, metal_key in (('silver', 'xag'), ('gold', 'xau')):
        prev = load_simple(DATA / f'currencyapi_{metal_name}.csv')
        got = fetch_currencyapi(metal_key, max(prev) if prev else None)
        series = {**prev, **got}
        write_simple(DATA / f'currencyapi_{metal_name}.csv', series, 'date,usd_per_oz')
        print(f'currency-api {metal_name}: {len(series)} rows, {min(series)}..{max(series)}'
              if series else f'currency-api {metal_name}: EMPTY')
        curapi[metal_name] = series

    # 4) merged (Perth rows carry the midpoint)
    perth_mid = {m: {d: v[2] for d, v in perth[m].items()} for m in perth}
    silver_named = [('lbma_silver_fix', fix), ('perth_mint_spot', perth_mid['silver']),
                    ('currencyapi_spot', curapi['silver'])]
    gold_named = [('perth_mint_spot', perth_mid['gold']), ('currencyapi_spot', curapi['gold'])]
    for path, named in ((DATA / 'silver_daily.csv', silver_named),
                        (DATA / 'gold_daily.csv', gold_named)):
        merged = merge_series(named)
        if not merged:
            continue
        write_merged(path, merged)
        print(f'{path.name}: {len(merged)} rows, {min(merged)}..{max(merged)}')

    commit(f'data: update {dt.datetime.now(dt.timezone.utc):%Y-%m-%d}')


if __name__ == '__main__':
    main()
