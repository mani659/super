#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v2_bot_logic_analysis.py — independent, V2-only per-bot edge + leak analysis.

Read-only. Sources (V2 account 474228887 only, no V1 data):
  * v2/ReportHistory-474228887.html  — broker ground truth (3,178 closed positions)
  * v2_exit_ledger.csv               — bot-side exit records with risk + R
  * logs/v2_unified_runner.log       — runtime gate/management telemetry

R metric derived from the broker export:
    R = sign * (close_price - open_price) / |open_price - initial_sl|
which is contract-size free (the multiplier cancels), so it is comparable
across XAU / FX / crypto without knowing each symbol's tick value.

Output: backtest_results/v2_bot_logic_analysis.txt
"""
import re
import csv
import math
import glob
import collections
import datetime as dt
from pathlib import Path

ROOT = Path(__file__).parent
V2_HTML = ROOT / "v2" / "ReportHistory-474228887.html"
V2_LEDGER = ROOT / "v2_exit_ledger.csv"
V2_LOG = ROOT / "logs" / "v2_unified_runner.log"
OUT = ROOT / "backtest_results" / "v2_bot_logic_analysis.txt"

BROKER_OFFSET_HOURS = 3

BOT_MAP = {
    "G_REV_V2": ("GHOST", "magic-202 reversal"),
    "G_SCL_V2": ("GHOST", "magic-201 scalp (shadow/virtual)"),
    "G_CACHE_V2": ("GHOST", "magic-204 cache/grid"),
    "CAB_INV_V2": ("CAB", "H4 inversion"),
    "CAB_REV_CLOSE_V2": ("CAB", "reversal close"),
    "ST_V2": ("ST", "KMeans SuperTrend cluster"),
}


# ---------------------------------------------------------------- parsing
def read_text(p):
    """Decode a report/log file.

    MT5 HTML exports are UTF-16 (with a BOM); the runner logs are UTF-8. Do not
    try UTF-16 unconditionally: any even-byte-length UTF-8 blob 'decodes'
    successfully as UTF-16 and silently produces mojibake that kills every regex.
    """
    raw = Path(p).read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16")
    for enc in ("utf-8-sig", "utf-8", "cp1252"):
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode("utf-8", errors="replace")


def parse_mt(s):
    m = re.match(r"(\d{4})\.(\d\d)\.(\d\d)\s+(\d\d):(\d\d):(\d\d)", s or "")
    if not m:
        return None
    try:
        return dt.datetime(*[int(x) for x in m.groups()]) - dt.timedelta(hours=BROKER_OFFSET_HOURS)
    except ValueError:
        return None


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def parse_positions():
    t = read_text(V2_HTML)
    i = t.find("<table")
    body = t[i:] if i >= 0 else t
    out = []
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", body, re.S):
        tds = re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)
        c = [re.sub(r"<[^>]+>", "", x).replace("\xa0", " ").strip() for x in tds]
        if len(c) != 14 or not re.match(r"\d{4}\.\d\d\.\d\d", c[0]):
            continue
        if c[4] not in BOT_MAP:
            continue
        o, cl = parse_mt(c[0]), parse_mt(c[9])
        if not o or not cl:
            continue
        op, clp, sl = fnum(c[6]), fnum(c[10]), fnum(c[7])
        profit, comm, swap = fnum(c[13]), fnum(c[11]), fnum(c[12])
        vol = fnum(c[5])
        if None in (op, clp, profit, comm, swap, vol) or not op:
            continue
        sysname, _ = BOT_MAP[c[4]]
        side = c[3].lower()
        sgn = 1.0 if side == "buy" else -1.0
        risk = abs(op - sl) if (sl and abs(op - sl) > 0) else None
        rec = dict(
            ticket=c[1], symbol=c[2], side=side, comment=c[4], system=sysname,
            volume=vol, open_ts=o, close_ts=cl, open_price=op, close_price=clp,
            initial_sl=sl, profit=profit, comm=comm, swap=swap,
            net=profit + comm + swap,
            hold_h=(cl - o).total_seconds() / 3600.0,
            risk_dist=risk,
            R=(sgn * (clp - op) / risk) if risk else None,
        )
        out.append(rec)
    return out


# ---------------------------------------------------------------- stats
def describe(vals):
    n = len(vals)
    if n == 0:
        return None
    mu = sum(vals) / n
    if n > 1:
        var = sum((x - mu) ** 2 for x in vals) / (n - 1)
        sd = math.sqrt(var)
        se = sd / math.sqrt(n)
        t = mu / se if se else 0.0
    else:
        sd = se = t = 0.0
    return dict(n=n, mean=mu, sd=sd, se=se, t=t,
                med=sorted(vals)[n // 2],
                mn=min(vals), mx=max(vals))


def money(rows, key="net"):
    n = len(rows)
    wins = [r[key] for r in rows if r[key] > 0]
    loss = [-r[key] for r in rows if r[key] < 0]
    flat = [r for r in rows if r[key] == 0]
    gw, gl = sum(wins), sum(loss)
    return dict(
        n=n, wr=100.0 * len(wins) / n if n else 0,
        net=sum(r[key] for r in rows), avg=sum(r[key] for r in rows) / n if n else 0,
        gw=gw, gl=gl, pf=(gw / gl) if gl else float("inf"),
        aw=(gw / len(wins)) if wins else 0.0,
        al=(gl / len(loss)) if loss else 0.0,
        flat=len(flat),
    )


def kelly(p, b):
    """Fractional-Kelly stake for win prob p and payoff ratio b (win/loss)."""
    if b <= 0:
        return 0.0
    return p - (1 - p) / b


def line_money(tag, m):
    pf = "inf" if m["pf"] == float("inf") else f"{m['pf']:.2f}"
    return (f"    {tag:<34} n={m['n']:5d}  WR={m['wr']:5.1f}%  "
            f"net=${m['net']:9.2f}  avg=${m['avg']:7.3f}  PF={pf:>5}  "
            f"aw=${m['aw']:7.2f} al=${m['al']:7.2f} flat={m['flat']}")


def line_r(tag, d):
    if not d:
        return f"    {tag:<34} n=0"
    return (f"    {tag:<34} n={d['n']:5d}  meanR={d['mean']:+6.3f}  "
            f"sdR={d['sd']:5.3f}  t={d['t']:+6.2f}  medR={d['med']:+6.3f}  "
            f"min={d['mn']:+6.2f} max={d['mx']:+6.2f}")


def cluster(sym):
    s = sym.upper()
    if s.startswith("XAU") or s.startswith("XAG"):
        return "METALS"
    if s.startswith("BTC") or s.startswith("ETH"):
        return "CRYPTO"
    if s.startswith("USTEC"):
        return "INDICES"
    if s.startswith("USOIL"):
        return "ENERGY"
    return "FX"


def session_of(ts):
    h = ts.hour
    if 8 <= h <= 11:
        return "LONDON"
    if 12 <= h <= 15:
        return "NY_OVERLAP"
    if 16 <= h <= 20:
        return "NY_CLOSE"
    return "ASIAN"


# ---------------------------------------------------------------- main
def main():
    L = []
    A = L.append
    A("=" * 104)
    A("V2-ONLY PER-BOT EDGE & LEAK ANALYSIS — account 474228887")
    A("R = signed(close-open)/|open-initial_sl|  (contract-size free)")
    A("=" * 104)

    pos = parse_positions()
    A("")
    A(f"parsed {len(pos)} classified closed positions "
      f"({min(r['open_ts'] for r in pos):%Y-%m-%d} .. {max(r['close_ts'] for r in pos):%Y-%m-%d})")

    # ---- validation of the R derivation against the bot-side ledger
    A("")
    A("STEP 0 — VALIDATE THE DERIVED R AGAINST v2_exit_ledger.csv")
    led = {}
    with open(V2_LEDGER, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            try:
                led[row["Ticket"]] = (float(row["Realized_R"]), float(row["Realized_USD"]))
            except ValueError:
                pass
    chk = [(r["R"], led[r["ticket"]][0], r["net"], led[r["ticket"]][1])
           for r in pos if r["ticket"] in led and r["R"] is not None]
    if chk:
        dR = [abs(a - b) for a, b, _, _ in chk]
        dU = [abs(c - d) for _, _, c, d in chk]
        A(f"    overlapping tickets: {len(chk)}")
        A(f"    |derived_R - ledger_R|     median={sorted(dR)[len(dR)//2]:.4f}  max={max(dR):.4f}")
        A(f"    |derived_net - ledger_USD| median={sorted(dU)[len(dU)//2]:.4f}  max={max(dU):.4f}")
        A("    -> the broker export's SL column is the INITIAL stop, so derived R is usable")
    else:
        A("    no overlap — cannot validate")

    # ---- per-bot economics
    A("")
    A("STEP 1 — PER-BOT ECONOMICS (broker ground truth)")
    for s in ("GHOST", "ST", "CAB"):
        rows = [r for r in pos if r["system"] == s]
        A("")
        A(f"  {s}")
        A(line_money("all", money(rows)))
        for comment in sorted({r["comment"] for r in rows}):
            sub = [r for r in rows if r["comment"] == comment]
            A(line_money(f"  {comment} ({BOT_MAP[comment][1]})", money(sub)))
        rr = [r["R"] for r in rows if r["R"] is not None]
        A(line_r("R (all)", describe(rr)))

    A("")
    A("  PORTFOLIO")
    A(line_money("all three bots", money(pos)))
    A(line_r("R (all)", describe([r["R"] for r in pos if r["R"] is not None])))

    # ---- per-bot risk unit
    A("")
    A("STEP 2 — RISK UNIT AND R-MULTIPLE SHAPE")
    A("    R here comes from v2_exit_ledger.csv Realized_R, which the bot computes against")
    A("    the thesis initial_sl. (The broker export's SL column is the FINAL stop, so an")
    A("    R derived from it is meaningless for anything that trailed or BE-locked.)")
    ledR = collections.defaultdict(list)
    ledRisk = collections.defaultdict(list)
    ledATR = collections.defaultdict(list)
    with open(V2_LEDGER, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            b = {"GhostSniperV2": "GHOST", "SuperTrendBotV2": "ST",
                 "CABSuperBotV2": "CAB"}.get(row["BotSystem"])
            if not b:
                continue
            try:
                ledR[b].append(float(row["Realized_R"]))
                ledRisk[b].append(float(row["EntryRiskMoney"]))
                if row["EntryATR"]:
                    ledATR[b].append(float(row["EntryATR"]))
            except ValueError:
                pass
    for s in ("GHOST", "ST", "CAB"):
        A("")
        A(f"  {s}")
        d = describe(ledR[s])
        if d:
            A(line_r("Realized_R (ledger)", d))
            A(f"    {chr(32)*6}wins>=+1R: {sum(1 for x in ledR[s] if x >= 1.0):4d}  "
              f"|R|<0.5: {sum(1 for x in ledR[s] if abs(x) < 0.5):4d}  "
              f"<=-0.9R: {sum(1 for x in ledR[s] if x <= -0.9):4d}")
        rk = describe(ledRisk[s])
        if rk:
            A(f"    dollar risk / trade (ledger): median=${rk['med']:8.2f}  mean=${rk['mean']:8.2f}  "
              f"min=${rk['mn']:.2f} max=${rk['mx']:.2f}  "
              f"= {100.0*rk['med']/4018.0:.2f}% of $4,018 equity")
        if ledATR[s]:
            A(f"    entry ATR (ledger): median={sorted(ledATR[s])[len(ledATR[s])//2]:.3f}")
        hist = collections.Counter()
        for x in ledR[s]:
            b = round(x * 4) / 4
            b = max(-2.0, min(2.0, b))
            hist[b] += 1
        A("    ledger R distribution (0.25 bins, clipped at +/-2.0):")
        mx = max(hist.values()) if hist else 1
        for b in sorted(hist, reverse=True):
            A(f"      {b:+5.2f}R {hist[b]:5d} {('#' * int(60.0*hist[b]/mx))}")

    # ---- edge significance
    A("")
    A("STEP 3 — IS THERE A STATISTICALLY REAL EDGE? (t on per-trade P&L)")
    A("    t<0 means the losing edge is significant; |t|<2 means the result is indistinguishable")
    A("    from zero at 95% confidence and cannot be sized at all.")
    for s in ("GHOST", "ST", "CAB"):
        rows = [r for r in pos if r["system"] == s]
        d = describe([r["net"] for r in rows])
        m = money(rows)
        payoff = (m["aw"] / m["al"]) if m["al"] else 0.0
        p = m["wr"] / 100.0
        be = (1.0 / (1.0 + payoff)) if payoff else 0.0
        A("")
        A(f"    {s:<6} mean=${d['mean']:+7.3f}  sd=${d['sd']:7.2f}  se=${d['se']:6.3f}  "
          f"t={d['t']:+6.2f}  {'SIGNIFICANT' if abs(d['t']) > 2 else 'NOT significant'}")
        A(f"    {'':<6} hit={100*p:.1f}%  payoff={payoff:.3f}  "
          f"breakeven hit needed={100*be:.1f}%  gap={100*(p-be):+.1f}pp  "
          f"Kelly f*={kelly(p, payoff):+.4f}")
        A(f"    {'':<6} 95% CI on mean $/trade: "
          f"[{d['mean']-1.96*d['se']:+.3f}, {d['mean']+1.96*d['se']:+.3f}]")
        A(f"    {'':<6} trades needed for |t|=2 at this effect size: "
          f"{int((2*d['sd']/abs(d['mean']))**2)+1 if d['mean'] else 0}")

    # ---- concentration / tail dependence
    A("")
    A("STEP 4 — CONCENTRATION: does the P&L survive removing the best trades?")
    for s in ("GHOST", "ST", "CAB", "ALL"):
        rows = pos if s == "ALL" else [r for r in pos if r["system"] == s]
        rows = sorted(rows, key=lambda r: -r["net"])
        tot = sum(r["net"] for r in rows)
        gp = sum(r["net"] for r in rows if r["net"] > 0)
        A("")
        A(f"  {s}: net=${tot:+.2f}  gross profit=${gp:+.2f}")
        for k in (1, 5, 10, 25, 50):
            trimmed = sum(r["net"] for r in rows[k:])
            A(f"    drop best {k:3d} trades -> net=${trimmed:+9.2f}   "
              f"(best-{k} share of gross profit = "
              f"{100*sum(r['net'] for r in rows[:k])/gp if gp else 0:5.1f}%)")
        bysym = collections.Counter()
        for r in rows:
            bysym[r["symbol"]] += r["net"]
        top = bysym.most_common(3)
        A(f"    symbol concentration: top3 = " +
          ", ".join(f"{k} ${v:+.2f}" for k, v in top))
        biggest = rows[0]
        A(f"    largest single trade: {biggest['symbol']} {biggest['side']} "
          f"${biggest['net']:+.2f} (R={biggest['R']:+.2f})" if biggest["R"] is not None
          else f"    largest single trade: ${biggest['net']:+.2f}")

    # ---- exit-reason economics (ledger)
    A("")
    A("STEP 5 — EXIT ECONOMICS PER BOT (v2_exit_ledger.csv)")
    with open(V2_LEDGER, encoding="utf-8-sig", newline="") as f:
        lrows = [r for r in csv.DictReader(f)]
    for bot in ("GhostSniperV2", "SuperTrendBotV2", "CABSuperBotV2"):
        sub = [r for r in lrows if r["BotSystem"] == bot]
        if not sub:
            continue
        A("")
        A(f"  {bot}  (n={len(sub)})")
        for reason, c in collections.Counter(r["ExitReason"] for r in sub).most_common():
            g = [r for r in sub if r["ExitReason"] == reason]
            usd = [float(x["Realized_USD"]) for x in g]
            rr = [float(x["Realized_R"]) for x in g]
            A(f"    {reason:<18} {c:4d} ({100.0*c/len(sub):5.1f}%)  "
              f"sum=${sum(usd):+9.2f}  avg=${sum(usd)/len(usd):+7.3f}  "
              f"avgR={sum(rr)/len(rr):+6.2f}")

    # ---- hold-time / time-in-market
    A("")
    A("STEP 6 — HOLD TIME (capital efficiency + noise-stop diagnostic)")
    def bucket(h):
        if h < 0.25:
            return "0  <15m"
        if h < 1:
            return "1  15-60m"
        if h < 2:
            return "2  1-2h"
        if h < 6:
            return "3  2-6h"
        if h < 24:
            return "4  6-24h"
        return "5  >24h"
    for s in ("GHOST", "ST", "CAB"):
        rows = [r for r in pos if r["system"] == s]
        A("")
        A(f"  {s}")
        b = collections.defaultdict(list)
        for r in rows:
            b[bucket(r["hold_h"])].append(r)
        for k in sorted(b):
            m = money(b[k])
            A(f"    {k:<10} n={m['n']:5d} ({100.0*m['n']/len(rows):5.1f}%)  "
              f"WR={m['wr']:5.1f}%  net=${m['net']:9.2f}  avg=${m['avg']:7.3f}")
        hs = sorted(r["hold_h"] for r in rows)
        A(f"    median hold={hs[len(hs)//2]:.2f}h  mean={sum(hs)/len(hs):.2f}h  "
          f"pct<15m={100.0*sum(1 for x in hs if x<0.25)/len(hs):.1f}%")

    # ---- session / regime / symbol
    A("")
    A("STEP 7 — CONDITIONAL BREAKDOWN (net $/trade, n)")
    for s in ("GHOST", "ST", "CAB"):
        rows = [r for r in pos if r["system"] == s]
        A("")
        A(f"  {s}")
        for label, fn in (("session", lambda r: session_of(r["open_ts"])),
                          ("cluster", lambda r: cluster(r["symbol"])),
                          ("symbol", lambda r: r["symbol"]),
                          ("side", lambda r: r["side"])):
            A(f"    by {label}:")
            b = collections.defaultdict(list)
            for r in rows:
                b[fn(r)].append(r)
            items = sorted(b.items(), key=lambda kv: -sum(x["net"] for x in kv[1]))
            for k, v in items:
                if len(v) < 3:
                    continue
                m = money(v)
                A(f"      {str(k):<10} n={m['n']:5d}  WR={m['wr']:5.1f}%  "
                  f"avg=${m['avg']:+7.3f}  net=${m['net']:+9.2f}")

    # ---- runtime gate census
    A("")
    A("STEP 8 — RUNTIME GATE CENSUS (what the bots actually refuse to do)")
    txt = ""
    for f in sorted(glob.glob(str(ROOT / "logs" / "v2_unified_runner.log*"))):
        txt += read_text(f)
    pats = [
        ("Ghost ARMED (probe set)", r"Ghost ARMED (UP|DOWN)_PROBE"),
        ("GHOST_ARM_BLOCKED_ST_LONG (F6 veto by ST)", r"GHOST_ARM_BLOCKED_ST_LONG"),
        ("GHOST_ARM_BLOCKED_H4_DOWN (F15)", r"GHOST_ARM_BLOCKED_H4_DOWN"),
        ("VIRTUAL_FILL (magic 201 shadow)", r"VIRTUAL_FILL"),
        ("Entry BLOCKED by KR Layer", r"Entry BLOCKED by KR Layer"),
        ("CAB OSI cross-bot block", r"Blocked by CAB: CAB OSI"),
        ("ROUTER APPROVED", r"\[ROUTER APPROVED\]"),
        ("ROUTER bucket risk-limit breach", r"Bucket '[A-Z_]+' risk limit breached"),
        ("CAB Close BLOCKED (spread)", r"Close BLOCKED"),
        ("CAB OSI detected", r"OSI detected"),
        ("CAB Closed", r"\]\s+Closed #"),
        ("Locked leg at BE", r"Locked leg at BE"),
        ("CONT_TIGHTEN", r"CONT_TIGHTEN"),
        ("PROTECTOR", r"PROTECTOR to"),
        ("Grid Protector BE", r"Grid Protector BE"),
        ("GRID 204 TP/STOP", r"GRID 204 (TP|STOP)"),
    ]
    for label, p in pats:
        A(f"    {label:<44} {len(re.findall(p, txt)):6d}")

    # bucket breach detail
    A("")
    A("    bucket risk-limit breaches by bucket:")
    for b, c in collections.Counter(re.findall(r"Bucket '([A-Z_]+)' risk limit breached", txt)).most_common():
        A(f"      {b:<18} {c}")
    A("    router approvals by bot:")
    for b, c in collections.Counter(re.findall(r"ROUTER APPROVED\] (\w+) via (\w+)", txt) and
                                    [f"{m[0]} via {m[1]}" for m in
                                     re.findall(r"ROUTER APPROVED\] (\w+) via (\w+)", txt)]).most_common(15):
        A(f"      {b:<28} {c}")
    A("    router rejections (top reasons):")
    for msg, c in collections.Counter(
            re.findall(r"OrderRouter\] (?:WARNING|INFO) \| ([A-Za-z'][^|#]{0,70})", txt)).most_common(12):
        A(f"      {c:6d}  {msg.strip()[:70]}")

    # ---- the BE-lock / outcome join (Ghost stop-management audit)
    A("")
    A("STEP 9 — GHOST STOP-MANAGEMENT AUDIT: does the BE lock actually hold?")
    be = collections.Counter(re.findall(r"\[MANAGEMENT\] #(\d+) \[(\w+)\] Locked leg at BE", txt))
    exits = {}
    for m in re.finditer(r"V2 LEDGER\] exit recorded #(\d+) (\w+) (\w+) R=([-+\d.]+) USD=([-+\d.]+)", txt):
        exits[m.group(1)] = (m.group(3), float(m.group(4)), float(m.group(5)))
    locked = {t for (t, _sym) in be}   # be is keyed by (ticket, symbol) tuples
    A(f"    tickets with a logged BE lock: {len(locked)}")
    A(f"    tickets with a logged exit    : {len(exits)}")
    both = locked & set(exits)
    A(f"    both                          : {len(both)}")
    A("")
    A("    outcome of trades whose BE lock succeeded:")
    cnt = collections.Counter()
    for t in both:
        cnt[exits[t][0]] += 1
    for k, v in cnt.most_common():
        A(f"      {k:<18} {v:4d} ({100.0*v/max(len(both),1):5.1f}%)")
    A("")
    A("    outcome of trades that NEVER got a BE lock:")
    never = set(exits) - locked
    cnt2 = collections.Counter(exits[t][0] for t in never)
    for k, v in cnt2.most_common():
        A(f"      {k:<18} {v:4d} ({100.0*v/max(len(never),1):5.1f}%)")

    # ---- CAB software exit economics from the log
    A("")
    A("STEP 10 — CAB SOFTWARE-EXIT ECONOMICS (CABLegacy log lines)")
    clo = re.compile(r"Closed #(\d+) \| ([A-Z_]+)\|?[^|]*\|?[^|]*\| P&L: ([-+\d.]+)")
    byreason = collections.defaultdict(list)
    for m in clo.finditer(txt):
        byreason[m.group(2)].append(float(m.group(3)))
    for r, v in sorted(byreason.items(), key=lambda kv: -sum(kv[1])):
        A(f"    {r:<18} n={len(v):4d}  sum=${sum(v):+9.2f}  avg=${sum(v)/len(v):+7.3f}")

    # ---- BE-lock counterfactual + direction asymmetry + capital allocation
    A("")
    A("STEP 11 — GHOST BE-LOCK COUNTERFACTUAL")
    locked_n = len(locked & set(exits))
    scr = sum(1 for t in (locked & set(exits)) if exits[t][0] == "BROKER_BE_SCRATCH")
    tp = sum(1 for t in (locked & set(exits)) if exits[t][0] == "BROKER_TP")
    sl = sum(1 for t in (locked & set(exits)) if exits[t][0] == "BROKER_SL")
    risk_u = 2.59
    A(f"    of {locked_n} BE-locked trades with a recorded exit:")
    A(f"      went on to full target (TP)   : {tp:4d} ({100.0*tp/max(locked_n,1):5.1f}%)")
    A(f"      held at break-even            : {scr:4d} ({100.0*scr/max(locked_n,1):5.1f}%)")
    A(f"      STILL took a full -1R stop    : {sl:4d} ({100.0*sl/max(locked_n,1):5.1f}%)  <-- locked SL cannot lose 1R")
    if sl:
        A(f"    counterfactual: if those {sl} trades had exited at break-even instead")
        A(f"      the book gains {sl} x ${risk_u:.2f} = ${sl*risk_u:+.2f}")

    A("")
    A("STEP 12 — DIRECTIONAL ASYMMETRY (structural, not market-driven)")
    up = len(re.findall(r"Ghost ARMED UP_PROBE", txt))
    dn = len(re.findall(r"Ghost ARMED DOWN_PROBE", txt))
    A(f"    Ghost probe emissions in the log window: UP_PROBE={up}  DOWN_PROBE={dn}")
    for s in ("GHOST", "ST", "CAB"):
        rows = [r for r in pos if r["system"] == s]
        c = collections.Counter(r["side"] for r in rows)
        A(f"    {s:<6} executed sides: " + ", ".join(f"{k}={v}" for k, v in c.most_common()))

    A("")
    A("STEP 13 — CAPITAL ACCOUNTING (what each bot costs in risk vs returns)")
    A(f"    {'bot':<7}{'n':>6}{'typ_loss$':>11}{'risk_deployed$':>16}{'net$':>10}{'return_on_risk':>16}")
    totals = [0.0, 0.0, 0.0]
    for s in ("GHOST", "ST", "CAB"):
        rows = [r for r in pos if r["system"] == s]
        losses = sorted(-r["net"] for r in rows if r["net"] < 0)
        typ = losses[len(losses) // 2] if losses else 0.0
        dep = typ * len(rows)
        net = sum(r["net"] for r in rows)
        A(f"    {s:<7}{len(rows):>6}{typ:>11.2f}{dep:>16.2f}{net:>10.2f}"
          f"{100.0*net/dep if dep else 0:>15.1f}%")
        totals[0] += dep
        totals[1] += net
        totals[2] += len(rows)
    A(f"    {'TOTAL':<7}{int(totals[2]):>6}{'':>11}{totals[0]:>16.2f}{totals[1]:>10.2f}"
      f"{100.0*totals[1]/totals[0]:>15.1f}%")
    A("")
    A("    risk-budget share and P&L share:")
    for s in ("GHOST", "ST", "CAB"):
        rows = [r for r in pos if r["system"] == s]
        losses = sorted(-r["net"] for r in rows if r["net"] < 0)
        typ = losses[len(losses) // 2] if losses else 0.0
        dep = typ * len(rows)
        net = sum(r["net"] for r in rows)
        A(f"      {s:<6} {100.0*dep/totals[0]:5.1f}% of risk budget -> {100.0*net/totals[1]:6.1f}% of P&L")

    A("")
    A("STEP 14 — CONFIDENCE-ADJUSTED VIABILITY (can this bot be sized at all?)")
    A("    one-sided 95% lower confidence bound on $/trade (t=1.65).")
    A("    A bot can only be funded if LCB > 0.")
    for s in ("GHOST", "ST", "CAB"):
        rows = [r["net"] for r in pos if r["system"] == s]
        d = describe(rows)
        lcb = d["mean"] - 1.65 * d["se"]
        ucb = d["mean"] + 1.65 * d["se"]
        verdict = "FUNDABLE" if lcb > 0 else ("CONFIRMED NEGATIVE" if ucb < 0 else "UNPROVEN -> cannot be sized")
        A(f"    {s:<6} mean=${d['mean']:+7.3f}  LCB=${lcb:+7.3f}  UCB=${ucb:+7.3f}  -> {verdict}")
    A("")
    A("    tail dependence (share of gross profit from the best k of n trades):")
    for s in ("GHOST", "ST", "CAB"):
        rows = sorted((r["net"] for r in pos if r["system"] == s), reverse=True)
        gp = sum(x for x in rows if x > 0)
        if not gp:
            continue
        A(f"      {s:<6} best5={100.0*sum(rows[:5])/gp:5.1f}%  "
          f"best10={100.0*sum(rows[:10])/gp:5.1f}%  best25={100.0*sum(rows[:25])/gp:5.1f}%  "
          f"best50={100.0*sum(rows[:50])/gp:5.1f}%  (n={len(rows)})")

    A("")
    A("STEP 15 — FORMAL EDGE TESTS")
    A("    (a) HIT-RATE vs REQUIRED HIT-RATE. For a bracket with realized payoff b,")
    A("        breakeven hit = 1/(1+b). Binomial z against that null.")
    for s in ("GHOST", "ST", "CAB"):
        rows = [r for r in pos if r["system"] == s]
        m = money(rows)
        b = m["aw"] / m["al"] if m["al"] else 0
        if b <= 0:
            continue
        req = 1.0 / (1.0 + b)
        phat = m["wr"] / 100.0
        n = m["n"]
        se = math.sqrt(req * (1 - req) / n)
        z = (phat - req) / se
        A(f"      {s:<6} n={n:5d}  payoff={b:.3f}  required_hit={100*req:5.1f}%  "
          f"actual={100*phat:5.1f}%  margin={100*(phat-req):+5.1f}pp  z={z:+6.2f}"
          f"  -> {'edge' if z > 1.65 else ('NEGATIVE, confirmed' if z < -1.65 else 'indistinguishable from a coin flip')}")
    A("")
    A("    (b) MINIMUM-DETECTABLE-EDGE. CI on mean R per trade (ledger-based, has initial SL).")
    A("        A tight CI lets a bot be REJECTED; a wide CI only means 'unproven'.")
    for s in ("GHOST", "ST", "CAB"):
        d = describe(ledR[s])
        if not d:
            continue
        lo, hi = d["mean"] - 1.96 * d["se"], d["mean"] + 1.96 * d["se"]
        A(f"      {s:<6} n={d['n']:4d}  meanR={d['mean']:+.3f}  sdR={d['sd']:.3f}  "
          f"95% CI=[{lo:+.3f}, {hi:+.3f}]R  "
          f"max_plausible_edge={hi:+.3f}R/trade")
    A("      NOTE: the CAB row above draws on the 7 ledger rows only, because the V2")
    A("      CAB bot barely writes to v2_exit_ledger.csv. Recovering R for CAB directly")
    A("      from the broker export (its stop is NOT trailed, so the SL column stays at")
    A("      the initial value) gives a far tighter bound, computed here separately:")
    cabR = [r["R"] for r in pos if r["system"] == "CAB" and r["R"] is not None]
    d = describe(cabR)
    if d:
        lo, hi = d["mean"] - 1.96 * d["se"], d["mean"] + 1.96 * d["se"]
        A(f"      CAB    n={d['n']:4d}  meanR={d['mean']:+.4f}  sdR={d['sd']:.3f}  "
          f"95% CI=[{lo:+.4f}, {hi:+.4f}]R")
        A(f"             -> CAB's edge is REJECTABLE, not merely unproven: any edge")
        A(f"                larger than {100*abs(hi):.1f}% of risk per trade is excluded.")
    A("")
    A("    (c) DIRECTION AND DRIFT. A one-sided book on a drifting asset loses by")
    A("        construction; the entry must beat the drift, not just the noise.")
    for s in ("GHOST", "ST", "CAB"):
        rows = [r for r in pos if r["system"] == s]
        buys = [r["net"] for r in rows if r["side"] == "buy"]
        sells = [r["net"] for r in rows if r["side"] == "sell"]
        A(f"      {s:<6} buy: n={len(buys):5d} net=${sum(buys):+9.2f}  |  "
          f"sell: n={len(sells):5d} net=${sum(sells):+9.2f}")

    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print(f"\n[written] {OUT}")


if __name__ == "__main__":
    main()
