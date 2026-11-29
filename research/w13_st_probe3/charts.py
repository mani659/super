"""charts.py (research/w13_st_probe3) READ-ONLY - generates PNG charts explaining the ST model + entry logic.
Uses st_engine for the verbatim signal logic. No production files touched.
"""
import sys, os, csv, pickle, calendar, datetime as dt
sys.path.insert(0, r"C:\Users\ABRAR\AppData\Local\Temp\opencode\mplibs")
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from sklearn.cluster import KMeans
from st_engine import Config, Engine, build_df

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
raw = pickle.load(open(os.path.join(ROOT, "research", "w13_st_probe2", "raw.pkl"), "rb"))
trades = list(csv.DictReader(open(os.path.join(ROOT, "research", "w13_st_probe", "st_trades.csv"), encoding="utf-8")))
trmap = {r["ticket"]: r for r in trades}
etypes = list(csv.DictReader(open(os.path.join(HERE, "st_entry_types.csv"), encoding="utf-8")))
def e(s): return calendar.timegm(dt.datetime.strptime(s, "%Y-%m-%d %H:%M:%S").timetuple())
def F(x):
    try: return float(x)
    except: return 0.0

# ============ CHART 1: entry decision flow ============
fig, ax = plt.subplots(figsize=(9.5, 12)); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 20)
def box(x, y, w, h, txt, fc="#eef3fb", ec="#33507a", fs=9, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.08", fc=fc, ec=ec, lw=1.4))
    ax.text(x+w/2, y+h/2, txt, ha="center", va="center", fontsize=fs, weight="bold" if bold else "normal", wrap=True)
def arrow(x1, y1, x2, y2, txt="", color="#33507a"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=14, lw=1.4, color=color))
    if txt: ax.text((x1+x2)/2+0.12, (y1+y2)/2, txt, fontsize=8, color=color, va="center")
ax.text(5, 19.4, "SuperTrend v2.2 — how an entry is decided (verbatim from core/supertrend_bot.py)", ha="center", fontsize=11, weight="bold")
box(2.6, 18.0, 4.8, 0.9, "M30 bar (forming), checked every 30 s\n(SUPERTREND_INTERVAL=30)", fc="#fdeede", ec="#a15c11", bold=True)
arrow(5, 18.0, 5, 17.3)
box(1.6, 16.2, 6.8, 1.0, "Compute ATR(10), hl2, norm_volatility\nand 9 SuperTrends: factor = 1.0, 1.5, 2.0 … 5.0", bold=True)
arrow(5, 16.2, 5, 15.5)
box(1.6, 14.2, 6.8, 1.2, "Score each factor: average vol_adj_perf over the LAST 100 bars\n(EMA profitability of price_change x sign(prev close - prev band))")
arrow(5, 14.2, 5, 13.5)
box(1.6, 12.3, 6.8, 1.1, "KMeans(n_clusters=3) on the 9 scores  ->  sort centres\n-> 'Best' cluster  ->  optimal_factor = mean of factors in it", fc="#e7f6e7", ec="#1f7a1f", bold=True)
arrow(5, 12.3, 5, 11.6)
box(1.6, 10.5, 6.8, 1.0, "Read trend[-1] vs trend[-2] on the SuperTrend at optimal_factor")
arrow(5, 10.5, 5, 9.9)
box(1.6, 8.9, 3.0, 0.95, "Volume gate:\ntick_vol > vol_ma*1.2 ?", fc="#fdeeee", ec="#a11717")
arrow(4.6, 9.37, 6.0, 9.37, "no -> NO TRADE", color="#a11717")
arrow(3.1, 8.9, 3.1, 8.2, "yes")
box(1.6, 7.0, 3.0, 1.1, "trend up-flip\n-> BUY ;  down-flip\n-> SELL", fc="#e7f6e7", ec="#1f7a1f", bold=True)
box(5.4, 7.0, 3.0, 1.1, "no flip -> CONTINUATION:\n>=3 of 9 factors agree up\nAND close > max(prev 3 highs)\n-> BUY", fc="#e7f6e7", ec="#1f7a1f", bold=True)
box(1.6, 5.2, 6.8, 0.9, "Then the runner's gates: session gate, max_positions=1,\n(conviction gate OFF), lot cap -> order_send", fc="#fdeede", ec="#a15c11")
arrow(5, 5.2, 5, 4.5); box(2.6, 3.6, 4.8, 0.9, "BROKER SL (~1R) / TP (~3.4R)\n+ ST's own trend-management exits", fc="#f2e7f6", ec="#6a1f7a")
plt.tight_layout(); plt.savefig(os.path.join(HERE, "chart1_logic_flow.png"), dpi=115, bbox_inches="tight"); plt.close()
print("chart1_logic_flow.png")

# ============ CHART 2: K-means factor selection (real example) ============
s = "XAUUSDm"; a = raw["rates"][(s, "M30")]; cfg = Config(symbol=s); eng = Engine(cfg)
full = build_df(a, None, cfg); sts = eng.calculate_supertrends(full)
factors = sorted(sts.keys())
perf = np.array([np.asarray(sts[f]["vol_adj_perf"])[-100:].mean() for f in factors]).reshape(-1, 1)
km = KMeans(n_clusters=3, random_state=42, n_init=10).fit(perf)
order = np.argsort(km.cluster_centers_.flatten()); names = {order[0]: "Worst", order[1]: "Average", order[2]: "Best"}
cols = {"Worst": "#d9534f", "Average": "#f0ad4e", "Best": "#5cb85c"}
chosen_factors = [f for i, f in enumerate(factors) if names[km.labels_[i]] == "Best"]
chosen = float(np.mean(chosen_factors)) if chosen_factors else float(factors[int(np.argmax(perf.flatten()))])
fig, ax = plt.subplots(figsize=(9, 5))
bars = ax.bar([str(f) for f in factors], perf.flatten(), color=[cols[names[l]] for l in km.labels_], edgecolor="k", zorder=3)
for i, f in enumerate(factors):
    ax.text(i, perf[i, 0] + (0.0004 if perf[i, 0] >= 0 else -0.0011), names[km.labels_[i]], ha="center", fontsize=8)
ax.set_xlabel("SuperTrend factor"); ax.set_ylabel("mean vol-adjusted performance (last 100 bars)")
ax.set_title("K-means picks the factor whose RECENT performance is best — not a next-candle probability\n(example: XAUUSDm, all history)")
ax.grid(axis="y", alpha=0.3, zorder=0)
ax.text(0.99, 0.03, "optimal_factor = mean(Best-cluster factors) = %.2f" % chosen, transform=ax.transAxes, ha="right", fontsize=9, color="#1f7a1f")
plt.tight_layout(); plt.savefig(os.path.join(HERE, "chart2_kmeans_factor.png"), dpi=115); plt.close()
print("chart2_kmeans_factor.png")

# ============ CHART 3: two example trades (candles + ST + entry/SL/TP) ============
def pick(pred):
    for r in etypes:
        try:
            if pred(r): return r
        except: pass
    return None
late_loser = pick(lambda r: r["etype"] == "CONTINUATION" and F(r["minutes_in_bar"]) >= 20 and F(r["net_pnl"]) < -15)
early_win = pick(lambda r: r["etype"] == "CONTINUATION" and 5 <= F(r["minutes_in_bar"]) < 15 and F(r["net_pnl"]) > 20)
print("late loser:", late_loser["ticket"] if late_loser else None, "| early win:", early_win["ticket"] if early_win else None)

def draw_trade(ax, tr):
    tt = trmap[tr["ticket"]]
    s = tr["symbol"]; a = raw["rates"][(s, "M30")]
    t = a["time"].astype(np.int64); o = a["open"].astype(float); h = a["high"].astype(float); l = a["low"].astype(float); c = a["close"].astype(float)
    idx = int(np.searchsorted(t, e(tt["open_utc"])))
    cfg = Config(symbol=s); eng = Engine(cfg); full = build_df(a, None, cfg)
    sts = eng.calculate_supertrends(full)
    fk = min(sts.keys(), key=lambda x: abs(x - F(tr.get("optimal_factor") or 0) or x))
    # align: build_df drops first rows; find offset
    full_t = full.index.values.astype("datetime64[s]").astype(np.int64)
    off = int(np.searchsorted(t, full_t[0]))
    lo, hi = idx - 45, idx + 22
    x = np.arange(lo, hi)
    for i in range(lo, hi):
        col = "#26a69a" if c[i] >= o[i] else "#ef5350"
        ax.plot([i, i], [l[i], h[i]], color=col, lw=0.8)
        ax.add_patch(plt.Rectangle((i-0.3, min(o[i], c[i])), 0.6, max(abs(c[i]-o[i]), (h[i]-l[i])*0.02), color=col))
    si = np.arange(lo, hi) - off
    si = si[(si >= 0) & (si < len(full))]
    xs = si + off
    up = np.asarray(sts[fk]["trend"]); out = np.asarray(sts[fk]["output"])
    ax.plot(xs[up[si] == 1], out[si][up[si] == 1], color="#2e7d32", lw=1.6, label="ST (up)")
    ax.plot(xs[up[si] == 0], out[si][up[si] == 0], color="#c62828", lw=1.6, label="ST (down)")
    ent = F(tt["entry_px"]); sl = F(tt["sl"]); tp = F(tt["tp"])
    ax.axhline(ent, color="#1565c0", ls=":", lw=1.1); ax.axhline(sl, color="#c62828", ls="--", lw=1.0); ax.axhline(tp, color="#2e7d32", ls="--", lw=1.0)
    ax.scatter([idx], [ent], marker="^" if tt["side"] == "BUY" else "v", s=90, color="#1565c0", zorder=5)
    ax.text(idx, sl, " SL", color="#c62828", fontsize=7, va="bottom"); ax.text(idx, tp, " TP", color="#2e7d32", fontsize=7, va="top")
    ax.set_title("%s %s #%s  | %s | entry %.1f min into bar | net %+.2f (%.2fR) | MFE %.2fR" % (
        s, tr["side"], tr["ticket"], tr["etype"], F(tr["minutes_in_bar"]), F(tr["net_pnl"]), F(tr["fin_r"]), F(tr["mfe_r"])), fontsize=9)
    ax.set_xlim(lo-1, hi); ax.grid(alpha=0.25); ax.legend(fontsize=7, loc="upper left")

fig, axes = plt.subplots(2, 1, figsize=(11, 9))
if late_loser: draw_trade(axes[0], late_loser)
if early_win: draw_trade(axes[1], early_win)
plt.suptitle("Same signal, different timing: late-in-bar continuation (top) vs early-in-bar continuation (bottom)", fontsize=11)
plt.tight_layout(); plt.savefig(os.path.join(HERE, "chart3_example_trades.png"), dpi=115); plt.close()
print("chart3_example_trades.png")

# ============ CHART 4: timing vs P&L ============
mins = [F(r["minutes_in_bar"]) for r in etypes if F(r["net_pnl"]) is not None]
buck = {"0-5": [0, 0.0], "5-15": [0, 0.0], "15-30": [0, 0.0]}
for r in etypes:
    if r["etype"] != "CONTINUATION": continue
    m = F(r["minutes_in_bar"]); b = "0-5" if m < 5 else ("5-15" if m < 15 else "15-30")
    buck[b][0] += 1; buck[b][1] += F(r["net_pnl"])
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.5))
ax1.hist([F(r["minutes_in_bar"]) for r in etypes if r["etype"] == "CONTINUATION"], bins=np.arange(0, 31, 1), color="#5b8ff9", edgecolor="k")
ax1.axvline(15, color="r", ls="--"); ax1.set_title("CONTINUATION entries by minutes into M30 bar\n(86% fire in the last 15 min)")
ax1.set_xlabel("minutes into bar"); ax1.set_ylabel("trades"); ax1.grid(alpha=0.25)
bs = list(buck); vals = [buck[b][1] for b in bs]; ns = [buck[b][0] for b in bs]
ax2.bar(bs, vals, color=["#5cb85c" if v > 0 else "#d9534f" for v in vals], edgecolor="k")
for i, (v, n) in enumerate(zip(vals, ns)): ax2.text(i, v + (8 if v >= 0 else -16), "n=%d\n%+.0f$" % (n, v), ha="center", fontsize=9)
ax2.axhline(0, color="k", lw=0.8); ax2.set_title("Net $ by entry timing"); ax2.set_ylabel("net $"); ax2.grid(axis="y", alpha=0.25)
plt.tight_layout(); plt.savefig(os.path.join(HERE, "chart4_timing_pnl.png"), dpi=115); plt.close()
print("chart4_timing_pnl.png")

# ============ CHART 5: the race (TP-first vs adverse-first) ============
levels = [1.0, 1.5, 2.0, 3.0]; tpf = [19.1, 27.4, 33.7, 42.4]; adv = [80.4, 71.5, 64.6, 55.1]
x = np.arange(len(levels)); w = 0.38
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.bar(x - w/2, tpf, w, label="TP hit first", color="#5cb85c", edgecolor="k")
ax.bar(x + w/2, adv, w, label="adverse level hit first", color="#d9534f", edgecolor="k")
for i in range(len(levels)): ax.text(i, 82, "%d%% vs %d%%" % (tpf[i], adv[i]), ha="center", fontsize=9)
ax.set_xticks(x); ax.set_xticklabels(["-%.1fR" % v for v in levels]); ax.set_ylabel("% of 632 trades")
ax.set_title("From entry (stop removed): does the target arrive before the loss level?"); ax.legend(); ax.grid(axis="y", alpha=0.25)
plt.tight_layout(); plt.savefig(os.path.join(HERE, "chart5_race.png"), dpi=115); plt.close()
print("chart5_race.png")

# ============ CHART 6: per-pair x era heatmap ============
pairs = sorted(set(r["symbol"] for r in trades))
eras = ["pre_Sep23", "Sep23_Oct3", "Oct4plus"]
M = np.zeros((len(pairs), len(eras)))
for i, p in enumerate(pairs):
    for j, er in enumerate(eras):
        M[i, j] = sum(F(r["net_pnl"]) for r in trades if r["symbol"] == p and r["era"] == er)
fig, ax = plt.subplots(figsize=(7.5, 6))
v = np.abs(M).max()
im = ax.imshow(M, cmap="RdYlGn", vmin=-v, vmax=v, aspect="auto")
ax.set_xticks(range(len(eras))); ax.set_xticklabels(eras); ax.set_yticks(range(len(pairs))); ax.set_yticklabels(pairs)
for i in range(len(pairs)):
    for j in range(len(eras)):
        ax.text(j, i, "%+.0f" % M[i, j], ha="center", va="center", fontsize=8)
ax.set_title("Net $ per pair x era  (green + / red -)"); plt.colorbar(im, ax=ax, shrink=0.8)
plt.tight_layout(); plt.savefig(os.path.join(HERE, "chart6_pair_era_heatmap.png"), dpi=115); plt.close()
print("chart6_pair_era_heatmap.png")
print("DONE")
