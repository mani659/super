"""Read-only pre-W17 audit v2. Places no orders, changes nothing.

v2 fixes three bugs in the first pass, each of which produced a false reading:
  * it connected to accounts.demo.mt5_path -- a DIFFERENT terminal install
    (MetaTrader 5 EXNESS, account 474167713) than the runner's (Copy (3), 474228887)
  * cab_risk_percent lives inside symbols.<SYM>.cab_entry, not at symbol level
  * risk_guard is a TOP-LEVEL config key, not under global_settings
"""
import json, os, sys, glob, csv, re, statistics
import datetime as dt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
FAIL, WARN, OK = [], [], []
def ok(m): OK.append(m)
def warn(m): WARN.append(m)
def bad(m): FAIL.append(m)

EXPECT_LOGIN = 474228887
bat = open("run_v2_shadow.bat", "rb").read()
txt = bat.decode("utf-8", "replace")
m = re.search(r'--mt5-path\s+"([^"]+)"', txt)
RUNNER_TERM = m.group(1) if m else None

cfg = json.load(open("config/v2_config.json", encoding="utf-8"))
gs = cfg["global_settings"]
syms = cfg["symbols"]

print("=" * 74); print("A. LAUNCHER"); print("=" * 74)
nonascii = sum(1 for x in bat if x > 127)
crlf = bat.count(b"\r\n"); bare = bat.count(b"\n") - crlf
print(f"  non-ASCII bytes : {nonascii}   CRLF={crlf}  bareLF={bare}")
print(f"  runner terminal : {RUNNER_TERM}")
(ok if nonascii == 0 else bad)("bat is pure ASCII (cmd-safe under chcp 65001)")
(ok if bare == 0 else warn)("bat line endings all CRLF")
for needle, label in [('V2_PY=%~dp0venv\\Scripts\\python.exe', "venv interpreter pinned"),
                      ("v2_unified_runner", "runner launched by bat"),
                      ("name='python.exe'", "single-instance guard present")]:
    (ok if needle.lower() in txt.lower() else bad)(label)
(ok if "pythonw" not in txt.lower() else bad)("no detached pythonw helper in bat")
(ok if "start /b" not in txt.lower() else bad)("no detached `start /B` in bat")

print(); print("=" * 74); print("B. CONFIG"); print("=" * 74)
cap = gs.get("cab_max_lot_demo_cap")
cab = sorted(s for s, v in syms.items() if "cab_entry" in v)
risk = {s: syms[s]["cab_entry"].get("cab_risk_percent") for s in cab}
print(f"  cab_max_lot_demo_cap : {cap}")
print(f"  CAB symbols ({len(cab)})      : {', '.join(cab)}")
print(f"  cab_risk_percent     : {sorted(set(risk.values()))}")
print(f"  risk_guard.mode      : {cfg['risk_guard'].get('mode')}")
(ok if cap == 0.05 else bad)(f"lot cap {cap} (expect 0.05)")
(ok if len(cab) == 9 else bad)(f"CAB symbol count {len(cab)} (expect 9)")
(ok if set(risk.values()) == {0.5} else bad)(f"all CAB risk_percent 0.5 (got {sorted(set(risk.values()))})")
(ok if "cab_entry" not in syms.get("BTCUSDm", {}) else bad)("BTCUSDm has no cab_entry (D6)")
sw = cfg["switches"]; gg = sw.get("ghost_grid", {})
(ok if sw.get("supertrend_enabled") is False else bad)("supertrend off")
(ok if sw.get("cab_enabled") is True else bad)("cab on")
(ok if all(gg.get(k) is False for k in ("201", "202", "204")) else bad)("ghost 201/202/204 off")
(ok if cfg["risk_guard"].get("mode") == "log" else warn)("risk_guard log mode (deliberate)")

print(); print("=" * 74); print("C. LIVE BOOK (read-only, runner's terminal)"); print("=" * 74)
try:
    import MetaTrader5 as mt5
    if not mt5.initialize(path=RUNNER_TERM):
        bad(f"mt5.initialize({RUNNER_TERM}) failed: {mt5.last_error()}")
    else:
        ai = mt5.account_info()
        if not ai:
            bad("account_info() None")
        else:
            print(f"  account / server : {ai.login} / {ai.server}")
            print(f"  balance / equity : {ai.balance:.2f} / {ai.equity:.2f}")
            print(f"  margin free/level: {ai.margin_free:.2f} / {ai.margin_level:.1f}%")
            (ok if ai.login == EXPECT_LOGIN else bad)(f"login {ai.login} (expect {EXPECT_LOGIN})")
        pos = mt5.positions_get() or []
        print(f"  open positions   : {len(pos)}")
        tm = {}
        total = 0.0; no_sl = []
        for p in pos:
            tm[p.magic] = tm.get(p.magic, 0) + 1
            info = mt5.symbol_info(p.symbol)
            r = None
            if info and info.trade_tick_size and p.sl:
                r = abs(p.price_open - p.sl) / info.trade_tick_size * info.trade_tick_value * p.volume
                total += r
            if not p.sl: no_sl.append(p.ticket)
            print(f"    {p.symbol:<10} magic={p.magic:<7} vol={p.volume:<6} "
                  f"float={p.profit:>8.2f} risk={'n/a' if r is None else f'{r:8.2f}'}")
        print(f"  by magic         : {tm}")
        if ai:
            pct = total / ai.equity * 100
            print(f"  TOTAL SL risk    : {total:.2f} USD = {pct:.2f}% of equity")
            (ok if pct < 3.0 else bad)(f"aggregate risk {pct:.2f}% of equity")
        (ok if not no_sl else bad)(f"no-SL positions: {no_sl or 'none'}")
        (ok if set(tm) <= {999555, 201, 202, 204} else warn)(f"magics present: {set(tm)}")
        mt5.shutdown()
except Exception as e:
    bad(f"MT5 error: {e!r}")

print(); print("=" * 74); print("D. LEDGER / MEASUREMENT"); print("=" * 74)
rows = []
with open("v2_exit_ledger.csv", newline="", encoding="utf-8", errors="replace") as fh:
    rows = list(csv.DictReader(fh))
print(f"  rows             : {len(rows)}")
cl = sorted(r["CloseTime"] for r in rows if r.get("CloseTime"))
print(f"  first/last close : {cl[0]} / {cl[-1]}")
def usd(r):
    try: return float(r.get("Realized_USD") or 0)
    except: return 0.0
def rk(r):
    try: return float(r.get("EntryRiskMoney") or 0)
    except: return 0.0
from collections import Counter, defaultdict
eng = defaultdict(lambda: [0, 0.0])
for r in rows:
    k = r.get("BotSystem") or "?"
    eng[k][0] += 1; eng[k][1] += usd(r)
print(f"  by engine        : " + " | ".join(f"{k} n={v[0]} net={v[1]:+.2f}" for k, v in sorted(eng.items())))
net = sum(usd(r) for r in rows)
print(f"  all-time net     : {net:+.2f}")
risks = [rk(r) for r in rows if rk(r) > 0]
if risks:
    print(f"  EntryRiskMoney   : n={len(risks)} min={min(risks):.2f} median={statistics.median(risks):.2f} max={max(risks):.2f}")
    print(f"  spread ratio     : {max(risks)/max(min(risks),0.01):.0f}x between smallest and largest trade")
    (warn if max(risks)/max(min(risks), 0.01) > 10 else ok)("per-trade risk spread across the sample")
last_week = [r for r in rows if r.get("CloseTime", "") >= "2026-11-02"]
print(f"  this week closes : n={len(last_week)} net={sum(usd(r) for r in last_week):+.2f}")
(ok if rows else bad)("ledger parseable")

print(); print("=" * 74); print("E. NP-1 SHADOW"); print("=" * 74)
try:
    st = json.load(open("logs/np1_state.json", encoding="utf-8"))
    with open("logs/np1_shadow.csv", newline="", encoding="utf-8") as fh:
        nrows = list(csv.DictReader(fh))
    valid = [r for r in nrows if str(r.get("valid", "")).strip() in ("1", "True", "true")]
    print(f"  start / last run : {st.get('start_utc')} / {st.get('last_run_utc')}")
    print(f"  rows (valid)     : {len(nrows)} ({len(valid)})   legs={len(st.get('legs', {}))}")
    today = dt.datetime.utcnow().strftime("%Y-%m-%d")
    (ok if str(st.get("last_run_utc", ""))[:10] == today else warn)("row written today")
    print(f"  need {max(0, 20 - len(valid))} more valid days (gate 2026-11-29)")
except Exception as e:
    bad(f"NP-1 error: {e!r}")

print(); print("=" * 74); print("F. CODE COMPILES"); print("=" * 74)
files = ["v2_unified_runner.py"] + glob.glob("v2/**/*.py", recursive=True) + \
        ["np1/np1_daily.py", "np1/np1_shadow.py"]
errs = []
for f in files:
    try:
        compile(open(f, encoding="utf-8").read(), f, "exec")
    except Exception as e:
        errs.append((f, str(e)[:80]))
print(f"  compiled         : {len(files)} files")
(ok if not errs else bad)(f"compile errors: {errs or 'none'}")

print(); print("=" * 74); print("G. HYGIENE"); print("=" * 74)
import subprocess
def run(c):
    try: return subprocess.run(c, shell=True, capture_output=True, text=True, timeout=25).stdout.strip()
    except Exception as e: return f"ERR {e}"
(ok if run("git check-ignore config/v2_config.json") else bad)("config/v2_config.json gitignored")
(ok if os.path.isfile("docs/OWNER_CONTEXT.md") else bad)("OWNER_CONTEXT.md exists")
(ok if os.path.isfile("docs/V2_W17_PLAN.md") else bad)("V2_W17_PLAN.md exists")
print("  changed tracked  :")
print("   " + (run("git status --porcelain -- run_v2_shadow.bat v2_unified_runner.py np1/np1_daily.py").replace("\n", "\n   ") or "(none)"))

print(); print("=" * 74); print("SUMMARY"); print("=" * 74)
for x in FAIL: print("  FAIL  " + x)
for x in WARN: print("  WARN  " + x)
for x in OK:   print("  ok    " + x)
print(f"\n  {len(FAIL)} fail, {len(WARN)} warn, {len(OK)} ok")
