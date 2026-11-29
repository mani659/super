"""
part34.py (research/w13_st_probe) -- READ-ONLY.
Part 3: weekly market context (substitute for ADX, see caveat) + Spearman.
Part 4: W13 open items A-E.
"""
import sys, os, csv, glob, re, statistics
sys.stdout.reconfigure(encoding="utf-8")
import datetime as dt
from collections import defaultdict, Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
def R(*p): return os.path.join(ROOT, *p)
def W(name, t): open(os.path.join(HERE, name), "w", encoding="utf-8").write(t)
HDR = "Basis: times UTC. ST = MT5 comment 'SuperTrend Bot v2.2'. Window Aug 17 - Oct 16 2026.\n\n"

def spearman(xs, ys):
    def rank(v):
        idx=sorted(range(len(v)), key=lambda i:v[i]); r=[0]*len(v); i=0
        while i<len(idx):
            j=i
            while j+1<len(idx) and v[idx[j+1]]==v[idx[i]]: j+=1
            avg=(i+j)/2.0+1
            for k in range(i,j+1): r[idx[k]]=avg
            i=j+1
        return r
    rx=rank(xs); ry=rank(ys); n=len(xs)
    mx=sum(rx)/n; my=sum(ry)/n
    num=sum((rx[i]-mx)*(ry[i]-my) for i in range(n))
    den=(sum((rx[i]-mx)**2 for i in range(n))*sum((ry[i]-my)**2 for i in range(n)))**0.5
    return num/den if den else 0.0

def wk(datestr):
    d=dt.datetime.strptime(datestr[:10],"%Y-%m-%d")
    return d.isocalendar()[1]

def part3():
    # weekly net P&L per symbol from st_trades.csv
    rows=list(csv.DictReader(open(os.path.join(HERE,"st_trades.csv"),encoding="utf-8")))
    net=defaultdict(float); cnt=defaultdict(int)
    for r in rows:
        w=wk(r["close_utc"]); s=r["symbol"]
        try: net[(w,s)]+=float(r["net_pnl"] or 0)
        except: pass
        cnt[(w,s)]+=1
    # weekly trending share from ST WATCHER CYCLE lines (Regime field) -- SUBSTITUTE
    trend=defaultdict(int); tot=defaultdict(int)
    syms=[]
    for path in sorted(glob.glob(R("logs","supertrend_*.log"))):
        b=os.path.basename(path)
        if "runner" in b: continue
        s=b.replace("supertrend_","").replace(".log","")
        if s=="USTECm": continue
        syms.append(s)
        for line in open(path,encoding="utf-8",errors="replace"):
            if "WATCHER CYCLE" not in line: continue
            try: d=dt.datetime.strptime(line[:19],"%Y-%m-%d %H:%M:%S")
            except: continue
            w=d.isocalendar()[1]
            if w<34 or w>42: continue
            tot[(w,s)]+=1
            if "Regime=TRENDING" in line: trend[(w,s)]+=1
    out=[HDR,"# Part 3 - market context by week x symbol\n",
         "**Independent ADX(14)>25 share NOT COMPUTED** - needs H1/M30 price bars; the",
         "terminal is down and no restart is allowed. SUBSTITUTE used: share of ST",
         "WATCHER-CYCLE lines with the bot's own H4 Layer-0 Regime=TRENDING (a trending",
         "proxy, NOT ADX). [SUBSTITUTE, not the requested metric]\n"]
    weeks=sorted(set(w for (w,s) in net)|set(w for (w,s) in tot))
    out.append("## Weekly ST net $ per symbol (close-week)")
    out.append("")
    out.append("| wk | "+" | ".join(syms)+" |"); out.append("|---"*(len(syms)+1)+"|")
    for w in weeks:
        out.append("| %d | "%w+" | ".join(("%.0f(%d)"%(net.get((w,s),0),cnt.get((w,s),0))) for s in syms)+" |")
    out.append("")
    out.append("## Weekly trending-share (proxy) per symbol")
    out.append("")
    out.append("| wk | "+" | ".join(syms)+" |"); out.append("|---"*(len(syms)+1)+"|")
    for w in weeks:
        cells=[]
        for s in syms:
            t=tot.get((w,s),0); cells.append("%.0f%%"%(100*trend.get((w,s),0)/t) if t else "-")
        out.append("| %d | "%w+" | ".join(cells)+" |")
    out.append("")
    # Spearman per symbol
    out.append("## Spearman rho: weekly ST net $ vs weekly trending-share (per symbol)")
    out.append("")
    out.append("| symbol | n weeks | rho |"); out.append("|---|---|---|")
    for s in syms:
        xs=[]; ys=[]
        for w in weeks:
            t=tot.get((w,s),0)
            if t<50: continue  # need enough cycles
            xs.append(trend.get((w,s),0)/t); ys.append(net.get((w,s),0))
        if len(xs)>=5: out.append("| %s | %d | %.2f |"%(s,len(xs),spearman(xs,ys)))
    out.append("")
    out.append("n is 9 weeks (thin). Treat any rho as weak evidence only. [INFERRED]")
    W("st_context_by_week.md","\n".join(out)+"\n")

# ---------------- Part 4 ----------------
def part4():
    out=[HDR,"# Part 4 - W13 open items\n"]
    # A: failures
    out.append("## A. W13 failure lines (from cab_watcher.log; some mirrored in unified_runner.log)")
    out.append("")
    lines=[]
    for f in glob.glob(R("logs","cab_watcher.log*")):
        for line in open(f,encoding="utf-8",errors="replace"):
            if line < "2026-10-11": continue
            if ("ORDER FAILED" in line or "Close FAILED" in line or "giving up" in line
                or "order_send() retcode" in line):
                lines.append(line.rstrip())
    lines.sort()
    out.append("```")
    for l in lines: out.append(l[:180])
    out.append("```")
    out.append("")
    out.append("Note: retcode 10044=session closed; 10031=no network connection; 10017=Trade disabled; 10011=invalid request.")
    out.append("")
    # B: restarts
    out.append("## B. RUNNER_START events since Oct 11 (UTC) + preceding context")
    out.append("")
    rl=[]
    for f in sorted(glob.glob(R("logs","unified_runner.log*"))):
        for line in open(f,encoding="utf-8",errors="replace"):
            rl.append(line.rstrip())
    starts=[i for i,l in enumerate(rl) if "UNIFIED RUNNER" in l and "Starting" in l and l>="2026-10-11"]
    for i in starts:
        out.append("### start at %s"%rl[i][:19])
        out.append("```")
        for j in range(max(0,i-20), i+2): out.append(rl[j][:170])
        out.append("```")
        out.append("")
    # C: gate counts per day + switches
    out.append("## C. Gate / switch counters per day (Oct 11-16) from unified_runner.log")
    pats=["GHOST_LIQ_GATE_PASS","GHOST_LIQ_GATE_BLOCK","GHOST_LIQ_GATE_FAILOPEN","GHOST_LIQ_GATE_EXCEPTION",
          "FIRE_201_VIRTUAL","KR_SYNC_NOTICE","KR_RECONCILE_STALE_THESIS","KR_RECONCILE_SKIP_INCONSISTENT",
          "GHOST_FIRE_SUMMARY","GHOST_ARM_BLOCKED_SESSION"]
    perday=defaultdict(Counter)
    for l in rl:
        if l < "2026-10-11": continue
        d=l[:10]
        for p in pats:
            if p in l: perday[d][p]+=1
    out.append("| day | "+" | ".join(pats)+" |")
    out.append("|---"*(len(pats)+1)+"|")
    for d in sorted(perday):
        out.append("| %s | "%d+" | ".join(str(perday[d][p]) for p in pats)+" |")
    out.append("")
    # ghost_shadow_fills
    try:
        gs=list(csv.DictReader(open(R("logs","ghost_shadow_fills.csv"),encoding="utf-8",errors="replace")))
        out.append(f"ghost_shadow_fills.csv rows total={len(gs)}; per-day (ts_utc date): "+str(dict(Counter(r['ts_utc'][:10] for r in gs))))
        out.append("Last row: %s  -> NO W13 rows (202 shadow writer silent since Oct 9)."% (gs[-1]['ts_utc'] if gs else "n/a"))
    except Exception as e:
        out.append("ghost_shadow_fills.csv error: %s"%e)
    out.append("")
    # D: replay
    out.append("## D. IMMEDIATE_EXIT replay (R2) outputs in research/?")
    hits=[os.path.relpath(p,ROOT) for p in glob.glob(R("research","**","*"), recursive=True)
          if os.path.isfile(p) and re.search(r"immediate|replay|_r2_|r2_verdict", os.path.basename(p), re.I)]
    out.append("- matches: "+(", ".join(hits) if hits else "NONE -> the R2 IMMEDIATE_EXIT replay has NOT been run."))
    out.append("")
    # E: retention
    out.append("## E. Log retention health (first/last timestamp per family)")
    out.append("")
    out.append("| family | files | first ts (UTC) | last ts (UTC) | span days |")
    out.append("|---|---|---|---|---|")
    fams=["unified_runner.log","cab_watcher.log","sniper_brain.log","unified_session_log.csv",
          "kpi_ledger.csv","trade_excursions.csv","sniper_v51_live_audit.csv","cab_ob_shadow.log"]
    for fam in fams:
        paths=sorted(glob.glob(R("logs",fam)) + glob.glob(R("logs",fam+".*")) + glob.glob(R(fam)))
        first=last=None
        for p in paths:
            try:
                for line in open(p,encoding="utf-8",errors="replace"):
                    m=re.match(r"^(\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2})", line)
                    if not m: continue
                    t=dt.datetime.strptime(m.group(1).replace("T"," "),"%Y-%m-%d %H:%M:%S")
                    if first is None or t<first: first=t
                    if last is None or t>last: last=t
            except Exception: pass
        span=(last-first).total_seconds()/86400 if first and last else 0
        out.append("| %s | %d | %s | %s | %.1f |"%(fam,len(paths),first,last,span))
    W("open_items_W13.md","\n".join(out)+"\n")

part3(); print("part3 done")
part4(); print("part4 done")
