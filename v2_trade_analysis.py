#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v2_trade_analysis.py — V2 (account 474228887) trade analysis + V1 control comparison.

Read-only. No project imports — broker HTML exports + v2_exit_ledger.csv only.
Outputs: backtest_results/v2_trade_analysis.txt

Facts baked in (established previously, do not change):
  * Exness broker clock: UTC = MT5 broker time - 3h.
  * MT5 "Trade History Report" HTML: 14-col rows = closed positions,
    15-col rows = deals, 11-col rows = orders.
  * Session taxonomy (canonical, ghost_sniper):
      LONDON 08-11 UTC, NY_OVERLAP 12-15, NY_CLOSE 16-20, else ASIAN.
"""
import re
import csv
import collections
import datetime as dt
from pathlib import Path

ROOT = Path(__file__).parent
OUT_DIR = ROOT / "backtest_results"
OUT_DIR.mkdir(exist_ok=True)
OUT = OUT_DIR / "v2_trade_analysis.txt"

BROKER_OFFSET_HOURS = 3  # UTC = broker - 3h

V1_REPORT = ROOT / "ReportHistory-474167713.html"
V2_REPORT = ROOT / "v2" / "ReportHistory-474228887.html"
V2_LEDGER = ROOT / "v2_exit_ledger.csv"

# comment -> (system, label)
BOT_MAP = {
    # V1 account 474167713
    "SNIPER_R": "GHOST",
    "SNIPER_S": "GHOST",
    "SNIPER_GC": "GHOST",
    "cab_managed": "CAB",
    "SuperTrend Bot v2.2": "ST",
    # V2 account 474228887
    "G_REV_V2": "GHOST",
    "G_CACHE_V2": "GHOST",
    "G_SCL_V2": "GHOST",
    "CAB_INV_V2": "CAB",
    "CAB_REV_CLOSE_V2": "CAB",
    "ST_V2": "ST",
}
SYSTEMS = ["GHOST", "CAB", "ST"]


# ----------------------------------------------------------------------------
# Parsing
# ----------------------------------------------------------------------------
def read_text(p: Path) -> str:
    raw = p.read_bytes()
    for enc in ("utf-16", "utf-8-sig", "utf-8", "cp1252"):
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode("utf-8", errors="replace")


def parse_positions(p: Path):
    """Return list of dicts for closed-position rows."""
    t = read_text(p)
    i = t.find("<table")
    body = t[i:] if i >= 0 else t
    out = []
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", body, re.S):
        tds = re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)
        cells = [re.sub(r"<[^>]+>", "", x).replace("\xa0", " ").strip() for x in tds]
        if len(cells) != 14 or not re.match(r"\d{4}\.\d\d\.\d\d", cells[0]):
            continue
        comment = cells[4]
        if comment not in BOT_MAP:
            continue
        try:
            profit = float(cells[13] or 0)
            comm = float(cells[11] or 0)
            swap = float(cells[12] or 0)
            vol = float(cells[5] or 0)
            oprice = float(cells[6] or 0)
            cprice = float(cells[10] or 0)
        except ValueError:
            continue
        otime = parse_mt(cells[0])
        ctime = parse_mt(cells[9])
        if otime is None or ctime is None:
            continue
        out.append(dict(
            open_ts=otime, ticket=cells[1], symbol=cells[2],
            side=cells[3].lower(), comment=comment,
            system=BOT_MAP[comment], volume=vol,
            open_price=oprice, sl=cells[7], tp=cells[8],
            close_ts=ctime, close_price=cprice,
            commission=comm, swap=swap, profit=profit,
            net=profit + comm + swap,
            hold_h=round((ctime - otime).total_seconds() / 3600.0, 3),
        ))
    return out


def parse_mt(s):
    m = re.match(r"(\d{4})\.(\d\d)\.(\d\d)\s+(\d\d):(\d\d):(\d\d)", s)
    if not m:
        return None
    y, mo, d, h, mi, sec = (int(x) for x in m.groups())
    try:
        broker = dt.datetime(y, mo, d, h, mi, sec)
    except ValueError:
        return None
    return broker - dt.timedelta(hours=BROKER_OFFSET_HOURS)


def session_of(ts):
    h = ts.hour
    if 8 <= h <= 11:
        return "LONDON"
    if 12 <= h <= 15:
        return "NY_OVERLAP"
    if 16 <= h <= 20:
        return "NY_CLOSE"
    return "ASIAN"


CLUSTER = {}


def cluster_of(sym):
    s = sym.upper()
    if s.startswith("XAU") or s.startswith("XAG"):
        return "METALS"
    if s.startswith("BTC") or s.startswith("ETH"):
        return "CRYPTO"
    if s.startswith("USTEC") or s.startswith("US100") or s.startswith("NAS"):
        return "INDICES"
    if s.startswith("USOIL") or s.startswith("XTI") or s.startswith("UKOIL"):
        return "ENERGY"
    return "FX"


# ----------------------------------------------------------------------------
# Stats
# ----------------------------------------------------------------------------
def stats(rows, key="net"):
    n = len(rows)
    if n == 0:
        return dict(n=0, wr=0.0, net=0.0, avg=0.0, pf=0.0, gw=0.0, gl=0.0,
                    aw=0.0, al=0.0)
    wins = [r[key] for r in rows if r[key] > 0]
    loss = [r[key] for r in rows if r[key] <= 0]
    gw, gl = sum(wins), -sum(loss)
    return dict(
        n=n,
        wr=100.0 * len(wins) / n,
        net=sum(r[key] for r in rows),
        avg=sum(r[key] for r in rows) / n,
        pf=(gw / gl) if gl > 0 else float("inf"),
        gw=gw, gl=gl,
        aw=(sum(wins) / len(wins)) if wins else 0.0,
        al=(sum(loss) / len(loss)) if loss else 0.0,
    )


def fmt_stat(name, s, indent=2):
    if s["n"] == 0:
        return f"{' ' * indent}{name:<22} n=0"
    pf = "inf" if s["pf"] == float("inf") else f"{s['pf']:.2f}"
    return (f"{' ' * indent}{name:<22} n={s['n']:<5} WR={s['wr']:5.1f}%  "
            f"net=${s['net']:9.2f}  avg=${s['avg']:7.3f}  PF={pf:>5}  "
            f"avgWin=${s['aw']:8.2f} avgLoss=${s['al']:8.2f}")


def group_table(lines, title, rows, keyfn, sort_by="net", min_n=1):
    lines.append("")
    lines.append(f"  {title}")
    buckets = collections.defaultdict(list)
    for r in rows:
        k = keyfn(r)
        if k is None:
            continue
        buckets[k].append(r)
    items = [(k, stats(v)) for k, v in buckets.items()]
    items = [x for x in items if x[1]["n"] >= min_n]
    items.sort(key=lambda kv: kv[1][sort_by], reverse=True)
    for k, s in items:
        lines.append(fmt_stat(str(k), s, indent=4))


def w(rows, lo, hi):
    """Filter rows by open_ts in [lo, hi) (UTC datetimes, or ISO strings)."""
    lo = lo if isinstance(lo, dt.datetime) else dt.datetime.fromisoformat(lo)
    hi = hi if isinstance(hi, dt.datetime) else dt.datetime.fromisoformat(hi)
    return [r for r in rows if lo <= r["open_ts"] < hi]


# ----------------------------------------------------------------------------
def main():
    L = []
    L.append("=" * 100)
    L.append("V2 TRADE ANALYSIS — account 474228887 (V2) vs 474167713 (V1 control)")
    L.append("Broker exports: v2/ReportHistory-474228887.html | ReportHistory-474167713.html")
    L.append("UTC = broker time - 3h.  Net = profit + commission + swap.")
    L.append("=" * 100)

    v1 = parse_positions(V1_REPORT)
    v2 = parse_positions(V2_REPORT)

    def window(rows):
        if not rows:
            return "n/a"
        return f"{min(r['open_ts'] for r in rows):%Y-%m-%d} .. {max(r['close_ts'] for r in rows):%Y-%m-%d}"

    L.append("")
    L.append("STEP 0 — INVENTORY")
    L.append(f"  V1 (474167713): {len(v1):5d} classified closed positions | {window(v1)}")
    L.append(f"  V2 (474228887): {len(v2):5d} classified closed positions | {window(v2)}")
    L.append("")
    L.append("  V2 comment -> system:")
    for k, v in collections.Counter(r["comment"] for r in v2).most_common():
        L.append(f"      {k:<22} {v:5d}  ({BOT_MAP[k]})")
    L.append("")
    L.append("  V1 comment -> system:")
    for k, v in collections.Counter(r["comment"] for r in v1).most_common():
        L.append(f"      {k:<22} {v:5d}  ({BOT_MAP[k]})")

    # ------------------------------------------------------------------
    L.append("")
    L.append("STEP 1 — FULL-WINDOW PERFORMANCE BY SYSTEM (net incl. commission+swap)")
    for name, rows in (("V1", v1), ("V2", v2)):
        L.append("")
        L.append(f"  --- {name} full export window ---")
        L.append(fmt_stat("ALL", stats(rows), indent=2))
        for sysname in SYSTEMS:
            sub = [r for r in rows if r["system"] == sysname]
            L.append(fmt_stat(sysname, stats(sub), indent=2))

    # ------------------------------------------------------------------
    L.append("")
    L.append("STEP 2 — HEAD-TO-HEAD IN THE OVERLAP WINDOW (V2 ledger range)")
    OV_LO = dt.datetime(2026, 9, 14)
    OV_HI = dt.datetime(2026, 9, 26)
    L.append(f"  Window: {OV_LO:%Y-%m-%d} .. {OV_HI:%Y-%m-%d} UTC, by open time")
    for name, rows in (("V1", v1), ("V2", v2)):
        sub = w(rows, OV_LO, OV_HI)
        L.append("")
        L.append(f"  --- {name} overlap window (n={len(sub)}) ---")
        L.append(fmt_stat("ALL", stats(sub), indent=2))
        for sysname in SYSTEMS:
            s2 = [r for r in sub if r["system"] == sysname]
            L.append(fmt_stat(sysname, stats(s2), indent=2))

    # ------------------------------------------------------------------
    L.append("")
    L.append("STEP 3 — PRE vs POST Sep 23 2026 (the W10 change deployment date)")
    PIV = dt.datetime(2026, 9, 23)
    for name, rows in (("V1", v1), ("V2", v2)):
        L.append("")
        L.append(f"  --- {name} ---")
        for sysname in SYSTEMS:
            s0 = [r for r in rows if r["system"] == sysname and r["open_ts"] < PIV]
            s1 = [r for r in rows if r["system"] == sysname and r["open_ts"] >= PIV]
            L.append(f"    {sysname}")
            L.append(fmt_stat("pre-Sep23", stats(s0), indent=6))
            L.append(fmt_stat("post-Sep23", stats(s1), indent=6))

    # ------------------------------------------------------------------
    L.append("")
    L.append("STEP 4 — WHERE THE MONEY GOES / COMES FROM (V2, overlap window)")
    sub2 = w(v2, OV_LO, OV_HI)
    sub1 = w(v1, OV_LO, OV_HI)
    for label, rows in (("V2", sub2), ("V1", sub1)):
        L.append("")
        L.append(f"  --- {label} ---")
        group_table(L, "by system", rows, lambda r: r["system"])
        group_table(L, "by session (UTC of entry)", rows, lambda r: session_of(r["open_ts"]))
        group_table(L, "by cluster", rows, lambda r: cluster_of(r["symbol"]))
        group_table(L, "by symbol", rows, lambda r: r["symbol"], min_n=3)
        group_table(L, "by side", rows, lambda r: r["side"])
        group_table(L, "GHOST by session", [r for r in rows if r["system"] == "GHOST"],
                    lambda r: session_of(r["open_ts"]))
        group_table(L, "ST by session", [r for r in rows if r["system"] == "ST"],
                    lambda r: session_of(r["open_ts"]))
        group_table(L, "CAB by session", [r for r in rows if r["system"] == "CAB"],
                    lambda r: session_of(r["open_ts"]))

    # ------------------------------------------------------------------
    L.append("")
    L.append("STEP 5 — HOLD-TIME DISTRIBUTION AND P&L BY HOLD BUCKET (overlap)")
    def hold_bucket(r):
        h = r["hold_h"]
        if h < 0.25:
            return "0  <15m"
        if h < 1:
            return "1  15-60m"
        if h < 2:
            return "2  1-2h"
        if h < 6:
            return "3  2-6h"
        if h < 24:
            return "4  6-24h"
        return "5  >24h"
    for label, rows in (("V2", sub2), ("V1", sub1)):
        L.append("")
        L.append(f"  --- {label} ---")
        group_table(L, "all systems by hold bucket", rows, hold_bucket)
        for sysname in SYSTEMS:
            group_table(L, f"{sysname} by hold bucket",
                        [r for r in rows if r["system"] == sysname], hold_bucket)
        med = sorted(r["hold_h"] for r in rows)
        if med:
            L.append(f"    median hold = {med[len(med)//2]:.2f}h  "
                     f"pct < 2h = {100.0*sum(1 for r in rows if r['hold_h']<2)/len(rows):.1f}%")

    # ------------------------------------------------------------------
    L.append("")
    L.append("STEP 6 — V2 EXIT LEDGER DEEP DIVE (v2_exit_ledger.csv)")
    led = []
    with open(V2_LEDGER, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            try:
                row["_R"] = float(row["Realized_R"])
                row["_usd"] = float(row["Realized_USD"])
                row["_hold"] = float(row["DurationHours"])
                row["_atr"] = float(row["EntryATR"]) if row["EntryATR"] else None
                row["_conv"] = float(row["EntryConviction"]) if row["EntryConviction"] else None
            except (ValueError, KeyError):
                continue
            led.append(row)
    L.append(f"  rows={len(led)}  window {min(r['OpenTime'] for r in led)} .. "
             f"{max(r['CloseTime'] for r in led)}")
    L.append("")
    tot_r = sum(r["_R"] for r in led)
    tot_usd = sum(r["_usd"] for r in led)
    L.append(f"  TOTAL: sum(R)={tot_r:+.2f}R   sum(USD)=${tot_usd:+.2f}   "
             f"USD/R=${tot_usd/tot_r if tot_r else 0:.2f}")

    def lstats(rows, key="_usd"):
        n = len(rows)
        if not n:
            return "n=0"
        wins = [r[key] for r in rows if r[key] > 0]
        return (f"n={n:<4} WR={100.0*len(wins)/n:5.1f}%  "
                f"sum=${sum(r[key] for r in rows):9.2f}  "
                f"avg=${sum(r[key] for r in rows)/n:7.3f}  "
                f"avgR={sum(r['_R'] for r in rows)/n:+6.2f}")

    def led_group(title, keyfn, min_n=1, sort="sum"):
        L.append("")
        L.append(f"  {title}")
        b = collections.defaultdict(list)
        for r in led:
            k = keyfn(r)
            if k is not None:
                b[k].append(r)
        its = [(k, v) for k, v in b.items() if len(v) >= min_n]
        its.sort(key=lambda kv: -sum(x["_usd"] for x in kv[1]))
        for k, v in its:
            L.append(f"      {str(k):<26} {lstats(v)}")

    led_group("by BotSystem", lambda r: r["BotSystem"])
    led_group("by SetupType", lambda r: r["SetupType"])
    led_group("by ExitReason", lambda r: r["ExitReason"])
    led_group("by ExitClass", lambda r: r["ExitClass"])
    led_group("by RegimeAtEntry", lambda r: r["RegimeAtEntry"])
    led_group("by Symbol", lambda r: r["Symbol"], min_n=3)
    led_group("by side", lambda r: r["Direction"])

    def r_bucket(r):
        return f"R {r['_R']:+.2f}"
    led_group("by real R outcome", r_bucket)

    def hold_b(r):
        h = r["_hold"]
        if h < 0.25:
            return "0  <15m"
        if h < 1:
            return "1  15-60m"
        if h < 2:
            return "2  1-2h"
        if h < 6:
            return "3  2-6h"
        if h < 24:
            return "4  6-24h"
        return "5  >24h"
    led_group("by hold bucket", hold_b)

    # Ghost-only conviction / ATR / regime gates
    ghost = [r for r in led if r["BotSystem"] == "GhostSniperV2"]
    L.append("")
    L.append(f"  --- GhostSniperV2 only (n={len(ghost)}) — candidate gate surface ---")

    def conv_b(r):
        c = r["_conv"]
        if c is None:
            return "n/a"
        lo = int(c // 5) * 5
        return f"conv {lo}-{lo+5}"
    led_group("by conviction bucket", lambda r: conv_b(r) if r["BotSystem"] == "GhostSniperV2" else None)

    def atr_b(r):
        a = r["_atr"]
        if a is None:
            return "n/a"
        lo = round(a * 2) / 2
        return f"ATR {lo-0.25:.2f}-{lo+0.25:.2f}"
    led_group("by ATR bucket", lambda r: atr_b(r) if r["BotSystem"] == "GhostSniperV2" else None)
    led_group("by ArmingH4Direction", lambda r: r["ArmingH4Direction"] if r["BotSystem"] == "GhostSniperV2" else None)
    led_group("by ArmingM15Regime", lambda r: r["ArmingM15Regime"] if r["BotSystem"] == "GhostSniperV2" else None)

    # Layer depth
    led_group("by LayerDepth", lambda r: f"layer {r['LayerDepth']}")

    # ------------------------------------------------------------------
    L.append("")
    L.append("STEP 7 — V2 EXIT-MECHANISM CENSUS (what actually closes V2 trades)")
    for sysname in ["GhostSniperV2", "SuperTrendBotV2", "CABSuperBotV2"]:
        rows = [r for r in led if r["BotSystem"] == sysname]
        if not rows:
            continue
        L.append("")
        L.append(f"  {sysname} (n={len(rows)})")
        for reason, cnt in collections.Counter(r["ExitReason"] for r in rows).most_common():
            subr = [r for r in rows if r["ExitReason"] == reason]
            L.append(f"      {reason:<16} {cnt:4d} ({100.0*cnt/len(rows):5.1f}%)  "
                     f"avgR={sum(r['_R'] for r in subr)/len(subr):+6.2f}  "
                     f"sumUSD=${sum(r['_usd'] for r in subr):+9.2f}")

    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print(f"\n[written] {OUT}")


if __name__ == "__main__":
    main()
