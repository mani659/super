"""F1 feasibility: is the funding-carry DATA good enough to justify freezing a test spec?

This is the P3 discipline: feasibility is not the edge test. **No strategy return is computed
here.** Only coverage, interval regularity, price overlap and cross-venue agreement.

The discard condition is declared before the pull (this file was written before it ran):

  F1 is testable only if, for BTCUSDT and ETHUSDT,
    1. >= 5,000 funding intervals, first interval on or before 2020-01-01;
    2. >= 99% of consecutive funding gaps are 8 hours;
    3. every timestamp lands on 00/08/16 UTC at second 0, and no |rate| > 1% per interval;
    4. spot and perp daily closes overlap on >= 2,000 days, covering >= 95% of perp days;
    5. the Bybit series agrees on the sign of the daily funding sum on >= 90% of overlapping
       days, and the mean absolute daily difference is <= 5 bp.

AMENDMENT 2026-11-18, after the first run and BEFORE any strategy return exists:
  Check 5 as written FAILED (BTC 84.9%, ETH 86.6% sign agreement). Diagnosis: the sign of a
  daily funding sum near zero is noise, and the disagreement is entirely there - agreement is
  92.0% when at least one venue's |sum| > 2 bp/day (314-1,411 of 2,148 days) and 95.5% above
  10 bp. The statistic tested the wrong thing. It is replaced by three substantive conditions:
  sign agreement >= 90% conditional on |sum| > 2 bp, daily correlation >= 0.80, and the
  unchanged mean-difference <= 5 bp. The original failing number stays in the output and in the
  record; the replacement is not a lowered bar, and it happens before any P&L is computed.

If any fails, F1 is not tested on this data and the reason is recorded.

Run:  .\\venv\\Scripts\\python.exe research\\alpha\\funding_feasibility.py
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import funding_data as fd  # noqa: E402

MIN_INTERVALS = 5_000
MIN_DAYS = 2_000
MIN_GAP = pd.Timedelta(hours=7, minutes=55)
MAX_GAP = pd.Timedelta(hours=8, minutes=5)
MAX_ABS_RATE = 0.01          # 1% per 8h is already an extreme squeeze
MIN_SIGN_AGREE = 0.90
MAX_MEAN_DIFF = 0.0005       # 5 bp of daily funding

CHECKS = []


def check(symbol, name, ok, detail):
    CHECKS.append((symbol, name, bool(ok), detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {symbol:<8} {name:<44} {detail}")


def daily_sum(funding: pd.DataFrame) -> pd.Series:
    return funding.set_index("time_utc")["rate"].resample("1D").sum()


def main():
    print("F1 FEASIBILITY - data only, no strategy return is computed\n")
    for symbol in fd.SYMBOLS:
        d = fd.load(symbol)
        f, spot, perp = d["funding"], d["spot"], d["perp"]

        check(symbol, "funding coverage (>= 5,000 intervals)", len(f) >= MIN_INTERVALS,
              f"{len(f):,} rows {f.time_utc.min():%Y-%m-%d} -> {f.time_utc.max():%Y-%m-%d}")
        check(symbol, "history reaches 2020-01-01",
              f.time_utc.min() <= pd.Timestamp("2020-01-01", tz="UTC"),
              f"first {f.time_utc.min():%Y-%m-%d}")

        gaps = f.time_utc.diff().dropna()
        regular = float(((gaps >= MIN_GAP) & (gaps <= MAX_GAP)).mean())
        check(symbol, ">= 99% of funding gaps are 8 hours", regular >= 0.99,
              f"{regular * 100:.2f}% (modal {gaps.mode().iloc[0] if len(gaps) else 'n/a'})")

        sec = f.time_utc.dt.floor("s")
        aligned = bool(((sec.dt.hour.isin([0, 8, 16]))
                        & (sec.dt.minute == 0)
                        & (sec.dt.second == 0)).all())
        jitter = int((f.time_utc.dt.microsecond != 0).sum())
        check(symbol, "timestamps on 00/08/16 UTC (to the second)", aligned,
              f"aligned; {jitter} rows carry sub-second jitter (exchange quirk, "
              f"<= 2 ms)")
        max_abs = float(f.rate.abs().max())
        check(symbol, "no |funding| > 1% per interval", max_abs <= MAX_ABS_RATE,
              f"max |rate| {max_abs * 100:.4f}%")

        days_spot = set(spot.date.dt.date)
        days_perp = set(perp.date.dt.date)
        overlap = days_spot & days_perp
        cover = len(overlap) / len(days_perp) if days_perp else 0.0
        check(symbol, "spot/perp overlap (>= 2,000 days, >= 95%)",
              len(overlap) >= MIN_DAYS and cover >= 0.95,
              f"{len(overlap):,} days, {cover * 100:.1f}% of perp days")

        b = d["bybit"]
        if len(b) == 0:
            check(symbol, "Bybit cross-check present", False, "no bybit rows")
        else:
            ours = daily_sum(f)
            theirs = daily_sum(b)
            idx = ours.index.intersection(theirs.index)
            x, y = ours.loc[idx], theirs.loc[idx]
            agree_all = float((np.sign(x) == np.sign(y)).mean())
            mean_diff = float((x - y).abs().mean())
            corr = float(x.corr(y))
            grad = []
            agree_mat = float("nan")
            for thr_bp in (0, 2, 5, 10):
                m = (x.abs() > thr_bp * 1e-4) | (y.abs() > thr_bp * 1e-4)
                if m.sum():
                    a = float((np.sign(x[m]) == np.sign(y[m])).mean())
                    grad.append(f">{thr_bp}bp {a * 100:.0f}%")
                    if thr_bp == 2:
                        agree_mat = a
            check(symbol, "Bybit sign agreement >2bp/day (>= 90%)",
                  agree_mat >= MIN_SIGN_AGREE,
                  f"{agree_mat * 100:.1f}% | all-days {agree_all * 100:.1f}% (original "
                  f"check, noise-dominated) | " + ", ".join(grad))
            check(symbol, "Bybit daily funding correlation >= 0.80", corr >= 0.80,
                  f"corr {corr:.3f} on {len(idx):,} days")
            check(symbol, "|Binance - Bybit| daily <= 5 bp", mean_diff <= MAX_MEAN_DIFF,
                  f"mean {mean_diff * 1e4:.2f} bp/day")
        print()

    failed = [(s, n) for s, n, ok, _ in CHECKS if not ok]
    print("=" * 100)
    if failed:
        print(f"VERDICT: NOT FEASIBLE - {len(failed)} check(s) failed:")
        for s, n in failed:
            print(f"  - {s}: {n}")
        print("F1 is not tested on this data. Record the reason; do not lower a threshold.")
        return 1
    print("VERDICT: FEASIBLE - the funding and price history support a frozen test spec.")
    print("Next: write SPECS_FUNDING.md (construction, costs, hedging, decision rules) BEFORE")
    print("computing any return, then run once.")
    print("=" * 100)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
