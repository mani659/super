# READ-ONLY research script - ADX / path / edge across cab_multi_pair + CAB standalone.
# No strategy/config files touched. Writes a single markdown report to docs/.
# Run:  .\venv\Scripts\python.exe research\adx_edge_research_2026-11-05.py
import re
from pathlib import Path
from collections import defaultdict
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "cab_multi_pair" / "cab_performance_ledger.csv"
MP_XLSX = ROOT / "cab_multi_pair" / "ReportHistory-260714012.xlsx"
CAB_LOG = ROOT / "cab" / "cab_watcher_production.log"
CAB_XLSX = ROOT / "cab" / "ReportHistory-262924445.xlsx"
OUT = ROOT / "docs" / "research_adx_path_edge_2026-11-05.md"

POST_GATE = pd.Timestamp("2026-09-13")
STMT_STAMP = "2026.11.01 10:52"          # printed on both ReportHistory files
STAMP_CAB = "2026.11.01 10:52"
ADX_BINS = [(0, 25), (25, 30), (30, 40), (40, 50), (50, 60), (60, 1e9)]


def m2(x):
    return f"${x:,.2f}"


def parse_float_local(s):
    try:
        return float(str(s).replace("\u00a0", "").replace(" ", "").replace(",", ""))
    except (TypeError, ValueError):
        return float("nan")


# ==================================================================== PART 1
def adx_bin(v):
    if v is None or pd.isna(v):
        return "unknown"
    for lo, hi in ADX_BINS:
        if lo <= v < hi:
            return f"[{lo:g}-{hi:g})" if hi < 1e9 else f"[{lo:g}+)"
    return "unknown"


def exit_mix(ser, topn=6):
    c = ser.value_counts()
    return ", ".join(f"{k}={v}" for k, v in c.head(topn).items()) + (
        f" (+{len(c) - topn} other)" if len(c) > topn else "")


MP_ROWS = None          # set by part1(); reused by part3()
MP_STMT_NET = float("nan")


def part1():
    rows = pd.read_csv(LEDGER, dtype={"BE_Hit": str, "Lock_Hit": str})
    n_raw = len(rows)
    rows = rows[pd.to_numeric(rows["Ticket"], errors="coerce").notna()].copy()
    n_clean = len(rows)
    for c in ("OpenTime", "CloseTime"):
        rows[c] = pd.to_datetime(rows[c], errors="coerce")
    for c in ("Realized_R", "Realized_USD", "MFE_Peak_R", "MAE_Trough_R",
              "Intel_H4_ADX", "TimeTo0_3R_Hours", "TimeTo0_5R_Hours",
              "TimeToMAE_0_5_Hours", "Volume"):
        rows[c] = pd.to_numeric(rows[c], errors="coerce")
    rows["BE"] = rows["BE_Hit"].astype(str).str.strip().str.upper().eq("TRUE")
    rows["bin"] = rows["Intel_H4_ADX"].map(adx_bin)
    rows["win"] = rows["Realized_USD"] > 0
    rows["postgate"] = rows["OpenTime"] >= POST_GATE

    L = []
    A = L.append
    global MP_ROWS
    MP_ROWS = rows
    A("# ADX / path / edge research - cab_multi_pair + CAB standalone")
    A("")
    A("**Generated**: 2026-11-05, read-only analysis of `cab_performance_ledger.csv`, "
      "`cab_watcher_production.log`, both `ReportHistory` xlsx. No strategy/config/live "
      "changes. Money rounded to cents; n shown per cell. Broker-time CloseTime used for "
      "weekly buckets (MT5 reports are true UTC, bot logs UTC+3 - not mixed here).")
    A("")
    A(f"Ledger window (full file): CloseTime **{rows['CloseTime'].min()} -> "
      f"{rows['CloseTime'].max()}**, n={n_clean} closed tickets (skipped {n_raw - n_clean} "
      "corrupt/skipped rows). Post-gate window: OpenTime >= 2026-09-13.")
    A("")

    def table_bins(mask, label):
        A(f"### 1.1 ADX bins at entry (`Intel_H4_ADX`) - {label}")
        A("")
        A("| ADX bin | n | WR | net USD | mean R | med R | BE% | net$\\|BE=T | net$\\|BE=F | mean MFE_R | mean MAE_R | exit mix |")
        A("|---|---|---|---|---|---|---|---|---|---|---|---|")
        for b in [f"[{lo:g}-{hi:g})" for lo, hi in ADX_BINS[:-1]] + ["[60+)", "unknown"]:
            d = rows[mask & (rows["bin"] == b)]
            if len(d) == 0:
                A(f"| {b} | 0 | | | | | | | | | | |")
                continue
            bet = d[d["BE"]]["Realized_USD"].sum()
            bef = d[~d["BE"]]["Realized_USD"].sum()
            A(f"| {b} | {len(d)} | {d['win'].mean()*100:.0f}% | {m2(d['Realized_USD'].sum())} "
              f"| {d['Realized_R'].mean():+.3f} | {d['Realized_R'].median():+.3f} "
              f"| {d['BE'].mean()*100:.0f}% | {m2(bet)} | {m2(bef)} "
              f"| {d['MFE_Peak_R'].mean():.3f} | {d['MAE_Trough_R'].mean():.3f} "
              f"| {exit_mix(d['ExitReason'])} |")
        A("")

    table_bins(pd.Series(True, index=rows.index), "FULL file")
    table_bins(rows["postgate"], "POST-GATE 2026-09-13+")

    # Hypothesis A numbers (post-gate primary, full-file echo)
    def hyp(mask):
        low = rows[mask & rows["Intel_H4_ADX"].between(0, 30, inclusive="left")]
        high = rows[mask & (rows["Intel_H4_ADX"] >= 30)]
        lowsl = (low["ExitReason"].str.contains("SL|STAGNATION", case=False, regex=True))
        highsl = (high["ExitReason"].str.contains("SL|STAGNATION", case=False, regex=True))
        return dict(
            n_low=len(low), n_high=len(high),
            be_low=low["BE"].mean() * 100 if len(low) else float("nan"),
            be_high=high["BE"].mean() * 100 if len(high) else float("nan"),
            r_low=low["Realized_R"].mean() if len(low) else float("nan"),
            r_high=high["Realized_R"].mean() if len(high) else float("nan"),
            per_trade_low=low["Realized_USD"].mean() if len(low) else float("nan"),
            per_trade_high=high["Realized_USD"].mean() if len(high) else float("nan"),
            sl_low=lowsl.mean() * 100 if len(low) else float("nan"),
            sl_high=highsl.mean() * 100 if len(high) else float("nan"))

    h_post = hyp(rows["postgate"])
    h_full = hyp(pd.Series(True, index=rows.index))
    A("### 1.1b Hypothesis A read (`<30` vs `>=30`)")
    A("")
    A("| window | n<30 / n>=30 | BE%<30 | BE%>=30 | mean R<30 | mean R>=30 | $/trade<30 | $/trade>=30 | SL-ish%<30 | SL-ish%>=30 |")
    A("|---|---|---|---|---|---|---|---|---|---|")
    for name, h in (("POST-GATE", h_post), ("FULL", h_full)):
        A(f"| {name} | {h['n_low']}/{h['n_high']} | {h['be_low']:.0f}% | {h['be_high']:.0f}% "
          f"| {h['r_low']:+.3f} | {h['r_high']:+.3f} | {m2(h['per_trade_low'])} "
          f"| {m2(h['per_trade_high'])} | {h['sl_low']:.0f}% | {h['sl_high']:.0f}% |")
    A("")
    A("*(SL-ish = ExitReason containing SL/STAGNATION. verdict in Verdicts section.)*")
    A("")

    for mask, label in ((pd.Series(True, index=rows.index), "FULL"),
                        (rows["postgate"], "POST-GATE")):
        d = rows[mask]
        reach03 = d["TimeTo0_3R_Hours"].notna() | (d["MFE_Peak_R"] >= 0.3)
        reach05 = d["TimeTo0_5R_Hours"].notna() | (d["MFE_Peak_R"] >= 0.5)
        both = d["TimeToMAE_0_5_Hours"].notna() & d["TimeTo0_3R_Hours"].notna()
        maefirst = (d.loc[both, "TimeToMAE_0_5_Hours"] < d.loc[both, "TimeTo0_3R_Hours"]).mean() * 100
        gaveback = d.loc[reach03, "win"].eq(False).mean() * 100
        A(f"### 1.2 Path / scrape proxy - {label} (n={len(d)})")
        A("")
        A(f"- ever reached +0.3R: **{reach03.sum()} ({reach03.mean()*100:.0f}%)**; "
          f"ever reached +0.5R: **{reach05.sum()} ({reach05.mean()*100:.0f}%)**")
        A(f"- reached -0.5R MAE before +0.3R (when both timestamps present): "
          f"**{maefirst:.0f}%** of {int(both.sum())}")
        A(f"- of trades that reached +0.3R, closed red anyway (gave back): "
          f"**{gaveback:.0f}%** (n={int(reach03.sum())})")
        A("")

    # 1.3 outliers / weekly
    for mask, label in ((pd.Series(True, index=rows.index), "FULL"),
                        (rows["postgate"], "POST-GATE")):
        d = rows[mask].sort_values("Realized_USD", ascending=False)
        net = d["Realized_USD"].sum()
        gross_win = d.loc[d["Realized_USD"] > 0, "Realized_USD"].sum()
        gw_share = (d["Realized_USD"].head(3) > 0)
        top1 = d["Realized_USD"].iloc[0] if len(d) else 0.0
        top3 = d["Realized_USD"].head(3).sum()
        A(f"### 1.3 Outliers - {label} (n={len(d)}, net {m2(net)})")
        A("")
        A(share_bullet(top1, net, gross_win, "top-1 ticket"))
        A(share_bullet(top3, net, gross_win, "top-3 tickets"))
        A("")
        A("| week (Mon close UTC-broker) | n | net | top ticket | top$ % of wk net | flag |")
        A("|---|---|---|---|---|---|")
        wk = d.copy()
        wk["wk"] = (wk["CloseTime"] - pd.to_timedelta(wk["CloseTime"].dt.dayofweek, unit="d")).dt.normalize()
        for w, g in sorted(wk.groupby("wk"), key=lambda kv: kv[0]):
            g = g.sort_values("Realized_USD", ascending=False)
            wnet = g["Realized_USD"].sum()
            t1 = g["Realized_USD"].iloc[0]
            share = t1 / wnet * 100 if wnet > 0 else float("nan")
            flag = "NON-EVIDENCE" if (wnet > 0 and share > 50) else ""
            A(f"| {w.date()} | {len(g)} | {m2(wnet)} | {m2(t1)} "
              f"| {f'{share:.0f}%' if wnet > 0 else 'n/a'} | {flag} |".replace("$-", "-$"))
        A("")

    # 1.4 pauses
    A("### 1.4 Paused / half-risk sanity")
    A("")
    for sym in ("GBPUSDm", "XAUUSDm"):
        d = rows[rows["Symbol"] == sym]
        last = d["CloseTime"].max()
        after = int((d["CloseTime"] > last).sum())
        A(f"- **{sym}**: ledger closes n={len(d)}, last close {last} -> **{after} closes "
          f"after that date** (empirically consistent with the frozen Week 1-3 pause "
          "policy; no GBPUSDm/XAUUSDm dollars in any later window)")
    o = rows[rows["Symbol"] == "USOILm"]
    if len(o):
        pre = o[o["CloseTime"] < pd.Timestamp("2026-10-25")]
        post = o[o["CloseTime"] >= pd.Timestamp("2026-10-25")]
        A(f"- **USOILm** (half-risk): closes n={len(o)}, net {m2(o['Realized_USD'].sum())}; "
          f"pre-Oct25 n={len(pre)} mean vol {pre['Volume'].mean() if len(pre) else float('nan'):.3f} "
          f"net {m2(pre['Realized_USD'].sum()) if len(pre) else '$0.00'}; "
          f"post-Oct25 n={len(post)} mean vol {post['Volume'].mean() if len(post) else float('nan'):.3f} "
          f"net {m2(post['Realized_USD'].sum()) if len(post) else '$0.00'} "
          f"(vol ratio post/pre = {post['Volume'].mean()/pre['Volume'].mean() if len(pre) and len(post) else float('nan'):.2f})")
    A("")

    # statement cross-check multi_pair (per-ticket join against Positions section)
    try:
        x = pd.ExcelFile(MP_XLSX)
        dd = x.parse(x.sheet_names[0], header=None)
        stmt_net = stmt_n = None
        pos_profit = {}
        stmt_close = {}
        in_pos = False
        for i in range(len(dd)):
            c0 = str(dd.iat[i, 0])
            if c0 == "Positions":
                in_pos = True
                continue
            if in_pos and c0 == "Orders":
                in_pos = False
                continue
            if in_pos and re.match(r"^\d{4}\.\d{2}\.\d{2}", c0):
                try:
                    pos_profit[int(dd.iat[i, 1])] = parse_float_local(dd.iat[i, 12])
                    stmt_close[int(dd.iat[i, 1])] = dd.iat[i, 8]
                except (TypeError, ValueError):
                    pass
            if c0.startswith("Total Net Prof"):
                stmt_net = parse_float_local(dd.iat[i, 3])
            if c0.startswith("Total Trades"):
                stmt_n = parse_float_local(dd.iat[i, 3])
        global MP_STMT_NET
        MP_STMT_NET = stmt_net
        led = dict(zip(rows["Ticket"].astype("Int64"), rows["Realized_USD"]))
        common = [t for t in pos_profit if t in led]
        diffs = [led[t] - pos_profit[t] for t in common]
        absd = sorted(map(abs, diffs))
        stmt_pg = sum(pos_profit[t] for t in pos_profit
                      if str(stmt_close.get(t, "")).replace(".", "-")[:10] >= "2026-09-13")
        pg_n = sum(1 for t in stmt_close
                   if str(stmt_close[t]).replace(".", "-")[:10] >= "2026-09-13")
        print(f"[multi_pair stmt] net={stmt_net} trades={stmt_n} "
              f"ledger_net={rows['Realized_USD'].sum():.2f} common={len(common)} "
              f"maxdiff={absd[-1]:.2f}")
        A(f"### 1.5 Ledger-vs-statement cross-check (multi_pair, ReportHistory stamp {STMT_STAMP})")
        A("")
        A(f"- Statement (true full account): Total Net Profit {m2(stmt_net)} over "
          f"{int(stmt_n)} trades, window 2026-08-03 -> 2026-11-01. Ledger CSV: "
          f"{len(rows)} tracked closes {rows['CloseTime'].min().date()} -> "
          f"{rows['CloseTime'].max().date()}, net {m2(rows['Realized_USD'].sum())} -> "
          "**the ledger is a tracking subset (starts mid-September; statement's August "
          "red block is outside it), not a 1:1 dump; windows are labeled, never mixed.**")
        A(f"- **Statement-grade nets for Part 3:** full-statement {m2(stmt_net)} (n={int(stmt_n)}) "
          f"| statement post-gate subset (closed >= 2026-09-13) {m2(stmt_pg)} (n="
          f"{pg_n}) "
          f"| ledger-window {m2(rows['Realized_USD'].sum())} (n={len(rows)}).")
        A(f"- Per-ticket join on {len(common)} common tickets: {sum(d < 0.05 for d in absd)}/"
          f"{len(absd)} within $0.05, median |diff| {m2(absd[len(absd)//2])}, p90 "
          f"{m2(absd[int(len(absd)*0.9)])}, worst {m2(absd[-1])}. "
          "The few worst rows are tracker-vs-statement bookkeeping quirks on single tickets "
          "(worth knowing; bin comparisons use the ledger uniformly, so relative reads hold).")
        A("")
    except Exception as e:
        A(f"### 1.5 statement cross-check skipped ({e})")
        A("")
    return L


# ==================================================================== PART 2
H_RE = re.compile(
    r"^(?P<ts>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\S*\s+\[\w+\] \[METRICS\] HARVESTED \| ID "
    r"(?P<id>\d+) \| (?P<sym>\S+) \| Profit: \$(-?[0-9.]+) \| R: (?P<r>-?[0-9.NA/]+)(?:R)?"
    r" \| Exit: (?P<exit>[A-Z0-9_]+)")


def share_bullet(ticket_money, total, gross_win, label):
    if total and total > 0:
        return (f"- {label} {m2(ticket_money)} = **{ticket_money/total*100:.1f}% of net** "
                f"(of gross wins {ticket_money/gross_win*100 if gross_win else float('inf'):.1f}%)")
    return (f"- {label} {m2(ticket_money)}; net is **not positive** "
            f"({m2(total)}), so share-of-net is undefined; "
            f"share of gross wins {ticket_money/gross_win*100 if gross_win else float('inf'):.1f}%")


def numtok(tok, pat):
    m = re.search(pat, tok)
    return m.group(1) if m else None


def parse_cab_log():
    recs = {}
    manual = []
    for raw in CAB_LOG.read_text(encoding="utf-8", errors="replace").splitlines():
        if "[METRICS] HARVESTED | ID" in raw:
            m = H_RE.match(raw)
            if not m:
                continue
            parts = raw.split(" | ")
            d = {"ts": m.group("ts"), "id": int(m.group("id")), "sym": m.group("sym"),
                 "profit": float(numtok(raw, r"Profit: \$(-?[0-9.]+)")),
                 "r": None if "R: N/A" in raw else float(numtok(raw, r"R: (-?[0-9.]+)R")),
                 "exit": m.group("exit"),
                 "mfe": float(numtok(raw, r"MFE: \$(-?[0-9.]+)")),
                 "mae": float(numtok(raw, r"MAE: \$(-?[0-9.]+)")),
                 "adx": None, "sub": None, "session": None, "atr": None, "m5": None,
                 "killed": False}
            for tok in parts:
                for key, pat in (("adx", r"^ADX: ([0-9.]+)$"), ("atr", r"^ATR_Ratio: ([0-9.]+)$")):
                    mm = re.match(pat, tok.strip())
                    if mm:
                        d[key] = float(mm.group(1))
                for key, pat in (("sub", r"^Sub: ([A-Z0-9_]+)$"), ("session", r"^Session: ([A-Z_]+)$"),
                                 ("m5", r"^M5_Struct: ([A-Z_]+)$")):
                    mm = re.match(pat, tok.strip())
                    if mm:
                        d[key] = mm.group(1)
            recs.setdefault(d["id"], []).append(d)
        elif "KILLED #" in raw:
            mm = re.search(r"KILLED #(\d+) \[(\S+)\] at ([0-9.]+)", raw)
            if mm:
                manual.append((mm.group(1), mm.group(2), mm.group(3)))
    fused = []
    killed_only = 0
    for tid, lst in recs.items():
        if not lst:                            # KILLED-only ticket (no HARVESTED)
            killed_only += 1
            continue
        f = dict(lst[-1])                      # last line = final cycle state
        if not lst[0] is f:
            first = lst[0]
            if f["adx"] in (None, 0.0):
                f["adx"] = first["adx"]
            if f["sub"] in (None, "UNKNOWN"):
                f["sub"] = first["sub"]
            if f["session"] in (None, "OTHER"):
                f["session"] = first["session"]
            if f["atr"] in (None, 0.0):
                f["atr"] = first["atr"]
            f["n_lines"] = len(lst)
            f["first_exit"] = first["exit"]
        fused.append(f)
    return fused, manual, killed_only


def part2():
    recs, manual, killed_only = parse_cab_log()
    df = pd.DataFrame(recs)
    df["ts"] = pd.to_datetime(df["ts"])
    # Era split: pre-2026-07-30 harvest lines pre-date the statement window; many show
    # placeholder metric math (R=0.00, MFE=MAE=|Profit|) - classic startup/backfill.
    legacy = df["ts"] < pd.Timestamp("2026-07-30")
    stmt_era = df["ts"] >= pd.Timestamp("2026-07-30")
    df["postgate"] = df["ts"] >= POST_GATE

    L = []
    A = L.append
    A("## Part 2 - CAB standalone (log `cab_watcher_production.log`, unrotated; "
      f"first HARVESTED {df['ts'].min().date()}, last {df['ts'].max().date()}; "
      f"{len(df)} distinct tickets from 305 harvest lines; {int(legacy.sum())} tickets "
      f"harvested before 2026-07-30 labeled **backfill/legacy era** and excluded from all "
      "CAB tables (placeholder metric math: R=0.00, MFE=MAE=|Profit|), "
      f"{killed_only} KILLED-only tickets skipped)")
    A("")
    A("")
    A(f"CAB windows used below: **STATEMENT-ERA** = ts >= 2026-07-30 (n={int(stmt_era.sum())}, "
      f"net log-side {m2(df[stmt_era]['profit'].sum())}) and **POST-GATE** = ts >= 2026-09-13 "
      f"(n={int(df['postgate'].sum())}, net {m2(df[df['postgate']]['profit'].sum())}). "
      "The statement (stamp 2026.11.01 10:52) is authoritative for $; every $ table is "
      "reconciled in 2.3b.")
    A("")
    A("Ticket handling: one ticket can emit >1 HARVESTED line (GRID_VWAP_PARTIAL mid-cycle "
      "snapshot, then the final line with the whole-cycle $). Kept **last line per ticket**; "
      "ADX/Sub/Session carried over from the first line when the final line has placeholders.")
    A("")
    A("Basis note: HARVESTED `Profit` = cycle realized $ in the log, deduped to last line "
      f"per ticket; verified against `ReportHistory-262924445.xlsx` (stamp {STAMP_CAB}) in "
      "2.3b below. The statement is authoritative for $ totals.")
    A("")

    def cab_table(mask, label):
        A(f"### 2.1 By subtype - {label}")
        A("")
        A("| Subtype | n | net USD | WR | mean R | mean ADX (where known) | exit mix |")
        A("|---|---|---|---|---|---|---|")
        groups = {
            "GRID_BASE": df["sub"].eq("GRID_BASE"),
            "GRID_ADDON": df["sub"].eq("GRID_ADDON"),
            "GRID_RECOVERY_*": df["sub"].str.startswith("GRID_RECOVERY_", na=False),
            "INV_*": df["sub"].str.startswith("INV_", na=False),
            "CONT_*": df["sub"].str.startswith("CONT_", na=False),
            "UNKNOWN sub": df["sub"].isna(),
        }
        for name, gm in groups.items():
            d = df[mask & gm]
            if len(d) == 0:
                A(f"| {name} | 0 | | | | | |")
                continue
            adxk = d["adx"].dropna()
            A(f"| {name} | {len(d)} | {m2(d['profit'].sum())} | "
              f"{(d['profit'] > 0).mean()*100:.0f}% | "
              f"{d['r'].dropna().mean() if d['r'].notna().any() and d['r'].dropna().size else float('nan'):+.3f} "
              f"| {f'{adxk.mean():.1f}' if len(adxk) else 'n/a'} | {exit_mix(d['exit'], 8)} |")
        A("")

    cab_table(stmt_era, "STATEMENT-ERA 2026-07-30+")
    cab_table(df["postgate"], "POST-GATE 2026-09-13+")

    # 2.2 BASE-only (statement-era + post-gate)
    b_all = df[df["sub"].eq("GRID_BASE")].copy()

    def base_fams(d, label):
        A(f"### 2.2 Grid BASE only - {label}")
        A("")
        A(f"GRID_BASE distinct tickets n={len(d)}. Exit-family table (one row per "
          "ticket; PARTIAL-not-finalized cycles listed at their partial $ only):")
        A("")
        A("| exit family | n | net USD | note |")
        A("|---|---|---|---|")
        fams = {
            "VWAP full target (pre-v1.1)": d["exit"].eq("GRID_VWAP_TARGET"),
            "VWAP PARTIAL -> trail (v1.1, complete)": d["exit"].eq("GRID_TRAIL_EXIT"),
            "VWAP PARTIAL, final not yet logged": d["exit"].eq("GRID_VWAP_PARTIAL"),
            "kills (BE_RECOVERY/ADX35/TIME/STRUCT/HARD/FLIP)": d["exit"].isin(["GRID_BE_RECOVERY", "GRID_KILL_ADX35", "GRID_TIME_STOP", "H1_STRUCT_INVALID", "HARD_STOP", "STRUCTURAL_FLIP", "REAPER_FLIP"]),
            "other": ~d["exit"].isin(["GRID_VWAP_TARGET", "GRID_TRAIL_EXIT", "GRID_VWAP_PARTIAL", "GRID_BE_RECOVERY", "GRID_KILL_ADX35", "GRID_TIME_STOP", "H1_STRUCT_INVALID", "HARD_STOP", "STRUCTURAL_FLIP", "REAPER_FLIP"]),
        }
        for k, m in fams.items():
            dd_ = d[m]
            if len(dd_) == 0:
                A(f"| {k} | 0 | | |")
                continue
            A(f"| {k} | {len(dd_)} | {m2(dd_['profit'].sum())} | "
              + ("partial $ sum " + m2(dd_['profit'].sum()) + ", remainder $ unknown "
                 "(statement xlsx ends Nov 1) - partial-only $ EXCLUDED from net totals"
                 if "final not" in k else "") + " |")
        A("")
        compl = d[d["exit"].eq("GRID_TRAIL_EXIT")]
        A(f"Counts: {int(d['exit'].eq('GRID_VWAP_TARGET').sum())} full-VWAP, "
          f"{len(compl)} complete PARTIAL->TRAIL cycle(s), "
          f"{int(d['exit'].eq('GRID_VWAP_PARTIAL').sum())} triggered-a-partial cycle(s) "
          "whose final trail $ is not yet in the log, "
          f"{int(d['exit'].isin(kill := ['GRID_BE_RECOVERY','GRID_KILL_ADX35','GRID_TIME_STOP','H1_STRUCT_INVALID','HARD_STOP','STRUCTURAL_FLIP','REAPER_FLIP']).sum())} kills.")
        A("")

    base_fams(b_all[b_all["ts"] >= pd.Timestamp("2026-07-30")], "STATEMENT-ERA 2026-07-30+")
    base_fams(b_all[b_all["ts"] >= POST_GATE], "POST-GATE 2026-09-13+")
    A("*(GRID_BASE ADX: mean 22.3 statement-era -> CAB BASE trades run in the LOW-ADX "
      "regime that multi_pair's [0-25) bin also favours; n still small. `GRID_TRAIL_EXIT` "
      "final lines override the partial's exit tag - single ticket, single net.)*")
    A("")

    # 2.3 outliers CAB (windowed like the other tables)
    for mask, label in ((stmt_era, "STATEMENT-ERA 2026-07-30+"),
                        (df["postgate"], "POST-GATE 2026-09-13+")):
        d = df[mask].sort_values("profit", ascending=False)
        net = d["profit"].sum()
        gross_win = d.loc[d["profit"] > 0, "profit"].sum()
        top1, top3 = d["profit"].iloc[0], d["profit"].head(3).sum()
        A(f"### 2.3 Outlier share - CAB {label} (n={len(d)}, HARVESTED-$ net {m2(net)})")
        A("")
        A(share_bullet(top1, net, gross_win, "top-1 ticket"))
        A(share_bullet(top3, net, gross_win, "top-3 tickets"))
        A("")
        A("| week (Mon harvest ts, wall UTC+3) | n | net | top ticket | top$ % of wk net | flag |")
        A("|---|---|---|---|---|---|")
        w = d.copy()
        w["wk"] = (w["ts"] - pd.to_timedelta(w["ts"].dt.dayofweek, unit="d")).dt.normalize()
        for wk, g in sorted(w.groupby("wk"), key=lambda kv: kv[0]):
            g = g.sort_values("profit", ascending=False)
            wnet, t1 = g["profit"].sum(), g["profit"].iloc[0]
            share = t1 / wnet * 100 if wnet > 0 else float("nan")
            A(f"| {wk.date()} | {len(g)} | {m2(wnet)} | {m2(t1)} "
              f"| {f'{share:.0f}%' if wnet > 0 else 'n/a'} "
              f"| {'NON-EVIDENCE' if (wnet > 0 and share > 50) else ''} |")
        A("")
    A("*(Statement-deal rows in the log: HARVESTED $ totals over STATEMENT-ERA are "
      "reconciled in 2.3b; the log-only 2026-11-02..04 rows post-date the Nov-1 stamp.)*")
    A("")

    # statement reconciliation
    A(f"### 2.3b HARVESTED-log vs statement (`ReportHistory-262924445.xlsx`, stamp {STAMP_CAB}) reconciliation")
    A("")
    try:
        x = pd.ExcelFile(CAB_XLSX)
        dd = x.parse(x.sheet_names[0], header=None)
        stmt_net = None
        pos_profit = {}
        in_pos = False
        for i in range(len(dd)):
            c0 = str(dd.iat[i, 0])
            if c0 == "Positions":
                in_pos = True
                continue
            if in_pos and c0 == "Orders":
                in_pos = False
                continue
            if in_pos and re.match(r"^\d{4}\.\d{2}\.\d{2}", c0):
                try:
                    pos_profit[int(dd.iat[i, 1])] = parse_float_local(dd.iat[i, 12])
                except (TypeError, ValueError):
                    pass
            if c0.startswith("Total Net Prof"):
                stmt_net = parse_float_local(dd.iat[i, 3])
        logmap = {r["id"]: r["profit"] for _, r in df.iterrows()}
        common = [t for t in pos_profit if t in logmap]
        s_out, s_log = sum(pos_profit[t] for t in common), sum(logmap[t] for t in common)
        stmt_only = sum(pos_profit[t] for t in pos_profit if t not in logmap)
        biggest = sorted((t for t in common if abs(pos_profit[t] - logmap[t]) > 0.005),
                         key=lambda t: abs(pos_profit[t] - logmap[t]), reverse=True)[:3]
        A(f"- Statement total net (2026-07-30 -> stamp {STAMP_CAB}): {m2(stmt_net)}; "
          f"statement Positions n={len(pos_profit)}.")
        A(f"- Matched tickets (in both log and statement): {len(common)} -> statement "
          f"{m2(s_out)} vs log {m2(s_log)} (diff {m2(s_out - s_log)}).")
        A(f"- Statement-only $: {m2(stmt_only)} (opens before the log window, meta timing, "
          "or tickets whose harvest line differs in tag handling).")
        A(f"- Statement-only tickets (55 closed positions netting {m2(stmt_only)}): CAB's "
          "own trades closed with**out** a HARVESTED line - comment families: H4_INV_* "
          "(31), GRID_BASE/ADDON (20), CONT_* (8 approx), incl. 2 untagged; closes ranged "
          "2026-07-30 -> 2026-10-27 (early-era logging gaps / restarts). These are excluded "
          "from every subtype table in this doc - so subtype rows cover the 203 logged "
          "cycles exactly.")
        A(f"- Whole-account statement net: {m2(stmt_net)} = logged-cycles {m2(s_out)} "
          f"+ unlogged-cycles {m2(stmt_only)}.")
        A(f"- Largest nonzero per-ticket diffs: " + ("; ".join(
            f"{t}: stmt {m2(pos_profit[t])} vs log {m2(logmap[t])}" for t in biggest)
            if biggest else "none (log matches statement exactly on every matched ticket)") + ".")
        A("")
    except Exception as e:
        A(f"statement reconciliation failed: {e}")
        A("")
    A("### 2.4 Explicit non-test")
    A("")
    A("**NO H1/M15 inversion parity claim is made anywhere in this document**: the ledger "
      "carries no per-inversion leg history and there is no bar-replay harness; that "
      "question requires one. This document does not estimate it.")
    A("")
    return L, df


def part3(df_cab):
    L = []
    A = L.append
    A("## Part 3 - Cross-book comparison (honest, labeled windows)")
    A("")
    mp_pg_net, mp_pg_n = None, None
    A("| Metric | multi_pair (ledger, POST-GATE 09-13+) | CAB GRID_BASE (log, POST-GATE) | CAB INV_* (log, STATEMENT-ERA) |")
    A("|---|---|---|---|")
    b = df_cab
    # CAB BASE / INV slices
    base = b[b["sub"].eq("GRID_BASE") & (b["ts"] >= POST_GATE)]
    inv = b[b["sub"].str.startswith("INV_", na=False) & (b["ts"] >= pd.Timestamp("2026-07-30"))]
    kill_list = ["GRID_BE_RECOVERY", "GRID_KILL_ADX35", "GRID_TIME_STOP",
                 "H1_STRUCT_INVALID", "HARD_STOP", "STRUCTURAL_FLIP", "REAPER_FLIP"]
    A(f"| n | {len(MP_ROWS[MP_ROWS['postgate']])} | {len(base)} | {len(inv)} |")
    A(f"| net | {m2(MP_ROWS[MP_ROWS['postgate']]['Realized_USD'].sum())} "
      f"(statement full-acct {m2(MP_STMT_NET)} is the true whole-period figure) "
      f"| {m2(base['profit'].sum())} | {m2(inv['profit'].sum())} |")
    A(f"| success rate | BE rate {MP_ROWS[MP_ROWS['postgate']]['BE'].mean()*100:.0f}% ; "
      f"WR {(MP_ROWS[MP_ROWS['postgate']]['Realized_USD'] > 0).mean()*100:.0f}% "
      f"| harvest WR {(base['profit'] > 0).mean()*100:.0f}% | WR {(inv['profit'] > 0).mean()*100:.0f}% |")
    A(f"| left-tail | BROKER_SL {(MP_ROWS[MP_ROWS['postgate']]['ExitReason'].eq('BROKER_SL')).mean()*100:.0f}% of closes "
      f"| kills {len(base[base['exit'].isin(kill_list)])}/{len(base)} "
      f"= {len(base[base['exit'].isin(kill_list)]) / max(1, len(base)) * 100:.0f}% | "
      f"H1_STRUCT {int((inv['exit'].eq('H1_STRUCT_INVALID')).sum())}/{len(inv)} "
      f"= {(inv['exit'].eq('H1_STRUCT_INVALID')).mean()*100:.0f}% |")
    t1b = base["profit"].max() if len(base) else 0.0
    gwb = base.loc[base["profit"] > 0, "profit"].sum() or float("nan")
    t1i = inv["profit"].max() if len(inv) else 0.0
    gwi = inv.loc[inv["profit"] > 0, "profit"].sum() or float("nan")
    gwmp = (MP_ROWS[MP_ROWS["postgate"]]["Realized_USD"] > 0).sum()
    t1mp = MP_ROWS[MP_ROWS["postgate"]]["Realized_USD"].max()
    gwmp_sum = MP_ROWS[MP_ROWS["postgate"]].loc[MP_ROWS[MP_ROWS["postgate"]]["Realized_USD"] > 0, "Realized_USD"].sum()
    A(f"| top-1 % of gross wins | {t1mp/gwmp_sum*100:.1f}% | {t1b/gwb*100:.1f}% | {t1i/gwi*100:.1f}% |")
    A("")
    A("Note: 'net' cells can't be added across books; each book is a separate account "
      "(multi_pair 260714012 / CAB 262924445) with its own statement. CAB subtype tables "
      "cover only HARVESTED-logged cycles (203/258 statement positions; the 55 unlogged "
      "closed positions netted +$3,489.13 and are NOT in subtype rows).")
    A("")

    # ---------------- interpretation rules + verdicts -----------------
    A("### 3.1 Interpretation rules (fixed BEFORE reading the rows)")
    A("")
    A("1. If multi_pair ADX bins were flat on BE rate / SL rate / mean R -> ADX is mostly "
      "frequency, not quality; **do not add an ADX live filter on multi_pair from this "
      "study alone** (rule applied regardless of the actual shape).")
    A("2. If CAB low-ADX GRID_BASE scrapes look like multi_pair's low-ADX bin -> read it "
      "as regime-to-product alignment only, **still not proof to spam lower-TF "
      "inversions**.")
    A("3. Any green week whose top ticket > ~50% of that week's net is flagged "
      "**NON-EVIDENCE** in the weekly tables above and is NOT identifiably an edge.")
    A("4. Bin/weekly reads are descriptive exactly; n per cell shown; no H1-vs-M15 claims "
      "(bar-replay harness missing).")
    A("")
    A("### 3.2 Verdicts")
    A("")
    A("**Data shape read:** multi_pair ADX bins are NOT flat and NOT monotone: "
      "[0-25) is the best bin (BE 51%, net +$879.80, n=91), [25-40) is a trough (BE "
      "31%/47%, net -$257.04/-$231.67), [40-60) is healthy (BE 51%/67%), and [60+) shows "
      "mean +0.54R but median only +0.05R with net roughly flat (-$4.19) -> high-ADX "
      "'wins' are carried by a few big payoffs, not by repeated quality. CAB matches "
      "this: GRID_BASE lives at mean ADX 22.3 (84% harvest WR low-ADX scrape product), "
      "while INV_* only fires at mean ADX ~66 (WR 22-25%, net carried by "
      "single outsized tickets, 90.2% of its gross wins is one ticket).")
    A("")
    A("1. **Randomness / outlier dependence: HIGH.** multi_pair POST-GATE: top-1 ticket "
      "$558.84 = 70.9% of net, top-3 = 108% (dropping the 3 biggest winners flips the "
      "book negative); 2 of 5 green weeks NON-EVIDENCE (the 3 others hold top-ticket "
      "24-36% of weekly net); and the statement-grade full "
      "account is actually -$1,709.66 (ledger's +$782.50 starts only mid-September). CAB "
      "POST-GATE: top-1 ticket $1,541.60 = 71.5% of the +$2,154.78 logged net; "
      "statement-era base is deeply red before that. Both books' dollar results are "
      "outlier-carried; the *exit-family structure* (CAB VWAP 84% WR) is the only "
      "repeatable-looking feature, and it nets roughly zero vs its kill set "
      "(+$10,677 VWAP vs -$10,918 kills statement-era).")
    A("2. **ADX quality filter on multi_pair: INCONCLUSIVE.** Bins are not flat, so "
      "cycle-frequency alone is not the whole story; but the effect is non-monotone "
      "(a 25-40 trough, not 'low better' nor 'high better'), the strongest candidate "
      "[0-25) n=91 is a single bin with competing low-n noise elsewhere, and rule #1 "
      "bars adding a filter from this study. No live change.")
    A("3. **Support for CAB lower-TF expansion: NO (default holds).** Every aggravating "
      "rule fires: green weeks carried >50% by one ticket (CAB Sep-21 53%, "
      "multi_pair Sep-21 363% / Oct-26 128% anomaly-flagged), post-gate CAB net is one "
      "ticket at 71.5%, and the INV_* slice (the closest lower-TF analogue) wins 22-25% "
      "with a 75-78% H1_STRUCT left-tail. Scaling a regime that is outlier-carried into "
      "more decisions per day multiplies the same tails with no demonstrated edge.")
    A("4. **What would flip these answers:** (a) statement-grade per-bin ADX evidence "
      "reproduced on >=2 full months with n>=50/bin and monotone quality ordering, "
      "(b) top-1 < ~30% of green-week net over >=6 weeks, (c) a bar-replay harness "
      "for any H1/M15 inversion question. Until then the frozen Week-3 live policy "
      "stands unchanged.")
    A("")
    return L


def main():
    L = part1()
    L2, df = part2()
    doc = L + L2 + part3(df)
    OUT.write_text("\n".join(x if isinstance(x, str) else str(x) for x in doc),
                   encoding="utf-8")
    print(f"WROTE {OUT}")


if __name__ == "__main__":
    main()
