"""BETA1b: the beta book measured the way it would be implemented.

Spec: research/alpha/SPECS_BETA1b.md, frozen at f2252bd BEFORE this file ran.
Same rule, same universe, same parameters as BETA1. The construction is fixed:

  * each asset uses its OWN session series (no union-calendar row shifts, no forward-fill);
  * 60-session lookback and 60-return vol, requiring >= 45 valid observations;
  * the portfolio divides by a FIXED 17, never by the number of available assets;
  * financing is charged on every calendar day held, weekends included.

The BETA1 number (+3.74%/yr) was produced by a book that held 9.4 of 17 assets per day. This
file measures the book the spec actually describes. Research only: no MT5, no orders.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data       # noqa: E402
import financing  # noqa: E402
import stats      # noqa: E402

PERIODS_D = 365
LOOKBACK, TARGET, VOL_WIN, MIN_OBS, CAP = 60, 0.10, 60, 45, 2.0
N_ASSETS = 17
DSR_INFO_TRIALS = 86          # information only; no DSR claim is made here
BLOCK, DRAWS, SEED = 21, 4000, 7

PRODUCT = [
    "^GSPC", "^NDX", "^GDAXI", "^FTSE", "^N225",
    "EURUSD=X", "GBPUSD=X", "USDJPY=X", "AUDUSD=X", "USDCAD=X", "USDCHF=X", "DX-Y.NYB",
    "GC=F", "SI=F", "HG=F",
    "BTC-USD", "ETH-USD",
]
CRYPTO = ["BTC-USD", "ETH-USD"]
ERAS = [
    ("E1", "2001-11-13", "2008-12-31"),
    ("E2", "2009-01-01", "2016-12-31"),
    ("E3", "2017-01-01", "2026-11-14"),
]
FLAGS = []


def line(char="-", width=100):
    print(char * width)


def flag(name, ok, detail):
    FLAGS.append((name, bool(ok), detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name:<42} {detail}")


def asset_positions(px: pd.Series) -> pd.Series:
    """Sub-book weight held from the NEXT session, on the asset's own calendar."""
    s = px.dropna().sort_index()
    r = s.pct_change()
    vol = r.rolling(VOL_WIN, min_periods=MIN_OBS).std() * np.sqrt(252)
    sig = np.sign(s / s.shift(LOOKBACK) - 1.0).clip(lower=0.0)
    with np.errstate(divide="ignore", invalid="ignore"):
        size = (TARGET / vol).clip(upper=CAP)
    raw = sig * size
    raw = raw.replace([np.inf, -np.inf], np.nan)
    return raw.shift(1)            # decision at close t-1, position for day t


def book(panel: pd.DataFrame, carry: dict, cost_mult: float = 1.0):
    """Calendar-day portfolio series and the per-asset contribution table."""
    cal = pd.date_range(panel.index.min(), panel.index.max(), freq="D")
    parts = {}
    for c in panel.columns:
        pos = asset_positions(panel[c]).reindex(cal).ffill().fillna(0.0)
        ret = panel[c].pct_change().reindex(cal).fillna(0.0)
        spread = data.COST_BPS[data.UNIVERSE[c]] / 1e4
        dw = pos.diff().abs()
        dw.iloc[0] = 0.0
        cost = dw * spread * cost_mult
        cl, cs = carry[c]
        side = pd.Series(np.where(pos.values > 0, cl, cs), index=cal)
        fin = pos.abs() * (-side) / 365.0
        parts[c] = (pos * ret - cost - fin) / N_ASSETS
    frame = pd.DataFrame(parts)
    return frame.sum(axis=1), frame


def show(name, rets):
    d = stats.summarise(name, rets, PERIODS_D, n_trials=DSR_INFO_TRIALS)
    print(f"{name:<26} n={d['n']:>5} SR={d['sr']:>+5.2f} [{d['lo']:>+5.2f},{d['hi']:>+5.2f}] "
          f"t={d['t']:>+5.2f} ret={d['mean_bp'] * PERIODS_D / 100:>+6.2f}%/yr "
          f"vol={d['vol_ann'] * 100:>4.1f}% mdd={d['mdd'] * 100:>6.1f}% "
          f"DSR(N={DSR_INFO_TRIALS})={d['dsr']:>4.2f}")
    return d


def era_table(port):
    out = {}
    for name, lo, hi in ERAS:
        seg = port[(port.index >= lo) & (port.index <= hi)]
        out[name] = float(seg.mean() * PERIODS_D) if len(seg) > 300 else float("nan")
        print(f"   {name} {lo}..{hi}: n={len(seg):>5}  net={out[name] * 100:>+6.2f}%/yr")
    return out


def main():
    panel = data.daily_panel()[PRODUCT].copy()
    carry, dropped = financing.carry_map()
    missing = [c for c in PRODUCT if c not in carry]
    if missing:
        raise SystemExit(f"no real carry for {missing} - abort")

    print("BETA1b corrected construction | SPECS_BETA1b.md frozen at f2252bd before this run")
    print(f"panel: {panel.shape[0]} rows x {panel.shape[1]} assets | "
          f"{panel.index.min().date()} -> {panel.index.max().date()}")
    print(f"rule: own-session 60d lookback, 60-return vol (min {MIN_OBS}), fixed /{N_ASSETS}, "
          f"financing every calendar day")
    print()

    port, parts = book(panel, carry)
    d = show("P  beta product (17)", port)
    lo, hi = stats.block_bootstrap_mean_ci(port, block=BLOCK, draws=DRAWS, seed=SEED)
    print(f"   95% CI on annualised mean = [{lo * 100:+.2f}%, {hi * 100:+.2f}%]")
    print()

    # ---- construction check: how much of the book is actually held?
    cal = port.index
    holdings = []
    for c in PRODUCT:
        pos = asset_positions(panel[c]).reindex(cal).ffill().fillna(0.0)
        holdings.append(pos > 0)
    hold = pd.DataFrame(holdings, index=PRODUCT).T
    print("1. CONSTRUCTION (the check BETA1 failed)")
    print(f"   mean assets long per day = {float(hold.sum(axis=1).mean()):.2f}/{N_ASSETS}")
    print(f"   share of asset-days with no weight = "
          f"{1 - float(hold.mean().mean()):.3f}")
    gross = None
    pos_sum = None
    for c in PRODUCT:
        pos = asset_positions(panel[c]).reindex(cal).ffill().fillna(0.0).abs() / N_ASSETS
        pos_sum = pos if pos_sum is None else pos_sum + pos
    print(f"   mean gross exposure = {float(pos_sum.mean()):.2f}x NAV")
    print()

    # ---- decomposition (reconciles to the portfolio by construction) --------
    line("=")
    print("2. DECOMPOSITION (annual contribution to the portfolio return, %)")
    line("=")
    contrib = parts.sum() / len(port) * PERIODS_D * 100
    recon = float(contrib.sum()) - float(d["mean_bp"] * PERIODS_D / 100)
    print(f"  reconciliation: sum(contrib)={contrib.sum():+.2f}%/yr vs portfolio "
          f"{d['mean_bp'] * PERIODS_D / 100:+.2f}%/yr (diff {recon:+.3f})")
    if abs(recon) > 0.02:
        raise SystemExit("decomposition does not reconcile")
    tbl = pd.DataFrame({
        "class": [data.UNIVERSE[c] for c in PRODUCT],
        "net": [contrib[c] for c in PRODUCT],
    }, index=PRODUCT).sort_values("net", ascending=False)
    print(tbl.to_string(float_format=lambda x: f"{x:+.2f}"))
    crypto_share = float(contrib[CRYPTO].sum() / contrib.sum())
    print(f"  crypto share of P&L = {crypto_share * 100:.1f}%")
    print()

    # ---- eras ---------------------------------------------------------------
    line("=")
    print("3. ERAS (net, %/yr) - condition 3")
    line("=")
    em = era_table(port)
    pos_eras = sum(1 for v in em.values() if np.isfinite(v) and v > 0)
    print()

    # ---- 2x spread ---------------------------------------------------------
    port2, _ = book(panel, carry, cost_mult=2.0)
    d2 = show("P  2x spread", port2)
    print()

    # ---- ex-crypto diagnostic ---------------------------------------------
    line("=")
    print("4. DIAGNOSTIC  P-ex (15 assets, crypto removed) - reported, never a pass condition")
    line("=")
    ex = [c for c in PRODUCT if c not in CRYPTO]
    portx, _ = book(panel[ex], {c: carry[c] for c in ex})
    dx = show("P-ex ex-crypto (15)", portx)
    lox, hix = stats.block_bootstrap_mean_ci(portx, block=BLOCK, draws=DRAWS, seed=SEED)
    print(f"   95% CI = [{lox * 100:+.2f}%, {hix * 100:+.2f}%]   MDD={dx['mdd'] * 100:.1f}%")
    era_table(portx)
    print()

    # ---- decision ----------------------------------------------------------
    line("=")
    print("5. DECISION (conditions 1-4; SPECS_BETA1b.md section 4)")
    line("=")
    flag("1 earns: net>0, CI low>0", d["mean_bp"] * PERIODS_D / 100 > 0 and lo > 0,
         f"net={d['mean_bp'] * PERIODS_D / 100:+.2f}%/yr CI_low={lo * 100:+.2f}%")
    flag("2 MDD > -25%", d["mdd"] > -0.25, f"MDD={d['mdd'] * 100:.1f}%")
    flag("3 positive in >= 2 of 3 eras", pos_eras >= 2,
         f"{pos_eras}/3 (" + ", ".join(f"{k}={v * 100:+.1f}" for k, v in em.items()) + ")")
    flag("4 survives 2x spread", d2["mean_bp"] * PERIODS_D / 100 > 0,
         f"net(2x)={d2['mean_bp'] * PERIODS_D / 100:+.2f}%/yr")

    label = "CRYPTO-BETA" if crypto_share > 0.50 else "DIVERSIFIED BETA"
    print()
    print(f"  LABEL (condition 5): {label} - crypto is {crypto_share * 100:.1f}% of net P&L")
    print()

    passed = all(ok for _, ok, _ in FLAGS)
    line("=")
    if passed:
        print("VERDICT: BETA1b PASSES - the corrected, implementable book earns.")
        print(f"Label: {label}. Rebuild the shadow on THIS construction, then 10 days, then 0.25x.")
    else:
        print("VERDICT: BETA1b FAILS - the corrected book does not earn at this sizing.")
        print(f"Fails: {'; '.join(n for n, ok, _ in FLAGS if not ok)}.")
        print("Next is sizing/cost/broker, NOT another lookback/target/filter/universe.")
    line("=")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
