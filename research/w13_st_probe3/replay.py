"""replay.py (research/w13_st_probe3) READ-ONLY.
Validates numpy==verbatim, then replays every ST entry with the bot's own signal code.
Writes st_replay_raw.csv (one row per trade per variant) and prints fidelity/timing.
"""
import sys, os, csv, time, pickle
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import pandas as pd
from st_engine import Config, Engine, build_df

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ST = os.path.join(ROOT, "research", "w13_st_probe", "st_trades.csv")
RAW = os.path.join(ROOT, "research", "w13_st_probe2", "raw.pkl")

raw = pickle.load(open(RAW, "rb"))
trades = list(csv.DictReader(open(ST, encoding="utf-8")))
def e(s):
    import calendar, datetime as dt
    return calendar.timegm(dt.datetime.strptime(s, "%Y-%m-%d %H:%M:%S").timetuple())

# ---- arrays ----
M30 = {}; M1 = {}
for s in set(r["symbol"] for r in trades):
    a = raw["rates"][(s, "M30")]
    M30[s] = a
    b = raw["rates"][(s, "M1")]
    M1[s] = b

cfg = Config()  # effective live defaults (see INPUTS.txt)
eng = Engine(cfg)

# ---- equivalence check: numpy vs verbatim on a few real windows ----
diffs = []
for s in ["XAUUSDm", "ETHUSDm"]:
    a = M30[s]
    for idx in (len(a) - 5, len(a) - 200, 1000):
        win = a[max(0, idx-999):idx+1]
        df = build_df(win, None, cfg)
        if len(df) < 200:
            continue
        v = eng.calculate_supertrends_verbatim(df)
        n = eng.calculate_supertrends(df)
        for k in v:
            diffs.append(int(np.max(np.abs(np.asarray(v[k]["trend"]) - n[k]["trend"]))))
            diffs.append(float(np.max(np.abs(np.asarray(v[k]["output"]) - n[k]["output"]))))
print("equivalence max trend diff:", max(diffs[0::2]), " max output diff:", max(diffs[1::2]))

def forming_override(m1, bar_open, upto):
    m = (m1["time"] >= bar_open) & (m1["time"] <= upto)
    if not m.any():
        return None
    o = m1[m]
    return dict(open=float(o["open"][0]), high=float(o["high"].max()),
                low=float(o["low"].min()), close=float(o["close"][-1]),
                tick_volume=int(o["tick_volume"].sum()))

def replay_one(sym, bar_open, upto, variant):
    a = M30[sym]
    t = a["time"].astype(np.int64)
    idx = int(np.searchsorted(t, bar_open))
    if idx >= len(t) or t[idx] != bar_open:
        return None
    if idx < 250:
        return None
    win = a[max(0, idx-999):idx+1]
    m1 = M1[sym]
    ov_entry = forming_override(m1, bar_open, upto)
    if ov_entry is None:
        return None
    full = build_df(win, ov_entry, cfg)          # df with forming bar as of 'upto'
    if len(full) < 200:
        return None
    if variant == "B":
        sts = eng.calculate_supertrends(full); of, _ = eng.perform_clustering(sts)
        sig, stage, info = eng.generate_signal(full, sts, of)
        df_live = full
    else:  # A: ST from first M1 bar (~bar_open+30s), gate/close from 'upto'
        first = forming_override(m1, bar_open, bar_open + 30)
        if first is None:
            first = ov_entry
        df_st = build_df(win, first, cfg)
        sts = eng.calculate_supertrends(df_st); of, _ = eng.perform_clustering(sts)
        sig, stage, info = eng.generate_signal(full, sts, of)
        df_live = full
    current_st = sts[min(sts.keys(), key=lambda x: abs(x - of))]
    tr = np.asarray(current_st["trend"])
    cur = int(tr[-1]); prev = int(tr[-2])
    # flip / continuation independent flags
    flip = 1 if cur > prev else (-1 if cur < prev else 0)
    N = 3
    cont = 0; agree = info.get("agree"); tot = len(sts)
    if cur == 1:
        exp = 1
        agreeing = sum(1 for st in sts.values() if int(np.asarray(st["trend"])[-1]) == exp)
        if agreeing >= max(3, tot // 3):
            rh = float(df_live["high"].iloc[-(N+1):-1].max())
            if float(df_live["close"].iloc[-1]) > rh:
                cont = 1
    # trend age
    age = 0
    j = len(tr) - 1
    while j > 0 and tr[j] == tr[j-1]:
        j -= 1
    age = (len(tr) - 1) - j
    st_line = float(current_st["output"][-1])
    atr = float(df_live["atr"].iloc[-1])
    return dict(of=of, cur=cur, prev=prev, stage=stage, sig=sig, flip=flip, cont=cont,
                agree=agree, tot=tot, age=age, st_line=st_line, atr=atr,
                er8=eng._compute_efficiency_ratio(df_live, 8),
                vol_ratio=float(df_live["tick_volume"].iloc[-1]) / max(float(df_live["volume_ma"].iloc[-1]), 1e-9),
                prev3h=float(df_live["high"].iloc[-4:-1].max()),
                prev3l=float(df_live["low"].iloc[-4:-1].min()),
                close_live=float(df_live["close"].iloc[-1]))

out = []
t0 = time.time()
for i, r in enumerate(trades):
    sym = r["symbol"]; o = e(r["open_utc"]); bar_open = o - (o % 1800); upto = o - (o % 60)
    for variant in ("A", "B"):
        res = replay_one(sym, bar_open, upto, variant)
        rec = dict(ticket=r["ticket"], symbol=sym, side=r["side"], era=r["era"],
                   entry=r["open_utc"], minutes_in_bar=round((o - bar_open)/60.0, 3),
                   variant=variant)
        if res is None:
            rec.update(dict(stage="data_gap", sig="", flip=0, cont=0, repro=0))
        else:
            rec.update(res)
            want = 1 if r["side"] == "BUY" else -1
            rec["repro"] = 1 if res["sig"] == want else 0
            rec["etype"] = ("BOTH" if (res["flip"] and res["cont"]) else
                            "FLIP" if res["flip"] else
                            "CONTINUATION" if res["cont"] else "NONE")
        out.append(rec)
    if (i+1) % 100 == 0:
        print("...", i+1, "trades", round(time.time()-t0, 1), "s")

cols = ["ticket","symbol","side","era","entry","variant","minutes_in_bar","stage","sig",
        "flip","cont","etype","repro","cur","prev","of","age","st_line","atr","er8",
        "vol_ratio","prev3h","prev3l","close_live","agree","tot"]
with open(os.path.join(HERE, "st_replay_raw.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader()
    for rec in out:
        w.writerow({c: rec.get(c, "") for c in cols})
print("runtime %.1fs" % (time.time()-t0))
for variant in ("A", "B"):
    v = [x for x in out if x["variant"] == variant]
    rep = sum(x["repro"] for x in v)
    print("variant", variant, "reproduced %d/%d = %.1f%%" % (rep, len(v), 100.0*rep/len(v)))
    from collections import Counter
    print("   stages:", dict(Counter(x["stage"] for x in v)))
