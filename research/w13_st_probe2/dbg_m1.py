import sys, calendar
sys.stdout.reconfigure(encoding="utf-8")
import datetime as dt
import MetaTrader5 as mt5
PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=PATH)
def ep(t): return calendar.timegm(t.timetuple())
s="XAUUSDm"
for label, a, b in [("int-big", dt.datetime(2026,8,1), dt.datetime(2026,10,18)),
                    ("dt-big", dt.datetime(2026,8,1), dt.datetime(2026,10,18)),
                    ("int-week", dt.datetime(2026,8,16), dt.datetime(2026,8,23)),
                    ("dt-week", dt.datetime(2026,8,16), dt.datetime(2026,8,23))]:
    if label.startswith("int"):
        r = mt5.copy_rates_range(s, mt5.TIMEFRAME_M1, ep(a), ep(b))
    else:
        r = mt5.copy_rates_range(s, mt5.TIMEFRAME_M1, a, b)
    print(label, 0 if r is None else len(r))
# count available M1
r = mt5.copy_rates_from_pos(s, mt5.TIMEFRAME_M1, 0, 200000)
print("from_pos 200000 ->", 0 if r is None else len(r))
if r is not None and len(r):
    print(" M1 first", dt.datetime.utcfromtimestamp(int(r[0]['time'])), "last", dt.datetime.utcfromtimestamp(int(r[-1]['time'])))
mt5.shutdown()
