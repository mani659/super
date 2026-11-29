"""common.py - shared loaders for w13_st_probe2."""
import os, csv, pickle, calendar
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ST_CSV = r"C:\Users\ABRAR\Desktop\MT5Bot\Super\research\w13_st_probe\st_trades.csv"

def load():
    raw = pickle.load(open(os.path.join(HERE, "raw.pkl"), "rb"))
    trades = list(csv.DictReader(open(ST_CSV, encoding="utf-8")))
    return raw, trades

def arr(sym, tf, raw):
    a = raw["rates"].get((sym, tf))
    return None if a is None else a

def t2e(s):
    return calendar.timegm(__import__("datetime").datetime.strptime(s, "%Y-%m-%d %H:%M:%S").timetuple())

def iso_week(s):
    import datetime as dt
    return dt.datetime.strptime(s[:10], "%Y-%m-%d").isocalendar()[1]
