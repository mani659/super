# FIX 6 — No-change attestation (w14-prep)

**Generated (UTC):** 2026-10-17 19:21:28

**Baseline:** `research/deployed_snapshot_2026-10-11.zip` (read-only).

**Live config mtime:** 2026-10-10 21:57:45 UTC


## 1. Twelve deployed source files

| # | file | sha256 (live) | sha256 (snapshot) | match |
|---|---|---|---|---|
| 1 | `unified_runner.py` | `067d5ed67b31b80b43cb785705f0f71f350ea7b61f1346ef0e8a2a96df75f59a` | `067d5ed67b31b80b43cb785705f0f71f350ea7b61f1346ef0e8a2a96df75f59a` | MATCH |
| 2 | `ghost_super/ghost_sniper.py` | `53b97ad6ddbf0c9ecca9ff13f3f3d1087da2e21020c5fe65d35d12b17adfa1f7` | `53b97ad6ddbf0c9ecca9ff13f3f3d1087da2e21020c5fe65d35d12b17adfa1f7` | MATCH |
| 3 | `ghost_super/sniper_watcher.py` | `27a1b44c9e45e7f54b5e32b54506762c70a0cd86efbd08e4140c1a5b9c075f6b` | `27a1b44c9e45e7f54b5e32b54506762c70a0cd86efbd08e4140c1a5b9c075f6b` | MATCH |
| 4 | `ghost_super/ghost_cache.py` | `678be9de7c75ff391a390f91f02f0f5cea1cab6656b5c242debe2980b6a94403` | `678be9de7c75ff391a390f91f02f0f5cea1cab6656b5c242debe2980b6a94403` | MATCH |
| 5 | `core/supertrend_bot.py` | `b0519e1d21f18498631aa9d2dc08a757e0487f5e5a678cefa1238b5229226b0d` | `b0519e1d21f18498631aa9d2dc08a757e0487f5e5a678cefa1238b5229226b0d` | MATCH |
| 6 | `core/knowledge_register.py` | `d0bf865ba30b6305b3a21989f7a0d8757ceacf5abcbdeff58afa1c34a7bdbcd5` | `d0bf865ba30b6305b3a21989f7a0d8757ceacf5abcbdeff58afa1c34a7bdbcd5` | MATCH |
| 7 | `core/shared_intelligence.py` | `94ec75e9e822cd580dd5c5caee54905fd0964efcff3977b1d64790801d636465` | `94ec75e9e822cd580dd5c5caee54905fd0964efcff3977b1d64790801d636465` | MATCH |
| 8 | `cab_super/cab_entry.py` | `feeb7a0134f4ed436b93f530cdb6dac74f0d401df39fb4c65104f0ae76074fcd` | `feeb7a0134f4ed436b93f530cdb6dac74f0d401df39fb4c65104f0ae76074fcd` | MATCH |
| 9 | `cab_super/cab_watcher.py` | `24911cb2032615175c11d0afb4a7587c731e6e1dccf805a82266505612966a25` | `24911cb2032615175c11d0afb4a7587c731e6e1dccf805a82266505612966a25` | MATCH |
| 10 | `cab_super/cab_ob_shadow.py` | `c94b64df138dc8cd1dd13cc5779c90dd933f5c3b9d068608f9a0241b367f10fc` | `c94b64df138dc8cd1dd13cc5779c90dd933f5c3b9d068608f9a0241b367f10fc` | MATCH |
| 11 | `mt5_gateway.py` | `138cbb76ef71bace1fbf701a15e4dffb819e1e51c41b170027dbcdac738b409f` | `138cbb76ef71bace1fbf701a15e4dffb819e1e51c41b170027dbcdac738b409f` | MATCH |
| 12 | `extract_bot_logs.py` | `398d2232df478295b4b2b3121b01dd8c407d91c14c8d9c246bbc06a21ef7191e` | `04a5ab4f50197f6954c969bb8234688ca9006946b9e5efd1ae6c98a7dcab1391` | DIFFER |

## 2. config.json vs snapshot redacted subset

The snapshot intentionally stores only `global_settings`, `switches` and `symbol_magic` (the accounts block is omitted), so a whole-file hash is not comparable. Structural comparison is authoritative.

| section | result |
|---|---|
| `global_settings` | MATCH |
| `switches` | MATCH |
| `symbol_magic` | MATCH |

_For the record (not directly comparable, different scope):_ live `config.json` redacted sha256 = `3c1d3cd38f30f06ff32a66d4375624f559cfb8d87a80d05e1f713da6b5dc3eaf`.


## 3. Switches unchanged

| switch | value | expected | ok |
|---|---|---|---|
| supertrend_enabled | `True` | `True` | OK |
| cab_enabled | `True` | `True` | OK |
| ghost_grid.201 | `False` | `False` | OK |
| ghost_grid.202 | `False` | `False` | OK |
| ghost_grid.204 | `True` | `True` | OK |
| st_symbol_allowlist | `None` | `None` | OK |

## Conclusion

- Source files: **11/12 match**; the only difference is the known `extract_bot_logs.py` logging-only file (W13-F7) — no gate, switch, parameter or strategy logic changed.

- Config (global_settings / switches / per-symbol magic): no change.

- Switches unchanged: True. USTECm disabled: True. st_symbol_allowlist absent (default None): True.

- **Verdict: PASS** — no gate/switch/parameter change between 2026-10-11 and now (apart from the known `extract_bot_logs.py` logging difference).

