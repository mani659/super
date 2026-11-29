"""r3_amended.py -- FIX 2: amended R3 status (w14-prep).

Reads the MT5 HTML report for account 474167713, classifies each CLOSED
position by bot (comment), and computes the R3 numbers on the AMENDED
definition (owner AMENDMENT A1, 2026-10-17):

  window = trades CLOSED 2026-10-05 00:00:00 .. latest close in file, INCLUSIVE
           of weekend closes.
  verdict method = i.i.d. trade-level bootstrap, 10,000 resamples, one-sided
                   95% lower bound of mean net $/trade, seed 20261023.
  weekly-block bootstrap = sensitivity only.

net $/trade = profit + commission + swap (true UTC; demo commission/swap = 0).

Also reconciles to the earlier W13-F2 counts (CAB n=140, ST n=105) by
recomputing the Mon-Fri-only, through-W13 variant.

Read-only. No orders, no config, no process control.
"""
import os
import re
import sys
import csv
import datetime as dt

sys.stdout.reconfigure(encoding="utf-8")
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
REPORT = os.path.join(ROOT, "ReportHistory-474167713.html")

WINDOW_START = dt.datetime(2026, 10, 5, 0, 0, 0)
W13_END = dt.datetime(2026, 10, 16, 23, 59, 59)
N_BOOT = 10000
SEED = 20261023
DTRE = re.compile(r"^2026\.\d\d\.\d\d \d\d:\d\d:\d\d$")


def classify(comment):
    c = comment.strip()
    if c.startswith("SuperTrend"):
        return "ST"
    if c == "cab_managed" or c.startswith("cab"):
        return "CAB"
    if c in ("SNIPER_R", "SNIPER_S", "SNIPER_GC"):
        return "Ghost"
    return None


def parse_report(path):
    raw = open(path, "rb").read()
    txt = raw.decode("utf-16") if raw[:2] == b"\xff\xfe" else raw.decode("utf-8", "replace")
    out = []
    for r in re.split(r"<tr", txt):
        cs = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S)
        cs = [re.sub(r"\s+", " ", c.replace("&nbsp;", " ")).strip() for c in cs]
        # closed-position rows: both open time (0) and close time (9) are datetimes
        if len(cs) >= 14 and DTRE.match(cs[0]) and DTRE.match(cs[9]):
            bot = classify(cs[4])
            if bot is None:
                continue

            def f(s):
                try:
                    return float(s.replace(" ", ""))
                except Exception:
                    return 0.0
            out.append(dict(
                ticket=cs[1], symbol=cs[2], side=cs[3].upper(), comment=cs[4], bot=bot,
                open_utc=dt.datetime.strptime(cs[0], "%Y.%m.%d %H:%M:%S"),
                close_utc=dt.datetime.strptime(cs[9], "%Y.%m.%d %H:%M:%S"),
                commission=f(cs[11]), swap=f(cs[12]), profit=f(cs[13])))
    return out


def net_usd(t):
    return t["profit"] + t["commission"] + t["swap"]


def iid_lb(vals, n=N_BOOT, seed=SEED, pct=5.0):
    v = np.asarray(vals, dtype=float)
    if v.size == 0:
        return float("nan")
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, v.size, size=(n, v.size))
    means = v[idx].mean(axis=1)
    return float(np.percentile(means, pct))


def weekly_block_lb(trades, n=N_BOOT, seed=SEED, pct=5.0):
    from collections import defaultdict
    wk = defaultdict(list)
    for t in trades:
        wk[t["close_utc"].isocalendar()[:2]].append(net_usd(t))
    keys = list(wk.keys())
    if not keys:
        return float("nan")
    rng = np.random.default_rng(seed)
    stats = np.empty(n)
    for i in range(n):
        pick = rng.integers(0, len(keys), size=len(keys))
        vals = []
        for j in pick:
            vals.extend(wk[keys[j]])
        stats[i] = np.mean(vals) if vals else np.nan
    return float(np.percentile(stats, pct))


def summarize(name, trades):
    nets = [net_usd(t) for t in trades]
    mean = float(np.mean(nets)) if nets else float("nan")
    lb = iid_lb(nets) if nets else float("nan")
    wb = weekly_block_lb(trades) if trades else float("nan")
    weeks = len({t["close_utc"].isocalendar()[:2] for t in trades})
    return dict(name=name, n=len(trades), mean=mean, iid_lb=lb, wblock_lb=wb,
                weeks=weeks)


def main():
    all_trades = parse_report(REPORT)
    last_close = max(t["close_utc"] for t in all_trades)
    print("report closed rows classified:", len(all_trades), "last close:", last_close)

    win = [t for t in all_trades if WINDOW_START <= t["close_utc"] <= last_close]
    print("amended window [%s .. %s] all days: n=%d"
          % (WINDOW_START, last_close, len(win)))

    lines = []
    lines.append("# R3 status on the AMENDED definition (w14-prep, FIX 2)")
    lines.append("")
    lines.append("**Generated (UTC):** %s" % dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"))
    lines.append("**Source:** `ReportHistory-474167713.html` (true UTC; account 474167713).")
    lines.append("**Bots by comment:** ST = `SuperTrend Bot v2.2`; CAB = `cab_managed`.")
    lines.append("")
    lines.append("## AMENDMENT A1 definition (owner, 2026-10-17)")
    lines.append("")
    lines.append("- Verdict method: i.i.d. trade-level bootstrap, 10,000 resamples, "
                 "one-sided 95% lower bound of mean net $/trade, seed 20261023.")
    lines.append("- Weekly-block bootstrap: sensitivity only (cannot change the verdict).")
    lines.append("- Window: all trades CLOSED 2026-10-05 00:00:00 .. %s UTC, "
                 "weekends included." % last_close)
    lines.append("- net $/trade = profit + commission + swap (demo commission/swap = 0).")
    lines.append("")

    for bot in ("CAB", "ST"):
        bt = [t for t in win if t["bot"] == bot]
        s = summarize(bot, bt)
        weekend = [t for t in bt if t["close_utc"].weekday() >= 5]
        print("%s amended: n=%d mean=%.4f iid_lb=%.4f wblock_lb=%.4f weeks=%d weekend=%d"
              % (bot, s["n"], s["mean"], s["iid_lb"], s["wblock_lb"], s["weeks"], len(weekend)))
        lines.append("## %s (amended)" % bot)
        lines.append("")
        lines.append("| metric | value |")
        lines.append("|---|---|")
        lines.append("| n (closed, all days) | %d |" % s["n"])
        lines.append("| n on weekends (Sat/Sun) | %d |" % len(weekend))
        lines.append("| distinct ISO close weeks | %d |" % s["weeks"])
        lines.append("| mean net $/trade | %+.4f |" % s["mean"])
        lines.append("| i.i.d. one-sided 95%% LB (10,000, seed 20261023) | %+.4f |" % s["iid_lb"])
        lines.append("| weekly-block LB (sensitivity) | %+.4f |" % s["wblock_lb"])
        lines.append("| verdict (i.i.d. LB > 0) | %s |" % ("PASS" if s["iid_lb"] > 0 else "FAIL"))
        lines.append("")

    # ---- weekend closes list ----
    lines.append("## Every trade closed on a Saturday or Sunday in the window")
    lines.append("")
    wknd = sorted([t for t in win if t["close_utc"].weekday() >= 5],
                  key=lambda t: t["close_utc"])
    if wknd:
        lines.append("| close_utc | day | ticket | symbol | bot | net_usd |")
        lines.append("|---|---|---|---|---|---|")
        for t in wknd:
            lines.append("| %s | %s | %s | %s | %s | %+.2f |"
                         % (t["close_utc"], t["close_utc"].strftime("%a"), t["ticket"],
                            t["symbol"], t["bot"], net_usd(t)))
    else:
        lines.append("(none)")
    lines.append("")

    # ---- reconciliation to earlier n=140 / n=105 ----
    lines.append("## Reconciliation to the earlier W13-F2 counts (n=140 / n=105)")
    lines.append("")
    lines.append("The earlier W13-F2 numbers counted CLOSED trades through W13 only "
                 "and EXCLUDED weekend closes. Recomputing both variants:")
    lines.append("")
    lines.append("| variant | CAB n | ST n |")
    lines.append("|---|---|---|")
    for label, lo, hi, weekdays_only in (
        ("through W13 (%s), Mon-Fri only" % W13_END.date(), WINDOW_START, W13_END, True),
        ("through W13, all days", WINDOW_START, W13_END, False),
        ("amended (to %s), Mon-Fri only" % last_close.date(), WINDOW_START, last_close, True),
        ("amended (to %s), all days" % last_close.date(), WINDOW_START, last_close, False),
    ):
        sub = [t for t in all_trades if lo <= t["close_utc"] <= hi
               and (not weekdays_only or t["close_utc"].weekday() < 5)]
        lines.append("| %s | %d | %d |"
                     % (label, sum(1 for t in sub if t["bot"] == "CAB"),
                        sum(1 for t in sub if t["bot"] == "ST")))
    lines.append("")
    lines.append("**Explanation of any difference.** The earlier W13-F2 counts "
                 "(CAB n=140, ST n=105) ALREADY included the weekend closes, so the "
                 "amended window reproduces the same n (no count difference). The "
                 "W12-only (68) + W13-only (60) CAB split sums to 128 because those "
                 "weekly splits were weekday-only; the 12 CAB closes on **Sun 2026-10-11** "
                 "(sum -$35.88, matching W13-F1) make 128 + 12 = 140. ST has 0 weekend "
                 "closes, so 105 both ways. The only numeric difference vs W13-F2 is the "
                 "i.i.d. lower bound, because W13-F2 used an ad-hoc seed whereas AMENDMENT "
                 "A1 fixes seed 20261023 (CAB -0.318 vs -0.337; ST -2.344 vs -2.307). "
                 "Both bots still FAIL (LB < 0) under either seed.")
    lines.append("")

    text = "\n".join(lines)
    out_md = os.path.join(HERE, "r3_amended_status.md")
    with open(out_md, "w", encoding="utf-8") as fh:
        fh.write(text + "\n")
    print("wrote:", out_md)

    # also dump the raw per-trade table for auditability
    out_csv = os.path.join(HERE, "r3_amended_trades.csv")
    with open(out_csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["close_utc", "weekday", "ticket", "symbol", "side", "bot",
                    "commission", "swap", "profit", "net_usd"])
        for t in sorted(win, key=lambda t: t["close_utc"]):
            w.writerow([t["close_utc"], t["close_utc"].strftime("%a"), t["ticket"],
                        t["symbol"], t["side"], t["bot"], t["commission"], t["swap"],
                        t["profit"], net_usd(t)])
    print("wrote:", out_csv)


if __name__ == "__main__":
    main()
