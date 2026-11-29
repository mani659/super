"""analysis.py -- w14-close-analysis (READ-ONLY).

No restarts, no config changes, no order_send, no MT5 import.
Times: bot logs are wall-clock UTC+3 -> converted to UTC by -3h.
MT5 HTML report is true UTC. Anything not from a primary file is labelled
[INFERRED] in the report, not here (this script only reads primary files).
"""
import io
import os
import re
import csv
import json
import hashlib
import datetime as dt
from collections import Counter, defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
LOGS = os.path.join(ROOT, "logs")
RAW = os.path.join(HERE, "raw")
os.makedirs(RAW, exist_ok=True)

UTC_OFF = dt.timedelta(hours=3)  # bot-log wall clock = UTC+3
REPORT = os.path.join(ROOT, "ReportHistory-474167713.html")
KPI = os.path.join(LOGS, "kpi_ledger.csv")

W14_START = dt.datetime(2026, 10, 19, 0, 0, 0)
W14_END = dt.datetime(2026, 10, 23, 23, 59, 59)
WK18_START = dt.datetime(2026, 10, 17, 0, 0, 0)
WK18_END = dt.datetime(2026, 10, 18, 23, 59, 59)
R3_START = dt.datetime(2026, 10, 5, 0, 0, 0)
SEED = 20261023
N_BOOT = 10000
DTRE = re.compile(r"^2026[\.\-]\d\d[\.\-]\d\d \d\d:\d\d:\d\d$")
DAYRE = re.compile(r"^(2026-\d\d-\d\d \d\d:\d\d:\d\d)")

COMMANDS = []


def run(cmd):
    COMMANDS.append(cmd)
    print(">>>", cmd)


def to_utc(ts):
    return ts - UTC_OFF


def parse_log_ts(s):
    return dt.datetime.strptime(re.sub(r",\d+$", "", s), "%Y-%m-%d %H:%M:%S")


def save_json(name, obj):
    p = os.path.join(RAW, name)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1, default=str)
    print("wrote", p)
    return p


def save_md(name, text):
    p = os.path.join(RAW, name)
    with open(p, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print("wrote", p)
    return p


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------- step 0
RUNNER_FILES = [os.path.join(LOGS, f) for f in
                ["unified_runner.log." + str(i) for i in range(10, 0, -1)] +
                ["unified_runner.log"]]


def load_runner_events():
    """Scan runner rotations for banners, switch lines, heartbeats, IPC fails."""
    banners, switches, fps, ipc = [], [], [], []
    beats = []
    for path in RUNNER_FILES:
        if not os.path.isfile(path):
            continue
        with io.open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if "Heartbeat OK" in line:
                    m = re.match(DAYRE, line)
                    if m:
                        beats.append(parse_log_ts(line[:23]))
                    continue
                if "UNIFIED RUNNER" in line and "Starting" in line:
                    banners.append({"ts_local": line[:23], "file": os.path.basename(path)})
                elif "SWITCH_STATE" in line:
                    m = re.search(r"SWITCH_STATE (.*)", line)
                    switches.append({"ts_local": line[:23], "state": m.group(1).strip()[:80],
                                     "file": os.path.basename(path)})
                elif "BUILD_FINGERPRINT" in line:
                    m = re.match(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)", line)
                    if m:
                        switches.append({"ts_local": m.group(1) + ",000", "state": "(BUILD_FINGERPRINT) " + line[23:110],
                                         "file": os.path.basename(path)})
                elif "IPC send failed" in line:
                    m = re.search(r"consecutive failures: (\d+)", line)
                    ipc.append({"ts_local": line[:23], "n": int(m.group(1)) if m else 1,
                                "line": line[24:120].strip()})
    return {"banners": banners, "switches": switches[:60], "ipc_fails": ipc, "heartbeats": beats}


def kpi_rows():
    rows = []
    with open(KPI, newline="", encoding="utf-8", errors="replace") as fh:
        for r in csv.DictReader(fh):
            try:
                ts = dt.datetime.strptime(r["timestamp_utc"], "%Y-%m-%d %H:%M:%S")
            except Exception:
                continue
            rows.append((ts, float(r["account_equity"])))
    rows.sort()
    return rows


def alive_intervals_from_kpi(rows):
    """Runner writes a ledger row every minute while alive. Merge rows with
    gaps <= 120s into alive intervals (UTC). [INFERRED basis: row cadence]."""
    iv = []
    for ts, _ in rows:
        if iv and (ts - iv[-1][1]) <= dt.timedelta(seconds=120):
            iv[-1][1] = ts
        else:
            iv.append([ts, ts])
    return iv


def journal_sessions(day_from, day_to):
    pat = os.path.join(os.path.expandvars(r"%APPDATA%\MetaQuotes\Terminal"),
                       "53785E099C927DB68A545C249CDBCE06", "logs", "2026xxxx.log")
    folder = os.path.dirname(pat)
    out = []
    for d in range(day_from, day_to + 1):
        p = os.path.join(folder, "2026%04d.log" % d)
        if not os.path.isfile(p):
            continue
        with io.open(p, "r", encoding="utf-16", errors="replace") as fh:
            txt = fh.read()
        lines = txt.splitlines()
        first = last = None
        starts = []
        stoplines = []
        for line in lines:
            m = re.match(r"[A-Z]{2}\t\d\t(\d\d:\d\d:\d\d\.\d\d\d)\tTerminal", line)
            if not m:
                m2 = re.match(r"[A-Z]{2}\t\d\t(\d\d:\d\d:\d\d\.\d\d\d)\t", line)
                if m2 and re.search(r"stopped with|shutdown with|exit with code", line):
                    stoplines.append(line[:160])
                continue
            if "started for" in line:
                starts.append(line[:170])
            if first is None:
                first = m.group(1)
            last = m.group(1)
        out.append({"file": os.path.basename(p), "first_ts": first, "last_ts": last,
                    "terminal_starts": starts, "stop_like_lines": stoplines[:6]})
    return out


def step0():
    run("analysis.py step0 -- runner events + kpi aliveness + journal sessions")
    ev = load_runner_events()
    beats = to_utc_series(ev["heartbeats"])
    hb_first_last = {}
    for ts in beats:
        d = ts.date().isoformat()
        rec = hb_first_last.setdefault(d, [ts, ts])
        rec[0] = min(rec[0], ts)
        rec[1] = max(rec[1], ts)
    hb_first_last = {k: [v[0].isoformat(sep=" "), v[1].isoformat(sep=" ")]
                     for k, v in sorted(hb_first_last.items())}

    rows = kpi_rows()
    ivs = alive_intervals_from_kpi(rows)
    kpi_day = {}
    byd = defaultdict(list)
    for ts, eq in rows:
        byd[ts.date().isoformat()].append((ts, eq))
    for d, lst in byd.items():
        kpi_day[d] = {"first_ts": lst[0][0].isoformat(sep=" "),
                      "last_ts": lst[-1][0].isoformat(sep=" "),
                      "rows": len(lst),
                      "last_equity": lst[-1][1]}

    def day_alive_hours(day):
        lo = dt.datetime.fromisoformat(day + " 00:00:00")
        hi = lo + dt.timedelta(days=1)
        tot = dt.timedelta()
        for a, b in ivs:
            s, e = max(a, lo), min(b, hi)
            if s <= e:
                tot += e - s
        return round(tot.total_seconds() / 3600.0, 2)

    days = [str((dt.date(2026, 10, 19) + dt.timedelta(days=i)).isoformat())
            for i in range(9)]  # Oct 19 .. Oct 27
    table = {}
    for d in ["2026-10-17", "2026-10-18"] + days:
        table[d] = {"kpi_alive_hours": day_alive_hours(d),
                    "heartbeat_first_last_utc": hb_first_last.get(d, ["none", "none"])}
    save_json("step0_runner_uptime.json", {
        "banners_local": ev["banners"],
        "switch_state_lines": ev["switches"],
        "ipc_send_failed": {
            "total": len(ev["ipc_fails"]),
            "first": ev["ipc_fails"][0] if ev["ipc_fails"] else None,
            "last": ev["ipc_fails"][-1] if ev["ipc_fails"] else None,
            "count_gt_1": sum(1 for x in ev["ipc_fails"] if x["n"] > 1),
            "max_consecutive_seen": max([x["n"] for x in ev["ipc_fails"]] or [0]),
        },
        "kpi_alive_hours_by_day": table,
        "kpi_day_summary": {d: kpi_day.get(d) for d in
                            ["2026-10-17", "2026-10-18"] + days},
        "ipc_interval_note": "[INFERRED] kpi ledger row cadence ~1/min while runner alive.",
    })

    jr = journal_sessions(1017, 1024)
    save_json("step0_terminal_journal.json", {r["file"]: r for r in jr})
    print("banners:", ev["banners"])


def to_utc_series(ts_list):
    return [to_utc(t) for t in ts_list]


# ---------------------------------------------------------------- step 1
def classify(comment):
    c = comment.strip()
    if c.startswith("SuperTrend"):
        return "ST"
    if c == "cab_managed" or c.startswith("cab"):
        return "CAB"
    if c.startswith("SNIPER"):
        return "Ghost"
    return "OTHER:" + c[:60]


def parse_report_full(path):
    raw = open(path, "rb").read()
    txt = raw.decode("utf-16") if raw[:2] == b"\xff\xfe" else raw.decode("utf-8", "replace")
    positions, deals = [], []
    section = None

    def f(s):
        try:
            return float(s.replace(" ", ""))
        except Exception:
            return 0.0

    for chunk in re.split(r"<tr", txt):
        cs = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", chunk, re.S)
        cs = [re.sub(r"\s+", " ", c.replace("&nbsp;", " ")).strip().replace("<b>", "").replace("</b>", "").strip() for c in cs]
        joined = " ".join(cs[:9])
        if len(cs) >= 6 and cs[0] == "Time" and cs[4] == "Direction":
            section = "deals"
            continue
        if section is None and len(cs) >= 14 and DTRE.match(cs[0]) and DTRE.match(cs[9]):
            positions.append(dict(
                ticket=cs[1], symbol=cs[2], side=cs[3].upper(), comment=cs[4],
                open_utc=dt.datetime.strptime(cs[0], "%Y.%m.%d %H:%M:%S"),
                close_utc=dt.datetime.strptime(cs[9], "%Y.%m.%d %H:%M:%S"),
                close_price=f(cs[10]), commission=f(cs[11]), swap=f(cs[12]), profit=f(cs[13])))
        elif section == "deals" and len(cs) >= 15 and DTRE.match(cs[0]):
            deals.append({"time": cs[0], "deal": cs[1], "symbol": cs[2], "d_type": cs[3],
                          "direction": cs[4], "volume": f(cs[5]), "price": f(cs[6]),
                          "commission": f(cs[9]), "fee": f(cs[10]), "swap": f(cs[11]),
                          "profit": f(cs[12]), "comment": cs[14] if len(cs) > 14 else ""})
    return positions, deals, deals


def alive_intervals():
    return alive_intervals_from_kpi(kpi_rows())


def in_alive(ts, ivs, pad=120):
    t = ts - dt.timedelta(seconds=pad)
    for a, b in ivs:
        if a <= ts <= b + dt.timedelta(seconds=pad):
            return True
    return False


def boot_ci(vals, seed, n=10000, pct=2.5):
    v = np.asarray(vals, float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, v.size, size=(n, v.size))
    means = v[idx].mean(axis=1)
    lo = float(np.percentile(means, pct))
    hi = float(np.percentile(means, 100 - pct))
    return lo, hi


def iid_lb(vals, seed=SEED, n=10000, pct=5.0):
    v = np.asarray(vals, float)
    if v.size == 0:
        return float("nan")
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, v.size, size=(n, v.size))
    return float(np.percentile(v[idx].mean(axis=1), pct))


def step1():
    run("analysis.py step1 -- W14 ledger from HTML (uploaded copy; terminal was down)")
    positions, deals, hdr = parse_report_full(REPORT)
    print("positions:", len(positions), "deal rows:", len(deals))
    save_json("step1_parse_meta.json", {"positions": len(positions), "deals": len(deals),
                                        "deals_header_fallback": None})

    # close reason: 'out' deals at the position's exact close time carry the
    # reason comment ([sl ...] / [tp ...] / exit tag).
    reason_by_key = defaultdict(list)
    for d in deals:
        if d["direction"] in ("out", "in/out"):
            key = (d["symbol"], d["time"])
            reason_by_key[key].append((d["comment"], d["price"]))
    ivs = alive_intervals()

    def enrich(t):
        key = (t["symbol"], t["close_utc"].strftime("%Y.%m.%d %H:%M:%S"))
        hh = [(c, p) for c, p in reason_by_key.get(key, []) if c]
        t["close_reason"] = hh[0][0] if hh else ""
        return t

    positions = [enrich(p) for p in positions]
    for p in positions:
        p["bot"] = classify(p["comment"])
        p["net"] = p["profit"] + p["commission"] + p["swap"]
    save_csv(positions)

    def block(name, lst):
        out = []
        sells = [t for t in lst if t["side"] == "SELL"]
        buys = [t for t in lst if t["side"] == "BUY"]
        nets = [t["net"] for t in lst]
        sorted_nets = sorted(nets, reverse=True)
        wr = round(100.0 * sum(1 for n in nets if n > 0) / len(nets), 1) if nets else 0
        rec = dict(name=name, n=len(lst), WR_pct=wr,
                   net=round(sum(nets), 2),
                   avg=round(sum(nets) / len(nets), 2) if lst else 0.0,
                   ex_top3_net=round(sum(nets) - sum(sorted_nets[:3]), 2) if len(nets) >= 3 else None,
                   buy_n=len(buys), sell_n=len(sells),
                   buy_net=round(sum(t["net"] for t in buys), 2),
                   sell_net=round(sum(t["net"] for t in sells), 2))
        out.append(rec)
        return rec

    w14 = [t for t in positions if W14_START <= t["close_utc"] <= W14_END]
    wk18 = [t for t in positions if WK18_START <= t["close_utc"] <= WK18_END]
    other_bots = sorted({t["comment"] for t in positions
                         if t["bot"].startswith("OTHER")})
    report_lines = []
    report_lines.append("# Step 1 - W14 trade ledger (HTML, true UTC)")
    report_lines.append("Source copy: ReportHistory-474167713.html in repo root "
                        "(exported 2026-10-24 ~07:14 UTC). Terminal was DOWN at analysis "
                        "time -> no fresh re-pull; uploaded copy used.")
    report_lines.append("")
    for t in w14:
        if not in_alive(t["close_utc"], ivs):
            report_lines.append("CLOSED-WHILE-RUNNER-NOT-ALIVE: %s %s %s %s net=%+.2f reason=%s"
                                % (t["close_utc"], t["ticket"], t["symbol"], t["bot"],
                                   t["net"], t["close_reason"]))
    report_lines.append("")
    report_lines.append("## W14 (closed %s .. %s) per bot" % (W14_START.date(), W14_END.date()))
    for bot in ("CAB", "ST", "Ghost", "OTHER"):
        lst = [t for t in w14 if t["bot"] == bot or
               (bot == "OTHER" and t["bot"].startswith("OTHER"))]
        if bot == "Ghost":
            continue
        if lst:
            report_lines.append(json.dumps(block(bot, lst), indent=1))
    report_lines.append("## Weekend closes Oct 17-18 (Oct 17 Sat, Oct 18 Sun)")
    for bot in ("CAB", "ST"):
        lst = [t for t in wk18 if t["bot"] == bot]
        if lst:
            report_lines.append(json.dumps(block(bot, lst), indent=1))
    report_lines.append("")
    report_lines.append("## per-trade rows W14")
    for t in sorted(w14, key=lambda x: x["close_utc"]):
        report_lines.append("%s %s %s %s side=%s vol-> net=%+.2f reason=%s alive=%s"
                            % (t["close_utc"], t["ticket"], t["symbol"], t["bot"], t["side"],
                               t["net"], t["close_reason"],
                               in_alive(t["close_utc"], ivs)))
    report_lines.append("")
    report_lines.append("## per-trade rows Oct 17-18")
    for t in sorted(wk18, key=lambda x: x["close_utc"]):
        report_lines.append("%s %s %s %s side=%s net=%+.2f reason=%s alive=%s"
                            % (t["close_utc"], t["ticket"], t["symbol"], t["bot"], t["side"],
                               t["net"], t["close_reason"],
                               in_alive(t["close_utc"], ivs)))
    save_md("step1_ledger.md", "\n".join(report_lines) + "\n")

    # CAB exit types from the W14 window
    cab = [t for t in w14 if t["bot"] == "CAB"]
    save_json("step1_cab_close_reasons.json",
              {t["ticket"]: t["close_reason"] for t in cab})
    save_md("step1_ghost_other.json", json.dumps(
        {"other_comments_reportwide": other_bots}, indent=1))

    # reconcile: closed P&L vs equity change
    rows = kpi_rows()
    e0 = None
    e1 = None
    for ts, eq in rows:
        if W14_START <= (ts + dt.timedelta(minutes=1)) and ts <= W14_END + dt.timedelta(minutes=1):
            if e0 is None:
                e0 = eq
            e1 = eq
    closed_sum = sum(t["net"] for t in w14)
    eq_change = e1 - e0 if (e0 is not None and e1 is not None) else None
    save_md("step1_reconcile.md", "\n".join([
        "closed_sum(W14) = %.2f" % closed_sum,
        "equity_change(equity at first kpi row in W14 window=%.2f -> last=%.2f) = %.2f"
        % (e0, e1, eq_change),
        "open-PnL difference (closed_sum - eq_change) = %.2f" % (closed_sum - eq_change),
        "Note: equity 'close' Friday Oct 23 = last kpi row on 2026-10-23."]))
    # Friday close equity
    last23 = [eq for ts, eq in rows if ts.date() == dt.date(2026, 10, 23)]
    save_json("step1_equity.json", {"equity_first_ws": e0, "equity_last_ws": e1,
                                    "equity_close_fri_oct23": last23[-1] if last23 else None,
                                    "closed_sum": round(closed_sum, 2),
                                    "eq_change": round(eq_change, 2) if eq_change else None})


def save_csv(trades):
    p = os.path.join(RAW, "step1_all_trades.csv")
    with open(p, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["close_utc", "weekday", "ticket", "symbol", "side", "bot",
                    "comment", "open_utc", "close_price", "commission", "swap",
                    "profit", "net", "close_reason"])
        for t in sorted(trades, key=lambda x: x["close_utc"]):
            w.writerow([t["close_utc"], t["close_utc"].strftime("%a"), t["ticket"],
                        t["symbol"], t["side"], t["bot"], t["comment"], t["open_utc"],
                        t["close_price"], t["commission"], t["swap"], t["profit"],
                        round(t["net"], 2), t["close_reason"]])
    print("wrote", p)


# ---------------------------------------------------------------- step 1b
def step1b():
    run("analysis.py step1b -- CAB exit-type tags from watcher logs (W14)")
    tags = {}
    exits = defaultdict(list)
    ivs = alive_intervals()
    for path in ([os.path.join(LOGS, "cab_watcher.log." + str(i)) for i in range(10, 0, -1)] +
                 [os.path.join(LOGS, "cab_watcher.log")]):
        if not os.path.isfile(path):
            continue
        with io.open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                m = DAYRE.match(line)
                if not m:
                    continue
                day = to_utc(parse_log_ts(m.group(1))).date().isoformat()
                if "2026-10-19" <= day <= "2026-10-23":
                    mo = re.search(r"Closed #(\d+) \| (.*?) \| P&L: ([-+.\d]+)", line)
                    if mo:
                        exits[mo.group(1)].append({"tag": mo.group(2).strip(),
                                                   "pnl": float(mo.group(3)),
                                                   "ts": line[:23]})
    save_json("step1b_cab_exit_tags.json", exits)
    stats = Counter()
    for tid, lst in exits.items():
        tt = " | ".join(sorted({x["tag"].split("|")[0] for x in lst}))
        stats[tt.split("|")[0]] += 1
    save_md("step1b_exit_tag_counts.md", "# CAB exit-tag counts (W14 tickets)\n" +
            json.dumps(stats, indent=1) + "\n\nunique tickets with a Closed line: %d" % len(exits))


# ---------------------------------------------------------------- step 2
def step2():
    run("analysis.py step2 -- R3 bootstrap (seed 20261023, 10k)")
    positions, deals, _ = parse_report_full(REPORT)
    for t in positions:
        t["bot"] = classify(t["comment"])
        t["net"] = t["profit"] + t["commission"] + t["swap"]
    last_close = max(t["close_utc"] for t in positions)

    def summarize(bot, lo, hi=None, label=""):
        bt = [t for t in positions if R3_START <= t["close_utc"] <= (hi or last_close)
              and t["bot"] == bot]
        nets = [t["net"] for t in bt]
        lb = iid_lb(nets)
        wk = defaultdict(list)
        for t in bt:
            wk[t["close_utc"].isocalendar()[:2]].append(t["net"])
        rngs = np.random.default_rng(SEED)
        stats = []
        for _ in range(10000):
            pick = rngs.integers(0, len(wk), size=len(wk))
            keys = list(wk.keys())
            vals = [v for j in pick for v in wk[keys[j]]]
            stats.append(np.mean(vals))
        return dict(bot=bot, label=label, n=len(bt), mean=round(float(np.mean(nets)), 4),
                    iid_lb=round(lb, 4), wblock_lb=round(float(np.percentile(stats, 5)), 4),
                    weeks=len(wk),
                    verdict=("PASS" if lb > 0 else "FAIL"),
                    nlb=min(nets), ngt0=sum(1 for n in nets if n > 0))

    rows = [summarize("CAB", R3_START, W14_END, "W14 incl"),
            summarize("ST", R3_START, W14_END, "W14 incl"),
            summarize("CAB", R3_START, WK18_END, "W12-W13 only"),
            summarize("ST", R3_START, WK18_END, "W12-W13 only")]
    lines = ["# Step 2 - R3 verdict (Amendment A1 method)",
             "window: closed %s .. %s (weekends incl), last close in file = %s"
             % (R3_START, W14_END, last_close),
             "",
             "| bot | window | n | mean | iid LB | weekly-block LB (sens) | weeks | verdict |",
             "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append("| %s | %s | %d | %+.4f | %+.4f | %+.4f | %d | %s |"
                     % (r["bot"], r["label"], r["n"], r["mean"], r["iid_lb"],
                        r["wblock_lb"], r["weeks"], r["verdict"]))
    lines += ["",
              "Black: verbatim nothing changed in method; no symbol cut, no",
              "auto switch-off: per A1(c) record FAILED/PASSED only."]
    # compare to research/w14_prep/r3_amended_status.md numbers
    prev = {"CAB": {"n": 221, "mean": 0.0191, "iid_lb": -1.0550, "verdict": "FAIL"},
            "ST": {"n": 159, "mean": -1.0215, "iid_lb": -1.8303, "verdict": "FAIL"}}
    lines += ["", "## diff vs research/w14_prep/r3_amended_status.md (fixed-method baseline)"]
    for r in rows[:2]:
        p = prev[r["bot"]]
        lines.append("- %s: n %d vs %d (delta %+d); mean %+.4f vs %+.4f (delta %+.4f); "
                     "iid_lb %+.4f vs %+.4f (delta %+.4f); verdict %s"
                     % (r["bot"], r["n"], p["n"], r["n"] - p["n"], r["mean"], p["mean"],
                        r["mean"] - p["mean"], r["iid_lb"], p["iid_lb"],
                        r["iid_lb"] - p["iid_lb"], r["verdict"]))
    lines += ["(Baseline numbers above are as printed in that file: window ended "
              "2026-10-23 20:57:53, same seed/method.)"]
    save_md("step2_r3.md", "\n".join(lines) + "\n")
    save_json("step2_r3.json", rows)


# ---------------------------------------------------------------- step 3
def step3():
    run("analysis.py step3 -- min equity since Oct 12 (kpi_ledger)")
    rows = kpi_rows()
    sel = [(ts, eq) for ts, eq in rows if ts >= dt.datetime(2026, 10, 12)]
    tsmin, eqmin = min(sel, key=lambda x: x[1])
    ivs = alive_intervals()
    gaps = []
    prev = None
    for ts, eq in sel:
        if prev is not None and (ts - prev) > dt.timedelta(minutes=3):
            gaps.append((prev.isoformat(sep=" "), ts.isoformat(sep=" "),
                         round((ts - prev).total_seconds() / 3600, 2)))
        prev = ts
    save_md("step3_equity.md", "\n".join([
        "# Step 3 - R4 equity",
        "MIN equity since 2026-10-12 (min-of-ledger basis): $%.2f at %s UTC" % (eqmin, tsmin),
        "distance to $6,000: $%.2f" % (6000.0 - eqmin),
        "equity < 6000 at any ledger row since Oct 12: %s" % ("YES" if eqmin < 6000 else "NO"),
        "",
        "ledger gaps (>3 min) in that range, i.e. rows absent while the runner was down:",
        "| from (UTC) | to (UTC) | hours |",
        "|---|---|---|"] +
        ["| %s | %s | %.2f |" % (g[0], g[1], g[2]) for g in gaps]))
    save_json("step3_equity.json", {"min_equity": eqmin, "min_ts": str(tsmin),
                                    "gaps": gaps})
    print("min equity", eqmin, "at", tsmin, "na", "gaps:", len(gaps))


# ---------------------------------------------------------------- step 5 helpers
def scan_watcher(tokens, days=None):
    files = [os.path.join(LOGS, "cab_watcher.log." + str(i)) for i in range(10, 0, -1)]
    files.append(os.path.join(LOGS, "cab_watcher.log"))
    files = [f for f in files if os.path.isfile(f)]
    counts = defaultdict(Counter)  # day -> Counter[token]

    for path in files:
        with io.open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                m = DAYRE.match(line)
                if not m:
                    continue
                day = to_utc(parse_log_ts(m.group(1))).date()
                if days is not None and day.isoformat() not in days:
                    continue
                for tok, pat in tokens.items():
                    if re.search(pat, line):
                        counts[str(day)][tok] += 1
    return counts


TOK = {
    "GHOST_LIQ_GATE_PASS": r"GHOST_LIQ_GATE_PASS",
    "GHOST_LIQ_GATE_BLOCK": r"GHOST_LIQ_GATE_BLOCK",
    "GHOST_LIQ_GATE_FAILOPEN": r"GHOST_LIQ_GATE_FAILOPEN",
    "GHOST_LIQ_GATE_EXCEPTION": r"GHOST_LIQ_GATE_EXCEPTION",
    "GHOST_FIRE_SUMMARY": r"GHOST_FIRE_SUMMARY",
    "GHOST_CACHE_FIRE": r"GHOST_CACHE_FIRE",
    "FIRE_201_VIRTUAL": r"FIRE_201_VIRTUAL",
    "KR_SYNC_NOTICE": r"KR_SYNC_NOTICE",
    "FILL_NO_SL": r"FILL_NO_SL",
    "IMMEDIATE_EXIT": r"IMMEDIATE_EXIT",
    "circuit_breaker": r"[Cc]ircuit breaker",
    "dead_thread": r"dead[-_ ]thread|dead Thread",
    "CRITICAL": r"\[CRITICAL\]",
    "ERROR": r"\[ERROR\]",
}


def step5a():
    run(os.path.basename(os.path.abspath("analysis.py")) + " step5a -- watcher tokens")
    days = {str((dt.date(2026, 10, 17) + dt.timedelta(days=i)).isoformat()) for i in range(7)}
    counts = scan_watcher(TOK, days)
    lines = ["# Step 5a - Ghost/ops token counts per UTC day",
             "tokens from cab_watcher.log rotations (logs are UTC+3, day bucketed UTC)",
             "",
             "| UTC day | " + " | ".join(sorted(TOK)) + " |",
             "|---|" + "---|" * len(TOK)]
    for d in sorted(counts):
        c = counts[d]
        lines.append("| %s | " % d + " | ".join(str(c.get(t, 0)) for t in sorted(TOK)) + " |")
    totals = sum(counts.values(), Counter())
    lines.append("| TOTAL 10-17..23 | " + " | ".join(str(totals.get(t, 0)) for t in sorted(TOK)) + " |")
    # fire summaries detail in W14
    save_md("step5a_tokens.md", "\n".join(lines) + "\n")
    save_json("step5a_tokens.json", {d: dict(v) for d, v in counts.items()})
    detail = []
    for path in [f for f in [os.path.join(LOGS, "cab_watcher.log." + str(i)) for i in range(10, 0, -1)] +
                 [os.path.join(LOGS, "cab_watcher.log")] if os.path.isfile(f)]:
        with io.open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if "GHOST_CACHE_FIRE" in line or "FIRE_SUMMARY gate=FIRE" in line:
                    m = DAYRE.match(line)
                    if not m:
                        continue
                    d = to_utc(parse_log_ts(m.group(1))).date().isoformat()
                    if d in days:
                        detail.append(line.strip()[:200])
    save_md("step5a_fire_lines.md", "\n".join(["# GHOST_CACHE_FIRE / FIRE_SUMMARY(gate=FIRE) lines in W14-adjacent week (UTC-bucketed days 10-17..10-23)"] + detail))


# ---------------------------------------------------------------- step 5b
def step5b():
    run("analysis.py step5b -- ST hold distribution W14 (HTML) + DECAYING_TIMEOUT (runner logs)")
    positions, deals, _ = parse_report_full(REPORT)
    for t in positions:
        t["bot"] = classify(t["comment"])
    st = [t for t in positions if t["bot"] == "ST" and W14_START <= t["close_utc"] <= W14_END]
    for t in st:
        t["dur_h"] = (t["close_utc"] - t["open_utc"]).total_seconds() / 3600.0
        t["net"] = t["profit"] + t["commission"] + t["swap"]
    over2h = [t for t in st if t["dur_h"] > 2]
    c26 = [t for t in st if 2 <= t["dur_h"] <= 6]
    nets26 = [t["net"] for t in c26]
    lo, hi = (boot_ci(nets26, SEED) if nets26 else (None, None))
    dec = []
    for path in (os.path.join(LOGS, "supertrend_runner.log"),):
        with io.open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if "DECAYING_TIMEOUT" in line:
                    m = DAYRE.match(line)
                    if not m:
                        continue
                    day = to_utc(parse_log_ts(m.group(1))).date().isoformat()
                    if "2026-10-19" <= day <= "2026-10-23":
                        dec.append(line.strip()[:220])
    lines = ["# Step 5b - ST hold metrics W14",
             "ST closed W14: n=%d | >2h hold share: %d (%.1f%%)"
             % (len(st), len(over2h), 100 * len(over2h) / len(st) if st else 0),
             "2-6h cohort: n=%d net=%.2f avg=%.2f CI95=[%s, %s]" %
             (len(c26), sum(nets26), np.mean(nets26) if nets26 else 0, lo, hi),
             "DECAYING_TIMEOUT lines in W14 (runner log): %d" % len(dec)]
    lines += dec[:40]
    save_md("step5b_st.md", "\n".join(lines) + "\n")
    save_json("step5b_st.json", {
        "n": len(st), "pct_over_2h": round(100 * len(over2h) / len(st), 1) if st else 0,
        "cohort_2_6h": {"n": len(c26), "net": round(sum(nets26), 2),
                        "mean": round(float(np.mean(nets26)), 2) if nets26 else 0,
                        "ci95": lo, "ci95_hi": hi},
        "decaying_timeout_lines": dec})


# ---------------------------------------------------------------- step 5c
def step5c():
    run("analysis.py step5c -- ghost_shadow_fills.csv rows/day")
    p = os.path.join(LOGS, "ghost_shadow_fills.csv")
    rows = list(csv.DictReader(open(p, newline="", encoding="utf-8", errors="replace")))
    day = Counter()
    for r in rows:
        if len(r) == 0:
            continue
        vals = "".join(r.values())
        m = re.search(r"(\d{4}-\d\d-\d\d)", vals)
        if m:
            day[m.group(1)] += 1
    save_md("step5c_shadow.md", "\n".join([
        "# Step 5c - Ghost 202 shadow writer",
        "last file timestamp: %s" % os.path.getmtime(p),
        "rows/day:", ""]+[str(d) for d in sorted(day.items())]) + "\n")
    save_json("step5c_shadow.json", {d: dict(day) for d in [d for d in day]})
    print(rows[-1] if rows else "no rows")


# ---------------------------------------------------------------- step 5d
def step5d():
    run("analysis.py step5d -- Track B OB shadow counts W14")
    p = os.path.join(LOGS, "cab_ob_shadow.log")
    zones = set()
    fills = 0
    other = Counter()
    with io.open(p, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = DAYRE.match(line)
            if not m:
                continue
            day = to_utc(parse_log_ts(m.group(1))).date().isoformat()
            if not ("2026-10-19" <= day <= "2026-10-23"):
                continue
            if "CAB_OB_VIRTUAL_FILL" in line:
                fills += 1
                sym = re.search(r"symbol=(\S+)", line)
                obct = re.search(r"ob_candle_time=(\S+ ?\S+)", line)
                dr = re.search(r"direction=(\S+)", line)
                if sym and obct and dr:
                    zones.add((sym.group(1), dr.group(1), obct.group(1)))
            else:
                other[line[24:40].strip()] += 1
    save_md("step5d_track_b.md", "\n".join(
        ["# Step 5d - Track B (CAB_OB shadow) W14",
         "raw virtual fills W14: %d" % fills,
         "unique zones (symbol,direction,ob_candle_time): %d" % len(zones),
         "zones:"] + [str(z) for z in sorted(zones)]))
    save_json("step5d_track_b.json", {"fills": fills, "unique_zones": len(zones),
                                      "zone_list": [": ".join(z) for z in sorted(zones)],
                                      "other_lines": dict(other)})


# ---------------------------------------------------------------- step 5e
def step5e():
    run("analysis.py step5e -- IMMEDIATE_EXIT W14 stats")
    days = {"2026-10-19", "2026-10-20", "2026-10-21", "2026-10-22", "2026-10-23"}
    rows = []
    stats = {}
    for path in ([os.path.join(LOGS, "cab_watcher.log." + str(i)) for i in range(10, 0, -1)] +
                 [os.path.join(LOGS, "cab_watcher.log")]):
        if not os.path.isfile(path):
            continue
        with io.open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if "IMMEDIATE_EXIT #" not in line:
                    continue
                m = DAYRE.match(line)
                if not m:
                    continue
                d = to_utc(parse_log_ts(m.group(1))).date().isoformat()
                if d not in days:
                    continue
                t = re.search(r"#(\d+) \| R=([-\d.]+) \| held=(-?\d+)min \| sl_dist_pts=([-\d.]+)", line)
                if t:
                    rows.append({"utc": line[:20], "day": d, "ticket": t.group(1),
                                 "R": float(t.group(2)), "held_min": int(t.group(3)),
                                 "sl_dist_pts": float(t.group(4))})
    if rows:
        rs = [r["R"] for r in rows]
        stats = {"n": len(rows), "avg_R": round(float(np.mean(rs)), 3),
                 "avg_held_min": round(float(np.mean([r["held_min"] for r in rows])), 1),
                 "avg_sl_dist_pts": round(float(np.mean([r["sl_dist_pts"] for r in rows])), 1)}
    # does the IE/R2 replay artifact exist?
    art = []
    for root, _, fnames in os.walk(os.path.join(ROOT, "research")):
        for f in fnames:
            low = f.lower()
            if ("immediate" in low or "ie_replay" in low or "r2_" in low) and (low.endswith(".md") or low.endswith(".csv") or low.endswith(".json")):
                art.append(os.path.join(root, f))
    save_md("step5e_immediate_exit.md", "\n".join(
        ["# Step 5e - IMMEDIATE_EXIT in W14", json.dumps(stats, indent=1),
         "lines:", ""] + [str(r) for r in rows]) + "\n" +
        "\nR2/IE replay artifact candidates: " + json.dumps(art, indent=1))
    save_json("step5e_immediate_exit.json", {"stats": stats, "rows": rows, "artifacts": art})


# ---------------------------------------------------------------- step 5f
def step5f():
    run("analysis.py step5f -- ERR/CRIT counts + top messages (runner logs)")
    files = [f for f in [os.path.join(LOGS, "unified_runner.log." + str(i)) for i in range(10, 0, -1)] +
             [os.path.join(LOGS, "unified_runner.log")] if os.path.isfile(f)]
    counts = defaultdict(Counter)
    msgs = Counter()
    for path in files:
        with io.open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                m = DAYRE.match(line)
                if not m:
                    continue
                d = to_utc(parse_log_ts(m.group(1))).date().isoformat()
                lvl = "CRIT" if "] CRITICAL |" in line else ("ERR" if "] ERROR |" in line else None)
                if lvl:
                    counts[d][lvl] += 1
                    parts = re.split(r"\] (?:ERROR|CRITICAL) \|", line, maxsplit=1)
                    body = re.sub(r"#\d+", "#N", (parts[-1].strip()[:120] if parts[-1].strip() else line[-90:]))

                    msgs[body] += 1
                # also watcher criticals? no.
    lines = ["# Step 5f - ERROR/CRITICAL counts by day (runner logs)",
             "| day | CRIT | ERR |", "|---|---|---|"]
    for d in sorted(counts):
        lines.append("| %s | %d | %d |" % (d, counts[d]["CRIT"], counts[d]["ERR"]))
    # top10
    tot_c = sum(v["CRIT"] for v in counts.values())
    tot_e = sum(v["ERR"] for v in counts.values())
    save_md("step5f_errors.md", "\n".join(lines + [
        "",
        "TOTAL CRIT across Oct: %d ; TOTAL ERR: %d" % (tot_c, tot_e),
        "top 10 distinct messages:", ""] +
        ["%-6s %s" % (v, k[:190]) for k, v in msgs.most_common(13) if t_pass(k)]))
    save_json("step5f_errors.json",
              {d: dict(v) for d, v in counts.items()},
              )
    save_md("step5f_errors_top.json", json.dumps(msgs.most_common(20), indent=1))


def lvl_mk(lvl):
    return "[CRITICAL]" if lvl == "CRIT" else "[ERROR]"


def t_pass(k):
    return True


# ---------------------------------------------------------------- step 4 wrapper & main
def main():
    import sys
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    what = what.replace("--", "")
    with open(os.path.join(RAW, "commands.json"), "w", encoding="utf-8") as fh:
        pass
    if what == "step0" or what == "all":
        step0()
    if what == "step1" or what == "all":
        step1()
    if what == "step1b" or what == "all":
        step1b()
    if what == "step2" or what == "all":
        step2()
    if what == "step3" or what == "all":
        step3()
    if what == "step5a" or what == "all":
        step5a()
    if what == "step5b" or what == "all":
        step5b()
    if what == "step5c" or what == "all":
        step5c()
    if what == "step5d" or what == "all":
        step5d()
    if what == "step5e" or what == "all":
        step5e()
    if what == "step5f" or what == "all":
        step5f()
    if what in ("cmdlist",):
        pass


if __name__ == "__main__":
    main()
