#!/usr/bin/env python3
"""
build_w10_extract.py — W10 end-of-week extract (Sep 22-26 2026), V1 only.
========================================================================
Mirrors w9_extract/ layout (w9 pointers: w9_summary.md,
v1_w9_trade_analysis.md, ghost202_w9.csv, ghost_armed_w9.csv,
supertrend_symbol_w9.csv, cab_summary/equity/health/session/
fire_quality/heartbeats/logging_verification) plus W10-specific
files for the five Sep 22-23 research-session changes:
  ghost_liquidity_gate_w10.md, st_holdtime_w10.md, cab_ob_shadow_w10.md

Run from Super/:  python build_w10_extract.py [--out w10_extract]

Needs: MetaTrader5 package + V1 terminal. Read-only (history_deals_get,
account_info). Log windows are whatever rotations retain — coverage gaps
are reported, not hidden.
"""

import argparse
import csv
import glob
import os
import re
import statistics
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timedelta

V1_TERMINAL = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
W_START = datetime(2026, 9, 22)
W_END = datetime(2026, 9, 27)   # exclusive (covers Fri close + Sat)
FIX_DATE = datetime(2026, 9, 23)
ST_MAGICS = [101234, 201567, 301890, 401213, 402213, 403213, 404213,
             405213, 406213, 407213, 408213]


def session_of(hour):
    if 8 <= hour <= 11:
        return "LONDON"
    if 12 <= hour <= 15:
        return "NY_OVERLAP"
    if 16 <= hour <= 20:
        return "NY_CLOSE"
    return "ASIAN"


# All file/MT5 timestamps share one wall-clock domain that runs UTC+3.
# Proven two independent ways: (a) GHOST_ARM_BLOCKED_SESSION lines
# (session=NY_OVERLAP by get_session on utcnow) appear at log hours
# 15-18 = UTC 12-15; (b) audit ARMED session column matches
# session_of(stamped_hour - 3) on 1869/1869 rows (50.8% at -0h).
# Session classification therefore MUST subtract 3h first.
UTC_OFFSET = 3


def session_of_utc(wall_hour):
    return session_of((wall_hour - UTC_OFFSET) % 24)


def parse_ts(s):
    for fmt in ("%Y-%m-%d %H:%M:%S,%f", "%Y-%m-%d %H:%M:%S.%f",
                "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(s.strip(), fmt)
        except (ValueError, AttributeError):
            continue
    return None


def iter_log_lines(pattern):
    for fp in sorted(glob.glob(pattern)):
        try:
            with open(fp, encoding="utf-8", errors="replace") as f:
                for line in f:
                    yield line
        except Exception:
            pass


def rotations_oldest_first(pattern):
    """Rotation files oldest-first (by mtime): .5,.4,...current.
    glob sort is newest-first; chronological tails need mtime order."""
    fps = sorted(glob.glob(pattern))
    try:
        fps.sort(key=lambda p: os.path.getmtime(p))
    except Exception:
        pass
    return fps


def iter_log_lines_chrono(pattern):
    for fp in rotations_oldest_first(pattern):
        try:
            with open(fp, encoding="utf-8", errors="replace") as f:
                for line in f:
                    yield line
        except Exception:
            pass


def in_window(ts):
    return ts is not None and W_START <= ts < W_END


# ── MT5 ─────────────────────────────────────────────────────────────────────
def fetch_mt5():
    import MetaTrader5 as mt5
    if not mt5.initialize(path=V1_TERMINAL, timeout=15000):
        raise RuntimeError("MT5 initialize failed")
    try:
        info = mt5.account_info()
        equity = round(float(info.equity), 2) if info else None
        balance = round(float(info.balance), 2) if info else None
        deals = mt5.history_deals_get(datetime(2026, 9, 15), W_END)
        return equity, balance, deals
    finally:
        try:
            mt5.shutdown()
        except Exception:
            pass


def pair_positions(deals):
    entries, exits = {}, []
    for d in deals:
        if d.entry == 0:
            entries[d.position_id] = {
                "open_time": datetime.fromtimestamp(int(d.time)),
                "type": int(d.type), "symbol": d.symbol,
                "magic": int(d.magic),
                "open_price": float(d.price)}
        elif d.entry == 1:
            exits.append(d)
    positions = []
    for d in exits:
        e = entries.get(d.position_id)
        if e is None:
            continue
        ct = datetime.fromtimestamp(int(d.time))
        if not in_window(ct):
            continue
        hold = (ct - e["open_time"]).total_seconds() / 60.0
        positions.append({
            "symbol": e["symbol"], "magic": e["magic"],
            "direction": "BUY" if e["type"] == 0 else "SELL",
            "open_time": e["open_time"], "close_time": ct,
            "open_price": e["open_price"],
            "close_price": float(d.price),
            "profit": float(d.profit) + float(d.swap) + float(d.commission),
            "hold_min": round(hold, 1)})
    return positions


# ── audit CSV ───────────────────────────────────────────────────────────────
AUDIT_HEADER = ["timestamp", "session", "event_type", "price", "spread",
                "latency_ms", "magic", "leg_type", "side", "sl", "tp",
                "comment", "atr_at_fill", "grid_step_used",
                "probe_direction", "conviction_at_fill", "adx_at_fill",
                "regime_at_fill", "gate_201", "gate_202",
                "h4_direction_at_arm", "kr_regime_at_arm"]


def load_audit():
    armed, fills202, fills204 = [], [], []
    with open("sniper_v51_live_audit.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            ts = parse_ts(r.get("timestamp", ""))
            if not in_window(ts):
                continue
            et = r.get("event_type", "")
            if et == "ARMED":
                armed.append(r)
            elif et == "ORDER_FILL_V51":
                if r.get("magic") == "202":
                    fills202.append(r)
                elif r.get("magic") == "204":
                    fills204.append(r)
    return armed, fills202, fills204


# ── main ────────────────────────────────────────────────────────────────────
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="w10_extract")
    args = ap.parse_args()
    out = args.out
    os.makedirs(out, exist_ok=True)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    equity, balance, deals = fetch_mt5()
    positions = pair_positions(deals)
    ghost = [p for p in positions if p["magic"] == 202]
    st = [p for p in positions if p["magic"] in ST_MAGICS]
    cab = [p for p in positions if p["magic"] == 999555]
    ustec = [p for p in positions if p["magic"] == 404213]
    armed, fills202, fills204 = load_audit()

    def stats(rows):
        if not rows:
            return {"n": 0}
        pr = [r["profit"] for r in rows]
        w = sum(1 for x in pr if x > 0)
        by = defaultdict(list)
        for r in rows:
            by[r["direction"]].append(r["profit"])
        d = {"n": len(rows), "wr": round(w / len(rows) * 100, 1),
             "pnl": round(sum(pr), 2),
             "avg": round(sum(pr) / len(pr), 3)}
        for side in ("BUY", "SELL"):
            v = by.get(side, [])
            d[side] = {"n": len(v),
                       "wr": round(sum(1 for x in v if x > 0) / len(v) * 100, 1) if v else 0.0,
                       "avg": round(sum(v) / len(v), 3) if v else 0.0}
        return d

    def by_symbol(rows):
        out_d = {}
        for r in rows:
            out_d.setdefault(r["symbol"], []).append(r)
        return {s: stats(v) for s, v in out_d.items()}

    g, s, c = stats(ghost), stats(st), stats(cab)
    gs, ss, cs = by_symbol(ghost), by_symbol(st), by_symbol(cab)

    # ghost sessions by TRUE UTC open hour (wall clock is UTC+3)
    gsess = defaultdict(list)
    for p in ghost:
        gsess[session_of_utc(p["open_time"].hour)].append(p["profit"])

    # ST hold-time cohorts
    holds = [p["hold_min"] for p in st]
    over = [p for p in st if p["hold_min"] >= 120]
    post = [p for p in st if p["close_time"] >= FIX_DATE]
    post_over = [p for p in post if p["hold_min"] >= 120]

    # ── log greps (retained window only) ──
    liq_pass = liq_block = tp_m15 = tp_fluid = sess_block = 0
    m15_tp_lines = 0
    sess_hours = Counter()
    pass_gaps, block_gaps = [], []
    fireq = Counter()
    for line in iter_log_lines("logs/unified_runner.log*"):
        ts = parse_ts(line[:23]) if len(line) > 23 else None
        if "GHOST_LIQ_GATE_PASS" in line:
            liq_pass += 1
            m = re.search(r"gap=(-?[\d.]+)", line)
            if m:
                pass_gaps.append(float(m.group(1)))
        elif "GHOST_LIQ_GATE_BLOCK" in line:
            liq_block += 1
            m = re.search(r"gap=(-?[\d.]+)", line)
            if m:
                block_gaps.append(float(m.group(1)))
        elif "GHOST_TP_DECISION" in line:
            if "M15_POOL" in line:
                tp_m15 += 1
            else:
                tp_fluid += 1
        elif "GHOST_ARM_BLOCKED_SESSION" in line:
            sess_block += 1
            if ts:
                sess_hours[(ts.hour - UTC_OFFSET) % 24] += 1
        elif "M15_TP_TARGET" in line:
            m15_tp_lines += 1
        elif "GHOST_FIRE_QUALITY" in line:
            m = re.search(r"committed_reversal_bars=(\d+)/3", line)
            fireq[m.group(1) if m else "?"] += 1
    # coverage span (chronological: oldest rotation first)
    cov_first = cov_last = None
    for line in iter_log_lines_chrono("logs/unified_runner.log*"):
        ts = parse_ts(line[:23]) if len(line) > 23 else None
        if ts:
            if cov_first is None:
                cov_first = ts
            cov_last = ts

    hb, cb_n, dead_n, starts = [], 0, 0, []
    for line in iter_log_lines_chrono("logs/unified_runner.log*"):
        if "Heartbeat OK" in line:
            hb.append(line.strip())
        if "CIRCUIT BREAKER TRIPPED" in line:
            cb_n += 1
        if "DEAD THREADS" in line:
            dead_n += 1
        if "Ghost Hunter thread starting" in line or "RUNNER_START" in line:
            ts = parse_ts(line[:23]) if len(line) > 23 else None
            if ts:
                starts.append(str(ts))

    # ST per-symbol log events (retained window)
    st_log = {}
    for fp in sorted(glob.glob("logs/supertrend_*.log")):
        sym = os.path.basename(fp)[11:-4]
        if sym == "runner":
            continue
        cc = Counter()
        for line in iter_log_lines(fp):
            ts = parse_ts(line[:23]) if len(line) > 23 else None
            if not in_window(ts):
                continue
            if "ENTRY |" in line and ("BUY" in line or "SELL" in line):
                cc["ENTRY"] += 1
            if "DECAYING_TIMEOUT" in line:
                cc["DECAYING_TIMEOUT"] += 1
            if re.search(r"\bDEAD\|", line):
                cc["DEAD"] += 1
            m = re.search(r"DECAYING (\d+)/(\d+)", line)
            if m:
                cc["tol_" + m.group(2)] += 1
        st_log[sym] = dict(cc)
    # ENTRY_QUALITY XAU
    eq_xau = 0
    for line in iter_log_lines("logs/supertrend_XAUUSDm.log"):
        ts = parse_ts(line[:23]) if len(line) > 23 else None
        if in_window(ts) and "ENTRY_QUALITY" in line:
            eq_xau += 1

    # CAB watcher (retained window)
    imm, imm_r, imm_sl = 0, [], []
    reaper_n = m5ctx_n = cab_eq = 0
    m5bars = Counter()
    for line in iter_log_lines("logs/cab_watcher.log*"):
        ts = parse_ts(line[:23]) if len(line) > 23 else None
        if not in_window(ts):
            continue
        if "IMMEDIATE_EXIT #" in line:
            imm += 1
            m = re.search(r"R=([+-][\d.]+)", line)
            if m:
                imm_r.append(float(m.group(1)))
            m = re.search(r"sl_dist_r=([^\s|]+)", line)
            try:
                imm_sl.append(float(m.group(1)))
            except (AttributeError, ValueError, TypeError):
                pass
        if "REAPER" in line and ("FIRED" in line or "H4_AGAINST" in line):
            reaper_n += 1
        if "M5_CONTEXT #" in line:
            m5ctx_n += 1
            m = re.search(r"m5_bars_in_dir=(\d+)", line)
            if m:
                m5bars[m.group(1)] += 1
        if "CAB_ENTRY_QUALITY" in line:
            cab_eq += 1

    # OB shadow
    ob_n, ob_by = 0, Counter()
    for line in iter_log_lines("logs/cab_ob_shadow.log*"):
        if "CAB_OB_VIRTUAL_FILL" in line:
            ob_n += 1
            m = re.search(r"symbol=(\S+)", line)
            if m:
                ob_by[m.group(1)] += 1

    # KPI ledger Friday close (authoritative W10 close; live equity drifts
    # on weekends via crypto floaters)
    kpi_close, kpi_ts, kpi_dd = None, None, None
    try:
        with open("logs/kpi_ledger.csv", encoding="utf-8",
                  errors="replace") as f:
            for r in csv.DictReader(f):
                ts = parse_ts(r.get("timestamp_utc", ""))
                if ts is None or ts >= datetime(2026, 9, 26):
                    continue
                try:
                    kpi_close = round(float(r.get("account_equity", 0)), 2)
                    kpi_ts = r.get("timestamp_utc", "")
                    kpi_dd = r.get("daily_drawdown_pct", "")
                except (ValueError, TypeError):
                    pass
    except Exception:
        pass

    # ST tolerance denominators actually observed in-window (proves which
    # decaying_tolerance_bars value the RUNNING process used)
    tol_seen = Counter()
    for fp in sorted(glob.glob("logs/supertrend_*.log")):
        if os.path.basename(fp) == "supertrend_runner.log":
            continue
        for line in iter_log_lines(fp):
            ts = parse_ts(line[:23]) if len(line) > 23 else None
            if not in_window(ts):
                continue
            m = re.search(r"DECAYING (\d+)/(\d+)", line)
            if m:
                tol_seen[m.group(2)] += 1

    # ── writes ──
    def w(name, text):
        with open(os.path.join(out, name), "w", encoding="utf-8") as f:
            f.write(text)

    # CSVs (mirror w9 headers)
    with open(os.path.join(out, "ghost202_w10.csv"), "w", newline="",
              encoding="utf-8") as f:
        x = csv.DictWriter(f, fieldnames=AUDIT_HEADER, extrasaction="ignore")
        x.writeheader()
        x.writerows(fills202)
    with open(os.path.join(out, "ghost_armed_w10.csv"), "w", newline="",
              encoding="utf-8") as f:
        x = csv.DictWriter(f, fieldnames=AUDIT_HEADER, extrasaction="ignore")
        x.writeheader()
        x.writerows(armed)
    with open(os.path.join(out, "supertrend_symbol_w10.csv"), "w",
              newline="", encoding="utf-8") as f:
        x = csv.writer(f)
        x.writerow(["Symbol", "n_trades", "win_count", "win_rate",
                    "sum_pnl", "avg_pnl_per_trade"])
        for sym in sorted(ss):
            d = ss[sym]
            x.writerow([sym, d["n"], round(d["wr"] * d["n"] / 100),
                        d["wr"], d["pnl"], d["avg"]])

    def tbl_sym(d):
        L = ["| Symbol | n | Wins | WR | P&L | Avg P&L | BUY WR | SELL WR |",
             "|--------|---|------|-----|-----|---------|--------|---------|"]
        for sym in sorted(d, key=lambda k: d[k]["pnl"], reverse=True):
            v = d[sym]
            L.append(f"| {sym} | {v['n']} | "
                     f"{round(v['wr']*v['n']/100)} | {v['wr']}% | "
                     f"${v['pnl']:+.2f} | ${v['avg']:+.2f} | "
                     f"{v['BUY']['wr']}% ({v['BUY']['n']}) | "
                     f"{v['SELL']['wr']}% ({v['SELL']['n']}) |")
        return "\n".join(L)

    # v1 trade analysis (mirror)
    w("v1_w10_trade_analysis.md",
      f"# V1 Week 10 Trade Analysis (Sep 22-26 2026)\n\n"
      f"Source: MT5 deal history, account 474167713 (paired entry/exit by "
      f"position_id; close_time in window). Log-derived numbers cover the "
      f"retained rotation window only — see coverage note.\n\n---\n\n"
      f"## Ghost Sniper (Magic 202)\n"
      f"**Total: {g.get('n',0)} trades | WR: {g.get('wr',0)}% | "
      f"P&L: ${g.get('pnl',0):+.2f} | Avg: ${g.get('avg',0):+.3f}**\n\n"
      f"{tbl_sym(gs)}\n\n---\n\n"
      f"## SuperTrend\n"
      f"**Total: {s.get('n',0)} trades | WR: {s.get('wr',0)}% | "
      f"P&L: ${s.get('pnl',0):+.2f} | Avg: ${s.get('avg',0):+.3f}**\n\n"
      f"{tbl_sym(ss)}\n\n"
      f"USTECm / magic 404213 fills in window: {len(ustec)} "
      f"(expected 0 — disabled entering W10)\n\n---\n\n"
      f"## CAB (Magic 999555)\n"
      f"**Total: {c.get('n',0)} trades | WR: {c.get('wr',0)}% | "
      f"P&L: ${c.get('pnl',0):+.2f} | Avg: ${c.get('avg',0):+.3f}**\n\n"
      f"{tbl_sym(cs)}\n")

    # summary (mirror)
    L = [f"# Week 10 Extraction Summary (Sep 22-26 2026)", "",
         f"**Generated:** {now}", "",
         "## Ghost 202", "",
         f"- **Audit CSV fills (magic 202):** {len(fills202)}",
         f"- **Armed events:** {len(armed)} (audit CSV, full week)",
         f"- **Magic 204 fills:** {len(fills204)} (audit CSV)",
         f"- **MT5 closed 202 positions:** {g.get('n',0)} | "
         f"WR {g.get('wr',0)}% | P&L ${g.get('pnl',0):+.2f}",
         f"- **GHOST_FIRE_QUALITY lines (retained logs):** {sum(fireq.values())} "
         f"bars dist {dict(fireq)}", "",
         "### Session Breakdown (MT5 open_time, full week)", "",
         "| Session | n | Win Rate | Sum P&L | Avg P&L |",
         "|---------|---|----------|---------|---------|"]
    for sess in ("ASIAN", "LONDON", "NY_OVERLAP", "NY_CLOSE"):
        v = gsess.get(sess, [])
        n = len(v)
        L.append(f"| {sess} | {n} | "
                 f"{round(sum(1 for x in v if x>0)/n*100,1) if n else 0}% | "
                 f"${sum(v):+.2f} | ${sum(v)/n:+.2f}" if n else
                 f"| {sess} | 0 | — | $0.00 | — |")
    L += ["", "## SuperTrend", "",
          f"- **MT5 closed:** {s.get('n',0)} | WR {s.get('wr',0)}% | "
          f"P&L ${s.get('pnl',0):+.2f}",
          f"- **Hold >2h:** {len(over)}/{len(holds)} = "
          f"{round(len(over)/len(holds)*100,1) if holds else 0}% (full week)",
          f"- **Post-Sep-23 closes:** {len(post)} trades, "
          f"{len(post_over)} over 2h = "
          f"{round(len(post_over)/len(post)*100,1) if post else 0}%", "",
          "## CAB", "",
          f"- **Total closed:** {c.get('n',0)}",
          f"- **Win rate:** {c.get('wr',0)}%",
          f"- **Sum P&L:** ${c.get('pnl',0):+.2f}",
          f"- **BUY:** {c.get('BUY',{}).get('n',0)} n, "
          f"{c.get('BUY',{}).get('wr',0)}% WR | **SELL:** "
          f"{c.get('SELL',{}).get('n',0)} n, "
          f"{c.get('SELL',{}).get('wr',0)}% WR",
          f"- **IMMEDIATE_EXIT fires (retained logs):** {imm}",
          f"- **REAPER fires (retained logs):** {reaper_n}",
          f"- **M5_CONTEXT (retained logs):** {m5ctx_n}",
          f"- **CAB_ENTRY_QUALITY (retained logs):** {cab_eq}", "",
          "## Liquidity gate (retained logs only)", "",
          f"- GHOST_LIQ_GATE_PASS: {liq_pass} | BLOCK: {liq_block}",
          f"- GHOST_TP_DECISION M15_POOL: {tp_m15} | FLUID_OOB: {tp_fluid}",
          f"- GHOST_ARM_BLOCKED_SESSION: {sess_block} "
          f"(per-hour TRUE UTC: {dict(sorted(sess_hours.items()))})", "",
          "## Account", "",
          f"- **Equity (KPI Fri close):** ${kpi_close} @ {kpi_ts} | "
          f"live Sat: ${equity} | **Balance:** ${balance}", "",
          "## Health", "",
          f"- **Heartbeat entries (retained):** {len(hb)}",
          f"- **Last heartbeat:** {hb[-1][:120] if hb else 'none'}",
          f"- **CIRCUIT BREAKER fires:** {cb_n}",
          f"- **DEAD THREADS fires:** {dead_n}",
          f"- **Process starts (retained):** {starts}", "",
          f"## Coverage",
          f"- unified_runner.log rotations retained from: {cov_first}",
          f"- CLOCK DOMAIN: all timestamps (logs, audit CSV, MT5 deals) run "
          f"UTC+3 wall-clock; session classification subtracts 3h (100% "
          f"agreement on 1869 audit ARMED rows). Window bounds use the same "
          f"wall clock as all prior analyses.",
          f"- W10 trading Sep 22-24 covered by MT5 deals + audit CSV only "
          f"(logs rolled).",
          f"- CAB OB shadow virtual fills (full log): {ob_n} {dict(ob_by)}"]
    w("w10_summary.md", "\n".join(L) + "\n")

    w("cab_summary_w10.md",
      f"CAB Summary - Week 10 (Sep 22-26 2026)\n"
      f"=======================================================\n\n"
      f"  Total closed:  {c.get('n',0)}\n"
      f"  Win rate:      {c.get('wr',0)}%\n"
      f"  Sum P&L:       ${c.get('pnl',0):+.2f}\n"
      f"  Avg P&L:       ${c.get('avg',0):+.2f}\n\n"
      f"  Direction      n  Wins      WR    Avg P&L\n"
      f"  ----------------------------------------\n"
      f"  BUY           {c.get('BUY',{}).get('n',0):>3} "
      f"{round(c.get('BUY',{}).get('wr',0)*c.get('BUY',{}).get('n',0)/100):>5} "
      f"{c.get('BUY',{}).get('wr',0):>5}% "
      f"${c.get('BUY',{}).get('avg',0):>+8.2f}\n"
      f"  SELL          {c.get('SELL',{}).get('n',0):>3} "
      f"{round(c.get('SELL',{}).get('wr',0)*c.get('SELL',{}).get('n',0)/100):>5} "
      f"{c.get('SELL',{}).get('wr',0):>5}% "
      f"${c.get('SELL',{}).get('avg',0):>+8.2f}\n\n"
      f"  Log counts (retained rotations only):\n"
      f"    IMMEDIATE_EXIT fires:    {imm}\n"
      f"    IMMEDIATE_EXIT R values: {[round(x,2) for x in imm_r]}"
      f"{' (avg %.2f)' % (sum(imm_r)/len(imm_r)) if imm_r else ''}\n"
      f"    IMMEDIATE_EXIT sl_dist_r: {imm_sl}\n"
      f"    REAPER fires:            {reaper_n}\n"
      f"    M5_CONTEXT entries:      {m5ctx_n} "
      f"(m5_bars_in_dir: {dict(sorted(m5bars.items()))})\n"
      f"    CAB_ENTRY_QUALITY:       {cab_eq}\n")

    w("equity_w10.md",
      f"Account Equity - Week 10 Ending Sep 26 2026\n"
      f"==================================================\n\n"
      f"  W10 CLOSE (KPI ledger, last row before Sat): ${kpi_close}\n"
      f"  KPI timestamp (UTC):                         {kpi_ts}\n"
      f"  Daily DD% at close:                          {kpi_dd}\n"
      f"  Live MT5 equity now (Sat, drifts on crypto floaters): ${equity}\n"
      f"  Account balance:                             ${balance}\n"
      f"  W9 close equity:                             $6563.54\n"
      f"  Week direction (KPI close vs W9): "
      f"{'UP' if kpi_close and kpi_close > 6563.54 else 'DOWN' if kpi_close else 'n/a'}\n"
      f"  vs $6,500 soft floor: "
      f"{'ABOVE' if kpi_close and kpi_close > 6500 else 'BELOW' if kpi_close else 'n/a'}\n")

    w("health_w10.md",
      f"Thread & Circuit Breaker Health - Week 10\n"
      f"==================================================\n\n"
      f"  Last 5 heartbeats:\n"
      + "".join(f"    {h[:120]}\n" for h in hb[-5:])
      + f"\n  Heartbeat entries (retained): {len(hb)}\n"
      f"  CIRCUIT BREAKER fires: {cb_n}\n"
      f"  DEAD THREADS fires:    {dead_n}\n"
      f"  Process starts (retained): {starts}\n")
    sess_lines = ["Ghost 202 Session Breakdown — Week 10 (Sep 22-26 2026)",
                  "=================================================================",
                  "",
                  "Source: MT5 deals, TRUE UTC open hour (file/MT5 wall clock "
                  "runs UTC+3 — verified 1869/1869 audit rows).",
                  f"Total Ghost positions: {g.get('n',0)}",
                  f"Overall: WR={g.get('wr',0)}% P&L=${g.get('pnl',0):+.2f}", "",
                  "  Session        n     Win Rate   Sum P&L    Avg P&L",
                  "  -----------------------------------------------------------"]
    for sess in ("ASIAN", "LONDON", "NY_OVERLAP", "NY_CLOSE"):
        v = gsess.get(sess, [])
        n = len(v)
        if n:
            sess_lines.append(
                f"  {sess:<13}{n:>4} "
                f"{round(sum(1 for x in v if x>0)/n*100,1):>8}% "
                f"${sum(v):>+9.2f} ${sum(v)/n:>+8.2f}")
        else:
            sess_lines.append(f"  {sess:<13}   0        —      $0.00        —")
    w("ghost202_session_w10.md", "\n".join(sess_lines) + "\n")

    w("ghost_fire_quality_w10.md",
      f"Ghost Fire Quality — Week 10 (retained logs only)\n"
      f"==================================================\n\n"
      f"  GHOST_FIRE_QUALITY lines: {sum(fireq.values())}\n"
      f"  committed_reversal_bars distribution: {dict(sorted(fireq.items()))}\n"
      f"  NOTE: Sep 22-24 lines rolled out of retained rotations.\n")

    w("last_heartbeats_w10.md", "\n".join(hb[-5:]) + "\n" if hb else "none\n")

    w("logging_verification_w10.md",
      f"Entry Quality Logging Verification - Week 10 (retained logs)\n"
      f"==================================================\n\n"
      f"  ENTRY_QUALITY (XAUUSDm)         count={eq_xau:>5}\n"
      f"  CAB_ENTRY_QUALITY               count={cab_eq:>5}\n"
      f"  GHOST_FIRE_QUALITY              count={sum(fireq.values()):>5}\n"
      f"  M5_CONTEXT                      count={m5ctx_n:>5}\n")

    w("ghost_liquidity_gate_w10.md",
      f"Ghost Liquidity Gate — Week 10 deployment check\n"
      f"==================================================\n\n"
      f"  GHOST_LIQ_GATE_PASS:  {liq_pass} "
      f"(gaps: {[round(x,3) for x in pass_gaps]})\n"
      f"  GHOST_LIQ_GATE_BLOCK: {liq_block} "
      f"(gaps: {[round(x,3) for x in block_gaps]})\n"
      f"  GHOST_TP_DECISION: M15_POOL={tp_m15} FLUID_OOB={tp_fluid}\n"
      f"  M15_TP_TARGET lines: {m15_tp_lines}\n"
      f"  GHOST_ARM_BLOCKED_SESSION: {sess_block} "
      f"(per-hour TRUE UTC: {dict(sorted(sess_hours.items()))})\n"
      f"  Suppression ratio (retained window): "
      f"{sess_block} blocked vs {sum(fireq.values())} triggers fired = "
      f"{round(sess_block / max(sess_block + sum(fireq.values()), 1) * 100, 1)}% "
      f"of probe outcomes suppressed at arming\n"
      f"  Triggers in retained window (GHOST_FIRE_QUALITY): "
      f"{sum(fireq.values())}\n"
      f"  Audit ARMED (full week): {len(armed)} | "
      f"audit 202 fills (full week): {len(fills202)}\n"
      f"  NOTE: retained rotations start {cov_first} — Sep 22-24 gate "
      f"activity (if any) rolled away. Zero PASS/BLOCK lines with "
      f"{sum(fireq.values())} triggers in the retained window indicates "
      f"the gate was not in the running process during W10 trading.\n")

    w("st_holdtime_w10.md",
      f"SuperTrend Hold-Time — Week 10 (+ post-fix cohort)\n"
      f"==================================================\n\n"
      f"  All W10 ST closes: n={len(holds)}, "
      f"over-2h={len(over)} "
      f"({round(len(over)/len(holds)*100,1) if holds else 0}%)\n"
      f"  Post-Sep-23 closes: n={len(post)}, over-2h={len(post_over)} "
      f"({round(len(post_over)/len(post)*100,1) if post else 0}%)\n"
      f"  Tolerance denominators observed in-window ST logs: "
      f"{dict(tol_seen) or 'none'} "
      f"('/1' = pre-fix code ran all W10; '/3' = fix live)\n"
      f"  Per-symbol closes:\n"
      + "".join(f"    {sym:<10} n={ss[sym]['n']:>3} "
                f"WR={ss[sym]['wr']:>5}% P&L=${ss[sym]['pnl']:>+9.2f}\n"
                for sym in sorted(ss)))

    w("cab_ob_shadow_w10.md",
      f"CAB Track B Shadow — Week 10\n"
      f"==================================================\n\n"
      f"  CAB_OB_VIRTUAL_FILL lines: {ob_n} {dict(ob_by)}\n"
      f"  Windows covers full log (shadow started ~Sep 26 00:21 restart).\n"
      f"  Activation gate needs 30+ fills + positive avg hypothetical P&L "
      f"(run research/cab_ob_shadow_analysis.py later).\n")

    zp = out + ".zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, _, files in os.walk(out):
            for fn in files:
                full = os.path.join(root, fn)
                zf.write(full, os.path.relpath(full, out))
    print(f"DONE -> {out}/ + {zp}")
    print(f"ghost={g.get('n',0)} st={s.get('n',0)} cab={c.get('n',0)} "
          f"ustec={len(ustec)} equity={equity} "
          f"gate={liq_pass}/{liq_block} tp={tp_m15}/{tp_fluid} "
          f"sessblock={sess_block} ob={ob_n}")


if __name__ == "__main__":
    main()
