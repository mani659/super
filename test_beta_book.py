"""Pins the beta-book weights to the BETA1b construction that was measured (and failed).

The risk this test exists for: the module and the measurement drifting apart. BETA1 did exactly
that - its backtest held 9.4 of 17 assets per day while the prose said 17 - and the error was
only caught by the shadow. This test reconciles the module to `beta_productb.asset_positions`,
the function that produced the recorded - well, +0.79%/yr - result.

The book is NOT deployable (D25). The test exists so the superseded BETA1 rule cannot come back
under the same name, not to certify a product.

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
    import beta_productb as bp
    import data
    import financing

    panel = data.daily_panel()[list(bb.UNIVERSE)].copy()

    # ---- 1. the module reproduces the measured backtest's weights ----------
    cal = pd.date_range(panel.index.min(), panel.index.max(), freq="D")
    sub = pd.DataFrame({c: bp.asset_positions(panel[c]).reindex(cal).ffill()
                        for c in bb.UNIVERSE})
    dates = ["2005-06-15", "2009-03-16", "2013-11-20", "2017-08-14", "2021-05-10", "2026-06-15"]
    worst = 0.0
    checked = 0
    for d in dates:
        hold = pd.Timestamp(d)
        if hold not in sub.index:
            continue
        want_sub = sub.loc[hold].reindex(list(bb.UNIVERSE)).fillna(0.0)
        got = bb.target_weights(panel, hold) * bb.N_ASSETS
        worst = max(worst, float((got - want_sub).abs().max()))
        checked += 1
    check("reproduces the BETA1b sub-book weights on 6 dates",
          checked == 6 and worst < 1e-12, f"{checked} dates, max abs diff {worst:.2e}")

    # ---- 2. the divisor is fixed at 17, never the available count ----------
    idx0 = pd.bdate_range("2020-01-01", periods=200)
    part = pd.DataFrame({c: 100.0 * np.power(1.01, np.arange(len(idx0)))
                         for c in bb.UNIVERSE}, index=idx0)
    part[list(bb.UNIVERSE)[:8]] = np.nan          # 8 assets have no data at all
    w_part = bb.target_weights(part, idx0[-1])
    check("8 missing assets are not relevered (fixed /17)",
          abs(float(w_part.sum()) - 9 * (bb.CAP / bb.N_ASSETS)) < 1e-9,
          f"gross {float(w_part.sum()):.4f}x = 9 x 2.0/17 (BETA1 would have said 2.0)")

    # ---- 3. no look-ahead --------------------------------------------------
    hold = pd.Timestamp("2021-05-10")
    base = bb.target_weights(panel, hold)
    corrupted = panel.copy()
    corrupted.loc[corrupted.index >= hold] *= 10.0
    after = bb.target_weights(corrupted, hold)
    check("future prices cannot change today's weights",
          bool(np.allclose(base.values, after.values, atol=0.0)),
          "weights identical after a 10x shock on and after the hold date")

    # ---- 4. long-only, and it does go flat ---------------------------------
    crash = bb.target_weights(panel, pd.Timestamp("2008-10-15"))
    check("long-only: no negative weights", bool((crash >= 0).all()),
          f"min weight {float(crash.min()):.6f}")
    check("goes to cash when everything is falling", bool((crash == 0).any()),
          f"{int((crash == 0).sum())}/17 at zero on 2008-10-15")

    # ---- 5. sizing: constant up-trend caps at 2.0 / N, sums to 2.0 ---------
    idx = pd.bdate_range("2020-01-01", periods=200)
    up = pd.DataFrame({c: 100.0 * np.power(1.01, np.arange(len(idx)))
                       for c in bb.UNIVERSE}, index=idx)
    wu = bb.target_weights(up, idx[-1])
    check("cap binds on a zero-vol uptrend (sum = 2.0)",
          bool(np.allclose(wu.sum(), 2.0, atol=1e-9)),
          f"sum={float(wu.sum()):.6f}, per asset={float(wu.iloc[0]):.6f}")

    # ---- 6. a downtrend is flat, not short ---------------------------------
    down = pd.DataFrame({c: 100.0 * np.power(0.99, np.arange(len(idx)))
                         for c in bb.UNIVERSE}, index=idx)
    wd = bb.target_weights(down, idx[-1])
    check("downtrend gives all-zero weights", bool((wd == 0).all()),
          f"sum={float(wd.sum()):.0f}")

    # ---- 7. universe and broker mapping match the research modules ---------
    same_map = all(financing.MAP[c] == bb.BROKER_SYMBOL[c] for c in bb.UNIVERSE)
    check("17 instruments, broker mapping identical to research",
          len(bb.UNIVERSE) == 17 and same_map and set(bb.BROKER_SYMBOL) == set(bb.UNIVERSE),
          f"{len(bb.UNIVERSE)} instruments, all mapped")

    # ---- 8. the label helper ------------------------------------------------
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
    print(f"OK - weights match BETA1b ({bb.LABEL}); the book is measured, not deployable.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

