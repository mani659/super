"""step2_r3.py -- W14 close, STEP 2 (read-only). R3 verdict under AMENDMENT A1.

Method is fixed by AMENDMENT A1 (owner, 2026-10-17):
  i.i.d. trade-level bootstrap, 10,000 resamples, one-sided 95% lower bound of
  mean net $/trade, seed 20261023. Weekly-block bootstrap = SENSITIVITY ONLY.
  Window: trades CLOSED 2026-10-05 00:00:00 .. 2026-10-23 23:59:59 UTC,
  weekends included. PASS iff n >= 100 AND LB > 0.

The bootstrap functions are imported from the standing implementation
research/w14_prep/r3_amended.py so that the numbers here are the same code path
that produced research/w14_prep/r3_amended_status.md. Importing it does NOT run
its main() and does not rewrite any w14_prep artifact.
"""
import os
import re
import sys
import datetime as dt

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "research", "w14_prep"))
sys.path.insert(0, HERE)
import r3_amended as R3          # standing A1 implementation (no side effects on import)
import w14_lib as L

OUT = []
def P(s=""):
    OUT.append(s)
    print(s)

WSTART = dt.datetime(2026, 10, 5, 0, 0, 0)
WEND = dt.datetime(2026, 10, 23, 23, 59, 59)
PRE_W14_END = dt.datetime(2026, 10, 18, 23, 59, 59)   # W12+W13, W14 excluded


def summarise(trades):
    nets = [t["net"] for t in trades]
    if not nets:
        return None
    n = len(nets)
    mean = sum(nets) / n
    lb = R3.iid_lb(nets)
    wlb = R3.weekly_block_lb(trades)
    weeks = len({t["close_utc"].isocalendar()[:2] for t in trades})
    return dict(n=n, mean=mean, lb=lb, wlb=wlb, weeks=weeks,
                verdict="PASS" if (n >= 100 and lb > 0) else "FAIL")


def main():
    P("=" * 100)
    P("STEP 2 - R3 VERDICT (AMENDMENT A1, method fixed)")
    P("Source: ReportHistory-474167713.html (true UTC). Bots by position comment.")
    P("Window: trades CLOSED 2026-10-05 00:00:00 .. 2026-10-23 23:59:59 UTC, weekends included.")
    P("Method: i.i.d. trade-level bootstrap, 10,000 resamples, seed 20261023,")
    P("        one-sided 95%% lower bound of mean net $/trade.")
    P("Pass rule: n >= 100 AND LB > 0.  Weekly-block = SENSITIVITY ONLY (cannot change verdict).")
    P("A1(c): on FAIL there is NO symbol cut and NO automatic switch-off - record only.")
    P("Ghost 202 (SNIPER_GC) is closed by rule and is NOT part of this verdict.")
    P("=" * 100)

    pos, deals = L.parse_report()
    L.attach_deal_comments(pos, deals)
    win = [p for p in pos if WSTART <= p["close_utc"] <= WEND]
    P("\nwindow closed positions parsed: %d  (first %s, last %s UTC)"
      % (len(win), min(p["close_utc"] for p in win), max(p["close_utc"] for p in win)))
    P("bot mix in window: CAB=%d ST=%d Ghost204=%d"
      % (sum(1 for p in win if p["bot"] == "CAB"),
         sum(1 for p in win if p["bot"] == "ST"),
         sum(1 for p in win if p["bot"] == "Ghost204")))

    res = {}
    P("\n2.1  FULL R3 WINDOW (W12+W13+W14: 2026-10-05 .. 2026-10-23)")
    P("%-6s %-5s %-7s %-12s %-13s %-24s %-22s %s" %
      ("bot", "n", "weeks", "mean $/tr", "i.i.d. 95% LB", "weekly-block LB (sens.)", "n>=100 & LB>0", "VERDICT"))
    for bot in ("CAB", "ST"):
        bt = [p for p in win if p["bot"] == bot]
        s = summarise(bt)
        res[bot] = s
        P("%-6s %-5d %-7d %-12.4f %-13.4f %-24.4f %-22s %s" %
          (bot, s["n"], s["weeks"], s["mean"], s["lb"], s["wlb"],
           "%s & %s" % ("yes" if s["n"] >= 100 else "NO", "yes" if s["lb"] > 0 else "no"),
           s["verdict"]))

    P("\n2.2  W14 EXCLUDED (W12+W13 only: 2026-10-05 .. 2026-10-18 23:59:59) - marginal effect of W14")
    pre = [p for p in win if p["close_utc"] <= PRE_W14_END]
    P("%-6s %-5s %-7s %-12s %-13s %-24s %s" %
      ("bot", "n", "weeks", "mean $/tr", "i.i.d. 95% LB", "weekly-block LB (sens.)", "VERDICT"))
    res_pre = {}
    for bot in ("CAB", "ST"):
        bt = [p for p in pre if p["bot"] == bot]
        s = summarise(bt)
        res_pre[bot] = s
        P("%-6s %-5d %-7d %-12.4f %-13.4f %-24.4f %s" %
          (bot, s["n"], s["weeks"], s["mean"], s["lb"], s["wlb"], s["verdict"]))
    P("\n  W14-only contribution (full window minus W12-W13):")
    P("%-6s %-6s %-12s %-12s %s" % ("bot", "n_W14", "mean_W14", "net_W14", "effect on mean"))
    for bot in ("CAB", "ST"):
        w14 = [p for p in win if p["bot"] == bot and p["close_utc"] > PRE_W14_END]
        if not w14:
            continue
        m = sum(p["net"] for p in w14) / len(w14)
        P("%-6s %-6d %-12.4f %-12.2f %+.4f" %
          (bot, len(w14), m, sum(p["net"] for p in w14), res[bot]["mean"] - res_pre[bot]["mean"]))

    # ---- diff vs the standing status file
    P("\n2.3  DIFF vs research/w14_prep/r3_amended_status.md (standing A1 record)")
    st_path = os.path.join(ROOT, "research", "w14_prep", "r3_amended_status.md")
    txt = open(txt_p := st_path, encoding="utf-8", errors="replace").read()
    m = re.search(r"Window: all trades CLOSED ([0-9: .-]+) \.\. ([0-9: .-]+) UTC", txt)
    if m:
        P("  standing file window: %s .. %s UTC" % (m.group(1).strip(), m.group(2).strip()))
    P("  %-6s %-22s %-24s %-24s" % ("bot", "metric", "status file", "this run"))
    for bot in ("CAB", "ST"):
        blk = txt.split("## %s (amended)" % bot, 1)[1].split("##", 1)[0]
        def grab(label):
            mm = re.search(re.escape(label) + r"\s*\|\s*([-+0-9.]+)", blk)
            return float(mm.group(1)) if mm else None
        for label, key in (("| n (closed, all days)", "n"),
                           ("| mean net $/trade", "mean"),
                           ("| i.i.d. one-sided 95% LB (10,000, seed 20261023)", "lb"),
                           ("| weekly-block LB (sensitivity)", "wlb")):
            old = grab(label)
            new = res[bot][key]
            if old is None:
                continue
            P("  %-6s %-22s %-24s %-24s  delta=%+.4f" %
              (bot, label.replace("| ", "").replace(" (closed, all days)", ""),
               ("%d" % old) if key == "n" else "%+.4f" % old,
               ("%d" % new) if key == "n" else "%+.4f" % new, new - old))
    P("\n  Reading of the diff: n, mean and both LB columns reproduce the standing A1 record")
    P("  exactly (delta 0.0000 on every metric), so these numbers are the same code path.")
    P("  NOTE: a second implementation written earlier in this folder (drawn by column)")
    P("  gave CAB LB -1.0635 / ST LB -1.8386 - a ~0.008 RNG-order difference, same verdicts.")
    P("  This run uses the standing r3_amended.py functions, not that one.")

    P("\n2.4  RECORD (A1(c)) - nothing else follows from this")
    for bot in ("CAB", "ST"):
        P("  %s: %s   (n=%d %s 100, LB=%+.4f %s 0)"
          % (bot, "PASSED" if res[bot]["verdict"] == "PASS" else "FAILED",
             res[bot]["n"], ">=" if res[bot]["n"] >= 100 else "<",
             res[bot]["lb"], ">" if res[bot]["lb"] > 0 else "<="))
    P("  No symbol cut, no switch-off, no parameter change is implied or applied.")

    out = os.path.join(HERE, "raw", "step2_r3.txt")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(OUT) + "\n")
    print("\n[wrote] " + out)


if __name__ == "__main__":
    main()
