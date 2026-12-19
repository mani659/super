import MetaTrader5 as mt5
import pandas as pd
import logging
import math
import json
import os
import time
from datetime import datetime
import config
import metrics
from metrics import register_trade_context, log_structural_flip
from shared_utils import (
    _get_filling_mode,
    get_atr,
    get_adx_directional,
    check_h4_inversion,
    check_exhaustion_filter,
    check_smc_confluence,
    _close_position,
    snapshot_ltf_context,
    calculate_dynamic_lot
)

# Magic Number for Range Extraction Grid (ADX < 30)
MAGIC_GRID = 9995553
MAX_GRID_LAYERS = 5  # legacy ladder depth — superseded by config.GRID_MAX_LEGS (2) for live sizing
BASE_GRID_MULTIPLIER = 1.0 # Static base lot

# ── Grid sizing and exposure ceiling (fix-grid-sizing) ────────────────────────
# The grid's base leg used to be `max(0.01, sym_info.volume_min)` — the broker's
# minimum tradable lot, with no reference to account size or risk — while the
# inversion and continuation vectors both sized from RISK_PERCENT. The ladder was
# anchored the same way, internally re-deriving base_lot from volume_min rather
# than from the leg the basket actually held, and nothing capped the basket.
# Sep-12 audit of this bot: -$4,577 over 99 closed trades, of which USOILm -$3,196
# (two legs of 1.0 lot) and ETHUSDm -$1,305 (a ladder observed out to 1.68 lots,
# with a 46.63-lot ETH leg in the export). Both legs and the ladder are now
# risk-derived and the whole basket is bounded.
RISK_PERCENT = getattr(config, "RISK_PERCENT", 0.01)
MAX_BASKET_RISK_PCT = getattr(config, "MAX_BASKET_RISK_PCT", 0.03)

_SMART_STATE_FILE = os.path.join(os.path.dirname(__file__), "logs", "cab_state_smart_recovery.json")


def _load_smart_state():
    try:
        with open(_SMART_STATE_FILE, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


_smart_state = _load_smart_state()


def _save_smart_state():
    """Persist basket lifecycle data so closed-leg P/L survives a restart."""
    try:
        os.makedirs(os.path.dirname(_SMART_STATE_FILE), exist_ok=True)
        temp_path = _SMART_STATE_FILE + ".tmp"
        with open(temp_path, "w", encoding="utf-8") as handle:
            json.dump(_smart_state, handle, sort_keys=True)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, _SMART_STATE_FILE)
    except Exception as exc:
        logger.error(f"[SMART RECOVERY] state persistence failed: {exc}")


def _position_comment(pos):
    return str(getattr(pos, "comment", "") or "")


# ── Smart Recovery v1.1 — repetitive-log throttle (freeze §B1) ───────────────
# Emits a given (symbol, tag) at most once per state change or once per new H4
# bar id instead of every manage cycle. Applied ONLY to informational spam
# ([RETIRE] / [SMART ADDON EVAL] / [SMART ADDON SKIP]) on the SMART path; the
# legacy path and all entry/recovery/exit/harvest lines stay unthrottled.
_log_throttle = {}


def _log_throttled_ok(sym, tag, state_key, bar_id=""):
    key = (sym, tag)
    current = (str(state_key), str(bar_id))
    if _log_throttle.get(key) == current:
        return False
    _log_throttle[key] = current
    return True


def _m15_closed_bar_id(sym):
    """Closed-bar id for the LTF (default M15) — rates index 1 (completed bar).

    Used only for log throttling ([SMART TRAIL]); never for trade decisions.
    Returns "" on any fetch failure, which degrades the throttle to
    at-most-once-per-process for that symbol."""
    tf_name = str(getattr(config, "LTF_TF", "M15")).upper()
    timeframe = getattr(mt5, f"TIMEFRAME_{tf_name}", getattr(mt5, "TIMEFRAME_M15", None))
    try:
        rates = mt5.copy_rates_from_pos(sym, timeframe, 1, 1)
    except Exception:
        return ""
    if rates is None or len(rates) == 0:
        return ""
    return str(int(rates[0]["time"]))


def _smart_base_leg(basket):
    marked = [p for p in basket if _position_comment(p) == "GRID_BASE"]
    return min(marked or basket, key=lambda p: (getattr(p, "time", 0), p.ticket))


def _smart_filled_ticket(sym, comment, fallback):
    try:
        positions = mt5.positions_get() or []
        matches = [
            p for p in positions
            if p.magic == MAGIC_GRID and p.symbol == sym and _position_comment(p) == comment
        ]
        if matches:
            return int(max(matches, key=lambda p: getattr(p, "time", 0)).ticket)
    except Exception:
        pass
    return int(fallback)


def _smart_state_for(sym, basket, equity):
    base = _smart_base_leg(basket)
    state = _smart_state.get(sym)
    try:
        same_basket = state and int(state.get("base_ticket", -1)) == int(base.ticket)
    except (TypeError, ValueError):
        same_basket = False
    if not same_basket:
        comments = {_position_comment(p) for p in basket}
        opened = 2 if "GRID_RECOVERY_C" in comments else 1 if (
            "GRID_RECOVERY_B" in comments or "GRID_ADDON" in comments
        ) else 0
        recovery_positions = [
            p for p in basket
            if _position_comment(p) in ("GRID_RECOVERY_B", "GRID_RECOVERY_C", "GRID_ADDON")
        ]
        state = {
            "base_ticket": int(base.ticket),
            "base_time": int(getattr(base, "time", 0) or time.time()),
            "base_direction": "BUY" if base.type == mt5.ORDER_TYPE_BUY else "SELL",
            "base_equity": float(equity or 0.0),
            "recovery_legs_opened": opened,
            "recovery_ticket": int(recovery_positions[-1].ticket) if recovery_positions else 0,
            "first_recovery_time": int(min((getattr(p, "time", 0) for p in recovery_positions), default=0) or 0),
            "closed_leg_pnl": {},
            "awaiting_c": False,
            "pending_exit": "",
        }
        if "GRID_ADDON" in comments:
            state["legacy_compat"] = True
        _smart_state[sym] = state
        _save_smart_state()
    else:
        state["base_ticket"] = int(base.ticket)
        if not state.get("base_direction"):
            state["base_direction"] = "BUY" if base.type == mt5.ORDER_TYPE_BUY else "SELL"
    return state, base


def _smart_closed_position_pnl(ticket):
    """Return realized net P/L from MT5 history, or None while history is unavailable."""
    try:
        deals = mt5.history_deals_get(position=int(ticket))
    except Exception:
        return None
    if not deals:
        return None
    exit_entries = {
        getattr(mt5, "DEAL_ENTRY_OUT", 1),
        getattr(mt5, "DEAL_ENTRY_OUT_BY", 3),
        getattr(mt5, "DEAL_ENTRY_INOUT", 2),
    }
    if not any(getattr(deal, "entry", None) in exit_entries for deal in deals):
        return None
    return sum(
        float(getattr(deal, "profit", 0.0) or 0.0)
        + float(getattr(deal, "swap", 0.0) or 0.0)
        + float(getattr(deal, "commission", 0.0) or 0.0)
        + float(getattr(deal, "fee", 0.0) or 0.0)
        for deal in deals
    )


def _smart_cycle_pnl(state, basket):
    closed = state.setdefault("closed_leg_pnl", {})
    for ticket in list(closed):
        realized = _smart_closed_position_pnl(ticket)
        if realized is not None:
            closed[ticket] = realized
    _save_smart_state()
    realized_pnl = sum(float(value or 0.0) for value in closed.values())
    floating_pnl = sum(
        float(getattr(pos, "profit", 0.0) or 0.0)
        + float(getattr(pos, "swap", 0.0) or 0.0)
        + float(getattr(pos, "commission", 0.0) or 0.0)
        for pos in basket
    )
    return realized_pnl + floating_pnl


def _smart_record_closed_leg(state, pos):
    ticket = str(int(pos.ticket))
    state.setdefault("closed_leg_pnl", {})[ticket] = (
        float(getattr(pos, "profit", 0.0) or 0.0)
        + float(getattr(pos, "swap", 0.0) or 0.0)
        + float(getattr(pos, "commission", 0.0) or 0.0)
    )
    realized = _smart_closed_position_pnl(pos.ticket)
    if realized is not None:
        state["closed_leg_pnl"][ticket] = realized
    _save_smart_state()


def _smart_cost_exit(state, open_legs):
    total_legs = max(len(open_legs), 1 + int(state.get("recovery_legs_opened", 0)))
    return max(
        getattr(config, "GRID_COST_EXIT_USD_FLOOR", 5.0),
        getattr(config, "GRID_COST_EXIT_PER_LEG_USD", 2.0) * total_legs,
    )


def _smart_close_basket(sym, basket, reason, state=None):
    all_closed = True
    for pos in basket:
        if _close_position(pos, reason, MAGIC_GRID):
            log_structural_flip(pos.ticket, reason=reason)
        else:
            all_closed = False
    if state is not None:
        if all_closed:
            _smart_state.pop(sym, None)
            _save_smart_state()
        else:
            state["pending_exit"] = reason
            _save_smart_state()
    return all_closed


def _smart_current_time(sym):
    tick = mt5.symbol_info_tick(sym)
    tick_time = int(getattr(tick, "time", 0) or 0) if tick else 0
    return tick_time if tick_time > 0 else int(time.time())


def _smart_exit_reason(sym, basket, state, adx, now):
    """Basket-level exit decision for the SMART path.

    v1.1 freeze precedence (docs/smart_recovery_v1_1_design_freeze.md §B):
      1. GRID_EQUITY_STOP        (2% equity fuse, hard)
      2. GRID_KILL_ADX35         (H4 ADX >= 35, hard)
      3. GRID_BE_RECOVERY        (basket P/L >= BE + costs, recovery cycle active)
      4. GRID_BASKET_PEAK_RETRACE(floating retraces BASKET_PEAK_RETRACE_FRAC from
                                  peak floating profit; armed only after the peak
                                  was strictly positive; multi-leg only)
      5. (lone-BASE half@VWAP / trail is handled in _smart_manage_positions, not here)
      6. GRID_TIME_STOP          (ONLY when MULTI_LEG_TIME_STOP_ENABLED, rollback fuse)

    All P/L runs through the single mixed buy/sell helper `_smart_cycle_pnl`,
    shared with the equity fuse and the BE exit.
    """
    cycle_pnl = _smart_cycle_pnl(state, basket)
    reference_equity = float(state.get("base_equity", 0.0) or 0.0)
    fuse = reference_equity * getattr(config, "BASKET_EQUITY_STOP_PCT", 0.02)
    if fuse > 0 and cycle_pnl <= -fuse:
        return "GRID_EQUITY_STOP", cycle_pnl
    if adx >= 35.0:
        return "GRID_KILL_ADX35", cycle_pnl
    if int(state.get("recovery_legs_opened", 0)) > 0:
        # (3) BE + costs — primary multi-leg exit
        if cycle_pnl >= _smart_cost_exit(state, basket):
            return "GRID_BE_RECOVERY", cycle_pnl
        # (4) v1.1 freeze §B4: lock the basket peak. Track the best cumulative
        # cycle P/L seen while the basket is open; flatten if it retraces 40%
        # from that peak. Peak must have been strictly positive to arm.
        peak = float(state.get("basket_peak_mfe", 0.0) or 0.0)
        if cycle_pnl > peak:
            state["basket_peak_mfe"] = cycle_pnl
            _save_smart_state()
            peak = cycle_pnl
        if peak > 0.0:
            retrace_frac = float(getattr(config, "BASKET_PEAK_RETRACE_FRAC", 0.40))
            if cycle_pnl <= peak * (1.0 - retrace_frac):
                return "GRID_BASKET_PEAK_RETRACE", cycle_pnl
    # 6 v1.1 freeze §B5: time stop disabled by default (no-swap account; Week 2
    # evidence: timer killed mid-repair hedges). Kept behind the flag for rollback.
    first_recovery = int(state.get("first_recovery_time", 0) or 0)
    if getattr(config, "MULTI_LEG_TIME_STOP_ENABLED", True) and first_recovery:
        max_hours = float(getattr(config, "MULTI_LEG_MAX_HOURS", 24))
        if now - first_recovery >= max_hours * 3600:
            return "GRID_TIME_STOP", cycle_pnl
    return "", cycle_pnl


def _smart_structure_state(sym, base_is_buy):
    n = max(1, int(getattr(config, "AGAINST_RUN_N", 4)))
    tf_name = str(getattr(config, "LTF_TF", "M15")).upper()
    timeframe = getattr(mt5, f"TIMEFRAME_{tf_name}", getattr(mt5, "TIMEFRAME_M15", None))
    try:
        rates = mt5.copy_rates_from_pos(sym, timeframe, 1, n + 1)
    except Exception:
        rates = None
    if rates is None or len(rates) < n + 1:
        return "CHOP", 0, [], n, tf_name
    bars = sorted(list(rates), key=lambda bar: int(bar["time"]))

    def break_against(current, previous):
        return current["close"] < previous["low"] if base_is_buy else current["close"] > previous["high"]

    def break_with(current, previous):
        return current["close"] > previous["high"] if base_is_buy else current["close"] < previous["low"]

    against_count = 0
    with_count = 0
    for index in range(len(bars) - 1, 0, -1):
        if break_against(bars[index], bars[index - 1]) and with_count == 0:
            against_count += 1
        else:
            break
    for index in range(len(bars) - 1, 0, -1):
        if break_with(bars[index], bars[index - 1]) and against_count == 0:
            with_count += 1
        else:
            break
    state = "AGAINST" if against_count >= n else "WITH" if with_count >= n else "CHOP"
    count = against_count if state == "AGAINST" else with_count if state == "WITH" else max(against_count, with_count)
    bar_times = [int(bar["time"]) for bar in bars[-n:]]
    return state, count, bar_times, n, tf_name


def _smart_floor_volume(volume, sym_info):
    step = float(sym_info.volume_step) if sym_info.volume_step > 0 else 0.01
    return math.floor((float(volume) + 1e-12) / step) * step


def _smart_base_lot(sym_info, sl_dist, equity):
    per_lot_risk = _grid_risk_per_lot(sym_info, sl_dist)
    basket_budget = float(equity) * MAX_BASKET_RISK_PCT
    base_budget = basket_budget * float(getattr(config, "BASE_RISK_FRAC", 0.25))
    if per_lot_risk <= 0 or base_budget <= 0:
        return 0.0, base_budget
    lot = _smart_floor_volume(base_budget / per_lot_risk, sym_info)
    if lot < float(sym_info.volume_min):
        lot = 0.0
    return min(lot, float(sym_info.volume_max)), base_budget


def _smart_recovery_lot(sym_info, loss_to_cover, base_open, current_price, h4_atr, open_legs, equity):
    """Size an AGAINST-state recovery leg within the remaining gross-risk budget."""
    try:
        if sym_info is None or sym_info.point <= 0 or h4_atr <= 0:
            return None, {"reason": "bad_inputs"}
        tick_value = float(sym_info.trade_tick_value)
        tick_size = float(sym_info.trade_tick_size)
        if tick_value <= 0 or tick_size <= 0:
            return None, {"reason": "no_tick_value"}
        point_value = tick_value / (tick_size / sym_info.point)
        per_price = point_value / sym_info.point
        if per_price <= 0:
            return None, {"reason": "no_point_value"}

        loss = max(0.0, float(loss_to_cover))
        cost_buffer = max(
            getattr(config, "GRID_COST_BUFFER_USD_FLOOR", 5.0),
            getattr(config, "GRID_COST_BUFFER_PCT", 0.05) * loss,
        )
        need = loss + cost_buffer
        adverse_distance = abs(float(base_open) - float(current_price))
        recovery_dist = max(
            0.5 * adverse_distance,
            float(getattr(config, "GRID_RECOVERY_DIST_ATR", 0.25)) * h4_atr,
        )
        raw_lot = need / max(recovery_dist * per_price, 1e-12)
        risk_per_lot = _grid_risk_per_lot(sym_info, h4_atr * config.ATR_MULT_SL)
        cap_equity = float(equity or 0.0)
        total_cap = cap_equity * MAX_BASKET_RISK_PCT
        used_risk = risk_per_lot * sum(float(pos.volume) for pos in open_legs)
        remaining = max(0.0, total_cap - used_risk)
        cap_lot = remaining / risk_per_lot if risk_per_lot > 0 else 0.0
        candidate = min(raw_lot, cap_lot, float(sym_info.volume_max))
        lot = _smart_floor_volume(candidate, sym_info)
        if lot < float(sym_info.volume_min) and cap_lot + 1e-12 >= float(sym_info.volume_min):
            lot = float(sym_info.volume_min)
        coverage = lot * recovery_dist * per_price
        coverage_ratio = coverage / need if need > 0 else 1.0
        info = {
            "loss_to_cover": loss,
            "cost_buffer": cost_buffer,
            "need": need,
            "recovery_dist": recovery_dist,
            "raw_lot": raw_lot,
            "final_lot": lot,
            "used_risk": used_risk,
            "remaining_risk": remaining,
            "risk_cap": total_cap,
            "coverage": coverage,
            "coverage_ratio": coverage_ratio,
        }
        if lot < float(sym_info.volume_min) or coverage_ratio < 0.50:
            info["reason"] = "cap_fail"
            return None, info
        return lot, info
    except Exception as exc:
        return None, {"reason": f"error:{exc}"}


def _register_smart_grid_trade(sym, signal, adx, spread_pips, tick, rates_h4, sym_info, lot, res, comment):
    try:
        point_value = sym_info.trade_tick_value / (sym_info.trade_tick_size / sym_info.point)
        risk_amount = (config.ATR_MULT_SL * get_atr(sym, mt5.TIMEFRAME_H4, config.ATR_PERIOD)
                       / sym_info.point) * point_value * float(lot)
    except Exception:
        risk_amount = 0.0
    try:
        h = datetime.utcfromtimestamp(tick.time).hour
    except Exception:
        h = 0
    sess = "ASIAN" if h < 7 else "LONDON" if h < 12 else "LONDON_NY" if h < 17 else "NY" if h < 22 else "LATE_NY"
    ltf = snapshot_ltf_context(sym, signal)
    register_trade_context(
        ticket=res.order, risk_amount=risk_amount, spread=round(spread_pips, 2),
        slippage=0.0, exhaustion_state=False, volume=rates_h4[0]["tick_volume"],
        smc_confluence="GRID_SMART_RECOVERY", adx=adx, plus_di=0.0, minus_di=0.0,
        ema50=0.0, session=sess, subtype=comment, **ltf
    )


# ── Broker airbag SL helpers (P0 robustness 2026-12-13) ──────────────────────
# Airbag only: offline / gap fence. The online path (D1 at -0.75R, recovery band)
# acts first, so the airbag sits far outside it. See config.GRID_BROKER_SL_R.
AIRBAG_R_MULT_DEFAULT = 2.5


def _grid_airbag_sl(sym_info, is_buy, entry_price, risk_distance):
    """Broker airbag stop price for a Grid entry leg. 0.0 when not computable.

    SL = entry ± (GRID_BROKER_SL_R x entry risk distance). The risk distance is
    the same ATR leg used for BASE sizing and for the stored `risk_amount`.
    """
    try:
        mult = float(getattr(config, "GRID_BROKER_SL_R", AIRBAG_R_MULT_DEFAULT))
        if mult <= 0 or risk_distance <= 0 or entry_price <= 0:
            return 0.0
        if is_buy:
            raw = entry_price - mult * risk_distance
        else:
            raw = entry_price + mult * risk_distance
        if raw <= 0:
            return 0.0
        return round(raw, int(sym_info.digits))
    except Exception:
        return 0.0


def _log_airbag(sym, is_buy, entry_price, sl, sym_info):
    digits = int(getattr(sym_info, "digits", 5))
    logger.info(
        f"[GRID BROKER_SL] {sym} side={'BUY' if is_buy else 'SELL'} "
        f"entry={entry_price:.{digits}f} sl={sl:.{digits}f} "
        f"R_mult={float(getattr(config, 'GRID_BROKER_SL_R', AIRBAG_R_MULT_DEFAULT))} airbag=1"
    )


def _smart_send_recovery(sym, direction_is_buy, comment, lot, adx, spread_pips,
                         tick, rates_h4, sym_info, state, atr):
    order_type = mt5.ORDER_TYPE_BUY if direction_is_buy else mt5.ORDER_TYPE_SELL
    price = tick.ask if direction_is_buy else tick.bid
    risk_distance = float(atr) * config.ATR_MULT_SL
    airbag_sl = _grid_airbag_sl(sym_info, direction_is_buy, price, risk_distance)
    req = {
        "action": mt5.TRADE_ACTION_DEAL, "symbol": sym, "volume": float(lot),
        "type": order_type, "price": price, "sl": airbag_sl, "tp": 0.0,
        "deviation": 20, "magic": MAGIC_GRID, "comment": comment,
        "type_time": mt5.ORDER_TIME_GTC, "type_filling": _get_filling_mode(sym),
    }
    if airbag_sl > 0:
        _log_airbag(sym, direction_is_buy, price, airbag_sl, sym_info)
    res = mt5.order_send(req)
    if not res or res.retcode != mt5.TRADE_RETCODE_DONE:
        logger.error(f"[{sym}] {comment} failed. Retcode: {res.retcode if res else 'None'}")
        return False
    _register_smart_grid_trade(
        sym, "BULLISH" if direction_is_buy else "BEARISH", adx,
        spread_pips, tick, rates_h4, sym_info, lot, res, comment,
    )
    state["recovery_legs_opened"] = int(state.get("recovery_legs_opened", 0)) + 1
    state["recovery_ticket"] = _smart_filled_ticket(sym, comment, res.order)
    state["first_recovery_time"] = int(state.get("first_recovery_time", 0) or tick.time or time.time())
    state["awaiting_c"] = False
    _save_smart_state()
    logger.info(f"[SMART RECOVERY] {comment} {sym} dir={'BUY' if direction_is_buy else 'SELL'} lot={lot:.2f} ADX={adx:.1f}")
    return True


def _smart_cap_fail(sym, basket, state, info):
    logger.warning(
        f"[SMART RECOVERY] CAP_FAIL {sym} — recovery lot cannot cover 50% of need "
        f"within remaining basket risk; flattening {len(basket)} leg(s). details={info}"
    )
    _smart_close_basket(sym, basket, "GRID_CAP_FAIL_FLATTEN", state)


def _smart_partial_close(sym, pos, volume, reason="GRID_VWAP_PARTIAL"):
    """Close `volume` lots of an open SMART-path position at market.

    This is a normal opposite-side partial deal against `position` (a closing
    deal carries no SL of its own). MT5 keeps the position's broker airbag SL
    on the remainder, and no manage path strips it. Returns True on DONE. Used
    only by the v1.1 lone-BASE half@VWAP rule (freeze §B3); never on recovery legs.
    """
    try:
        is_sell_position = pos.type == mt5.ORDER_TYPE_SELL
        closing_type = mt5.ORDER_TYPE_BUY if is_sell_position else mt5.ORDER_TYPE_SELL
        close_price_tick = mt5.symbol_info_tick(sym)
        if close_price_tick is None:
            logger.error(f"[{sym}] partial close failed: no tick")
            return False
        price = close_price_tick.ask if closing_type == mt5.ORDER_TYPE_BUY else close_price_tick.bid
        req = {
            "action": mt5.TRADE_ACTION_DEAL, "symbol": sym,
            "position": int(pos.ticket), "volume": float(volume),
            "type": closing_type, "price": price, "sl": 0.0, "tp": 0.0,
            "deviation": 20, "magic": MAGIC_GRID, "comment": reason,
            "type_time": mt5.ORDER_TIME_GTC, "type_filling": _get_filling_mode(sym),
        }
        res = mt5.order_send(req)
        if res and res.retcode == mt5.TRADE_RETCODE_DONE:
            return True
        logger.error(
            f"[{sym}] {reason} partial close failed. Retcode: {res.retcode if res else 'None'}"
        )
    except Exception as exc:
        logger.error(f"[{sym}] {reason} partial close error: {exc}")
    return False


def _smart_entry_risk(base, state=None):
    """Stored entry risk_amount for a BASE ticket (same unit as R in metrics).

    Resolution order: live `metrics.trade_context[ticket]["risk_amount"]`, then a
    value cached on the smart state from an earlier cycle. Never inferred from
    price/ATR. A successful read is cached so a restart that loses the live
    context can still gate the ticket it already saw.
    """
    risk = 0.0
    try:
        ctx = metrics.trade_context.get(int(base.ticket), {})
        risk = float(ctx.get("risk_amount", 0.0) or 0.0)
    except Exception:
        risk = 0.0
    if risk <= 0 and state is not None:
        try:
            risk = float(state.get("base_risk_amount", 0.0) or 0.0)
        except Exception:
            risk = 0.0
    if risk > 0 and state is not None and not state.get("base_risk_amount"):
        state["base_risk_amount"] = risk
        _save_smart_state()
    return risk if risk > 0 else 0.0


def _smart_chop_loss_gate(sym, basket, state, cycle_pnl):
    """D1 (freeze 2026-11-28): flatten a lone BASE at -0.75 x stored entry risk.

    Scope: called only from `_smart_lone_base_manage`, i.e. exactly one GRID_BASE
    leg and no recovery leg has ever opened in this cycle. Recovery books never
    reach this function, so their existing fuses are untouched.

    Precedence: the ADX >= 35 kill is evaluated earlier in `_smart_exit_reason`,
    so if both are true the `GRID_KILL_ADX35` tag wins and this gate never runs
    that cycle. Otherwise D1 runs before the VWAP partial / trail path.

    Missing risk: skip with a throttled log; risk is never inferred from price.
    """
    if not getattr(config, "CHOP_LOSS_GATE_ENABLED", False):
        return False
    base = basket[0]
    risk = _smart_entry_risk(base, state)
    if risk <= 0:
        if _log_throttled_ok(sym, "CHOP_NO_RISK", "chop", _m15_closed_bar_id(sym)):
            logger.info(
                f"[SMART CHOP LOSS] {sym} skipped — no stored entry risk_amount "
                f"for ticket #{base.ticket}; D1 cannot size -0.75R"
            )
        return False
    gate_r = float(getattr(config, "CHOP_LOSS_GATE_R", 0.75))
    threshold = -gate_r * risk
    if cycle_pnl > threshold:
        return False
    logger.info(
        f"[SMART CHOP LOSS] {sym} floating=${cycle_pnl:.2f} risk=${risk:.2f} "
        f"threshold=${threshold:.2f} (-{gate_r:g}R) — flatten"
    )
    _smart_close_basket(sym, basket, "GRID_CHOP_LOSS_075R", state)
    return True


def _smart_lone_base_manage(sym, basket, state, cycle_pnl, at_vwap, sym_info, atr, adx):
    """v1.1 freeze §B3 — lone-BASE exit (exactly one leg, no recovery leg has ever
    opened in this cycle: state['lone_base'] is only maintained then).

    - Peak MFE: running best cumulative floating P/L of the basket (single helper
      sign convention as BE/fuse). Tracked across the partial: pre-partial, on
      the full size; post-partial on the remaining size (carried, never reset —
      the conservative reading of the freeze: the trail locks more, not less).
    - VWAP touch: close 50% at market (GRID_VWAP_PARTIAL), arm the trail on the
      remainder, and stop using the VWAP full close (the trail owns the rest).
    - MFE arm: if no VWAP touch, arm the same trail once peak >= 1.0R risk money.
    - Trail stop = max(BE + costs floor, peak - LONE_BASE_TRAIL_MFE_FRAC * peak);
      close ALL remaining volume at trigger (GRID_TRAIL_EXIT).

    Min-lot safety (documented branch): if the 50% partial (or its remainder)
    rounds below the broker minimum lot, the whole position is closed at market
    with GRID_VWAP_TARGET instead — never leave an unfillable remainder.
    """
    base = basket[0]
    if _smart_chop_loss_gate(sym, basket, state, cycle_pnl):
        return
    step = float(sym_info.volume_step) if sym_info.volume_step > 0 else 0.01
    total_volume = float(base.volume)
    lone = state.setdefault("lone_base", {})
    lone.setdefault("partial_done", False)
    lone.setdefault("trail_armed", False)
    lone.setdefault("peak_mfe", 0.0)
    partial_done = bool(lone.get("partial_done"))
    trail_armed = bool(lone.get("trail_armed"))
    peak = float(lone.get("peak_mfe", 0.0) or 0.0)
    if cycle_pnl > peak:
        peak = cycle_pnl
        lone["peak_mfe"] = peak
        _save_smart_state()

    # Arm the trail without a VWAP touch once the best floating P/L reaches
    # 1.0 x the leg's notional risk money (ATR_MULT_SL stop distance, same
    # convention as the entry risk logged in [SMART BASE ENTRY]).
    risk_money = 0.0
    if atr > 0:
        risk_money = _grid_risk_per_lot(sym_info, atr * config.ATR_MULT_SL) * total_volume
    arm_money = float(getattr(config, "LONE_BASE_TRAIL_ARM_R", 1.0)) * risk_money
    if not trail_armed and risk_money > 0 and peak >= arm_money:
        trail_armed = True
        lone["trail_armed"] = True
        _save_smart_state()
        logger.info(
            f"[SMART BASE TRAIL ARM] {sym} MFE ${peak:.2f} >= {arm_money:.2f} "
            f"(1.0R, no VWAP touch) — trail armed on full size"
        )

    if at_vwap and not partial_done:
        partial = _smart_floor_volume(total_volume * float(getattr(config, "LONE_BASE_VWAP_PARTIAL_FRAC", 0.50)), sym_info)
        remaining = round(total_volume - partial, 10)
        min_lot = float(sym_info.volume_min)
        if partial < min_lot or remaining < min_lot:
            logger.info(
                f"[SMART BASE PARTIAL] {sym} partial {partial:.2f} invalid below min lot "
                f"(min={min_lot:.2f}) — min-lot fallback: full close at VWAP"
            )
            _smart_close_basket(sym, basket, "GRID_VWAP_TARGET", state)
            return
        if _smart_partial_close(sym, base, partial, "GRID_VWAP_PARTIAL"):
            lone["partial_done"] = True
            lone["trail_armed"] = True
            _save_smart_state()
            log_structural_flip(base.ticket, reason="GRID_VWAP_PARTIAL")
            logger.info(
                f"[SMART BASE PARTIAL] {sym} closed {partial:.2f}/{total_volume:.2f} at VWAP "
                f"(GRID_VWAP_PARTIAL); remainder {remaining:.2f} switches to trail"
            )
        return

    if not trail_armed or peak <= 0:
        return

    cost_floor = _smart_cost_exit(state, basket)
    stop_level = max(
        cost_floor,
        peak - float(getattr(config, "LONE_BASE_TRAIL_MFE_FRAC", 0.40)) * peak,
    )

    # Observability only (freeze §B1 discipline): print the LIVE trail floor at
    # most once per closed M15 bar while a lone-BASE remainder is trailed, plus
    # the first armed cycle. Same stop definition as the exit right below —
    # no second contract. floating = cycle_pnl (the value the exit compares).
    trail_bar_id = _m15_closed_bar_id(sym)
    if _log_throttled_ok(sym, "TRAIL_STATUS", "trail", trail_bar_id):
        logger.info(
            f"[SMART TRAIL] {sym} floating=${cycle_pnl:.2f} peak=${peak:.2f} "
            f"stop=${stop_level:.2f} locked>=${stop_level:.2f} | "
            f"vol={base.volume} armed=1 partial={1 if partial_done else 0}"
        )

    if cycle_pnl <= stop_level:
        logger.info(
            f"[SMART BASE TRAIL] {sym} trail exit — cycle_pnl ${cycle_pnl:.2f} <= stop "
            f"${stop_level:.2f} (peak ${peak:.2f}, ADX={adx:.1f})"
        )
        _smart_close_basket(sym, basket, "GRID_TRAIL_EXIT", state)


def _smart_manage_positions():
    positions = mt5.positions_get()
    if not positions:
        return
    grid_positions = [p for p in positions if p.magic == MAGIC_GRID]
    baskets = {}
    for pos in grid_positions:
        baskets.setdefault(pos.symbol, []).append(pos)

    for sym, basket in baskets.items():
        sym_info = mt5.symbol_info(sym)
        account = mt5.account_info()
        if not sym_info or not account:
            continue
        state, base = _smart_state_for(sym, basket, account.equity)
        if state.get("pending_exit"):
            _smart_close_basket(sym, basket, state["pending_exit"], state)
            continue
        adx, _, _ = get_adx_directional(sym, mt5.TIMEFRAME_H4, 14)
        now = _smart_current_time(sym)
        reason, cycle_pnl = _smart_exit_reason(sym, basket, state, adx, now)
        if reason:
            logger.warning(f"[SMART RECOVERY] {sym} closing basket reason={reason} pnl=${cycle_pnl:.2f} ADX={adx:.1f}")
            _smart_close_basket(sym, basket, reason, state)
            continue

        # Existing pre-v1 same-direction baskets remain managed as such, but
        # are not converted mid-flight into an A/B/C recovery cycle.
        if state.get("legacy_compat"):
            if len(basket) >= 2 and cycle_pnl >= _smart_cost_exit(state, basket):
                _smart_close_basket(sym, basket, "GRID_BE_RECOVERY", state)
                continue
            total_volume = sum(float(p.volume) for p in basket)
            vwap = sum(float(p.volume) * float(p.price_open) for p in basket) / total_volume
            atr = get_atr(sym, mt5.TIMEFRAME_H4, config.ATR_PERIOD)
            tick = mt5.symbol_info_tick(sym)
            if not atr or not tick:
                continue
            is_buy = basket[0].type == mt5.ORDER_TYPE_BUY
            px = tick.bid if is_buy else tick.ask
            target = vwap + 0.5 * atr if is_buy else vwap - 0.5 * atr
            if (is_buy and px >= target) or (not is_buy and px <= target):
                _smart_close_basket(sym, basket, "GRID_VWAP_TARGET", state)
            continue

        # Do not allow indicator-data failures to suppress monetary/time exits.
        recovery_started = int(state.get("recovery_legs_opened", 0)) > 0
        if recovery_started and cycle_pnl >= _smart_cost_exit(state, basket):
            _smart_close_basket(sym, basket, "GRID_BE_RECOVERY", state)
            continue
        open_recoveries = [
            p for p in basket
            if _position_comment(p) in ("GRID_RECOVERY_B", "GRID_RECOVERY_C")
            or int(p.ticket) == int(state.get("recovery_ticket", 0) or 0)
        ]
        if len(basket) != 1 or (recovery_started and open_recoveries):
            continue

        atr = get_atr(sym, mt5.TIMEFRAME_H4, config.ATR_PERIOD)
        tick = mt5.symbol_info_tick(sym)
        if not atr or not tick:
            continue
        is_buy = base.type == mt5.ORDER_TYPE_BUY
        total_volume = sum(float(p.volume) for p in basket)
        vwap = sum(float(p.volume) * float(p.price_open) for p in basket) / total_volume
        target = vwap + 0.5 * atr if is_buy else vwap - 0.5 * atr
        current_price = tick.bid if is_buy else tick.ask
        at_vwap = (is_buy and current_price >= target) or (not is_buy and current_price <= target)
        if recovery_started:
            # Post-flip single BASE (awaiting C or B already booked): keep the
            # plain v1 VWAP full scrape. The v1.1 lone-BASE half@VWAP + trail
            # below applies only to baskets where no recovery leg has EVER
            # been opened (freeze §B3 "no recovery leg open").
            if at_vwap:
                logger.info(f"[GRID HARVEST] BASE scrape for {sym} at VWAP target. ADX={adx:.1f}")
                _smart_close_basket(sym, basket, "GRID_VWAP_TARGET", state)
            continue

        # v1.1 freeze §B3: lone-BASE half@VWAP + trail.
        _smart_lone_base_manage(sym, basket, state, cycle_pnl, at_vwap, sym_info, atr, adx)


def _smart_execute_entries():
    positions = mt5.positions_get()
    grid_positions = [p for p in positions if p.magic == MAGIC_GRID] if positions else []
    baskets = {}
    for pos in grid_positions:
        baskets.setdefault(pos.symbol, []).append(pos)

    for sym in config.SYMBOLS:
        if sym in config.RETIRED_SYMBOLS:
            # v1.1 freeze §B1: state never changes -> log once per process, not every cycle.
            if _log_throttled_ok(sym, "RETIRE", "retired"):
                logger.info(f"[RETIRE] {sym} blocked from new Grid entries")
            continue
        sym_info = mt5.symbol_info(sym)
        if sym_info is None or not sym_info.visible:
            continue
        rates_h4 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 1)
        if rates_h4 is None or len(rates_h4) == 0:
            continue
        current_h4_time = rates_h4[0]["time"]
        adx, _, _ = get_adx_directional(sym, mt5.TIMEFRAME_H4, 14)
        atr = get_atr(sym, mt5.TIMEFRAME_H4, config.ATR_PERIOD)
        tick = mt5.symbol_info_tick(sym)
        account = mt5.account_info()
        if not atr or atr <= 0 or tick is None or account is None or account.equity <= 0:
            continue

        pip_size = sym_info.point * (10 if sym_info.digits in (3, 5) else 1)
        spread_pips = sym_info.spread * sym_info.point / pip_size if pip_size > 0 else math.inf
        max_spread = 1500.0 if "BTC" in sym or "ETH" in sym else 3.0
        if spread_pips > max_spread:
            continue

        basket = baskets.get(sym, [])
        if not basket:
            # BASE product remains H4 inversion in the low-ADX regime.
            if adx >= 30.0 or current_h4_time == last_h4_bar[sym]:
                continue
            signal = check_h4_inversion(sym)
            if signal not in ("BULLISH", "BEARISH"):
                continue
            sl_distance = atr * config.ATR_MULT_SL
            lot, base_budget = _smart_base_lot(sym_info, sl_distance, account.equity)
            projected = _grid_risk_per_lot(sym_info, sl_distance) * lot
            risk_cap = account.equity * MAX_BASKET_RISK_PCT
            if lot <= 0 or projected > risk_cap:
                logger.warning(f"[{sym}] SMART BASE blocked: no volume fits BASE budget ${base_budget:.2f}")
                last_h4_bar[sym] = current_h4_time
                continue
            if config.news_entry_block(sym, logger):
                continue
            is_buy = signal == "BULLISH"
            order_type = mt5.ORDER_TYPE_BUY if is_buy else mt5.ORDER_TYPE_SELL
            price = tick.ask if is_buy else tick.bid
            airbag_sl = _grid_airbag_sl(sym_info, is_buy, price, sl_distance)
            req = {
                "action": mt5.TRADE_ACTION_DEAL, "symbol": sym, "volume": float(lot),
                "type": order_type, "price": price, "sl": airbag_sl, "tp": 0.0,
                "deviation": 20, "magic": MAGIC_GRID, "comment": "GRID_BASE",
                "type_time": mt5.ORDER_TIME_GTC, "type_filling": _get_filling_mode(sym),
            }
            if airbag_sl > 0:
                _log_airbag(sym, is_buy, price, airbag_sl, sym_info)
            last_h4_bar[sym] = current_h4_time
            res = mt5.order_send(req)
            if res and res.retcode == mt5.TRADE_RETCODE_DONE:
                _register_smart_grid_trade(sym, signal, adx, spread_pips, tick, rates_h4, sym_info, lot, res, "GRID_BASE")
                base_ticket = _smart_filled_ticket(sym, "GRID_BASE", res.order)
                _smart_state[sym] = {
                    "base_ticket": base_ticket, "base_time": int(tick.time or time.time()),
                    "base_direction": "BUY" if is_buy else "SELL", "base_equity": float(account.equity),
                    "recovery_legs_opened": 0, "recovery_ticket": 0, "first_recovery_time": 0,
                    "closed_leg_pnl": {}, "awaiting_c": False, "pending_exit": "",
                }
                _save_smart_state()
                logger.info(
                    f"[SMART BASE ENTRY] {sym} {signal} lot={lot:.2f} "
                    f"risk=${projected:.2f}/${risk_cap:.2f} "
                    f"BASE_RISK_FRAC={getattr(config, 'BASE_RISK_FRAC', 0.25)} ADX={adx:.1f}"
                )
            else:
                logger.error(f"[{sym}] Smart Grid BASE entry failed. Retcode: {res.retcode if res else 'None'}")
            continue

        state, base = _smart_state_for(sym, basket, account.equity)
        if state.get("pending_exit"):
            _smart_close_basket(sym, basket, state["pending_exit"], state)
            continue
        if state.get("legacy_compat"):
            continue

        reason, cycle_pnl = _smart_exit_reason(sym, basket, state, adx, _smart_current_time(sym))
        if reason:
            _smart_close_basket(sym, basket, reason, state)
            continue

        base_is_buy = base.type == mt5.ORDER_TYPE_BUY
        base_direction = "BUY" if base_is_buy else "SELL"
        structure, count, bar_times, n, tf_name = _smart_structure_state(sym, base_is_buy)
        # v1.1 freeze §B1: addon-eval state line once per state change or per H4 bar.
        if _log_throttled_ok(sym, "ADDON_EVAL", f"{structure}:{count}", current_h4_time):
            logger.info(
                f"[SMART ADDON EVAL] {sym} state={structure} consecutive={count}/{n} tf={tf_name} "
                f"bars={bar_times} base_dir={base_direction} legs_open={len(basket)} "
                f"legs_used={1 + int(state.get('recovery_legs_opened', 0))} cycle_pnl=${cycle_pnl:.2f}"
            )

        recovery_open = [p for p in basket if _position_comment(p) in ("GRID_RECOVERY_B", "GRID_RECOVERY_C")]
        if not recovery_open and state.get("recovery_ticket"):
            recovery_open = [p for p in basket if int(p.ticket) == int(state["recovery_ticket"])]
        recoveries_opened = int(state.get("recovery_legs_opened", 0))

        # First recovery: same ATR spacing as the existing Grid addon, but only
        # after the deterministic AGAINST state is confirmed on completed bars.
        if len(basket) == 1 and recoveries_opened == 0:
            trigger_price = tick.ask if base_is_buy else tick.bid
            adverse = max(0.0, base.price_open - trigger_price) if base_is_buy else max(0.0, trigger_price - base.price_open)
            required = atr
            if adverse < required:
                continue
            if structure != "AGAINST":
                if _log_throttled_ok(sym, "ADDON_SKIP", f"SKIP_{structure}", current_h4_time):
                    logger.info(f"[SMART ADDON SKIP] {sym} reason=SKIP_{structure} adverse={adverse:.5f} step={required:.5f}")
                continue
            if adx >= 35.0:
                continue
            base_loss = max(0.0, -(float(getattr(base, "profit", 0.0) or 0.0) + float(getattr(base, "swap", 0.0) or 0.0)))
            # B enters opposite BASE, so use the executable bid for a sell
            # recovery or ask for a buy recovery in the distance calculation.
            recovery_entry_price = tick.bid if base_is_buy else tick.ask
            lot, sizing = _smart_recovery_lot(
                sym_info, base_loss, base.price_open, recovery_entry_price, atr, basket,
                float(state.get("base_equity", account.equity)),
            )
            logger.info(
                f"[SMART ADDON SIZE] {sym} leg=B base_loss=${base_loss:.2f} need=${sizing.get('need', 0.0):.2f} "
                f"raw_lot={sizing.get('raw_lot', 0.0):.4f} final_lot={sizing.get('final_lot', 0.0):.2f} "
                f"coverage={sizing.get('coverage_ratio', 0.0):.1%} risk_used=${sizing.get('used_risk', 0.0):.2f} "
                f"risk_left=${sizing.get('remaining_risk', 0.0):.2f}/{sizing.get('risk_cap', 0.0):.2f}"
            )
            if lot is None:
                _smart_cap_fail(sym, basket, state, sizing)
                continue
            # v1.1 freeze §B6: with BASE at 25% budget, B should cover the whole
            # need; warn when the risk clamp leaves the hole partially covered.
            if float(sizing.get("coverage_ratio", 1.0)) < 1.0:
                logger.warning(
                    f"[SMART RECOVERY] {sym} leg=B coverage={sizing.get('coverage_ratio', 0.0):.1%} "
                    f"< 100% of need (${sizing.get('need', 0.0):.2f}) after risk clamp — hole may persist"
                )
            if config.news_entry_block(sym, logger):
                continue
            if not _smart_send_recovery(sym, not base_is_buy, "GRID_RECOVERY_B", lot, adx, spread_pips, tick, rates_h4, sym_info, state, atr):
                _smart_close_basket(sym, basket, "GRID_RECOVERY_SEND_FAIL_FLATTEN", state)
            continue

        # C: if the confirmed state flips back with BASE, close B first, book its
        # realized result, and open C only for the remaining basket hole.
        if recoveries_opened == 1 and recovery_open and structure == "WITH":
            b_leg = recovery_open[0]
            if not _close_position(b_leg, "GRID_RECOVERY_FLIP_CLOSE_B", MAGIC_GRID):
                logger.error(f"[SMART RECOVERY] {sym} failed to close B #{b_leg.ticket}; C withheld")
                continue
            _smart_record_closed_leg(state, b_leg)
            log_structural_flip(b_leg.ticket, reason="GRID_RECOVERY_FLIP_CLOSE_B")
            state["awaiting_c"] = True
            _save_smart_state()
            remaining = [p for p in basket if int(p.ticket) != int(b_leg.ticket)]
            cycle_after_b = _smart_cycle_pnl(state, remaining)
            cost_exit = _smart_cost_exit(state, remaining)
            logger.info(
                f"[SMART RECOVERY] {sym} B closed on state flip; cumulative_cycle_pnl=${cycle_after_b:.2f} "
                f"cost_exit=${cost_exit:.2f}; A and closed-leg results included"
            )
            if cycle_after_b >= cost_exit:
                _smart_close_basket(sym, remaining, "GRID_BE_RECOVERY", state)
                continue
            if recoveries_opened >= max(0, int(getattr(config, "MAX_LEGS", 3)) - 1):
                _smart_cap_fail(sym, remaining, state, {"reason": "MAX_LEGS", "legs_used": recoveries_opened + 1})
                continue
            loss_to_cover = max(0.0, -cycle_after_b)
            order_price = tick.ask if base_is_buy else tick.bid
            lot, sizing = _smart_recovery_lot(
                sym_info, loss_to_cover, base.price_open, order_price, atr, remaining,
                float(state.get("base_equity", account.equity)),
            )
            logger.info(
                f"[SMART ADDON SIZE] {sym} leg=C cycle_pnl=${cycle_after_b:.2f} "
                f"need=${sizing.get('need', 0.0):.2f} raw_lot={sizing.get('raw_lot', 0.0):.4f} "
                f"final_lot={sizing.get('final_lot', 0.0):.2f} coverage={sizing.get('coverage_ratio', 0.0):.1%}"
            )
            if lot is None:
                _smart_cap_fail(sym, remaining, state, sizing)
                continue
            if float(sizing.get("coverage_ratio", 1.0)) < 1.0:
                logger.warning(
                    f"[SMART RECOVERY] {sym} leg=C coverage={sizing.get('coverage_ratio', 0.0):.1%} "
                    f"< 100% of need (${sizing.get('need', 0.0):.2f}) after risk clamp — hole may persist"
                )
            if config.news_entry_block(sym, logger):
                continue
            if not _smart_send_recovery(sym, base_is_buy, "GRID_RECOVERY_C", lot, adx, spread_pips, tick, rates_h4, sym_info, state, atr):
                _smart_close_basket(sym, remaining, "GRID_RECOVERY_SEND_FAIL_FLATTEN", state)
            continue

        if structure == "WITH":
            if _log_throttled_ok(sym, "ADDON_SKIP", "SKIP_WITH", current_h4_time):
                logger.info(f"[SMART ADDON SKIP] {sym} reason=SKIP_WITH")
        elif structure == "CHOP":
            if _log_throttled_ok(sym, "ADDON_SKIP", "SKIP_CHOP", current_h4_time):
                logger.info(f"[SMART ADDON SKIP] {sym} reason=SKIP_CHOP")

last_h4_bar = {sym: None for sym in config.SYMBOLS}
logger = logging.getLogger("STRAT_GRID")

def _grid_risk_per_lot(sym_info, sl_dist_price: float) -> float:
    """Money risked by 1.0 lot at the grid's notional stop distance. 0.0 if unknown."""
    try:
        if sl_dist_price <= 0 or sym_info.point <= 0:
            return 0.0
        point_value = sym_info.trade_tick_value / (sym_info.trade_tick_size / sym_info.point)
        return (sl_dist_price / sym_info.point) * point_value
    except Exception:
        return 0.0

def _projected_basket_risk(sym_info, sl_dist_price: float,
                           basket_volume: float, extra_volume: float):
    """Total money risk of (existing basket + proposed leg). None when unknowable."""
    per_lot = _grid_risk_per_lot(sym_info, sl_dist_price)
    if per_lot <= 0:
        return None
    return per_lot * (basket_volume + extra_volume)

def _risk_cap_amount():
    """Absolute money ceiling on total grid-basket risk. None when equity is unreadable."""
    acct = mt5.account_info()
    if acct is None or acct.equity <= 0:
        return None
    return acct.equity * MAX_BASKET_RISK_PCT

def _calculate_grid_addon_lot(sym_info, layer_index: int, base_lot: float) -> float:
    """
    Behavioral Scaling: Layers 1-2 (Feeler) = 1.0x, Layers 3-5 (Commitment) = 1.5x, 2.0x, 2.5x

    fix-grid-sizing: `base_lot` is now passed in as the risk-derived unit for this
    symbol (see RISK_PERCENT above). It used to be re-derived internally as
    max(0.01, volume_min), so the ladder was anchored to the broker minimum rather
    than to the leg the basket actually holds.
    """
    unit = max(float(base_lot), sym_info.volume_min)
    if layer_index <= 2:
        raw_lot = unit * 1.0
    elif layer_index == 3:
        raw_lot = unit * 1.5
    elif layer_index == 4:
        raw_lot = unit * 2.0
    else:
        raw_lot = unit * 2.5
        # NOTE (grid-recovery-addon): this ladder is no longer used for live
        # addon sizing — see _recovery_addon_lot(). Kept for reference only.
        
    step = sym_info.volume_step if sym_info.volume_step > 0 else 0.01
    lot_size = round(raw_lot / step) * step
    lot_size = max(sym_info.volume_min, min(lot_size, sym_info.volume_max))
    
    if step == 0.01:
        return round(lot_size, 2)
    elif step == 0.1:
        return round(lot_size, 1)
    else:
        return round(lot_size, 2)

def _recovery_addon_lot(sym_info, base_leg, current_price: float, h4_atr: float,
                        is_buy: bool, unit_lot: float):
    """
    grid-recovery-addon: size the single ADDON so it can recover the BASE leg's
    open loss (plus costs) over a conservative recovery distance, instead of
    repeating a ~1x leg that only adds same-direction exposure.

    Live evidence behind this: post-gate grid books were usually closed by the
    ADX>35 kill or a loss cap, and the recorded addon lots were ~= BASE or
    smaller, i.e. structurally unable to bring the book back to breakeven.

    Formula (frozen, see docs/grid_recovery_addon_notes.md):
      adverse            = BASE open vs current price (>= 0 at addon time)
      base_open_loss_$   = adverse / point * point_value * base_vol
      cost_buffer_$      = max(GRID_COST_BUFFER_USD_FLOOR, GRID_COST_BUFFER_PCT * base_open_loss_$)
      recovery_distance  = max(adverse * 0.5, h4_atr * GRID_RECOVERY_DIST_ATR)
      raw_lot            = (base_open_loss_$ + cost_buffer_$) / (recovery_distance * $/price/lot)
      addon_lot          = clamp(raw_lot, 1R unit, min(volume_max, GRID_ADDON_MAX_UNITS * unit))

    Returns (lot, info). lot is None when the sizing inputs are not trustworthy;
    the caller must then skip the addon rather than fall back to a blind ladder.
    """
    info = {}
    try:
        if base_leg is None or h4_atr <= 0 or sym_info is None or sym_info.point <= 0:
            return None, {"reason": "bad_inputs"}

        tick_value = sym_info.trade_tick_value
        tick_size = sym_info.trade_tick_size
        if tick_value <= 0 or tick_size <= 0:
            return None, {"reason": "no_tick_value"}

        point_value = tick_value / (tick_size / sym_info.point)   # $ per point per 1.0 lot
        per_lot_per_price = point_value / sym_info.point          # $ per 1.0 price unit per 1.0 lot
        if per_lot_per_price <= 0:
            return None, {"reason": "no_point_value"}

        base_open = float(base_leg.price_open)
        base_vol = float(base_leg.volume)
        adverse = (base_open - current_price) if is_buy else (current_price - base_open)
        adverse = max(0.0, adverse)

        base_open_loss = (adverse / sym_info.point) * point_value * base_vol
        cost_buffer = max(
            getattr(config, "GRID_COST_BUFFER_USD_FLOOR", 5.0),
            getattr(config, "GRID_COST_BUFFER_PCT", 0.05) * base_open_loss,
        )
        recovery_dist = max(
            adverse * 0.5,
            h4_atr * getattr(config, "GRID_RECOVERY_DIST_ATR", 0.25),
        )
        need = base_open_loss + cost_buffer
        raw_lot = need / max(recovery_dist * per_lot_per_price, 1e-9)

        unit = float(unit_lot) if unit_lot and unit_lot > 0 else float(sym_info.volume_min)
        ceiling = min(float(sym_info.volume_max),
                      getattr(config, "GRID_ADDON_MAX_UNITS", 2.0) * unit)
        lot = min(max(raw_lot, unit), ceiling)

        step = sym_info.volume_step if sym_info.volume_step > 0 else 0.01
        lot = round(lot / step) * step
        lot = max(float(sym_info.volume_min), min(lot, float(sym_info.volume_max)))
        lot = round(lot, 2)

        info = {
            "base_open_loss": base_open_loss,
            "cost_buffer": cost_buffer,
            "recovery_dist": recovery_dist,
            "need": need,
            "raw_lot": raw_lot,
            "unit": unit,
            "ceiling": ceiling,
            "final_lot": lot,
        }
        return lot, info
    except Exception as exc:
        return None, {"reason": f"error:{exc}"}

def manage_grid_positions():
    """
    Basket & Lifecycle management for Range Extraction Grid (Magic: 9995553).
    - Dynamic VWAP + ATR targeting based on H4 ADX Regime.
    """
    if getattr(config, "SMART_RECOVERY_V1", False):
        return _smart_manage_positions()

    positions = mt5.positions_get()
    if not positions:
        return
    
    grid_positions = [p for p in positions if p.magic == MAGIC_GRID]
    if not grid_positions:
        return

    baskets_by_sym = {}
    for pos in grid_positions:
        baskets_by_sym.setdefault(pos.symbol, []).append(pos)
    
    for sym, basket in baskets_by_sym.items():
        if not basket:
            continue
            
        sym_info = mt5.symbol_info(sym)
        if not sym_info:
            continue
        
        is_buy = basket[0].type == mt5.ORDER_TYPE_BUY
        if any((p.type == mt5.ORDER_TYPE_BUY) != is_buy for p in basket):
            logger.error(f"[GRID ERROR] Mixed position directions detected in basket for {sym}.")
            continue
            
        total_volume = sum(p.volume for p in basket)
        vwap = sum(p.volume * p.price_open for p in basket) / total_volume
        
        adx, _, _ = get_adx_directional(sym, mt5.TIMEFRAME_H4, 14)
        h4_atr = get_atr(sym, mt5.TIMEFRAME_H4, config.ATR_PERIOD)
        if not h4_atr or h4_atr <= 0:
            continue
            
        # State 1: The Kill Switch (ADX > 35)
        if adx > 35:
            logger.warning(f"[GRID KILL-SWITCH] ADX breached 35 ({adx:.1f}). Liquidating grid basket for {sym} ({len(basket)} legs).")
            for pos in basket:
                if _close_position(pos, "GRID_KILL_ADX35", MAGIC_GRID):
                    log_structural_flip(pos.ticket, reason="GRID_KILL_ADX35")
            continue
            
        # grid-recovery-addon: a multi-leg book is a recovery product, not a
        # trend rider. Once the addon exists (basket >= 2 legs), exit as soon as
        # the basket's floating P/L covers breakeven + costs. It deliberately
        # does NOT wait for vwap +/- 0.5 * H4_ATR. ADX > 35 still liquidates
        # first, in the kill switch above.
        if len(basket) >= 2:
            # MT5 position.profit is the broker's net figure (incl. swap/commission).
            basket_profit = sum(p.profit for p in basket)
            cost_exit = max(
                getattr(config, "GRID_COST_EXIT_USD_FLOOR", 5.0),
                getattr(config, "GRID_COST_EXIT_PER_LEG_USD", 2.0) * len(basket),
            )
            if basket_profit >= cost_exit:
                logger.info(
                    f"[GRID HARVEST] BE+costs exit for {sym} — basket P/L "
                    f"${basket_profit:.2f} >= ${cost_exit:.2f} cost line "
                    f"({len(basket)} legs, ADX {adx:.1f})"
                )
                for pos in basket:
                    if _close_position(pos, "GRID_BE_RECOVERY", MAGIC_GRID):
                        log_structural_flip(pos.ticket, reason="GRID_BE_RECOVERY")
                continue

            # Secondary gate: price back at/through the basket VWAP with a
            # non-negative book. No reason to keep paying swap waiting for the
            # 0.5 ATR scrape once the book is square.
            tick = mt5.symbol_info_tick(sym)
            if tick is None:
                continue
            current_price = tick.bid if is_buy else tick.ask
            at_vwap = (current_price >= vwap) if is_buy else (current_price <= vwap)
            if at_vwap and basket_profit >= 0:
                logger.info(
                    f"[GRID HARVEST] BE exit at VWAP touch for {sym} — basket P/L "
                    f"${basket_profit:.2f} ({len(basket)} legs, ADX {adx:.1f})"
                )
                for pos in basket:
                    if _close_position(pos, "GRID_BE_RECOVERY", MAGIC_GRID):
                        log_structural_flip(pos.ticket, reason="GRID_BE_RECOVERY")
                continue

            # Multi-leg books never use the single-leg 0.5 ATR target below.
            continue

        # State 2 & 3 Target calculation
        if 30 <= adx <= 35:
            # The Escape Hatch
            target_price = vwap + (sym_info.point * 10) if is_buy else vwap - (sym_info.point * 10)
        else:
            # Normal Extraction (ADX < 30)
            target_price = vwap + (0.5 * h4_atr) if is_buy else vwap - (0.5 * h4_atr)
            
        # Execution Trigger
        tick = mt5.symbol_info_tick(sym)
        if not tick:
            continue
            
        current_price = tick.bid if is_buy else tick.ask
        hit_target = (is_buy and current_price >= target_price) or (not is_buy and current_price <= target_price)
        
        if hit_target:
            logger.info(f"[GRID HARVEST] Basket closed for {sym} at VWAP Target. ADX: {adx:.1f}")
            for pos in basket:
                if _close_position(pos, "GRID_VWAP_TARGET", MAGIC_GRID):
                    log_structural_flip(pos.ticket, reason="GRID_VWAP_TARGET")

def execute_grid_entries():
    """
    Entry & Scaling logic for Range Extraction Grid (ADX < 30).
    - If NO open positions: Triggers 0.01 lot base anchor on H4 inversion.
    - If open positions exist: Scales in 1.5x volume if price moves >= 1.0 * H4 ATR adversely.
    """
    if getattr(config, "SMART_RECOVERY_V1", False):
        return _smart_execute_entries()

    global last_h4_bar
    
    positions = mt5.positions_get()
    all_grid_positions = [p for p in positions if p.magic == MAGIC_GRID] if positions else []
    baskets_by_sym = {}
    for pos in all_grid_positions:
        baskets_by_sym.setdefault(pos.symbol, []).append(pos)

    for sym in config.SYMBOLS:
        if sym in config.RETIRED_SYMBOLS:
            logger.info(f"[RETIRE] {sym} blocked from new Grid entries")
            continue

        sym_info = mt5.symbol_info(sym)
        if sym_info is None or not sym_info.visible:
            continue
        
        rates_h4 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 1)
        if rates_h4 is None or len(rates_h4) == 0:
            continue
        
        current_h4_time = rates_h4[0]['time']
        # 1. Regime Gate: ADX < 30 ONLY (Ranging / Chop Market)
        adx, _, _ = get_adx_directional(sym, mt5.TIMEFRAME_H4, 14)
        if adx >= 30.0:
            continue

        pip_size = sym_info.point * (10 if sym_info.digits in (3, 5) else 1)
        current_spread_pips = sym_info.spread * sym_info.point / pip_size
        max_allowed_pips = 1500.0 if "BTC" in sym or "ETH" in sym else 3.0
        if current_spread_pips > max_allowed_pips:
            continue

        h4_atr = get_atr(sym, mt5.TIMEFRAME_H4, config.ATR_PERIOD)
        if not h4_atr or h4_atr <= 0:
            continue

        tick = mt5.symbol_info_tick(sym)
        if not tick:
            continue

        basket = baskets_by_sym.get(sym, [])

        # Case 1: Initial Entry (No open grid positions for this symbol)
        if len(basket) == 0:
            # Only apply H4 bar deduplication to initial entries
            if current_h4_time == last_h4_bar[sym]:
                continue
            signal = check_h4_inversion(sym)
            if not signal:
                continue

            # fix-grid-sizing: the base leg is risk-derived, and refused outright if
            # its projected risk alone would breach the basket ceiling.
            sl_dist_notional = h4_atr * config.ATR_MULT_SL
            base_lot = calculate_dynamic_lot(sym, sl_dist_notional, RISK_PERCENT)
            if base_lot is None or base_lot <= 0:
                logger.warning(f"[{sym}] Grid base skipped — lot sizing returned {base_lot}")
                continue

            _projected = _projected_basket_risk(sym_info, sl_dist_notional, 0.0, base_lot)
            _cap = _risk_cap_amount()
            if _projected is None or _cap is None or _projected > _cap:
                logger.warning(
                    f"[{sym}] Grid base BLOCKED — projected risk "
                    f"{'?' if _projected is None else f'${_projected:.2f}'} > cap "
                    f"{'?' if _cap is None else f'${_cap:.2f}'} "
                    f"({MAX_BASKET_RISK_PCT:.0%} of equity)"
                )
                last_h4_bar[sym] = current_h4_time
                continue

            if signal == "BULLISH":
                entry_price = tick.ask
                order_type, comment = mt5.ORDER_TYPE_BUY, "GRID_BASE"
            elif signal == "BEARISH":
                entry_price = tick.bid
                order_type, comment = mt5.ORDER_TYPE_SELL, "GRID_BASE"
            else:
                continue

            if config.news_entry_block(sym, logger):
                continue
            airbag_sl = _grid_airbag_sl(
                sym_info, signal == "BULLISH", entry_price, sl_dist_notional
            )
            req = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": sym,
                "volume": float(base_lot),
                "type": order_type,
                "price": entry_price,
                "sl": airbag_sl,
                "tp": 0.0,
                "deviation": 20,
                "magic": MAGIC_GRID,
                "comment": comment,
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": _get_filling_mode(sym),
            }
            if airbag_sl > 0:
                _log_airbag(sym, signal == "BULLISH", entry_price, airbag_sl, sym_info)

            # Enforce cooldown on failure
            last_h4_bar[sym] = current_h4_time
            res = mt5.order_send(req)
            if res and res.retcode == mt5.TRADE_RETCODE_DONE:
                # Calculate notional risk for R-multiple tracking
                try:
                    point_value = sym_info.trade_tick_value / (sym_info.trade_tick_size / sym_info.point)
                    sl_dist_notional = h4_atr * config.ATR_MULT_SL
                    sl_points = sl_dist_notional / sym_info.point
                    risk_amount = sl_points * point_value * float(base_lot)
                except Exception:
                    risk_amount = 0.0
                
                # Session label
                try:
                    from datetime import datetime
                    h = datetime.utcfromtimestamp(tick.time).hour
                except Exception:
                    h = 0
                if 0 <= h < 7:
                    sess = "ASIAN"
                elif 7 <= h < 12:
                    sess = "LONDON"
                elif 12 <= h < 17:
                    sess = "LONDON_NY"
                elif 17 <= h < 22:
                    sess = "NY"
                else:
                    sess = "LATE_NY"

                ltf = snapshot_ltf_context(sym, signal)
                register_trade_context(
                    ticket=res.order,
                    risk_amount=risk_amount,
                    spread=round(current_spread_pips, 2),
                    slippage=0.0,
                    exhaustion_state=False,
                    volume=rates_h4[0]['tick_volume'],
                    smc_confluence="GRID_INITIAL",
                    adx=adx,
                    plus_di=0.0,
                    minus_di=0.0,
                    ema50=0.0,
                    session=sess,
                    subtype=comment,
                    **ltf
                )
                logger.info(f"[GRID BASE ENTRY] Executed {sym} | Lot: {base_lot} | Type: {comment} | ADX: {adx:.1f}")
            else:
                logger.error(f"[{sym}] Grid Base Entry Failed. Retcode: {res.retcode if res else 'None'}")

        # Case 2: Scaling / Add-On Layer (Existing basket open)
        else:
            is_buy = (basket[0].type == mt5.ORDER_TYPE_BUY)
            
            # Find the worst-priced position in the active basket
            if is_buy:
                worst_pos = min(basket, key=lambda p: p.price_open)
                worst_price = worst_pos.price_open
                current_price = tick.ask
                adverse_move = worst_price - current_price  # Price dropped below worst BUY price
            else:
                worst_pos = max(basket, key=lambda p: p.price_open)
                worst_price = worst_pos.price_open
                current_price = tick.bid
                adverse_move = current_price - worst_price  # Price rose above worst SELL price

            # grid-recovery-addon: hard leg ceiling. The book is BASE + ONE
            # recovery addon; deeper ladders are switched off by policy, not by
            # tuning, because every recorded deep book ended in a kill/loss cap.
            max_legs = getattr(config, "GRID_MAX_LEGS", 2)
            if len(basket) >= max_legs:
                continue

            # Check Geometric Spacing (1 ATR beyond the worst leg to add)
            current_layer = len(basket)
            required_spacing = h4_atr * (1.0 + (current_layer - 1) * 0.5)
            
            if adverse_move >= required_spacing:
                # grid-recovery-addon: the addon is sized to RECOVER the BASE
                # leg's open loss + costs, not from the old ~1x/1.5x ladder.
                sl_dist_notional = h4_atr * config.ATR_MULT_SL
                base_unit_lot = calculate_dynamic_lot(sym, sl_dist_notional, RISK_PERCENT)
                # The initial GRID_BASE is the oldest ticket in the book.
                base_leg = min(basket, key=lambda p: p.time)
                next_lot, sizing = _recovery_addon_lot(
                    sym_info, base_leg, current_price, h4_atr, is_buy, base_unit_lot
                )
                if next_lot is None or next_lot <= 0:
                    logger.warning(
                        f"[{sym}] GRID ADDON skipped — recovery sizing unavailable "
                        f"({sizing.get('reason', 'unknown')}). Basket held at "
                        f"{sum(p.volume for p in basket):.2f} lots."
                    )
                    continue

                _basket_vol = sum(p.volume for p in basket)
                _projected = _projected_basket_risk(sym_info, sl_dist_notional, _basket_vol, next_lot)
                _cap = _risk_cap_amount()
                _cap_ok = _projected is not None and _cap is not None and _projected <= _cap
                logger.info(
                    f"[GRID ADDON RECOVERY] {sym} base_loss=${sizing['base_open_loss']:.2f} "
                    f"need=${sizing['need']:.2f} raw_lot={sizing['raw_lot']:.4f} "
                    f"final_lot={next_lot:.2f} cap_ok={_cap_ok} "
                    f"(projected "
                    f"{'?' if _projected is None else f'${_projected:.2f}'} / cap "
                    f"{'?' if _cap is None else f'${_cap:.2f}'})"
                )
                if not _cap_ok:
                    logger.warning(
                        f"[{sym}] GRID ADDON BLOCKED at layer {current_layer + 1} — "
                        f"projected basket risk "
                        f"{'?' if _projected is None else f'${_projected:.2f}'} > cap "
                        f"{'?' if _cap is None else f'${_cap:.2f}'} "
                        f"({MAX_BASKET_RISK_PCT:.0%} of equity). "
                        f"Basket held at {_basket_vol:.2f} lots."
                    )
                    continue

                if config.news_entry_block(sym, logger):
                    continue
                order_type = mt5.ORDER_TYPE_BUY if is_buy else mt5.ORDER_TYPE_SELL
                comment = "GRID_ADDON"
                airbag_sl = _grid_airbag_sl(sym_info, is_buy, current_price, sl_dist_notional)

                req = {
                    "action": mt5.TRADE_ACTION_DEAL,
                    "symbol": sym,
                    "volume": float(next_lot),
                    "type": order_type,
                    "price": current_price,
                    "sl": airbag_sl,
                    "tp": 0.0,
                    "deviation": 20,
                    "magic": MAGIC_GRID,
                    "comment": comment,
                    "type_time": mt5.ORDER_TIME_GTC,
                    "type_filling": _get_filling_mode(sym),
                }
                if airbag_sl > 0:
                    _log_airbag(sym, is_buy, current_price, airbag_sl, sym_info)

                res = mt5.order_send(req)
                if res and res.retcode == mt5.TRADE_RETCODE_DONE:
                    last_h4_bar[sym] = current_h4_time
                    # Calculate notional risk for R-multiple tracking
                    try:
                        point_value = sym_info.trade_tick_value / (sym_info.trade_tick_size / sym_info.point)
                        sl_dist_notional = h4_atr * config.ATR_MULT_SL
                        sl_points = sl_dist_notional / sym_info.point
                        risk_amount = sl_points * point_value * float(next_lot)
                    except Exception:
                        risk_amount = 0.0
                    
                    # Session label
                    try:
                        from datetime import datetime
                        h = datetime.utcfromtimestamp(tick.time).hour
                    except Exception:
                        h = 0
                    if 0 <= h < 7:
                        sess = "ASIAN"
                    elif 7 <= h < 12:
                        sess = "LONDON"
                    elif 12 <= h < 17:
                        sess = "LONDON_NY"
                    elif 17 <= h < 22:
                        sess = "NY"
                    else:
                        sess = "LATE_NY"

                    ltf = snapshot_ltf_context(sym, "BULLISH" if is_buy else "BEARISH")
                    register_trade_context(
                        ticket=res.order,
                        risk_amount=risk_amount,
                        spread=round(current_spread_pips, 2),
                        slippage=0.0,
                        exhaustion_state=False,
                        volume=rates_h4[0]['tick_volume'],
                        smc_confluence="GRID_LAYER",
                        adx=adx,
                        plus_di=0.0,
                        minus_di=0.0,
                        ema50=0.0,
                        session=sess,
                        subtype=comment,
                        **ltf
                    )
                    logger.info(f"[GRID ADDON ENTRY] Layer {current_layer+1} on {sym} | Lot: {next_lot} | Step: {adverse_move:.5f} (>= {required_spacing:.5f} ATR)")
                else:
                    logger.error(f"[{sym}] Grid Addon Entry Failed. Retcode: {res.retcode if res else 'None'}")
