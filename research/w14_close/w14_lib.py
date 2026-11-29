"""w14_lib.py -- shared read-only parsers for the W14 close analysis.

No MT5 import, no terminal contact, no bot code touched. Reads only:
  - ReportHistory-474167713.html   (true UTC)
  - logs/unified_runner.log{,.1,.2,.3}  (wall clock = UTC+3)
  - MT5 terminal journals 20261017..20261024.log (local = UTC+3, UTC = local-3h)
  - logs/kpi_ledger.csv (timestamp_utc, already UTC)

Bots by position comment:
  ST        "SuperTrend Bot v2.2"
  CAB       "cab_managed"
  Ghost204  "SNIPER_GC"
  OTHER     anything else

Exit reason for a closed position is taken from the matching MT5 out-deal
comment (Deals table): "STv2|<reason>" for SuperTrend, "[sl ...]" / "[tp ...]"
for a broker-side stop/target, "cab_managed"/"" for a plain market close.
CAB exit type (IMMEDIATE_EXIT/OSI/HARVESTER/...) is taken from the
cab_watcher.log "Closed #<ticket> | <TYPE>|..." lines.
"""
import os
import re
import datetime as dt
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
REPORT = os.path.join(ROOT, "ReportHistory-474167713.html")
LOGS = os.path.join(ROOT, "logs")
TDIR = r"C:/Users/ABRAR/AppData/Roaming/MetaQuotes/Terminal/53785E099C927DB68A545C249CDBCE06/logs"

DTRE = re.compile(r"^\d{4}\.\d\d\.\d\d \d\d:\d\d:\d\d$")
WALL_TO_UTC = dt.timedelta(hours=-3)

RUNNER_LOGS = ["logs/unified_runner.log.%d" % i for i in range(9, 0, -1)] + \
               ["logs/unified_runner.log"]


# ---------------------------------------------------------------- report
def _decode(path):
    raw = open(path, "rb").read()
    return raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8", "replace")


def _cells(tr):
    cs = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)
    return [re.sub(r"\s+", " ", c.replace("&nbsp;", " ")).strip() for c in cs]


def _f(s):
    try:
        return float(s.replace(" ", "").replace("\u2212", "-"))
    except Exception:
        return 0.0


def classify(comment):
    c = (comment or "").strip()
    if c.startswith("SuperTrend"):
        return "ST"
    if c == "cab_managed" or c.startswith("cab"):
        return "CAB"
    if c == "SNIPER_GC":
        return "Ghost204"
    if c.startswith("SNIPER"):
        return "Ghost"
    return "OTHER"


def parse_report(path=REPORT):
    """Return (positions, deals). Positions = closed positions table rows.

    Positions table columns (14 cells):
      0 open_time 1 position 2 symbol 3 type 4 comment(colspan=8) 5 volume
      6 price 7 S/L 8 T/P 9 close_time 10 close_price 11 commission 12 swap
      13 profit
    Deals table columns (15 cells):
      0 time 1 deal 2 symbol 3 type 4 direction 5 volume 6 price 7 order
      8 cost 9 commission 10 fee 11 swap 12 profit 13 balance 14 comment
    """
    txt = _decode(path)
    # section boundaries
    marks = [(m.start(), m.group(1)) for m in
             re.finditer(r'<div style="font: 10pt Tahoma"><b>([^<]+)</b>', txt)]
    bounds = []
    for i, (pos, name) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(txt)
        bounds.append((name, pos, end))
    positions, deals = [], []
    for name, a, b in bounds:
        chunk = txt[a:b]
        for tr in re.split(r"<tr", chunk):
            cs = _cells(tr)
            if name.lower().startswith("position") and len(cs) >= 14 and DTRE.match(cs[0]) and DTRE.match(cs[9]):
                positions.append(dict(
                    open_utc=dt.datetime.strptime(cs[0], "%Y.%m.%d %H:%M:%S"),
                    ticket=cs[1], symbol=cs[2], side=cs[3].upper(), comment=cs[4],
                    volume=cs[5], open_px=_f(cs[6]), sl=_f(cs[7]), tp=_f(cs[8]),
                    close_utc=dt.datetime.strptime(cs[9], "%Y.%m.%d %H:%M:%S"),
                    close_px=_f(cs[10]), commission=_f(cs[11]), swap=_f(cs[12]),
                    profit=_f(cs[13]),
                    bot=classify(cs[4])))
            elif name.lower().startswith("deal") and len(cs) >= 14 and DTRE.match(cs[0]):
                if cs[4] not in ("in", "out"):
                    continue
                deals.append(dict(
                    time_utc=dt.datetime.strptime(cs[0], "%Y.%m.%d %H:%M:%S"),
                    deal=cs[1], symbol=cs[2], side=cs[3].upper(), direction=cs[4],
                    volume=cs[5], price=_f(cs[6]), order=cs[7],
                    commission=_f(cs[9]), fee=_f(cs[10]), swap=_f(cs[11]),
                    profit=_f(cs[12]), balance=cs[13], comment=cs[-1]))
    for p in positions:
        p["net"] = p["profit"] + p["commission"] + p["swap"]
        p["hold_h"] = (p["close_utc"] - p["open_utc"]).total_seconds() / 3600.0
    return positions, deals


def attach_deal_comments(positions, deals, tol_s=180):
    """Match each closed position to its out-deal by symbol+volume+price+time."""
    out = [d for d in deals if d["direction"] == "out"]
    by_sym = defaultdict(list)
    for d in out:
        by_sym[d["symbol"]].append(d)
    for p in positions:
        best, bestkey = None, None
        for d in by_sym.get(p["symbol"], []):
            dts = abs((d["time_utc"] - p["close_utc"]).total_seconds())
            if dts > tol_s:
                continue
            dp = abs(d["price"] - p["close_px"])
            try:
                dv = abs(float(d["volume"]) - float(p["volume"]))
            except Exception:
                dv = 0.0
            key = (dp, dts)
            if best is None or key < bestkey:
                best, bestkey = d, key
        p["deal_comment"] = best["comment"] if best else None
        p["deal_ticket"] = best["deal"] if best else None
    return positions


# ---------------------------------------------------------------- exit buckets
def st_exit_reason(deal_comment):
    c = deal_comment or ""
    m = re.match(r"STv2\|([^|]+)(?:\|(.*))?$", c)
    if m:
        return m.group(1)
    if c.startswith("[sl"):
        return "broker_SL"
    if c.startswith("[tp"):
        return "broker_TP"
    if c.strip() == "":
        return "unlabelled_close"
    return c


def cab_exit_reason(deal_comment):
    c = deal_comment or ""
    if c.startswith("[sl"):
        return "broker_SL"
    if c.startswith("[tp"):
        return "broker_TP"
    if c.strip() in ("", "cab_managed"):
        return "runner_market_close"
    return c


def load_cab_exits():
    """ticket -> (exit_type, r_text, held_min, pnl_text) from cab_watcher logs."""
    out = {}
    rx = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),\d+\s+\[\w+\]\s+Closed #(\d+) \| ([^|]+)\|(.*)$")
    for f in ("logs/cab_watcher.log.2", "logs/cab_watcher.log.1", "logs/cab_watcher.log"):
        p = os.path.join(ROOT, f)
        if not os.path.exists(p):
            continue
        with open(p, "r", encoding="utf-8", errors="replace") as fh:
            for ln in fh:
                m = rx.match(ln)
                if m:
                    out[m.group(2)] = (m.group(1), m.group(3).strip(), m.group(4).strip())
    return out


# ---------------------------------------------------------------- runner liveness
def runner_line_stamps(paths=None, max_gap_min=15):
    """All log-line timestamps (converted to UTC) merged into alive intervals."""
    paths = paths or RUNNER_LOGS
    stamps = []
    for rel in paths:
        p = os.path.join(ROOT, rel)
        if not os.path.exists(p):
            continue
        with open(p, "r", encoding="utf-8", errors="replace") as fh:
            for ln in fh:
                if len(ln) < 19 or ln[4] != "-" or ln[7] != "-":
                    continue
                try:
                    stamps.append(dt.datetime.strptime(ln[:19], "%Y-%m-%d %H:%M:%S") + WALL_TO_UTC)
                except Exception:
                    pass
    stamps.sort()
    iv = []
    if not stamps:
        return iv, stamps
    start = prev = stamps[0]
    for s in stamps[1:]:
        if (s - prev) > dt.timedelta(minutes=max_gap_min):
            iv.append((start, prev))
            start = s
        prev = s
    iv.append((start, prev))
    return iv, stamps


def alive_at(iv, when_utc):
    return any(a <= when_utc <= b for a, b in iv)


def alive_hours_in(iv, a, b):
    tot = 0.0
    for s, e in iv:
        lo, hi = max(s, a), min(e, b)
        if hi > lo:
            tot += (hi - lo).total_seconds() / 3600.0
    return tot


# ---------------------------------------------------------------- MT5 journal
def journal_events(days=range(17, 25)):
    ev = []
    for d in days:
        p = os.path.join(TDIR, "202610%02d.log" % d)
        if not os.path.exists(p):
            continue
        raw = open(p, "rb").read()
        t = raw.decode("utf-16", "replace")
        for ln in t.splitlines():
            parts = ln.split("\t")
            if len(parts) < 5:
                continue
            hhmmss, src, msg = parts[2], parts[3], "\t".join(parts[4:])
            try:
                tlocal = dt.datetime(2026, 10, d,
                                     *[int(x) for x in hhmmss.split(".")[0].split(":")])
            except Exception:
                continue
            kind = None
            if msg.startswith("MetaTrader 5") and "started for" in msg:
                kind = "terminal_start"
            elif msg.startswith("shutdown with"):
                kind = "terminal_stop"
            elif "removed" in msg and msg.startswith("expert "):
                kind = "ea_removed"
            elif msg.startswith("expert ") and "loaded" in msg:
                kind = "ea_loaded"
            if kind:
                ev.append((tlocal + WALL_TO_UTC, tlocal, kind, src, msg))
    ev.sort()
    return ev


def wall(s):
    return dt.datetime.strptime(s, "%Y-%m-%d %H:%M:%S")
