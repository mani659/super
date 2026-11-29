"""freq.py (research/w13_st_probe3) READ-ONLY -> st_signal_frequency.md
Bar-level signal frequency (one evaluation per CLOSED M30 bar) vs actually-taken trades.
"""
import sys, os, csv, pickle, calendar, datetime as dt
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from collections import defaultdict
from st_engine import Config, Engine, build_df

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
raw = pickle.load(open(os.path.join(ROOT, "research", "w13_st_probe2", "raw.pkl"), "rb"))
trades = list(csv.DictReader(open(os.path.join(ROOT, "research", "w13_st_probe", "st_trades.csv"), encoding="utf-8")))
def e(s): return calendar.timegm(dt.datetime.strptime(s, "%Y-%m-%d %H:%M:%S").timetuple())
LO, HI = e("2026-08-17 00:00:00"), e("2026-10-16 23:59:59")

daily = defaultdict(lambda: [0, 0, 0])   # day -> [flip, cont, taken]
tot = [0, 0]
for s in sorted(set(r["symbol"] for r in trades)):
    a = raw["rates"][(s, "M30")]
    cfg = Config(symbol=s)
    eng = Engine(cfg)
    full = build_df(a, None, cfg)
    if len(full) < 260: continue
    sts = eng.calculate_supertrends(full)
    of, _ = eng.perform_clustering(sts)
    cur = sts[min(sts, key=lambda x: abs(x - of))]
    trend = np.asarray(cur["trend"])
    close = full["close"].to_numpy(float); high = full["high"].to_numpy(float)
    vol = full["tick_volume"].to_numpy(float); vma = full["volume_ma"].to_numpy(float)
    tsn = full.index.values.astype("datetime64[s]").astype(np.int64)
    for i in range(250, len(full)):
        if not (LO <= tsn[i] <= HI): continue
        if vol[i] <= vma[i]*cfg.volume_multiplier: continue
        day = dt.datetime.utcfromtimestamp(int(tsn[i])).strftime("%Y-%m-%d")
        if trend[i] != trend[i-1]:
            tot[0] += 1; daily[day][0] += 1
        elif trend[i] == 1 and close[i] > high[i-4:i-1].max():
            tot[1] += 1; daily[day][1] += 1
for r in trades:
    daily[r["open_utc"][:10]][2] += 1

L = []
L.append("Basis: one evaluation per CLOSED M30 bar (a fast proxy for the bot's per-bar signal; the live bot re-checks")
L.append("every 30 s within the bar, so intra-bar repeats are NOT counted here). Volume gate applied (tick_volume >")
L.append("volume_ma*1.2). Times UTC. Window Aug17-Oct16 2026. This is a frequency overview, not a trade simulation.")
L.append("")
L.append("# Signal frequency vs taken trades")
L.append("")
L.append("- Total FLIP signals: **%d**; total CONTINUATION signals: **%d**; total signals: **%d**." % (tot[0], tot[1], tot[0]+tot[1]))
L.append("- Taken ST trades in window: **%d** (further gated live by max_positions=1 and the session gate)." % len(trades))
L.append("- Implied take-rate (trades / signals) ~ **%.1f%%**." % (100.0*len(trades)/(tot[0]+tot[1]) if (tot[0]+tot[1]) else 0))
L.append("")
L.append("## Per day")
L.append("")
L.append("| day | FLIP | CONT | signals | taken |")
L.append("|---|---|---|---|---|")
for d in sorted(daily):
    f, c, tk = daily[d]
    L.append("| %s | %d | %d | %d | %d |" % (d, f, c, f+c, tk))
open(os.path.join(HERE, "st_signal_frequency.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("wrote st_signal_frequency.md  FLIP=%d CONT=%d trades=%d" % (tot[0], tot[1], len(trades)))
