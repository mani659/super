"""explore_report.py (research/w13_close) -- READ-ONLY.
Census the MT5 report comment strings so W13 bots can be classified by comment.
"""
import sys, re, os
sys.stdout.reconfigure(encoding="utf-8")
import datetime as dt
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
REPORT = os.path.join(ROOT, "ReportHistory-474167713.html")

raw = open(REPORT, "rb").read()
t = raw.decode("utf-16") if raw[:2] == b"\xff\xfe" else raw.decode("utf-8", "replace")
rows = re.split(r"<tr", t)
dtre = re.compile(r"^2026\.\d\d\.\d\d \d\d:\d\d:\d\d$")
census_all = Counter()
census_w13 = Counter()
census_w12 = Counter()
n_rows = 0
for r in rows:
    cs = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S)
    cs = [re.sub(r"\s+", " ", c.replace("&nbsp;", " ")).strip() for c in cs]
    if len(cs) >= 14 and dtre.match(cs[0]) and dtre.match(cs[9]):
        n_rows += 1
        comment = cs[4]
        key = comment[:24]
        census_all[key] += 1
        try:
            cl = dt.datetime.strptime(cs[9], "%Y.%m.%d %H:%M:%S")
        except Exception:
            continue
        if dt.datetime(2026, 10, 12) <= cl <= dt.datetime(2026, 10, 16, 23, 59, 59):
            census_w13[key] += 1
        if dt.datetime(2026, 10, 5) <= cl <= dt.datetime(2026, 10, 9, 23, 59, 59):
            census_w12[key] += 1

print("parsed position rows:", n_rows)
print("\nALL-TIME comment prefixes (top 30):")
for k, v in census_all.most_common(30):
    print("  %6d  %r" % (v, k))
print("\nOct 12-16 comment prefixes:")
for k, v in census_w13.most_common():
    print("  %6d  %r" % (v, k))
print("\nOct 5-9 comment prefixes:")
for k, v in census_w12.most_common():
    print("  %6d  %r" % (v, k))
