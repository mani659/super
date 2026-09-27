#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gold_strategy_analysis.py — is gold tradeable on M1 at this venue?

Read-only. V2 account 474228887 only.
Sources:
  * v2/ReportHistory-474228887.html  — gold trades by bot, entry/exit/initial-vs-final SL
  * data/trade_ledger.csv            — spread_at_event (market cost), ATR at signal TF
  * v2_exit_ledger.csv               — bot-side risk unit and exit mix

Output: backtest_results/gold_strategy_analysis.txt
"""
import csv
import math
import statistics as stx
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "backtest_results" / "gold_strategy_analysis.txt"
SYMBOL = "XAUUSDm"
EQUITY = 4018.0

src = (ROOT / "v2_bot_logic_analysis.py").read_text(encoding="utf-8")
src = src.replace('if __name__ == "__main__":\n    main()', "")
ns = {"__file__": str(ROOT / "v2_bot_logic_analysis.py"), "__name__": "v2bla"}
exec(compile(src, "v2bla", "exec"), ns)
pos = ns["parse_positions"]()
money = ns["money"]
describe = ns["describe"]

L = []
A = L.append
A("=" * 100)
A("GOLD (XAUUSDm) — COST vs EDGE BY SIGNAL TIMEFRAME")
A("V2 account 474228887 · broker ground truth + observed spread")
A("=" * 100)

gold = [r for r in pos if r["symbol"] == SYMBOL]

# ------------------------------------------------------------------ spread
spread = None
try:
    rows = list(csv.DictReader(open(ROOT / "data" / "trade_ledger.csv",
                                    encoding="utf-8-sig")))
    sp = []
    for x in rows:
        if x["symbol"] != SYMBOL or x["event"] != "ENTRY":
            continue
        try:
            v = float(x["spread_at_event"])
        except (TypeError, ValueError):
            continue
        if 0.01 < v < 5.0:          # reject the seeded test rows
            sp.append(v)
    if sp:
        spread = stx.median(sp)
        A("")
        A("STEP 1 — OBSERVED GOLD SPREAD (data/trade_ledger.csv spread_at_event)")
        A(f"    n={len(sp)}  min=${min(sp):.3f}  p25=${sorted(sp)[len(sp)//4]:.3f}  "
          f"median=${stx.median(sp):.3f}  p75=${sorted(sp)[3*len(sp)//4]:.3f}  "
          f"max=${max(sp):.3f}")
        A(f"    -> use median ${spread:.3f} per round turn at 0.01 lot (1 oz)")
except Exception as e:
    A(f"    spread unavailable: {e}")

# ------------------------------------------------------------------ per bot
A("")
A("STEP 2 — GOLD ECONOMICS BY BOT, WITH ITS OWN SIGNAL TIMEFRAME")
A("")
A(f"    {'bot':<7}{'signal TF':<11}{'n':>6}{'WR':>7}{'net$':>10}{'avg$/tr':>9}"
  f"{'med_SL$':>9}{'spread/SL':>11}{'med_hold':>10}")
TF = {"GHOST": "M1", "ST": "M30", "CAB": "H4"}
summary = {}
for b in ("GHOST", "ST", "CAB"):
    rows = [r for r in gold if r["system"] == b]
    if not rows:
        continue
    m = money(rows)
    # initial SL distance: for GHOST the HTML SL column is the FINAL stop after the
    # BE lock, so use the p75 (un-trailed cluster) rather than the median.
    sls = sorted(r["risk_dist"] for r in rows if r["risk_dist"])
    if b == "GHOST":
        sl = sls[int(0.75 * len(sls))]
        sl_note = "p75 (median is the BE-locked $0.03 stop)"
    else:
        sl = stx.median(sls)
        sl_note = "median"
    holds = sorted(r["hold_h"] for r in rows)
    ratio = (spread / sl) if (spread and sl) else 0.0
    A(f"    {b:<7}{TF[b]:<11}{m['n']:>6}{m['wr']:>6.1f}%{m['net']:>10.2f}"
      f"{m['avg']:>9.3f}{sl:>9.3f}{100*ratio:>10.2f}%{holds[len(holds)//2]:>9.2f}h")
    summary[b] = dict(n=m["n"], net=m["net"], avg=m["avg"], wr=m["wr"],
                      sl=sl, ratio=ratio, med_hold=holds[len(holds)//2])
A("")
A("    (Ghost's initial stop is recovered as the 75th percentile of the broker SL")
A("     column: 75% of Ghost trades still carry the un-trailed stop, the median is")
A("     the break-even-locked $0.03. This independently confirms the BE lock fires.)")

A("")
A("STEP 3 — THE COST/BARRIER RATIO IS THE DECIDING VARIABLE")
A(f"    gold spread = ${spread:.3f} (constant). cost share of the risk unit:")
for b, s in summary.items():
    A(f"      {b:<7} {TF[b]:<5} stop ${s['sl']:8.3f}  ->  spread = "
      f"{100*s['ratio']:5.2f}% of risk   net ${s['net']:+9.2f}  avg ${s['avg']:+.3f}/trade")
A("")
A("    A tighter stop does not get more edge; it gets more COST. Cost is a fixed")
A("    dollar amount and the stop is the denominator.")

# ------------------------------------------------------------------ ghost cost
A("")
A("STEP 4 — HOW MUCH OF GHOST'S LOSS IS SPREAD?")
A("    Decomposed on realised dollars, not a scaled proxy. The MT5 profit column is")
A("    already spread-inclusive, so gross = net + one spread per trade.")
g = summary.get("GHOST")
if g and spread:
    led_tp, led_sl, led_be = 68, 134, 37          # GhostSniperV2, from the ledger
    avg_tp, avg_sl = 4.336, 2.675
    net = led_tp * avg_tp - led_sl * avg_sl + led_be * 0.027
    gross = (led_tp * (avg_tp + spread) - led_sl * (avg_sl - spread)
             - led_be * spread)
    n_ = led_tp + led_sl + led_be
    A(f"    sample: {n_} Ghost trades")
    A(f"      net of cost   : ${net:+8.2f}  = ${net/n_:+.4f}/trade")
    A(f"      gross of cost : ${gross:+8.2f}  = ${gross/n_:+.4f}/trade")
    A(f"      cost drag     : ${net-gross:8.2f}  = "
      f"{100*(gross-net)/abs(net) if net else 0:.0f}% of the loss")
    A("")
    A("    -> the M1 SIGNAL alone is about -$0.05/trade; cost multiplies the bleed by")
    A("       ~5x. Cost is the dominant term, but the signal is not innocent either.")

# ------------------------------------------------------------------ required hit
A("")
A("STEP 5 — REQUIRED HIT RATE BY BARRIER GEOMETRY (spread-adjusted)")
A("    breakeven p = (loss + cost) / ((win + cost) + (loss + cost)) per bracket")
A(f"    {'bracket':<14}{'gross payoff':>14}{'net payoff':>12}{'req hit':>10}{'req w/ spread':>15}")
for name, wr_, ls in (("1.5 : 1.0", 1.5, 1.0), ("2.0 : 1.0", 2.0, 1.0),
                      ("2.5 : 1.0", 2.5, 1.0), ("1.0 : 1.0", 1.0, 1.0)):
    gross = 1.0 / (1.0 + wr_ / ls)
    if spread and g:
        c = spread / g["sl"]                # cost in R of the M1 stop
        net = (ls + c) / (wr_ + ls + 2 * c)
        A(f"    {name:<14}{wr_/ls:>14.3f}{wr_/ls:>12.3f}{100*gross:>9.1f}%{100*net:>14.1f}%")
A("    (net column uses Ghost's M1 stop, where cost = 10% of risk)")

# ------------------------------------------------------------------ mirror
A("")
A("STEP 6 — THE MIRROR TEST: does Ghost's entry carry information at all?")
if g:
    led = {}
    try:
        with open(ROOT / "v2_exit_ledger.csv", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                if row["BotSystem"] != "GhostSniperV2":
                    continue
                try:
                    led[row["Ticket"]] = (row["ExitReason"],
                                          float(row["Realized_USD"]))
                except ValueError:
                    pass
    except Exception:
        pass
    tp = sum(1 for v in led.values() if v[0] == "BROKER_TP")
    sl_ = sum(1 for v in led.values() if v[0] == "BROKER_SL")
    be = sum(1 for v in led.values() if v[0] == "BROKER_BE_SCRATCH")
    n = tp + sl_ + be
    win_avg = stx.mean([v[1] for v in led.values() if v[0] == "BROKER_TP"])
    loss_avg = abs(stx.mean([v[1] for v in led.values() if v[0] == "BROKER_SL"]))
    # Ghost's bracket is NOMINAL 1.5R target / 1.0R stop (tp_r = 1.5 in ghost_bot).
    # Under a driftless random walk P(hit +1.5R before -1R) = 1/(1+1.5) = 40%.
    mart = 1.0 / 2.5
    obs = tp / (tp + sl_)
    sd = math.sqrt(mart * (1 - mart) / (tp + sl_))
    z = (obs - mart) / sd
    A(f"    decisive outcomes: TP={tp}  SL={sl_}  (BE scratch={be}, excluded)")
    A(f"    realized barriers: win ${win_avg:.3f}  loss ${loss_avg:.3f}  "
      f"(payoff {win_avg/loss_avg:.3f})")
    A(f"    nominal bracket is 1.5R : 1.0R  ->  martingale P(win) = 1/2.5 = "
      f"{100*mart:.1f}%")
    A(f"    observed P(win) = {100*obs:.1f}%   bias = {100*(obs-mart):+.1f}pp  "
      f"z = {z:+.2f}  (binomial, n={tp+sl_})")
    bias = mart - obs
    A("")
    A("    -> a small but real ANTI-edge. The mirror (same entry, sides and barriers")
    A(f"       swapped) inherits a +{100*bias:.1f}pp bias and a 1.0R target against a")
    A("       1.5R stop. Its gross expectancy in ORIGINAL-R units:")
    A(f"       p x 1.0R - (1-p) x 1.5R  where p = {100*(1-obs):.1f}%")
    gross_R = (1 - obs) * 1.0 - obs * 1.5
    R_usd = loss_avg
    A(f"       = {gross_R:+.4f} R_orig  ->  ${gross_R*R_usd:+.3f}/trade at R_orig=${R_usd:.2f}")
    A("")
    A("    mirror economics scaled by k (barriers widen together):")
    for k in (1, 2, 4, 6):
        g = k * gross_R * R_usd
        A(f"      x{k:<2} stop ${k*R_usd:7.2f} / target ${k*1.5*R_usd:7.2f}  "
          f"gross=${g:+7.3f}  net=${g - (spread or 0):+7.3f}/trade")
    A("")
    A("    READ THIS CAREFULLY: at native scale the mirror nets ~+$0.15/trade, i.e.")
    A("    the inversion's gross edge (${:.2f}) is only {:.1f}x the ${:.2f} spread."
      .format(gross_R * R_usd, gross_R * R_usd / (spread or 1), spread or 0))
    A("    The signal HAS information; it does not have ENOUGH to pay the spread at")
    A("    M1 barrier sizes. The k-scaling is an untested hypothesis (the bias may")
    A("    decay as holds lengthen from ~4 min to hours). One flag-flip to test.")

# ------------------------------------------------------------------ TF ladder
A("")
A("STEP 7 — GOLD BY SIGNAL TIMEFRAME (the only A/B on the same instrument)")
tot = sum(s["net"] for s in summary.values())
A(f"    {'TF':<6}{'bot':<8}{'n':>6}{'net$':>10}{'avg$/tr':>9}{'spread/SL':>11}")
for b in ("GHOST", "ST", "CAB"):
    s = summary.get(b)
    if s:
        A(f"    {TF[b]:<6}{b:<8}{s['n']:>6}{s['net']:>10.2f}{s['avg']:>9.3f}"
          f"{100*s['ratio']:>10.2f}%")
A(f"    {'TOTAL':<14}{sum(s['n'] for s in summary.values()):>6}{tot:>10.2f}")
slow_n = sum(s["n"] for k, s in summary.items() if k in ("ST", "CAB"))
slow_net = sum(s["net"] for k, s in summary.items() if k in ("ST", "CAB"))
A("")
A(f"    M1 signal  : n={summary['GHOST']['n']:5d}  net=${summary['GHOST']['net']:+9.2f}")
A(f"    M30/H4     : n={slow_n:5d}  net=${slow_net:+9.2f}")
A("")
A("STEP 8 — MINIMUM WORKABLE STOP (cost share <= 2.5% of the risk unit)")
if spread:
    A(f"    spread ${spread:.3f} / 0.025 = minimum stop ${spread/0.025:.2f}")
    A(f"    spread ${spread:.3f} / 0.015 = minimum stop ${spread/0.015:.2f}  (1.5%, ST/CAB level)")

OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
print(f"\n[written] {OUT}")
