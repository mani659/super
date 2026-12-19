"""
Offline verification for the grid-recovery-addon changeset (CAB standalone).

Runs strat_grid against a stub MetaTrader5 / shared_utils so the addon sizing,
the hard 2-leg ceiling, the risk-cap block, the retired-symbol gate and the
multi-leg BE+costs exit can be asserted without a terminal.

    cd cab && python test_grid_recovery.py

Exit code 0 == all checks passed. Nothing here touches a live terminal.
"""
import sys
import types
from types import SimpleNamespace

# ── MT5 constants used by strat_grid ─────────────────────────────────────────
ORDER_TYPE_BUY = 0
ORDER_TYPE_SELL = 1
TRADE_ACTION_DEAL = 1
ORDER_TIME_GTC = 0
TRADE_RETCODE_DONE = 10009
TIMEFRAME_H4 = 16388

# ── Harness state ────────────────────────────────────────────────────────────
H = {}


def reset_state():
    H.clear()
    H.update({
        "positions": [],
        "symbols": {},
        "tick": (1.10000, 1.10000),
        "adx": 20.0,
        "atr": 0.002,
        "equity": 10000.0,
        "balance": 10000.0,
        "orders": [],
        "closes": [],
        "signals": {},
        "bar_time": 1700000000,
        "logs": [],
    })
    # P0: keep legacy-path tests deterministic; news has its own cases below.
    config.NEWS_BLOCK_ENABLED = False
    config.NEWS_BLOCK_WINDOWS_UTC = []
    config._news_log_seen.clear()
    # H4 bar dedupe is per-process state; a new test starts with a fresh bar.
    for _key in list(strat_grid.last_h4_bar):
        strat_grid.last_h4_bar[_key] = None


class FakePosition:
    def __init__(self, ticket, symbol, type_, volume, price_open, profit=0.0, time=1):
        self.ticket = ticket
        self.symbol = symbol
        self.type = type_
        self.volume = volume
        self.price_open = price_open
        self.profit = profit
        self.time = time
        self.magic = 9995553


class FakeSymInfo:
    def __init__(self, point=0.00001, digits=5, spread=10):
        self.point = point
        self.digits = digits
        self.spread = spread
        self.visible = True
        self.volume_min = 0.01
        self.volume_step = 0.01
        self.volume_max = 100.0
        self.trade_tick_value = 1.0     # $1 per tick per 1.0 lot
        self.trade_tick_size = point    # => point_value = $1 per point per lot


# ── MetaTrader5 stub ─────────────────────────────────────────────────────────
mt5_stub = types.ModuleType("MetaTrader5")
mt5_stub.ORDER_TYPE_BUY = ORDER_TYPE_BUY
mt5_stub.ORDER_TYPE_SELL = ORDER_TYPE_SELL
mt5_stub.TRADE_ACTION_DEAL = TRADE_ACTION_DEAL
mt5_stub.ORDER_TIME_GTC = ORDER_TIME_GTC
mt5_stub.TRADE_RETCODE_DONE = TRADE_RETCODE_DONE
mt5_stub.TIMEFRAME_H4 = TIMEFRAME_H4


def _positions_get(*_a, **_k):
    return list(H["positions"])


def _symbol_info(sym):
    return H["symbols"].get(sym)


def _copy_rates(sym, timeframe, start, count):
    return [{"time": H["bar_time"], "tick_volume": 100}]


def _symbol_info_tick(_sym):
    bid, ask = H["tick"]
    return SimpleNamespace(bid=bid, ask=ask, time=0)


def _account_info():
    return SimpleNamespace(equity=H["equity"], balance=H["balance"])


def _order_send(req):
    H["orders"].append(dict(req))
    return SimpleNamespace(retcode=TRADE_RETCODE_DONE, order=100000 + len(H["orders"]), deal=1)


mt5_stub.positions_get = _positions_get
mt5_stub.symbol_info = _symbol_info
mt5_stub.copy_rates_from_pos = _copy_rates
mt5_stub.symbol_info_tick = _symbol_info_tick
mt5_stub.account_info = _account_info
mt5_stub.order_send = _order_send
mt5_stub.last_error = lambda: (0, "stub")


# ── shared_utils stub ────────────────────────────────────────────────────────
def _dynamic_lot(symbol, sl_dist, risk_pct=0.01):
    """Mirror of shared_utils.calculate_dynamic_lot against the stub account."""
    sym = H["symbols"].get(symbol)
    if sym is None or sl_dist <= 0:
        return sym.volume_min if sym else 0.01
    point_value = sym.trade_tick_value / (sym.trade_tick_size / sym.point)
    sl_points = sl_dist / sym.point
    if point_value <= 0 or sl_points <= 0:
        return sym.volume_min
    raw = (H["balance"] * risk_pct) / (sl_points * point_value)
    step = sym.volume_step
    lot = round(raw / step) * step
    return max(sym.volume_min, min(lot, sym.volume_max))


def _close_position(pos, reason, magic_number):
    H["closes"].append((pos.ticket, reason))
    return True


su_stub = types.ModuleType("shared_utils")
su_stub._get_filling_mode = lambda _sym: 0
su_stub.get_atr = lambda *_a, **_k: H["atr"]
su_stub.get_adx_directional = lambda *_a, **_k: (H["adx"], 20.0, 20.0)
su_stub.check_h4_inversion = lambda sym: H["signals"].get(sym)
su_stub.check_exhaustion_filter = lambda *_a, **_k: (False, "")
su_stub.check_smc_confluence = lambda *_a, **_k: (True, "")
su_stub._close_position = _close_position
su_stub.snapshot_ltf_context = lambda *_a, **_k: {}
su_stub.calculate_dynamic_lot = _dynamic_lot

# ── metrics stub ─────────────────────────────────────────────────────────────
metrics_stub = types.ModuleType("metrics")
metrics_stub.register_trade_context = lambda **_k: None
metrics_stub.log_structural_flip = lambda ticket, **_k: H["logs"].append(f"flip:{ticket}")


class _ListHandler:
    def __init__(self):
        self.records = []

    def __call__(self, msg):
        pass


class _Capture:
    """Minimal logging handler capturing formatted messages."""

    def __init__(self):
        import logging
        self.handler = logging.Handler()
        self.handler.emit = self._emit

    def _emit(self, record):
        try:
            H["logs"].append(record.getMessage())
        except Exception:
            pass


import logging  # noqa: E402

sys.modules["MetaTrader5"] = mt5_stub
sys.modules["shared_utils"] = su_stub
sys.modules["metrics"] = metrics_stub

import config  # noqa: E402
# This file is the legacy (pre-Smart-Recovery) regression suite: it pins the
# SMART_RECOVERY_V1 flag OFF so strat_grid dispatches the legacy same-direction
# recovery path it was written against. Flag-off behaviour must stay byte-identical.
config.SMART_RECOVERY_V1 = False
import strat_grid  # noqa: E402

_capture = _Capture()
strat_grid.logger.addHandler(_capture.handler)
strat_grid.logger.setLevel(logging.DEBUG)

EUR = "EURUSDm"
GBP = "GBPUSDm"


def setup_symbols(*names):
    H["symbols"] = {name: FakeSymInfo() for name in names}
    config.SYMBOLS = list(names)


# ── Tests ────────────────────────────────────────────────────────────────────
def test_config_invariants():
    assert config.ENABLE_CONTINUATION is False, "Continuation must stay disabled"
    assert set(config.RETIRED_SYMBOLS) == {"GBPUSDm", "USDJPYm", "EURGBPm"}
    assert config.GRID_MAX_LEGS == 2
    assert config.GRID_ADDON_MAX_UNITS == 2.0
    assert config.GRID_COST_EXIT_USD_FLOOR == 5.0
    assert config.GRID_COST_EXIT_PER_LEG_USD == 2.0
    assert config.GRID_COST_BUFFER_USD_FLOOR == 5.0
    assert config.GRID_RECOVERY_DIST_ATR == 0.25
    # Broker airbag: deeper than D1 (0.75R) and the recovery band; never 0.75/1.0R.
    assert config.GRID_BROKER_SL_R >= 2.5
    assert config.NEWS_BLOCK_PAD_MIN == 45


def test_single_leg_base_entry_still_fires():
    reset_state()
    setup_symbols(EUR)
    H["signals"] = {EUR: "BULLISH"}
    strat_grid.execute_grid_entries()
    assert len(H["orders"]) == 1, H["orders"]
    assert H["orders"][0]["comment"] == "GRID_BASE"
    assert abs(H["orders"][0]["volume"] - 0.2) < 1e-9, H["orders"][0]["volume"]


def test_recovery_addon_sizing():
    reset_state()
    setup_symbols(EUR)
    # BASE: 0.2 lot buy @ 1.10000. Price 0.002 (1 ATR) lower -> addon trigger.
    # base open loss = 0.002/0.00001 * $1 * 0.2 = $40
    # need = 40 + max(5, 5%*40=2) = $45 ; recovery dist = max(0.001, 0.0005) = 0.001
    # raw = 45 / (0.001 * 100000) = 0.45 lots ; unit = 0.2 -> clamp to 2x = 0.40
    H["positions"] = [FakePosition(1, EUR, ORDER_TYPE_BUY, 0.2, 1.10000, profit=-40.0, time=1)]
    H["tick"] = (1.09800, 1.09800)
    strat_grid.execute_grid_entries()

    assert len(H["orders"]) == 1, H["orders"]
    order = H["orders"][0]
    assert order["comment"] == "GRID_ADDON"
    assert abs(order["volume"] - 0.40) < 1e-9, order["volume"]
    rec = [m for m in H["logs"] if "[GRID ADDON RECOVERY]" in m]
    assert rec, H["logs"]
    assert "final_lot=0.40" in rec[0], rec[0]
    assert "base_loss=$40.00" in rec[0], rec[0]
    assert "cap_ok=True" in rec[0], rec[0]


def test_addon_above_2x_unit_is_capped_not_oversized():
    reset_state()
    setup_symbols(EUR)
    # 3 ATR adverse -> raw lot far above 2x unit; must still clamp at 2x unit.
    H["positions"] = [FakePosition(1, EUR, ORDER_TYPE_BUY, 0.2, 1.10000, profit=-120.0, time=1)]
    H["tick"] = (1.09400, 1.09400)  # 0.006 adverse = 3 ATR
    strat_grid.execute_grid_entries()
    addons = [o for o in H["orders"] if o["comment"] == "GRID_ADDON"]
    assert len(addons) == 1, H["orders"]
    assert addons[0]["volume"] <= 0.40 + 1e-9, addons[0]["volume"]
    assert addons[0]["volume"] >= 0.20 - 1e-9, addons[0]["volume"]


def test_hard_max_two_legs():
    reset_state()
    setup_symbols(EUR)
    H["positions"] = [
        FakePosition(1, EUR, ORDER_TYPE_BUY, 0.2, 1.10000, profit=-60.0, time=1),
        FakePosition(2, EUR, ORDER_TYPE_BUY, 0.4, 1.09800, profit=10.0, time=2),
    ]
    H["tick"] = (1.09000, 1.09000)  # far beyond spacing
    strat_grid.execute_grid_entries()
    assert not H["orders"], H["orders"]
    assert not [m for m in H["logs"] if "GRID ADDON RECOVERY" in m], H["logs"]


def test_addon_blocked_by_basket_risk_cap():
    reset_state()
    setup_symbols(EUR)
    H["equity"] = 1000.0   # cap = $30 -> basket risk (0.2 + 0.4) * $500 = $300
    H["balance"] = 1000.0
    H["positions"] = [FakePosition(1, EUR, ORDER_TYPE_BUY, 0.1, 1.10000, profit=-20.0, time=1)]
    H["tick"] = (1.09800, 1.09800)
    strat_grid.execute_grid_entries()
    assert not H["orders"], H["orders"]
    assert [m for m in H["logs"] if "GRID ADDON BLOCKED" in m], H["logs"]
    rec = [m for m in H["logs"] if "[GRID ADDON RECOVERY]" in m]
    assert rec and "cap_ok=False" in rec[0], rec


def test_addon_blocked_when_adx_gate_closed():
    reset_state()
    setup_symbols(EUR)
    H["adx"] = 31.0
    H["positions"] = [FakePosition(1, EUR, ORDER_TYPE_BUY, 0.2, 1.10000, profit=-40.0, time=1)]
    H["tick"] = (1.09800, 1.09800)
    strat_grid.execute_grid_entries()
    assert not H["orders"], H["orders"]
    assert not [m for m in H["logs"] if "GRID ADDON RECOVERY" in m], H["logs"]


def test_retired_symbol_skipped():
    reset_state()
    setup_symbols(GBP)
    H["signals"] = {GBP: "BULLISH"}
    strat_grid.execute_grid_entries()
    assert not H["orders"], H["orders"]
    assert [m for m in H["logs"] if "[RETIRE]" in m], H["logs"]


def test_single_leg_harvest_unchanged():
    reset_state()
    setup_symbols(EUR)
    H["positions"] = [FakePosition(1, EUR, ORDER_TYPE_BUY, 0.2, 1.10000, profit=0.0, time=1)]
    # target = vwap + 0.5*ATR = 1.1010 ; bid below -> hold
    H["tick"] = (1.10050, 1.10050)
    strat_grid.manage_grid_positions()
    assert not H["closes"], H["closes"]
    # bid at/above target -> VWAP harvest as before
    H["tick"] = (1.10120, 1.10120)
    strat_grid.manage_grid_positions()
    assert H["closes"] == [(1, "GRID_VWAP_TARGET")], H["closes"]


def test_multi_leg_exits_at_be_plus_costs():
    reset_state()
    setup_symbols(EUR)
    H["positions"] = [
        FakePosition(1, EUR, ORDER_TYPE_BUY, 0.2, 1.10000, profit=-30.0, time=1),
        FakePosition(2, EUR, ORDER_TYPE_BUY, 0.4, 1.09800, profit=36.0, time=2),
    ]
    # Price is BELOW the vwap +/- 0.5 ATR target, so an ATR-target exit cannot fire.
    H["tick"] = (1.09000, 1.09000)
    strat_grid.manage_grid_positions()
    assert sorted(H["closes"]) == [(1, "GRID_BE_RECOVERY"), (2, "GRID_BE_RECOVERY")], H["closes"]
    assert [m for m in H["logs"] if "BE+costs exit" in m], H["logs"]


def test_multi_leg_holds_below_vwap():
    reset_state()
    setup_symbols(EUR)
    H["positions"] = [
        FakePosition(1, EUR, ORDER_TYPE_BUY, 0.2, 1.10000, profit=-6.0, time=1),
        FakePosition(2, EUR, ORDER_TYPE_BUY, 0.4, 1.09800, profit=8.0, time=2),
    ]
    # vwap = 1.098666..., bid below it and basket P/L ($2) below the $5 cost line.
    H["tick"] = (1.09500, 1.09500)
    strat_grid.manage_grid_positions()
    assert not H["closes"], H["closes"]


def test_multi_leg_closes_at_vwap_touch_when_square():
    reset_state()
    setup_symbols(EUR)
    H["positions"] = [
        FakePosition(1, EUR, ORDER_TYPE_BUY, 0.2, 1.10000, profit=-1.0, time=1),
        FakePosition(2, EUR, ORDER_TYPE_BUY, 0.4, 1.09800, profit=3.0, time=2),
    ]
    H["tick"] = (1.09870, 1.09870)  # just through vwap (1.098666), far short of 0.5 ATR
    strat_grid.manage_grid_positions()
    assert sorted(H["closes"]) == [(1, "GRID_BE_RECOVERY"), (2, "GRID_BE_RECOVERY")], H["closes"]
    assert [m for m in H["logs"] if "VWAP touch" in m], H["logs"]


def test_adx35_kill_still_first():
    reset_state()
    setup_symbols(EUR)
    H["adx"] = 40.0
    H["positions"] = [
        FakePosition(1, EUR, ORDER_TYPE_BUY, 0.2, 1.10000, profit=50.0, time=1),
        FakePosition(2, EUR, ORDER_TYPE_BUY, 0.4, 1.09800, profit=60.0, time=2),
    ]
    H["tick"] = (1.10000, 1.10000)
    strat_grid.manage_grid_positions()
    assert sorted(H["closes"]) == [(1, "GRID_KILL_ADX35"), (2, "GRID_KILL_ADX35")], H["closes"]


def test_base_entry_carries_airbag_sl():
    reset_state()
    setup_symbols(EUR)
    H["signals"] = {EUR: "BULLISH"}
    strat_grid.execute_grid_entries()
    assert len(H["orders"]) == 1, H["orders"]
    order = H["orders"][0]
    risk_distance = H["atr"] * config.ATR_MULT_SL   # 0.005
    assert order["sl"] == round(1.10000 - 2.5 * risk_distance, 5), order
    assert order["sl"] != round(1.10000 - 0.75 * risk_distance, 5), order
    assert [m for m in H["logs"] if "[GRID BROKER_SL]" in m and "airbag=1" in m], H["logs"]


def test_addon_entry_carries_airbag_sl():
    reset_state()
    setup_symbols(EUR)
    H["positions"] = [FakePosition(1, EUR, ORDER_TYPE_BUY, 0.2, 1.10000, profit=-40.0, time=1)]
    H["tick"] = (1.09800, 1.09800)
    strat_grid.execute_grid_entries()
    addons = [o for o in H["orders"] if o["comment"] == "GRID_ADDON"]
    assert len(addons) == 1, H["orders"]
    risk_distance = H["atr"] * config.ATR_MULT_SL
    assert addons[0]["sl"] == round(1.09800 - 2.5 * risk_distance, 5), addons[0]


def test_news_block_skips_new_entries_only():
    reset_state()
    setup_symbols(EUR)
    H["signals"] = {EUR: "BULLISH"}
    original = config.news_block_active
    config.news_block_active = lambda: (True, "TEST_WINDOW")
    try:
        strat_grid.execute_grid_entries()
    finally:
        config.news_block_active = original
    assert not H["orders"], H["orders"]
    assert [m for m in H["logs"] if "[NEWS_BLOCK]" in m], H["logs"]
    # Manage path is unaffected: an open book is not flattened for news.
    H["positions"] = [FakePosition(1, EUR, ORDER_TYPE_BUY, 0.2, 1.10000, profit=-10.0, time=1)]
    H["tick"] = (1.10050, 1.10050)
    strat_grid.manage_grid_positions()
    assert not H["closes"], H["closes"]


def test_syntax_of_touched_modules():
    import pathlib
    for name in ("strat_grid.py", "strat_inversion.py", "strat_continuation.py", "config.py"):
        src = pathlib.Path(__file__).with_name(name).read_text(encoding="utf-8")
        compile(src, name, "exec")


TESTS = [
    test_config_invariants,
    test_syntax_of_touched_modules,
    test_single_leg_base_entry_still_fires,
    test_recovery_addon_sizing,
    test_addon_above_2x_unit_is_capped_not_oversized,
    test_hard_max_two_legs,
    test_addon_blocked_by_basket_risk_cap,
    test_addon_blocked_when_adx_gate_closed,
    test_retired_symbol_skipped,
    test_single_leg_harvest_unchanged,
    test_multi_leg_exits_at_be_plus_costs,
    test_multi_leg_holds_below_vwap,
    test_multi_leg_closes_at_vwap_touch_when_square,
    test_adx35_kill_still_first,
    test_base_entry_carries_airbag_sl,
    test_addon_entry_carries_airbag_sl,
    test_news_block_skips_new_entries_only,
]


def main():
    failures = []
    for test in TESTS:
        try:
            test()
            print(f"PASS  {test.__name__}")
        except AssertionError as exc:
            failures.append((test.__name__, str(exc)))
            print(f"FAIL  {test.__name__}: {exc}")
        except Exception as exc:  # noqa: BLE001 - surface any harness error
            failures.append((test.__name__, f"{type(exc).__name__}: {exc}"))
            print(f"ERROR {test.__name__}: {type(exc).__name__}: {exc}")

    print()
    if failures:
        print(f"{len(failures)} of {len(TESTS)} checks FAILED")
        return 1
    print(f"All {len(TESTS)} checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
