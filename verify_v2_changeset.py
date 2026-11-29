"""
Synthetic verification of the Sep 27 2026 V2 change set.

Runs offline: no MT5 terminal, no live gateway, no orders. Every exchange is a
stub, every CSV target is a temp file. Proves the wiring is correct BEFORE a
week of live capital produces the evidence — the whole point is that a broken
guard or a mis-parsed config would otherwise surface as an uninterpretable week.

Usage:  python verify_v2_changeset.py
Exit code 0 = all checks passed.
"""

import json
import os
import shutil
import sys
import tempfile
import types

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

PASS, FAIL = [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}"
          + (f"  -> {detail}" if detail else ""))
    return bool(cond)


# ── stubs ────────────────────────────────────────────────────────────────────
class SI:
    def __init__(self, tick_value=1.0, tick_size=0.01, point=0.01, digits=2,
                 volume_min=0.01, volume_step=0.01):
        self.trade_tick_value = tick_value
        self.trade_tick_size = tick_size
        self.point = point
        self.digits = digits
        self.volume_min = volume_min
        self.volume_step = volume_step


class Tick:
    def __init__(self, bid, ask):
        self.bid = bid
        self.ask = ask


class Acct:
    balance = 4018.0
    equity = 4018.0


class Pos:
    def __init__(self, symbol, price_open, sl, volume, ticket=1):
        self.symbol, self.price_open, self.sl, self.volume = (
            symbol, price_open, sl, volume)
        self.ticket = ticket


class FakeGateway:
    """Gold: $0.26 spread, $1 per $1 of price per 1.0 lot."""

    def __init__(self, spread=0.26, mid=4300.0, positions=()):
        self.spread, self.mid = spread, mid
        self._positions = list(positions)
        self.fail = False

    def symbol_info(self, symbol):
        if self.fail:
            raise RuntimeError("synthetic gateway failure")
        return SI(tick_value=1.0, tick_size=0.01, point=0.01)

    def symbol_info_tick(self, symbol):
        if self.fail:
            raise RuntimeError("synthetic gateway failure")
        return Tick(self.mid - self.spread / 2.0, self.mid + self.spread / 2.0)

    def positions_get(self, symbol=None):
        if symbol is None:
            return tuple(self._positions)
        return tuple(p for p in self._positions if p.symbol == symbol)

    def account_info(self):
        return Acct()


class FakeKR:
    def get_bucket_for_symbol(self, symbol):
        return None

    def get_max_risk_for_bucket(self, bucket):
        return 3.0

    def get_market_state(self, symbol, tf):
        return None


def signal(symbol, side, sl, price, volume, bot, magic):
    from v2.core.data_models import TradeSignal
    return TradeSignal(symbol=symbol, bot_name=bot, magic_number=magic,
                       order_type=side, sl_price=sl, price=price, volume=volume)


# ── 1. imports ───────────────────────────────────────────────────────────────
print("\n1. IMPORT / COMPILE")
try:
    import v2.execution.risk_guard as rgmod
    import v2.execution.inverted_shadow as ismod
    from v2.execution.order_router import OrderRouter
    check("risk_guard / inverted_shadow / order_router import", True)
except Exception as e:
    check("risk_guard / inverted_shadow / order_router import", False, repr(e))
    print("\nCannot continue without imports.")
    sys.exit(1)

try:
    from v2.core.data_models import TradeSignal
    check("TradeSignal carries price/volume fields",
          "price" in TradeSignal.__dataclass_fields__
          and "volume" in TradeSignal.__dataclass_fields__)
except Exception as e:
    check("TradeSignal carries price/volume fields", False, repr(e))

# ── 2. live config as applied ────────────────────────────────────────────────
print("\n2. APPLIED config/config.json AS THE GUARD READS IT")
CFG = os.path.join(ROOT, "config", "config.json")
rg = rgmod.load_risk_guard_config(CFG)
with open(CFG, encoding="utf-8") as f:
    raw = json.load(f)
check("risk_guard block present in config", "risk_guard" in raw)
check("guard mode is 'log' (measure-only, vetoes nothing)",
      rg["mode"] == "log", f"mode={rg['mode']}")
check("cost budget 2.5% -> min workable gold stop $10.40",
      abs(rg["max_cost_fraction"] - 0.025) < 1e-9
      and abs(0.26 / rg["max_cost_fraction"] - 10.4) < 1e-6,
      f"${0.26/rg['max_cost_fraction']:.2f}")
check("opt-in ATR/abs stop floors stay OFF", rg["min_stop_distance"] == 0.0
      and rg["min_stop_atr_mult"] == 0.0)

sh = ismod.load_shadow_config(CFG)
check("inverted shadow enabled", sh["enabled"] is True)
check("shadow wide_mult=4.0 and stop floor $10.40",
      sh["wide_mult"] == 4.0 and abs(sh["min_stop_distance"] - 10.4) < 1e-9)

g = raw["symbols"]["XAUUSDm"]
check("XAUUSDm st_sl_multiplier = 2.5 (gold-scoped ST change)", 
      float(g.get("st_sl_multiplier", 0)) == 2.5)
check("XAUUSDm time_stop_hours = 0.0 (intentionally OFF)",
      float(g.get("time_stop_hours", -1)) == 0.0)
check("XAUUSDm m1_timing_probe = True (measure-only)",
      bool(g.get("m1_timing_probe")) is True)
check("BTCUSDm/ETHUSDm NOT stop-widened (st_sl_multiplier absent)",
      "st_sl_multiplier" not in raw["symbols"]["BTCUSDm"]
      and "st_sl_multiplier" not in raw["symbols"]["ETHUSDm"])

# ── 3. guard unit cases ──────────────────────────────────────────────────────
print("\n3. RISK GUARD DECISIONS (synthetic)")
TMP = tempfile.mkdtemp(prefix="v2verify_")
rgmod.GUARD_CSV = os.path.join(TMP, "guard.csv")


def guard_with(mode):
    """Build a guard whose temp config says `mode`."""
    p = os.path.join(TMP, f"cfg_{mode}.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"risk_guard": {"mode": mode, "max_cost_fraction": 0.025,
                                  "max_risk_per_trade_pct": 1.0,
                                  "max_symbol_risk_pct": 1.5,
                                  "apply_to": ["*"]}}, f)
    return rgmod.RiskGuard(FakeGateway(), FakeKR(), p)


ghost = signal("XAUUSDm", "SELL", sl=4297.40, price=4300.0, volume=0.01,
               bot="GhostSniperV2", magic=202)          # stop $2.60 = 10.0% cost
st_gold = signal("XAUUSDm", "BUY", sl=4286.31, price=4300.0, volume=0.01,
                 bot="SuperTrendBotV2", magic=301890)     # stop $13.69 = 1.90%
cab_xag = signal("XAGUSDm", "BUY", sl=46.0, price=99.0, volume=0.01,
                 bot="CABBotV2", magic=999)               # $53 risk = 1.3%

g_off = guard_with("off")
allow, reason, _ = g_off.evaluate(ghost)
check("mode off -> allow", allow and reason == "guard_off", reason)

g_log = guard_with("log")
allow, reason, _ = g_log.evaluate(ghost)
check("mode log + Ghost 10.0%-cost stop -> ALLOW (no veto) but flagged",
      allow and "is 10.00% of a 2.6000 stop" in reason, reason)

g_enf = guard_with("enforce")
allow, reason, _ = g_enf.evaluate(ghost)
check("mode enforce + Ghost 10.0%-cost stop -> VETO", not allow, reason)

allow, reason, _ = g_enf.evaluate(st_gold)
check("mode enforce + ST gold 1.90%-cost stop -> ALLOW", allow, reason)

allow, reason, _ = g_enf.evaluate(cab_xag)
check("mode enforce + XAG 1.3% risk AT MIN LOT -> ALLOW (min-lot exemption; "
      "rounding, not sizing)",
      allow and "min lot" in reason, reason)

fat_xag = signal("XAGUSDm", "BUY", sl=4300.0 - 106.45, price=4300.0,
                 volume=0.01, bot="CABBotV2", magic=999)   # $106.45 = 2.65%
allow, reason, _ = g_enf.evaluate(fat_xag)
check("mode enforce + the real $106.45 single-trade risk (2.65%) -> recorded "
      "but NOT blocked, because 0.01 is already the minimum lot",
      allow and "min lot" in reason, reason)

sized_xag = signal("XAGUSDm", "BUY", sl=99.0 - 2.0, price=99.0, volume=0.05,
                   bot="CABBotV2", magic=999)
allow, reason, _ = g_enf.evaluate(sized_xag)
check("mode enforce + same 1.3% risk at 0.05 lots (above min) -> VETO, "
      "because sizing IS controllable there",
      not allow and "min lot" not in reason, reason)

check("money_per_price_unit matches the router's canonical derivation",
      abs(rgmod.money_per_price_unit(SI()) - 100.0) < 1e-9,
      "$100 per price unit per lot for gold")

no_stop = signal("XAUUSDm", "SELL", sl=0.0, price=4300.0, volume=0.01,
                 bot="GhostSniperV2", magic=202)
allow, reason, _ = g_enf.evaluate(no_stop)
check("stop unset -> ALLOW and logged as unmeasured (Ghost attaches SL "
      "post-fill)", allow and reason == "stop_unset", reason)

g_fail = guard_with("enforce")
g_fail.gateway = FakeGateway()
g_fail.gateway.fail = True
allow, reason, _ = g_fail.evaluate(ghost)
check("gateway exception -> FAILS OPEN", allow, reason)

with open(rgmod.GUARD_CSV, encoding="utf-8") as f:
    rows = f.read().strip().splitlines()
check("guard CSV written: header + one row per evaluated signal "
      "(off mode and fail-open write nothing)",
      len(rows) == 8, f"{len(rows)} lines")
check("CSV records WOULD_VETO separately from VETO",
      any(",WOULD_VETO,cost_of_stop," in r for r in rows)
      and any(",VETO,cost_of_stop," in r for r in rows))
check("CSV flags min-lot rows as non-actionable",
      any(",False," in r for r in rows))

# ── 4. router integration ────────────────────────────────────────────────────
print("\n4. ROUTER INTEGRATION")
r_log = OrderRouter(FakeGateway(), FakeKR())
r_log.attach_risk_guard(g_log)
check("log mode -> route_signal APPROVES the Ghost signal",
      r_log.route_signal(ghost, 0.0, 10.0) is True)

r_enf = OrderRouter(FakeGateway(), FakeKR())
r_enf.attach_risk_guard(g_enf)
r_enf.raw_logging_mode = False
check("enforce mode -> route_signal VETOES the Ghost signal",
      r_enf.route_signal(ghost, 0.0, 10.0) is False)
check("enforce mode -> ST gold signal still APPROVED",
      r_enf.route_signal(st_gold, 0.0, 10.0) is True)
check("router still constructible with no guard attached",
      OrderRouter(FakeGateway(), FakeKR()).route_signal(st_gold, 0.0, 10.0) is True)

# ── 5. inverted shadow ───────────────────────────────────────────────────────
print("\n5. INVERTED-GHOST SHADOW (no orders)")
ismod.SHADOW_CSV = os.path.join(TMP, "shadow.csv")
p_sh = os.path.join(TMP, "shadowcfg.json")
with open(p_sh, "w", encoding="utf-8") as f:
    json.dump({"inverted_shadow": {"enabled": True, "wide_mult": 4.0,
                                   "min_stop_distance": 10.4,
                                   "max_hold_minutes": 240.0,
                                   "price_to_usd": 1.0}}, f)
def _fresh_shadow():
    """Build a shadow that starts with empty counters and no open legs.

    Each case in section 5 asserts on a *single* instance's behaviour, which
    is what this script was written against. The D1 fix made open legs and
    counters persist across instances — the intended production behaviour —
    so without this reset an instance would inherit the previous case's state
    and every count below would drift. Cross-instance survival is not lost as
    coverage: test_week_gates.py::TestD1ShadowPersistence exercises it
    explicitly, including legs resolving to two CSV rows after a restart.
    """
    try:
        os.remove(ismod._sidecar_path())
    except OSError:
        pass
    return ismod.InvertedGhostShadow(FakeGateway(), p_sh)


sh_t = _fresh_shadow()
sh_t.on_signal(real_side=-1, entry_price=4300.0, real_stop=4297.40, atr=7.4,
               conviction=52.0, ts=1_000_000.0)
check("one signal -> two mirror legs (native + wide)",
      sh_t.stats["signals"] == 1 and sh_t.stats["open_legs"] == 2,
      str(sh_t.stats))
legs = {l.variant: l for l in sh_t._open}
check("mirror takes the OPPOSITE side of the real trade (real SELL -> mirror BUY)",
      all(l.side == +1 for l in legs.values()))
nat, wide = legs["MIRROR_NATIVE"], legs["MIRROR_WIDE"]
check("NATIVE mirror is an EXACT mirror: favourable barrier 1.0R away "
      "(where the real stop is), adverse barrier 1.5R away",
      abs((nat.target - 4300.0) - 2.60) < 1e-9
      and abs((nat.stop - 4300.0) + 3.90) < 1e-9,
      f"target {nat.target:.2f} stop {nat.stop:.2f}")
check("WIDE mirror scales the barrier unit x4 (target 4x1.0R, stop 4x1.5R)",
      abs((wide.target - 4300.0) - 10.40) < 1e-9
      and abs((wide.stop - 4300.0) + 15.60) < 1e-9,
      f"target {wide.target:.2f} stop {wide.stop:.2f}")
check("floor preserves risk:reward exactly (1.5 : 1.0) in both variants",
      abs(nat.risk_dist / (nat.target - 4300.0) - 1.5) < 1e-9
      and abs(wide.risk_dist / (wide.target - 4300.0) - 1.5) < 1e-9)

sh_t.tick(4302.61, ts=1_000_060.0)      # reaches the native 1.0R barrier only
with open(ismod.SHADOW_CSV, encoding="utf-8") as f:
    body = f.read().strip().splitlines()
check("tick to +1R resolves NATIVE only, leaving WIDE open",
      len(body) == 2 and ",MIRROR_NATIVE," in body[1] and ",TP," in body[1]
      and sh_t.stats["open_legs"] == 1,
      f"{len(body)} lines, open={sh_t.stats['open_legs']}")
cols = body[0].split(",")
row1 = dict(zip(cols, body[1].split(",")))
check("native win books +0.667R in the MIRROR's own risk unit "
      "(favourable 1.0R_REAL over adverse 1.5R_REAL)",
      abs(float(row1["realized_R"]) - 0.66667) < 1e-5, row1["realized_R"])
check("implied_usd is gross and implied_usd_net subtracts the $0.26 spread",
      abs(float(row1["implied_usd"]) - 2.60) < 1e-6
      and abs(float(row1["implied_usd_net"]) - 2.34) < 1e-6,
      f"gross {row1['implied_usd']} net {row1['implied_usd_net']}")

sh_t2 = _fresh_shadow()
sh_t2.on_signal(real_side=-1, entry_price=4300.0, real_stop=4297.40, ts=2_000_000.0)
sh_t2.tick(4279.0, ts=2_000_060.0)      # blow through the native stop
with open(ismod.SHADOW_CSV, encoding="utf-8") as f:
    rows = [r for r in f.read().strip().splitlines()[1:] if ",SL," in r]
check("adverse move beyond the stop books SL for both variants", len(rows) == 2,
      f"{len(rows)} SL rows")

sh_t3 = _fresh_shadow()
sh_t3._cfg["enabled"] = False
sh_t3.on_signal(real_side=-1, entry_price=4300.0, real_stop=4297.40)
check("disabled shadow records nothing", sh_t3.stats["signals"] == 0)

before = len(open(ismod.SHADOW_CSV, encoding="utf-8").read().splitlines())
sh_t4 = _fresh_shadow()
sh_t4.on_signal(real_side=-1, entry_price=4300.0, real_stop=4297.40, ts=3_000_000.0)
sh_t4.tick(4300.5, ts=3_000_000.0 + 241 * 60)
after = open(ismod.SHADOW_CSV, encoding="utf-8").read().splitlines()
new = after[before:]
check("time stop resolves BOTH legs at max_hold_minutes",
      len(new) == 2 and all(",TIME," in r for r in new), f"{len(new)} new rows")
check("a signal that resolves nothing (price between the barriers) is not "
      "dropped — it stays open until time stop",
      sh_t4.stats["open_legs"] == 0 and sh_t4.stats["resolved"] == 2)

# ── 5b. audit fixes (Sep 28): skipped accounting, orphan resolution ──
print("\n5b. SHADOW SKIPPED/ORPHAN ACCOUNTING (audit fixes)")
sh_s = _fresh_shadow()
sh_s.on_signal(real_side=-1, entry_price=0.0, real_stop=4297.40,
               ts=4_000_000.0)
check("falsy entry degrades to skipped, not silent and not a leg",
      sh_s.stats["signals"] == 0 and sh_s.stats["skipped"] == 1
      and sh_s.stats["open_legs"] == 0, str(sh_s.stats))
sh_s.on_signal(real_side=-1, entry_price=4300.0, real_stop=4300.0,
               ts=4_000_060.0)
check("zero-width stop degrades to skipped",
      sh_s.stats["signals"] == 0 and sh_s.stats["skipped"] == 2,
      str(sh_s.stats))
sh_s.on_signal(real_side=-1, entry_price=4300.0, real_stop=4297.40,
               atr=None, conviction=None, ts=4_000_120.0)
check("None atr/conviction (KR-outage shape) still records the signal",
      sh_s.stats["signals"] == 1 and sh_s.stats["open_legs"] == 2,
      str(sh_s.stats))
sh_s._cfg["enabled"] = False
sh_s.tick(4279.0, ts=4_000_180.0)   # blow through the stops
check("open legs resolve via tick() even while disabled (no orphan stall)",
      sh_s.stats["resolved"] == 2 and sh_s.stats["open_legs"] == 0,
      str(sh_s.stats))
sh_s.on_signal(real_side=-1, entry_price=4300.0, real_stop=4297.40,
               ts=4_000_240.0)
check("new signals while disabled land in skipped",
      sh_s.stats["signals"] == 1 and sh_s.stats["skipped"] == 3,
      str(sh_s.stats))

# ── 5c. atomic config write ──────────────────────────────────────────
print("\n5c. ATOMIC CONFIG WRITE")
import apply_v2_changeset_sep27 as apmod
p_tmp = os.path.join(TMP, "atomic.json")
apmod._atomic_write_json(p_tmp, {"a": 1, "b": [1, 2, 3]})
with open(p_tmp, encoding="utf-8") as f:
    _rt = json.load(f)
check("atomic write round-trips exact content",
      _rt == {"a": 1, "b": [1, 2, 3]}, str(_rt))
check("no temp files leaked beside target",
      not [f for f in os.listdir(TMP) if f.startswith(".tmp_config_")],
      "clean")

# ── 6. runner-side ST config construction ────────────────────────────────────
print("\n6. RUNNER ST CONFIG (replicated from v2_unified_runner.py)")
sys.path.insert(0, os.path.join(ROOT, "v2"))
try:
    from v2.bots.supertrend_bot import SuperTrendConfig
    built = {}
    for sym, c in raw["symbols"].items():
        built[sym] = SuperTrendConfig(
            symbol=sym, magic_number=int(c["magic_number"]),
            risk_percent=float(c.get("risk_percent", 1.0)),
            sl_multiplier=float(c.get("st_sl_multiplier",
                                     SuperTrendConfig.sl_multiplier)),
            tp_safety_multiplier=float(c.get("st_tp_multiplier",
                                             SuperTrendConfig.tp_safety_multiplier)),
            time_stop_hours=float(c.get("time_stop_hours", 0.0)),
            m1_timing_probe=bool(c.get("m1_timing_probe", False)),
        )
    check("gold ST stop = 2.5 x ATR(M15)", built["XAUUSDm"].sl_multiplier == 2.5)
    check("gold ST time stop remains OFF", built["XAUUSDm"].time_stop_hours == 0.0)
    check("gold ST M1 timing probe ON", built["XAUUSDm"].m1_timing_probe is True)
    check("BTC/ETH de-risked to configured 0.5% (V1 parity)",
          built["BTCUSDm"].risk_percent == 0.5
          and built["ETHUSDm"].risk_percent == 0.5)
    check("every other symbol unchanged at default 2.0xATR",
          all(built[s].sl_multiplier == 2.0 for s in built if s != "XAUUSDm"))
    check("default time stop is OFF for every symbol",
          all(built[s].time_stop_hours == 0.0 for s in built))
except Exception as e:
    check("runner ST config construction", False, repr(e))

# ── summary ─────────────────────────────────────────────────────────────────
shutil.rmtree(TMP, ignore_errors=True)
print(f"\n{'='*66}")
print(f"PASSED {len(PASS)}   FAILED {len(FAIL)}")
if FAIL:
    print("failures:")
    for f in FAIL:
        print(f"  - {f}")
print("=" * 66)
sys.exit(1 if FAIL else 0)
