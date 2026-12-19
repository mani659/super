"""Offline tests for the CAB Smart Recovery v1 demo hypothesis.

Run from the repository root with:
    python cab/test_smart_recovery_v1.py
No MT5 terminal or live account is accessed.
"""
import logging
import os
import sys
import tempfile
import types
from types import SimpleNamespace


H = {}


class FakePosition:
    def __init__(self, ticket, symbol, type_, volume, price_open, profit=0.0,
                 swap=0.0, time=1, comment="GRID_BASE"):
        self.ticket = ticket
        self.symbol = symbol
        self.type = type_
        self.volume = volume
        self.price_open = price_open
        self.price_current = price_open
        self.profit = profit
        self.swap = swap
        self.commission = 0.0
        self.time = time
        self.magic = 9995553
        self.comment = comment


class FakeSymInfo:
    def __init__(self):
        self.point = 0.00001
        self.digits = 5
        self.spread = 10
        self.visible = True
        self.volume_min = 0.01
        self.volume_step = 0.01
        self.volume_max = 100.0
        self.trade_tick_value = 1.0
        self.trade_tick_size = self.point


def reset_state():
    H.clear()
    H.update({
        "positions": [], "symbols": {}, "tick": (1.09800, 1.09800),
        "tick_time": 1_700_000_000, "adx": 20.0, "atr": 0.002,
        "equity": 10_000.0, "balance": 10_000.0, "orders": [],
        "closes": [], "signals": {}, "bar_time": 1_700_000_000,
        "m15": [], "logs": [], "order_id": 50_000,
    })


def _positions_get(*_args, **_kwargs):
    return list(H["positions"])


def _copy_rates(_sym, timeframe, start, count):
    if timeframe == 16388:
        return [{"time": H["bar_time"], "tick_volume": 100}]
    return list(H["m15"])


def _order_send(req):
    H["orders"].append(dict(req))
    H["order_id"] += 1
    if req.get("action") == 1:
        if req.get("position") is not None:
            # v1.1 lone-BASE partial close: reduce the open leg's volume in place.
            for pos in H["positions"]:
                if pos.ticket == req["position"]:
                    pos.volume = round(pos.volume - req["volume"], 10)
                    break
        else:
            H["positions"].append(FakePosition(
                H["order_id"], req["symbol"], req["type"], req["volume"], req["price"],
                time=H["tick_time"], comment=req["comment"],
            ))
    return SimpleNamespace(retcode=10009, order=H["order_id"], deal=H["order_id"] + 1000)


def _close_position(pos, reason, _magic):
    H["closes"].append((pos.ticket, reason))
    H["positions"] = [p for p in H["positions"] if p.ticket != pos.ticket]
    return True


mt5_stub = types.ModuleType("MetaTrader5")
for name, value in {
    "ORDER_TYPE_BUY": 0, "ORDER_TYPE_SELL": 1, "TRADE_ACTION_DEAL": 1,
    "ORDER_TIME_GTC": 0, "TRADE_RETCODE_DONE": 10009,
    "TIMEFRAME_H4": 16388, "TIMEFRAME_M15": 15,
}.items():
    setattr(mt5_stub, name, value)
mt5_stub.positions_get = _positions_get
mt5_stub.symbol_info = lambda sym: H["symbols"].get(sym)
mt5_stub.symbol_info_tick = lambda _sym: SimpleNamespace(
    bid=H["tick"][0], ask=H["tick"][1], time=H["tick_time"]
)
mt5_stub.copy_rates_from_pos = _copy_rates
mt5_stub.account_info = lambda: SimpleNamespace(equity=H["equity"], balance=H["balance"])
mt5_stub.order_send = _order_send
mt5_stub.history_deals_get = lambda **_kwargs: None
mt5_stub.last_error = lambda: (0, "stub")


def _dynamic_lot(_sym, _distance, _risk_pct=0.01):
    return 0.20


su_stub = types.ModuleType("shared_utils")
su_stub._get_filling_mode = lambda _sym: 0
su_stub.get_atr = lambda *_args, **_kwargs: H["atr"]
su_stub.get_adx_directional = lambda *_args, **_kwargs: (H["adx"], 20.0, 20.0)
su_stub.check_h4_inversion = lambda sym: H["signals"].get(sym)
su_stub.check_exhaustion_filter = lambda *_args, **_kwargs: (False, "")
su_stub.check_smc_confluence = lambda *_args, **_kwargs: (True, "")
su_stub._close_position = _close_position
su_stub.snapshot_ltf_context = lambda *_args, **_kwargs: {}
su_stub.calculate_dynamic_lot = _dynamic_lot

metrics_stub = types.ModuleType("metrics")
metrics_stub.trade_context = {}
metrics_stub.register_trade_context = lambda **_kwargs: None
metrics_stub.log_structural_flip = lambda ticket, **_kwargs: H["logs"].append(f"flip:{ticket}")

sys.modules["MetaTrader5"] = mt5_stub
sys.modules["shared_utils"] = su_stub
sys.modules["metrics"] = metrics_stub

import config  # noqa: E402
import strat_grid  # noqa: E402

capture = logging.Handler()
capture.emit = lambda record: H["logs"].append(record.getMessage())
strat_grid.logger.addHandler(capture)
strat_grid.logger.setLevel(logging.DEBUG)

SYM = "EURUSDm"


def setup():
    reset_state()
    metrics_stub.trade_context.clear()
    H["symbols"] = {SYM: FakeSymInfo()}
    config.SYMBOLS = [SYM]
    config.RETIRED_SYMBOLS = []
    config.SMART_RECOVERY_V1 = True
    # News block is a separate P0 feature; keep the strategy tests deterministic.
    config.NEWS_BLOCK_ENABLED = False
    config.NEWS_BLOCK_WINDOWS_UTC = []
    config._news_log_seen.clear()
    strat_grid.last_h4_bar = {SYM: None}
    strat_grid._smart_state.clear()
    strat_grid._log_throttle.clear()
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".json")
    tmp.close()
    strat_grid._SMART_STATE_FILE = tmp.name
    return tmp.name


def cleanup(path):
    try:
        os.unlink(path)
    except OSError:
        pass


def bars(direction, count=4):
    result = []
    low, high = 1.0, 1.001
    result.append({"time": 100, "low": low, "high": high, "close": 1.0005})
    for index in range(1, count + 1):
        if direction == "AGAINST":
            close = low - index * 0.001
            low = close - 0.0002
            high = close + 0.0002
        elif direction == "WITH":
            close = high + index * 0.001
            high = close + 0.0002
            low = close - 0.0002
        else:
            close = 1.0005
            low, high = 1.0, 1.001
        result.append({"time": 100 + index * 900, "low": low, "high": high, "close": close})
    return result


def test_config_and_base_sizing():
    # T1 (v1.1 freeze §B2): BASE_RISK_FRAC 0.25 -> BASE lot is 0.25/0.45 ~= 5/9
    # of the old 0.45 sizing (same equity/ATR, ± step rounding).
    path = setup()
    try:
        assert config.SMART_RECOVERY_V1 is True
        assert config.BASE_RISK_FRAC == 0.25
        assert config.MULTI_LEG_TIME_STOP_ENABLED is False
        assert config.BASKET_PEAK_RETRACE_FRAC == 0.40
        assert config.LONE_BASE_VWAP_PARTIAL_FRAC == 0.50
        assert config.LONE_BASE_TRAIL_MFE_FRAC == 0.40
        assert config.LONE_BASE_TRAIL_ARM_R == 1.0
        assert config.MAX_LEGS == 3
        assert config.LTF_TF == "M15"
        sym_info = H["symbols"][SYM]
        lot, budget = strat_grid._smart_base_lot(sym_info, 0.005, 10_000)
        old_frac = config.BASE_RISK_FRAC
        try:
            config.BASE_RISK_FRAC = 0.45
            lot_045, budget_045 = strat_grid._smart_base_lot(sym_info, 0.005, 10_000)
        finally:
            config.BASE_RISK_FRAC = old_frac
        # per-lot risk 500 -> 0.15 lot @0.25 vs 0.27 lot @0.45 (both on the step grid)
        assert abs(lot / lot_045 - 0.25 / 0.45) < 0.02, (lot, lot_045)
        assert abs(budget - 75.0) < 1e-9, budget
        assert abs(budget_045 - 135.0) < 1e-9, budget_045
    finally:
        cleanup(path)


def test_state_classifier_against_with_chop():
    path = setup()
    try:
        H["m15"] = bars("AGAINST")
        assert strat_grid._smart_structure_state(SYM, True)[0:2] == ("AGAINST", 4)
        H["m15"] = bars("WITH")
        assert strat_grid._smart_structure_state(SYM, True)[0:2] == ("WITH", 4)
        H["m15"] = bars("CHOP")
        assert strat_grid._smart_structure_state(SYM, True)[0] == "CHOP"
    finally:
        cleanup(path)


def test_against_opens_opposite_b_at_adx_32():
    path = setup()
    try:
        H["adx"] = 32.0
        H["m15"] = bars("AGAINST")
        H["positions"] = [FakePosition(1, SYM, 0, 0.27, 1.10000, profit=-54.0, time=1_699_999_000)]
        H["tick"] = (1.09800, 1.09800)
        strat_grid._smart_state[SYM] = {
            "base_ticket": 1, "base_time": 1_699_999_000, "base_direction": "BUY",
            "base_equity": 10_000.0, "recovery_legs_opened": 0, "recovery_ticket": 0,
            "first_recovery_time": 0, "closed_leg_pnl": {}, "awaiting_c": False, "pending_exit": "",
        }
        strat_grid.execute_grid_entries()
        orders = [o for o in H["orders"] if o["comment"] == "GRID_RECOVERY_B"]
        assert len(orders) == 1, H["orders"]
        assert orders[0]["type"] == 1, orders[0]
        assert 0.32 <= orders[0]["volume"] <= 0.33, orders[0]
        assert any("state=AGAINST" in line for line in H["logs"]), H["logs"]
    finally:
        cleanup(path)


def test_with_and_chop_skip_recovery():
    for state, expected in (("WITH", "SKIP_WITH"), ("CHOP", "SKIP_CHOP")):
        path = setup()
        try:
            H["m15"] = bars(state)
            H["positions"] = [FakePosition(1, SYM, 0, 0.27, 1.10000, profit=-54.0, time=1_699_999_000)]
            H["tick"] = (1.09800, 1.09800)
            strat_grid.execute_grid_entries()
            assert not H["orders"], H["orders"]
            assert any(expected in line for line in H["logs"]), H["logs"]
        finally:
            cleanup(path)


def test_cap_fail_flattens_base():
    path = setup()
    try:
        H["equity"] = H["balance"] = 1_000.0
        H["m15"] = bars("AGAINST")
        base = FakePosition(1, SYM, 0, 0.10, 1.10000, profit=-10.0, time=1_699_999_000)
        H["positions"] = [base]
        H["tick"] = (1.09800, 1.09800)
        strat_grid.execute_grid_entries()
        assert not H["orders"], H["orders"]
        assert H["closes"] == [(1, "GRID_CAP_FAIL_FLATTEN")], H["closes"]
        assert not H["positions"], H["positions"]
    finally:
        cleanup(path)


def test_mixed_basket_be_exit_closes_every_leg():
    path = setup()
    try:
        H["positions"] = [
            FakePosition(1, SYM, 0, 0.27, 1.10000, profit=-30.0, time=H["tick_time"] - 100, comment="GRID_BASE"),
            FakePosition(2, SYM, 1, 0.33, 1.09800, profit=36.0, time=H["tick_time"], comment="GRID_RECOVERY_B"),
        ]
        strat_grid.manage_grid_positions()
        assert sorted(H["closes"]) == [(1, "GRID_BE_RECOVERY"), (2, "GRID_BE_RECOVERY")], H["closes"]
    finally:
        cleanup(path)


def test_equity_fuse_closes_basket():
    path = setup()
    try:
        H["positions"] = [
            FakePosition(1, SYM, 0, 0.27, 1.10000, profit=-150.0, time=100, comment="GRID_BASE"),
            FakePosition(2, SYM, 1, 0.33, 1.09800, profit=-60.0, time=200, comment="GRID_RECOVERY_B"),
        ]
        strat_grid._smart_state[SYM] = {
            "base_ticket": 1, "base_equity": 10_000.0, "base_direction": "BUY",
            "recovery_legs_opened": 1, "recovery_ticket": 2, "first_recovery_time": H["tick_time"],
            "closed_leg_pnl": {}, "awaiting_c": False, "pending_exit": "",
        }
        strat_grid.manage_grid_positions()
        assert sorted(H["closes"]) == [(1, "GRID_EQUITY_STOP"), (2, "GRID_EQUITY_STOP")], H["closes"]
    finally:
        cleanup(path)


def test_adx_35_kills_even_if_recovery_is_green():
    path = setup()
    try:
        H["adx"] = 35.0
        H["positions"] = [
            FakePosition(1, SYM, 0, 0.27, 1.10000, profit=-10.0, time=100, comment="GRID_BASE"),
            FakePosition(2, SYM, 1, 0.33, 1.09800, profit=20.0, time=200, comment="GRID_RECOVERY_B"),
        ]
        strat_grid.manage_grid_positions()
        assert sorted(H["closes"]) == [(1, "GRID_KILL_ADX35"), (2, "GRID_KILL_ADX35")], H["closes"]
    finally:
        cleanup(path)


def test_time_fuse_closes_recovery_basket():
    # T9 (freeze §B5 rollback path): with MULTI_LEG_TIME_STOP_ENABLED=True the
    # v1 time fuse still closes an aged multi-leg basket.
    path = setup()
    try:
        config.MULTI_LEG_TIME_STOP_ENABLED = True
        opened = H["tick_time"] - 24 * 3600
        H["positions"] = [
            FakePosition(1, SYM, 0, 0.27, 1.10000, profit=-10.0, time=opened - 100, comment="GRID_BASE"),
            FakePosition(2, SYM, 1, 0.33, 1.09800, profit=5.0, time=opened, comment="GRID_RECOVERY_B"),
        ]
        strat_grid._smart_state[SYM] = {
            "base_ticket": 1, "base_equity": 10_000.0, "base_direction": "BUY",
            "recovery_legs_opened": 1, "recovery_ticket": 2, "first_recovery_time": opened,
            "closed_leg_pnl": {}, "awaiting_c": False, "pending_exit": "",
        }
        strat_grid.manage_grid_positions()
        assert sorted(H["closes"]) == [(1, "GRID_TIME_STOP"), (2, "GRID_TIME_STOP")], H["closes"]
    finally:
        config.MULTI_LEG_TIME_STOP_ENABLED = False
        cleanup(path)


def test_time_stop_disabled_by_default_v1_1():
    # T8 (freeze §B5): default OFF — a 25h-old multi-leg basket is NOT closed by age.
    path = setup()
    try:
        assert config.MULTI_LEG_TIME_STOP_ENABLED is False
        opened = H["tick_time"] - 25 * 3600
        H["positions"] = [
            FakePosition(1, SYM, 0, 0.27, 1.10000, profit=-10.0, time=opened - 100, comment="GRID_BASE"),
            FakePosition(2, SYM, 1, 0.33, 1.09800, profit=5.0, time=opened, comment="GRID_RECOVERY_B"),
        ]
        strat_grid._smart_state[SYM] = {
            "base_ticket": 1, "base_equity": 10_000.0, "base_direction": "BUY",
            "recovery_legs_opened": 1, "recovery_ticket": 2, "first_recovery_time": opened,
            "closed_leg_pnl": {}, "awaiting_c": False, "pending_exit": "",
        }
        strat_grid.manage_grid_positions()
        assert not H["closes"], H["closes"]
        assert H["positions"], "basket must remain open with the fuse disabled"
    finally:
        cleanup(path)


def test_adx_32_denies_base():
    path = setup()
    try:
        H["adx"] = 32.0
        H["signals"] = {SYM: "BULLISH"}
        strat_grid.execute_grid_entries()
        assert not H["orders"], H["orders"]
    finally:
        cleanup(path)


def test_adx_32_allows_against_recovery():
    # Shares the full opposite-B exercise above; this name makes the ADX split explicit.
    test_against_opens_opposite_b_at_adx_32()


def test_c_closes_b_then_opens_recovery_sized_c():
    path = setup()
    try:
        H["m15"] = bars("WITH")
        base = FakePosition(1, SYM, 0, 0.27, 1.10000, profit=-60.0, time=1_699_999_000, comment="GRID_BASE")
        b_leg = FakePosition(2, SYM, 1, 0.33, 1.09800, profit=10.0, time=1_700_000_000, comment="GRID_RECOVERY_B")
        H["positions"] = [base, b_leg]
        H["tick"] = (1.09800, 1.09800)
        strat_grid._smart_state[SYM] = {
            "base_ticket": 1, "base_time": base.time, "base_direction": "BUY", "base_equity": 10_000.0,
            "recovery_legs_opened": 1, "recovery_ticket": 2, "first_recovery_time": b_leg.time,
            "closed_leg_pnl": {}, "awaiting_c": False, "pending_exit": "",
        }
        strat_grid.execute_grid_entries()
        assert H["closes"] == [(2, "GRID_RECOVERY_FLIP_CLOSE_B")], H["closes"]
        c_orders = [o for o in H["orders"] if o["comment"] == "GRID_RECOVERY_C"]
        assert len(c_orders) == 1, H["orders"]
        assert c_orders[0]["type"] == 0, c_orders[0]
        assert c_orders[0]["volume"] <= 0.33, c_orders[0]
        assert strat_grid._smart_state[SYM]["recovery_legs_opened"] == 2
    finally:
        cleanup(path)


def test_legacy_mode_keeps_old_addon_callable():
    path = setup()
    try:
        config.SMART_RECOVERY_V1 = False
        H["positions"] = [FakePosition(1, SYM, 0, 0.20, 1.10000, profit=-40.0, time=1)]
        H["tick"] = (1.09800, 1.09800)
        strat_grid.execute_grid_entries()
        assert any(o["comment"] == "GRID_ADDON" for o in H["orders"]), H["orders"]
    finally:
        cleanup(path)


# ── Smart Recovery v1.1 tests (freeze docs/smart_recovery_v1_1_design_freeze.md) ──

def _fresh_lone_base(volume=0.20, profit=0.0):
    H["positions"] = [FakePosition(1, SYM, 0, volume, 1.10000, profit=profit,
                                   time=1_699_999_000, comment="GRID_BASE")]
    strat_grid._smart_state[SYM] = {
        "base_ticket": 1, "base_time": 1_699_999_000, "base_direction": "BUY",
        "base_equity": 10_000.0, "recovery_legs_opened": 0, "recovery_ticket": 0,
        "first_recovery_time": 0, "closed_leg_pnl": {}, "awaiting_c": False, "pending_exit": "",
    }


def test_t2_lone_base_vwap_partial_and_trail_armed():
    # T2 (freeze §B3): VWAP touch closes 50% (GRID_VWAP_PARTIAL), remainder stays
    # open and the trail is armed; no full-basket close at VWAP anymore.
    path = setup()
    try:
        _fresh_lone_base(volume=0.20, profit=30.0)
        # target = vwap + 0.5*ATR = 1.1010 ; bid above -> VWAP touch
        H["tick"] = (1.10120, 1.10120)
        strat_grid.manage_grid_positions()
        partials = [o for o in H["orders"] if o.get("comment") == "GRID_VWAP_PARTIAL"]
        assert len(partials) == 1, H["orders"]
        assert partials[0]["volume"] == 0.10, partials[0]
        assert partials[0]["type"] == 1, partials[0]  # SELL closes the BUY leg
        assert partials[0]["position"] == 1, partials[0]
        assert not H["closes"], H["closes"]           # remainder still open
        assert H["positions"] and H["positions"][0].volume == 0.10, H["positions"]
        lone = strat_grid._smart_state[SYM]["lone_base"]
        assert lone["partial_done"] is True and lone["trail_armed"] is True, lone
        assert any("[SMART BASE PARTIAL]" in m for m in H["logs"]), H["logs"]
    finally:
        cleanup(path)


def test_t3_trail_exit_closes_remainder():
    # T3 (freeze §B3): after the partial, the armed trail closes ALL remaining
    # volume at stop_level = max(BE+costs, peak - 0.40*peak).
    path = setup()
    try:
        _fresh_lone_base(volume=0.10, profit=40.0)  # post-partial remainder
        state = strat_grid._smart_state[SYM]
        state["lone_base"] = {"partial_done": True, "trail_armed": True, "peak_mfe": 100.0}
        # peak 100 -> stop = max(5, 60) = 60 ; floating 40 <= 60 -> exit
        H["tick"] = (1.09900, 1.09900)
        strat_grid.manage_grid_positions()
        assert sorted(H["closes"]) == [(1, "GRID_TRAIL_EXIT")], H["closes"]
        assert not H["positions"], H["positions"]
        assert any("[SMART BASE TRAIL]" in m for m in H["logs"]), H["logs"]
    finally:
        cleanup(path)


def test_t4_mfe_arm_without_vwap_then_trail_close():
    # T4 (freeze §B3): VWAP never touched but MFE >= 1.0R arms the trail on the
    # full size; a 40% retrace from the peak then closes at GRID_TRAIL_EXIT.
    path = setup()
    try:
        _fresh_lone_base(volume=0.20, profit=150.0)  # risk money = 100 -> 1.0R armed
        H["tick"] = (1.09900, 1.09900)               # below target 1.1010 -> no VWAP
        strat_grid.manage_grid_positions()
        lone = strat_grid._smart_state[SYM]["lone_base"]
        assert lone["trail_armed"] is True and lone["partial_done"] is False, lone
        assert lone["peak_mfe"] == 150.0, lone
        assert any("[SMART BASE TRAIL ARM]" in m for m in H["logs"]), H["logs"]
        # retrace: 85 <= 150 - 0.4*150 (=90) -> full close
        H["positions"][0].profit = 85.0
        strat_grid.manage_grid_positions()
        assert sorted(H["closes"]) == [(1, "GRID_TRAIL_EXIT")], H["closes"]
    finally:
        cleanup(path)


def test_t5_min_lot_fallback_full_close():
    # T5 (freeze §B3 min-lot branch, documented): 50% of a 0.01-lot BASE rounds
    # below the broker minimum -> documented fallback: full close at VWAP.
    path = setup()
    try:
        _fresh_lone_base(volume=0.01, profit=5.0)
        H["tick"] = (1.10120, 1.10120)
        strat_grid.manage_grid_positions()
        assert not [o for o in H["orders"] if o.get("comment") == "GRID_VWAP_PARTIAL"], H["orders"]
        assert sorted(H["closes"]) == [(1, "GRID_VWAP_TARGET")], H["closes"]
        assert any("min-lot fallback" in m for m in H["logs"]), H["logs"]
    finally:
        cleanup(path)


def test_t7_basket_peak_retrace_fires_below_cost_line():
    # T7 (freeze §B4 secondary): a multi-leg basket that floats +$4.5 (BE+costs
    # line is $5 -> BE cannot fire), peaks, then retraces 40% -> GRID_BASKET_PEAK_RETRACE.
    # Note the BE floor dominates at/above the cost line (freeze order 3 > 4):
    # the retrace exit is the below-cost lock band.
    path = setup()
    try:
        H["positions"] = [
            FakePosition(1, SYM, 0, 0.27, 1.10000, profit=-3.0, time=1_699_999_000, comment="GRID_BASE"),
            FakePosition(2, SYM, 1, 0.33, 1.09800, profit=7.5, time=1_700_000_000, comment="GRID_RECOVERY_B"),
        ]
        strat_grid._smart_state[SYM] = {
            "base_ticket": 1, "base_equity": 10_000.0, "base_direction": "BUY",
            "recovery_legs_opened": 1, "recovery_ticket": 2, "first_recovery_time": H["tick_time"],
            "closed_leg_pnl": {}, "awaiting_c": False, "pending_exit": "",
        }
        strat_grid.manage_grid_positions()  # cycle=+4.5 < 5 cost line -> peak armed, hold
        assert not H["closes"], H["closes"]
        assert strat_grid._smart_state[SYM]["basket_peak_mfe"] == 4.5, strat_grid._smart_state[SYM]
        # retrace to +2.6 <= 0.6*4.5 -> flatten both legs
        H["positions"][1].profit = 5.6
        strat_grid.manage_grid_positions()
        assert sorted(H["closes"]) == [
            (1, "GRID_BASKET_PEAK_RETRACE"), (2, "GRID_BASKET_PEAK_RETRACE"),
        ], H["closes"]
    finally:
        cleanup(path)


def test_t10_no_lone_base_rules_when_recovery_leg_open():
    # T10 (freeze §B3 scope): with a recovery leg open the lone-BASE half@VWAP /
    # trail must NOT run on the book — multi-leg holds (B4 handles exits).
    path = setup()
    try:
        H["positions"] = [
            FakePosition(1, SYM, 0, 0.27, 1.10000, profit=-30.0, time=1_699_999_000, comment="GRID_BASE"),
            FakePosition(2, SYM, 1, 0.33, 1.09800, profit=25.0, time=1_700_000_000, comment="GRID_RECOVERY_B"),
        ]
        strat_grid._smart_state[SYM] = {
            "base_ticket": 1, "base_equity": 10_000.0, "base_direction": "BUY",
            "recovery_legs_opened": 1, "recovery_ticket": 2, "first_recovery_time": H["tick_time"],
            "closed_leg_pnl": {}, "awaiting_c": False, "pending_exit": "",
        }
        H["tick"] = (1.10200, 1.10200)  # beyond the vwap+0.5*ATR target
        strat_grid.manage_grid_positions()
        assert not [o for o in H["orders"] if o.get("comment") in ("GRID_VWAP_PARTIAL",)], H["orders"]
        assert not H["closes"], H["closes"]
    finally:
        cleanup(path)


def test_t11_retire_log_throttled():
    # T11 (freeze §B1): the [RETIRE] line is emitted at most once per process
    # state — the second identical cycle is suppressed.
    path = setup()
    try:
        config.SYMBOLS = [SYM]
        config.RETIRED_SYMBOLS = [SYM]
        assert config.RETIRED_SYMBOLS == [SYM]
        strat_grid.execute_grid_entries()
        strat_grid.execute_grid_entries()
        retire_lines = [m for m in H["logs"] if "[RETIRE]" in m]
        assert len(retire_lines) == 1, retire_lines
        assert not H["orders"], H["orders"]
    finally:
        cleanup(path)


def test_t12_smart_trail_log_throttled_by_m15_bar():
    # T12 (observability only): while a lone-BASE remainder is trailed, exactly one
    # [SMART TRAIL] line per closed M15 bar id; a new bar id allows the next line;
    # a not-yet-armed book prints zero [SMART TRAIL] lines. No close in either case.
    path = setup()
    try:
        # --- armed book, same M15 bar twice -> one line ---
        _fresh_lone_base(volume=0.10, profit=90.0)
        state = strat_grid._smart_state[SYM]
        state["lone_base"] = {"partial_done": True, "trail_armed": True, "peak_mfe": 100.0}
        H["tick"] = (1.09900, 1.09900)  # floating 90 > stop 60 -> stays open
        H["m15"] = [{"time": 1_000}]
        strat_grid.manage_grid_positions()
        strat_grid.manage_grid_positions()
        trail_lines = [m for m in H["logs"] if "[SMART TRAIL]" in m]
        assert len(trail_lines) == 1, trail_lines
        assert "peak=$100.00" in trail_lines[0] and "stop=$60.00" in trail_lines[0], trail_lines[0]
        assert "partial=1" in trail_lines[0], trail_lines[0]
        assert not H["closes"], H["closes"]
        # --- new M15 bar -> second line allowed; still no trade action ---
        H["m15"] = [{"time": 1_015}]
        strat_grid.manage_grid_positions()
        trail_lines = [m for m in H["logs"] if "[SMART TRAIL]" in m]
        assert len(trail_lines) == 2, trail_lines
        assert not H["closes"] and not H["orders"], (H["closes"], H["orders"])
        # --- not armed -> zero [SMART TRAIL] lines ---
        H["logs"].clear()  # keep only emissions after this point
        _fresh_lone_base(volume=0.20, profit=10.0)  # peak 10 < 1.0R (=100) and no VWAP
        H["tick"] = (1.09800, 1.09800)
        strat_grid.manage_grid_positions()
        strat_grid.manage_grid_positions()
        assert not [m for m in H["logs"] if "[SMART TRAIL]" in m], H["logs"]
        assert not H["closes"], H["closes"]
    finally:
        cleanup(path)


# ── D1 lone-BASE chop loss gate (freeze docs/d1_chop_loss_gate_design_freeze.md) ──

def _set_entry_risk(ticket, amount):
    metrics_stub.trade_context[int(ticket)] = {"risk_amount": float(amount)}


def test_t13_chop_gate_fires_at_minus_075r():
    # D1: floating == -0.75 x stored entry risk (100) -> full close, D1 tag.
    path = setup()
    try:
        _fresh_lone_base(volume=0.20, profit=-75.0)
        _set_entry_risk(1, 100.0)
        H["tick"] = (1.09900, 1.09900)  # below VWAP target -> no partial
        strat_grid.manage_grid_positions()
        assert sorted(H["closes"]) == [(1, "GRID_CHOP_LOSS_075R")], H["closes"]
        assert not H["positions"], H["positions"]
        assert any("[SMART CHOP LOSS]" in m and "floating=$-75.00" in m
                   for m in H["logs"]), H["logs"]
    finally:
        cleanup(path)


def test_t14_chop_gate_does_not_fire_at_minus_074r():
    # D1 boundary: -0.74R stays open (strictly worse than -0.75R is required).
    path = setup()
    try:
        _fresh_lone_base(volume=0.20, profit=-74.0)
        _set_entry_risk(1, 100.0)
        H["tick"] = (1.09900, 1.09900)
        strat_grid.manage_grid_positions()
        assert not H["closes"], H["closes"]
        assert H["positions"], H["positions"]
        assert not [m for m in H["logs"] if "[SMART CHOP LOSS]" in m], H["logs"]
    finally:
        cleanup(path)


def test_t15_chop_gate_skips_when_recovery_leg_open():
    # D1 scope: a recovery book never reaches the gate; existing fuses only.
    path = setup()
    try:
        H["positions"] = [
            FakePosition(1, SYM, 0, 0.20, 1.10000, profit=-80.0,
                         time=1_699_999_000, comment="GRID_BASE"),
            FakePosition(2, SYM, 1, 0.10, 1.10100, profit=0.0,
                         time=1_700_000_000, comment="GRID_RECOVERY_B"),
        ]
        strat_grid._smart_state[SYM] = {
            "base_ticket": 1, "base_time": 1_699_999_000, "base_direction": "BUY",
            "base_equity": 10_000.0, "recovery_legs_opened": 1, "recovery_ticket": 2,
            "first_recovery_time": 1_700_000_000, "closed_leg_pnl": {},
            "awaiting_c": False, "pending_exit": "",
        }
        _set_entry_risk(1, 100.0)
        H["tick"] = (1.09900, 1.09900)
        strat_grid.manage_grid_positions()
        assert not [c for c in H["closes"] if c[1] == "GRID_CHOP_LOSS_075R"], H["closes"]
        assert H["positions"], H["positions"]
    finally:
        cleanup(path)


def test_t16_chop_gate_disabled_flag():
    # D1 flag off -> no flatten even at -1.50R (above the 2% equity fuse).
    path = setup()
    try:
        _fresh_lone_base(volume=0.20, profit=-150.0)
        _set_entry_risk(1, 100.0)
        config.CHOP_LOSS_GATE_ENABLED = False
        H["tick"] = (1.09900, 1.09900)
        strat_grid.manage_grid_positions()
        assert not H["closes"], H["closes"]
        assert H["positions"], H["positions"]
    finally:
        config.CHOP_LOSS_GATE_ENABLED = True
        cleanup(path)


def test_t17_chop_gate_missing_risk_skips_safely():
    # D1 risk source missing -> no crash, no close, throttled skip log.
    path = setup()
    try:
        _fresh_lone_base(volume=0.20, profit=-150.0)
        H["tick"] = (1.09900, 1.09900)
        strat_grid.manage_grid_positions()
        assert not H["closes"], H["closes"]
        assert H["positions"], H["positions"]
        assert any("no stored entry risk_amount" in m for m in H["logs"]), H["logs"]
    finally:
        cleanup(path)


def test_t18_adx_kill_precedes_chop_gate():
    # Precedence: ADX >= 35 kill wins when both are true; D1 does not log.
    path = setup()
    try:
        _fresh_lone_base(volume=0.20, profit=-150.0)
        _set_entry_risk(1, 100.0)
        H["adx"] = 36.0
        H["tick"] = (1.09900, 1.09900)
        strat_grid.manage_grid_positions()
        assert sorted(H["closes"]) == [(1, "GRID_KILL_ADX35")], H["closes"]
        assert not [m for m in H["logs"] if "[SMART CHOP LOSS]" in m], H["logs"]
    finally:
        cleanup(path)


def test_t19_chop_gate_does_not_block_vwap_partial():
    # Green path unchanged: VWAP partial still fires with risk context present.
    path = setup()
    try:
        _fresh_lone_base(volume=0.20, profit=30.0)
        _set_entry_risk(1, 100.0)
        H["tick"] = (1.10120, 1.10120)
        strat_grid.manage_grid_positions()
        partials = [o for o in H["orders"] if o.get("comment") == "GRID_VWAP_PARTIAL"]
        assert len(partials) == 1, H["orders"]
        assert not H["closes"], H["closes"]
    finally:
        cleanup(path)


# ── P0 robustness: broker airbag SL + news entry block (2026-12-13) ──────────

def test_t20_base_order_carries_airbag_sl_at_25r():
    # Airbag: SL = entry - 2.5 x (ATR_MULT_SL x H4 ATR) for a BUY. It must be far
    # outside D1 (-0.75R), never at the D1 level.
    path = setup()
    try:
        H["signals"] = {SYM: "BULLISH"}
        strat_grid.execute_grid_entries()
        assert len(H["orders"]) == 1, H["orders"]
        order = H["orders"][0]
        risk_distance = H["atr"] * config.ATR_MULT_SL
        assert order["sl"] == round(1.09800 - 2.5 * risk_distance, 5), order
        assert order["sl"] != round(1.09800 - 0.75 * risk_distance, 5), order
        assert any("[GRID BROKER_SL]" in m and "R_mult=2.5 airbag=1" in m
                   for m in H["logs"]), H["logs"]
    finally:
        cleanup(path)


def test_t21_recovery_leg_carries_airbag_sl():
    # Recovery B is a SELL on a BUY base -> SL above its entry, same 2.5R rule.
    path = setup()
    try:
        H["adx"] = 32.0
        H["m15"] = bars("AGAINST")
        H["positions"] = [FakePosition(1, SYM, 0, 0.27, 1.10000, profit=-54.0, time=1_699_999_000)]
        H["tick"] = (1.09800, 1.09800)
        strat_grid._smart_state[SYM] = {
            "base_ticket": 1, "base_time": 1_699_999_000, "base_direction": "BUY",
            "base_equity": 10_000.0, "recovery_legs_opened": 0, "recovery_ticket": 0,
            "first_recovery_time": 0, "closed_leg_pnl": {}, "awaiting_c": False, "pending_exit": "",
        }
        strat_grid.execute_grid_entries()
        orders = [o for o in H["orders"] if o["comment"] == "GRID_RECOVERY_B"]
        assert len(orders) == 1, H["orders"]
        risk_distance = H["atr"] * config.ATR_MULT_SL
        assert orders[0]["sl"] == round(1.09800 + 2.5 * risk_distance, 5), orders[0]
        assert any("[GRID BROKER_SL]" in m and "side=SELL" in m for m in H["logs"]), H["logs"]
    finally:
        cleanup(path)


def test_t22_news_block_skips_new_entries_only():
    path = setup()
    try:
        original = config.news_block_active
        config.news_block_active = lambda: (True, "TEST_WINDOW")
        try:
            H["signals"] = {SYM: "BULLISH"}
            strat_grid.execute_grid_entries()
        finally:
            config.news_block_active = original
        assert not H["orders"], H["orders"]
        assert any("[NEWS_BLOCK]" in m and "skip" in m for m in H["logs"]), H["logs"]
        # Open risk is NOT flattened by the news block.
        _fresh_lone_base(volume=0.20, profit=-150.0)
        _set_entry_risk(1, 100.0)
        H["tick"] = (1.09900, 1.09900)
        strat_grid.manage_grid_positions()
        assert not H["closes"] or all(c[1] != "NEWS_BLOCK" for c in H["closes"]), H["closes"]
    finally:
        cleanup(path)


def test_t23_news_window_pad_and_bounds():
    from datetime import datetime
    original = (config.NEWS_BLOCK_ENABLED, config.NEWS_BLOCK_WINDOWS_UTC, config.NEWS_BLOCK_PAD_MIN)
    try:
        config.NEWS_BLOCK_ENABLED = True
        config.NEWS_BLOCK_PAD_MIN = 45
        config.NEWS_BLOCK_WINDOWS_UTC = [("2026-12-16 19:00", "2026-12-16 19:00")]
        assert config.news_block_active(datetime(2026, 12, 16, 19, 0))[0] is True
        assert config.news_block_active(datetime(2026, 12, 16, 18, 20))[0] is True   # pad
        assert config.news_block_active(datetime(2026, 12, 16, 19, 44))[0] is True   # pad
        assert config.news_block_active(datetime(2026, 12, 16, 18, 14))[0] is False
        assert config.news_block_active(datetime(2026, 12, 16, 19, 46))[0] is False
        config.NEWS_BLOCK_ENABLED = False
        assert config.news_block_active(datetime(2026, 12, 16, 19, 0))[0] is False
    finally:
        config.NEWS_BLOCK_ENABLED, config.NEWS_BLOCK_WINDOWS_UTC, config.NEWS_BLOCK_PAD_MIN = original


TESTS = [
    test_config_and_base_sizing,
    test_state_classifier_against_with_chop,
    test_against_opens_opposite_b_at_adx_32,
    test_with_and_chop_skip_recovery,
    test_cap_fail_flattens_base,
    test_mixed_basket_be_exit_closes_every_leg,
    test_equity_fuse_closes_basket,
    test_adx_35_kills_even_if_recovery_is_green,
    test_time_fuse_closes_recovery_basket,
    test_time_stop_disabled_by_default_v1_1,
    test_adx_32_denies_base,
    test_adx_32_allows_against_recovery,
    test_c_closes_b_then_opens_recovery_sized_c,
    test_t2_lone_base_vwap_partial_and_trail_armed,
    test_t3_trail_exit_closes_remainder,
    test_t4_mfe_arm_without_vwap_then_trail_close,
    test_t5_min_lot_fallback_full_close,
    test_t7_basket_peak_retrace_fires_below_cost_line,
    test_t10_no_lone_base_rules_when_recovery_leg_open,
    test_t11_retire_log_throttled,
    test_t12_smart_trail_log_throttled_by_m15_bar,
    test_t13_chop_gate_fires_at_minus_075r,
    test_t14_chop_gate_does_not_fire_at_minus_074r,
    test_t15_chop_gate_skips_when_recovery_leg_open,
    test_t16_chop_gate_disabled_flag,
    test_t17_chop_gate_missing_risk_skips_safely,
    test_t18_adx_kill_precedes_chop_gate,
    test_t19_chop_gate_does_not_block_vwap_partial,
    test_t20_base_order_carries_airbag_sl_at_25r,
    test_t21_recovery_leg_carries_airbag_sl,
    test_t22_news_block_skips_new_entries_only,
    test_t23_news_window_pad_and_bounds,
    test_legacy_mode_keeps_old_addon_callable,
]


def main():
    failures = []
    for test in TESTS:
        try:
            test()
            print(f"PASS  {test.__name__}")
        except Exception as exc:  # noqa: BLE001 - show complete harness failures
            failures.append((test.__name__, f"{type(exc).__name__}: {exc}"))
            print(f"FAIL  {test.__name__}: {type(exc).__name__}: {exc}")
    print(f"\n{len(TESTS) - len(failures)}/{len(TESTS)} smart recovery checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
