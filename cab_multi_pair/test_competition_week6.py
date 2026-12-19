"""
Offline verification for Competition Week 6 (multi_pair half-risk expansion).

Stubs MetaTrader5, signals and analytics.intelligencia, then drives the real
execution.execute_entries() / trade_manager.manage_open_trades() to prove:

  1. the live universe/risk build: PAUSED_SYMBOLS = GBP/XAU,
     RISK_MULTIPLIER = {USOILm, USTECm, EURGBPm} x0.5, every other pair 1.0
  2. the startup [POLICY] line is exactly the W6 build line
  3. GBPUSDm / XAUUSDm open NO new entries even when the signal fires
  4. USTECm and EURGBPm are sized at half of the full-risk peer math and log
     [HALF_RISK]; USOILm still half
  5. EURUSDm keeps full risk and logs nothing; BTCUSDm keeps its own 0.5 base
     risk with no multiplier
  6. open tickets on a paused symbol are still MANAGED (BE stop modified)
  7. spread rejection / RISK_OFF+COMPRESSION_LOW filter / H4 bar-lock still work

No MT5 terminal, no network. Run from cab_multi_pair/: python test_competition_week6.py
"""

import sys
import time
import types
import logging
from datetime import datetime, timezone

# ── 1. Stub MetaTrader5 BEFORE config/execution import it ────────────────────
mt5 = types.ModuleType("MetaTrader5")
mt5.TIMEFRAME_H1 = 16385
mt5.TIMEFRAME_H4 = 16388
mt5.TRADE_ACTION_DEAL = 1
mt5.TRADE_ACTION_SLTP = 6
mt5.ORDER_TYPE_BUY = 0
mt5.ORDER_TYPE_SELL = 1
mt5.ORDER_TIME_GTC = 0
mt5.TRADE_RETCODE_DONE = 10009
mt5.ORDER_FILLING_FOK = 1
mt5.ORDER_FILLING_IOC = 2
mt5.ORDER_FILLING_RETURN = 3

BAR_TIME = 1_760_000_000
ORDERS = []
INFO_OVERRIDES = {}
TICKS = {}
POSITIONS = ()
EQUITY = 10_000.0


class _Obj:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def _default_info():
    # ATR = 1.0 exactly (high - low = 1.0 on every bar), so lot math is readable:
    #   per-lot risk = (ATR * ATR_MULT_SL / tick_size) * tick_value
    #                = 250 for ATR_MULT 2.5, 300 for 3.0
    return _Obj(
        visible=True,
        spread=1,
        point=0.01,
        digits=2,
        trade_tick_value=1.0,
        trade_tick_size=0.01,
        volume_step=0.01,
        volume_min=0.01,
        volume_max=100.0,
        filling_mode=2,
    )


def symbol_info(sym):
    return INFO_OVERRIDES.get(sym) or _default_info()


def symbol_info_tick(sym):
    return TICKS.get(sym) or _Obj(bid=100.0, ask=100.02, time=BAR_TIME)


def copy_rates_from_pos(sym, timeframe, start, count):
    return [
        {"time": BAR_TIME, "high": 100.5, "low": 99.5, "close": 100.0,
         "open": 100.0, "tick_volume": 1}
        for _ in range(max(count, 2))
    ]


def account_info():
    return _Obj(equity=EQUITY, balance=EQUITY, profit=0.0)


def positions_get(*a, **kw):
    return POSITIONS


def order_send(req):
    ORDERS.append(dict(req))
    return _Obj(retcode=mt5.TRADE_RETCODE_DONE, order=len(ORDERS), deal=len(ORDERS))


mt5.symbol_info = symbol_info
mt5.symbol_info_tick = symbol_info_tick
mt5.copy_rates_from_pos = copy_rates_from_pos
mt5.account_info = account_info
mt5.positions_get = positions_get
mt5.order_send = order_send
mt5.history_deals_get = lambda *a, **kw: ()
sys.modules["MetaTrader5"] = mt5

# ── 2. Stub signal + intelligence layers ─────────────────────────────────────
SIGNALS = {}
INTEL = {}
BREACH = {}

signals_stub = types.ModuleType("signals")
signals_stub.check_h4_inversion = lambda sym: SIGNALS.get(sym)
signals_stub.check_h1_structural_breach = lambda sym, is_buy: BREACH.get(sym, False)
sys.modules["signals"] = signals_stub

analytics_pkg = types.ModuleType("analytics")
analytics_pkg.__path__ = []
intel_mod = types.ModuleType("analytics.intelligencia")
intel_mod.get_entry_intelligence = lambda sym, direction=None: dict(
    INTEL.get(sym, {"H1_ATR_State": "EXPANSION", "Macro_Risk_Sentiment": "RISK_ON"})
)
sys.modules["analytics"] = analytics_pkg
sys.modules["analytics.intelligencia"] = intel_mod

import config  # noqa: E402
import execution  # noqa: E402
import ledger  # noqa: E402
import trade_manager  # noqa: E402
import main  # noqa: E402

# ── 3. Log capture ───────────────────────────────────────────────────────────
CAPTURED = []


class _Capture(logging.Handler):
    def emit(self, record):
        CAPTURED.append(record.getMessage())


_root = logging.getLogger()
_root.setLevel(logging.INFO)
_root.addHandler(_Capture())


def run_cycle(signals, positions=(), keep_bar_lock=False):
    """Runs one entry cycle and returns (orders, log text)."""
    global POSITIONS
    SIGNALS.clear()
    SIGNALS.update(signals)
    POSITIONS = positions
    ORDERS.clear()
    del CAPTURED[:]
    if not keep_bar_lock:
        execution.last_h4_bars.update({s: 0 for s in config.SYMBOLS})
    execution.execute_entries()
    return list(ORDERS), "\n".join(CAPTURED)


PASS = 0
FAIL = 0


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  PASS  {name}")
    else:
        FAIL += 1
        print(f"  FAIL  {name}" + (f"  [{detail}]" if detail else ""))


def close(a, b, tol=1e-9):
    return abs(a - b) <= tol


# ── 4. Live universe / risk build ────────────────────────────────────────────
print("\n[policy config]")
EXPECTED_MULT = {"USOILm": 0.5, "USTECm": 0.5, "EURGBPm": 0.5}
check("PAUSED_SYMBOLS == GBPUSDm, XAUUSDm", config.PAUSED_SYMBOLS == ["GBPUSDm", "XAUUSDm"],
      str(config.PAUSED_SYMBOLS))
check("RISK_MULTIPLIER == {USOILm, USTECm, EURGBPm} x0.5", config.RISK_MULTIPLIER == EXPECTED_MULT,
      str(config.RISK_MULTIPLIER))
check("is_paused(GBPUSDm) / is_paused(XAUUSDm)",
      config.is_paused("GBPUSDm") and config.is_paused("XAUUSDm"))
check("EURUSDm / USTECm / EURGBPm not paused",
      not any(config.is_paused(s) for s in ("EURUSDm", "USTECm", "EURGBPm")))

EXPECTED_EFFECTIVE = {
    "USOILm": 0.5, "USTECm": 0.5, "EURGBPm": 0.5,   # x0.5 policy
    "EURUSDm": 1.0, "USDJPYm": 1.0, "AUDNZDm": 1.0,  # full risk
    "GBPUSDm": 1.0, "XAUUSDm": 1.0,                  # paused, size unchanged
    "BTCUSDm": 0.5, "ETHUSDm": 0.5, "XAGUSDm": 0.5,  # base RISK_PERCENT only
}
bad = {s: (config.get_risk_percent(s), v) for s, v in EXPECTED_EFFECTIVE.items()
       if not close(config.get_risk_percent(s), v)}
check("effective risk table (11 symbols) matches W6 build", not bad, str(bad))

EXPECTED_POLICY = ("[POLICY] Competition W6 | paused=GBPUSDm,XAUUSDm | "
                   "half-risk=USOILm,USTECm,EURGBPm x0.5 | NEWS_BLOCK=on")
check("startup [POLICY] line is the W6 build line", main.policy_line() == EXPECTED_POLICY,
      main.policy_line())

# ── 5. Paused symbols with a live signal ────────────────────────────────────
print("\n[paused pairs]")
orders, log = run_cycle({"GBPUSDm": "BULLISH"})
check("GBPUSDm BULLISH -> zero orders", len(orders) == 0, str(orders))
check("GBPUSDm logs [PAUSE]", "[PAUSE] GBPUSDm" in log, log)

orders, log = run_cycle({"XAUUSDm": "BEARISH"})
check("XAUUSDm BEARISH -> zero orders", len(orders) == 0, str(orders))
check("XAUUSDm logs [PAUSE]", "[PAUSE] XAUUSDm" in log, log)

orders, log = run_cycle({"GBPUSDm": None})
check("GBPUSDm no signal -> no [PAUSE] noise", len(orders) == 0 and "[PAUSE]" not in log)

# ── 6. Half-risk sizing (all three) + full-risk controls ────────────────────
print("\n[half risk: USTEC / EURGBP / USOIL]")
for sym in ("USTECm", "EURGBPm", "USOILm"):
    orders, log = run_cycle({sym: "BULLISH"})
    check(f"{sym} places one order", len(orders) == 1, str(orders))
    if orders:
        check(f"{sym} lot = 0.2 (half of the 0.4 full-risk peer)",
              close(orders[0]["volume"], 0.2), str(orders[0]["volume"]))
        check(f"{sym} order is a BUY", orders[0]["type"] == mt5.ORDER_TYPE_BUY)
        check(f"{sym} SL below entry", orders[0]["sl"] < orders[0]["price"])
    check(f"{sym} logs [HALF_RISK] 1.00% -> 0.50%",
          f"[HALF_RISK] {sym} risk 1.00% -> 0.50%" in log, log)

print("\n[full risk controls]")
orders, log = run_cycle({"EURUSDm": "BEARISH"})
check("EURUSDm places one order", len(orders) == 1, str(orders))
if orders:
    check("EURUSDm lot unchanged at 0.4", close(orders[0]["volume"], 0.4), str(orders[0]["volume"]))
    check("EURUSDm order is a SELL", orders[0]["type"] == mt5.ORDER_TYPE_SELL)
    check("EURUSDm SL above entry", orders[0]["sl"] > orders[0]["price"])
check("EURUSDm logs no [HALF_RISK]", "[HALF_RISK]" not in log)

orders, log = run_cycle({"BTCUSDm": "BULLISH"})
check("BTCUSDm places one order", len(orders) == 1, str(orders))
if orders:
    check("BTCUSDm lot = 0.17 (0.5% base x 3.0 ATR, no multiplier)",
          close(orders[0]["volume"], 0.17), str(orders[0]["volume"]))
check("BTCUSDm logs no [HALF_RISK]", "[HALF_RISK]" not in log)

# ── 7. Pre-existing gates still intact ──────────────────────────────────────
print("\n[unchanged gates]")
INFO_OVERRIDES["EURUSDm"] = _Obj(**{**_default_info().__dict__, "spread": 999})
orders, log = run_cycle({"EURUSDm": "BULLISH"})
check("spread rejection still blocks", len(orders) == 0 and "SPREAD REJECTION" in log, log)
INFO_OVERRIDES.pop("EURUSDm", None)

INTEL["EURUSDm"] = {"H1_ATR_State": "COMPRESSION_LOW", "Macro_Risk_Sentiment": "RISK_OFF"}
orders, log = run_cycle({"EURUSDm": "BULLISH"})
check("RISK_OFF + COMPRESSION_LOW still blocks",
      len(orders) == 0 and "FILTERED: EURUSDm" in log, log)
INTEL.pop("EURUSDm", None)

orders, _ = run_cycle({"EURUSDm": "BULLISH"})
first = len(orders)
orders, log = run_cycle({"EURUSDm": "BULLISH"}, keep_bar_lock=True)
check("H4 bar-lock prevents duplicate entries on the same bar",
      first == 1 and len(orders) == 0, f"first={first} second={orders}")

# ── 8. Pause must NOT block management of open tickets ─────────────────────
print("\n[management on paused ticket]")

POSITIONS = ()
ledger.tracked_ids.clear()
ledger.entry_risk.clear()
ledger.mfe_tracker.clear()
ledger.mae_tracker.clear()

open_gbp = _Obj(
    symbol="GBPUSDm", magic=config.MAGIC_NUMBER, ticket=1, identifier=424242,
    type=0, volume=0.10, price_open=100.0, sl=98.0, profit=0.0, swap=0.0,
    time=time.time() - 3600,
)
TICKS["GBPUSDm"] = _Obj(bid=101.0, ask=101.02, time=BAR_TIME)
POSITIONS = (open_gbp,)
ORDERS.clear()
del CAPTURED[:]
trade_manager.manage_open_trades()

sltp = [o for o in ORDERS if o.get("action") == mt5.TRADE_ACTION_SLTP]
check("paused GBPUSDm open ticket is evaluated by the manager",
      ledger.entry_risk.get(424242) == 2.0, str(ledger.entry_risk.get(424242)))
check("paused GBPUSDm open ticket reaches its BE gate (SL modified)",
      len(sltp) == 1, str(ORDERS))
if sltp:
    check("BE stop sits above entry (buy, +0.5R peak)",
          sltp[0]["sl"] > open_gbp.price_open, str(sltp[0]["sl"]))
check("management emits no [PAUSE] suppression for an open ticket",
      "[PAUSE]" not in "\n".join(CAPTURED), "\n".join(CAPTURED))

orders, log = run_cycle({"GBPUSDm": "BULLISH"}, positions=(open_gbp,))
check("paused symbol with open ticket adds no new entry", len(orders) == 0, str(orders))

check("paused symbols still in SYMBOLS (management coverage)",
      all(s in config.SYMBOLS for s in config.PAUSED_SYMBOLS))
check("trade_manager.py has no pause gate",
      "is_paused" not in open("trade_manager.py", encoding="utf-8").read()
      and "PAUSED_SYMBOLS" not in open("trade_manager.py", encoding="utf-8").read())

POSITIONS = ()
TICKS.pop("GBPUSDm", None)

# ── News entry block ─────────────────────────────────────────────────────────
print("\n[news entry block]")

_TEST_WINDOW = ("2026-12-20 10:00", "2026-12-20 11:00")
_saved_windows = list(config.NEWS_BLOCK_WINDOWS_UTC)
_saved_enabled = config.NEWS_BLOCK_ENABLED
config.NEWS_BLOCK_WINDOWS_UTC = [_TEST_WINDOW]


def _restore_news():
    config.NEWS_BLOCK_WINDOWS_UTC = _saved_windows
    config.NEWS_BLOCK_ENABLED = _saved_enabled
    execution._news_block_logged.clear()


def _fixed(iso):
    return datetime.strptime(iso, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)


# config-level: pad bounds (fixed clock, no MT5)
config.NEWS_BLOCK_ENABLED = True
check("news: inside window blocks",
      config.news_block_active(now_utc=_fixed("2026-12-20 10:30:00")))
check("news: T-pad boundary blocks (inclusive)",
      config.news_block_active(now_utc=_fixed("2026-12-20 09:15:00")))
check("news: T-pad-1s does NOT block",
      not config.news_block_active(now_utc=_fixed("2026-12-20 09:14:59")))
check("news: T+pad boundary blocks (inclusive)",
      config.news_block_active(now_utc=_fixed("2026-12-20 11:45:00")))
check("news: T+pad+1s does NOT block",
      not config.news_block_active(now_utc=_fixed("2026-12-20 11:45:01")))
check("news: far outside window does not block",
      not config.news_block_active(now_utc=_fixed("2026-12-20 12:30:00")))

# enabled=False -> never blocks
config.NEWS_BLOCK_ENABLED = False
check("news: disabled never blocks", not config.news_block_active(now_utc=_fixed("2026-12-20 10:30:00")))

# execution-level: active window blocks new entry, logs [NEWS_BLOCK], no order
config.NEWS_BLOCK_ENABLED = True
saved_nba = config.news_block_active
saved_anw = config.active_news_window
config.news_block_active = lambda: True
config.active_news_window = lambda: ("TEST", "WINDOW")
execution._news_block_logged.clear()
orders, log = run_cycle({"EURUSDm": "BULLISH"})
check("news active: EURUSDm signal -> zero orders", len(orders) == 0, str(orders))
check("news active: logs [NEWS_BLOCK]", "[NEWS_BLOCK] EURUSDm" in log, log)
config.news_block_active = saved_nba
config.active_news_window = saved_anw

# execution-level: inactive window -> order placed (news not blocking)
execution._news_block_logged.clear()
orders, log = run_cycle({"EURUSDm": "BULLISH"})
check("news inactive: EURUSDm signal -> one order", len(orders) == 1, str(orders))

# management path not gated by news: open ticket still managed when news active
config.news_block_active = lambda: True
config.active_news_window = lambda: ("TEST", "WINDOW")
execution._news_block_logged.clear()
POSITIONS = ()
ledger.tracked_ids.clear()
ledger.entry_risk.clear()
ledger.mfe_tracker.clear()
ledger.mae_tracker.clear()
open_eur = _Obj(
    symbol="EURUSDm", magic=config.MAGIC_NUMBER, ticket=2, identifier=7777,
    type=0, volume=0.10, price_open=100.0, sl=98.0, profit=0.0, swap=0.0,
    time=time.time() - 7200,
)
TICKS["EURUSDm"] = _Obj(bid=101.0, ask=101.02, time=BAR_TIME)
POSITIONS = (open_eur,)
ORDERS.clear()
del CAPTURED[:]
trade_manager.manage_open_trades()
sltp = [o for o in ORDERS if o.get("action") == mt5.TRADE_ACTION_SLTP]
check("news active: open EUR ticket still managed (entry risk recorded)",
      ledger.entry_risk.get(7777) == 2.0, str(ledger.entry_risk.get(7777)))
check("news active: open EUR ticket reaches BE gate (SL modified)",
      len(sltp) == 1, str(ORDERS))
config.news_block_active = saved_nba
config.active_news_window = saved_anw
execution._news_block_logged.clear()
POSITIONS = ()
TICKS.pop("EURUSDm", None)

_restore_news()

print(f"\n{'=' * 60}\n{PASS}/{PASS + FAIL} checks passed")
if FAIL:
    print(f"{FAIL} FAILED")
    sys.exit(1)
print("Competition Week 6 offline verification green.")
