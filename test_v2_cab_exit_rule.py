"""
test_v2_cab_exit_rule.py
========================
Run from Super\\ folder:  python test_v2_cab_exit_rule.py
No MT5 terminal required.

Locks in the 14 Nov 2026 owner change set:
  T01  Long is NOT closed by a single adverse H4 bar (the exit guillotine)
  T02  Long IS closed by two consecutive adverse H4 bars
  T03  Short is NOT closed by a single adverse H4 bar
  T04  Short IS closed by two consecutive adverse H4 bars
  T05  A bar with no inversion does not close a held position
  T06  With no position, an inversion bar still fires an entry attempt
  T07  TradeSignal carries the sized volume (risk_guard measurement)
  T08  Exit-ledger cleanup runs when the book is flat
  T09  Exit-ledger cleanup is skipped when positions_get() fails but
       positions_total() shows live positions (no false close rows)
"""

import sys
import os
import unittest
from pathlib import Path
from unittest.mock import MagicMock

mt5_mock = MagicMock()
mt5_mock.TIMEFRAME_H4 = 16388
mt5_mock.TIMEFRAME_M15 = 16385
mt5_mock.ORDER_TYPE_BUY = 0
mt5_mock.ORDER_TYPE_SELL = 1
mt5_mock.TRADE_ACTION_DEAL = 1
mt5_mock.ORDER_TIME_GTC = 0
mt5_mock.ORDER_FILLING_IOC = 1
mt5_mock.TRADE_RETCODE_DONE = 10009
mt5_mock.DEAL_ENTRY_IN = 0
mt5_mock.DEAL_ENTRY_OUT = 1
mt5_mock.DEAL_TYPE_BUY = 0
mt5_mock.DEAL_TYPE_SELL = 1
sys.modules["MetaTrader5"] = mt5_mock

sys.path.insert(0, str(Path(__file__).parent))

import pandas as pd
from v2.bots.cab_bot import CABBot, CABConfig
from v2.execution.trade_manager import TradeManager

PASS = 0
FAIL = 0


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  PASS  {name} {detail}")
    else:
        FAIL += 1
        print(f"  FAIL  {name} {detail}")


def _bar(t, bull, price=100.0):
    o = price
    c = price + 1.0 if bull else price - 1.0
    return {"time": pd.Timestamp(t), "open": o, "high": max(o, c) + 0.2,
            "low": min(o, c) - 0.2, "close": c}


def make_df(bar2_bull, bar1_bull):
    """Six H4 bars; iloc[-2] is bar1 and iloc[-3] is bar2."""
    base = pd.Timestamp("2026-11-10 00:00:00")
    bars = [_bar(base + pd.Timedelta(hours=4 * i), True) for i in range(3)]
    bars.append(_bar(base + pd.Timedelta(hours=12), bar2_bull))
    bars.append(_bar(base + pd.Timedelta(hours=16), bar1_bull))
    bars.append(_bar(base + pd.Timedelta(hours=20), True))  # forming bar
    return pd.DataFrame(bars)


def make_gateway(pos=None):
    gw = MagicMock()
    tick = MagicMock()
    tick.bid = 99.98
    tick.ask = 100.02
    gw.symbol_info_tick.return_value = tick
    sym = MagicMock()
    sym.point = 0.01
    sym.digits = 2
    sym.trade_stops_level = 0
    sym.volume_min = 0.01
    sym.volume_step = 0.01
    sym.trade_tick_size = 0.01
    sym.trade_tick_value = 0.01
    gw.symbol_info.return_value = sym
    gw.positions_get.return_value = [pos] if pos else ()
    gw.positions_total.return_value = 1 if pos else 0
    gw.copy_rates_from_pos.return_value = None
    account = MagicMock()
    account.equity = 3500.0
    account.balance = 3500.0
    gw.account_info.return_value = account
    return gw


def make_pos(direction):
    pos = MagicMock()
    pos.type = 0 if direction > 0 else 1
    pos.magic = 999555
    pos.ticket = 123456
    pos.volume = 0.10
    pos.price_open = 100.0
    pos.price_current = 100.1
    pos.sl = 95.0
    pos.profit = 1.0
    return pos


def make_bot(pos=None, router=None):
    cfg = CABConfig(symbol="EURUSDm", session_gate_enabled=False,
                    max_lot_demo_cap=0.05)
    bot = CABBot(cfg, make_gateway(pos), router or MagicMock(), MagicMock())
    bot.startup_grace = 0
    bot._save_state = lambda: None
    return bot


def run(bot, df):
    bot._last_h4_bar_time = None
    return bot.execute_cycle(df, current_dd=0.0, max_dd=10.0)


print("=" * 60)
print("V2 CAB exit rule + ledger coverage (14 Nov 2026)")
print("=" * 60)

# ── T01/T02: long management ────────────────────────────────────────────────
bot = make_bot(pos=make_pos(1))
bot._close_position = MagicMock(return_value=True)
run(bot, make_df(bar2_bull=True, bar1_bull=False))   # single adverse bar
check("T01 long holds through one adverse bar",
      bot._close_position.call_count == 0,
      f"(close calls={bot._close_position.call_count})")

bot = make_bot(pos=make_pos(1))
bot._close_position = MagicMock(return_value=True)
run(bot, make_df(bar2_bull=False, bar1_bull=False))  # two adverse bars
check("T02 long closes on two consecutive adverse bars",
      bot._close_position.call_count == 1,
      f"(close calls={bot._close_position.call_count})")

# ── T03/T04: short management ───────────────────────────────────────────────
bot = make_bot(pos=make_pos(-1))
bot._close_position = MagicMock(return_value=True)
run(bot, make_df(bar2_bull=False, bar1_bull=True))   # single adverse bar
check("T03 short holds through one adverse bar",
      bot._close_position.call_count == 0,
      f"(close calls={bot._close_position.call_count})")

bot = make_bot(pos=make_pos(-1))
bot._close_position = MagicMock(return_value=True)
run(bot, make_df(bar2_bull=True, bar1_bull=True))    # two adverse bars
check("T04 short closes on two consecutive adverse bars",
      bot._close_position.call_count == 1,
      f"(close calls={bot._close_position.call_count})")

# ── T05: no inversion, position held ────────────────────────────────────────
bot = make_bot(pos=make_pos(1))
bot._close_position = MagicMock(return_value=True)
run(bot, make_df(bar2_bull=True, bar1_bull=True))    # no inversion, same dir
check("T05 no-inversion bar does not close a held position",
      bot._close_position.call_count == 0,
      f"(close calls={bot._close_position.call_count})")

# ── T06/T07: flat book → entry attempt carries volume ───────────────────────
captured = {}


class CapturingRouter:
    def route_signal(self, signal, dd, max_dd):
        captured["signal"] = signal
        return False


bot = make_bot(pos=None, router=CapturingRouter())
bot._calculate_lot = lambda sl_dist: 0.03
snap = MagicMock()
snap.atr_raw = 10.0
bot.kr.get_market_state.return_value = snap
bot.kr.is_entry_invalidated.return_value = (False, "")
bot.kr.check_portfolio_entry_allowed.return_value = (True, "")
run(bot, make_df(bar2_bull=False, bar1_bull=True))   # bullish inversion
check("T06 inversion on a flat book fires an entry attempt",
      "signal" in captured)
check("T07 TradeSignal carries the sized volume",
      getattr(captured.get("signal"), "volume", None) == 0.03,
      f"(volume={getattr(captured.get('signal'), 'volume', None)})")

# ── T08/T09: exit-ledger cleanup ────────────────────────────────────────────
import threading

tm = TradeManager.__new__(TradeManager)


def make_tm(positions, total):
    tm.gateway = MagicMock()
    tm.gateway.positions_get.return_value = positions
    tm.gateway.positions_total.return_value = total
    tm.kr = MagicMock()
    tm.kr._theses = {987654: object()}
    tm.kr._lock = threading.Lock()
    tm._record_broker_close = MagicMock()
    return tm


tm = make_tm((), 0)                                   # genuinely flat
tm.manage_open_positions(999555)
check("T08 cleanup runs when the book is flat",
      tm._record_broker_close.call_count == 1 and
      tm._record_broker_close.call_args[0][0] == 987654,
      f"(calls={tm._record_broker_close.call_count})")

tm = make_tm((), 3)                                   # fetch failed, book live
tm.manage_open_positions(999555)
check("T09 cleanup skipped when positions_get() fails with live positions",
      tm._record_broker_close.call_count == 0,
      f"(calls={tm._record_broker_close.call_count})")

print("=" * 60)
if FAIL == 0:
    print(f"ALL {PASS}/{PASS + FAIL} PASS - v2 exit rule + ledger coverage")
else:
    print(f"{FAIL} FAILED / {PASS + FAIL}")
print("=" * 60)
sys.exit(1 if FAIL else 0)
