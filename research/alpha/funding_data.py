"""Public funding-rate and price history for the F1 reopening candidate. Research only.

Object (docs/V2_REOPENING_BRIEF_2026-11-18.md): crypto perpetual funding carry - long spot,
short perp, collect the funding the venue pays the short side. This module pulls the DATA only.
It computes no strategy return, so the feasibility check cannot contaminate the later test.

Sources, all public and unauthenticated:
  Binance  /fapi/v1/fundingRate      funding history, 8h intervals, paged
  Binance  /fapi/v1/klines           perp daily closes
  Binance  /api/v3/klines            spot daily closes
  Bybit    /v5/market/funding/history  independent cross-check on the same premium

Cache: research/alpha/cache/funding/*.csv (gitignored). Delete the directory to refetch.

Run:  .\\venv\\Scripts\\python.exe research\\alpha\\funding_data.py
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache", "funding")
BINANCE_FAPI = "https://fapi.binance.com"
BINANCE_SPOT = "https://api.binance.com"
BYBIT = "https://api.bybit.com"
UA = {"User-Agent": "Mozilla/5.0 (V2 research; contact: local)"}
SYMBOLS = ("BTCUSDT", "ETHUSDT")


def _get(url: str, params: dict | None = None, retries: int = 5) -> list | dict:
    if params:
        url = url + "?" + "&".join(f"{k}={v}" for k, v in params.items())
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (418, 429) and attempt < retries - 1:
                time.sleep(2.0 ** attempt)
                continue
            raise
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(1.0 + attempt)
    raise RuntimeError("unreachable")


def _write(df: pd.DataFrame, name: str) -> str:
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    df.to_csv(path, index=False)
    return path


def _read(name: str) -> pd.DataFrame | None:
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        return None
    df = pd.read_csv(path)
    if len(df) == 0:
        return None
    for col in ("time_utc", "date"):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], utc=True, format="ISO8601")
    return df


def fetch_binance_funding(symbol: str, start: str = "2019-01-01") -> pd.DataFrame:
    """Every funding interval for `symbol`, paged at 1000 records. Cached."""
    name = f"binance_funding_{symbol}.csv"
    cached = _read(name)
    if cached is not None:
        return cached
    start_ms = int(pd.Timestamp(start, tz="UTC").timestamp() * 1000)
    rows, cursor = [], start_ms
    while True:
        batch = _get(f"{BINANCE_FAPI}/fapi/v1/fundingRate",
                     {"symbol": symbol, "startTime": cursor, "limit": 1000})
        if not batch:
            break
        rows.extend(batch)
        if len(batch) < 1000:
            break
        cursor = int(batch[-1]["fundingTime"]) + 1
        time.sleep(0.3)
    df = pd.DataFrame({
        "time_utc": pd.to_datetime([int(r["fundingTime"]) for r in rows], unit="ms", utc=True),
        "rate": [float(r["fundingRate"]) for r in rows],
    }).drop_duplicates("time_utc").sort_values("time_utc").reset_index(drop=True)
    _write(df, name)
    return df


def fetch_klines(market: str, symbol: str, interval: str = "1d") -> pd.DataFrame:
    """Daily closes from the spot or perp market. Cached."""
    if market not in ("spot", "perp"):
        raise ValueError(market)
    name = f"binance_{market}_{symbol}_{interval}.csv"
    cached = _read(name)
    if cached is not None:
        return cached
    path = "/api/v3/klines" if market == "spot" else "/fapi/v1/klines"
    base = BINANCE_SPOT if market == "spot" else BINANCE_FAPI
    step = int(pd.Timedelta(interval).total_seconds() * 1000)
    cursor, rows = int(pd.Timestamp("2017-01-01", tz="UTC").timestamp() * 1000), []
    while True:
        batch = _get(f"{base}{path}",
                     {"symbol": symbol, "interval": interval, "startTime": cursor, "limit": 1000})
        if not batch:
            break
        rows.extend(batch)
        if len(batch) < 1000:
            break
        cursor = int(batch[-1][0]) + step
        time.sleep(0.2)
    df = pd.DataFrame({
        "date": pd.to_datetime([int(r[0]) for r in rows], unit="ms", utc=True).normalize(),
        "close": [float(r[4]) for r in rows],
        "volume": [float(r[5]) for r in rows],
    }).drop_duplicates("date").sort_values("date").reset_index(drop=True)
    _write(df, name)
    return df


def fetch_bybit_funding(symbol: str, start: str = "2021-01-01") -> pd.DataFrame:
    """Independent venue for the same premium: used only as a cross-venue sanity check.

    Bybit rejects `startTime` without `endTime` (retCode 10001), so page in explicit windows of
    200 intervals (200 x 8h = 400h). The list comes back newest-first; sort after dedupe.
    """
    name = f"bybit_funding_{symbol}.csv"
    cached = _read(name)
    if cached is not None:
        return cached
    start_ms = int(pd.Timestamp(start, tz="UTC").timestamp() * 1000)
    now_ms = int(pd.Timestamp.now(tz="UTC").timestamp() * 1000)
    window = 200 * 8 * 3600 * 1000
    rows, cursor = [], start_ms
    while cursor < now_ms:
        end = min(cursor + window, now_ms)
        payload = _get(f"{BYBIT}/v5/market/funding/history",
                       {"category": "linear", "symbol": symbol,
                        "startTime": cursor, "endTime": end, "limit": 200})
        batch = (payload.get("result") or {}).get("list") or []
        rows.extend(batch)
        cursor = end + 1
        time.sleep(0.25)
    df = pd.DataFrame({
        "time_utc": pd.to_datetime([int(r["fundingRateTimestamp"]) for r in rows],
                                   unit="ms", utc=True),
        "rate": [float(r["fundingRate"]) for r in rows],
    }).drop_duplicates("time_utc").sort_values("time_utc").reset_index(drop=True)
    _write(df, name)
    return df


def load(symbol: str) -> dict:
    return {
        "funding": fetch_binance_funding(symbol),
        "spot": fetch_klines("spot", symbol),
        "perp": fetch_klines("perp", symbol),
        "bybit": fetch_bybit_funding(symbol),
    }


if __name__ == "__main__":
    for s in SYMBOLS:
        d = load(s)
        print(f"{s}: funding {len(d['funding']):>5} rows "
              f"{d['funding'].time_utc.min():%Y-%m-%d} -> {d['funding'].time_utc.max():%Y-%m-%d} | "
              f"spot {len(d['spot'])} | perp {len(d['perp'])} | bybit {len(d['bybit'])}")
