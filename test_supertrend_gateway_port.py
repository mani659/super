"""
test_supertrend_gateway_port.py
================================
Task: pu-st-port verification
Verifies that core/supertrend_bot.py correctly routes all MT5 API
calls through the gateway when one is provided, and falls back to
raw mt5 in standalone mode. No MT5 terminal required.
Run: python test_supertrend_gateway_port.py
"""

import sys
import unittest
from unittest.mock import MagicMock, call, patch

# ── Mock heavy dependencies before importing ──────────────────────────────────
def _make_mt5_mock():
    m = MagicMock()
    m.TIMEFRAME_M30  = 16408
    m.TIMEFRAME_M1   = 1
    m.TIMEFRAME_M15  = 900
    m.TIMEFRAME_H1   = 3600
    m.TIMEFRAME_H4   = 16388
    m.ORDER_TYPE_BUY  = 0
    m.ORDER_TYPE_SELL = 1
    m.TRADE_ACTION_DEAL  = 1
    m.TRADE_ACTION_SLTP  = 6
    m.ORDER_TIME_GTC     = 0
    m.ORDER_FILLING_IOC  = 1
    m.TRADE_RETCODE_DONE = 10009
    return m

mt5_mock = _make_mt5_mock()
sys.modules["MetaTrader5"] = mt5_mock
sys.modules["talib"]        = MagicMock()
sys.modules["sklearn"]            = MagicMock()
sys.modules["sklearn.cluster"]    = MagicMock()

from core.supertrend_bot import SuperTrendBot, Config, MultiPairRunner  # noqa: E402


def _make_gateway():
    """Return a fresh MagicMock gateway with sensible defaults."""
    gw = MagicMock()
    # account_info
    acc = MagicMock()
    acc.balance  = 10_000.0
    acc.equity   = 10_000.0
    gw.account_info.return_value = acc
    # symbol_info
    sym = MagicMock()
    sym.point             = 0.00001
    sym.trade_tick_size   = 0.00001
    sym.trade_tick_value  = 1.0
    sym.volume_min        = 0.01
    sym.volume_max        = 100.0
    sym.volume_step       = 0.01
    sym.digits            = 5
    sym.trade_stops_level = 0
    sym.trade_tick_size   = 0.00001
    gw.symbol_info.return_value = sym
    # symbol_info_tick
    tick = MagicMock()
    tick.bid = 1.08500
    tick.ask = 1.08510
    gw.symbol_info_tick.return_value = tick
    # positions_get
    gw.positions_get.return_value = ()
    # copy_rates_from_pos — return None so get_data exits early (we just
    # care that the call went to gateway, not that it returns real data)
    gw.copy_rates_from_pos.return_value = None
    # terminal_info
    gw.terminal_info.return_value = MagicMock()
    return gw


def _make_bot(gateway=None):
    cfg = Config(symbol="EURUSDm", magic_number=101234)
    bot = SuperTrendBot(cfg, gateway=gateway)
    bot.is_connected = True
    return bot


class TestSupertrendGatewayPort(unittest.TestCase):

    # ── T1: _api returns gateway when one is provided ─────────────────────────
    def test_01_api_returns_gateway(self):
        gw  = MagicMock()
        bot = _make_bot(gateway=gw)
        self.assertIs(bot._api, gw)
        print("T01 PASS  _api returns gateway when provided")

    # ── T2: _api returns raw mt5 when no gateway ──────────────────────────────
    def test_02_api_falls_back_to_mt5(self):
        import MetaTrader5 as mt5
        bot = _make_bot(gateway=None)
        self.assertIs(bot._api, mt5)
        print("T02 PASS  _api falls back to raw mt5 in standalone mode")

    # ── T3: get_data calls gateway.copy_rates_from_pos, not mt5 ──────────────
    def test_03_get_data_uses_gateway(self):
        gw = _make_gateway()
        bot = _make_bot(gateway=gw)
        mt5_mock.copy_rates_from_pos.reset_mock()
        bot.get_data(bars=100)
        gw.copy_rates_from_pos.assert_called_once()
        mt5_mock.copy_rates_from_pos.assert_not_called()
        print("T03 PASS  get_data routes through gateway.copy_rates_from_pos")

    # ── T4: _get_market_regime calls gateway for M1 data ─────────────────────
    def test_04_regime_uses_gateway(self):
        # OBSOLETE: _get_market_regime now reads from KnowledgeRegister (Layer 0)
        # instead of calling copy_rates_from_pos directly.
        pass

    # ── T5: calculate_position_size calls gateway.account_info ───────────────
    def test_05_position_size_uses_gateway_account(self):
        gw = _make_gateway()
        bot = _make_bot(gateway=gw)
        mt5_mock.account_info.reset_mock()
        bot.calculate_position_size(stop_loss_points=50)
        gw.account_info.assert_called()
        mt5_mock.account_info.assert_not_called()
        print("T05 PASS  calculate_position_size uses gateway.account_info")

    # ── T6: calculate_position_size calls gateway.symbol_info ────────────────
    def test_06_position_size_uses_gateway_symbol(self):
        gw = _make_gateway()
        bot = _make_bot(gateway=gw)
        mt5_mock.symbol_info.reset_mock()
        bot.calculate_position_size(stop_loss_points=50)
        gw.symbol_info.assert_called()
        mt5_mock.symbol_info.assert_not_called()
        print("T06 PASS  calculate_position_size uses gateway.symbol_info")

    # ── T7: _get_m15_atr calls gateway for M15 data ───────────────────────────
    def test_07_m15_atr_uses_gateway(self):
        gw = _make_gateway()
        bot = _make_bot(gateway=gw)
        mt5_mock.copy_rates_from_pos.reset_mock()
        bot._get_m15_atr()
        gw.copy_rates_from_pos.assert_called()
        mt5_mock.copy_rates_from_pos.assert_not_called()
        print("T07 PASS  _get_m15_atr routes through gateway")

    # ── T8: manage_open_positions calls gateway.positions_get ─────────────────
    def test_08_manage_positions_uses_gateway(self):
        gw  = _make_gateway()
        gw.positions_get.return_value = ()
        bot = _make_bot(gateway=gw)
        mt5_mock.positions_get.reset_mock()
        # Needs supertrends + regime data to run; pass minimal stubs
        import pandas as pd, numpy as np
        df = pd.DataFrame({
            "open": [1.085]*50, "high": [1.086]*50,
            "low":  [1.084]*50, "close":[1.0851]*50,
            "tick_volume":[1000]*50, "atr":[0.001]*50,
            "volume_ma":[900]*50,
        })
        supertrends = {1.5: MagicMock(**{"trend": pd.Series([1]*50),
                                         "output": pd.Series([1.084]*50)})}
        regime = {"regime":"STABLE","reason":"test","scores":{"adx_rank":50,"atr_rank":50},"atr_raw":0.001}
        bot.manage_open_positions(df, supertrends, 1.5, regime)
        gw.positions_get.assert_called()
        mt5_mock.positions_get.assert_not_called()
        print("T08 PASS  manage_open_positions uses gateway.positions_get")

    # ── T9: standalone mode (gateway=None) still calls raw mt5 ───────────────
    def test_09_standalone_calls_raw_mt5(self):
        bot = _make_bot(gateway=None)
        mt5_mock.copy_rates_from_pos.reset_mock()
        mt5_mock.copy_rates_from_pos.return_value = None
        bot.get_data(bars=50)
        mt5_mock.copy_rates_from_pos.assert_called()
        print("T09 PASS  standalone mode calls raw mt5 (backward compat)")

    # ── T10: no raw mt5 method calls in patched source ────────────────────────
    def test_10_no_raw_mt5_calls_in_source(self):
        """
        Static check: the patched .py file must have zero raw mt5 method
        calls in the SuperTrendBot / MultiPairRunner class bodies.
        Allowed to remain: mt5.initialize, mt5.login, mt5.shutdown,
        mt5.last_error (standalone infrastructure).
        """
        src = open("core/supertrend_bot.py").read()
        # These must be ZERO after patching
        forbidden = [
            "mt5.account_info()",
            "mt5.symbol_info(",
            "mt5.symbol_info_tick(",
            "mt5.copy_rates_from_pos(",
            "mt5.positions_get(",
            "mt5.order_send(",
            "mt5.terminal_info()",
        ]
        failures = [(t, src.count(t)) for t in forbidden if src.count(t) > 0]
        self.assertEqual(failures, [],
            f"Raw mt5 calls still present: {failures}")
        print("T10 PASS  Static check: zero raw mt5 method calls in source")

    # ── T11: MultiPairRunner._api property exists ─────────────────────────────
    def test_11_runner_has_api_property(self):
        gw = _make_gateway()
        bot = _make_bot(gateway=gw)
        runner = MultiPairRunner(bots=[bot], gateway=gw)
        self.assertIs(runner._api, gw)
        print("T11 PASS  MultiPairRunner._api returns gateway")

    # ── T12: MultiPairRunner standalone still works ───────────────────────────
    def test_12_runner_standalone(self):
        import MetaTrader5 as mt5
        bot = _make_bot(gateway=None)
        runner = MultiPairRunner(bots=[bot])  # no gateway
        self.assertIs(runner._api, mt5)
        print("T12 PASS  MultiPairRunner standalone falls back to raw mt5")

    # ── T13: DECAYING counter gated on distinct M30 bars (W12-T1) ─────────
    def test_13_decaying_counter_bar_gated(self):
        """W12-T1: bars_in_decaying increments once per distinct M30 bar,
        not once per 30s management cycle. Synthetic df, no MT5."""
        import pandas as pd
        from datetime import datetime, timedelta
        from core.supertrend_bot import TradeContext

        def _df(bar_time):
            idx = pd.date_range(bar_time, periods=50, freq="30min")
            return pd.DataFrame({
                "open": [1.085] * 50, "high": [1.086] * 50,
                "low": [1.084] * 50, "close": [1.0851] * 50,
                "tick_volume": [1000] * 50, "atr": [0.001] * 50,
                "volume_ma": [900] * 50,
            }, index=idx)

        def _pos():
            p = MagicMock()
            p.ticket = 777001
            p.magic = 101234
            p.type = 0
            p.price_open = 1.08500
            p.sl = 1.08400
            p.tp = 0.0
            p.profit = -1.0
            return p

        def _ctx():
            return TradeContext(
                ticket=777001, direction=1,
                entry_price=1.08500, entry_sl=1.08400, entry_tp=0.0,
                entry_time=datetime(2026, 9, 1), entry_bar_time=datetime(2026, 9, 1),
                entry_st_factor=1.5, entry_st_line=1.084,
                entry_regime="STABLE", entry_adx_rank=50, entry_atr_rank=50,
                entry_cluster_agreement=1, entry_total_factors=1,
                entry_volume_ratio=1.0, entry_atr=0.001)

        def _bot_with(states):
            gw = _make_gateway()
            gw.positions_get.return_value = [_pos()]
            bot = _make_bot(gateway=gw)
            bot._compute_signal_integrity = MagicMock(return_value=0.40)
            bot._compute_efficiency_ratio = MagicMock(return_value=0.50)
            bot._modify_sl = MagicMock()
            bot._try_partial_close = MagicMock()
            bot._resolve_proposed_sl = MagicMock(return_value=(None, ""))
            bot._close_position = MagicMock(return_value=True)
            bot._evaluate_state = MagicMock(side_effect=list(states))
            bot.trade_contexts[777001] = _ctx()
            regime = {"regime": "STABLE", "reason": "test",
                      "scores": {"adx_rank": 50, "atr_rank": 50},
                      "atr_raw": 0.001}
            st = {1.5: {"trend": pd.Series([0] * 50),
                        "output": pd.Series([1.084] * 50)}}
            return bot, regime, st

        t0 = datetime(2026, 9, 2, 12, 0, 0)

        # a) 3 evaluations on the SAME bar -> counter == 1, no close
        bot, regime, st = _bot_with(["DECAYING"] * 6)
        df = _df(t0)
        for _ in range(3):
            bot.manage_open_positions(df, st, 1.5, regime)
        ctx = bot.trade_contexts[777001]
        self.assertEqual(ctx.bars_in_decaying, 1)
        self.assertEqual(ctx.last_decay_bar_time, df.index[-1])
        bot._close_position.assert_not_called()

        # b) next bar -> 2, next -> 3, next -> 4 and close requested
        for k in (1, 2, 3):
            bot.manage_open_positions(
                _df(t0 + timedelta(minutes=30 * k)), st, 1.5, regime)
        ctx = bot.trade_contexts[777001]
        self.assertEqual(ctx.bars_in_decaying, 4)
        bot._close_position.assert_called_once()
        reason = bot._close_position.call_args[0][1]
        self.assertIn("DECAYING_TIMEOUT", reason)

        # c) CONFIRMED between resets the counter to 0
        bot2, regime2, st2 = _bot_with(["DECAYING", "CONFIRMED", "DECAYING"])
        df2 = _df(t0)
        for _ in range(2):
            bot2.manage_open_positions(df2, st2, 1.5, regime2)
        ctx2 = bot2.trade_contexts[777001]
        self.assertEqual(ctx2.bars_in_decaying, 0)
        self.assertIsNone(ctx2.last_decay_bar_time)
        bot2.manage_open_positions(df2, st2, 1.5, regime2)
        self.assertEqual(bot2.trade_contexts[777001].bars_in_decaying, 1)
        bot2._close_position.assert_not_called()

        bot2._close_position.assert_not_called()

        # d) rebuilt context initialises last_decay_bar_time to None
        fresh = _ctx()
        self.assertIsNone(fresh.last_decay_bar_time)
        bot3, regime3, st3 = _bot_with(["DECAYING"])
        # no pre-seed: exercise the context-recovery path
        bot3.manage_open_positions(_df(t0), st3, 1.5, regime3)
        ctx3 = bot3.trade_contexts[777001]
        self.assertEqual(ctx3.bars_in_decaying, 1)
        self.assertEqual(ctx3.last_decay_bar_time, _df(t0).index[-1])
        print("T13 PASS  DECAYING counter gated on distinct M30 bars")

    # ── T14: per-symbol entry allowlist (W12-T5) ────────────────────────────
    def test_14_entry_allowlist_blocks_entry_not_manage(self):
        """W12-T5: _entry_allowed=False blocks new entries in run_cycle
        but manage_open_positions still evaluates open positions.
        Differential design: identical setup, only the flag differs."""
        import pandas as pd
        import unittest.mock as mock
        from datetime import datetime

        def _df():
            idx = pd.date_range(datetime(2026, 9, 2, 12), periods=250,
                                freq="30min")
            return pd.DataFrame({
                "open": [1.085] * 250, "high": [1.086] * 250,
                "low": [1.084] * 250, "close": [1.0851] * 250,
                "tick_volume": [1000] * 250, "atr": [0.001] * 250,
                "volume_ma": [900] * 250,
            }, index=idx)

        def _st():
            return {1.5: {"trend": pd.Series([1] * 250),
                          "output": pd.Series([1.084] * 250)}}

        regime = {"regime": "STABLE", "reason": "test",
                  "scores": {"adx_rank": 50, "atr_rank": 50},
                  "atr_raw": 0.001}

        def _run(allowed, with_position):
            gw = _make_gateway()
            bot = _make_bot(gateway=gw)
            if allowed is not None:
                bot._entry_allowed = allowed
            bot.get_data = MagicMock(return_value=_df())
            bot._get_supertrends_cached = MagicMock(
                return_value=(_st(), 1.5))
            bot._get_market_regime = MagicMock(return_value=regime)
            bot._is_session_allowed = MagicMock(return_value=True)
            bot._compute_conviction_score = MagicMock(return_value=55.0)
            bot._get_m15_atr = MagicMock(return_value=0.001)
            bot._compute_signal_integrity = MagicMock(return_value=0.50)
            bot._compute_efficiency_ratio = MagicMock(return_value=0.50)
            bot._get_dynamic_incubation = MagicMock(return_value=2)
            bot.generate_signal = MagicMock(return_value=1)
            bot.place_order = MagicMock(return_value=999001)
            bot._evaluate_state = MagicMock(return_value="CONFIRMED")
            bot._modify_sl = MagicMock()
            bot._try_partial_close = MagicMock()
            bot._resolve_proposed_sl = MagicMock(return_value=(None, ""))
            if with_position:
                pos = MagicMock()
                pos.ticket = 777002
                pos.magic = 101234
                pos.type = 0
                pos.price_open = 1.08500
                pos.price_current = 1.08510
                pos.sl = 1.08400
                pos.tp = 0.0
                pos.profit = 1.0
                pos.time = 1720000000
                gw.positions_get.return_value = [pos]
            else:
                gw.positions_get.return_value = ()
            with mock.patch("core.knowledge_register.KnowledgeRegister") as kr_cls:
                kr = kr_cls.return_value
                kr.is_entry_invalidated.return_value = (False, "")
                kr.check_portfolio_entry_allowed.return_value = (True, "")
                kr.get_market_state.return_value = None
                with mock.patch("core.supertrend_bot.write_trade_event",
                                create=True) as _wte:
                    n = bot.run_cycle()
            return bot, n

        # A1: default (no flag attribute) + signal -> entry fires
        bot, n = _run(None, with_position=False)
        self.assertFalse(hasattr(bot, "_entry_allowed"))
        bot.place_order.assert_called_once()
        self.assertEqual(n, 1)

        # A2: excluded symbol + signal -> no entry
        bot, n = _run(False, with_position=False)
        bot.place_order.assert_not_called()
        self.assertEqual(n, 0)

        # B: excluded symbol + open position -> management still evaluates
        bot, n = _run(False, with_position=True)
        bot._evaluate_state.assert_called()
        bot.place_order.assert_not_called()
        print("T14 PASS  allowlist blocks entry, management still runs")


if __name__ == "__main__":
    print("=" * 60)
    print("SuperTrend gateway port verification")
    print("=" * 60)
    loader = unittest.TestLoader()
    loader.sortTestMethodsUsing = None
    suite  = loader.loadTestsFromTestCase(TestSupertrendGatewayPort)
    result = unittest.TextTestRunner(verbosity=0).run(suite)
    print("=" * 60)
    if result.wasSuccessful():
        print(f"ALL {result.testsRun}/14 PASS — pu-st-port + W12-T1/T5 complete")
    else:
        n_fail = len(result.failures) + len(result.errors)
        print(f"{n_fail} FAILURE(S) — fix before proceeding")
    print("=" * 60)
