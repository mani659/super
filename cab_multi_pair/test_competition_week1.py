"""
Offline verification for Competition Week 1 (multi_pair pair pause + half risk).

Stubs MetaTrader5, signals and analytics.intelligencia, then drives the real
execution.execute_entries() to prove:

  1. GBPUSDm / XAUUSDm open NO new entries even when the signal fires
  2. the [PAUSE] gate is signal-gated (no log when there is no signal)
  3. USOILm is sized at half risk and logs [HALF_RISK]
  4. an unmultiplied symbol keeps its original lot and logs nothing
  5. open tickets on a paused symbol are not gated (still in config.SYMBOLS,
     trade_manager.py contains no pause reference)
  6. spread rejection / RISK_OFF+COMPRESSION_LOW filter / H4 bar-lock still work

No MT5 terminal, no network. Run: python test_competition_week1.py
"""

import sys
import types
import logging

# ── 1. Stub MetaTrader5 BEFORE config/execution import it ────────────────────
mt5 = types.ModuleType("MetaTrader5")
mt5.TIMEFRAME_H1 = 16385
mt5.TIMEFRAME_H4 = 16388
mt5.TRADE_ACTION_DEAL = 1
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
    #   per-lot risk = (ATR * ATR_MULT_SL / tick_size) * tick_value = 250 for ATR_MULT 2.5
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
    return _Obj(equity=EQUITY, balance=EQUITY)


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
sys.modules["MetaTrader5"] = mt5

# ── 2. Stub signal + intelligence layers ─────────────────────────────────────
SIGNALS = {}
INTEL = {}

signals_stub = types.ModuleType("signals")
signals_stub.check_h4_inversion = lambda sym: SIGNALS.get(sym)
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


# ── 4. Policy helpers ────────────────────────────────────────────────────────
print("\n[policy config]")
check("PAUSED_SYMBOLS == GBPUSDm, XAUUSDm", config.PAUSED_SYMBOLS == ["GBPUSDm", "XAUUSDm"],
      str(config.PAUSED_SYMBOLS))
check("is_paused(GBPUSDm) / is_paused(XAUUSDm)", config.is_paused("GBPUSDm") and config.is_paused("XAUUSDm"))
check("EURUSDm not paused", not config.is_paused("EURUSDm"))
check("USOILm risk 1.0 -> 0.5", close(config.get_risk_percent("USOILm"), 0.5),
      str(config.get_risk_percent("USOILm")))
check("XAUUSDm risk multiplier untouched (1.0)", close(config.get_risk_percent("XAUUSDm"), 1.0))
check("EURUSDm risk unchanged (1.0)", close(config.get_risk_percent("EURUSDm"), 1.0))
check("BTCUSDm risk unchanged (0.5)", close(config.get_risk_percent("BTCUSDm"), 0.5))
check("paused symbols still in SYMBOLS (management coverage)",
      all(s in config.SYMBOLS for s in config.PAUSED_SYMBOLS))
check("trade_manager.py has no pause gate",
      "is_paused" not in open("trade_manager.py", encoding="utf-8").read()
      and "PAUSED_SYMBOLS" not in open("trade_manager.py", encoding="utf-8").read())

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

# ── 6. Half-risk sizing ─────────────────────────────────────────────────────
print("\n[half risk]")
orders, log = run_cycle({"USOILm": "BULLISH"})
check("USOILm places one order", len(orders) == 1, str(orders))
if orders:
    check("USOILm lot = 0.2 (half of 0.4)", close(orders[0]["volume"], 0.2), str(orders[0]["volume"]))
    check("USOILm order is a BUY", orders[0]["type"] == mt5.ORDER_TYPE_BUY)
    check("USOILm SL below entry", orders[0]["sl"] < orders[0]["price"])
check("USOILm logs [HALF_RISK] with 1.00% -> 0.50%",
      "[HALF_RISK] USOILm risk 1.00% -> 0.50%" in log, log)

orders, log = run_cycle({"EURUSDm": "BEARISH"})
check("EURUSDm places one order", len(orders) == 1, str(orders))
if orders:
    check("EURUSDm lot unchanged at 0.4", close(orders[0]["volume"], 0.4), str(orders[0]["volume"]))
    check("EURUSDm order is a SELL", orders[0]["type"] == mt5.ORDER_TYPE_SELL)
    check("EURUSDm SL above entry", orders[0]["sl"] > orders[0]["price"])
check("EURUSDm logs no [HALF_RISK]", "[HALF_RISK]" not in log)

# ── 7. Pre-existing gates still intact ──────────────────────────────────────
print("\n[unchanged gates]")
INFO_OVERRIDES["EURUSDm"] = _Obj(**{**_default_info().__dict__, "spread": 999})
orders, log = run_cycle({"EURUSDm": "BULLISH"})
check("spread rejection still blocks", len(orders) == 0 and "SPREAD REJECTION" in log, log)
INFO_OVERRIDES.pop("EURUSDm", None)

INTEL["EURUSDm"] = {"H1_ATR_State": "COMPRESSION_LOW", "Macro_Risk_Sentiment": "RISK_OFF"}
orders, log = run_cycle({"EURUSDm": "BULLISH"})
check("RISK_OFF + COMPRESSION_LOW still blocks", len(orders) == 0 and "FILTERED: EURUSDm" in log, log)
INTEL.pop("EURUSDm", None)

orders, _ = run_cycle({"EURUSDm": "BULLISH"})
first = len(orders)
orders, log = run_cycle({"EURUSDm": "BULLISH"}, keep_bar_lock=True)
check("H4 bar-lock prevents duplicate entries on the same bar",
      first == 1 and len(orders) == 0, f"first={first} second={orders}")

# ── 8. Open tickets on a paused symbol are still covered ────────────────────
print("\n[open paused ticket]")
open_gbp = _Obj(symbol="GBPUSDm", magic=config.MAGIC_NUMBER, ticket=1, identifier=1, type=0)
orders, log = run_cycle({"GBPUSDm": "BULLISH"}, positions=(open_gbp,))
check("paused symbol with open ticket adds no new order", len(orders) == 0, str(orders))
check("open paused ticket adds no [PAUSE] line (skipped earlier as open)",
      "[PAUSE]" not in log, log)
check("manage loop still iterates the paused symbol",
      "pos.symbol not in config.SYMBOLS" in open("trade_manager.py", encoding="utf-8").read())

print(f"\n{'=' * 60}\n{PASS}/{PASS + FAIL} checks passed")
if FAIL:
    print(f"{FAIL} FAILED")
    sys.exit(1)
print("Competition Week 1 offline verification green.")
