import sys
sys.stdout.reconfigure(encoding="utf-8")
import datetime as dt
import MetaTrader5 as mt5
PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=PATH)
now = dt.datetime.utcnow()
print("utcnow (real):", now)
for sym in ["XAUUSDm"]:
    r = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M1, 0, 1)
    t = dt.datetime.utcfromtimestamp(int(r[0]['time']))
    print(sym, "last M1 bar epoch-as-utc:", t, " delta_vs_utc_now_min:", (t-now).total_seconds()/60)
    tk = mt5.symbol_info_tick(sym)
    print(sym, "tick.time epoch-as-utc:", dt.datetime.utcfromtimestamp(int(tk.time)), "tick.time_msc:", dt.datetime.utcfromtimestamp(int(tk.time_msc/1000)))
# history window probe
d0 = dt.datetime(2026,8,15)
d1 = dt.datetime(2026,10,18)
r = mt5.copy_rates_range("XAUUSDm", mt5.TIMEFRAME_M1, d0, d1)
print("M1 range rows 2026-08-15..10-18:", 0 if r is None else len(r))
if r is not None and len(r):
    print(" first:", dt.datetime.utcfromtimestamp(int(r[0]['time'])), " last:", dt.datetime.utcfromtimestamp(int(r[-1]['time'])))
mt5.shutdown()
print("done")
