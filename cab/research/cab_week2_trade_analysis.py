"""cab_week2_trade_analysis.py -- READ-ONLY.

Source of truth: ReportHistory-262924445.xlsx (positions + deals tables) and
cab_watcher_production.log. No MT5 import, no order, no config change.
"""
import warnings
import datetime as dt
import re
import json
from collections import Counter, defaultdict

warnings.filterwarnings("ignore")
import openpyxl

XLSX = r"C:\Users\ABRAR\Desktop\MT5Bot\Super\cab\ReportHistory-262924445.xlsx"
LOG = r"C:\Users\ABRAR\Desktop\MT5Bot\Super\cab\cab_watcher_production.log"
W2_LO = dt.datetime(2026, 10, 25, 0, 0, 0)
W2_HI = dt.datetime(2026, 11, 2, 0, 0, 0)

wb = openpyxl.load_workbook(XLSX, data_only=True)
ws = wb.active
rows = [[c.value for c in r] for r in ws.iter_rows()]
hdr = next(i for i, r in enumerate(rows) if r[:2] == ["Time", "Position"])
recs = []
for r in rows[hdr + 1:]:
    if not (isinstance(r[0], str) and r[0].count(".") == 2):
        break
    recs.append(r)
# close deals section for exit-reason comments
deals_hdr = next(i for i, r in enumerate(rows) if r[:1] == ["Time"] and len(r) > 1 and "Deal" in str(r[1:2]))
deals = []
for r in rows[deals_hdr + 1:]:
    if not (isinstance(r[0], str) and r[0].count(".") >= 2):
        continue
    deals.append(r)


def s2t(s):
    return dt.datetime.strptime(s, "%Y.%m.%d %H:%M:%S")


# deals: Time,Deal,Symbol,Type,Direction,Volume,Price,Order,Cost,Commission,Fee,Swap,Profit,Balance,Comment
close_comment = {}
for d in deals:
    if len(d) < 15 or not isinstance(d[0], str) or d[0].count(".") != 2:
        continue
    if str(d[4]) in ("out", "in/out"):
        if d[14]:
            close_comment.setdefault(str(d[1]) + "_" + d[0][-8:], d[14])

w2 = []
for r in recs:
    ct = s2t(r[8])
    if not (W2_LO <= ct < W2_HI):
        continue
    net = float(r[13] or 0) + float(r[12] or 0) + float(r[11] or 0)
    w2.append(dict(open=r[0][:10], pos=r[1], sym=r[2], side=r[3], vol=r[4],
                   close=ct, net=round(net, 2), sl=r[6], tp=r[7],
                   close_px=r[9], dur_h=round((ct - s2t(r[0])).total_seconds() / 3600, 2)))

# log metadata: METRICS rows
meta = defaultdict(dict)
for line in open(LOG, encoding="utf-8", errors="replace"):
    if "[METRICS]" not in line or "|" not in line:
        continue
    m = re.search(r"METRICS\] HARVESTED \| ID (\d+) \|", line)
    if not m:
        continue
    tid = m.group(1)
    f = lambda name: (re.search(name + r"\s+([^\|]+)", line) or [None, ""])[1].strip()
    entry = meta[tid]
    entry.setdefault("ID", m.group(1))
    entry.setdefault("exit", f("Exit:"))
    entry.setdefault("dur", f("Dur:"))
    entry.setdefault("sub", f("Sub:"))
    entry.setdefault("mfe", f("MFE:"))

# manual-close detection: no METRICS entry for that ticket, and log never shows 'Closed #ticket'
closed_log = set()
for line in open(LOG, encoding="utf-8", errors="replace"):
    for m in re.finditer(r"(?:KILLED|Closed) #(\d+)|HARVESTED \| ID (\d+)", line):
        closed_log.add(m.group(1) or m.group(2))

out = []
for t in w2:
    md = meta.get(str(t["pos"]), {})
    bot_managed = str(t["pos"]) in closed_log
    t["exit"] = md.get("exit", "") or "manual/OTHER"
    t["dur_log"] = md.get("dur", "")
    t["sub"] = md.get("sub", "")
    t["bot_managed"] = bot_managed
    out.append(t)

n = len(out)
net = sum(t["net"] for t in out)
wins = [t for t in out if t["net"] > 0]
print("W2 (closes 2026-10-25 .. 2026-11-01): n=%d net=$%.2f WR=%.1f%%"
      % (n, net, 100 * len(wins) / n if n else 0))
print()
print("--- per-trade ---")
for t in sorted(out, key=lambda x: x["close"]):
    tag = t["exit"] or "manual/no-exit-tag"
    print("%-18s %s %s %s lot=%s net=$%+.2f dur=%ss exit=%s bot_managed=%s sub=%s"
          % (str(t["close"]), t["sym"], t["side"], t["pos"], t["vol"], t["net"],
             t["dur_h"], tag, t["bot_managed"], t["sub"]))
print()
print("--- per exit tag (log classification) ---")
agg = defaultdict(lambda: dict(n=0, net=0.0, win=0))
for t in out:
    tag = t["exit"] or "manual/no-exit-tag"
    key = tag.split("|")[0]
    agg[key]["n"] += 1
    agg[key]["net"] += t["net"]
    agg[key]["win"] += 1 if t["net"] > 0 else 0
for k, v in sorted(agg.items(), key=lambda kv: kv[1]["net"]):
    print("%-28s n=%-3d net=$%+9.2f avg=$%+8.2f WR=%5.1f%%"
          % (k, v["n"], v["net"], v["net"] / v["n"], 100 * v["win"] / v["n"]))

print()
print("--- book split (log Sub:) ---")
book = defaultdict(lambda: dict(n=0, net=0.0))
for t in out:
    sub = (t["sub"] or "UNKNOWN")
    book[sub]["n"] += 1
    book[sub]["net"] += t["net"]
for k, v in sorted(book.items()):
    print("%-20s n=%-3d net=$%+9.2f" % (k, v["n"], v["net"]))

print()
unmanaged = [t for t in out if not t["bot_managed"]]
print("closes with NO bot 'Closed #' line (manual / broker-side):")
for t in unmanaged:
    print("  %s tickets=%s sym=%s net=$%+.2f" % (str(t["close"]), t["pos"], t["sym"], t["net"]))

json.dump(out, open(r"C:\Users\ABRAR\Desktop\MT5Bot\Super\cab\research\week2_trades.json", "w"), indent=1, default=str)
print("wrote cab/research/week2_trades.json")
