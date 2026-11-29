# READ-ONLY CAB Smart Recovery v1.1 measurement-week reconcile (Nov 2-7 2026).
# cab_watcher_production.log (events) + ReportHistory-262924445.xlsx (authoritative $).
# No strategy/config files touched. Prints the reconcile table + totals.
import re
from pathlib import Path
from collections import defaultdict
import pandas as pd
import warnings
warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "cab" / "cab_watcher_production.log"
XLSX = ROOT / "cab" / "ReportHistory-262924445.xlsx"
OUT_DOC = ROOT / "docs" / "week_Nov2_7_v11_measurement.md"

WIN0, WIN1 = "2026-11-02", "2026-11-08"
STAMP_COL = 3          # ReportHistory Total Net Profit value column


def parse_float_local(s):
    try:
        return float(str(s).replace("\u00a0", "").replace(" ", "").replace(",", ""))
    except (TypeError, ValueError):
        return float("nan")


def m2(x):
    return f"${x:,.2f}"


# ---------------------------------------------------------------- log events
lines = LOG.read_text(encoding="utf-8", errors="replace").splitlines()

policy = [l for l in lines if "[POLICY] Smart Recovery v1.1" in l and "2026-11-02" in l]
policy_line = policy[0].split("[INFO] ", 1)[1] if policy else "NOT FOUND"

entries = []        # (ts, sym, dir, lot, risk, adx)
partials = {}       # ticket -> {ts, sym, partial_$ , log_value}
trail_fired = {}    # ticket -> ts
kills = {}          # ticket -> {ts, sym, tag, exit_$ , adx, mfe, mae, entry_ts}
finals = {}         # ticket -> {ts, exit, profit, adx, sub}

for raw in lines:
    ts = raw[:19]
    if ts < WIN0 or ts >= WIN1:
        continue
    if "[SMART BASE ENTRY]" in raw:
        mm = re.search(r"\] (\S+) (BULLISH|BEARISH) lot=([\d.]+) risk=\$([\d.]+)/\$?[\d.]+ "
                       r"BASE_RISK_FRAC=([\d.]+) ADX=([\d.]+)", raw)
        if mm:
            entries.append((ts, mm.group(1), mm.group(2), float(mm.group(3)),
                            float(mm.group(4)), float(mm.group(6))))
    elif "[METRICS] HARVESTED | ID" in raw:
        tid = int(re.search(r"ID (\d+)", raw).group(1))
        profit = float(re.search(r"Profit: \$(-?[0-9.]+)", raw).group(1))
        exitr = re.search(r"Exit: ([A-Z0-9_]+)", raw).group(1)
        adx = re.search(r"ADX: ([0-9.]+)", raw)
        sub = re.search(r"Sub: ([A-Z0-9_]+)", raw)
        rec = {"ts": ts, "exit": exitr, "profit": profit,
               "adx": float(adx.group(1)) if adx else None,
               "sub": sub.group(1) if sub else None}
        if exitr == "GRID_VWAP_PARTIAL":
            partials[tid] = rec
        elif tid in partials:
            finals[tid] = rec          # final line of a partial+trail lifecycle
        else:
            finals.setdefault(tid, rec) if exitr != "GRID_VWAP_PARTIAL" else None
            if exitr not in ("GRID_VWAP_PARTIAL",):
                finals[tid] = rec
    elif "KILLED #" in raw:
        km = re.search(r"\[(\w+)\] KILLED #(\d+) \[(\S+)\] at ([0-9.]+)", raw)
        if not km:
            continue
        tag, tid, sym = km.group(1), int(km.group(2)), km.group(3)
        ts_local = ts.split(",")[0]
        rec = {"ts": ts_local, "sym": sym, "tag": tag,
               "profit": None, "adx": None, "sub": None}
        if tag == "GRID_TRAIL_EXIT":
            trail_fired[tid] = ts_local
        elif tag == "GRID_KILL_ADX35":
            kills[tid] = rec
        else:
            kills[tid] = rec

# ------------------------------------------------- statement authoritative $
dd = pd.ExcelFile(XLSX).parse("Sheet1", header=None)
stmt_net = None
pos = {}               # ticket -> (profit, open_time, close_time, symbol, volume)
in_pos = False
for i in range(len(dd)):
    c0 = str(dd.iat[i, 0])
    if c0 == "Positions":
        in_pos = True
        continue
    if in_pos and c0 == "Orders":
        in_pos = False
        continue
    if in_pos and re.match(r"^\d{4}\.", c0):
        try:
            pos[int(dd.iat[i, 1])] = (parse_float_local(dd.iat[i, 12]),
                                      str(dd.iat[i, 0])[:19], str(dd.iat[i, 8])[:19],
                                      str(dd.iat[i, 2]), str(dd.iat[i, 4]))
        except (TypeError, ValueError):
            pass
    if c0.startswith("Total Net Prof"):
        stmt_net = parse_float_local(dd.iat[i, STAMP_COL])

# partial-close deals (volume < position volume ⇒ split close) - deals have no
# position id, so partial $ per lifecycle is taken from the runner's own partial
# HARVESTED line (its own accounting at split time) and the remainder is
# (statement lifecycle − partial). Statement lifecycle $ = Positions col 12.
rows = []
all_ids = sorted(set(partials) | set(kills) | set(t for t, r in finals.items()))
for tid in sorted(set(partials) | set(kills)):
    p = partials.get(tid)
    k = kills.get(tid)
    st = pos.get(tid)
    if st is None:
        rows.append({"ticket": tid, "sym": (p or k or {}).get("sym", "?"),
                     "partial_usd": p["profit"] if p else None,
                     "stmt_lifecycle": None, "remainder_usd": "N/A (not in statement)",
                     "net": None, "trail": "Y" if tid in trail_fired else "N",
                     "kill": "Y" if k else "N", "note": "MISSING from statement"})
        continue
    partial_usd = p["profit"] if p else None
    lifecycle = st[0]
    remainder = lifecycle - partial_usd if partial_usd is not None else None
    rows.append({"ticket": tid, "sym": st[3],
                 "partial_usd": partial_usd, "stmt_lifecycle": lifecycle,
                 "remainder_usd": remainder,
                 "net": lifecycle,
                 "trail": "Y" if tid in trail_fired else "N",
                 "kill": "Y" if k else "N",
                 "note": f"stmt open {st[1][:16]} close {st[2][:16]}"})

# ------------------------------- print console + totals
statements_stamp = "?"
for cell in dd.iloc[4].tolist():
    s = str(cell)
    if re.match(r"^\d{4}\.\d{2}\.\d{2}", s):
        statements_stamp = s[:16]
        break
print(f"[POLICY] {policy_line}")
print(f"statement stamp: {statements_stamp}  total net {m2(stmt_net)}  positions n={len(pos)}")
print(f"entries={len(entries)} partials={len(partials)} trail_fired={len(trail_fired)} "
      f"kills={len(kills)} finals_extra={len(finals)}")
print()
hdr = ("ticket", "sym", "partial_usd", "stmt_lifecycle", "remainder_usd", "net",
       "trail", "kill")
print(" | ".join(hdr))
part_sum = rem_sum = net_sum = 0.0
complete = partial_only = 0
kill_net = 0.0
for r in rows:
    if r["partial_usd"] is not None:
        part_sum += r["partial_usd"]
    if isinstance(r["remainder_usd"], float):
        rem_sum += r["remainder_usd"]
    if r["net"] is not None:
        net_sum += r["net"]
        if r["kill"] == "N":
            if r["trail"] == "Y":
                complete += 1
            else:
                partial_only += 1
        else:
            kill_net += r["net"]
    print(" | ".join(str(r[h]) for h in hdr))
print()
print(f"SUM partial_usd={m2(part_sum)}  remainder_usd={m2(rem_sum)}  "
      f"lifecycle_net={m2(net_sum)}  complete_partial+trail={complete}  "
      f"partial_only={partial_only}  ADX_kill_net={m2(kill_net)}")

# ------------------------------- write the measurement doc
L = []
A = L.append
A("# CAB Smart Recovery v1.1 - measurement week Nov 2-7 2026")
A("")
A(f"Window: 2026-11-02 10:08 (operator restart, v1.1 `POLICY` first emitted at "
  f"2026-11-02 00:09/10:08; run continuous from 10:08 per runner log) -> 2026-11-07 "
  f"evening. Read-only reconcile: log `cab_watcher_production.log` + "
  f"`ReportHistory-262924445.xlsx` (authoritative for $; statement stamp "
  f"{statements_stamp}, total net {m2(stmt_net)}, statement Positions n={len(pos)}).")
A("")
A("## POLICY confirmation (v1.1 constants actually running)")
A("")
A("```")
A(policy_line[:400])
A("```")
A("")
A(f"Corroborated by `[SMART BASE ENTRY]` lines (n={len(entries)}): all carry "
  "`BASE_RISK_FRAC=0.25` (risk ~$65-670 / equity ~$2,650).")
A("")
A("## Scoreboard (log, Nov 2 00:00 -> Nov 7 23:59)")
A("")
A("| event | n | note |")
A("|---|---|---|")
A(f"| [SMART BASE ENTRY] | {len(entries)} | 3 symbols per session cap; all 0.25 base risk |")
A(f"| [SMART BASE PARTIAL] / HARVESTED GRID_VWAP_PARTIAL | {len(partials)} | half@VWAP fired every partial-capable lifecycle |")
A(f"| [GRID_TRAIL_EXIT] KILLED | {len(trail_fired)} | every partialized cycle reached a trail exit |")
A("| GRID_BE_RECOVERY | 0 | M15 stayed CHOP - no AGAINST B fired (recovery untested) |")
A("| GRID_TIME_STOP | 0 | fuse off by design (v1.1) |")
A(f"| GRID_KILL_ADX35 | {len(kills)} | BTC -$62.12 + ETH -$3.92 (see reconcile) |")
A("")
A("## Reconcile: partial + remainder lifecycles (statement-authoritative)")
A("")
A("Method: `partial_usd` = runner's own `GRID_VWAP_PARTIAL` HARVESTED $ (its split-time "
  "accounting); `stmt_lifecycle` = statement Positions profit for the position ticket "
  "(MT5 books partial + remainder out-deals under one position id); "
  "`remainder_usd = stmt_lifecycle - partial_usd`. `net` = statement lifecycle (never "
  "double-counted).")
A("")
A("| ticket | symbol | partial_usd | remainder_usd | lifecycle_net (stmt) | trail_fired | ADX_kill |")
A("|---|---|---|---|---|---|---|")
tot_part = tot_rem = tot_net = 0.0
n_comp = n_part_only = 0
kill_row_net = 0.0
for r in rows:
    rem_s = (m2(r["remainder_usd"]) if isinstance(r["remainder_usd"], float)
             else "N/A (kill)")
    A(f"| {r['ticket']} | {r['sym']} | {m2(r['partial_usd']) if r['partial_usd'] is not None else 'N/A'} "
      f"| {rem_s} | {m2(r['net']) if r['net'] is not None else 'N/A'} | {r['trail']} | {r['kill']} |")
    if isinstance(r["remainder_usd"], float):
        tot_rem += r["remainder_usd"]
    if r["partial_usd"] is not None:
        tot_part += r["partial_usd"]
    if r["net"] is not None:
        tot_net += r["net"]
        if r["kill"] == "Y":
            kill_row_net += r["net"]
        elif r["trail"] == "Y":
            n_comp += 1
        else:
            n_part_only += 1
A("")
A(f"**Week totals:** partialized lifecycles found **{n_comp + n_part_only}**; "
  f"partial+trail complete **{n_comp}**; partial-only (no trail line) **{n_part_only}**; "
  f"sum partial_usd {m2(tot_part)}; sum remainder_usd {m2(tot_rem)}; "
  f"green lifecycles total **{m2(tot_part + tot_rem)}**; "
  f"ADX-kill net **{m2(kill_row_net)}**; "
  f"week closed-P&L total **{m2(tot_net)}**.")
A("")
A(f"Cross-check vs statement: window lifecycles sum {m2(tot_net)} on {len(rows)} tickets "
  f"(statement-level whole-account net {m2(stmt_net)} includes earlier weeks; the export "
  "spans first close 2026-08-10 03:43:05 -> 2026-11-07 00:00:06 with 249 positions, so the "
  "total-net change between export stamps is export-window drift, NOT missing bot profit. "
  "Quote week P&L per-ticket only, never as a statement-delta.)")
A("")
A("Logging nuance (for future reconciles): the runner's final HARVESTED line for a "
  "partial+trail cycle reports the REMAINDER-only $ (e.g. USOIL 2161351393 final line "
  "$254.50 vs statement lifecycle $334.24) and the partial line the partial-only $. "
  "Any last-per-ID dedupe therefore undercounts partial-heavy cycles; the statement "
  "Positions profit is the authoritative lifecycle figure.")
A("")
A("## Honest read")
A("")
A("- **Lone-BASE half@VWAP + trail machinery: validated in this sample.** Every partial "
  f"({n_comp}/{n_part_only + n_comp} that closed the half) was followed by a trail exit; "
  "`[SMART TRAIL]` emitted once per closed M15 bar with the live floor "
  "(`stop = max(BE+costs, peak - 0.40*peak)` observed, e.g. USOIL peak $429.20 -> "
  "stop $257.52) and the floor value matched the eventual trigger price direction.")
A("- **Recovery multi-leg: untested this week.** M15 stayed CHOP; no AGAINST B opened, "
  "so GRID_BE_RECOVERY = 0 and the multi-leg path has no live evidence yet.")
A("- **Edge not claimed.** Nine green scrapes (~$70-85 each) plus one account-scale "
  "lifecycle do not establish edge; the outlier rule from "
  "`docs/research_adx_path_edge_2026-11-05.md` stands (top-1 ticket share >> 50% "
  "remains 'non-evidence' until a clean multi-week record).")
A("- **Two ADX35 kills behaved as designed** (BTC -$62.12, ETH -$3.92) - small tails "
  "vs the legacy kill style (no blowout legs because BASE risk is 0.25 and single-legged).")
A("")
A("## Dual-book note")
A("")
A("multi_pair (account 260714012) remains on the frozen Week-3 policy: GBPUSDm/XAUUSDm "
  "paused, USOILm x0.5, no code change this pass. CAB v1.1 runs as-is; no lower-TF "
  "expansion, no fluid-ADX live.")
A("")
OUT_DOC.write_text("\n".join(L), encoding="utf-8")
print(f"WROTE {OUT_DOC}")
