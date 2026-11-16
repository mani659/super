"""P3B: out-of-sample test of the h=1 event reversal (SPECS_P3B.md, frozen before this file).

One hypothesis, one horizon, data the hypothesis has never seen (2016-11-06 -> 2021-10-31).
Implements SPECS_P3B.md literally. Prints every number and one verdict.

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

CSV = os.path.join(HERE, "events_p3_pre2021.csv")

PERIODS_D = 252
SPEC_DSR_TRIALS = 86          # SPECS_P3B.md section 8
BLOCK = 10
DRAWS = 4000
SEED = 7
H = 1                          # the only horizon
MIN_ECON_BP = 5.0              # condition 6.1

ERAS = [
    ("E1", "2016-11-06", "2018-06-30"),
    ("E2", "2018-07-01", "2020-02-29"),
    ("E3", "2020-03-01", "2021-10-31"),
]

# Real release slots by family. UK CPI legitimately spans the ONS 09:30 -> 07:00 move.
ALLOWED = {
    "FOMC": {(18, 0), (19, 0)},
    "ECB": {(11, 45), (12, 15), (12, 45), (13, 15)},
    "BoE": {(6, 0), (7, 0), (11, 0), (12, 0)},
    "RBA": {(3, 30), (4, 30)},
    "US_CPI": {(12, 30), (13, 30)},
    "NFP": {(12, 30), (13, 30)},
    "EA_HICP": {(9, 0), (10, 0)},
    "UK_CPI": {(6, 0), (7, 0), (8, 30), (9, 30)},
}

FLAGS = []


def line(char="-", width=100):
    print(char * width)


def flag(name, ok, detail):
    FLAGS.append((name, bool(ok), detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name:<42} {detail}")


def block_bootstrap_mean(values, block=BLOCK, draws=DRAWS, seed=SEED):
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


def bps(s):
    return float(np.asarray(s).mean() * 1e4)


def main():
    ev = pd.read_csv(CSV, parse_dates=["utc_timestamp"]).sort_values("utc_timestamp")
    ev = ev.reset_index(drop=True)
    expected = ["family", "utc_timestamp", "actual", "consensus", "surprise_z",
                "asset", "ret_1d", "ret_3d", "ret_5d"]
    if list(ev.columns) != expected:
        raise SystemExit(f"schema drift: {list(ev.columns)}")
    if len(ev) != 394:
        raise SystemExit(f"expected 394 usable pre-2021 events, got {len(ev)}")

    ev["surprise"] = ev["actual"] - ev["consensus"]
    trade = ev[ev["surprise"].abs() > 1e-12].copy()
    if len(trade) != 171:
        raise SystemExit(f"expected 171 tradeable events, got {len(trade)}")

    panel = data.daily_panel()
    carry, dropped = financing.carry_map()

    print("P3B out-of-sample reversal | SPECS_P3B.md (frozen before this run)")
    print("window: 2016-11-06 -> 2021-10-31 | hypothesis from 2021-2026, tested only here")
    print(f"events: {len(ev)} usable -> {len(trade)} tradeable (|surprise| > 0)")
    print(f"panel: {panel.shape[0]} rows | {panel.index.min().date()} -> {panel.index.max().date()}")
    print()

    # ---- structural validation WITHOUT looking at returns ----
    bad = []
    for r in trade.itertuples():
        hm = (r.utc_timestamp.hour, r.utc_timestamp.minute)
        if hm not in ALLOWED[r.family]:
            bad.append(f"{r.family} {r.utc_timestamp} {hm}")
    print(f"release-slot validation: {len(trade) - len(bad)}/{len(trade)} tradeable events on "
          f"real slots")
    if bad:
        print("  OFF-SLOT (aborting, no return computed):")
        for b in bad[:20]:
            print("   " + b)
        return 2
    print()
    print(f"  {'family':<9}{'tradeable':>10}{'slots (UTC)'}")
    for fam, g in trade.groupby("family"):
        print(f"  {fam:<9}{len(g):>10}  {sorted(g.utc_timestamp.dt.strftime('%H:%M').unique())}")
    print()

    # ---- integrity: CSV returns reproduce from the panel ----
    series = {}
    for asset in sorted(trade["asset"].unique()):
        s = panel[asset].dropna()
        if not s.index.is_unique:
            raise SystemExit(f"{asset} index not unique")
        series[asset] = s

    mism = 0
    for r in trade.itertuples():
        px = series[r.asset]
        day = pd.Timestamp(r.utc_timestamp.date())
        pos = int(px.index.get_loc(day))
        got = float(px.iloc[pos + 1]) / float(px.iloc[pos]) - 1.0
        if abs(got - float(r.ret_1d)) > 1e-9:
            mism += 1
    print(f"integrity: recomputed ret_1d vs CSV, mismatches={mism}")
    if mism:
        raise SystemExit("CSV returns do not reproduce from the panel - aborting")
    print()

    # ---- event returns, reversal direction ----
    def spread_bps(a):
        return data.COST_BPS[data.UNIVERSE.get(a, "fx")]

    rows = []
    for r in trade.itertuples():
        px = series[r.asset]
        day = pd.Timestamp(r.utc_timestamp.date())
        pos = int(px.index.get_loc(day))
        d = -1.0 if r.surprise > 0 else 1.0          # REVERSAL of the surprise
        cl, cs = carry.get(r.asset, (0.0, 0.0))
        carry_side = cl if d > 0 else cs
        exit_day = px.index[pos + H]
        days = (exit_day - day).days
        gross = d * (float(px.iloc[pos + H]) / float(px.iloc[pos]) - 1.0)
        fin = -carry_side * days / 365.0
        rows.append({
            "family": r.family, "asset": r.asset, "d": d, "entry": day,
            "gross": gross, "fin": fin,
            "net": gross - 2.0 * spread_bps(r.asset) / 1e4 - fin,
            "net4": gross - 4.0 * spread_bps(r.asset) / 1e4 - fin,
        })
    t = pd.DataFrame(rows)

    # ---- primary ----
    line("=")
    print("1. PRIMARY  h=1, reversal direction, net of spread + financing")
    line("=")
    lo, hi = block_bootstrap_mean(t["net"])
    print(f"   gross {bps(t['gross']):+.2f}bp   cost {bps(t['gross']) - bps(t['net']):.2f}bp   "
          f"net {bps(t['net']):+.2f}bp   95% CI [{lo * 1e4:+.2f},{hi * 1e4:+.2f}]bp   "
          f"t_naive={t_naive(t['net']):+.2f}")
    print()

    # ---- t_ind ----
    kept, last_pos = [], {}
    for r in t.sort_values("entry").itertuples():
        pos = int(series[r.asset].index.get_loc(r.entry))
        if r.asset not in last_pos or pos - last_pos[r.asset] >= H + 1:
            kept.append(r.Index)
            last_pos[r.asset] = pos
    idx = t.loc[kept]
    ti = t_naive(idx["net"])
    print(f"2. NON-OVERLAPPING subset: {len(idx)}/{len(t)} events "
          f"(one per asset per >= {H + 1} trading-day window)")
    print(f"   mean net = {bps(idx['net']):+.2f}bp   t_ind = {ti:+.2f}")
    print()

    # ---- eras ----
    print("3. ERAS (mean net, bp per event)")
    em = {}
    for name, lo_s, hi_s in ERAS:
        seg = t[(t["entry"] >= lo_s) & (t["entry"] <= hi_s)]
        em[name] = bps(seg["net"]) if len(seg) else float("nan")
        print(f"   {name} {lo_s}..{hi_s}: n={len(seg):>3}  net={em[name]:+.2f}bp")
    print()

    # ---- stressed spread ----
    print(f"4. STRESS 4 x per-side spread: mean net = {bps(t['net4']):+.2f}bp")
    print()

    # ---- daily series ----
    daily_ret = panel.pct_change()
    contrib = []
    for r in t.itertuples():
        px = series[r.asset]
        pos = int(px.index.get_loc(r.entry))
        d = r.d
        cl, cs = carry.get(r.asset, (0.0, 0.0))
        carry_side = cl if d > 0 else cs
        fin_daily = -carry_side / 365.0
        spread_daily = 2.0 * spread_bps(r.asset) / 1e4
        dte = px.index[pos + H]
        ar = daily_ret.at[dte, r.asset] if dte in daily_ret.index else np.nan
        if pd.notna(ar):
            contrib.append((dte, r.asset, d * ar - fin_daily - spread_daily))
    cd = pd.DataFrame(contrib, columns=["date", "asset", "ret"])
    daily = cd.groupby("date")["ret"].mean().sort_index()
    daily = daily.reindex(panel.index[panel.index >= daily.index.min()], fill_value=0.0).dropna()
    dsum = stats.summarise("P3B reversal", daily, PERIODS_D, n_trials=SPEC_DSR_TRIALS)
    print("5. DAILY SERIES")
    print(f"   n_days={dsum['n']} active={int((daily != 0).sum())} "
          f"({(daily != 0).mean() * 100:.0f}%)  SR={dsum['sr']:+.2f} "
          f"[{dsum['lo']:+.2f},{dsum['hi']:+.2f}]  t={dsum['t']:+.2f}  "
          f"ret={dsum['mean_bp'] * PERIODS_D / 100:+.2f}%/yr  vol={dsum['vol_ann'] * 100:.1f}%  "
          f"mdd={dsum['mdd'] * 100:.1f}%  DSR(N={SPEC_DSR_TRIALS})={dsum['dsr']:.2f}")
    print()

    # ---- diagnostics (never used for the decision) ----
    print("6. DIAGNOSTICS (not used for the decision)")
    nocovid = t[~((t["entry"] >= "2020-03-01") & (t["entry"] <= "2020-04-30"))]
    print(f"   excluding 2020-03/04: n={len(nocovid)} mean net={bps(nocovid['net']):+.2f}bp")
    print(f"   {'family':<9}{'n':>4}{'long':>6}{'mean_net':>10}{'gross':>9}")
    for fam, g in t.groupby("family"):
        print(f"   {fam:<9}{len(g):>4}{int((g.d > 0).sum()):>6}"
              f"{bps(g['net']):>+10.2f}{bps(g['gross']):>+9.2f}")
    print()

    # ---- verdict ----
    line("=")
    print("7. DECISION (all six conditions; SPECS_P3B.md section 6)")
    line("=")
    m = bps(t["net"])
    flag("1 mean net > +5 bp/event", m > MIN_ECON_BP, f"{m:+.2f} bp")
    flag("2 bootstrap CI excludes 0", lo > 0, f"[{lo * 1e4:+.2f},{hi * 1e4:+.2f}] bp")
    flag("3 t_ind > 2", ti > 2, f"t_ind={ti:+.2f} on {len(idx)} events")
    flag("4 DSR > 0.90 at N=86", dsum["dsr"] > 0.90, f"DSR={dsum['dsr']:.3f}")
    pos_eras = sum(1 for v in em.values() if v > 0)
    flag("5 positive in >= 2 of 3 eras", pos_eras >= 2,
         f"{pos_eras}/3 ({', '.join(f'{k}={v:+.1f}' for k, v in em.items())})")
    flag("6 survives 4x spread", bps(t["net4"]) > 0, f"{bps(t['net4']):+.2f} bp")

    passed = all(ok for _, ok, _ in FLAGS)
    print()
    if passed:
        print("VERDICT: P3B PASSES. The reversal survives out of sample.")
        print("Next: 4 weeks of shadow (D10), then demo at 0.25x. Not live on a backtest.")
    else:
        print("VERDICT: P3B FAILS. The event-reversal avenue is CLOSED; no re-run on another")
        print("window, asset or horizon. Next is a different question, decided separately.")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
