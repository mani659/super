"""
test_v2_boot_graph.py — V2 full-graph boot harness (mocked gateway).

Assembles the runner's REAL object graph (no stubs, no text matching):
  KR -> Oracle -> OrderRouter -> RiskGuard -> TradeManager ->
  SuperTrendBot / GhostBot / CABBot -> KpiWriter
then routes one synthetic signal per bot and asserts:
  T1  every component constructs without raising
  T2  route_signal approves baseline signals (fail-open layers)
  T3  one KPI row is written per routed signal
  T4  invoice bot-name == decision bot-name (D1 join integrity)
  T5  regime routing: routed+wrong-regime vetoes, unlisted passes
  T6  grid R-multiple is denominated in money (S3 unit fix)

Run from Super/:  python test_v2_boot_graph.py
No MT5 terminal required.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).parent))
sys.modules["MetaTrader5"] = MagicMock()

from v2.core.knowledge_register import KnowledgeRegister
from v2.core.market_oracle import MarketOracle
from v2.execution.order_router import OrderRouter
from v2.execution.risk_guard import RiskGuard
from v2.execution.trade_manager import TradeManager
from v2.execution.grid_state import GridState
from v2.bots.supertrend_bot import SuperTrendConfig, SuperTrendBot
from v2.bots.ghost_bot import GhostConfig, GhostBot
from v2.bots.cab_bot import CABConfig, CABBot
from v2.core.data_models import TradeSignal
from v2.week12_signal_log import KpiWriter


def _gateway():
    gw = MagicMock()
    gw.positions_get.return_value = ()
    acc = MagicMock()
    acc.equity = 10000.0
    acc.balance = 10000.0
    gw.account_info.return_value = acc
    sym = MagicMock()
    sym.point = 0.01
    sym.trade_tick_value = 1.0
    sym.trade_tick_size = 0.01
    sym.volume_min = 0.01
    sym.volume_step = 0.01
    sym.volume_max = 100.0
    sym.trade_stops_level = 0
    sym.digits = 2
    gw.symbol_info.return_value = sym
    tick = MagicMock()
    tick.bid = 4300.0
    tick.ask = 4300.26
    tick.time = 0
    gw.symbol_info_tick.return_value = tick
    return gw


def _kr():
    kr = KnowledgeRegister()
    kr.get_bucket_for_symbol = MagicMock(return_value=None)
    kr.get_market_state = MagicMock(return_value=None)
    kr.get_entry_snapshot = MagicMock(return_value=None)
    kr.get_max_risk_for_bucket = MagicMock(return_value=100.0)
    kr.get_active_theses = MagicMock(return_value=[])
    return kr


class TestV2BootGraph(unittest.TestCase):

    def setUp(self):
        self.gw = _gateway()
        self.kr = _kr()
        self.oracle = MarketOracle(self.gw, self.kr, ["XAUUSDm"])
        self.router = OrderRouter(self.gw, self.kr)
        self.guard = RiskGuard(self.gw, self.kr,
                               config_path="nonexistent-guard.json")
        self.router.attach_risk_guard(self.guard)
        self.manager = TradeManager(self.gw, self.kr, st_magics=[])
        self.st = SuperTrendBot(
            SuperTrendConfig(symbol="XAUUSDm", magic_number=301890),
            self.gw, self.router, self.kr)
        self.ghost = GhostBot(GhostConfig(symbol="XAUUSDm"),
                              self.gw, self.router, self.kr)
        self.cab = CABBot(CABConfig(symbol="XAUUSDm"),
                          self.gw, self.router, self.kr)
        print("T1 PASS  full graph constructs: KR/Oracle/Router/Guard/"
              "Manager/ST/Ghost/CAB")

    def _signal(self, bot, magic):
        return TradeSignal(symbol="XAUUSDm", bot_name=bot,
                           magic_number=magic, order_type=1,
                           sl_price=4290.0, price=4300.0, volume=0.01,
                           conviction=55.0)

    # T2: baseline approval (fail-open layers change nothing)
    def test_02_baseline_approves(self):
        for bot, magic in (("SuperTrendBotV2", 301890),
                           ("GhostSniperBotV2", 202),
                           ("CABSuperBotV2", 999555)):
            self.assertTrue(
                self.router.route_signal(
                    self._signal(bot, magic), 0.0, 10.0),
                bot)
        print("T2 PASS  all three bot signals approved at baseline")

    # T3+T4: KPI rows written, names joinable
    def test_03_kpi_rows_and_name_join(self):
        tmp = os.path.join(tempfile.gettempdir(), "v2_boot_graph.csv")
        if os.path.exists(tmp):
            os.remove(tmp)
        w = KpiWriter(run_id="bootgraph", path=tmp)
        w.start_run()
        self.router.attach_meter_writer(w)
        names = set()
        for bot, magic in (("SuperTrendBotV2", 301890),
                           ("GhostSniperBotV2", 202),
                           ("CABSuperBotV2", 999555)):
            self.router.route_signal(self._signal(bot, magic), 0.0, 10.0)
            names.add(bot)
        self.assertGreaterEqual(w._written, 3)
        w._file.flush()
        body = open(tmp, encoding="utf-8").read()
        for bot in names:
            self.assertIn(bot, body)
        # D1: invoice-side canonical name must equal signal-side name
        self.assertIn("GhostSniperBotV2", body)
        self.assertNotIn("GhostSniperV2,", body.replace(
            "GhostSniperBotV2", ""))
        print("T3+T4 PASS  3+ KPI rows, bot names join (no legacy alias)")

    # T5: regime gate semantics
    def test_05_regime_gate(self):
        self.router.attach_regime_routing(
            {"GhostSniperBotV2": frozenset(["TRENDING_UP"])})
        snap = MagicMock()
        snap.regime = "RANGING"
        snap.atr_raw = 0
        snap.atr_percentile = 0
        snap.body_range_ratio = 0
        self.kr.get_market_state.return_value = snap
        self.assertFalse(self.router.route_signal(
            self._signal("GhostSniperBotV2", 202), 0.0, 10.0))
        self.assertTrue(self.router.route_signal(
            self._signal("UnlistedBot", 1), 0.0, 10.0))
        print("T5 PASS  routed+wrong-regime vetoes, unlisted passes")

    # T6: grid R in money terms (S3)
    def test_06_grid_money_unit(self):
        g = GridState()
        g.add_leg(7, 4300.0, 4290.0, risk_usd=100.0)

        class P:
            ticket = 7
            profit = 50.0

        self.assertAlmostEqual(g.r_multiple([P()]), 0.5)
        print("T6 PASS  grid R = USD/USD (0.5 on $50/$100)")


if __name__ == "__main__":
    print("=" * 60)
    print("V2 boot-graph harness (mocked gateway, real classes)")
    print("=" * 60)
    loader = unittest.TestLoader()
    loader.sortTestMethodsUsing = None
    suite = loader.loadTestsFromTestCase(TestV2BootGraph)
    result = unittest.TextTestRunner(verbosity=0).run(suite)
    print("=" * 60)
    if result.wasSuccessful():
        print(f"ALL {result.testsRun} PASS — boot graph green")
    else:
        print(f"{len(result.failures) + len(result.errors)} FAILURE(S)")
        for f in result.failures + result.errors:
            print(f"  {f[0]}: {f[1][:400]}")
    print("=" * 60)
