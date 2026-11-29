import sys, csv
sys.stdout.reconfigure(encoding="utf-8")
import datetime as dt
import MetaTrader5 as mt5
PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=PATH)
rows = list(csv.DictReader(open(r"C:\Users\ABRAR\Desktop\MT5Bot\Super\research\w13_st_probe\st_trades.csv", encoding="utf-8")))
def bar(sym, t0, t1):
    return mt5.copy_rates_range(sym, mt5.TIMEFRAME_M1, t0, t1)
# test: for a few trades, pull M1 around open and see which bar contains entry_px
for r in rows[:8]:
    o = dt.datetime.strptime(r["open_utc"], "%Y-%m-%d %H:%M:%S")
    e = float(r["entry_px"])
    b = bar(r["symbol"], o - dt.timedelta(minutes=5), o + dt.timedelta(minutes=5))
    if b is None or not len(b):
        print(r["ticket"], r["symbol"], "no bars"); continue
    hit = None
    for x in b:
        if x['low'] - 1e-9 <= e <= x['high'] + 1e-9:
            hit = dt.datetime.utcfromtimestamp(int(x['time'])); break
    print(r["ticket"], r["symbol"], r["side"], "open=", r["open_utc"], "entry=", e,
          "first_bar_contains_entry=", hit, "bar0=", dt.datetime.utcfromtimestamp(int(b[0]['time'])), "oC=", round(float(b[0]['open']),3), round(float(b[0]['close']),3))
mt5.shutdown()
