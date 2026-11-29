"""
build_st_trades.py  (research/w13_st_probe)  -- READ-ONLY
Build st_trades.csv for all closed SuperTrend trades Aug 17 -> Oct 16 2026.

Sources (all read-only):
  - ReportHistory-474167713.html  (UTF-16; positions table; ST comment "SuperTrend Bot v2.2")
  - logs/supertrend_<SYMBOL>.log  (all 10 live symbols; USTECm disabled)
  - logs/kpi_ledger.csv           (UTC)
  - logs/unified_session_log.csv  (root live; UTC+3 wall -> -3h)
  - logs/trade_excursions.csv     (MFE/MAE points)

Timezones: MT5 HTML = true UTC. Bot log wall-clock = UTC+3 -> subtract 3h for UTC.
"""
import sys, re, os, csv, glob, html
sys.stdout.reconfigure(encoding="utf-8")
import datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
def R(*p): return os.path.join(ROOT, *p)

OUT = os.path.join(HERE, "st_trades.csv")
WIN_LO = dt.datetime(2026, 8, 17)
WIN_HI = dt.datetime(2026, 10, 16, 23, 59, 59)

# ---------- MT5 report ----------
def parse_report():
    raw = open(R("ReportHistory-474167713.html"), "rb").read()
    t = raw.decode("utf-16") if raw[:2] == b"\xff\xfe" else raw.decode("utf-8", "replace")
    rows = re.split(r"<tr", t)
    dtre = re.compile(r"^2026\.\d\d\.\d\d \d\d:\d\d:\d\d$")
    out = []
    for r in rows:
        cs = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S)
        cs = [re.sub(r"\s+", " ", c.replace("&nbsp;", " ")).strip() for c in cs]
        if len(cs) >= 14 and dtre.match(cs[0]) and dtre.match(cs[9]):
            if not cs[4].startswith("SuperTrend"):
                continue
            def d(s): return dt.datetime.strptime(s, "%Y.%m.%d %H:%M:%S")
            def f(s):
                try: return float(s.replace(" ", ""))
                except: return None
            out.append(dict(
                ticket=cs[1], symbol=cs[2], side=cs[3].upper(),
                open_utc=d(cs[0]), close_utc=d(cs[9]),
                volume=f(cs[5]), entry_px=f(cs[6]), sl=f(cs[7]), tp=f(cs[8]),
                close_px=f(cs[10]), commission=f(cs[11]), swap=f(cs[12]), profit=f(cs[13]),
            ))
    return out

# ---------- ST logs ----------
ENTRY_RE = re.compile(
    r"^(?P<ts>[\d\-: ,]+) \[(?P<sym>\w+)\] \[INFO\] (BUY|SELL) ENTRY \| ticket=(?P<ticket>\d+) "
    r"\| ref=(?P<ref>[\d.]+) \| vol=(?P<vol>[\d.]+) \| SL=(?P<sl>[\d.]+) \| TP=(?P<tp>[\d.]+) "
    r"\| cluster=(?P<clu>\d+/\d+) \| vol_ratio=(?P<vr>[\d.]+) \| Regime=(?P<reg>\w+) "
    r"\| Session=(?P<ses>\w+) \| Conviction=(?P<conv>[\d.]+) \| SL_ATR=(?P<slatr>\w+)")
EQ_RE = re.compile(
    r"^(?P<ts>[\d\-: ,]+) \[(?P<sym>\w+)\] \[INFO\] ENTRY_QUALITY \| \w+ \| cluster_spread=(?P<cs>[\d.]+) "
    r"\| cluster_consensus=(?P<cc>[\d.]+) \| er_at_entry=(?P<er>[\d.]+) \| direction=(?P<dir>\w+)")
STATE_RE = re.compile(
    r"^(?P<ts>[\d\-: ,]+) \[(?P<sym>\w+)\] \[INFO\]   #(?P<ticket>\d+) (BUY|SELL) \| State=(?P<st>\w+) "
    r"\| SI=(?P<si>[\d.]+) \| ER=(?P<er>[\d.]+) \| Bars=(?P<bars>\d+) \| P&L=(?P<pnl>[-\d.]+)")
CLOSE_RE = re.compile(r"^(?P<ts>[\d\-: ,]+) \[(?P<sym>\w+)\] \[INFO\] CLOSED #(?P<ticket>\d+) \| (?P<reason>.+?) \| P&L: (?P<pnl>[-\d.]+)")
LOCK_RE = re.compile(r"^(?P<ts>[\d\-: ,]+) \[(?P<sym>\w+)\] \[INFO\] SL MODIFIED #(?P<ticket>\d+) \| sl=(?P<sl>[\d.]+) \((?P<kind>\w+)\)")

def logtime(s):
    s = s[:19]
    return dt.datetime.strptime(s, "%Y-%m-%d %H:%M:%S") - dt.timedelta(hours=3)  # -> UTC

def parse_logs():
    entries, closes, eqs = {}, {}, []
    states = {}   # ticket -> dict
    locks = {}    # ticket -> set
    symbols = []
    for path in sorted(glob.glob(R("logs", "supertrend_*.log"))):
        base = os.path.basename(path)
        if "runner" in base: continue
        sym = base.replace("supertrend_", "").replace(".log", "")
        if sym == "USTECm": continue
        symbols.append(sym)
        for line in open(path, encoding="utf-8", errors="replace"):
            if " ENTRY |" in line:
                m = ENTRY_RE.match(line)
                if m: entries[m.group("ticket")] = dict(
                    ts=logtime(m.group("ts")), side="BUY" if "BUY ENTRY" in line else "SELL",
                    sym=sym, ref=float(m.group("ref")), vol=m.group("vol"), sl=m.group("sl"),
                    tp=m.group("tp"), cluster=m.group("clu"), vr=m.group("vr"),
                    regime=m.group("reg"), session=m.group("ses"), conv=m.group("conv"),
                    slatr=m.group("slatr"))
                continue
            if "ENTRY_QUALITY" in line:
                m = EQ_RE.match(line)
                if m: eqs.append(dict(ts=logtime(m.group("ts")), sym=sym,
                                      cs=float(m.group("cs")), cc=float(m.group("cc")),
                                      er=float(m.group("er")), dir=m.group("dir")))
                continue
            if "CLOSED #" in line:
                m = CLOSE_RE.match(line)
                if m: closes[m.group("ticket")] = dict(ts=logtime(m.group("ts")),
                                                       reason=m.group("reason").strip(), pnl=m.group("pnl"))
                continue
            if "#" in line and "State=" in line:
                m = STATE_RE.match(line)
                if m:
                    d = states.setdefault(m.group("ticket"), dict(
                        inc=0, conf=0, dec=0, dead=0, si=[], er=[], bars_max=0, dead_bars=""))
                    st = m.group("st")
                    if st == "INCUBATING": d["inc"] += 1
                    elif st == "CONFIRMED": d["conf"] += 1
                    elif st == "DECAYING": d["dec"] += 1
                    elif st == "DEAD":
                        d["dead"] += 1
                        if d["dead_bars"] == "":
                            d["dead_bars"] = int(m.group("bars"))
                    d["si"].append(float(m.group("si"))); d["er"].append(float(m.group("er")))
                    d["bars_max"] = max(d["bars_max"], int(m.group("bars")))
                continue
            if "SL MODIFIED" in line:
                m = LOCK_RE.match(line)
                if m: locks.setdefault(m.group("ticket"), set()).add(m.group("kind"))
    return entries, closes, eqs, states, locks, symbols

# ---------- kpi ledger (UTC) ----------
def parse_kpi():
    rows = []
    with open(R("logs", "kpi_ledger.csv"), encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            try:
                ts = dt.datetime.strptime(r["timestamp_utc"][:19], "%Y-%m-%d %H:%M:%S")
            except: continue
            try: eq = float(r["account_equity"])
            except: eq = None
            rows.append((ts, r.get("regime_xauusd", ""), r.get("conviction_xauusd", ""), eq))
    rows.sort()
    return rows

def kpi_regime_at(rows, when, tol=dt.timedelta(minutes=5)):
    # nearest row within tol
    best = None
    for ts, reg, conv, eq in rows:
        d = abs((ts - when).total_seconds())
        if best is None or d < best[0]:
            best = (d, reg, conv)
        if ts > when + tol: break
    if best and best[0] <= tol.total_seconds():
        return best[1], best[2]
    return "", ""

# ---------- trade excursions (MFE/MAE points) ----------
def parse_exc():
    d = {}
    try:
        with open(R("logs", "trade_excursions.csv"), encoding="utf-8", errors="replace") as f:
            for r in csv.DictReader(f):
                d[r["Ticket"]] = r
    except Exception as e:
        print("  ! trade_excursions.csv:", e)
    return d

def era(when):
    if when < dt.datetime(2026, 9, 23): return "pre_Sep23"
    if when < dt.datetime(2026, 10, 4): return "Sep23_Oct3"
    return "Oct4plus"

def main():
    rep = parse_report()
    print("report ST positions total:", len(rep))
    win = [t for t in rep if WIN_LO <= t["close_utc"] <= WIN_HI]
    print("in window (close Aug17-Oct16):", len(win))
    entries, closes, eqs, states, locks, symbols = parse_logs()
    print("log symbols:", symbols)
    print("log entries:", len(entries), "| log closes:", len(closes), "| ENTRY_QUALITY:", len(eqs))
    kpi = parse_kpi()
    print("kpi rows:", len(kpi))
    exc = parse_exc()
    print("trade_excursions rows:", len(exc))

    # index ENTRY_QUALITY by (sym, ts) nearest
    eqs_by_sym = {}
    for e in eqs: eqs_by_sym.setdefault(e["sym"], []).append(e)

    cols = ["ticket","symbol","side","open_utc","close_utc","hold_h","volume","entry_px","sl","tp",
            "close_px","commission","swap","net_pnl","R_multiple","risk_sl","exit_reason","log_matched",
            "entry_regime","entry_session","entry_cluster","entry_cluster_consensus","entry_vol_ratio",
            "entry_conviction","entry_sl_atr","eq_cluster_spread","eq_cluster_consensus","eq_er_at_entry",
            "n_incubating","n_confirmed","n_decaying","n_dead","max_si","min_si","max_er","min_er",
            "bars_max","dead_bars","r1_be_lock","r2_lock_1r","r3_lock_2r","xau_regime_at_entry","kpi_conv_at_entry",
            "mfe_points","mae_points","era","mfe_mae_source"]
    matched = 0
    unmatched = []
    out_rows = []
    for t in sorted(win, key=lambda x: x["close_utc"]):
        tk = t["ticket"]
        e = entries.get(tk)
        cl = closes.get(tk)
        st = states.get(tk, dict(inc=0, conf=0, dec=0, dead=0, si=[], er=[], bars_max=0, dead_bars=""))
        lk = locks.get(tk, set())
        net = (t["profit"] or 0) + (t["commission"] or 0) + (t["swap"] or 0)
        # R multiple from price. NOTE: the report S/L column is the FINAL SL
        # (post R1_BE_LOCK / trailing), so use the ORIGINAL SL from the ENTRY log
        # line when available; fall back to the report SL otherwise.
        Rm = ""
        risk_sl = None
        if e:
            try: risk_sl = float(e["sl"])
            except: risk_sl = None
        if risk_sl is None: risk_sl = t["sl"]
        if t["entry_px"] is not None and risk_sl is not None and t["close_px"] is not None:
            risk = abs(t["entry_px"] - risk_sl)
            if risk > 0:
                if t["side"] == "BUY": mv = t["close_px"] - t["entry_px"]
                else: mv = t["entry_px"] - t["close_px"]
                Rm = round(mv / risk, 3)
        # entry quality
        ecs = ecc = eer = ""
        if e:
            cand = eqs_by_sym.get(e["sym"], [])
            best = None
            for q in cand:
                d = abs((q["ts"] - e["ts"]).total_seconds())
                if best is None or d < best[0]: best = (d, q)
            if best and best[0] <= 120:
                q = best[1]; ecs, ecc, eer = q["cs"], q["cc"], q["er"]
        reg, conv = kpi_regime_at(kpi, t["open_utc"])
        ex = exc.get(tk, {})
        hold = (t["close_utc"] - t["open_utc"]).total_seconds() / 3600.0
        out_rows.append(dict(
            ticket=tk, symbol=t["symbol"], side=t["side"],
            open_utc=t["open_utc"].strftime("%Y-%m-%d %H:%M:%S"),
            close_utc=t["close_utc"].strftime("%Y-%m-%d %H:%M:%S"),
            hold_h=round(hold, 3), volume=t["volume"], entry_px=t["entry_px"], sl=t["sl"], tp=t["tp"],
            close_px=t["close_px"], commission=t["commission"], swap=t["swap"],
            net_pnl=round(net, 2), R_multiple=Rm, risk_sl=risk_sl,
            exit_reason=(cl["reason"] if cl else ""), log_matched=("yes" if cl else "no"),
            entry_regime=(e["regime"] if e else ""), entry_session=(e["session"] if e else ""),
            entry_cluster=(e["cluster"] if e else ""), entry_cluster_consensus=ecc,
            entry_vol_ratio=(e["vr"] if e else ""), entry_conviction=(e["conv"] if e else ""),
            entry_sl_atr=(e["slatr"] if e else ""), eq_cluster_spread=ecs, eq_cluster_consensus=ecc if ecc != "" else "",
            eq_er_at_entry=eer, n_incubating=st["inc"], n_confirmed=st["conf"], n_decaying=st["dec"],
            n_dead=st["dead"],
            max_si=(round(max(st["si"]), 3) if st["si"] else ""), min_si=(round(min(st["si"]), 3) if st["si"] else ""),
            max_er=(round(max(st["er"]), 3) if st["er"] else ""), min_er=(round(min(st["er"]), 3) if st["er"] else ""),
            bars_max=st["bars_max"],
            dead_bars=st["dead_bars"],
            r1_be_lock=("1" if "R1_BE_LOCK" in lk else "0"),
            r2_lock_1r=("1" if "R2_LOCK_1R" in lk else "0"),
            r3_lock_2r=("1" if "R3_LOCK_2R" in lk else "0"),
            xau_regime_at_entry=reg, kpi_conv_at_entry=conv,
            mfe_points=ex.get("MFE_Points", ""), mae_points=ex.get("MAE_Points", ""),
            era=era(t["open_utc"]),
            mfe_mae_source=("trade_excursions.csv" if ex else ""),
        ))
        if cl: matched += 1
        else: unmatched.append(tk)

    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in out_rows: w.writerow(r)
    print("wrote", OUT, "rows:", len(out_rows))
    print("log-matched closes: %d/%d (%.1f%%)" % (matched, len(out_rows), 100.0*matched/max(len(out_rows),1)))
    print("unmatched tickets (no CLOSED log line):", len(unmatched))
    print("with ENTRY log line:", sum(1 for r in out_rows if r["entry_regime"]))
    print("with ENTRY_QUALITY:", sum(1 for r in out_rows if r["eq_cluster_spread"] != ""))
    print("with MFE/MAE (trade_excursions):", sum(1 for r in out_rows if r["mfe_points"] != ""))
    print("with R_multiple:", sum(1 for r in out_rows if r["R_multiple"] != ""))

if __name__ == "__main__":
    main()
