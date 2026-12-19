"""
==================================================================
                   CAB MASTER - EXECUTION ENGINE
==================================================================
Manages order generation, risk calculation integrations, 
and broker execution dispatching.
==================================================================
"""

import MetaTrader5 as mt5
import logging
import config
from utils import get_atr, calculate_lot, _get_filling_mode
from signals import check_h4_inversion
from analytics.intelligencia import get_entry_intelligence

# State tracker for locking active H4 macro bars per symbol
last_h4_bars = {sym: 0 for sym in config.SYMBOLS}

# Throttle: emit [NEWS_BLOCK] once per symbol per active window per run so the
# 2s loop does not spam while a window holds. Reset by tests via run_cycle.
_news_block_logged: dict[str, tuple] = {}

def execute_entries() -> None:
    """Scans all configured symbols for macro signals and executes risk-managed entries."""
    global last_h4_bars
    
    positions = mt5.positions_get()
    open_symbols = [p.symbol for p in positions if p.magic == config.MAGIC_NUMBER] if positions else []

    for sym in config.SYMBOLS:
        if sym in open_symbols:
            continue 

        sym_info = mt5.symbol_info(sym)
        if sym_info is None or not sym_info.visible:
            continue
            
        # Ensure bar-locking matches only newly closed H4 bars
        rates = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 1)
        if rates is None or len(rates) == 0:
            continue
            
        current_h4_time = rates[0]['time']
        if current_h4_time == last_h4_bars[sym]:
            continue
        last_h4_bars[sym] = current_h4_time

        signal = check_h4_inversion(sym)
        if not signal:
            continue

        # competition pair throttle (owner-named; W1 GBP/XAU, held through W6).
        # Deliberately placed AFTER the signal so the log records a suppressed entry
        # rather than polling noise, and after the H4 bar-lock above so it fires at
        # most once per new H4 bar. Open tickets on a paused symbol are untouched —
        # management and loss caps still run.
        if config.is_paused(sym):
            logging.info(
                f"[PAUSE] {sym} — {signal} entry suppressed (owner-named competition "
                f"pair pause). Open tickets on this symbol are still managed."
            )
            continue

        # News entry block — no new orders inside a UTC news window ± pad.
        # Open positions are always managed; this gates new entries only.
        # Placed after the pause gate and before the intelligencia call so a
        # blocked window short-circuits before any order_send.
        if config.news_block_active():
            window = config.active_news_window()
            if window and _news_block_logged.get(sym) != window:
                _news_block_logged[sym] = window
                logging.info(
                    f"[NEWS_BLOCK] {sym} skip — news window active "
                    f"(entries only; open positions still managed)."
                )
            continue

        # Data-backed filter: Block entries in RISK_OFF + COMPRESSION_LOW
        intel = get_entry_intelligence(sym)
        atr_state = intel.get("H1_ATR_State", "UNKNOWN")
        risk_sentiment = intel.get("Macro_Risk_Sentiment", "UNKNOWN")
        
        if risk_sentiment == "RISK_OFF" and atr_state == "COMPRESSION_LOW":
            logging.info(f"FILTERED: {sym} [{signal}] trade blocked due to RISK_OFF + COMPRESSION_LOW.")
            continue

        pair_conf = config.PAIRS.get(sym, {"RISK_PERCENT": 1.0, "ATR_MULT_SL": 2.5})
        atr = get_atr(sym, config.TF_ATR, 14) 
        if not atr:
            continue

        sl_dist = atr * pair_conf["ATR_MULT_SL"]

        # Symbol-level risk policy multiplier, applied to EVERY symbol (W6:
        # USOILm, USTECm, EURGBPm at x0.5; all others 1.0). Formula, SL distance
        # and gates are unchanged; only the risk % fed into calculate_lot() is
        # scaled.
        base_risk_pct = pair_conf["RISK_PERCENT"]
        risk_pct = config.get_risk_percent(sym)
        lot = calculate_lot(sym, sl_dist, risk_pct)
        risk_mult = config.RISK_MULTIPLIER.get(sym, 1.0)
        if risk_mult != 1.0:
            logging.info(
                f"[HALF_RISK] {sym} risk {base_risk_pct:.2f}% -> {risk_pct:.2f}% "
                f"(x{risk_mult:g}) | Lot: {lot}"
            )
        tick = mt5.symbol_info_tick(sym)
        if tick is None:
            continue

        # Implement Configured Spread Filter
        max_spread = pair_conf.get("MAX_SPREAD", 9999)
        if sym_info.spread > max_spread:
            logging.warning(f"SPREAD REJECTION: {sym} spread {sym_info.spread} > Max {max_spread}")
            continue

        if signal == "BULLISH":
            sl = tick.bid - sl_dist
            req = {
                "action": mt5.TRADE_ACTION_DEAL, 
                "symbol": sym, 
                "volume": lot,
                "type": mt5.ORDER_TYPE_BUY, 
                "price": tick.ask, 
                "sl": sl, 
                "tp": 0.0,
                "deviation": 20, 
                "magic": config.MAGIC_NUMBER, 
                "comment": "H4_MACRO_BUY",
                "type_time": mt5.ORDER_TIME_GTC, 
                "type_filling": _get_filling_mode(sym),
            }
            res = mt5.order_send(req)
            if res and res.retcode == mt5.TRADE_RETCODE_DONE: 
                logging.info(f"ENTRY: Bought {sym} | Lot: {lot}")

        elif signal == "BEARISH":
            sl = tick.ask + sl_dist
            req = {
                "action": mt5.TRADE_ACTION_DEAL, 
                "symbol": sym, 
                "volume": lot,
                "type": mt5.ORDER_TYPE_SELL, 
                "price": tick.bid, 
                "sl": sl, 
                "tp": 0.0,
                "deviation": 20, 
                "magic": config.MAGIC_NUMBER, 
                "comment": "H4_MACRO_SELL",
                "type_time": mt5.ORDER_TIME_GTC, 
                "type_filling": _get_filling_mode(sym),
            }
            res = mt5.order_send(req)
            if res and res.retcode == mt5.TRADE_RETCODE_DONE: 
                logging.info(f"ENTRY: Sold {sym} | Lot: {lot}")