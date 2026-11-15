"""Flatten the book. Dry-run by default; sends orders only with --execute.

Why this exists: the strategy that opened the current tickets was retired on 14 Nov,
so those positions are exposure with no thesis, managed by an exit rule measured to
destroy expectancy (D17). The clean state is a flat book and a stopped runner.

Safety design:
  * dry-run is the default and prints every position plus the request it would send;
  * --execute prints account, balance and equity before doing anything;
  * refuses to run if the terminal is not connected;
  * disambiguates positions_get() with positions_total() (it returns () for both an
    empty book and a failed read - a recorded trap);
  * uses the symbol's supported filling mode instead of assuming IOC;
  * --wait-open retries only the markets that are still closed (retcode 10018) and
    logs a given failure reason once, not every minute;
  * reprints the book afterwards and exits non-zero if anything survives.

This is a one-shot flatten, not a watchdog: it exits when the book is flat or the
deadline passes, and it never starts the runner.

Usage:
    python tools/close_all.py                                  # dry run
    python tools/close_all.py --execute                        # close now
    python tools/close_all.py --execute --wait-open            # wait for each market
    python tools/close_all.py --execute --wait-open --magic 999555
"""
import argparse
import datetime as dt
import os
import time

import MetaTrader5 as mt5

LOG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "logs", "manual_flatten.log")

RETRY_CODES = {10004, 10011, 10021, 10030}   # requote, off quotes, no prices, filling
MARKET_CLOSED = 10018
DONE = 10009


def log(line):
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    text = f"{stamp} | {line}"
    print(text, flush=True)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(text + "\n")


def connect(quiet=False, path=None):
    kwargs = {"timeout": 60_000}
    if path:
        kwargs["path"] = path
    if not mt5.initialize(**kwargs):
        log(f"initialize FAILED | {mt5.last_error()}")
        return False
    for _ in range(30):
        info = mt5.terminal_info()
        if info and info.connected:
            acct = mt5.account_info()
            if not quiet:
                log(f"connected | build {info.build} | account {acct.login} | "
                    f"{acct.server} | balance {acct.balance:.2f} {acct.currency} | "
                    f"equity {acct.equity:.2f} | demo={acct.trade_mode == 0}")
            return True
        time.sleep(2)
    log("terminal never reported connected")
    return False


def book(magic=None):
    total = mt5.positions_total()
    if total is None:
        log(f"positions_total() failed | {mt5.last_error()} - refusing to assume flat")
        raise SystemExit(2)
    positions = mt5.positions_get() or ()
    if magic is not None:
        positions = tuple(p for p in positions if p.magic == magic)
    return positions, total


def filling_mode(symbol):
    info = mt5.symbol_info(symbol)
    if info is None:
        return mt5.ORDER_FILLING_IOC
    mode = getattr(info, "filling_mode", 0)
    if mode & 2:                    # SYMBOL_FILLING_IOC
        return mt5.ORDER_FILLING_IOC
    if mode & 1:                    # SYMBOL_FILLING_FOK
        return mt5.ORDER_FILLING_FOK
    return mt5.ORDER_FILLING_RETURN


def close_one(pos):
    """Returns (result, reason). result is None on failure."""
    is_buy = pos.type == 0
    tick = mt5.symbol_info_tick(pos.symbol)
    if tick is None or not (tick.bid or tick.ask):
        return None, "no tick (market closed?)"

    request = {
        "action": mt5.TRADE_ACTION_DEAL,
        "position": pos.ticket,
        "symbol": pos.symbol,
        "volume": pos.volume,
        "type": mt5.ORDER_TYPE_SELL if is_buy else mt5.ORDER_TYPE_BUY,
        "price": tick.bid if is_buy else tick.ask,
        "deviation": 50,
        "magic": pos.magic,
        "comment": "MANUAL_FLATTEN",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": filling_mode(pos.symbol),
    }

    for attempt in (1, 2, 3):
        res = mt5.order_send(request)
        if res is None:
            err = mt5.last_error()
            # IPC hiccup: drop and re-attach once, then retry
            if attempt == 1 and err and err[0] == -10001:
                mt5.shutdown()
                time.sleep(2)
                mt5.initialize(timeout=60_000)
                continue
            return None, f"order_send None | {err}"
        if res.retcode == DONE:
            return res, "done"
        if res.retcode == MARKET_CLOSED:
            return None, "market closed"
        if res.retcode in RETRY_CODES and attempt < 3:
            fresh = mt5.symbol_info_tick(pos.symbol) or tick
            request["price"] = fresh.bid if is_buy else fresh.ask
            request["type_filling"] = (mt5.ORDER_FILLING_FOK
                                       if request["type_filling"] == mt5.ORDER_FILLING_IOC
                                       else mt5.ORDER_FILLING_IOC)
            time.sleep(0.5)
            continue
        return None, f"retcode {res.retcode} | {res.comment}"


def print_book(positions, total, label):
    log(f"{label}: positions_total={total}, matching={len(positions)}")
    for p in positions:
        log(f"  #{p.ticket} {p.symbol:<10} {'buy ' if p.type == 0 else 'sell'} "
            f"{p.volume:<6} open={p.price_open:.5f} cur={p.price_current:.5f} "
            f"sl={p.sl:.5f} profit={p.profit:+.2f} magic={p.magic}")


def describe_close(pos, res):
    """Format a successful close without assuming optional result attributes.

    Regression: on 2026-11-16 01:05 this formatting used `res.profit`, which
    OrderSendResult does not have, and the AttributeError killed the job with 4
    of 5 tickets still open. Never index optional attributes directly here.
    """
    return (f"  CLOSED #{pos.ticket} {pos.symbol} at {res.price:.5f} | "
            f"deal {getattr(res, 'deal', '?')} | "
            f"profit_at_snapshot {pos.profit:+.2f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true",
                    help="actually send closing orders (default: dry run)")
    ap.add_argument("--magic", type=int, default=None,
                    help="only close positions with this magic number")
    ap.add_argument("--wait-open", action="store_true",
                    help="keep retrying markets that are still closed")
    ap.add_argument("--deadline-hours", type=float, default=14.0,
                    help="give up after this long with --wait-open (default 14)")
    ap.add_argument("--interval", type=float, default=60.0,
                    help="seconds between retries (default 60)")
    ap.add_argument("--mt5-path", default=None,
                    help="terminal64.exe path, when more than one install exists")
    args = ap.parse_args()

    if args.wait_open and not args.execute:
        log("--wait-open needs --execute; refusing to sit in a dry-run loop")
        return 1
    if not connect(path=args.mt5_path):
        return 1

    positions, total = book(args.magic)
    if not positions:
        log(f"nothing to do: positions_total={total}, matching=0")
        mt5.shutdown()
        return 0
    print_book(positions, total, "book before")

    if not args.execute:
        log("DRY RUN - no orders sent. Re-run with --execute to flatten.")
        mt5.shutdown()
        return 0

    deadline = time.time() + args.deadline_hours * 3600
    last_reason = {}
    heartbeat = time.time()

    while True:
        positions, total = book(args.magic)
        if not positions:
            log("book is flat")
            break

        for p in positions:
            # A logging or attribute error must never abort a flatten - that is
            # exactly what happened on 2026-11-16 01:05 (OrderSendResult has no
            # .profit), leaving 4 of 5 tickets open with no job running.
            try:
                res, why = close_one(p)
                if res is not None:
                    log(describe_close(p, res))
                    last_reason.pop(p.ticket, None)
                elif last_reason.get(p.ticket) != why:
                    log(f"  waiting #{p.ticket} {p.symbol} | {why}")
                    last_reason[p.ticket] = why
            except Exception as e:                        # noqa: BLE001
                log(f"  ERROR closing #{p.ticket} {p.symbol} | "
                    f"{type(e).__name__}: {e}")
                last_reason[p.ticket] = f"error {type(e).__name__}"

        positions, total = book(args.magic)
        if not positions:
            log("book is flat")
            break
        if not args.wait_open or time.time() > deadline:
            break
        if time.time() - heartbeat > 1800:
            log(f"heartbeat | still open: "
                f"{', '.join(f'#{p.ticket} {p.symbol}' for p in positions)}")
            heartbeat = time.time()
        time.sleep(args.interval)

    after, after_total = book(None)
    print_book(after, after_total, "book after")
    mt5.shutdown()

    if after:
        log("RESULT: NOT FLAT")
        return 3
    log("RESULT: flat")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
