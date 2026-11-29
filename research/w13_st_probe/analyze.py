"""
analyze.py (research/w13_st_probe) -- READ-ONLY analysis of st_trades.csv.
Writes: st_exit_reasons.md, st_entry_quality.md, st_regime_test.md,
st_mfe_mae.md, st_counterfactual.md, st_context_by_week.md,
st_costs_sizing.md, open_items_W13.md.

Basis: MT5 HTML times = true UTC. Bot log wall-clock = UTC+3 -> -3h. st_trades.csv
already carries UTC. No bot/config/process change; no MT5 initialize.
"""
import sys, os, csv, glob, re, random, statistics
sys.stdout.reconfigure(encoding="utf-8")
import datetime as dt
from collections import defaultdict, Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
def R(*p): return os.path.join(ROOT, *p)
def W(name, text): open(os.path.join(HERE, name), "w", encoding="utf-8").write(text)

random.seed(20261017)
HDR = "Basis: times UTC. ST = MT5 comment 'SuperTrend Bot v2.2'. Window Aug 17 - Oct 16 2026.\n\n"

rows = list(csv.DictReader(open(os.path.join(HERE, "st_trades.csv"), encoding="utf-8")))
def F(x):
    try: return float(x)
    except: return None
for r in rows:
    r["net"] = F(r["net_pnl"]) or 0.0
    r["R"] = F(r["R_multiple"])
    r["hold"] = F(r["hold_h"]) or 0.0

def reason_class(r):
    rr = r["exit_reason"]
    if rr:
        if rr.startswith("DEAD|ST_LINE"): return "DEAD|ST_LINE_FLIPPED"
        if rr.startswith("DEAD|SI_COLLAPSED") or rr.startswith("DEAD|SI_"): return "DEAD|SI_COLLAPSED"
        if rr.startswith("DEAD|ER_CHURN"): return "DEAD|ER_CHURN"
        if rr.startswith("DEAD"): return "DEAD|other"
        if rr.startswith("DECAYING_TIMEOUT"): return "DECAYING_TIMEOUT"
        return rr.split("|")[0]
    # unmatched -> infer broker SL/TP from final SL/TP vs close
    e,s,c = F(r["entry_px"]),F(r["risk_sl"]),F(r["close_px"])
    fsl, ftp = F(r["sl"]), F(r["tp"])
    if None not in (c,fsl) and fsl:
        denom = abs(F(r["entry_px"]) - fsl) or 1
        if abs(c-fsl)/max(abs(F(r["entry_px"])-fsl),1e-9) < 0.25: return "broker SL [INFERRED]"
    if None not in (c,ftp) and ftp:
        if abs(c-ftp)/max(abs(ftp-F(r["entry_px"])),1e-9) < 0.25: return "broker TP [INFERRED]"
    return "unmatched [INFERRED other]"
for r in rows: r["rc"] = reason_class(r)

def tbl(counter, valkey="net"):
    pass

def mean(xs): return (sum(xs)/len(xs)) if xs else 0.0
def med(xs): return statistics.median(xs) if xs else 0.0
def wr(xs): return (100.0*sum(1 for x in xs if x>0)/len(xs)) if xs else 0.0

# ---------------- Q1 + Q2 + Q6 + Q7 -> st_exit_reasons.md ----------------
def q1():
    out = [HDR, "# Q1/Q2/Q6/Q7 - exit reasons, DEAD timing, direction, session\n"]
    def block(title, items):
        lines=[f"## {title}\n",
               "| key | n | net $ | avg $ | WR | med hold h |","|---|---|---|---|---|---|"]
        for k,g in items:
            nets=[x["net"] for x in g]
            lines.append("| %s | %d | %.2f | %.2f | %.0f%% | %.2f |"%(
                k,len(g),sum(nets),mean(nets),wr(nets),med([x["hold"] for x in g])))
        return lines+[""]
    # by era x reason
    for era in ("pre_Sep23","Sep23_Oct3","Oct4plus","ALL"):
        g=[r for r in rows if era=="ALL" or r["era"]==era]
        agg=defaultdict(list)
        for r in g: agg[r["rc"]].append(r)
        out += block("Q1 reason x era=%s"%era, sorted(agg.items(), key=lambda x:-len(x[1])))
    # by symbol
    agg=defaultdict(list)
    for r in rows: agg[r["symbol"]].append(r)
    out += block("Q1 reason x ALL (all symbols combined) per-symbol total", sorted(agg.items(), key=lambda x:-len(x[1])))
    # DEAD breakdown
    dead=[r for r in rows if r["rc"].startswith("DEAD")]
    sub=defaultdict(list)
    for r in dead: sub[r["rc"]].append(r)
    out += block("Q1 DEAD sub-type", sorted(sub.items(), key=lambda x:-len(x[1])))
    # Q2 DEAD bars after entry
    out.append("## Q2 DEAD exits - bars after entry\n")
    db=[int(r["dead_bars"]) for r in rows if r["rc"].startswith("DEAD") and r["dead_bars"]!=""]
    same=[x for x in db if x<=1]
    out.append(f"- DEAD exits with a Bars reading: {len(db)}")
    out.append(f"- bars-after-entry distribution: {sorted(Counter(db).items())}")
    out.append(f"- closed within 1 M30 bar of entry (Bars<=1): {len(same)} ({100*len(same)/max(len(db),1):.0f}%)")
    out.append(f"- overall trades with hold_h < 1h: {sum(1 for r in rows if r['hold']<1)} of {len(rows)}")
    out.append("")
    # Q6 direction by era
    out.append("## Q6 direction (executed) by era\n")
    out.append("| era | BUY n | BUY net | SELL n | SELL net |")
    out.append("|---|---|---|---|---|")
    for era in ("pre_Sep23","Sep23_Oct3","Oct4plus"):
        g=[r for r in rows if r["era"]==era]
        b=[x["net"] for x in g if x["side"]=="BUY"]; s=[x["net"] for x in g if x["side"]=="SELL"]
        out.append("| %s | %d | %.2f | %d | %.2f |"%(era,len(b),sum(b),len(s),sum(s)))
    out.append("")
    out.append("SELL *signals generated vs executed*: NOT AVAILABLE - the ST logs contain no")
    out.append("signal/flip/cur_trend lines (grep of all ST logs: 0 matches). The dead")
    out.append("sell-side branch (cur_trend == -1) therefore cannot be evidenced from logs.")
    out.append("")
    # Q7 session
    out.append("## Q7 session (get_session tag from ENTRY line) and UTC hour\n")
    sg=defaultdict(list)
    for r in rows:
        if r["entry_session"]: sg[r["entry_session"]].append(r)
    out.append("| session | n | net | avg | WR |"); out.append("|---|---|---|---|---|")
    for k,g in sorted(sg.items(), key=lambda x:-len(x[1])):
        nets=[x["net"] for x in g]
        out.append("| %s | %d | %.2f | %.2f | %.0f%% |"%(k,len(g),sum(nets),mean(nets),wr(nets)))
    out.append("")
    hg=defaultdict(list)
    for r in rows:
        h=int(r["open_utc"][11:13]); hg[h].append(r)
    out.append("| UTC hour | n | net | avg | WR |"); out.append("|---|---|---|---|---|")
    for k in sorted(hg):
        g=hg[k]; nets=[x["net"] for x in g]
        out.append("| %02d | %d | %.2f | %.2f | %.0f%% |"%(k,len(g),sum(nets),mean(nets),wr(nets)))
    W("st_exit_reasons.md", "\n".join(out)+"\n")

# ---------------- Q3 entry quality -> st_entry_quality.md ----------------
def quartile_report(name, pairs):
    # pairs: list of (value, net)
    pairs=[p for p in pairs if p[0] is not None]
    if len(pairs)<8: return [f"- {name}: insufficient n ({len(pairs)})"]
    pairs=sorted(pairs)
    n=len(pairs); q=n//4
    groups=[pairs[:q], pairs[q:2*q], pairs[2*q:3*q], pairs[3*q:]]
    lines=[f"### {name} (n={n})","","| quartile | range | n | WR | avg $ |","|---|---|---|---|---|"]
    for i,g in enumerate(groups):
        vals=[x[0] for x in g]; nets=[x[1] for x in g]
        lines.append("| Q%d | %.3f-%.3f | %d | %.0f%% | %.2f |"%(i+1,vals[0],vals[-1],len(g),wr(nets),mean(nets)))
    top=[x[1] for x in groups[3]]; bot=[x[1] for x in groups[0]]
    obs=mean(top)-mean(bot)
    diffs=[]
    pool=top+bot
    for _ in range(2000):
        random.shuffle(pool)
        a=pool[:len(top)]; b=pool[len(top):]
        diffs.append(mean(a)-mean(b))
    diffs.sort()
    lo=diffs[int(0.025*len(diffs))]; hi=diffs[int(0.975*len(diffs))]
    lines.append("")
    lines.append(f"- top(Q4) minus bottom(Q1) avg $ = **{obs:.2f}**, bootstrap 95% CI [{lo:.2f}, {hi:.2f}] (2000 resamples)")
    lines.append("")
    return lines

def q3():
    out=[HDR,"# Q3 - entry-quality separation (winners vs losers)\n",
         "Descriptive only. NO gate is claimed.\n"]
    wins=[r["net"] for r in rows if r["net"]>0]; los=[r["net"] for r in rows if r["net"]<=0]
    out.append(f"Overall: n={len(rows)} WR={100*len(wins)/len(rows):.0f}% avg ${mean([r['net'] for r in rows]):.2f}")
    out.append("")
    def val(key, cast=float):
        ps=[]
        for r in rows:
            v=r.get(key,"")
            if v=="": continue
            try: ps.append((cast(v), r["net"]))
            except: pass
        return ps
    out.append("## Winners vs losers (mean / median)\n")
    out.append("| field | winners mean | losers mean | winners med | losers med | n win/loss |")
    out.append("|---|---|---|---|---|---|")
    for key in ("entry_conviction","entry_vol_ratio","entry_cluster_consensus","eq_cluster_spread","eq_er_at_entry"):
        w=[]; l=[]
        for r in rows:
            v=r.get(key,"")
            if v=="": continue
            try: x=float(v)
            except: continue
            (w if r["net"]>0 else l).append(x)
        out.append("| %s | %.3f | %.3f | %.3f | %.3f | %d/%d |"%(key,mean(w),mean(l),med(w),med(l),len(w),len(l)))
    out.append("")
    out.append("## Quartile WR / avg $ (top-vs-bottom bootstrap)\n")
    out += quartile_report("entry_conviction", val("entry_conviction"))
    out += quartile_report("entry_vol_ratio", val("entry_vol_ratio"))
    out += quartile_report("entry_cluster_consensus", val("entry_cluster_consensus"))
    out += quartile_report("eq_cluster_spread", val("eq_cluster_spread"))
    out += quartile_report("eq_er_at_entry", val("eq_er_at_entry"))
    out.append("Caveat: eq_* fields exist only from Sep 14 (n=%d)."%sum(1 for r in rows if r["eq_cluster_spread"]!=""))
    W("st_entry_quality.md","\n".join(out)+"\n")

# ---------------- Q4/Q5 regimes -> st_regime_test.md ----------------
def regime_block(label, key, only_nonempty=True):
    agg=defaultdict(list)
    for r in rows:
        v=r.get(key,"")
        if only_nonempty and v=="": continue
        agg[v].append(r)
    lines=[f"## {label}","","| bucket | n | net $ | avg $ | WR | net ex-top3 |","|---|---|---|---|---|---|"]
    for k,g in sorted(agg.items(), key=lambda x:-len(x[1])):
        nets=[x["net"] for x in g]
        srt=sorted(nets, reverse=True)
        ex=sum(srt[3:]) if len(srt)>3 else sum(srt)
        lines.append("| %s | %d | %.2f | %.2f | %.0f%% | %.2f |"%(k,len(g),sum(nets),mean(nets),wr(nets),ex))
    return lines+[""]

def q4():
    out=[HDR,"# Q4/Q5 - regime test (three definitions side by side)\n",
         "**(c) INDEPENDENT recomputation NOT DONE**: the MT5 terminal is down and the",
         "task forbids restarting processes, so no H1/M30 bar pull was possible. ADX/KER",
         "buckets from price are therefore absent. This is the key gap.\n"]
    out += regime_block("(a) kpi_ledger regime_xauusd (M15 MPE label, forming-bar)", "xau_regime_at_entry")
    out += regime_block("(b) ST entry-log regime (H4 Layer-0 as ST saw it)", "entry_regime")
    out.append("## (c) independent ADX(14)/KER(20) from H1/M30 price")
    out.append("NOT COMPUTED - no price bars available (terminal down; no restart allowed).")
    out.append("")
    # agreement between a and b
    both=defaultdict(int)
    for r in rows:
        if r["entry_regime"] and r["xau_regime_at_entry"]:
            both[(r["entry_regime"], r["xau_regime_at_entry"])]+=1
    out.append("## Agreement (a) x (b) for XAUUSDm entries only is meaningful; all-symbol cross-tab:")
    out.append("")
    out.append("| ST log regime (b) | kpi XAU regime (a) | n |")
    out.append("|---|---|---|")
    for (b,a),n in sorted(both.items(), key=lambda x:-x[1])[:12]:
        out.append("| %s | %s | %d |"%(b,a,n))
    out.append("")
    out.append("The two definitions DISAGREE on a large share of entries (kpi is a forming-bar")
    out.append("M15 label; ST's is a closed H4 label) - see table. Treat (a) with caution.")
    out.append("")
    # Q5 per-symbol x regime(b)
    out.append("## Q5 per-symbol x regime (use (b) since (c) unavailable). n<10 flagged with *")
    out.append("")
    syms=Counter(r["symbol"] for r in rows)
    regs=sorted(set(r["entry_regime"] for r in rows if r["entry_regime"]))
    out.append("| symbol | "+" | ".join(regs)+" |")
    out.append("|---"*(len(regs)+1)+"|")
    for s in sorted(syms, key=lambda x:-syms[x]):
        cells=[]
        for reg in regs:
            g=[r for r in rows if r["symbol"]==s and r["entry_regime"]==reg]
            if not g: cells.append("-"); continue
            flag="*" if len(g)<10 else ""
            cells.append("%d/%.0f%s"%(len(g),sum(x["net"] for x in g),flag))
        out.append("| %s | %s |"%(s," | ".join(cells)))
    out.append("")
    out.append("Cell format: n/net $  (* = n<10). ST trades with no entry-log line (n=%d) excluded."%sum(1 for r in rows if not r["entry_regime"]))
    W("st_regime_test.md","\n".join(out)+"\n")

# ---------------- Q8 MFE/MAE -> st_mfe_mae.md ----------------
def q8():
    out=[HDR,"# Q8 - MFE/MAE per trade (from logs/trade_excursions.csv, points)\n"]
    ex=[r for r in rows if r["mfe_points"]!="" and r["R"] is not None]
    out.append(f"Trades with excursion data: {len(ex)} of {len(rows)} (trade_excursions.csv joins by ticket).")
    out.append("")
    # infer point size per symbol: |entry-close| / MAE_points for near -1R losers
    ps=defaultdict(list)
    for r in ex:
        m=F(r["mae_points"]); e=F(r["entry_px"]); c=F(r["close_px"])
        if m and m>0 and e and c and r["R"] is not None and abs(r["R"]+1)<0.2:
            ps[r["symbol"]].append(abs(e-c)/m)
    psym={s:med(v) for s,v in ps.items() if v}
    out.append("Inferred point size per symbol [INFERRED from |entry-close|/MAE_points on ~-1R losers]:")
    out.append("")
    out.append("| symbol | point_size | n |"); out.append("|---|---|---|")
    for s in sorted(psym): out.append("| %s | %.6f | %d |"%(s,psym[s],len(ps[s])))
    out.append("")
    rows2=[]
    for r in ex:
        s=r["symbol"]; p=psym.get(s); mf=F(r["mfe_points"]); ma=F(r["mae_points"]); risk=r["R"] and abs(F(r["entry_px"])-F(r["risk_sl"]))
        if not p or mf is None or ma is None or not risk: continue
        mfr=(mf*p)/risk; mar=(ma*p)/risk
        rows2.append((r, mfr, mar))
    out.append(f"MFE_R/MAE_R computed for {len(rows2)} trades (approximate [INFERRED]).")
    out.append("")
    def stats(sel,label):
        if not sel: return f"- {label}: none"
        mfr=[x[1] for x in sel]; mar=[x[2] for x in sel]; fin=[x[0]["R"] for x in sel]
        gave=[mfr[i]-fin[i] for i in range(len(sel))]
        return ("- %s n=%d: MFE_R mean %.2f med %.2f | MAE_R mean %.2f med %.2f | gave-back mean %.2f"%(
            label,len(sel),mean(mfr),med(mfr),mean(mar),med(mar),mean(gave)))
    win=[x for x in rows2 if x[0]["net"]>0]; los=[x for x in rows2 if x[0]["net"]<=0]
    out.append("## Split")
    out.append(stats(win,"winners")); out.append(stats(los,"losers"))
    out.append("")
    ever05=[x for x in los if x[1]>=0.5]; ever10=[x for x in los if x[1]>=1.0]
    out.append(f"- losers that were ever >= +0.5R (MFE_R): {len(ever05)} of {len(los)} ({100*len(ever05)/max(len(los),1):.0f}%)")
    out.append(f"- losers that were ever >= +1.0R: {len(ever10)} of {len(los)} ({100*len(ever10)/max(len(los),1):.0f}%)")
    W("st_mfe_mae.md","\n".join(out)+"\n")

# ---------------- Q9 counterfactual -> st_counterfactual.md ----------------
def q9():
    out=[HDR,"# Q9 - counterfactual exits (SIMULATION)\n",
         "**NOT RUN.** Replaying fixed-hold / SL-TP-only / line-flip exits requires M1",
         "bars between open and close. The MT5 terminal is down and the task forbids",
         "restarting processes, so no bar pull was possible. No fidelity figure can be",
         "produced. This question is UNANSWERED.\n"]
    W("st_counterfactual.md","\n".join(out)+"\n")

# ---------------- Q10/Q11/Q12 -> st_costs_sizing.md ----------------
def q10_11_12():
    out=[HDR,"# Q10/Q11/Q12 - costs, overlap, sizing\n"]
    out.append("## Q10 costs (commission+swap) by symbol")
    out.append("")
    out.append("| symbol | n | gross $ (Profit col) | costs $ (comm+swap) | net $ | costs % of |gross| |")
    out.append("|---|---|---|---|---|---|")
    agg=defaultdict(lambda:[0,0.0,0.0,0.0])
    for r in rows:
        p=F(r["entry_px"]); 
        prof=F(r["net_pnl"])
        # net_pnl in csv = profit+comm+swap already; recover profit col
        pr = None
        a=agg[r["symbol"]]; a[0]+=1
    # recompute gross from raw: profit col not carried separately; use net + undo costs
    # We stored commission & swap columns.
    agg=defaultdict(lambda:[0,0.0,0.0,0.0])
    for r in rows:
        cm=F(r["commission"]) or 0.0; sw=F(r["swap"]) or 0.0
        net=r["net"]; gross=net-cm-sw
        a=agg[r["symbol"]]; a[0]+=1; a[1]+=gross; a[2]+=cm+sw; a[3]+=net
    for s in sorted(agg, key=lambda x:-agg[x][3]):
        a=agg[s]
        pct=(100*a[2]/abs(a[1])) if a[1] else 0
        out.append("| %s | %d | %.2f | %.2f | %.2f | %.1f%% |"%(s,a[0],a[1],a[2],a[3],pct))
    tot_g=sum(a[1] for a in agg.values()); tot_c=sum(a[2] for a in agg.values()); tot_n=sum(a[3] for a in agg.values())
    out.append("| **ALL** | %d | %.2f | %.2f | %.2f | %.1f%% |"%(len(rows),tot_g,tot_c,tot_n,100*tot_c/abs(tot_g) if tot_g else 0))
    out.append("")
    out.append("Spread NOT quantified (no tick data). Costs here = commission+swap only.")
    out.append("")
    out.append("## Q11 overlap / same-window clusters (30-min buckets, same USD-factor direction)")
    buckets=defaultdict(list)
    for r in rows:
        t=dt.datetime.strptime(r["open_utc"][:16],"%Y-%m-%d %H:%M")
        t=t.replace(minute=(t.minute//30)*30)
        buckets[t].append(r)
    clusters=[v for v in buckets.values() if len(v)>=2]
    same=[v for v in clusters if len(set(x["side"] for x in v))==1]
    out.append(f"- 30-min buckets with >=2 ST opens: {len(clusters)} (of {len(buckets)} buckets)")
    out.append(f"- ...of those, single-direction (likely same-correlation) clusters: {len(same)}")
    bucket_pnl=[sum(x["net"] for x in v) for v in buckets.values() if len(v)>=2]
    single_pnl=[sum(x["net"] for x in v) for v in buckets.values() if len(v)==1]
    out.append(f"- mean cluster (n>=2) P&L = ${mean(bucket_pnl):.2f} (total ${sum(bucket_pnl):.2f}); single-trade buckets mean ${mean(single_pnl):.2f}")
    out.append("")
    out.append("## Q12 sizing sanity")
    out.append("")
    out.append("Contract size / tick value are NOT in config.json (checked); with the terminal")
    out.append("down, $ risk cannot be computed. Proxy only: volume x SL-distance (price units).")
    out.append("")
    vg=defaultdict(list)
    for r in rows:
        v=F(r["volume"]); d=abs(F(r["entry_px"])-F(r["risk_sl"])) if r["risk_sl"] else None
        if v and d: vg[r["symbol"]].append(v*d)
    out.append("| symbol | n | min vol | vol=0.01 share | median vol x SLdist (price) |")
    out.append("|---|---|---|---|---|")
    for s in sorted(vg):
        n=len(vg[s]); 
        vols=[F(r["volume"]) for r in rows if r["symbol"]==s and r["volume"]]
        mn=min(vols) if vols else 0
        share=100*sum(1 for x in vols if x==0.01)/max(len(vols),1)
        out.append("| %s | %d | %.2f | %.0f%% | %.5f |"%(s,n,mn,share,med(vg[s])))
    W("st_costs_sizing.md","\n".join(out)+"\n")

for fn in (q1,q3,q4,q8,q9,q10_11_12):
    fn(); print("done", fn.__name__)
print("analysis files written")
