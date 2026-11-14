"""V2 entry research, 14 Nov 2026 — pre-registered signal screen.

Question: the retired CAB H4-inversion entry grossed +0.011R and netted
-0.016R. Is there ANY entry rule on these symbols with a positive, stable
expectancy, or is the book's zero edge a property of the data at this
frequency?

Method (fixed BEFORE looking at results):
  * Bars: H4 built from the terminal's own M1 history (hcc.py), 2026-01-01
    to 2026-11-13.
  * Signal quality is measured directly, with no exit engineering: for a
    signal with direction d at bar t, the outcome is
        r = d * (close[t+H] - close[t]) / ATR14[t]
    i.e. forward return in R units. Exits are the next question, not this
    one — the replay already showed exit tuning cannot create edge.
  * Split: IS = Jan 1 .. Aug 31, OOS = Sep 1 .. Nov 13. A rule is only
    interesting if the sign and rough size survive OOS.
  * Uncertainty: weekly-block bootstrap (resample whole weeks, 600 draws),
    plus a naive t on a non-overlapping subsample (every H-th bar) so that
    overlapping horizon windows are not counted as independent evidence.
  * Tail check: mean after removing the best 5% of the signal's outcomes.
  * Baseline: the unconditional mean forward return is printed next to each
    rule. A long-only filter that "works" in a rising market is not an edge.

Six hypotheses, all economically motivated, none tuned on this data:
  P1 momentum      EMA20-EMA50 sign on H4, hold 24 bars
  P2 reversal      3-bar move > 2*ATR, fade it, hold 6 bars
  P3 breakout      close beyond Donchian-20, hold 12 bars
  P4 session       unconditional forward 12-bar return by H4 slot
  P5 volatility    P1 inside ATR-percentile terciles
  P6 cross-section rank the book by 20-bar return, long top / short bottom
"""
import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hcc import load, to_h4  # noqa: E402

SYMS = ["EURUSDm", "GBPUSDm", "USDJPYm", "ETHUSDm"]
ATR_LEN = 14
IS_END = "2026-08-31 23:59"
OOS_START = "2026-09-01"
RNG = np.random.default_rng(20261114)


def prep(sym):
    m1 = load(sym)
    h4 = to_h4(m1)
    tr = pd.concat([
        h4["high"] - h4["low"],
        (h4["high"] - h4["close"].shift()).abs(),
        (h4["low"] - h4["close"].shift()).abs(),
    ], axis=1).max(axis=1)
    h4["atr"] = tr.rolling(ATR_LEN).mean()
    h4["ema20"] = h4["close"].ewm(span=20, adjust=False).mean()
    h4["ema50"] = h4["close"].ewm(span=50, adjust=False).mean()
    h4["don_hi"] = h4["high"].rolling(20).max().shift(1)
    h4["don_lo"] = h4["low"].rolling(20).min().shift(1)
    h4["atr_pct"] = h4["atr"].rolling(240).rank(pct=True)
    h4["week"] = h4.index.to_period("W")
    return h4.dropna(subset=["atr"])


def fwd(h4, h):
    return (h4["close"].shift(-h) - h4["close"]) / h4["atr"]


def stats(r, weeks, horizon, label="", split="ALL"):
    r = r.dropna()
    if len(r) < 30:
        return None
    n = len(r)
    mean = r.mean()
    sd = r.std(ddof=1)
    t_naive = mean / (sd / np.sqrt(n)) if sd > 0 else 0.0

    # independent subsample: every `horizon`-th observation
    idx = np.arange(0, n, max(1, horizon))
    sub = r.iloc[idx]
    t_ind = sub.mean() / (sub.std(ddof=1) / np.sqrt(len(sub))) if len(sub) > 3 and sub.std(ddof=1) > 0 else 0.0

    # weekly-block bootstrap
    w = weeks.loc[r.index].astype(str).values
    uniq = np.unique(w)
    buckets = {k: r.values[w == k] for k in uniq}
    means = np.empty(600)
    for b in range(600):
        pick = RNG.choice(uniq, size=len(uniq), replace=True)
        means[b] = np.concatenate([buckets[k] for k in pick]).mean()
    lo, hi = np.percentile(means, [2.5, 97.5])

    k = max(1, int(n * 0.05))
    tail = r.sort_values().iloc[:-k].mean() if n > 20 else np.nan
    print(f"{label:<26} {split:<4} {n:>5} {mean:>+7.3f} [{lo:>+6.3f},{hi:>+6.3f}] "
          f"t={t_naive:>+5.1f} t_ind={t_ind:>+5.1f} "
          f"WR={(r > 0).mean() * 100:>4.1f}% drop5={tail:>+7.3f}")
    return dict(n=n, mean=mean, lo=lo, hi=hi, t=t_naive, t_ind=t_ind,
                wr=(r > 0).mean(), tail=tail)


def both(r_full, weeks, horizon, label):
    """Report IS and OOS separately."""
    is_mask = r_full.index <= pd.Timestamp(IS_END)
    out = {}
    for split, mask in (("IS", is_mask), ("OOS", ~is_mask)):
        out[split] = stats(r_full[mask], weeks, horizon, label, split)
    return out


def sig_momentum(h4):
    return np.sign(h4["ema20"] - h4["ema50"]).rename("sig")


def sig_reversal(h4):
    move = (h4["close"] - h4["close"].shift(3)) / h4["atr"]
    s = pd.Series(np.where(move.abs() > 2.0, -np.sign(move), 0.0), index=h4.index)
    return s.rename("sig")


def sig_breakout(h4, compression=False):
    up = h4["close"] > h4["don_hi"]
    dn = h4["close"] < h4["don_lo"]
    s = pd.Series(np.where(up, 1.0, np.where(dn, -1.0, 0.0)), index=h4.index)
    if compression:
        s = s.where(h4["atr_pct"] < 0.5, 0.0)
    return s.rename("sig")


def main():
    data = {s: prep(s) for s in SYMS}

    print("=" * 104)
    print("Baseline drift: unconditional forward return in ATR units "
          "(this is what a long-only filter would 'earn' for free)")
    print(f"{'symbol':<10} {'horizon':>8} {'n':>6} {'mean':>8}  "
          f"{'IS mean':>8} {'OOS mean':>9}")
    for s, h4 in data.items():
        for h in (6, 12, 24):
            f = fwd(h4, h)
            is_f, oos_f = f[f.index <= pd.Timestamp(IS_END)].mean(), f[f.index >= pd.Timestamp(OOS_START)].mean()
            print(f"{s:<10} {h:>8} {f.notna().sum():>6} {f.mean():>+8.3f}  "
                  f"{is_f:>+8.3f} {oos_f:>+9.3f}")

    specs = [
        ("P1 momentum EMA20/50", sig_momentum, 24),
        ("P2 reversal 3bar>2ATR", sig_reversal, 6),
        ("P3 breakout Donchian20", sig_breakout, 12),
        ("P3b breakout + compression", lambda h: sig_breakout(h, True), 12),
    ]
    print("\n" + "=" * 104)
    print("Signal screen — outcome = direction * forward return / ATR14")
    print(f"{'rule':<26} {'split':<4} {'n':>5} {'mean':>7} {'95% block CI':>16} "
          f"{'t':>6} {'t_ind':>6} {'WR':>5} {'drop5':>7}")
    for label, fn, h in specs:
        for s, h4 in data.items():
            r = fn(h4) * fwd(h4, h)
            both(r, h4["week"], h, f"{label} {s}")

    print("\n" + "=" * 104)
    print("P4 session — unconditional forward 12-bar return by H4 slot (server time)")
    print(f"{'symbol':<10} {'slot':>5} {'n':>5} {'IS mean':>8} {'OOS mean':>9} {'n OOS':>6}")
    for s, h4 in data.items():
        f = fwd(h4, 12)
        for hour in (0, 4, 8, 12, 16, 20):
            m = h4.index.hour == hour
            is_v = f[m & (f.index <= pd.Timestamp(IS_END))]
            oo_v = f[m & (f.index >= pd.Timestamp(OOS_START))]
            print(f"{s:<10} {hour:>5} {is_v.notna().sum():>5} {is_v.mean():>+8.3f} "
                  f"{oo_v.mean():>+9.3f} {oo_v.notna().sum():>6}")

    print("\n" + "=" * 104)
    print("P5 volatility regime — P1 momentum split by ATR percentile tercile")
    print(f"{'rule':<26} {'split':<4} {'n':>5} {'mean':>7} {'95% block CI':>16} "
          f"{'t':>6} {'t_ind':>6} {'WR':>5} {'drop5':>7}")
    for s, h4 in data.items():
        base = sig_momentum(h4) * fwd(h4, 24)
        for lo, hi, name in ((0.0, 1 / 3, "low"), (1 / 3, 2 / 3, "mid"), (2 / 3, 1.01, "high")):
            m = (h4["atr_pct"] >= lo) & (h4["atr_pct"] < hi)
            both(base.where(m), h4["week"], 24, f"P5 {name}-vol {s}")

    print("\n" + "=" * 104)
    print("P6 cross-sectional momentum — rank the book by 20-bar return, long top / short bottom")
    close = pd.DataFrame({s: data[s]["close"] for s in SYMS}).dropna()
    atr = pd.DataFrame({s: data[s]["atr"] for s in SYMS}).reindex(close.index)
    ret20 = close / close.shift(20) - 1
    rank = ret20.rank(axis=1, pct=True)
    sign = np.sign(rank - 0.5)  # +1 top half, -1 bottom half
    fwd24 = (close.shift(-24) - close) / atr
    contrib = (sign * fwd24) / len(SYMS)  # equal-weight per leg
    xs = contrib.sum(axis=1)
    is_mask = xs.index <= pd.Timestamp(IS_END)
    for split, mask in (("IS", is_mask), ("OOS", ~is_mask)):
        stats(xs[mask], pd.Series(xs[mask].index.to_period("W"), index=xs[mask].index),
              24, "P6 xsec 20/24", split)


if __name__ == "__main__":
    main()
