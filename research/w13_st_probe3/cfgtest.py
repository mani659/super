"""cfgtest.py (research/w13_st_probe3) READ-ONLY.
Side-check: does using config.json per-symbol ST factors reproduce entries better than the
dataclass defaults that unified_runner actually wires in?  (variant A only)
"""
import sys, os, csv, json, calendar, datetime as dt
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from st_engine import Config, Engine, build_df
import pickle

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
raw = pickle.load(open(os.path.join(ROOT, "research", "w13_st_probe2", "raw.pkl"), "rb"))
trades = list(csv.DictReader(open(os.path.join(ROOT, "research", "w13_st_probe", "st_trades.csv"), encoding="utf-8")))
jc = json.load(open(os.path.join(ROOT, "config", "config.json"), encoding="utf-8"))
def e(s): return calendar.timegm(dt.datetime.strptime(s, "%Y-%m-%d %H:%M:%S").timetuple())

def forming(m1, bo, upto):
    m = (m1["time"] >= bo) & (m1["time"] <= upto)
    if not m.any(): return None
    o = m1[m]
    return dict(open=float(o["open"][0]), high=float(o["high"].max()), low=float(o["low"].min()),
                close=float(o["close"][-1]), tick_volume=int(o["tick_volume"].sum()))

def repro(cfgmode):
    rep = 0; n = 0
    for r in trades:
        s = r["symbol"]
        if cfgmode == "cfgjson":
            sc = jc["symbols"].get(s, {})
            cfg = Config(symbol=s, min_factor=sc.get("min_factor", 1.0), max_factor=sc.get("max_factor", 5.0),
                         factor_step=sc.get("factor_step", 0.5), cluster_choice=sc.get("cluster_choice", "Best"),
                         volume_multiplier=sc.get("volume_multiplier", 1.2))
        else:
            cfg = Config(symbol=s)
        eng = Engine(cfg)
        o = e(r["open_utc"]); bo = o - (o % 1800); upto = o - (o % 60)
        a = raw["rates"][(s, "M30")]; t = a["time"].astype(np.int64)
        idx = int(np.searchsorted(t, bo))
        if idx >= len(t) or t[idx] != bo or idx < 250: continue
        m1 = raw["rates"][(s, "M1")]
        ov = forming(m1, bo, upto)
        if ov is None: continue
        full = build_df(a[max(0, idx-999):idx+1], ov, cfg)
        if len(full) < 200: continue
        first = forming(m1, bo, bo+30) or ov
        df_st = build_df(a[max(0, idx-999):idx+1], first, cfg)
        sts = eng.calculate_supertrends(df_st); of, _ = eng.perform_clustering(sts)
        sig, stage, info = eng.generate_signal(full, sts, of)
        want = 1 if r["side"] == "BUY" else -1
        n += 1
        if sig == want: rep += 1
    return rep, n

for mode in ("defaults", "cfgjson"):
    rep, n = repro(mode)
    print(mode, "reproduced %d/%d = %.1f%%" % (rep, n, 100.0*rep/n))
