"""Pins the beta-book weights to the book that passed BETA1.

The risk this test exists for: the runner computing a *slightly different* weight series from
the one that was measured. That would not look like a bug - it would look like execution
slippage during the shadow, and the shadow would be measuring the wrong thing.

Run:  .\\venv\\Scripts\\python.exe test_beta_book.py
"""
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "research", "alpha"))

from v2.core import beta_book as bb   # noqa: E402

CHECKS = []


def check(name, ok, detail=""):
    CHECKS.append((name, bool(ok)))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name:<52} {detail}")


def main():
    import beta_product as bp
    import data
    import financing

    panel_full = data.daily_panel()
    carry, _ = financing.carry_map()
    panel = panel_full[list(bb.UNIVERSE)].copy()

    # ---- 1. the module reproduces the measured backtest's weights ----------
    book = bp.book(panel, {c: carry[c] for c in bb.UNIVERSE})
    w = book["w"]
    dates = ["2005-06-15", "2009-03-16", "2013-11-20", "2017-08-14", "2021-05-10", "2026-06-15"]
    worst = 0.0
    checked = 0
    for d in dates:
        idx = w.index[w.index >= pd.Timestamp(d)]
        if len(idx) == 0:
            continue
        hold = idx[0]
        row = w.loc[hold]
        n = int(row.notna().sum())
        if n == 0:
            continue
        got = bb.target_weights(panel, hold)
        want = (row / n).reindex(list(bb.UNIVERSE)).fillna(0.0)
        worst = max(worst, float((got - want).abs().max()))
        checked += 1
    check("reproduces the measured weights on 6 dates", checked == 6 and worst < 1e-12,
          f"{checked} dates, max abs diff {worst:.2e}")

    # ---- 2. no look-ahead --------------------------------------------------
    hold = pd.Timestamp("2021-05-10")
    base = bb.target_weights(panel, hold)
    corrupted = panel.copy()
    corrupted.loc[corrupted.index >= hold] *= 10.0
    after = bb.target_weights(corrupted, hold)
    check("future prices cannot change today's weights",
          bool(np.allclose(base.values, after.values, atol=0.0)),
          "weights identical after a 10x shock on and after the hold date")

    # ---- 3. long-only, and it does go flat ---------------------------------
    crash = bb.target_weights(panel, pd.Timestamp("2008-10-15"))
    check("long-only: no negative weights", bool((crash >= 0).all()),
          f"min weight {float(crash.min()):.6f}")
    check("goes to cash when everything is falling", bool((crash == 0).any()),
          f"{int((crash == 0).sum())}/17 at zero on 2008-10-15")

    # ---- 4. sizing: constant up-trend caps at 2.0 / N, sums to 2.0 ---------
    idx = pd.bdate_range("2020-01-01", periods=200)
    up = pd.DataFrame({c: 100.0 * np.power(1.01, np.arange(len(idx)))
                       for c in bb.UNIVERSE}, index=idx)
    wu = bb.target_weights(up, idx[-1])
    check("cap binds on a zero-vol uptrend (sum = 2.0)",
          bool(np.allclose(wu.sum(), 2.0, atol=1e-9)),
          f"sum={float(wu.sum()):.6f}, per asset={float(wu.iloc[0]):.6f}")

    # ---- 5. a downtrend is flat, not short ---------------------------------
    down = pd.DataFrame({c: 100.0 * np.power(0.99, np.arange(len(idx)))
                         for c in bb.UNIVERSE}, index=idx)
    wd = bb.target_weights(down, idx[-1])
    check("downtrend gives all-zero weights", bool((wd == 0).all()),
          f"sum={float(wd.sum()):.0f}")

    # ---- 6. universe and broker mapping match the research modules ---------
    same_map = all(financing.MAP[c] == bb.BROKER_SYMBOL[c] for c in bb.UNIVERSE)
    check("17 instruments, broker mapping identical to research",
          len(bb.UNIVERSE) == 17 and same_map and set(bb.BROKER_SYMBOL) == set(bb.UNIVERSE),
          f"{len(bb.UNIVERSE)} instruments, all mapped")

    # ---- 7. the label helper -------------------------------------------------
    wts = pd.Series({**{c: 0.02 for c in bb.UNIVERSE if c not in bb.CRYPTO},
                     bb.CRYPTO[0]: 0.05, bb.CRYPTO[1]: 0.03})
    share = bb.crypto_share_of_exposure(wts)
    gross = 15 * 0.02 + 0.08
    check("crypto exposure share is computed on gross exposure",
          abs(share - 0.08 / gross) < 1e-12,
          f"{share * 100:.2f}% of {gross:.2f} gross")

    failed = [n for n, ok in CHECKS if not ok]
    print()
    print(f"{len(CHECKS) - len(failed)}/{len(CHECKS)} checks passed")
    if failed:
        for n in failed:
            print(f"  FAILED: {n}")
        return 1
    print(f"OK - weights match the book that passed BETA1. Label: {bb.LABEL}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
