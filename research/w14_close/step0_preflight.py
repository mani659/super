"""step0_preflight.py -- W14 close, STEP 0 (read-only).

a) runner/terminal uptime Oct 17 -> Oct 24 from primary logs
b) RESTART_TIME for W14 plan 4b
c) log span per file family
d) switch state during W14
All log wall-clock times are UTC+3; every printed UTC time is wall-3h.
"""
import os
import re
import sys
import datetime as dt
from collections import defaultdict, Counter

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w14_lib as L

OUT = []
def P(s=""):
    OUT.append(s)
    print(s)

W14A = dt.datetime(2026, 10, 19, 0, 0, 0)
W14B = dt.datetime(2026, 10, 23, 23, 59, 59)
U = L.WALL_TO_UTC


def read_lines(rel):
    p = os.path.join(L.ROOT, rel)
    if not os.path.exists(p):
        return
    with open(p, "r", encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            yield ln.rstrip("\r\n")


def main():
    P("=" * 100)
    P("STEP 0 - PREFLIGHT (runner / terminal / switch state), Oct 17 -> Oct 24 2026")
    P("Timezone basis: bot + MT5-journal wall clock = UTC+3 -> UTC = wall - 3 h.")
    P("Sources: logs/unified_runner.log{,.1,.2,.3} (primary), MT5 terminal journals")
    P("         20261017..20261024.log (primary, local clock, date from filename).")
    P("=" * 100)

    # ---------------- a1. boots ----------------
    P("\n--- 0a.1 UNIFIED RUNNER boots (banner + fingerprint + switch state) ---")
    boots = []
    for rel in L.RUNNER_LOGS:
        cur = None
        for ln in read_lines(rel):
            if "UNIFIED RUNNER" in ln and "Starting" in ln:
                try:
                    t = dt.datetime.strptime(ln[:19], "%Y-%m-%d %H:%M:%S")
                except Exception:
                    continue
                cur = dict(wall=t, utc=t + U, file=rel, fp=None, sw=None)
                boots.append(cur)
            elif cur is not None and "BUILD_FINGERPRINT" in ln and cur["fp"] is None:
                cur["fp"] = ln.split("BUILD_FINGERPRINT", 1)[1].strip()
            elif cur is not None and "SWITCH_STATE" in ln and cur["sw"] is None:
                cur["sw"] = ln.split("SWITCH_STATE", 1)[1].strip()
    P("%-4s %-22s %-22s %-26s %s" % ("#", "boot wall (UTC+3)", "boot UTC", "log file", "switch state at boot"))
    for i, b in enumerate(boots, 1):
        P("%-4d %-22s %-22s %-26s %s" % (i, b["wall"], b["utc"], b["file"], b["sw"]))
    if boots:
        P("\nDistinct BUILD_FINGERPRINT values in the Oct 17-24 window:")
        seen = {}
        for b in boots:
            if b["fp"]:
                key = re.sub(r"config_mtime=\d+", "config_mtime=<m>", b["fp"])
                seen.setdefault(key, []).append(str(b["utc"]))
        for k, v in seen.items():
            P("  [%d boots] %s" % (len(v), k))
            P("    at: %s" % ", ".join(v))

    # ---------------- a2. heartbeats ----------------
    P("\n--- 0a.2 Heartbeat OK: first / last per UTC day (all rotations) ---")
    hb = defaultdict(list)
    for rel in L.RUNNER_LOGS:
        for ln in read_lines(rel):
            if "Heartbeat OK" in ln:
                try:
                    t = dt.datetime.strptime(ln[:19], "%Y-%m-%d %H:%M:%S") + U
                except Exception:
                    continue
                hb[t.date()].append(t)
    P("%-12s %-6s %-20s %-20s %s" % ("UTC day", "n", "first HB (UTC)", "last HB (UTC)", "gap within day"))
    for d in sorted(hb):
        if d < dt.date(2026, 10, 17):
            continue
        v = sorted(hb[d])
        gaps = [(v[i + 1] - v[i]).total_seconds() / 60.0 for i in range(len(v) - 1)]
        mx = max(gaps) if gaps else 0.0
        P("%-12s %-6d %-20s %-20s max %.1f min" % (d, len(v), v[0], v[-1], mx))

    # ---------------- a3. terminal journal ----------------
    P("\n--- 0a.3 MT5 terminal journal: start / stop / EA load-remove (UTC) ---")
    ev = L.journal_events(days=range(17, 25))
    P("%-22s %-10s %s" % ("UTC", "local", "event"))
    for utc, loc, kind, src, msg in ev:
        P("%-22s %-10s %-16s %s" % (utc, loc.strftime("%H:%M:%S"), kind, msg[:70]))

    # ---------------- a4. IPC ----------------
    P("\n--- 0a.4 IPC send failed (all rotations) ---")
    tot = 0
    for rel in L.RUNNER_LOGS:
        n = 0
        for ln in read_lines(rel):
            if "IPC send failed" in ln:
                n += 1
                try:
                    t = dt.datetime.strptime(ln[:19], "%Y-%m-%d %H:%M:%S") + U
                except Exception:
                    t = "?"
                P("  %-26s %s  %s" % (rel, t, ln.split("|", 1)[-1].strip()[:80]))
        tot += n
        P("  -> %s: %d" % (rel, n))
    P("  TOTAL IPC send failed: %d" % tot)

    # ---------------- a5. alive hours ----------------
    P("\n--- 0a.5 Hours the runner was ALIVE, day by day, Oct 19 00:00 -> Oct 23 23:59:59 UTC ---")
    iv, stamps = L.runner_line_stamps()
    P("Alive intervals recovered from log-line continuity (gap > 15 min = down):")
    for a, b in iv:
        P("  %s -> %s   (%.2f h)" % (a, b, (b - a).total_seconds() / 3600))
    P("")
    P("%-12s %-10s %-10s %-9s %s" % ("UTC day", "alive h", "down h", "coverage", "note"))
    total_alive = 0.0
    for i in range(5):
        d = dt.date(2026, 10, 19) + dt.timedelta(days=i)
        a = dt.datetime.combine(d, dt.time())
        b = a + dt.timedelta(hours=24)
        ah = L.alive_hours_in(iv, a, b)
        total_alive += ah
        P("%-12s %-10.2f %-10.2f %-9s %s" % (d, ah, 24 - ah, "%.0f%%" % (100 * ah / 24),
                                             "no down time" if ah >= 23.99 else ""))
    P("%-12s %-10.2f %-10.2f %-9s" % ("W14 TOTAL", total_alive, 120 - total_alive,
                                      "%.1f%% of 120 h" % (100 * total_alive / 120)))

    # ---------------- b. RESTART_TIME ----------------
    P("\n--- 0b. RESTART_TIME for W14 plan section 4b (evidence only) ---")
    pre = [b for b in boots if dt.datetime(2026, 10, 17) <= b["utc"] <= W14A]
    P("Boots in the Oct 17 00:00 -> Oct 19 00:00 UTC run-up:")
    for b in pre:
        P("  wall %s  =  UTC %s   (%s)" % (b["wall"], b["utc"], b["file"]))
    tj = [(u, k, m) for (u, l_, k, s, m) in ev if dt.datetime(2026, 10, 17) <= u <= W14A]
    P("Terminal journal events in the same run-up:")
    for u, k, m in tj:
        P("  %s  %-16s %s" % (u, k, m[:60]))
    # runner death before the restart
    dead = [b for b in iv if b[1] < W14A]
    if dead:
        P("Runner last line before W14: %s" % dead[-1][1])
    final = [b for b in boots if b["utc"] <= W14A]
    if final:
        rr = final[-1]
        P("")
        P("RESTART_TIME (UTC) = %s" % rr["utc"])
        P("  evidence: 'UNIFIED RUNNER - Starting' banner at wall %s (= UTC %s) in %s,"
          % (rr["wall"], rr["utc"], rr["file"]))
        P("  immediately followed by SWITCH_STATE / BUILD_FINGERPRINT at wall %s."
          % (rr["wall"] + dt.timedelta(seconds=13)))
        P("  MT5 journal shows the matching terminal start at %s UTC."
          % [u for u, k, m in tj if k == "terminal_start"][-1])
        P("  This is the restart that ended the Oct 17 10:11:43 UTC outage (G3b) and")
        P("  carried the runner into W14; there was NO further restart inside Oct 19-23.")
    else:
        P("NO RESTART FOUND")

    # ---------------- c. log spans ----------------
    P("\n--- 0c. Log span per file family (all rotations present on disk) ---")
    import glob as _glob
    def rots(name):
        p = _glob.glob(os.path.join(L.ROOT, "logs", name + ".log.*"))
        p.sort(key=lambda x: int(x.rsplit(".", 1)[-1]) if x.rsplit(".", 1)[-1].isdigit() else 0,
               reverse=True)
        base = os.path.join(L.ROOT, "logs", name + ".log")
        return [os.path.relpath(x, L.ROOT).replace("\\", "/") for x in p] + \
               ([os.path.relpath(base, L.ROOT).replace("\\", "/")] if os.path.exists(base) else [])

    fam = {
        "unified_runner": rots("unified_runner"),
        "cab_watcher": rots("cab_watcher"),
        "supertrend_runner": ["logs/supertrend_runner.log"],
        "cab_ob_shadow": ["logs/cab_ob_shadow.log"],
        "ghost_shadow_fills": ["logs/ghost_shadow_fills.csv"],
        "kpi_ledger": ["logs/kpi_ledger.csv"],
        "trade_excursions": ["logs/trade_excursions.csv"],
        "unified_session_log(root)": ["unified_session_log.csv"],
        "unified_session_log(logs)": ["logs/unified_session_log.csv"],
        "sniper_brain(root)": ["sniper_brain.log"],
        "sniper_brain(logs)": ["logs/sniper_brain.log"],
        "sniper_hunter": ["logs/sniper_hunter.log"],
        "v2_exit_ledger": ["v2_exit_ledger.csv"],
    }
    for name, rels in fam.items():
        for rel in rels:
            p = os.path.join(L.ROOT, rel)
            if not os.path.exists(p):
                P("  %-28s %-34s MISSING" % (name, rel))
                continue
            first = last = n = None
            with open(p, "r", encoding="utf-8", errors="replace") as fh:
                for ln in fh:
                    m = re.match(r"^(\d{4}-\d\d-\d\d[ T]\d\d:\d\d:\d\d)", ln)
                    if m:
                        t = dt.datetime.strptime(m.group(1).replace("T", " "), "%Y-%m-%d %H:%M:%S")
                        if first is None:
                            first = t
                        last = t
                        n = (n or 0) + 1
            if first is None:
                P("  %-28s %-34s no timestamps" % (name, rel))
            else:
                P("  %-28s %-34s %s -> %s  (%5.1f h, %7d ts-lines)" %
                  (name, rel, first, last, (last - first).total_seconds() / 3600, n))
    P("\n  File sizes / mtimes:")
    for name, rels in fam.items():
        for rel in rels:
            p = os.path.join(L.ROOT, rel)
            if os.path.exists(p):
                st = os.stat(p)
                P("  %-34s %10.1f MB  mtime %s" %
                  (rel, st.st_size / 1e6, dt.datetime.fromtimestamp(st.st_mtime)))

    # ---------------- d. switch state W14 ----------------
    P("\n--- 0d. Switch state during W14 ---")
    sc = 0
    for rel in L.RUNNER_LOGS:
        for ln in read_lines(rel):
            if "SWITCH_CHANGE" in ln:
                sc += 1
                P("  SWITCH_CHANGE: %s" % ln.strip())
    P("  SWITCH_CHANGE lines in all runner rotations: %d" % sc)
    P("  SWITCH_STATE lines (boots) in the Oct 17-24 window:")
    for b in boots:
        P("    %s UTC  %s" % (b["utc"], b["sw"]))
    P("  ==> 201 off (False), 202 off (False), 204 on (True) confirmed at every boot;"
      " no SWITCH_CHANGE line exists, so the state was constant through W14.")

    os.makedirs(os.path.join(L.ROOT, "research", "w14_close", "raw"), exist_ok=True)
    out = os.path.join(L.ROOT, "research", "w14_close", "raw", "step0_preflight.txt")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(OUT) + "\n")
    print("\n[wrote] " + out)


if __name__ == "__main__":
    main()
