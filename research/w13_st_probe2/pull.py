"""pull.py (research/w13_st_probe2) READ-ONLY. Pulls M1/M15/M30/H1 + symbol_info + deals."""
import sys, os, csv, calendar, pickle
sys.stdout.reconfigure(encoding="utf-8")
import datetime as dt
import MetaTrader5 as mt5

PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
ST = r"C:\Users\ABRAR\Desktop\MT5Bot\Super\research\w13_st_probe\st_trades.csv"
def epoch(t): return calendar.timegm(t.timetuple())

ok = mt5.initialize(path=PATH)
assert ok, mt5.last_error()
ai = mt5.account_info()
assert ai.login == 474167713, "NOT logged into 474167713: %s" % ai.login
print("connected login", ai.login)

rows = list(csv.DictReader(open(ST, encoding="utf-8")))
syms = sorted(set(r["symbol"] for r in rows))
print("symbols:", syms)

TFS = {"M1": mt5.TIMEFRAME_M1, "M15": mt5.TIMEFRAME_M15, "M30": mt5.TIMEFRAME_M30, "H1": mt5.TIMEFRAME_H1}
START = {"M1": dt.datetime(2026, 8, 15), "M15": dt.datetime(2026, 7, 1),
         "M30": dt.datetime(2026, 7, 1), "H1": dt.datetime(2026, 5, 1)}
END = dt.datetime(2026, 10, 18)

info = {}
rates = {}
for s in syms:
    si = mt5.symbol_info(s)
    if si is None:
        mt5.symbol_select(s, True); si = mt5.symbol_info(s)
    info[s] = dict(point=si.point, digits=si.digits, trade_tick_value=si.trade_tick_value,
                   trade_tick_size=si.trade_tick_size, trade_contract_size=si.trade_contract_size,
                   volume_min=si.volume_min, volume_step=si.volume_step, spread=si.spread,
                   currency_profit=si.currency_profit, currency_base=si.currency_base)
    for name, tf in TFS.items():
        a = mt5.copy_rates_range(s, tf, epoch(START[name]), epoch(END))
        if a is None or len(a) == 0:
            a = mt5.copy_rates_range(s, tf, START[name], END)
        rates[(s, name)] = None if a is None else a
    print(s, "M1", 0 if rates[(s, 'M1')] is None else len(rates[(s, 'M1')]),
          "H1", 0 if rates[(s, 'H1')] is None else len(rates[(s, 'H1')]))

# deals over the report period (for stop-out anatomy)
d0 = epoch(dt.datetime(2026, 8, 1)); d1 = epoch(dt.datetime(2026, 10, 18))
deals = mt5.history_deals_get(d0, d1)
deals = [] if deals is None else [d._asdict() for d in deals]
print("deals:", len(deals))

pickle.dump({"info": info, "rates": rates, "deals": deals, "login": ai.login,
             "pulled_utc": dt.datetime.utcnow().isoformat()},
            open(os.path.join(HERE, "raw.pkl"), "wb"))
mt5.shutdown()
print("saved raw.pkl")
