"""P3 edge test: one preregistered run of `research/alpha/SPECS_P3.md`.

Spec frozen at commit 6aefd27, before this file existed. This script implements it
literally and prints every number the spec asks for, pass/fail per condition, and one
verdict. It does not choose a horizon, a subset, or a weighting after seeing a result.

Nothing here touches MT5 or the account. Research only; the runner stays down.

Run:  python research/alpha/p3_test.py
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data      # noqa: E402
import financing  # noqa: E402
import stats     # noqa: E402

CSV = os.path.join(HERE, "events_p3.csv")

PERIODS_D = 252
SPEC_DSR_TRIALS = 84          # SPECS_P3.md section 8
BLOCK = 10                    # events per bootstrap block
DRAWS = 4000
SEED = 7
H_PRIMARY = 3
HORIZONS = (1, 3, 5)

ERAS = [
    ("E1", "2021-11-07", "2023-06-30"),
    ("E2", "2023-07-01", "2025-02-28"),
    ("E3", "2025-03-01", "2026-10-31"),
]

FLAGS = []


def line(char="-", width=100):
    print(char * width)


def flag(name, ok, detail):
    FLAGS.append((name, bool(ok), detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name:<40} {detail}")


def block_bootstrap_mean(values, block=BLOCK, draws=DRAWS, seed=SEED):
    """95% CI for the MEAN of `values` (event order), resampling contiguous blocks.

    Not annualised: the unit is the caller's unit (bps per event). Block resampling keeps
    the clustering of CPI/NFP/FOMC weeks that iid resampling would destroy.
    """
    r = np.asarray(values, dtype=float)
    r = r[np.isfinite(r)]
    n = len(r)
    if n < block * 3:
        return float("nan"), float("nan")
    nb = n // block
    blocks = r[: nb * block].reshape(nb, block)
    rng = np.random.default_rng(seed)
    out = np.empty(draws)
    for i in range(draws):
        pick = rng.integers(0, nb, nb)
        out[i] = blocks[pick].ravel().mean()
    return tuple(np.percentile(out, [2.5, 97.5]))


def t_naive(x):
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    if len(x) < 3 or x.std(ddof=1) == 0:
        return float("nan")
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))


def to_dt(ts):
    return pd.Timestamp(ts)


def main():
    # ---------------------------------------------------------------- load + assert
    ev = pd.read_csv(CSV, parse_dates=["utc_timestamp"])
    ev = ev.sort_values("utc_timestamp").reset_index(drop=True)
    expected_cols = ["family", "utc_timestamp", "actual", "consensus", "surprise_z",
                     "asset", "ret_1d", "ret_3d", "ret_5d"]
    if list(ev.columns) != expected_cols:
        raise SystemExit(f"schema drift: {list(ev.columns)}")
    if len(ev) != 382:
        raise SystemExit(f"expected 382 usable events, got {len(ev)}")

    ev["surprise"] = ev["actual"] - ev["consensus"]
    trade = ev[ev["surprise"].abs() > 1e-12].copy()
    if len(trade) != 182:
        raise SystemExit(f"SPEC asserts 182 tradeable (nonzero surprise) events, got {len(trade)}")

    panel = data.daily_panel()
    carry, dropped = financing.carry_map()

    print(f"P3 edge test | spec SPECS_P3.md (frozen 6aefd27)")
    print(f"events: {len(ev)} usable -> {len(trade)} tradeable (|surprise| > 0)")
    print(f"panel: {panel.shape[0]} rows x {panel.shape[1]} assets | "
          f"{panel.index.min().date()} -> {panel.index.max().date()}")
    print(f"financing: {len(carry)} mapped assets, {len(dropped)} dropped"
          + (f" ({', '.join(d[0] for d in dropped)})" if dropped else ""))
    print()

    # ---------------------------------------------------------------- integrity: CSV vs panel
    series = {}
    for asset in sorted(trade["asset"].unique()):
        if asset not in panel.columns:
            raise SystemExit(f"panel lacks {asset}")
        s = panel[asset].dropna()
        if not s.index.is_unique:
            raise SystemExit(f"{asset} index not unique")
        series[asset] = s

    mismatches = 0
    for r in trade.itertuples():
        px = series[r.asset]
        day = pd.Timestamp(r.utc_timestamp.date())
        if day not in px.index:
            raise SystemExit(f"event date missing from panel: {r.family} {day.date()}")
        pos = int(px.index.get_loc(day))
        p0 = float(px.iloc[pos])
        for h, col in ((1, "ret_1d"), (3, "ret_3d"), (5, "ret_5d")):
            got = float(px.iloc[pos + h]) / p0 - 1.0
            if abs(got - float(getattr(r, col))) > 1e-9:
                mismatches += 1
    print(f"integrity: recomputed 1/3/5d returns vs events_p3.csv, mismatches={mismatches}")
    if mismatches:
        raise SystemExit("CSV returns do not reproduce from the panel - aborting")
    print()

    # ---------------------------------------------------------------- event table with costs
    def spread_bps(asset):
        return data.COST_BPS[data.UNIVERSE.get(asset, "fx")]

    rows = []
    for r in trade.itertuples():
        px = series[r.asset]
        day = pd.Timestamp(r.utc_timestamp.date())
        pos = int(px.index.get_loc(day))
        d = 1.0 if r.surprise > 0 else -1.0
        cl, cs = carry.get(r.asset, (0.0, 0.0))
        carry_side = cl if d > 0 else cs
        row = {"family": r.family, "asset": r.asset, "d": d,
               "surprise": r.surprise, "entry": day}
        for h in HORIZONS:
            exit_day = px.index[pos + h]
            days = (exit_day - day).days
            gross = d * (float(px.iloc[pos + h]) / float(px.iloc[pos]) - 1.0)
            fin = -carry_side * days / 365.0          # positive = cost
            row[f"gross_{h}"] = gross
            row[f"fin_{h}"] = fin
            row[f"days_{h}"] = days
            row[f"exit_{h}"] = exit_day
            row[f"net_{h}"] = gross - 2.0 * spread_bps(r.asset) / 1e4 - fin
            row[f"net4_{h}"] = gross - 4.0 * spread_bps(r.asset) / 1e4 - fin
        rows.append(row)
    t = pd.DataFrame(rows)

    bps = lambda s: float(np.asarray(s).mean() * 1e4)

    print("cost model per event (base = 2 x per-side spread, plus real swap for days held):")
    for asset in sorted(t["asset"].unique()):
        sub = t[t["asset"] == asset]
        cl, cs = carry.get(asset, (0.0, 0.0))
        print(f"  {asset:<9} spread={2 * spread_bps(asset):>4.1f}bp round trip  "
              f"carry long={cl * 100:>+6.2f}%/yr short={cs * 100:>+6.2f}%/yr  "
              f"events={len(sub):>3}  long={int((sub.d > 0).sum())} short={int((sub.d < 0).sum())}")
    print()

    # ---------------------------------------------------------------- primary
    line("=")
    print("1. PRIMARY  h=3, pooled, equal weight per event, net of spread + financing")
    line("=")
    for h in HORIZONS:
        m = bps(t[f"net_{h}"])
        g = bps(t[f"gross_{h}"])
        c = g - m
        lo, hi = block_bootstrap_mean(t[f"net_{h}"])
        print(f"  h={h}: gross {g:>+7.2f}bp  cost {c:>6.2f}bp  net {m:>+7.2f}bp  "
              f"95% CI [{lo * 1e4:>+7.2f},{hi * 1e4:>+7.2f}]bp  "
              f"t_naive={t_naive(t[f'net_{h}']):>+5.2f}")
    prim = t[f"net_{H_PRIMARY}"]
    lo, hi = block_bootstrap_mean(prim)
    print()

    # ---------------------------------------------------------------- t_ind
    kept = []
    last_pos = {}
    for r in t.sort_values("entry").itertuples():
        px = series[r.asset]
        pos = int(px.index.get_loc(r.entry))
        if r.asset not in last_pos or pos - last_pos[r.asset] >= H_PRIMARY + 1:
            kept.append(r.Index)
            last_pos[r.asset] = pos
    idx = t.loc[kept]
    ti = t_naive(idx[f"net_{H_PRIMARY}"])
    print(f"2. NON-OVERLAPPING subset for t_ind: {len(idx)}/{len(t)} events "
          f"(one per asset per >= {H_PRIMARY + 1} trading-day window)")
    print(f"   mean net h={H_PRIMARY} = {bps(idx[f'net_{H_PRIMARY}']):+.2f} bp")
    print(f"   t_ind = {ti:+.2f}")
    print()

    # ---------------------------------------------------------------- eras
    print("3. ERAS  (mean net h=3, bp per event)")
    era_means = {}
    for name, lo_s, hi_s in ERAS:
        seg = t[(t["entry"] >= lo_s) & (t["entry"] <= hi_s)]
        era_means[name] = bps(seg[f"net_{H_PRIMARY}"]) if len(seg) else float("nan")
        print(f"  {name} {lo_s}..{hi_s}: n={len(seg):>3}  net={era_means[name]:>+7.2f}bp")
    print()

    # ---------------------------------------------------------------- stressed spread
    print("4. STRESS  4 x per-side spread (spread doubled again)")
    ms = bps(t[f"net4_{H_PRIMARY}"])
    print(f"   mean net h={H_PRIMARY} = {ms:+.2f}bp")
    print()

    # ---------------------------------------------------------------- daily series
    daily_ret = panel.pct_change()
    # contributions: (date, asset, d, daily_ret, fin_daily, spread_daily)
    contrib = []
    for r in t.itertuples():
        px = series[r.asset]
        pos = int(px.index.get_loc(r.entry))
        d = r.d
        cl, cs = carry.get(r.asset, (0.0, 0.0))
        carry_side = cl if d > 0 else cs
        fin_daily = -carry_side / 365.0
        spread_daily = 2.0 * spread_bps(r.asset) / 1e4 / H_PRIMARY
        for j in range(1, H_PRIMARY + 1):
            dte = px.index[pos + j]
            if dte not in daily_ret.index:
                continue
            ar = daily_ret.at[dte, r.asset]
            if pd.notna(ar):
                contrib.append((dte, r.asset, d * ar - fin_daily - spread_daily))
    cd = pd.DataFrame(contrib, columns=["date", "asset", "ret"])
    # equal weight across simultaneously active positions
    daily = cd.groupby("date")["ret"].mean().sort_index()
    # reindex onto the panel's trading calendar so zero days are included
    daily = daily.reindex(panel.index[panel.index >= daily.index.min()],
                          fill_value=0.0).dropna()
    print("5. DAILY STRATEGY SERIES (capital-efficiency view; zero when no event is held)")
    d = stats.summarise("P3 event drift", daily, PERIODS_D, n_trials=SPEC_DSR_TRIALS)
    print(f"   n_days={d['n']}  active={int((daily != 0).sum())} "
          f"({(daily != 0).mean() * 100:.0f}% of days)")
    print(f"   SR={d['sr']:+.2f} [{d['lo']:+.2f},{d['hi']:+.2f}]  t={d['t']:+.2f}  "
          f"ret={d['mean_bp'] * PERIODS_D / 100:+.2f}%/yr  vol={d['vol_ann'] * 100:.1f}%  "
          f"mdd={d['mdd'] * 100:.1f}%  DSR(N={SPEC_DSR_TRIALS})={d['dsr']:.2f}")
    print()

    # ---------------------------------------------------------------- family diagnostic
    print("6. FAMILY DIAGNOSTIC (never used to select; shown so it cannot hide)")
    print(f"   {'family':<9}{'n':>4}{'long':>6}{'mean_net_3':>12}{'gross_3':>10}")
    for fam, g in t.groupby("family"):
        print(f"   {fam:<9}{len(g):>4}{int((g.d > 0).sum()):>6}"
              f"{bps(g[f'net_{H_PRIMARY}']):>+12.2f}{bps(g[f'gross_{H_PRIMARY}']):>+10.2f}")
    print()

    # ---------------------------------------------------------------- verdict
    line("=")
    print("7. DECISION (all seven conditions must hold; SPECS_P3.md section 6)")
    line("=")
    m3 = bps(prim)
    flag("1 mean net r3 > 0", m3 > 0, f"{m3:+.2f} bp/event")
    flag("2 bootstrap CI excludes 0", lo > 0, f"[{lo * 1e4:+.2f},{hi * 1e4:+.2f}] bp")
    flag("3 t_ind > 2", ti > 2, f"t_ind={ti:+.2f} on {len(idx)} events")
    m1, m5 = bps(t["net_1"]), bps(t["net_5"])
    flag("4 h=1 and h=5 same sign", (m1 > 0) and (m5 > 0),
         f"h1={m1:+.2f} h5={m5:+.2f} bp")
    flag("5 DSR > 0.90 at N=84", d["dsr"] > 0.90, f"DSR={d['dsr']:.3f}")
    pos_eras = sum(1 for v in era_means.values() if v > 0)
    flag("6 positive in >= 2 of 3 eras", pos_eras >= 2,
         f"{pos_eras}/3 ({', '.join(f'{k}={v:+.1f}' for k, v in era_means.items())})")
    flag("7 survives 4x spread", ms > 0, f"{ms:+.2f} bp/event")

    passed = all(ok for _, ok, _ in FLAGS)
    print()
    if passed:
        print("VERDICT: P3 PASSES all seven. Next: 4 weeks of shadow (D10), then demo 0.25x.")
        print("Not deployed on this backtest. No order-emitting code is added by this test.")
    else:
        print("VERDICT: P3 FAILS. Per SPECS_P3.md section 6 the event family is CLOSED.")
        print('Finding: "no edge found on this account" at the ~0.3%/event resolution the')
        print("sample can measure. No re-parameterisation, no second run.")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
