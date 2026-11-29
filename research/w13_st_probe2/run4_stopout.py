"""run4_stopout.py (research/w13_st_probe2) READ-ONLY.
Step 4 stop-out anatomy for the broker-SL trades -> st_stopout_anatomy.md
"""
import sys, os, datetime as dt
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from collections import Counter
from common import load, arr, t2e

HERE = os.path.dirname(os.path.abspath(__file__))
raw, trades = load()
info = raw["info"]; deals = raw["deals"]

# index deals by position_id -> list
bypos = {}
for d in deals:
    bypos.setdefault(d["position_id"], []).append(d)

DEAL_ENTRY_OUT = 1
REASON = {0: "CLIENT", 1: "MOBILE", 2: "WEB", 3: "EXPERT", 4: "SL", 5: "TP", 6: "SO",
          7: "ROLLOVER", 8: "VMARGIN", 9: "SPLIT"}

def atr_series(a, p=14):
    t = a["time"].astype(np.int64); h = a["high"].astype(float); l = a["low"].astype(float); c = a["close"].astype(float)
    tr = np.empty(len(a)); tr[0] = h[0] - l[0]
    tr[1:] = np.maximum.reduce([h[1:] - l[1:], np.abs(h[1:] - c[:-1]), np.abs(l[1:] - c[:-1])])
    atr = np.full(len(a), np.nan)
    if len(a) < p + 1: return t, atr
    atr[p - 1] = tr[:p].mean()
    for i in range(p, len(a)):
        atr[i] = (atr[i - 1] * (p - 1) + tr[i]) / p
    return t, atr

ATR = {}
for s in set(r["symbol"] for r in trades):
    for tf, sec in (("M15", 900), ("M30", 1800)):
        a = arr(s, tf, raw)
        if a is not None:
            ATR[(s, tf)] = (atr_series(a), sec)

M1 = {}
for s in set(r["symbol"] for r in trades):
    a = arr(s, "M1", raw)
    if a is not None:
        M1[s] = (a["time"].astype(np.int64), a["high"].astype(float), a["low"].astype(float), a["close"].astype(float))

sl_trades = []
for r in trades:
    if (r["exit_reason"] or ""):
        continue  # only unmatched (no log close) can be broker SL
    c = float(r["close_px"]); e = float(r["entry_px"]); fsl = float(r["sl"])
    if abs(c - fsl) / max(abs(e - fsl), 1e-9) < 0.25:
        sl_trades.append(r)
L = []
L.append("Basis: times UTC. MT5 terminal 474167713; deal history pulled read-only. ST = 'SuperTrend Bot v2.2'. Window Aug 17 - Oct 16 2026.")
L.append("")
L.append("# Step 4 - stop-out anatomy")
L.append("")
L.append("Input set: trades with exit_reason containing 'broker SL [INFERRED]': **%d**." % len(sl_trades))
L.append("")

# confirm from deal history
reasons = Counter(); orig = 0; trailed = 0; neither = 0; nofill = 0
times_to_stop = []; dist_m15 = []; dist_m30 = []; reversed_be = 0; nrev = 0
close_delta = []
for r in sl_trades:
    tk = int(r["ticket"]); pos = bypos.get(tk, [])
    outs = [d for d in pos if d["entry"] == DEAL_ENTRY_OUT]
    if not outs:
        nofill += 1; continue
    cd = max(outs, key=lambda d: d["time"])
    reasons[REASON.get(cd["reason"], str(cd["reason"]))] += 1
    px = cd["price"]
    close_delta.append(px - float(r["close_px"]))
    risk = abs(float(r["entry_px"]) - float(r["risk_sl"]))
    tol = 0.05 * risk
    moved = abs(float(r["sl"]) - float(r["risk_sl"])) > tol
    if not moved:
        orig += 1
    elif abs(px - float(r["sl"])) <= tol:
        trailed += 1
    else:
        neither += 1
    times_to_stop.append(float(r["hold_h"]))
    # ATR distances
    o = t2e(r["open_utc"])
    for tf in ("M15", "M30"):
        (t, atrv), sec = ATR[(r["symbol"], tf)]
        i = np.searchsorted(t + sec, o, side="right") - 1  # last bar fully closed before entry
        if 0 <= i < len(atrv) and not np.isnan(atrv[i]) and atrv[i] > 0:
            (dist_m15 if tf == "M15" else dist_m30).append(risk / atrv[i])
    # reversal to entry within 30 min before stop
    T, H, Lo, C = M1[r["symbol"]]; ce = t2e(r["close_utc"])
    w = (T >= ce - 1800) & (T <= ce)
    if w.any():
        nrev += 1
        if (Lo[w] <= float(r["entry_px"])).any() and (H[w] >= float(r["entry_px"])).any():
            reversed_be += 1

L.append("## Confirmation from deal history (closing deal reason of each ticket)")
L.append("")
L.append("| reason | n |")
L.append("|---|---|")
for k, v in reasons.most_common():
    L.append("| %s | %d |" % (k, v))
L.append("| (no closing deal found) | %d |" % nofill)
L.append("")
L.append("Report close price vs closing-deal price: mean diff %+.5f (n=%d)." % (np.mean(close_delta) if close_delta else 0, len(close_delta)))
L.append("")
L.append("## Original-SL vs trailed-SL exit")
L.append("")
L.append("| classification | n |")
L.append("|---|---|")
L.append("| closed at ORIGINAL SL (final sl == risk_sl) | %d |" % orig)
L.append("| SL moved (trailed/BE), closed at the moved SL | %d |" % trailed)
L.append("| SL moved but fill far from both levels (slip/gap) | %d |" % neither)
L.append("")
L.append("Rules: 'moved' iff |final sl - risk_sl| > 5% of risk. `risk_sl`=original SL from ENTRY log; `sl`=final SL from report.")
L.append("")
L.append("## Timing and SL distance")
L.append("")
if times_to_stop:
    L.append("- time entry->stop: mean %.2f h, median %.2f h" % (np.mean(times_to_stop), np.median(times_to_stop)))
L.append("- SL distance in ATR(M15) at entry: n=%d mean %.2f median %.2f" % (len(dist_m15), np.mean(dist_m15) if dist_m15 else 0, np.median(dist_m15) if dist_m15 else 0))
L.append("- SL distance in ATR(M30) at entry: n=%d mean %.2f median %.2f" % (len(dist_m30), np.mean(dist_m30) if dist_m30 else 0, np.median(dist_m30) if dist_m30 else 0))
L.append("")
L.append("## Reversal to entry before stopping")
L.append("")
L.append("- trades with M1 bars in the 30 min before the stop: %d" % nrev)
L.append("- ...that touched the original entry price in that window: **%d (%.1f%%)**" % (reversed_be, 100.0*reversed_be/nrev if nrev else 0))
L.append("")
L.append("Caveat: ATR uses Wilder(14) on the last fully-closed bar before entry; SL fill vs level can slip (classified with 5%-of-risk tolerance).")
open(os.path.join(HERE, "st_stopout_anatomy.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("st_stopout_anatomy.md written; sl_trades=%d" % len(sl_trades))

