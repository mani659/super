"""
cab_ob_shadow_analysis.py — CAB Track B shadow outcome analysis
===============================================================
Standalone script. NOT imported by any running code. Read-only
(except writing its own results file).

NOTE ON STEP 2: the task text says "joins to MT5 deal history ...
to get actual price movement". Shadow mode places NO orders, so
no magic-999666 deals can ever exist to join against. The
implementation below uses the only sound reading: forward M1
PRICE simulation from each virtual fill — walk M1 bars after the
fill timestamp and record the first touch of SL vs tp_hint.

Run after 2 weeks of shadow data accumulates (30+ fills).
Save output to research/cab_ob_shadow_results.txt
"""

import os
import re
import datetime as dt
import statistics

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
# research/ lives next to Super/ root when run from Super/;
# fall back to script dir if layout differs.
ROOT_CANDIDATES = [os.path.dirname(SCRIPT_DIR),
                   os.getcwd(),
                   SCRIPT_DIR]
SHADOW_LOG = None
for _root in ROOT_CANDIDATES:
    _p = os.path.join(_root, "logs", "cab_ob_shadow.log")
    if os.path.exists(_p):
        SHADOW_LOG = _p
        break
if SHADOW_LOG is None:
    SHADOW_LOG = os.path.join(os.getcwd(), "logs", "cab_ob_shadow.log")
OUTPUT_TXT = os.path.join(os.path.dirname(SHADOW_LOG), "..",
                          "research", "cab_ob_shadow_results.txt")
OUTPUT_TXT = os.path.normpath(OUTPUT_TXT)

V1_TERMINAL = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
MT5_CONNECT_TIMEOUT = 15000
SIM_HORIZON_DAYS = 5      # max forward walk per virtual fill
REF_LOT = 0.01            # USD conversion reference lot size


def parse_log_ts(s):
    try:
        return dt.datetime.strptime(s.strip(), "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None


def step1_parse_fills():
    """Parse CAB_OB_VIRTUAL_FILL lines. Returns list of dicts."""
    fills = []
    try:
        f = open(SHADOW_LOG, encoding="utf-8", errors="replace")
    except Exception:
        return fills
    with f:
        for line in f:
            if "CAB_OB_VIRTUAL_FILL" not in line:
                continue
            m = re.match(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}),\d+", line)
            fill_time = parse_log_ts(m.group(1)) if m else None
            kv = dict(re.findall(r"(\w+)=([^\s|]+)", line))
            try:
                fills.append({
                    "fill_time": fill_time,
                    "symbol": kv.get("symbol", ""),
                    "direction": kv.get("direction", ""),
                    "entry": float(kv.get("entry", "nan")),
                    "sl": float(kv.get("sl", "nan")),
                    "tp_hint": float(kv.get("tp_hint", "nan")),
                    "ob_high": kv.get("ob_high", ""),
                    "ob_low": kv.get("ob_low", ""),
                    "ob_candle_time": kv.get("ob_candle_time", ""),
                    "bars_since_impulse": kv.get("bars_since_impulse", ""),
                    "atr": kv.get("atr", ""),
                })
            except (ValueError, TypeError):
                continue
    fills = [x for x in fills
             if x["fill_time"] is not None and x["symbol"]
             and x["direction"] in ("BUY", "SELL")]
    fills.sort(key=lambda x: x["fill_time"])
    return fills


def fetch_m1(symbol, start, end):
    """M1 OHLC list of dicts for symbol in [start, end). Empty on error."""
    import MetaTrader5 as mt5
    if not mt5.initialize(path=V1_TERMINAL, timeout=MT5_CONNECT_TIMEOUT):
        return None
    try:
        if not mt5.symbol_select(symbol, True):
            return []
        out = []
        chunk = start
        while chunk < end:
            nxt = min(chunk + dt.timedelta(days=2), end)
            rates = mt5.copy_rates_range(symbol, mt5.TIMEFRAME_M1,
                                         chunk, nxt)
            if rates is not None:
                for r in rates:
                    out.append({
                        "time": dt.datetime.fromtimestamp(int(r["time"])),
                        "high": float(r["high"]),
                        "low": float(r["low"]),
                        "close": float(r["close"]),
                    })
            chunk = nxt
        return out
    except Exception:
        return []
    finally:
        try:
            mt5.shutdown()
        except Exception:
            pass


def tick_spec(symbol):
    """(tick_size, tick_value) or (None, None)."""
    import MetaTrader5 as mt5
    if not mt5.initialize(path=V1_TERMINAL, timeout=MT5_CONNECT_TIMEOUT):
        return None, None
    try:
        s = mt5.symbol_info(symbol)
        if s is None:
            return None, None
        return float(s.trade_tick_size), float(s.trade_tick_value)
    except Exception:
        return None, None
    finally:
        try:
            mt5.shutdown()
        except Exception:
            pass


def simulate(fill, bars):
    """Forward-walk M1 bars. Returns dict with status WIN/LOSS/EXPIRED/
    PENDING, exit_price, exit_time, profit_price, R."""
    entry, sl, tp = fill["entry"], fill["sl"], fill["tp_hint"]
    risk = abs(entry - sl)
    if not (risk > 0):
        return {"status": "INVALID"}
    is_buy = fill["direction"] == "BUY"
    for b in bars:
        if b["time"] <= fill["fill_time"]:
            continue
        if is_buy:
            if b["low"] <= sl:      # SL touched first (conservative)
                return {"status": "LOSS", "exit_price": sl,
                        "exit_time": b["time"],
                        "profit_price": sl - entry,
                        "R": (sl - entry) / risk}
            if b["high"] >= tp:
                return {"status": "WIN", "exit_price": tp,
                        "exit_time": b["time"],
                        "profit_price": tp - entry,
                        "R": (tp - entry) / risk}
        else:
            if b["high"] >= sl:
                return {"status": "LOSS", "exit_price": sl,
                        "exit_time": b["time"],
                        "profit_price": entry - sl,
                        "R": (entry - sl) / risk}
            if b["low"] <= tp:
                return {"status": "WIN", "exit_price": tp,
                        "exit_time": b["time"],
                        "profit_price": entry - tp,
                        "R": (entry - tp) / risk}
    # No touch: horizon fully covered -> EXPIRED, else PENDING.
    horizon_end = fill["fill_time"] + dt.timedelta(days=SIM_HORIZON_DAYS)
    last_close = bars[-1]["close"] if bars else entry
    signed = (last_close - entry) if is_buy else (entry - last_close)
    return {"status": "EXPIRED" if dt.datetime.now() >= horizon_end else "PENDING",
            "exit_price": last_close, "exit_time": None,
            "profit_price": signed, "R": signed / risk}


def main():
    out = []

    def emit(s=""):
        out.append(s)
        print(s)

    emit("=" * 78)
    emit("CAB TRACK B SHADOW OUTCOME ANALYSIS")
    emit("Generated: %s" % dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    emit("=" * 78)

    fills = step1_parse_fills()
    emit("\nSTEP 1 -- VIRTUAL FILLS PARSED: %d" % len(fills))
    if not fills:
        emit("  No CAB_OB_VIRTUAL_FILL lines in %s" % SHADOW_LOG)
        emit("  Shadow runner has not logged fills yet — re-run after")
        emit("  2 weeks of shadow data accumulates (30+ fills).")
        emit("=" * 78)
        os.makedirs(os.path.dirname(OUTPUT_TXT), exist_ok=True)
        with open(OUTPUT_TXT, "w", encoding="utf-8") as f:
            f.write("\n".join(out) + "\n")
        print("\nOutput saved to:\n  %s" % OUTPUT_TXT)
        return

    # Group by symbol for batched M1 fetch.
    by_sym = {}
    for x in fills:
        by_sym.setdefault(x["symbol"], []).append(x)

    specs = {}
    results = []
    for sym, sym_fills in sorted(by_sym.items()):
        start = min(x["fill_time"] for x in sym_fills)
        end = max(x["fill_time"] for x in sym_fills) + dt.timedelta(
            days=SIM_HORIZON_DAYS)
        end = min(end, dt.datetime.now())
        try:
            bars = fetch_m1(sym, start, end)
        except Exception as e:
            emit("  M1 fetch failed for %s: %s" % (sym, e))
            bars = None
        if not bars:
            for x in sym_fills:
                results.append({**x, "status": "NO_DATA"})
            continue
        ts, tv = tick_spec(sym)
        specs[sym] = (ts, tv)
        for x in sym_fills:
            sim = simulate(x, bars)
            usd = None
            if (sim["status"] in ("WIN", "LOSS", "EXPIRED")
                    and ts and tv and ts > 0):
                usd = sim["profit_price"] / ts * tv * REF_LOT
            results.append({**x, **sim, "usd": usd})

    decided = [r for r in results if r["status"] in ("WIN", "LOSS")]
    emit("\nSTEP 2 -- SIMULATION COMPLETE")
    emit("  Fills: %d | decided: %d | expired: %d | pending: %d | no_data: %d" % (
        len(results), len(decided),
        sum(1 for r in results if r["status"] == "EXPIRED"),
        sum(1 for r in results if r["status"] == "PENDING"),
        sum(1 for r in results if r["status"] in ("NO_DATA", "INVALID"))))

    def block(rows, label):
        d = [r for r in rows if r["status"] in ("WIN", "LOSS")]
        if not d:
            emit("  %-12s n=0 (no decided trades)" % label)
            return
        wr = sum(1 for r in d if r["status"] == "WIN") / len(d) * 100
        avg_r = statistics.mean(r["R"] for r in d)
        usds = [r["usd"] for r in d if r["usd"] is not None]
        avg_u = ("$%.2f" % statistics.mean(usds)) if usds else "n/a"
        emit("  %-12s n=%-3d WR=%5.1f%% avg_R=%+7.3f avg_USD@%.2flot=%s" %
             (label, len(d), wr, avg_r, REF_LOT, avg_u))

    emit("\nSTEP 3 -- OVERALL")
    block(decided, "ALL")

    emit("\nSTEP 4 -- PER-SYMBOL BREAKDOWN")
    for sym in sorted(by_sym):
        block([r for r in decided if r["symbol"] == sym], sym)

    emit("\nSTEP 5 -- PER-DIRECTION BREAKDOWN")
    for direction in ("BUY", "SELL"):
        block([r for r in decided if r["direction"] == direction], direction)

    emit("\nACTIVATION READOUT (magic 999666 stays shadow until ALL hold):")
    emit("  fills>=30: %s (%d)" % (len(results) >= 30, len(results)))
    if decided:
        avg_r_all = statistics.mean(r["R"] for r in decided)
        emit("  avg_R>0: %s (%+.3f over %d decided)" %
             (avg_r_all > 0, avg_r_all, len(decided)))
    else:
        emit("  avg_R>0: n/a (no decided trades yet)")
    emit("=" * 78)

    os.makedirs(os.path.dirname(OUTPUT_TXT), exist_ok=True)
    with open(OUTPUT_TXT, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print("\nOutput saved to:\n  %s" % OUTPUT_TXT)


if __name__ == "__main__":
    main()
