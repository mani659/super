"""
test_cab_gateway_port.py
=========================
Task: pu-cab-port verification
Run from Super\ folder:  python test_cab_gateway_port.py
No MT5 terminal required.
"""

import sys
import unittest
from unittest.mock import MagicMock
from pathlib import Path

# ── Mock MetaTrader5 before any imports ───────────────────────────────────────
mt5_mock = MagicMock()
mt5_mock.TIMEFRAME_M1  = 1
mt5_mock.TIMEFRAME_M15 = 900
mt5_mock.TRADE_RETCODE_DONE = 10009
mt5_mock.TRADE_ACTION_DEAL  = 1
mt5_mock.TRADE_ACTION_SLTP  = 6
mt5_mock.ORDER_TYPE_BUY     = 0
mt5_mock.ORDER_TYPE_SELL    = 1
mt5_mock.ORDER_TIME_GTC     = 0
mt5_mock.ORDER_FILLING_IOC  = 1
sys.modules["MetaTrader5"] = mt5_mock
sys.modules["pandas"]      = __import__("pandas")
sys.modules["numpy"]       = __import__("numpy")

# Add parent to path so cab_super is importable
sys.path.insert(0, str(Path(__file__).parent))

import importlib.util, types

def _load_cab():
    """Load cab_watcher fresh (reset module state between tests)."""
    spec = importlib.util.spec_from_file_location(
        "cab_watcher",
        Path(__file__).parent / "cab_super" / "cab_watcher.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestCABGatewayPort(unittest.TestCase):

    def setUp(self):
        mt5_mock.reset_mock()
        self.cab = _load_cab()

    # ── T1: Module loads without error ────────────────────────────────────────
    def test_01_module_loads(self):
        self.assertIsNotNone(self.cab)
        print("T01 PASS  cab_watcher module loads without error")

    # ── T2: set_gateway and _api functions exist ──────────────────────────────
    def test_02_gateway_api_exists(self):
        self.assertTrue(hasattr(self.cab, 'set_gateway'))
        self.assertTrue(hasattr(self.cab, '_api'))
        self.assertTrue(hasattr(self.cab, '_GATEWAY'))
        print("T02 PASS  set_gateway(), _api(), _GATEWAY all present")

    # ── T3: Default _GATEWAY is None (standalone mode) ────────────────────────
    def test_03_default_gateway_none(self):
        self.assertIsNone(self.cab._GATEWAY)
        print("T03 PASS  _GATEWAY defaults to None")

    # ── T4: _api() returns raw mt5 when no gateway set ────────────────────────
    def test_04_api_falls_back_to_mt5(self):
        import MetaTrader5 as mt5
        result = self.cab._api()
        self.assertIs(result, mt5)
        print("T04 PASS  _api() returns raw mt5 in standalone mode")

    # ── T5: set_gateway wires the gateway in ─────────────────────────────────
    def test_05_set_gateway_wires_in(self):
        gw = MagicMock()
        self.cab.set_gateway(gw)
        self.assertIs(self.cab._GATEWAY, gw)
        self.assertIs(self.cab._api(), gw)
        print("T05 PASS  set_gateway() wires gateway, _api() returns it")

    # ── T6: get_market_regime calls gateway.copy_rates_from_pos ──────────────
    def test_06_regime_uses_gateway(self):
        # OBSOLETE: get_market_regime now reads from KnowledgeRegister (Layer 0)
        pass

    # ── T7: _get_m15_atr calls gateway.copy_rates_from_pos ───────────────────
    def test_07_m15_atr_uses_gateway(self):
        gw = MagicMock()
        gw.copy_rates_from_pos.return_value = None
        self.cab.set_gateway(gw)
        mt5_mock.copy_rates_from_pos.reset_mock()

        self.cab._get_m15_atr()

        gw.copy_rates_from_pos.assert_called()
        mt5_mock.copy_rates_from_pos.assert_not_called()
        print("T07 PASS  _get_m15_atr() routes through gateway")

    # ── T8: manage_fluid_logic calls gateway.positions_get ───────────────────
    def test_08_manage_uses_gateway_positions(self):
        gw = MagicMock()
        gw.positions_get.return_value = ()   # no positions → returns early
        gw.copy_rates_from_pos.return_value = None
        self.cab.set_gateway(gw)
        mt5_mock.positions_get.reset_mock()

        # patch heartbeat file write to avoid file I/O
        import unittest.mock as mock
        with mock.patch("builtins.open", mock.mock_open()):
            self.cab.manage_fluid_logic()

        gw.positions_get.assert_called()
        mt5_mock.positions_get.assert_not_called()
        print("T08 PASS  manage_fluid_logic() routes through gateway")

    # ── T9: standalone mode still calls raw mt5 (no gateway set) ─────────────
    def test_09_standalone_calls_raw_mt5(self):
        # OBSOLETE: get_market_regime reads from KnowledgeRegister
        pass

    # ── T10: Static check — no raw mt5 method calls in source ────────────────
    def test_10_no_raw_mt5_calls_in_source(self):
        src = (Path(__file__).parent / "cab_super" / "cab_watcher.py"
               ).read_text(encoding="utf-8")
        forbidden = [
            'mt5.copy_rates_from_pos(', 'mt5.symbol_info(',
            'mt5.symbol_info_tick(',    'mt5.order_send(',
            'mt5.positions_get(',
        ]
        found = [(t, src.count(t)) for t in forbidden if src.count(t) > 0]
        self.assertEqual(found, [], f"Raw mt5 calls still present: {found}")
        print("T10 PASS  Static check: zero raw mt5 method calls in source")

    # ── T11: H21 M5 context returns safe defaults on error ───────────────────
    def test_11_h21_m5_context_returns_safe_defaults_on_error(self):
        """
        _get_m5_context returns a dict with all four H21 keys when
        the MT5 data call fails (copy_rates_from_pos returns None).
        The watcher loop must never be interrupted by an M5 fetch error.
        """
        import importlib.util
        from pathlib import Path
        import unittest.mock as mock

        # Load cab_watcher module
        cab_path = Path(__file__).parent / "cab_super" / "cab_watcher.py"
        spec = importlib.util.spec_from_file_location("cab_watcher_test", cab_path)
        cw = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cw)

        # Patch _api() to return None for all copy_rates_from_pos calls
        mock_api = mock.MagicMock()
        mock_api.copy_rates_from_pos.return_value = None

        with mock.patch.object(cw, "_api", return_value=mock_api):
            result = cw._get_m5_context("XAUUSDm", is_buy=True)

        # All four fields must be present and safe
        self.assertIn("m5_close_direction", result)
        self.assertIn("m5_atr", result)
        self.assertIn("m5_body_ratio", result)
        self.assertIn("m5_bars_in_direction", result)
        self.assertEqual(result["m5_close_direction"], "UNKNOWN")
        self.assertEqual(result["m5_atr"], 0.0)
        self.assertEqual(result["m5_body_ratio"], 0.0)
        self.assertEqual(result["m5_bars_in_direction"], 0)
        print("T11 PASS  _get_m5_context returns safe defaults on MT5 data failure")

    # ── T12: IMMEDIATE_EXIT hot flag (W12-T4) ────────────────────────────────
    def test_12_immediate_exit_hot_flag(self):
        """
        W12-T4: global_settings.cab_immediate_exit_enabled gates the
        IMMEDIATE_EXIT block. False skips it (no close attempted);
        True / missing key / unreadable file keep current behaviour
        (fail-open to default). Synthetic position, no MT5.
        """
        import time as _time_mod
        import unittest.mock as mock
        mod = self.cab

        def _run(flag_value):
            gw = MagicMock()
            pos = MagicMock()
            pos.ticket = 888001
            pos.magic = 999555
            pos.symbol = "XAUUSDm"
            pos.type = 1                            # SELL
            pos.price_open = 2000.0
            pos.price_current = 2003.0              # -3 adverse
            pos.sl = 2010.0                         # risk_dist = 10
            pos.tp = 0.0                            # R = -0.30
            pos.time = _time_mod.time() - 1800      # held 30 min
            pos.profit = -3.0
            pos.volume = 0.01
            gw.positions_get.return_value = [pos]
            gw.copy_rates_from_pos.return_value = None
            gw.symbol_info.return_value = None
            gw.symbol_info_tick.return_value = None
            mod.set_gateway(gw)
            mod.processed_actions = {}
            mod.get_market_regime = MagicMock(return_value={
                "regime": "RANGING", "reason": "test",
                "scores": {"adx_rank": 50, "atr_rank": 50}})
            kr = MagicMock()
            kr.get_entry_snapshot.return_value = None
            mod.KnowledgeRegister = MagicMock(return_value=kr)
            mod._close_position = MagicMock(return_value=True)
            mod._detect_opposite_signal = MagicMock(return_value=False)
            with mock.patch.object(mod, "_get_global_flag",
                                   return_value=flag_value):
                with mock.patch("builtins.open", mock.mock_open()):
                    mod.manage_fluid_logic()
            return mod._close_position

        closer = _run(False)
        imm_calls = [c for c in closer.call_args_list
                     if "IMMEDIATE_EXIT" in str(c)]
        self.assertEqual(imm_calls, [],
                         "flag False must skip the IMMEDIATE_EXIT block")

        closer = _run(True)
        imm_calls = [c for c in closer.call_args_list
                     if "IMMEDIATE_EXIT" in str(c)]
        self.assertEqual(len(imm_calls), 1,
                         "flag True must fire IMMEDIATE_EXIT once")

        # missing key / unreadable file fail open to the passed default
        self.assertTrue(mod._get_global_flag("no_such_key_xyz", True))
        self.assertFalse(mod._get_global_flag("no_such_key_xyz", False))
        with mock.patch("builtins.open", side_effect=OSError("disk gone")):
            self.assertTrue(
                mod._get_global_flag("cab_immediate_exit_enabled", True))
        print("T12 PASS  IMMEDIATE_EXIT hot flag gates the block, fail-open")

    # ── T13: PROTECTOR tighten-only (W12-T6) ─────────────────────────────────
    def test_13_protector_tighten_only(self):
        """
        Restart-like state (done empty, R >= protector_r, broker SL already
        beyond BE) must NOT call _modify_sl for PROTECTOR: mark done + log
        PROTECTOR_SKIPPED_ALREADY_TIGHTER. Control: a looser SL fires once.
        """
        import time as _time_mod
        import unittest.mock as mock
        mod = self.cab

        def _run(sl):
            gw = MagicMock()
            pos = MagicMock()
            pos.ticket = 888013
            pos.magic = 999555
            pos.symbol = "XAUUSDm"
            pos.type = 0                            # BUY
            pos.price_open = 2000.0
            pos.sl = sl
            pos.price_current = 2002.4              # R=+2.40 (risk_dist=1.0)
            pos.tp = 0.0
            pos.time = _time_mod.time() - 1800
            pos.profit = 2.4
            pos.volume = 0.01
            gw.positions_get.return_value = [pos]
            gw.copy_rates_from_pos.return_value = None
            gw.symbol_info.return_value = None
            gw.symbol_info_tick.return_value = None  # no live tick: HARVESTER/CONT idle
            mod.set_gateway(gw)
            mod.processed_actions = {}
            mod.get_market_regime = MagicMock(return_value={
                "regime": "RANGING", "reason": "test",
                "scores": {"adx_rank": 50, "atr_rank": 50}})
            mod._get_m15_atr = MagicMock(return_value=1.0)  # buffer=0.15
            kr = MagicMock()
            kr.get_entry_snapshot.return_value = None
            mod.KnowledgeRegister = MagicMock(return_value=kr)
            mod._close_position = MagicMock(return_value=True)
            mod._modify_sl = MagicMock(return_value=True)
            with mock.patch("builtins.open", mock.mock_open()):
                mod.manage_fluid_logic()
            return mod._modify_sl

        # restart-like: new_sl=2000.15 < broker SL=2001.0 -> no modify call
        with self.assertLogs(level="INFO") as cm:
            modder = _run(2001.0)
        prot_calls = [c for c in modder.call_args_list
                      if c.kwargs.get("label") == "PROTECTOR"]
        self.assertEqual(prot_calls, [],
                         "tight SL must not call _modify_sl for PROTECTOR")
        self.assertIn("PROTECTOR", mod.processed_actions[888013])
        self.assertTrue(any("PROTECTOR_SKIPPED_ALREADY_TIGHTER" in m
                            for m in cm.output))
        mod._close_position.assert_not_called()

        # control: loose SL=1999.0 < new_sl=2000.15 -> fires exactly once
        modder = _run(1999.0)
        prot_calls = [c for c in modder.call_args_list
                      if c.kwargs.get("label") == "PROTECTOR"]
        self.assertEqual(len(prot_calls), 1,
                         "loose SL must fire PROTECTOR exactly once")
        print("T13 PASS  PROTECTOR tighten-only: skip marks done, fire path intact")

    # ── T14: import adds no production file logging (Pre-W13 P5) ────────────
    def test_14_import_adds_no_file_handler(self):
        import importlib.util
        import logging
        from pathlib import Path
        root = logging.getLogger()

        def _file_handlers():
            return [h for h in root.handlers
                    if isinstance(h, logging.FileHandler)]

        before = set(map(id, _file_handlers()))
        cab_path = Path(__file__).parent / "cab_super" / "cab_watcher.py"
        spec = importlib.util.spec_from_file_location(
            "cab_watcher_no_log_probe", cab_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        new_handlers = [h for h in _file_handlers()
                        if id(h) not in before]
        self.assertEqual(new_handlers, [],
                         "importing cab_watcher must not attach file handlers")
        self.assertTrue(hasattr(mod, "_configure_logging"))
        # _configure_logging itself is standalone-only; just prove it exists
        # and is NOT called at import (no handler added above suffices).
        print("T14 PASS  import adds no FileHandler (no test pollution)")


if __name__ == "__main__":
    print("=" * 55)
    print("CAB Watcher gateway port verification")
    print("=" * 55)
    loader = unittest.TestLoader()
    loader.sortTestMethodsUsing = None
    suite  = loader.loadTestsFromTestCase(TestCABGatewayPort)
    result = unittest.TextTestRunner(verbosity=0).run(suite)
    print("=" * 55)
    if result.wasSuccessful():
        print(f"ALL {result.testsRun}/14 PASS — pu-cab-port + W12-T4/T6 + Pre-W13 P5 complete")
    else:
        n = len(result.failures) + len(result.errors)
        print(f"{n} FAILURE(S) — check output above")
        for f in result.failures + result.errors:
            print(f"  {f[0]}: {f[1][:120]}")
    print("=" * 55)