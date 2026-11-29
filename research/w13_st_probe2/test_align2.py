import sys, csv, calendar
sys.stdout.reconfigure(encoding="utf-8")
import datetime as dt
import MetaTrader5 as mt5
PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=PATH)
rows = list(csv.DictReader(open(r"C:\Users\ABRAR\Desktop\MT5Bot\Super\research\w13_st_probe\st_trades.csv", encoding="utf-8")))
def epoch(t): return calendar.timegm(t.timetuple())
for r in rows[1:9]:
    o = dt.datetime.strptime(r["open_utc"], "%Y-%m-%d %H:%M:%S")
    e = float(r["entry_px"])
    b = mt5.copy_rates_range(r["symbol"], mt5.TIMEFRAME_M1, epoch(o-dt.timedelta(minutes=10)), epoch(o+dt.timedelta(minutes=10)))
    if b is None or not len(b):
        print(r["ticket"], r["symbol"], "no bars"); continue
    hit = None
    for x in b:
        if x['low'] - 1e-9 <= e <= x['high'] + 1e-9:
            hit = dt.datetime.utcfromtimestamp(int(x['time'])); break
    print(r["ticket"], r["symbol"], "open=", r["open_utc"], "entry=", e,
          "contains=", hit, "bar0=", dt.datetime.utcfromtimestamp(int(b[0]['time'])), "n=", len(b))
mt5.shutdown()
