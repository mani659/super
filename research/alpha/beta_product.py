"""BETA1: is the W18 beta book implementable as a product on this account?

Spec: research/alpha/SPECS_BETA1.md, frozen at 39f7fd1 BEFORE this file ran.
Rule is identical to W18 arm S. The only change is the universe: 17 instruments that
(a) have an Exness symbol and (b) have a carry that is a rate, not a unit artefact.
Real financing is charged on every position - that is the whole point of the test.

Baseline check first: the same code on the full 22-asset panel must reproduce the recorded
W18 arm S (SR +0.80, +3.69%/yr). If it does not, this is not measuring the frozen book.

Research only. No MT5, no orders, the runner stays down.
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

PERIODS_D = 252
LOOKBACK, TARGET, VOL_WIN, CAP = 60, 0.10, 60, 2.0
DSR_INFO_TRIALS = 86          # alpha comparisons, closed. Information only - no DSR claim.
COSMETIC_BLOCK, COSMETIC_DRAWS, SEED = 21, 4000, 7

# SPECS_BETA1.md section 1 - frozen before the run.
PRODUCT = [
    "^GSPC", "^NDX", "^GDAXI", "^FTSE", "^N225",                    # index
    "EURUSD=X", "GBPUSD=X", "USDJPY=X", "AUDUSD=X", "USDCAD=X",
    "USDCHF=X", "DX-Y.NYB",                                          # fx
    "GC=F", "SI=F", "HG=F",                                          # metal
    "BTC-USD", "ETH-USD",                                            # crypto
]
CRYPTO = ["BTC-USD", "ETH-USD"]
EXCLUDED = {
    "TLT": "no broker symbol (bond ETF) - zero carry would flatter the book",
    "IEF": "no broker symbol (bond ETF) - zero carry would flatter the book",
    "HYG": "no broker symbol (bond ETF) - zero carry would flatter the book",
    "CL=F": "carry is a unit artefact (-72%/yr short), not a rate",
    "NG=F": "carry is a unit artefact (-206%/yr long), not a rate",
}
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
    print(f"  [{'PASS' if ok else 'FAIL'}] {name:<40} {detail}")


def spread_bps(col):
    return data.COST_BPS[data.UNIVERSE.get(col, "fx")]


def book(panel, carry, cost_mult=1.0):
    """Net daily portfolio returns and the per-asset pieces that make them.

    Identical construction to beta_test.book(): long-only 60d trend, 10% vol target,
    cap 2.0, weights lagged one day, equal 1/N sub-books, spread on turnover,
    real financing charged on both sides.
    """
    rets = panel.pct_change()
    vol = rets.rolling(VOL_WIN).std() * np.sqrt(PERIODS_D)
    size = (TARGET / vol).clip(upper=CAP)
    sig = np.sign(panel.shift(1) / panel.shift(1 + LOOKBACK) - 1.0).clip(lower=0.0)
    w = (sig * size).shift(1)

    gross_i = w * rets
    sp = pd.Series({c: spread_bps(c) / 1e4 for c in panel.columns})
    turn = (w - w.shift(1)).abs().fillna(0.0)
    cost_i = turn.mul(sp, axis=1) * cost_mult
    drag_i = financing.daily_drag(w, carry)
    net_i = gross_i - cost_i - drag_i
    port = net_i.mean(axis=1, skipna=True).dropna()
    return dict(port=port, w=w, gross_i=gross_i, cost_i=cost_i, drag_i=drag_i,
                net_i=net_i, turn=turn)


def show(name, rets, n_trials=DSR_INFO_TRIALS):
    d = stats.summarise(name, rets, PERIODS_D, n_trials=n_trials)
    print(f"{name:<26} n={d['n']:>5} SR={d['sr']:>+5.2f} [{d['lo']:>+5.2f},{d['hi']:>+5.2f}] "
          f"t={d['t']:>+5.2f} ret={d['mean_bp'] * PERIODS_D / 100:>+6.2f}%/yr "
          f"vol={d['vol_ann'] * 100:>4.1f}% mdd={d['mdd'] * 100:>6.1f}% "
          f"DSR(N={n_trials})={d['dsr']:>4.2f}")
    return d


def era_table(port):
    out = {}
    for name, lo, hi in ERAS:
        seg = port[(port.index >= lo) & (port.index <= hi)]
        out[name] = float(seg.mean() * PERIODS_D) if len(seg) > 200 else float("nan")
        print(f"   {name} {lo}..{hi}: n={len(seg):>4}  net={out[name] * 100:>+6.2f}%/yr")
    return out


def main():
    daily = data.daily_panel()
    carry, dropped = financing.carry_map()

    print("BETA1 product test | SPECS_BETA1.md frozen at 39f7fd1 before this run")
    print(f"panel: {daily.shape[0]} rows x {daily.shape[1]} assets | "
          f"{daily.index.min().date()} -> {daily.index.max().date()}")
    print()

    # ---- 0. reproduce the frozen book before restricting it -------------------
    full = daily.copy()
    b0 = book(full, carry)
    d0 = stats.summarise("W18 arm S (22 assets)", b0["port"], PERIODS_D, n_trials=12)
    line("=")
    print(f"0. BASELINE CHECK  SR={d0['sr']:+.2f} (recorded +0.80)  "
          f"ret={d0['mean_bp'] * PERIODS_D / 100:+.2f}%/yr (recorded +3.69)")
    line("=")
    if abs(d0["sr"] - 0.80) > 0.02 or abs(d0["mean_bp"] * PERIODS_D / 100 - 3.69) > 0.10:
        print("ABORT: does not reproduce the frozen W18 book. Fix the code, not the spec.")
        return 2
    print("   reproduced. The restriction is the only change.\n")

    # ---- 1. the product universe -------------------------------------------
    missing = [c for c in PRODUCT if c not in daily.columns]
    unmapped = [c for c in PRODUCT if c not in carry]
    if missing or unmapped:
        raise SystemExit(f"universe broken: missing={missing} unmapped={unmapped}")
    if len(PRODUCT) != 17 or not set(CRYPTO) <= set(PRODUCT):
        raise SystemExit("universe does not match SPECS_BETA1 section 1")

    line("=")
    print("1. UNIVERSE (every asset has a broker symbol and a real carry)")
    line("=")
    b = financing.build_table().set_index("symbol")
    print(f"  {'panel':<10}{'broker':<10}{'long %/yr':>11}{'short %/yr':>12}")
    for c in PRODUCT:
        bs = financing.MAP[c]
        cl, cs = carry[c]
        print(f"  {c:<10}{bs:<10}{cl * 100:>+11.2f}{cs * 100:>+12.2f}")
    print(f"  excluded: {len(EXCLUDED)} -> " + "; ".join(f"{k} ({v})" for k, v in EXCLUDED.items()))
    print()

    panel = daily[PRODUCT].copy()
    carry_p = {c: carry[c] for c in PRODUCT}
    s = book(panel, carry_p, cost_mult=1.0)
    d = show("P  beta product (17)", s["port"])
    lo, hi = stats.block_bootstrap_mean_ci(s["port"], block=COSMETIC_BLOCK,
                                           draws=COSMETIC_DRAWS, seed=SEED)
    print(f"   95% CI on annualised mean = [{lo * 100:+.2f}%, {hi * 100:+.2f}%]  "
          f"(block={COSMETIC_BLOCK}, draws={COSMETIC_DRAWS})")
    print()

    # ---- 2. per-asset decomposition: where the money comes from -------------
    # The book divides each day's active sub-books equally (mean over available columns),
    # so an asset's contribution to the PORTFOLIO is net_i / (assets available that day).
    # Summing that must reproduce the portfolio mean exactly - asserted below.
    line("=")
    print("2. DECOMPOSITION (annual contribution to the portfolio return, %)")
    line("=")
    cnt = s["net_i"].notna().sum(axis=1).replace(0, np.nan)
    days = len(s["port"])          # common denominator: the days the portfolio is measured
    part = {k: s[k].div(cnt, axis=0).reindex(s["port"].index).fillna(0.0).sum(axis=0) / days
            * PERIODS_D * 100
            for k in ("net_i", "gross_i", "cost_i", "drag_i")}
    contrib, gross_ann = part["net_i"], part["gross_i"]
    cost_ann, drag_ann = part["cost_i"], part["drag_i"]
    recon = float(contrib.sum()) - float(d["mean_bp"] * PERIODS_D / 100)
    print(f"  reconciliation: sum(contrib)={contrib.sum():+.2f}%/yr vs portfolio "
          f"{d['mean_bp'] * PERIODS_D / 100:+.2f}%/yr (diff {recon:+.3f})")
    if abs(recon) > 0.02:
        raise SystemExit("decomposition does not reconcile to the portfolio return")
    tbl = pd.DataFrame({
        "class": [data.UNIVERSE[c] for c in PRODUCT],
        "gross": [gross_ann[c] for c in PRODUCT],
        "spread": [-cost_ann[c] for c in PRODUCT],
        "financing": [-drag_ann[c] for c in PRODUCT],
        "net": [contrib[c] for c in PRODUCT],
    }, index=PRODUCT)
    print(tbl.sort_values("net", ascending=False).to_string(float_format=lambda x: f"{x:+.2f}"))
    print(f"  book totals: gross {gross_ann.sum():+.2f}  spread {-cost_ann.sum():+.2f}  "
          f"financing {-drag_ann.sum():+.2f}  net {contrib.sum():+.2f} %/yr")
    crypto_net = contrib[CRYPTO].sum()
    crypto_share = crypto_net / contrib.sum() if contrib.sum() != 0 else float("nan")
    w = s["w"]
    wcnt = w.notna().sum(axis=1).replace(0, np.nan)
    wp = w.div(wcnt, axis=0)                      # portfolio weights, sum(|wp|) = gross exposure
    crypto_exposure = wp[CRYPTO].abs().sum(axis=1).mean() / wp.abs().sum(axis=1).mean()
    print(f"  crypto share of P&L = {crypto_share * 100:.1f}%   "
          f"crypto share of gross exposure = {crypto_exposure * 100:.1f}%")
    print(f"  mean gross exposure = {float(wp.abs().sum(axis=1).mean()):.2f}x NAV   "
          f"max single-asset portfolio weight = {float(wp.max().max()):.3f}x   "
          f"median assets traded/day = {float((s['turn'] > 1e-6).sum(axis=1).median()):.0f}")
    print(f"  spread cost = {cost_ann.sum():.2f}%/yr   financing = {drag_ann.sum():.2f}%/yr")
    print()

    # ---- 3. eras -----------------------------------------------------------
    line("=")
    print("3. ERAS (net, %/yr) - condition 3")
    line("=")
    em = era_table(s["port"])
    pos_eras = sum(1 for v in em.values() if np.isfinite(v) and v > 0)
    print()

    # ---- 4. 2x spread ------------------------------------------------------
    s2 = book(panel, carry_p, cost_mult=2.0)
    d2 = show("P  2x spread", s2["port"])
    print()

    # ---- 5. ex-crypto diagnostic (no threshold) ----------------------------
    line("=")
    print("5. DIAGNOSTIC  P-ex (15 assets, crypto removed) - reported, never a pass condition")
    line("=")
    ex_cols = [c for c in PRODUCT if c not in CRYPTO]
    sx = book(daily[ex_cols], {c: carry[c] for c in ex_cols}, cost_mult=1.0)
    dx = show("P-ex ex-crypto (15)", sx["port"])
    lox, hix = stats.block_bootstrap_mean_ci(sx["port"], block=COSMETIC_BLOCK,
                                             draws=COSMETIC_DRAWS, seed=SEED)
    print(f"   95% CI = [{lox * 100:+.2f}%, {hix * 100:+.2f}%]   MDD={dx['mdd'] * 100:.1f}%")
    era_table(sx["port"])
    print()

    # ---- 6. decision -------------------------------------------------------
    line("=")
    print("6. DECISION (conditions 1-4; SPECS_BETA1.md section 4)")
    line("=")
    flag("1 P earns: net>0, CI lower bound>0", d["mean_bp"] * PERIODS_D / 100 > 0 and lo > 0,
         f"net={d['mean_bp'] * PERIODS_D / 100:+.2f}%/yr CI_low={lo * 100:+.2f}%")
    flag("2 MDD > -25%", d["mdd"] > -0.25, f"MDD={d['mdd'] * 100:.1f}%")
    flag("3 positive in >= 2 of 3 eras", pos_eras >= 2,
         f"{pos_eras}/3 (" + ", ".join(f"{k}={v * 100:+.1f}" for k, v in em.items()) + ")")
    flag("4 survives 2x spread", d2["mean_bp"] * PERIODS_D / 100 > 0,
         f"net(2x)={d2['mean_bp'] * PERIODS_D / 100:+.2f}%/yr")

    label = "CRYPTO-BETA" if crypto_share > 0.50 else "DIVERSIFIED BETA"
    print()
    print(f"  LABEL (condition 5): {label} - crypto is {crypto_share * 100:.1f}% of net P&L, "
          f"{crypto_exposure * 100:.1f}% of gross exposure")
    print()

    passed = all(ok for _, ok, _ in FLAGS)
    line("=")
    if passed:
        print("VERDICT: BETA1 PASSES - the book is implementable on this account as measured.")
        print(f"Product label: {label}. Next: build the rebalance path, 10-day shadow, then")
        print("demo at 0.25x. Expected +3 to +4%/yr at ~5% vol; -12% drawdowns are normal.")
    else:
        fails = [n for n, ok, _ in FLAGS if not ok]
        print("VERDICT: BETA1 FAILS - this account cannot productise even its beta.")
        print(f"Failing conditions: {'; '.join(fails)}.")
        print("Next decision is COST STRUCTURE (broker/instruments/financing), not another")
        print("pattern, filter, lookback, target or universe tweak. Spec section 5.")
    line("=")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
