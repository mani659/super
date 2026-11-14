"""Free market data for V2 alpha research.

Two panels, both cached to CSV under research/alpha/cache/:

  DAILY   ~25 years of daily closes for a cross-asset panel (indices, FX,
          metals, energy, bonds, crypto). Source: Yahoo chart API.
  4H      crypto klines, 2017->now. Source: Binance public API.

Why this exists: the terminal cache only holds 2026 YTD, which gives ~150
independent 4-day observations per symbol. No statistic can separate an edge
from noise at that size. These panels give 5,000-6,000 daily observations per
asset and ~19,000 4h bars per crypto pair, which is enough to say "no" as
well as "yes".

Read-only network use. Nothing here touches MT5 or the account.
"""
import csv
import io
import json
import os
import time
import urllib.parse
import urllib.request

import pandas as pd

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")
os.makedirs(CACHE, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

# Asset class drives the cost assumption used by the backtests (bps per side).
UNIVERSE = {
    "^GSPC": "index", "^NDX": "index", "^GDAXI": "index", "^FTSE": "index",
    "^N225": "index",
    "EURUSD=X": "fx", "GBPUSD=X": "fx", "USDJPY=X": "fx", "AUDUSD=X": "fx",
    "USDCAD=X": "fx", "USDCHF=X": "fx",
    "GC=F": "metal", "SI=F": "metal", "HG=F": "metal",
    "CL=F": "energy", "NG=F": "energy",
    "TLT": "bond", "IEF": "bond", "HYG": "bond",
    "BTC-USD": "crypto", "ETH-USD": "crypto",
    "DX-Y.NYB": "fx",
}

# Conservative per-side cost in basis points (round trip = 2x).
COST_BPS = {"index": 2.0, "fx": 1.5, "metal": 4.0, "energy": 6.0,
            "bond": 3.0, "crypto": 10.0}

CRYPTO = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT",
          "DOGEUSDT", "LTCUSDT", "LINKUSDT", "AVAXUSDT", "BNBUSDT"]


def _get(url, tries=3, pause=2.0):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except Exception as e:                                    # noqa: BLE001
            last = e
            time.sleep(pause * (i + 1))
    raise RuntimeError(f"fetch failed: {url}: {last}")


def daily(symbol, rng="25y"):
    """Daily OHLCV for one Yahoo symbol. Cached."""
    safe = symbol.replace("^", "IDX_").replace("=", "_").replace(".", "_")
    cp = os.path.join(CACHE, f"d_{safe}.csv")
    if os.path.exists(cp):
        return pd.read_csv(cp, index_col=0, parse_dates=True)
    q = urllib.parse.urlencode({"range": rng, "interval": "1d",
                                "includeAdjustedClose": "true"})
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?{q}"
    js = json.loads(_get(url))
    res = js["chart"]["result"][0]
    ts = res.get("timestamp")
    if not ts:
        raise RuntimeError(f"no data for {symbol}")
    q0 = res["indicators"]["quote"][0]
    df = pd.DataFrame({
        "open": q0["open"], "high": q0["high"], "low": q0["low"],
        "close": q0["close"], "volume": q0.get("volume"),
    }, index=pd.to_datetime(ts, unit="s", utc=True).tz_convert(None).normalize())
    df = df[~df.index.duplicated(keep="last")].sort_index().dropna(subset=["close"])
    df.to_csv(cp)
    return df


def daily_panel():
    """Close-price panel across the whole universe (columns = Yahoo symbols)."""
    cp = os.path.join(CACHE, "panel_daily_close.csv")
    if os.path.exists(cp):
        return pd.read_csv(cp, index_col=0, parse_dates=True)
    cols = {}
    for sym in UNIVERSE:
        try:
            d = daily(sym)
            cols[sym] = d["close"]
            print(f"  daily {sym:<12} {len(d):>6} bars  "
                  f"{d.index.min().date()} -> {d.index.max().date()}")
        except Exception as e:                                    # noqa: BLE001
            print(f"  daily {sym:<12} SKIP ({type(e).__name__})")
    panel = pd.DataFrame(cols).sort_index()
    panel = panel.loc[panel.index >= "2000-01-01"]
    panel.to_csv(cp)
    return panel


def klines(symbol, interval="4h", start="2017-01-01"):
    """Binance klines, paginated. Cached."""
    cp = os.path.join(CACHE, f"k_{symbol}_{interval}.csv")
    if os.path.exists(cp):
        return pd.read_csv(cp, index_col=0, parse_dates=True)
    rows = []
    t0 = int(pd.Timestamp(start, tz="UTC").timestamp() * 1000)
    while True:
        url = ("https://data-api.binance.vision/api/v3/klines?"
               + urllib.parse.urlencode({"symbol": symbol, "interval": interval,
                                         "startTime": t0, "limit": 1000}))
        batch = json.loads(_get(url))
        if not batch:
            break
        rows.extend(batch)
        t0 = batch[-1][0] + 1
        if len(batch) < 1000:
            break
        time.sleep(0.12)
    if not rows:
        raise RuntimeError(f"no klines for {symbol}")
    df = pd.DataFrame(rows, columns=[
        "open_time", "open", "high", "low", "close", "volume", "close_time",
        "qav", "trades", "tbb", "tbq", "ignore"])
    df["time"] = pd.to_datetime(df["open_time"], unit="ms", utc=True).dt.tz_convert(None)
    df = df.set_index("time")[["open", "high", "low", "close", "volume"]].astype(float)
    df = df[~df.index.duplicated(keep="last")].sort_index()
    df.to_csv(cp)
    return df


def crypto_panel(interval="4h"):
    cp = os.path.join(CACHE, f"panel_crypto_{interval}_close.csv")
    if os.path.exists(cp):
        return pd.read_csv(cp, index_col=0, parse_dates=True)
    cols = {}
    for sym in CRYPTO:
        try:
            d = klines(sym, interval)
            cols[sym] = d["close"]
            print(f"  {interval} {sym:<10} {len(d):>6} bars  "
                  f"{d.index.min().date()} -> {d.index.max().date()}")
        except Exception as e:                                    # noqa: BLE001
            print(f"  {interval} {sym:<10} SKIP ({type(e).__name__})")
    panel = pd.DataFrame(cols).sort_index()
    panel.to_csv(cp)
    return panel


if __name__ == "__main__":
    print("daily cross-asset panel:")
    d = daily_panel()
    print(f"\ndaily panel: {d.shape[0]} rows x {d.shape[1]} assets, "
          f"{d.index.min().date()} -> {d.index.max().date()}")
    print("\ncrypto 4h panel:")
    c = crypto_panel("4h")
    print(f"\ncrypto 4h panel: {c.shape[0]} rows x {c.shape[1]} pairs, "
          f"{c.index.min()} -> {c.index.max()}")
