"""F1: delta-neutral perp funding carry, measured once against the frozen spec.

Spec:  research/alpha/SPECS_FUNDING.md  (frozen e61ca58; band + capital base corrected in 4.1
       before any number was recorded)
Data:  research/alpha/funding_data.py    (public Binance funding + spot/perp daily closes)

Object: long spot, short perp, same coin, one unit notional each. Delta-neutral by construction.
Collects the funding the venue pays the short side when it is positive.

P&L is computed on BOTH legs from actual closes plus real funding, so basis risk is visible.
Returns are divided by the capital deployed that day (1.25 x perp notional), so a size drift
cannot inflate a percentage. Nothing here is deployed; no MT5, no account, no order.

Run:  .\\venv\\Scripts\\python.exe research\\alpha\\funding_product.py
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import funding_data as fd  # noqa: E402
import stats  # noqa: E402

# ---- frozen parameters (SPECS_FUNDING) -------------------------------------
START = pd.Timestamp("2019-11-27", tz="UTC")
END = pd.Timestamp("2026-11-18", tz="UTC")
N_ASSETS = 2                 # fixed divisor: a flat asset leaves the book under-allocated
CAPITAL_X = 1.25             # 1.00 spot + 0.25 perp margin, per unit perp notional
FEE_SPOT = 0.0010            # taker, per side
FEE_PERP = 0.0005            # taker, per side
SLIP = 0.0001                # per leg per side
BAND = 0.05                  # re-notionalise a leg when it drifts > 5% from unit size
BLOCK = 30                   # days; funding is autocorrelated
DRAWS = 4000
SEED = 7
N_TRIALS = 87
PERIODS = 365
ERAS = (("E1", "2019-11-27", "2022-06-30"),
        ("E2", "2022-07-01", "2024-12-31"),
        ("E3", "2025-01-01", "2026-11-18"))

CHECKS = []


def check(name, ok, detail=""):
    CHECKS.append((name, bool(ok), detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name:<50} {detail}")


def side_cost(spot_notional: float, perp_notional: float) -> tuple[float, float]:
    """Fee and slippage for trading those notional amounts."""
    fees = abs(spot_notional) * FEE_SPOT + abs(perp_notional) * FEE_PERP
    slip = (abs(spot_notional) + abs(perp_notional)) * SLIP
    return fees, slip


def run_asset(symbol: str, cost_mult: float = 1.0, timing: bool = True) -> tuple[pd.DataFrame, dict]:
    """Daily P&L for one asset. Returns a frame of component RETURNS and diagnostics.

    `timing=False` gives the passive benchmark the handoff gate requires for a carry-like book:
    the same hedge, held continuously, no on/off overlay (SPECS_FUNDING 5.8).
    """
    d = fd.load(symbol)
    f = d["funding"].set_index("time_utc")["rate"].sort_index()
    spot = d["spot"].set_index("date")["close"].sort_index()
    perp = d["perp"].set_index("date")["close"].sort_index()

    cal = pd.date_range(START, END, freq="D", tz="UTC")
    spot = spot.reindex(cal)
    perp = perp.reindex(cal)
    if spot.isna().any() or perp.isna().any():
        raise SystemExit(f"{symbol}: missing daily closes inside the sample")

    # Decision for day d: the rate settled at 16:00 on d-1 (SPECS_FUNDING 1.1).
    f16 = f[f.index.hour == 16].copy()
    f16.index = f16.index.normalize()
    f16 = f16[~f16.index.duplicated(keep="last")].reindex(cal)
    held = (f16.shift(1) > 0.0).fillna(False).to_numpy()
    if not timing:
        held = np.ones(len(cal), dtype=bool)
    rate_day = f.resample("1D").sum().reindex(cal).fillna(0.0).to_numpy()
    sp = spot.to_numpy(dtype=float)
    pp = perp.to_numpy(dtype=float)

    keys = ("funding", "basis", "fees", "slip")
    raw = {k: np.zeros(len(cal)) for k in keys}
    capital = np.full(len(cal), CAPITAL_X)
    gross = np.zeros(len(cal))
    units_spot = units_perp = 0.0
    trades = 0
    prev_held = False
    worst_adverse = 0.0
    last_notional = 1.0

    for i in range(1, len(cal)):
        h = bool(held[i])

        if h and not prev_held:                       # enter at yesterday's close
            units_spot = 1.0 / sp[i - 1]
            units_perp = -1.0 / pp[i - 1]
            fee, slp = side_cost(1.0, 1.0)
            raw["fees"][i] += fee * cost_mult
            raw["slip"][i] += slp * cost_mult
            trades += 1
        elif not h and prev_held:                     # exit at yesterday's close
            fee, slp = side_cost(units_spot * sp[i - 1], units_perp * pp[i - 1])
            raw["fees"][i] += fee * cost_mult
            raw["slip"][i] += slp * cost_mult
            capital[i] = CAPITAL_X * last_notional
            units_spot = units_perp = 0.0
            trades += 1

        if h:
            perp_notional = -units_perp * pp[i]
            capital[i] = CAPITAL_X * perp_notional      # capital deployed today
            gross[i] = 2.0 * perp_notional
            last_notional = perp_notional

            dp = pp[i] - pp[i - 1]
            raw["basis"][i] += units_spot * (sp[i] - sp[i - 1]) + units_perp * dp
            raw["funding"][i] += perp_notional * rate_day[i]

            if dp * units_perp < 0:                    # short perp, price up
                worst_adverse = max(worst_adverse, -dp * units_perp / perp_notional)

            spot_notional = units_spot * sp[i]
            if max(abs(spot_notional - 1.0), abs(perp_notional - 1.0)) > BAND:
                t_spot = 1.0 - spot_notional
                t_perp = -1.0 + perp_notional          # trade toward -1 notional
                fee, slp = side_cost(t_spot, t_perp)
                raw["fees"][i] += fee * cost_mult
                raw["slip"][i] += slp * cost_mult
                units_spot = 1.0 / sp[i]
                units_perp = -1.0 / pp[i]
                trades += 1

        prev_held = h

    cols = {k: raw[k] / capital for k in keys}
    net = cols["funding"] + cols["basis"] - cols["fees"] - cols["slip"]
    frame = pd.DataFrame({**cols, "net": net, "gross": gross}, index=cal)
    frame["ret"] = frame["net"] / N_ASSETS          # each asset is half the book

    diag = dict(symbol=symbol, trades=trades, days_held=int(held.sum()),
                worst_adverse=worst_adverse,
                mean_gross_x=float(frame.gross[frame.gross > 0].mean()) if (frame.gross > 0).any() else 0.0,
                max_gross_x=float(frame.gross.max()),
                held_share=float(held.mean()))
    return frame, diag


def monthly_t(rets: pd.Series) -> tuple[float, int]:
    m = (1.0 + rets).resample("MS").prod() - 1.0
    m = m.dropna()
    if len(m) < 3:
        return float("nan"), len(m)
    return float(m.mean() / (m.std(ddof=1) / np.sqrt(len(m)))), len(m)


def ann(x) -> float:
    return float(np.asarray(x, dtype=float).mean() * PERIODS * 100.0)


def report(name, rets: pd.Series, n_trials=N_TRIALS):
    s = stats.summarise(name, rets, periods=PERIODS, n_trials=n_trials)
    lo, hi = stats.block_bootstrap_mean_ci(rets, block=BLOCK, draws=DRAWS, seed=SEED,
                                           periods=PERIODS)
    t_m, n_m = monthly_t(rets)
    print(f"  {name:<26} n={s['n']:>4} SR={s['sr']:+.2f} [{s['lo']:+.2f},{s['hi']:+.2f}] "
          f"t={s['t']:+.2f} ret={ann(rets):+7.2f}%/yr vol={s['vol_ann'] * 100:5.2f}% "
          f"mdd={s['mdd'] * 100:6.2f}% DSR={(s['dsr'] or 0):.2f}")
    print(f"  {'':<26} 95% CI on mean [{lo * 100:+.2f}%, {hi * 100:+.2f}%] | "
          f"t_ind(monthly)={t_m:+.2f} on {n_m} months")
    return dict(s=s, lo=lo, hi=hi, t_m=t_m, n_m=n_m, ann=ann(rets))


def main():
    print("F1 FUNDING CARRY | SPECS_FUNDING.md frozen e61ca58 | run once, 2026-11-18")
    print("delta-neutral: +1 spot / -1 perp per unit notional; capital 1.25x notional\n")

    frames, diags = {}, {}
    for sym in fd.SYMBOLS:
        frames[sym], diags[sym] = run_asset(sym)
    port = sum(frames[s]["ret"] for s in fd.SYMBOLS)

    print("0. CONSTRUCTION CHECK (the check BETA1 did not have)")
    for s in fd.SYMBOLS:
        g = diags[s]
        print(f"  {s}: held {g['days_held']:,}/{len(port):,} days "
              f"({g['held_share'] * 100:.1f}%), {g['trades']} round-trip trades, "
              f"mean gross {g['mean_gross_x']:.2f}x notional (max {g['max_gross_x']:.2f}x), "
              f"worst 1d adverse perp move {g['worst_adverse'] * 100:.2f}%")
    print()

    print("1. WHAT IT EARNS (full sample, net of fees, slippage and funding)")
    r = report("funding carry (BTC+ETH)", port)

    print("\n2. DECOMPOSITION (annualised, %/yr; must reconcile to the total)")
    tot = {k: sum(frames[s][k] for s in fd.SYMBOLS) / N_ASSETS
           for k in ("funding", "basis", "fees", "slip")}
    net = tot["funding"] + tot["basis"] - tot["fees"] - tot["slip"]
    for k, label in (("funding", "funding received"), ("basis", "basis / price"),
                     ("fees", "fees"), ("slip", "slippage")):
        print(f"  {label:<22} {ann(tot[k]):+7.2f}")
    print(f"  {'net':<22} {ann(net):+7.2f}")
    print(f"  reconciliation: |sum(components) - portfolio| = {abs(ann(net) - ann(port)):.2e} %/yr")
    print(f"  funding as a share of net: {ann(tot['funding']) / ann(net) * 100:.1f}%")

    print("\n3. PER ASSET (annual contribution, %/yr)")
    for s in fd.SYMBOLS:
        print(f"  {s:<10} {ann(frames[s]['ret']):+7.2f}   "
              f"(funding {ann(frames[s]['funding']) / N_ASSETS:+.2f}, "
              f"basis {ann(frames[s]['basis']) / N_ASSETS:+.2f}, "
              f"cost {ann(frames[s]['fees'] + frames[s]['slip']) / N_ASSETS:+.2f})")

    print("\n4. ERAS (net, %/yr) - condition 6")
    era_ok = 0
    for label, a, b in ERAS:
        sl = port.loc[pd.Timestamp(a, tz="UTC"):pd.Timestamp(b, tz="UTC")]
        a_ = ann(sl)
        era_ok += int(a_ > 0)
        print(f"  {label} {a}..{b}: n={len(sl):>4}  net={a_:+6.2f}%/yr")

    print("\n5. COST AND SIZE (condition 2 and the size diagnostic)")
    port2 = sum(run_asset(s, cost_mult=2.0)[0]["ret"] for s in fd.SYMBOLS)
    r2 = report("2x fees and slippage", port2)
    half = port * 0.5
    print(f"  half size: ret {ann(half):+6.2f}%/yr, MDD {stats.max_dd(half) * 100:.2f}% "
          f"(SR {stats.sharpe(np.asarray(half), PERIODS):+.2f}; scale-invariant by construction)")

    print("\n6. TAIL (condition 7)")
    worst = max(diags[s]["worst_adverse"] for s in fd.SYMBOLS)
    buffer_ = CAPITAL_X - 1.0
    print(f"  worst 1-day adverse perp move while short: {worst * 100:.2f}% of notional")
    print(f"  margin buffer: {buffer_:.2f} = {buffer_ * 100:.0f}% of notional")

    print("\n7. THE BENCHMARK THE GATE REQUIRES (carry-like: passive = same hedge, no timing)")
    bench = sum(run_asset(s, timing=False)[0]["ret"] for s in fd.SYMBOLS)
    rb = report("passive carry (always on)", bench)
    diff = port - bench
    dlo, dhi = stats.block_bootstrap_mean_ci(diff, block=BLOCK, draws=DRAWS, seed=SEED,
                                             periods=PERIODS)
    print(f"  rule - passive: {ann(diff):+.2f}%/yr, CI [{dlo * 100:+.2f}%, {dhi * 100:+.2f}%]")
    print("  the rule's only possible value is its timing overlay; this line is that value")

    print("\n" + "=" * 100)
    print("8. DECISION (conditions 1-7, SPECS_FUNDING section 5)")
    check("1 earns: net>0 and CI low>0", r["ann"] > 0 and r["lo"] > 0,
          f"net={r['ann']:+.2f}%/yr CI_low={r['lo'] * 100:+.2f}%")
    check("2 survives 2x fees+slippage", r2["ann"] > 0 and r2["lo"] > 0,
          f"net(2x)={r2['ann']:+.2f}%/yr CI_low={r2['lo'] * 100:+.2f}%")
    check("3 t_ind > 2 on non-overlapping months", r["t_m"] > 2.0,
          f"t_ind={r['t_m']:+.2f} on {r['n_m']} months")
    check("4 DSR > 0.90 at N=87", (r["s"]["dsr"] or 0) > 0.90,
          f"DSR={(r['s']['dsr'] or 0):.2f}")
    check("5 MDD inside -25%", r["s"]["mdd"] > -0.25, f"MDD={r['s']['mdd'] * 100:.2f}%")
    check("6 positive in >= 2 of 3 eras", era_ok >= 2, f"{era_ok}/3")
    check("7 worst adverse perp move < margin", worst < buffer_,
          f"{worst * 100:.2f}% vs {buffer_ * 100:.0f}%")

    failed = [n for n, ok, _ in CHECKS if not ok]
    print()
    if failed:
        print(f"VERDICT: F1 FAILS - {len(failed)} condition(s) failed: {', '.join(failed)}")
        print("F1 is closed as tested. No retry with a different threshold, size, universe,")
        print("negative-funding arm or venue. See SPECS_FUNDING section 5 discard rule.")
        return 1
    print("VERDICT: F1 PASSES all 7 conditions. It is a carry premium, not an edge, and still")
    print("not deployable from this account; deployment is a venue decision for the reviewer.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
