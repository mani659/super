"""
test_w12_changes.py — W12 T2 KnowledgeRegister.reconcile unit tests.
=====================================================================
No MT5 terminal required. Run from Super/ folder:
    python test_w12_changes.py
"""
import sys
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).parent))

from core.knowledge_register import (
    KnowledgeRegister, TradeThesis, RegimeType)


def _thesis(ticket, magic=202, symbol="XAUUSDm", direction=-1,
            age_s=3600, virtual=False, bot_id="Ghost"):
    return TradeThesis(
        ticket=ticket, magic=magic, symbol=symbol, direction=direction,
        bot_id=bot_id, setup_type="REVERSAL",
        fill_price=4370.0, fill_time=time.time() - age_s,
        entry_atr=2.0, entry_regime=RegimeType.RANGING,
        entry_conviction=50.0, initial_sl=4372.0, initial_tp=0.0,
        market_snapshot=MagicMock(), is_virtual=virtual)


class TestReconcile(unittest.TestCase):

    def setUp(self):
        self.kr = KnowledgeRegister()
        self.kr._theses.clear()
        self.kr._reconcile_absent.clear()
        self.magics = {201, 202, 204, 999555}

    def _reg(self, ticket, **kw):
        self.kr.register_trade_thesis(_thesis(ticket, **kw))

    # 1. positions read = None -> zero removals
    def test_01_none_read_zero_removals(self):
        self._reg(700001)
        out = self.kr.reconcile(None, magics=self.magics)
        self.assertEqual(out, [])
        self.assertIn(700001, self.kr._theses)
        print("T01 PASS  None read removes nothing (one absence noted)")

    # 2. empty reads need confirm_cycles_empty=5 (A1): x4 -> zero, x5 -> removal
    def test_02_empty_reads_need_five_confirmations(self):
        self._reg(700002)
        for _ in range(4):
            self.assertEqual(self.kr.reconcile(set(), magics=self.magics), [])
        self.assertIn(700002, self.kr._theses)
        out = self.kr.reconcile(set(), magics=self.magics)
        self.assertEqual(out, [700002])
        self.assertNotIn(700002, self.kr._theses)
        print("T02 PASS  empty reads: four nothings, fifth removes")

    # 3. ticket seen live resets the counter (both thresholds)
    def test_03_seen_live_resets_counter(self):
        # non-empty live set without the ticket: confirm_cycles=2 applies
        self._reg(700003)
        self.kr.reconcile({999999}, magics=self.magics)   # absent x1
        out = self.kr.reconcile({999999}, magics=self.magics)  # absent x2
        self.assertEqual(out, [700003])
        # reset path under the empty-set rule (confirm_cycles_empty=5)
        self._reg(700004)
        for _ in range(4):
            self.assertEqual(
                self.kr.reconcile(set(), magics=self.magics), [])
        self.kr.reconcile({700004}, magics=self.magics)   # seen: reset
        for _ in range(4):
            self.assertEqual(
                self.kr.reconcile(set(), magics=self.magics), [])
        self.assertIn(700004, self.kr._theses)
        out = self.kr.reconcile(set(), magics=self.magics)  # 5th straight
        self.assertEqual(out, [700004])
        print("T03 PASS  live sighting resets counter (both thresholds)")

    # 4. virtual thesis never removed
    def test_04_virtual_never_removed(self):
        self._reg(1000200, virtual=True)
        for _ in range(3):
            self.assertEqual(
                self.kr.reconcile(set(), magics=self.magics), [])
        self.assertIn(1000200, self.kr._theses)
        print("T04 PASS  virtual thesis (ticket 1000200) never removed")

    # 5. young thesis never removed
    def test_05_young_thesis_never_removed(self):
        self._reg(700005, age_s=60)
        for _ in range(3):
            self.assertEqual(
                self.kr.reconcile(set(), magics=self.magics), [])
        self.assertIn(700005, self.kr._theses)
        print("T05 PASS  thesis younger than grace never removed")

    # 6. mass absence removes nothing + CRITICAL (needs 5 empties now)
    def test_06_mass_absence_aborts_with_critical(self):
        for t in range(700010, 700016):
            self._reg(t)
        with self.assertLogs("KnowledgeRegister", level="CRITICAL") as cm:
            for _ in range(4):
                self.assertEqual(
                    self.kr.reconcile(set(), magics=self.magics), [])
            out = self.kr.reconcile(set(), magics=self.magics)  # 5th: 6 cands
        self.assertEqual(out, [])
        self.assertEqual(len(self.kr._theses), 6)
        self.assertTrue(any("KR_RECONCILE_MASS_ABSENT" in m
                            for m in cm.output))
        print("T06 PASS  6 would-be removals -> none removed, CRITICAL logged")

    # 7. ticket closed this cycle (present then absent once) survives
    def test_07_fresh_close_survives_first_absence(self):
        self._reg(700007)
        self.kr.reconcile({700007}, magics=self.magics)
        out = self.kr.reconcile(set(), magics=self.magics)
        self.assertEqual(out, [])
        self.assertIn(700007, self.kr._theses)
        print("T07 PASS  present-then-absent-once survives")

    # 8. concurrent register + reconcile does not raise
    def test_08_concurrent_access_safe(self):
        errors = []

        def writer():
            try:
                for t in range(701000, 701050):
                    self.kr.register_trade_thesis(_thesis(t))
                    self.kr.unregister_trade_thesis(t)
            except Exception as e:  # noqa: BLE001 - test must surface it
                errors.append(e)

        def reader():
            try:
                for _ in range(50):
                    self.kr.reconcile(set(), magics=self.magics)
            except Exception as e:  # noqa: BLE001 - test must surface it
                errors.append(e)

        threads = [threading.Thread(target=writer) for _ in range(2)]
        threads += [threading.Thread(target=reader) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=30)
        self.assertEqual(errors, [])
        print("T08 PASS  concurrent register + reconcile does not raise")

    # A2: stale absence keys pruned
    def test_09_prunes_dead_absence_counters(self):
        self.kr._reconcile_absent[12345] = 4
        self._reg(700009)
        self.kr.reconcile(set(), magics=self.magics)
        self.assertNotIn(12345, self.kr._reconcile_absent)
        self.assertIn(700009, self.kr._theses)
        print("T09 PASS  absence keys for untracked tickets pruned")

    # A4: magics is required (no default)
    def test_10_magics_required(self):
        self._reg(700010)
        with self.assertRaises(TypeError):
            self.kr.reconcile(set())
        self.assertIn(700010, self.kr._theses)
        print("T10 PASS  magics argument is required")

    # A3a: W11 blackout thesis removed -> F6 predicate clears
    def test_11a_stuck_st_thesis_removed_and_f6_clears(self):
        def _f6_blocked():
            for _t, _th in self.kr._theses.items():
                if (_th.symbol == "XAUUSDm"
                        and _th.bot_id in ("SuperTrend", "ST")
                        and _th.direction == 1):
                    return True
            return False

        magics = {201, 202, 204, 999555, 301890}
        self.kr.register_trade_thesis(_thesis(
            2474021632, magic=301890, symbol="XAUUSDm", direction=1,
            age_s=200000, virtual=False, bot_id="SuperTrend"))
        self.assertTrue(_f6_blocked())
        self.kr.reconcile({424242}, magics=magics)
        self.assertTrue(_f6_blocked())
        out = self.kr.reconcile({424242}, magics=magics)
        self.assertEqual(out, [2474021632])
        self.assertFalse(_f6_blocked())
        print("T11a PASS  stuck ST thesis removed, F6 predicate clears")

    # A3b: 3 theses, empty x2 -> none, x5 -> all removed
    def test_11b_three_theses_empty_five_removes(self):
        magics = {201, 202, 204, 999555}
        for t in (700021, 700022, 700023):
            self._reg(t)
        for _ in range(2):
            self.assertEqual(
                self.kr.reconcile(set(), magics=self.magics), [])
        self.assertEqual(len(self.kr._theses), 3)
        out = None
        for _ in range(3):
            out = self.kr.reconcile(set(), magics=self.magics)
        self.assertEqual(sorted(out), [700021, 700022, 700023])
        self.assertEqual(len(self.kr._theses), 0)
        print("T11b PASS  empty x2 holds, x5 removes all three")

    # T6: reconcile records the snapshot the watcher SYNC imports
    def test_12_snapshot_records_absent_then_removed(self):
        self._reg(700030)
        self.kr.reconcile({424242}, magics=self.magics)  # miss x1
        snap = getattr(self.kr, "_last_reconciled", None)
        self.assertIsNotNone(snap)
        self.assertEqual(snap["absent"], {700030: 1})
        self.assertEqual(snap["removed"], set())
        self.assertLess(abs(time.time() - snap["ts"]), 60)
        out = self.kr.reconcile({424242}, magics=self.magics)  # miss x2
        self.assertEqual(out, [700030])
        snap = self.kr._last_reconciled
        self.assertEqual(snap["removed"], {700030})
        self.assertEqual(snap["absent"], {})
        print("T12a PASS  snapshot records absent-count then removal")


class TestKRReconcileCycle(unittest.TestCase):
    """A3c: unified_runner._kr_reconcile_cycle with a mock gateway."""

    def test_margin_with_empty_read_skips(self):
        from unified_runner import _kr_reconcile_cycle
        gw = MagicMock()
        gw.is_healthy = True
        gw.positions_get.return_value = []
        acc = MagicMock()
        acc.margin = 100.0
        gw.account_info.return_value = acc
        kr = MagicMock()
        out = _kr_reconcile_cycle(gw, kr, {201, 202})
        self.assertEqual(out, [])
        kr.reconcile.assert_not_called()
        print("T11c PASS  margin>0 with empty read skips reconcile")

    def test_healthy_read_passes_through(self):
        from unified_runner import _kr_reconcile_cycle
        gw = MagicMock()
        gw.is_healthy = True
        pos = MagicMock()
        pos.ticket = 555001
        gw.positions_get.return_value = [pos]
        acc = MagicMock()
        acc.margin = 0.0
        gw.account_info.return_value = acc
        kr = MagicMock()
        kr.reconcile.return_value = []
        out = _kr_reconcile_cycle(gw, kr, {201, 202})
        kr.reconcile.assert_called_once()
        args, kwargs = kr.reconcile.call_args
        self.assertEqual(args[0], {555001})
        self.assertEqual(kwargs.get("magics"), {201, 202})
        self.assertEqual(out, [])
        print("T11c PASS  healthy read passes ticket set through")

    def test_two_channel_predicate(self):
        import time as _t
        from unified_runner import _kr_sync_should_unregister
        now = _t.time()
        fresh2 = {"removed": set(), "absent": {700040: 2}, "ts": now}
        fresh1 = {"removed": set(), "absent": {700040: 1}, "ts": now}
        stale = {"removed": set(), "absent": {700040: 9}, "ts": now - 900}
        self.assertTrue(_kr_sync_should_unregister(700040, fresh2, now))
        self.assertFalse(_kr_sync_should_unregister(700040, fresh1, now))
        self.assertFalse(_kr_sync_should_unregister(700040, stale, now))
        self.assertFalse(_kr_sync_should_unregister(700040, None, now))
        self.assertFalse(_kr_sync_should_unregister(700041, fresh2, now))
        self.assertFalse(_kr_sync_should_unregister(
            700040, {"removed": set(), "absent": "bad", "ts": now}, now))
        print("T12b PASS  two-channel predicate: 2+fresh unregisters, "
              "else NOTICE")


class TestPreW13Logging(unittest.TestCase):
    """Pre-W13 (Oct 11 2026) logging-only patches: no behaviour change."""

    def test_13a_block_gate_sums(self):
        import time as _t
        import unified_runner as _ur
        _ur._BLOCK_LOG_STATE.clear()
        now = _t.time()
        total = 0
        emitted = 0
        for i in range(201):
            e, n = _ur._block_log_gate("TEST_BLOCK", now + i * 1.5)
            if e:
                emitted += 1
                total += n
        # 201 calls over 300 s: emits at t=0,60,...,300 => 6 emits,
        # N = 1,40,40,40,40,40, summing to all 201 calls exactly.
        self.assertEqual(emitted, 6)
        self.assertEqual(total, 201)
        # first event emits immediately with n == 1
        _ur._BLOCK_LOG_STATE.clear()
        self.assertEqual(_ur._block_log_gate("FRESH", now), (True, 1))
        print("T13a PASS  limiter emits 6/200, N sums to 200")

    def test_13b_sync_warn_gate(self):
        import time as _t
        import unified_runner as _ur
        from unittest.mock import MagicMock
        _ur._KR_SYNC_LOG_LAST.clear()
        now = _t.time()
        virt = MagicMock()
        virt.is_virtual = True
        self.assertFalse(_ur._kr_sync_warn_gate(700050, virt, now))
        plain = MagicMock()
        plain.is_virtual = False
        self.assertFalse(_ur._kr_sync_warn_gate(1000200, plain, now))
        self.assertTrue(_ur._kr_sync_warn_gate(700050, plain, now))
        self.assertFalse(_ur._kr_sync_warn_gate(700050, plain, now + 599))
        self.assertTrue(_ur._kr_sync_warn_gate(700050, plain, now + 601))
        print("T13b PASS  virtual skipped, real warns once per 10 min")

    def test_13c_switch_change_logged_once(self):
        import json
        import os
        import tempfile
        import unified_runner as _ur
        fd, path = tempfile.mkstemp(suffix=".json")
        try:
            with os.fdopen(fd, "w") as f:
                json.dump({"switches": {"supertrend_enabled": True,
                                        "cab_enabled": True,
                                        "ghost_grid": {"201": False,
                                                       "202": False,
                                                       "204": True}}}, f)
            _ur._SWITCHES_LAST = None
            with self.assertLogs("UnifiedRunner", level="WARNING") as cm:
                _ur.load_switches(path)
            state_lines = [m for m in cm.output if "SWITCH_STATE" in m]
            self.assertEqual(len(state_lines), 1)
            with open(path, "w") as f:
                json.dump({"switches": {"supertrend_enabled": False,
                                        "cab_enabled": True,
                                        "ghost_grid": {"201": False,
                                                       "202": False,
                                                       "204": True}}}, f)
            with self.assertLogs("UnifiedRunner", level="WARNING") as cm2:
                _ur.load_switches(path)
            change_lines = [m for m in cm2.output if "SWITCH_CHANGE" in m]
            self.assertEqual(len(change_lines), 1)
            with self.assertNoLogs("UnifiedRunner", level="WARNING"):
                _ur.load_switches(path)
        finally:
            os.remove(path)
        print("T13c PASS  SWITCH_STATE once, SWITCH_CHANGE exactly once")


def _m15_rates(lows, highs, start_ts=1720000000):
    """numpy structured M15 bars (same contract as copy_rates_from_pos)."""
    import numpy as np
    n = len(lows)
    rec = np.zeros(n, dtype=[("time", "i8"), ("open", "f8"),
                             ("high", "f8"), ("low", "f8"),
                             ("close", "f8"), ("tick_volume", "i8"),
                             ("spread", "i4"), ("real_volume", "i8")])
    for i in range(n):
        o = (lows[i] + highs[i]) / 2.0
        rec[i] = (start_ts + i * 900, o, highs[i], lows[i], o + 0.1,
                  100, 0, 0)
    return rec


def _m1_rates(n=20, base=4370.0, rng=1.0, start_ts=1720000000):
    import numpy as np
    rec = np.zeros(n, dtype=[("time", "i8"), ("open", "f8"),
                             ("high", "f8"), ("low", "f8"),
                             ("close", "f8"), ("tick_volume", "i8"),
                             ("spread", "i4"), ("real_volume", "i8")])
    for i in range(n):
        lo = base + (i % 2) * 0.3
        rec[i] = (start_ts + i * 60, lo + 0.5, lo + rng, lo,
                  lo + 0.5, 100, 0, 0)
    return rec


class TestM15LiquidityTarget(unittest.TestCase):
    """W12-T7a: _get_m15_liquidity_target on synthetic M15/M1 bars."""

    def setUp(self):
        import ghost_super.ghost_sniper as gh
        # Silence ONLY the hunter file logger for these tests (it owns a
        # RotatingFileHandler on logs/sniper_hunter.log). Global
        # logging.disable would break assertLogs-based tests elsewhere.
        self._gh = gh
        self._prev_disabled = gh.logger.disabled
        gh.logger.disabled = True

    def tearDown(self):
        self._gh.logger.disabled = self._prev_disabled

    def _gw_with(self):
        gw = MagicMock()
        self._gh.set_gateway(gw)
        return gw

    def _bars(self, lows, highs):
        import MetaTrader5 as mt5
        m15 = _m15_rates(lows, highs)
        m1 = _m1_rates()
        self.gw.copy_rates_from_pos.side_effect = (
            lambda symbol, timeframe, *a:
            m15 if timeframe == mt5.TIMEFRAME_M15 else m1)

    def test_up_probe_finds_nearest_swing_low(self):
        self.gw = self._gw_with()
        lows = [4366.0] * 50
        highs = [4375.0] * 50
        for j in list(range(17, 20)) + list(range(21, 24)):
            lows[j] = 4365.0
        lows[20] = 4360.0
        self._bars(lows, highs)
        self.assertEqual(self._gh._get_m15_liquidity_target(4370.0, "UP_PROBE"),
                         4360.0)
        print("T-M15a PASS  UP_PROBE returns nearest swing low below")

    def test_down_probe_finds_nearest_swing_high(self):
        self.gw = self._gw_with()
        lows = [4365.0] * 50
        highs = [4375.0] * 50
        for j in list(range(17, 20)) + list(range(21, 24)):
            highs[j] = 4375.0
        highs[20] = 4380.0
        for j in list(range(17, 20)) + list(range(21, 24)):
            highs[j] = 4376.0
        self._bars(lows, highs)
        self.assertEqual(self._gh._get_m15_liquidity_target(4370.0, "DOWN_PROBE"),
                         4380.0)
        print("T-M15b PASS  DOWN_PROBE returns nearest swing high above")

    def test_min_distance_guard_skips_too_close_pool(self):
        self.gw = self._gw_with()
        lows = [4366.0] * 50
        highs = [4375.0] * 50
        for j in list(range(17, 20)) + list(range(21, 24)):
            lows[j] = 4365.0
        lows[20] = 4360.0
        for j in list(range(37, 40)) + list(range(41, 44)):
            lows[j] = 4370.4
        lows[40] = 4369.9   # 0.1 away — inside 0.5xATR guard
        self._bars(lows, highs)
        got = self._gh._get_m15_liquidity_target(4370.0, "UP_PROBE")
        self.assertEqual(got, 4360.0)
        print("T-M15c PASS  min-distance guard skips too-close pool")

    def test_empty_short_bad_input_returns_zero(self):
        import MetaTrader5 as mt5
        self.gw = self._gw_with()
        self.gw.copy_rates_from_pos.side_effect = (
            lambda symbol, timeframe, *a: [] if timeframe == mt5.TIMEFRAME_M15
            else _m1_rates())
        self.assertEqual(self._gh._get_m15_liquidity_target(4370.0, "UP_PROBE"),
                         0.0)
        self.gw.copy_rates_from_pos.side_effect = (
            lambda symbol, timeframe, *a: _m15_rates([1.0] * 5, [2.0] * 5)
            if timeframe == mt5.TIMEFRAME_M15 else _m1_rates())
        self.assertEqual(self._gh._get_m15_liquidity_target(4370.0, "UP_PROBE"),
                         0.0)
        self.gw.copy_rates_from_pos.return_value = None
        self.gw.copy_rates_from_pos.side_effect = None
        self.assertEqual(self._gh._get_m15_liquidity_target(4370.0, "UP_PROBE"),
                         0.0)
        self._bars([4366.0] * 50, [4375.0] * 50)
        self.assertEqual(self._gh._get_m15_liquidity_target(4370.0, "SIDEWAYS"),
                         0.0)
        print("T-M15d PASS  empty/short/None/bad-direction -> 0.0")


class TestKnownIssueM15TPOverwritten(unittest.TestCase):
    """W12-T7b DOCUMENTS (does not fix): send_order's Phase-2 SLTP anchor
    recomputes a non-zero caller TP to fill +/- 2R, so an M15 target
    passed as tp is overwritten before reaching the broker."""

    def setUp(self):
        import ghost_super.ghost_sniper as gh
        self._gh = gh
        self._prev_disabled = gh.logger.disabled
        gh.logger.disabled = True

    def tearDown(self):
        self._gh.logger.disabled = self._prev_disabled

    def test_caller_tp_overwritten_by_2r(self):
        import unittest.mock as mock
        import MetaTrader5 as mt5
        import ghost_super.ghost_sniper as gh

        gw = MagicMock()
        sym = MagicMock()
        sym.point = 0.01
        sym.trade_stops_level = 100
        sym.digits = 3
        sym.volume_min = 0.01
        sym.volume_max = 100.0
        sym.volume_step = 0.01
        gw.symbol_info.return_value = sym
        tick = MagicMock()
        tick.bid = 4370.0
        tick.ask = 4370.3
        tick.time = 1720000000
        gw.symbol_info_tick.return_value = tick
        acc = MagicMock()
        acc.equity = 10000.0
        gw.account_info.return_value = acc

        sent = []

        def _fake_send(req):
            sent.append(dict(req))
            res = MagicMock()
            if req["action"] == mt5.TRADE_ACTION_DEAL:
                res.retcode = mt5.TRADE_RETCODE_DONE
                res.price = 4370.0
                res.order = 555001
            else:
                res.retcode = mt5.TRADE_RETCODE_DONE
            return res

        gw.order_send.side_effect = _fake_send
        gh.set_gateway(gw)
        with mock.patch.object(gh, "log_event"), \
                mock.patch.object(gh, "write_trade_event", create=True), \
                mock.patch("core.knowledge_register.KnowledgeRegister") as kr_cls, \
                mock.patch("data.trade_ledger.set_initial_risk"):
            kr = kr_cls.return_value
            kr.is_entry_invalidated.return_value = (False, "")
            kr.check_portfolio_entry_allowed.return_value = (True, "")
            kr.get_market_state.return_value = None
            gh.send_order(
                mt5.ORDER_TYPE_SELL, 4372.0, 4300.0,
                202, "SNIPER_R", 2.0, "UP_PROBE", "REVERSAL",
                {"conviction": 50, "adx": 30, "regime": "RANGING"},
                {201: True, 202: True})

        anchors = [r for r in sent
                   if r["action"] == mt5.TRADE_ACTION_SLTP]
        self.assertEqual(len(anchors), 1)
        tp_sent = anchors[0]["tp"]
        # fill 4370.0, SL 4372.0 -> risk 2.0 -> 2R TP = 4366.0
        self.assertEqual(tp_sent, 4366.0)
        self.assertNotEqual(tp_sent, 4300.0)
        print("T-TP PASS  caller tp=4300.0 overwritten by fill-2R (4366.0)")


if __name__ == "__main__":
    print("=" * 60)
    print("W12-T2 KnowledgeRegister.reconcile verification")
    print("W12-T7 M15-TP characterization (no live-code change)")
    print("=" * 60)
    loader = unittest.TestLoader()
    loader.sortTestMethodsUsing = None
    suite = unittest.TestSuite([
        loader.loadTestsFromTestCase(TestReconcile),
        loader.loadTestsFromTestCase(TestKRReconcileCycle),
        loader.loadTestsFromTestCase(TestPreW13Logging),
        loader.loadTestsFromTestCase(TestM15LiquidityTarget),
        loader.loadTestsFromTestCase(TestKnownIssueM15TPOverwritten),
    ])
    result = unittest.TextTestRunner(verbosity=0).run(suite)
    print("=" * 60)
    if result.wasSuccessful():
        print(f"ALL {result.testsRun} PASS — W12-T2 + W12-T7 complete")
    else:
        n = len(result.failures) + len(result.errors)
        print(f"{n} FAILURE(S) — fix before proceeding")
        for f in result.failures + result.errors:
            print(f"  {f[0]}: {f[1][:300]}")
    print("=" * 60)
