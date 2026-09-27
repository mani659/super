"""
Offline replay of the risk guard's cost rule against the real trade ledger.

Answers the only question that matters about the guard before its mode is flipped
to "enforce": does a high spread-to-stop ratio actually mark a bad trade?

Re-runnable after the test week (point it at a fresh ledger) so the day-7 decision
is made on measurement rather than on the premise the guard was built from.

Usage:  python v2_risk_guard_replay.py [ledger.csv]
Writes: backtest_results/v2_risk_guard_replay.txt
"""

import csv
import math
import os
import statistics as st
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "backtest_results", "v2_risk_guard_replay.txt")
THRESHOLD = 0.025
DEFAULT_SPREAD = 0.26

L = []


def p(s=""):
    L.append(s)
    print(s)


def load(path):
    ent, exi = {}, {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            t = (r.get("ticket") or "").strip()
            if not t:
                continue
            ev = (r.get("event") or "").upper()
            try:
                if ev.startswith("ENTRY"):
                    ent[t] = (float(r["price"]), float(r["sl"] or 0),
                              r.get("bot", ""), r.get("symbol", ""),
                              float(r.get("spread_at_event") or 0))
                elif ev.startswith("EXIT"):
                    exi[t] = float(r["pnl_usd"])
            except (TypeError, ValueError):
                continue
    return [(t, ent[t], exi[t]) for t in ent
            if t in exi and ent[t][1] > 0]


def cost(e):
    d = abs(e[0] - e[1])
    return ((e[4] or DEFAULT_SPREAD) / d) if d > 0 else float("inf")


def wr(pl):
    return 100.0 * sum(1 for x in pl if x > 0) / len(pl) if pl else 0.0


def corr(xs, ys):
    if len(xs) < 3:
        return 0.0
    mx, my = st.mean(xs), st.mean(ys)
    num = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    den = math.sqrt(sum((a - mx) ** 2 for a in xs) * sum((b - my) ** 2 for b in ys))
    return num / den if den else 0.0


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        ROOT, "data", "trade_ledger.csv")
    if not os.path.exists(path):
        p(f"FATAL: {path} not found")
        return 1

    pairs = load(path)
    p("=" * 78)
    p("RISK GUARD COST-RULE REPLAY")
    p("=" * 78)
    p(f"ledger            : {path}")
    p(f"ENTRY->EXIT pairs : {len(pairs)}")
    p(f"cost threshold    : {100*THRESHOLD:.2f}% of risk unit")
    p()

    if not pairs:
        p("no matched pairs — nothing to test")
        return 1

    # ── the premise test ────────────────────────────────────────────────────
    p("TEST 1 — does cost ratio predict P&L?  (the guard's entire premise)")
    p(f"{'cost bucket':>14} {'n':>5} {'mean $/tr':>11} {'WR':>8}")
    p("-" * 42)
    for lo, hi in ((0, .005), (.005, .01), (.01, .025), (.025, .05),
                   (.05, .10), (.10, 1e9)):
        s = [pl for _, e, pl in pairs if lo < cost(e) <= hi]
        if len(s) < 5:
            continue
        label = f"{100*lo:.1f}-{100*hi:.1f}%" if hi < 1e9 else f"{100*lo:.1f}%+"
        p(f"{label:>14} {len(s):>5} {st.mean(s):>11.3f} {wr(s):>7.1f}%")

    xs = [cost(e) for _, e, _ in pairs]
    ys = [pl for _, _, pl in pairs]
    r_all = corr(xs, ys)
    p()
    p(f"  correlation(cost_frac, pnl) ALL  : {r_all:+.3f}   (n={len(xs)})")

    gold = [(t, e, pl) for t, e, pl in pairs if e[3] == "XAUUSDm"]
    r_gold = corr([cost(e) for _, e, _ in gold], [pl for _, _, pl in gold])
    p(f"  correlation(cost_frac, pnl) GOLD : {r_gold:+.3f}   (n={len(gold)})")
    p()
    if r_all > 0.1 or r_gold > 0.1:
        p("  VERDICT: the premise is REFUTED in this book — higher cost-of-stop")
        p("  cohorts did BETTER, not worse. A tighter threshold would cut the")
        p("  good trades. Do not tighten max_cost_fraction.")
    elif r_all < -0.1:
        p("  VERDICT: the premise holds in this book — cost ratio does mark")
        p("  worse trades, so tighten with care but the direction is supported.")
    else:
        p("  VERDICT: no usable relationship. The ratio is not a selector;")
        p("  treat enforce mode as 'switch off the specific bot it fires on',")
        p("  not as a general cost filter.")
    p()
    p("  Read TEST 2 with this in mind: if a profitable bot appears in the veto")
    p("  column, enforce mode is REMOVING PROFIT, however good the average looks.")

    # ── what enforce would actually do ──────────────────────────────────────
    p()
    p("TEST 2 — what mode=enforce would actually remove")
    p()
    p("  Two different questions, and they can disagree:")
    p("    avg quality : does removing the cohort RAISE mean $/trade?  (rank)")
    p("    total $     : does removing it raise the SUM of the book?  (money)")
    p("  A guard can improve average quality while destroying total profit, if the")
    p("  cohort it removes was profitable. Both are reported.")
    p()
    p(f"{'bot':7} {'n':>5} {'veto n':>7} {'veto%':>7} {'veto $/tr':>10} "
      f"{'keep $/tr':>10} {'d total $':>11} {'avg':>6} {'money':>7}")
    p("-" * 80)
    for bot in ("GHOST", "ST", "CAB", "ALL"):
        sel = [(t, e, pl) for t, e, pl in pairs if bot == "ALL" or e[2] == bot]
        if not sel:
            continue
        v = [pl for _, e, pl in sel if cost(e) > THRESHOLD]
        k = [pl for _, e, pl in sel if cost(e) <= THRESHOLD]
        d_total = -sum(v)          # P&L the book loses by not taking the cohort
        avg_tag = "better" if (st.mean(v) if v else 0) < (st.mean(k) if k else 0) \
            else "worse"
        money_tag = "saves" if d_total > 0 else "costs"
        share = 100.0 * len(v) / len(sel)
        p(f"{bot:7} {len(sel):>5} {len(v):>7} {share:>6.1f}% "
          f"{st.mean(v) if v else 0:>10.3f} {st.mean(k) if k else 0:>10.3f} "
          f"{d_total:>11.2f} {avg_tag:>6} {money_tag:>7}")

    p()
    p("TEST 3 — cohorts the guard must NOT touch (gold, where it was measured)")
    for bot in ("CAB", "ST", "GHOST"):
        sel = [(t, e, pl) for t, e, pl in gold if e[2] == bot]
        if not sel:
            p(f"  {bot:6} n=0  (no matched gold pairs — its verdict rests on the "
              f"broker export, not this ledger)")
            continue
        v = [pl for _, e, pl in sel if cost(e) > THRESHOLD]
        p(f"  {bot:6} n={len(sel):>4}  median stop ${st.median([abs(e[0]-e[1]) for _, e, _ in sel]):>8.2f}  "
          f"median cost {100*st.median([cost(e) for _, e, _ in sel]):>5.2f}%  "
          f"would-veto {len(v)}")

    p()
    p("=" * 78)
    p("DAY-7 RULE: flip to enforce only if the vetoed set is essentially all GHOST.")
    p("If ST or CAB appear here, the threshold is selecting the wrong cohort and")
    p("the guard must stay in log mode.")
    p("=" * 78)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print(f"\nwritten: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
