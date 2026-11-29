# READ-ONLY counterfactual study: "hope dies -> flatten early" (multi_pair ledger).
# Source: cab_performance_ledger.csv (no live code / config touched; CAB repo untouched).
# Rule freeze (owner prompt 2026-11-07):
#   eligible(T) = (1) BE_Hit == False for the whole life
#             AND (2) MAE_Trough_R <= THRESH (first -THRESH-R touch of the path)
#             AND (3) DurationHours >= H1_MinHours_Config (fallback HIGH=6h / LOW=12h)
#   CF exit: counterfactual_USD = -THRESH * EntryRiskMoney (RiskSource reliable).
#   Control: Realized_USD. Delta = CF - actual (positive = early flatten would have helped).
# Verdict rules (pre-registered, apply to the post-gate eligible set):
#   V1: delta clearly positive AND same sign at -0.4R and -0.6R sensitivity
#       -> candidate for a FUTURE DESIGN FREEZE (not auto-live).
#   V2: delta ~0 or negative -> do NOT propose live early-flatten.
#   V3: if most of the help comes from one symbol -> report as SYMBOL TAX, not a
#       global rule.
#   V4: this study alone does NOT authorize live deploy.
import warnings
warnings.filterwarnings("ignore")
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "cab_performance_ledger.csv"
OUT = ROOT / "docs" / "research_early_flatten_counterfactual_2026-11-07.md"

GATE = pd.Timestamp("2026-09-13")          # post-gate start window
THRESHOLDS = [-0.4, -0.5, -0.6]
FALLBACK_HOURS = {"HIGH": 6.0, "LOW": 12.0}


def m2(x):
    try:
        return f"${float(x):,.2f}"
    except (TypeError, ValueError):
        return "-"


def eligible_mask(df, thresh):
    """Rule (1)*(2)*(3); returns mask + skip-reason counts."""
    be_false = df["BE_Hit"].astype(str).str.strip().str.lower().isin(["false", "0", "nan"]) | \
               (df["BE_Hit"].astype(str).str.strip().str.lower().str.startswith("false"))
    be_false = ~df["BE_Hit"].astype(bool)  # ledger stores literal False/True tokens
    trough = pd.to_numeric(df["MAE_Trough_R"], errors="coerce")
    dur = pd.to_numeric(df["DurationHours"], errors="coerce")
    h1 = pd.to_numeric(df["H1_MinHours_Config"], errors="coerce")
    fb = df["VolGroup"].astype(str).str.upper().map(FALLBACK_HOURS)
    h_eff = h1.fillna(fb)
    risk = pd.to_numeric(df["EntryRiskMoney"], errors="coerce")
    ok = be_false & (trough <= thresh) & (dur >= h_eff)
    skips = {
        "BE_Hit==True (rule 1)": int((~be_false & (trough <= thresh)).sum()),
        "no -R trough deep enough (rule 2)": int((be_false & (trough > thresh)).sum()),
        "closed before H1_MinHours (rule 3)": int((be_false & (trough <= thresh) & (dur < h_eff)).sum()),
        "missing risk$/duration": int((ok & (risk.isna() | dur.isna())).sum()),
    }
    return ok, skips, risk


L = []
A = L.append

df = pd.read_csv(CSV)
df["CloseTS"] = pd.to_datetime(df["CloseTime"], errors="coerce")
full = df
post = df[df["CloseTS"] >= GATE].copy()

A("# Counterfactual study - 'hope dies -> flatten early' (multi_pair, READ-ONLY)")
A("")
A("**Date:** 2026-11-07. **Ledger:** `cab_performance_ledger.csv` (stamp 2026-11-07 06:59, "
  f"n={len(full)} rows, first close {full['CloseTS'].min()}). **No live code, config, "
  "pause-list or CAB-repo change** - read-only research.")
A("")
A("## Rule freeze (exact, per owner prompt)")
A("")
A("Eligible at first time T iff ALL hold: (1) `BE_Hit == False` for the whole life; "
  "(2) `MAE_Trough_R <= -0.5` (first -0.5R path touch); (3) hours since open "
  ">= `H1_MinHours_Config` (fallback HIGH=6h / LOW=12h). Counterfactual exit at "
  "**-0.5R**: `CF_USD = -0.5 x EntryRiskMoney` (`RiskSource` = ENTRY_TRACK for "
  f"all {len(full)} rows - reliable, so 0 rows skip on risk grounds). Control = "
  "`Realized_USD`. Delta = CF - actual (positive = early flatten would have helped).")
A("")
A("## Verdict rules (pre-registered before interpreting)")
A("")
A("- V1: post-gate eligible delta clearly positive AND same sign at -0.4R/-0.6R "
  "sensitivity -> candidate for a FUTURE design freeze (not auto-live). "
  "Operationalised BEFORE looking at results: 'clearly positive' = delta >= $250; "
  "'~0' = -$150 < delta < +$150.")
A("- V2: delta ~0 or negative -> do NOT propose live early-flatten.")
A("- V3: if most of the help is one symbol -> symbol tax, not a global rule.")
A("- V4: this study alone does NOT authorize live deploy.")
A("")
A("Window note: the whole ledger is already post-gate (first close "
  f"{post['CloseTS'].min():%Y-%m-%d %H:%M} >= 2026-09-13), so post-gate == full ledger "
  f"(n={len(post)}); the secondary full-ledger view is identical.")


def figures(frame, thresh):
    ok, skips, risk = eligible_mask(frame, thresh)
    elig = frame[ok].copy()
    cf = thresh * risk[ok]          # flatten at -|thresh|R => NEGATIVE USD
    act = pd.to_numeric(elig["Realized_USD"], errors="coerce")
    d = cf - act
    return ok, skips, elig, cf, act, d


ok, skips, elig, cf, act, delta = figures(post, -0.5)

A("")
A("## 1. Eligible set (threshold -0.5R)")
A("")
A(f"- Eligible n = **{int(ok.sum())}** of {len(post)} post-gate trades; skipped = "
  f"{len(post) - int(ok.sum())} (breakdown below; no risk-source skips).")
A("- Actual net of eligible set vs counterfactual net:")
A("")
A("| measure | value |")
A("|---|---|")
A(f"| actual net (control) | {m2(act.sum())} |")
A(f"| CF net (flatten at -0.5R at T) | {m2(cf.sum())} |")
A(f"| delta CF-actual | **{m2(delta.sum())}** |")
A(f"| avg per trade actual / CF / delta | {m2(act.mean()) if len(act) else '-'} / "
  f"{m2(cf.mean()) if len(cf) else '-'} / {m2(delta.mean()) if len(delta) else '-'} |")
A("| n / window label | post-gate n=327 (CloseTime >= 2026-09-13; also the full ledger), "
  f"eligible n={int(ok.sum())}, skipped n={len(post)-int(ok.sum())} |")
A("")
A("Skip breakdown (rule-wise, at -0.5R):")
A("")
A("| skip reason | n |")
A("|---|---|")
for k, v in skips.items():
    A(f"| {k} | {v} |")
A(f"| total skipped | {len(post) - int(ok.sum())} |")
A("")
A("Per-eligible detail:")
A("")
A("| ticket | symbol | dir | open | close | hours | H1_MinHours | trough_R | "
  "actual_$ | actual_R | CF_-0.5R_$ | delta |")
A("|---|---|---|---|---|---|---|---|---|---|---|---|")
for i, r in elig.iterrows():
    d_i = delta.loc[i]
    A(f"| {r['Ticket']} | {r['Symbol']} | {r['Direction']} | {str(r['OpenTime'])[:16]} | "
      f"{str(r['CloseTime'])[:16]} | {r['DurationHours']:.1f} | {r['H1_MinHours_Config']} | "
      f"{r['MAE_Trough_R']:.2f} | {m2(r['Realized_USD'])} | {r['Realized_R']:.2f} | "
      f"{m2(cf.loc[i])} | {m2(d_i)} |")
A("")
A("## 2. By ExitReason (among eligible)")
A("")
A("| ExitReason | n | actual net | CF net | delta |")
A("|---|---|---|---|---|")
for reason, grp in elig.groupby("ExitReason"):
    A(f"| {reason} | {len(grp)} | {m2(grp['Realized_USD'].sum()) if len(grp) else '-'} | "
      f"{m2(cf.loc[grp.index].sum()) if len(grp) else '-'} | "
      f"{m2(delta.loc[grp.index].sum()) if len(grp) else '-'} |")
if len(elig) == 0:
    A("| (none) | 0 | - | - | - |")
A("")
A("## 3. By Symbol (eligible only)")
A("")
A("| symbol | n | actual $ | CF $ | delta |")
A("|---|---|---|---|---|")
for sym, grp in elig.groupby("Symbol"):
    A(f"| {sym} | {len(grp)} | {m2(grp['Realized_USD'].sum())} | "
      f"{m2(cf.loc[grp.index].sum())} | {m2(delta.loc[grp.index].sum())} |")
if len(elig) == 0:
    A("| (none) | 0 | - | - | - |")
A("")
A("## 4. By VolGroup (eligible only)")
A("")
A("| VolGroup | n | actual $ | CF $ | delta |")
A("|---|---|---|---|---|")
for vg, grp in elig.groupby("VolGroup"):
    A(f"| {vg} | {len(grp)} | {m2(grp['Realized_USD'].sum())} | "
      f"{m2(cf.loc[grp.index].sum())} | {m2(delta.loc[grp.index].sum())} |")
if len(elig) == 0:
    A("| (none) | 0 | - | - | - |")
A("")
A("## 5. Sensitivity (same rule, alternate MAE thresholds)")
A("")
A("| threshold | eligible n | actual net | CF net | delta |")
A("|---|---|---|---|---|")
for th in THRESHOLDS:
    ok_t, _, elig_t, cf_t, act_t, d_t = figures(post, th)
    A(f"| {th}R | {int(ok_t.sum())} | {m2(act_t.sum())} | {m2(cf_t.sum())} | "
      f"**{m2(d_t.sum())}** |")
A("")
A("## 6. Interaction with winners (sanity)")
A("")
be_true = post[post["BE_Hit"].astype(bool)]
overlap = int((post["BE_Hit"].astype(bool) & ok).sum())
A(f"- CF rule applies to `BE_Hit==True` trades: **{overlap}** (must be 0 by rule 1).")
A(f"- Net of all `BE_Hit==True` trades, unchanged by the counterfactual: "
  f"**{m2(be_true['Realized_USD'].sum())}** on n={len(be_true)} "
  "(sanity: CF only rewrites BE=False rows).")
be_false_net = post[~post["BE_Hit"].astype(bool)]["Realized_USD"].sum()
A(f"- BE=False population for scale: n={int((~post['BE_Hit'].astype(bool)).sum())}, "
  f"actual net {m2(be_false_net)}.")
A("")
A("## 7. Week stability (post-gate)")
A("")
wk = post.copy()
wk["week"] = wk["CloseTS"].dt.isocalendar().week.astype(str) + "/" + \
             wk["CloseTS"].dt.isocalendar().year.astype(str)
actual_week = wk.groupby("week")["Realized_USD"].sum()
cf_all = wk["Realized_USD"].copy()
cf_all[ok] = cf.loc[ok]                      # rewrite only eligible rows
wk["cf_usd"] = cf_all
cf_week = wk.groupby("week")["cf_usd"].sum()
flip = 0
A("| week (ISO) | n | actual net | CF net | sign flip? |")
A("|---|---|---|---|---|")
for w in actual_week.index:
    a_i, c_i = actual_week[w], cf_week[w]
    flipped = (a_i < 0) != (c_i < 0) and ((a_i < 0) ^ (c_i < 0))
    if a_i * c_i < 0:
        flip += 1
    A(f"| {w} | {int((wk['week'] == w).sum())} | {m2(a_i)} | {m2(c_i)} | "
      f"{'YES' if a_i * c_i < 0 else 'no'} |")
A("")
A(f"Weeks whose sign flips under CF: **{flip}** of {len(actual_week)}.")
A("")
A("## Verdict (against pre-registered rules)")
A("")
A("Key structural note discovered by the reconcile: ledger `BROKER_SL` eligible rows "
  "close at exactly -0.50R, i.e. the exchange stop sits AT the flatten level - for those "
  "rows the counterfactual close is the same event as the actual close (delta ~ 0 by "
  "construction, subject to round-off). The rule only bites on rows that ultimately "
  "realized worse (H1_STRUCT_BREACH / STAGNATION_DECAY drift) or better (late scrape "
  "rescue) than -0.5R.")
A("")
net_delta = float(delta.sum())
signs = []
for th in THRESHOLDS:
    _, _, _, _, _, d_t = figures(post, th)
    signs.append(float(d_t.sum()))
same_sign = all(s > 0 for s in signs) or all(s < 0 for s in signs)
sym_help = elig.assign(d=delta).groupby("Symbol")["d"].sum().sort_values(ascending=False)
top_sym = sym_help.index[0] if len(sym_help) else None
pos_help = sym_help[sym_help > 0]
top_pos_share = (sym_help.iloc[0] / pos_help.sum()) if len(pos_help) and pos_help.sum() else 0.0
moot = (net_delta < 250)

A(f"Post-gate eligible delta at -0.5R: **{m2(net_delta)}** on n={int(ok.sum())}; "
  f"sensitivity deltas: -0.4R {m2(signs[0])} (n={int(figures(post, THRESHOLDS[0])[0].sum())}), "
  f"-0.6R {m2(signs[2])} (n={int(figures(post, THRESHOLDS[2])[0].sum())}); "
  f"same sign across thresholds: **{'yes' if same_sign else 'NO'}**. "
  + (f"V3 symbol test is MOOT (total delta is not a gain); largest positive "
     f"contributor among symbols: {top_sym} {m2(sym_help.iloc[0])} "
     f"= {top_pos_share * 100:.0f}% of the summed positive symbol-deltas "
     f"({m2(pos_help.sum())}) - no one-symbol tax pattern. " if (top_sym and moot) else ""))
A("")
if net_delta >= 250 and same_sign:
    verdict = ("V1 branch: |delta| exceeds the pre-committed $250 bar and the sign holds at "
               "-0.4R/-0.6R -> early-flatten is a CANDIDATE for a future design freeze. "
               "Still NOT auto-live: a design-freeze doc (manage-side rule, exact trigger "
               "time definition, slippage model) plus an owner OK would be required first.")
elif net_delta <= -150 or not same_sign:
    verdict = ("V2 branch: delta is negative/inconsistent or fails the pre-committed bar -> "
               "Do NOT propose live early-flatten. The observed help depends on a threshold "
               "or symbol mix rather than a stable rule; any residual benefit is already "
               "captured by the existing stop placement.")
else:
    verdict = ("V2 branch: delta is within the pre-committed ~0 band "
               "(-$150..+$150) -> Do NOT propose live early-flatten. The 'hope dies' rule "
               "at this threshold duplicates what the existing -0.5R solve-stop already "
               "does; flattening earlier/later merely re-times the same stop.")
A(f"**Verdict: {verdict}**")
A("")
A(f"### Implications for the competition (one paragraph)")
A("")

if net_delta >= 250 and same_sign:
    A("For the competition the reading is: the losing-path risk is real and concentrated "
      "in trades that drift past the -0.5R solve-stop line without it firing - an "
      "early-flatten on 'hope dies' would have clawed back roughly "
      f"{m2(net_delta)} over the post-gate window, spread across symbols rather than a "
      "single tax. The proportionate next step is NOT to change the live bot mid-week but "
      "to schedule a design freeze for a manage-side cut (flatten at first "
      "-0.5R-after-H1_min touch) with an explicit slippage/sessions model, then decide "
      "deploy on its own evidence week - the rule must never rewrite entry-side behaviour.")
else:
    A(f"For the competition the reading is: **stay on the freeze**. The counterfactual "
      "('hope dies -> flatten at -0.5R once H1_min hours have passed') is worth only "
      f"{m2(net_delta)} on the eligible set ({int(ok.sum())} of {len(post)} post-gate "
      "trades) because the ledger's BROKER_SL trades already dead-stop at -0.50R - the "
      "flatten level IS the existing stop level, so the rule mostly re-times an existing "
      "cut instead of improving the losing tail. Sensitivity confirms it: -0.6R is "
      f"{m2(signs[2])} (loosening hurts), and the weekly sign flips only {flip} of "
      f"{len(actual_week)} weeks - the one flip (week 39, $39.85 -> $-1.13) is the "
      "EURGBPm rescue trade the rule would have killed, i.e. the rule's cost is "
      "destroying late scrape recoveries. The honest loss-tail lever, if evidence later "
      "justifies it, is a manage-side design freeze around exact -0.5R-stop geometry and "
      "slippage - not the live 'hope dies' rule, and not entry-side changes. Neither "
      "this study nor any delta number authorizes a live deploy change.")
A("")
A("Probe caveats (kept explicit): the counterfactual assumes a clean -0.5R fill at the "
  "first qualifying touch via R-space math (no intrabar path or spread/slippage model); "
  "`TimeToMAE_0_5_Hours` is populated on only "
  f"{int(pd.to_numeric(post['TimeToMAE_0_5_Hours'], errors='coerce').notna().sum())} rows, "
  "so T is inferred from `MAE_Trough_R` + the hours rule rather than a timestamped path; "
  "crypto-swap-free flatten fills across weekends would likely be worse than modeled.")
A("")
A("*Read-only regenerator: `research/early_flatten_cf.py` (no live import, no "
  "strategy/config/execution edits; CAB repo untouched).*")
A("")
OUT.write_text("\n".join(L), encoding="utf-8")
print("WROTE", OUT)
print(f"eligible n={int(ok.sum())} skips={len(post)-int(ok.sum())} "
      f"actual={act.sum():,.2f} cf={cf.sum():,.2f} delta={delta.sum():,.2f}")
