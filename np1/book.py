"""np1/book.py -- pure accounting for the NP-1 shadow book. No MT5, no I/O.

Why this file exists
--------------------
The first NP-1 shadow (Oct 17 - Nov 1) accumulated P&L by marking "the previous
target book" against today's prices and skipping any symbol that was no longer
in today's active set:

    for s, p in last.items():
        if s not in active: continue        # <-- the leg is dropped, un-realised

A leg whose score crossed to zero therefore vanished from the counterfactual
instead of being closed at a price, and its P&L was never counted. The
cumulative number (+163.51) could not be audited and could not be reproduced
from the target files.

This module makes each leg an explicit object with an entry, a mark and a
realised close, so:
  * every leg is either OPEN or CLOSED with a realised dollar amount;
  * spread is charged on both sides and swap accrues while open;
  * realised + unrealised = NAV, and NAV is what gets written out.

Accounting conventions
  * usd_pp     : USD per 1.0 price unit per 1.0 lot  (tick_value / tick_size)
  * lots       : position size in lots (0.01 min on this broker)
  * swap_usd_day_per_lot : signed USD per calendar day per lot for the leg's
                 side (negative = charge). MT5 reports swap in points when the
                 symbol is in points mode, so the caller converts:
                 swap_long * point * usd_pp.
  * spread_usd_per_lot   : one-way cost = si.spread * si.point * usd_pp
  * P&L is booked in the account currency, which is USD here.
"""
from dataclasses import dataclass, asdict
from typing import Dict, Optional
import math


@dataclass
class Leg:
    symbol: str
    cluster: str
    side: int                 # +1 long, -1 short
    lots: float
    entry_px: float
    entry_utc: str            # ISO string, wall clock UTC+3, informational
    entry_ts: float           # epoch seconds, used for swap accrual
    usd_pp: float
    swap_usd_day_per_lot: float
    spread_usd_per_lot: float

    # -- marks -------------------------------------------------------------
    def mark_pnl(self, px: float) -> float:
        """Unrealised P&L at `px`, excluding costs."""
        return self.side * self.lots * (float(px) - self.entry_px) * self.usd_pp

    def swap_to(self, ts: float) -> float:
        """Swap accrued from entry to `ts` (calendar days, fractional)."""
        days = max(0.0, (float(ts) - self.entry_ts) / 86400.0)
        return self.swap_usd_day_per_lot * self.lots * days

    def close(self, px: float, ts: float) -> dict:
        """Close at `px`. Charges the exit spread and all swap accrued."""
        gross = self.mark_pnl(px)
        exit_spread = -self.spread_usd_per_lot * self.lots
        swap = self.swap_to(ts)
        return dict(gross=gross, exit_spread=exit_spread, swap=swap,
                    net=gross + exit_spread + swap,
                    hold_days=max(0.0, (float(ts) - self.entry_ts) / 86400.0))

    def to_dict(self) -> dict:
        return asdict(self)


def open_cost(lots: float, spread_usd_per_lot: float) -> float:
    """One-way entry spread, already negative."""
    return -spread_usd_per_lot * lots


class Book:
    """A set of legs plus a realised P&L accumulator."""

    def __init__(self, start_equity: float, legs: Optional[Dict[str, dict]] = None,
                 realized: float = 0.0, start_utc: str = ""):
        self.start_equity = float(start_equity)
        self.realized = float(realized)
        self.start_utc = start_utc
        self.legs: Dict[str, Leg] = {}
        for sym, d in (legs or {}).items():
            d = dict(d)
            d.setdefault("entry_ts", 0.0)
            d.setdefault("swap_usd_day_per_lot", 0.0)
            d.setdefault("spread_usd_per_lot", 0.0)
            d.setdefault("cluster", "")
            self.legs[sym] = Leg(**d)

    # -- state -------------------------------------------------------------
    def state(self) -> dict:
        return dict(start_equity=self.start_equity, realized=self.realized,
                    start_utc=self.start_utc,
                    legs={s: l.to_dict() for s, l in self.legs.items()})

    def unrealized(self, prices: Dict[str, float]) -> float:
        return sum(l.mark_pnl(prices[s]) for s, l in self.legs.items() if s in prices)

    def accrued_swap(self, ts: float) -> float:
        return sum(l.swap_to(ts) for l in self.legs.values())

    def nav(self, prices: Dict[str, float], ts: float) -> float:
        """Mark-to-market NAV: start equity + realised + unrealised + swap owed."""
        return (self.start_equity + self.realized + self.unrealized(prices)
                + self.accrued_swap(ts))

    # -- rebalance ---------------------------------------------------------
    def apply_target(self, target: Dict[str, dict], prices: Dict[str, float],
                     ts: float, now_utc: str, charge_costs: bool = True) -> list:
        """Move the book to `target` = {symbol: {side, lots, cluster, usd_pp,
        swap_usd_day_per_lot, spread_usd_per_lot}}.

        A symbol is closed when it leaves the target, changes side, or changes
        size. Closes are realised immediately; opens pay one way of spread.
        Returns the list of trade dicts (for the legs ledger).
        """
        trades = []
        # 1. closes
        for sym in list(self.legs):
            leg = self.legs[sym]
            want = target.get(sym)
            keep = (want is not None
                    and int(want["side"]) == leg.side
                    and abs(float(want["lots"]) - leg.lots) < 1e-9
                    and sym in prices)
            if keep:
                continue
            if sym not in prices:
                continue                      # cannot price a close; hold as-is
            res = leg.close(prices[sym], ts) if charge_costs else dict(
                gross=leg.mark_pnl(prices[sym]), exit_spread=0.0, swap=0.0,
                net=leg.mark_pnl(prices[sym]), hold_days=0.0)
            self.realized += res["net"]
            trades.append(dict(kind="CLOSE", symbol=sym, side=leg.side,
                               lots=leg.lots, entry_px=leg.entry_px,
                               px=prices[sym], ts=now_utc,
                               gross=round(res["gross"], 4),
                               spread=round(res["exit_spread"], 4),
                               swap=round(res["swap"], 4),
                               net=round(res["net"], 4),
                               hold_days=round(res["hold_days"], 4),
                               realized_cum=round(self.realized, 4)))
            del self.legs[sym]

        # 2. opens
        for sym, w in target.items():
            if sym in self.legs or sym not in prices:
                continue
            lots = float(w["lots"])
            if lots <= 0 or int(w["side"]) == 0:
                continue
            legs = Leg(symbol=sym, cluster=w.get("cluster", ""),
                       side=int(w["side"]), lots=lots,
                       entry_px=float(prices[sym]), entry_utc=now_utc,
                       entry_ts=ts,
                       usd_pp=float(w["usd_pp"]),
                       swap_usd_day_per_lot=float(w.get("swap_usd_day_per_lot", 0.0)),
                       spread_usd_per_lot=float(w.get("spread_usd_per_lot", 0.0)))
            entry_spread = open_cost(lots, legs.spread_usd_per_lot) if charge_costs else 0.0
            self.realized += entry_spread
            self.legs[sym] = legs
            trades.append(dict(kind="OPEN", symbol=sym, side=legs.side, lots=lots,
                               entry_px=legs.entry_px, px=legs.entry_px, ts=now_utc,
                               gross=0.0, spread=round(entry_spread, 4), swap=0.0,
                               net=round(entry_spread, 4),
                               hold_days=0.0, realized_cum=round(self.realized, 4)))
        return trades

    def gross_exposure(self, prices: Dict[str, float]) -> float:
        return sum(abs(l.lots * l.usd_pp * float(prices.get(s, l.entry_px)))
                   for s, l in self.legs.items())


# ------------------------------------------------------------------ selftest
def _selftest() -> None:
    """Deterministic arithmetic checks. No MT5, no files."""
    px = 100.0
    book = Book(start_equity=1000.0, start_utc="t0")
    tgt = {"AAA": dict(side=+1, lots=1.0, cluster="x", usd_pp=10.0,
                       swap_usd_day_per_lot=-0.5, spread_usd_per_lot=0.2)}
    trades = book.apply_target(tgt, {"AAA": px}, ts=0.0, now_utc="t0")
    assert len(trades) == 1 and trades[0]["kind"] == "OPEN"
    assert abs(book.realized + 0.2) < 1e-9, book.realized      # entry spread only

    # price +2, one day later: gross +20, swap -0.5, NAV = 1000 - 0.2 + 20 - 0.5
    nav = book.nav({"AAA": 102.0}, ts=86400.0)
    assert abs(nav - 1019.3) < 1e-6, nav
    assert abs(book.unrealized({"AAA": 102.0}) - 20.0) < 1e-9

    # close at 102: exit spread -0.2, swap -0.5 -> realised -0.9 + 20 = +19.1? no:
    # realised = -0.2 (open) + 20 - 0.2 (exit) - 0.5 (swap) = 19.1
    trades = book.apply_target({}, {"AAA": 102.0}, ts=86400.0, now_utc="t1")
    assert len(trades) == 1 and trades[0]["kind"] == "CLOSE"
    assert abs(book.realized - 19.1) < 1e-6, book.realized
    assert not book.legs
    assert abs(book.nav({}, 86400.0) - 1019.1) < 1e-6, book.nav({}, 86400.0)

    # a symbol that leaves the ACTIVE set must still be closed, not forgotten
    book2 = Book(start_equity=1000.0)
    book2.apply_target(tgt, {"AAA": 100.0}, ts=0.0, now_utc="t0")
    book2.apply_target({}, {"AAA": 90.0}, ts=3600.0, now_utc="t1")
    # -0.2 open spread, -100 gross (100->90 long), -0.2 exit spread, -0.5/24 h swap
    assert abs(book2.realized - (-0.2 - 100.0 - 0.2 - 0.5 / 24.0)) < 1e-6, book2.realized
    print("book selftest OK  (nav=%.2f, realized=%.2f)" % (book.nav({}, 86400.0), book.realized))


if __name__ == "__main__":
    _selftest()
