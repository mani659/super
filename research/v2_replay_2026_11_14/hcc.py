"""Loader for MT5 .hcc M1 history (server-time epochs), cached to parquet."""
import os
import struct
import numpy as np
import pandas as pd

HIST = os.path.expandvars(
    r"%APPDATA%\MetaQuotes\Terminal\3FFE8733C4AC4E6473BD77FDEB27A90A"
    r"\bases\Exness-MT5Trial15\history"
)
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hcc_cache")
REC = struct.Struct("<q4dqiq")
os.makedirs(CACHE, exist_ok=True)


def _sections(path):
    b = open(path, "rb").read()
    n = len(b)
    cands = set()
    for phase in range(8):
        v = np.frombuffer(b, dtype="<i8", count=(n - phase) // 8, offset=phase)
        m = (v >= 1_600_000_000) & (v <= 2_000_000_000)
        cands.update((np.flatnonzero(m) * 8 + phase).tolist())
    good = set()
    for o in cands:
        if o + 60 > n:
            continue
        t, op, hi, lo, cl, tv, sp, rv = REC.unpack_from(b, o)
        if not (1e-6 < op < 1e7 and 1e-6 < hi < 1e7 and 1e-6 < lo < 1e7 and 1e-6 < cl < 1e7):
            continue
        if lo - 1e-9 > min(op, cl) or hi + 1e-9 < max(op, cl):
            continue
        good.add(o)
    starts = sorted(o for o in good if (o - 60) not in good)
    rows = []
    for s in starts:
        x = s
        while x in good:
            rows.append(REC.unpack_from(b, x))
            x += 60
    return rows


def load(symbol, year=2026):
    """M1 bars, server-time naive, deduped (last copy wins), sorted."""
    cp = os.path.join(CACHE, f"{symbol}_{year}.pkl")
    if os.path.exists(cp):
        return pd.read_pickle(cp)
    path = os.path.join(HIST, symbol, f"{year}.hcc")
    if not os.path.exists(path):
        return None
    rows = _sections(path)
    df = pd.DataFrame(rows, columns=["t", "open", "high", "low", "close", "tv", "spread", "rv"])
    df["time"] = pd.to_datetime(df["t"], unit="s")
    df = (df.drop_duplicates(subset="time", keep="last")
            .sort_values("time")
            .set_index("time")[["open", "high", "low", "close", "tv"]])
    df.to_pickle(cp)
    return df


def to_h4(m1):
    g = m1.resample("4h", label="left", closed="left")
    h4 = pd.DataFrame({
        "open": g["open"].first(),
        "high": g["high"].max(),
        "low": g["low"].min(),
        "close": g["close"].last(),
        "tv": g["tv"].sum(),
    })
    return h4.dropna()


if __name__ == "__main__":
    print(f"{'symbol':>9} {'m1_bars':>8} {'first':>17} {'last':>17} {'nov2_13':>8}")
    for s in ("EURUSDm", "GBPUSDm", "USDJPYm", "EURGBPm", "AUDNZDm", "ETHUSDm",
              "XAUUSDm", "XAGUSDm", "USOILm", "BTCUSDm"):
        m1 = load(s)
        if m1 is None:
            print(f"{s:>9}  missing")
            continue
        nov = m1.loc["2026-11-02":"2026-11-13 23:59"]
        print(f"{s:>9} {len(m1):>8} {str(m1.index.min()):>17} {str(m1.index.max()):>17} {len(nov):>8}")
