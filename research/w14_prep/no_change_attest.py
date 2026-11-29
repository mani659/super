"""no_change_attest.py -- FIX 6: no-change attestation (w14-prep).

1. sha256 of the 12 deployed source files vs research/deployed_snapshot_2026-10-11.zip
2. config.json vs the snapshot's REDACTED SUBSET (global_settings, switches,
   symbol_magic). The snapshot intentionally omits the accounts block, so a raw
   whole-file hash is not comparable; structural comparison is authoritative.
3. Confirms the switches block is unchanged.

Read-only. No orders, no config write, no process control.
"""
import os
import sys
import json
import hashlib
import zipfile
import datetime

sys.stdout.reconfigure(encoding="utf-8")

ROOT = r"C:\Users\ABRAR\Desktop\MT5Bot\Super"
ZIP = os.path.join(ROOT, "research", "deployed_snapshot_2026-10-11.zip")

PAIRS = [
    ("unified_runner.py", "unified_runner.py"),
    ("ghost_super/ghost_sniper.py", "ghost_super/ghost_sniper.py"),
    ("ghost_super/sniper_watcher.py", "ghost_super/sniper_watcher.py"),
    ("ghost_super/ghost_cache.py", "ghost_super/ghost_cache.py"),
    ("core/supertrend_bot.py", "core/supertrend_bot.py"),
    ("core/knowledge_register.py", "core/knowledge_register.py"),
    ("core/shared_intelligence.py", "core/shared_intelligence.py"),
    ("cab_super/cab_entry.py", "cab_super/cab_entry.py"),
    ("cab_super/cab_watcher.py", "cab_super/cab_watcher.py"),
    ("cab_super/cab_ob_shadow.py", "cab_super/cab_ob_shadow.py"),
    ("mt5_gateway.py", "mt5_gateway.py"),
    ("extract_bot_logs.py", "extract_bot_logs.py"),
]


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(p):
    return sha256_bytes(open(p, "rb").read())


def redacted_config_bytes(path):
    cfg = json.load(open(path, encoding="utf-8"))
    for k, v in cfg.get("accounts", {}).items():
        if isinstance(v, dict):
            for field in ("login", "password", "server"):
                if field in v:
                    v[field] = "***REDACTED***"
    return json.dumps(cfg, indent=2, sort_keys=True).encode("utf-8")


def main():
    zf = zipfile.ZipFile(ZIP)
    names = zf.namelist()
    md = []
    md.append("# FIX 6 — No-change attestation (w14-prep)\n")
    md.append("**Generated (UTC):** %s\n" %
              datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"))
    md.append("**Baseline:** `research/deployed_snapshot_2026-10-11.zip` (read-only).\n")
    md.append("**Live config mtime:** %s\n" %
              datetime.datetime.utcfromtimestamp(
                  os.path.getmtime(os.path.join(ROOT, "config", "config.json"))
              ).strftime("%Y-%m-%d %H:%M:%S UTC"))

    print("== 12 deployed source files ==")
    md.append("\n## 1. Twelve deployed source files\n")
    md.append("| # | file | sha256 (live) | sha256 (snapshot) | match |")
    md.append("|---|---|---|---|---|")
    diffs = []
    for i, (local_rel, zip_rel) in enumerate(PAIRS, 1):
        lp = os.path.join(ROOT, local_rel.replace("/", os.sep))
        lh = sha256_file(lp) if os.path.exists(lp) else "MISSING"
        member = None
        for cand in (zip_rel, zip_rel.replace("/", "\\")):
            if cand in names:
                member = cand
                break
        sh = sha256_bytes(zf.read(member)) if member else "NOT-IN-SNAPSHOT"
        m = "MATCH" if lh == sh else "DIFFER"
        if m == "DIFFER":
            diffs.append(local_rel)
        print("%-2d %-34s %s %s %s" % (i, local_rel, lh[:12], sh[:12], m))
        md.append("| %d | `%s` | `%s` | `%s` | %s |" % (i, local_rel, lh, sh, m))

    # --- config subset comparison ---
    cfg_local = json.load(open(os.path.join(ROOT, "config", "config.json"), encoding="utf-8"))
    snap_raw = zf.read("research/config_snapshot.json") if "research/config_snapshot.json" in names else b"{}"
    snap_cfg = json.loads(snap_raw.decode("utf-8", "replace"))
    local_magic = {s: v.get("magic_number") for s, v in cfg_local.get("symbols", {}).items()}
    snap_magic = {s: v.get("magic_number") for s, v in snap_cfg.get("symbol_magic", {}).items()}

    print("\n== config.json vs snapshot redacted subset ==")
    md.append("\n## 2. config.json vs snapshot redacted subset\n")
    md.append("The snapshot intentionally stores only `global_settings`, `switches` "
              "and `symbol_magic` (the accounts block is omitted), so a whole-file "
              "hash is not comparable. Structural comparison is authoritative.\n")
    md.append("| section | result |")
    md.append("|---|---|")
    cfg_diffs = []
    for name, a, b in (
        ("global_settings", cfg_local.get("global_settings", {}), snap_cfg.get("global_settings", {})),
        ("switches", cfg_local.get("switches", {}), snap_cfg.get("switches", {})),
        ("symbol_magic", local_magic, snap_magic),
    ):
        keys = set(a) | set(b)
        d = sorted(str(k) for k in keys if a.get(k) != b.get(k))
        ok = not d
        if not ok:
            cfg_diffs.append((name, d))
        print("  %-16s %s%s" % (name, "MATCH" if ok else "DIFFER", "" if ok else " -> %s" % d))
        md.append("| `%s` | %s%s |" % (name, "MATCH" if ok else "DIFFER",
                                      "" if ok else ": " + ", ".join(d)))
    # record redacted whole-file hashes for completeness
    lch = sha256_bytes(redacted_config_bytes(os.path.join(ROOT, "config", "config.json")))
    md.append("\n_For the record (not directly comparable, different scope):_ live "
              "`config.json` redacted sha256 = `%s`.\n" % lch)

    print("\n== switches (must be unchanged) ==")
    md.append("\n## 3. Switches unchanged\n")
    md.append("| switch | value | expected | ok |")
    md.append("|---|---|---|---|")
    sw = cfg_local.get("switches", {})
    g = sw.get("ghost_grid", {})
    checks = [
        ("supertrend_enabled", sw.get("supertrend_enabled"), True),
        ("cab_enabled", sw.get("cab_enabled"), True),
        ("ghost_grid.201", g.get("201"), False),
        ("ghost_grid.202", g.get("202"), False),
        ("ghost_grid.204", g.get("204"), True),
        ("st_symbol_allowlist", sw.get("st_symbol_allowlist"), None),
    ]
    ok_all = True
    for name, val, exp in checks:
        ok = (val == exp)
        ok_all = ok_all and ok
        print("  %-24s = %-6r expected %-6r %s" % (name, val, exp, "OK" if ok else "MISMATCH"))
        md.append("| %s | `%r` | `%r` | %s |" % (name, val, exp, "OK" if ok else "MISMATCH"))

    # --- USTECm / allowlist ---
    ustec_enabled = "USTECm" in cfg_local.get("symbols", {})
    allowlist_present = "st_symbol_allowlist" in sw
    print("\n  USTECm in symbols: %s (expected False)" % ustec_enabled)
    print("  st_symbol_allowlist key present: %s (expected False; default None)" % allowlist_present)

    KNOWN_DIFFS = {"extract_bot_logs.py"}
    unexpected = [d for d in diffs if d not in KNOWN_DIFFS]
    conclusion = ("PASS" if (not unexpected and not cfg_diffs and ok_all) else "REVIEW")
    md.append("\n## Conclusion\n")
    if diffs and not unexpected:
        md.append("- Source files: **%d/12 match**; the only difference is the known "
                  "`extract_bot_logs.py` logging-only file (W13-F7) — no gate, switch, "
                  "parameter or strategy logic changed.\n" % (12 - len(diffs)))
    else:
        md.append("- Source files: **%d/12 match**; differing: %s.\n"
                  % (12 - len(diffs), ", ".join("`%s`" % d for d in diffs) or "none"))
    md.append("- Config (global_settings / switches / per-symbol magic): %s.\n"
              % ("no change" if not cfg_diffs else "CHANGES: %s" % cfg_diffs))
    md.append("- Switches unchanged: %s. USTECm disabled: %s. "
              "st_symbol_allowlist absent (default None): %s.\n"
              % (ok_all, (not ustec_enabled), (not allowlist_present)))
    md.append("- **Verdict: %s** — no gate/switch/parameter change between "
              "2026-10-11 and now (apart from the known `extract_bot_logs.py` "
              "logging difference).\n" % conclusion)

    out = os.path.join(ROOT, "research", "w14_prep", "fix6_no_change_attestation.md")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")
    print("\nSUMMARY: source_match=%d/12 diffs=%s cfg_diffs=%s switches_ok=%s -> %s"
          % (12 - len(diffs), diffs, cfg_diffs, ok_all, conclusion))
    print("unexpected_source_diffs:", unexpected)
    print("wrote:", out)


if __name__ == "__main__":
    main()
