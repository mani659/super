"""Pins the shadow logger's arithmetic: lot sizing, spread measurement, deltas, idempotency.

The shadow is the first thing that touches real quotes, so the failure modes worth pinning are
the quiet ones: taking MORE risk than the measured book (rounding up), measuring the wrong
spread, logging the same session twice, or sending orders (it never does).

Run:  .\\venv\\Scripts\\python.exe test_beta_shadow.py
"""
import json
import os
import sys
import tempfile

import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from v2.execution import beta_shadow as sh   # noqa: E402

CHECKS = []


def check(name, ok, detail=""):
    CHECKS.append((name, bool(ok)))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name:<56} {detail}")


def spec(panel, broker, cls, tick_value, tick_size, vmin, vstep, vmax, bid, ask):
    return sh.SymbolSpec(panel=panel, broker=broker, asset_class=cls, tick_value=tick_value,
                         tick_size=tick_size, volume_min=vmin, volume_step=vstep,
                         volume_max=vmax, bid=bid, ask=ask)


def main():
    # ---- 1. notional per lot, cross-currency known answers -----------------
    eur = spec("EURUSD=X", "EURUSDm", "fx", 1.0, 1e-5, 0.01, 0.01, 200, 1.0999, 1.1001)
    jpy = spec("USDJPY=X", "USDJPYm", "fx", 0.626127, 0.001, 0.01, 0.01, 300, 159.68, 159.70)
    spx = spec("^GSPC", "US500m", "index", 0.01, 0.01, 0.14, 0.01, 1000, 7547.3, 7547.5)
    n_eur, n_jpy, n_spx = (sh.notional_per_lot(s) for s in (eur, jpy, spx))
    check("EURUSD 1 lot ~ $110k", abs(n_eur - 110_000) < 50, f"{n_eur:,.0f}")
    check("USDJPY 1 lot ~ $100k (JPY converted)", abs(n_jpy - 100_000) < 500, f"{n_jpy:,.0f}")
    check("US500 1 lot ~ $7,547", abs(n_spx - 7_547.4) < 1.0, f"{n_spx:,.1f}")

    # ---- 2. lot sizing never takes more risk than the target --------------
    gold = spec("GC=F", "XAUUSDm", "metal", 0.1, 0.001, 0.01, 0.01, 200, 3882.70, 3882.94)
    lots, reason = sh.lots_for(0.039, 100_000, gold)     # $3,900 target, 1 lot = $388,282
    check("gold 3.9% target floors to 0.01 lots",
          lots == 0.01 and reason == "ok", f"{lots} lots, {reason}")
    check("floored notional is below the target",
          lots * sh.notional_per_lot(gold) < 3_900,
          f"{lots * sh.notional_per_lot(gold):,.0f} < 3,900")
    lots_small, reason_small = sh.lots_for(0.030, 100_000, gold)
    check("a sub-minimum target is skipped, not rounded up",
          lots_small == 0.0 and reason_small == "below_min_lot", reason_small)

    eth = spec("ETH-USD", "ETHUSDm", "crypto", 0.01, 0.01, 0.10, 0.01, 2000, 1830.65, 1830.75)
    eth_lots, _ = sh.lots_for(0.080, 100_000, eth)
    check("crypto step floors to 2dp and stays under target",
          abs(eth_lots - 4.36) < 1e-9 and eth_lots * sh.notional_per_lot(eth) <= 8_000,
          f"{eth_lots} lots = ${eth_lots * sh.notional_per_lot(eth):,.0f} <= $8,000")
    check("max lot cap is respected",
          sh.lots_for(50.0, 10_000_000, eth)[0] == 2000.0, "2000 lots")

    # ---- 3. spread measurement -------------------------------------------
    wide = spec("EURUSD=X", "EURUSDm", "fx", 1.0, 1e-5, 0.01, 0.01, 200, 1.1000, 1.1002)
    check("half-spread in bps: 2 pips on 1.10 = 0.909 bp",
          abs(sh.half_spread_bps(wide) - 0.9091) < 1e-3, f"{sh.half_spread_bps(wide):.4f}")

    # ---- 4. deltas and actions -------------------------------------------
    specs = {p: spec(p, b, sh.ASSET_CLASS[p], 1.0, 1e-5, 0.01, 0.01, 200, 1.0999, 1.1001)
             for p, b in sh.bb.BROKER_SYMBOL.items()}
    w = pd.Series(0.0, index=["EURUSD=X"])
    w["EURUSD=X"] = 0.02                                   # $2,000 -> 0.018 -> 0.01 lots
    rows = sh.build_rows(w, 100_000, specs, {"EURUSDm": 0.5}, "2026-11-17", "t")
    r = [x for x in rows if x["panel"] == "EURUSD=X"][0]
    check("delta is target minus simulated position",
          r["target_lots"] == 0.01 and r["delta_lots"] == -0.49,
          f"target={r['target_lots']} delta={r['delta_lots']} action={r['action']}")
    flat = [x for x in sh.build_rows(pd.Series(0.0, index=["EURUSD=X"]), 100_000, specs,
                                     {"EURUSDm": 0.5}, "2026-11-17", "t")
            if x["panel"] == "EURUSD=X"][0]
    check("a zero target closes the simulated position",
          flat["action"] == "sell" and flat["delta_lots"] == -0.5, f"{flat['delta_lots']}")

    # ---- 5. abort rule ----------------------------------------------------
    hot = [{**r, "action": "buy", "spread_ratio": 2.6},
           {**r, "action": "buy", "spread_ratio": 2.4},
           {**r, "action": "none", "spread_ratio": 9.9}]
    check("median > 2x aborts (ignores no-trade rows)",
          sh.decide(hot)["abort"] is True and sh.decide(hot)["median_spread_ratio"] == 2.5,
          f"median={sh.decide(hot)['median_spread_ratio']}")
    cool = [{**r, "action": "buy", "spread_ratio": 0.4}]
    check("median < 2x does not abort", sh.decide(cool)["abort"] is False, "median=0.4")
    check("no orders cannot abort", sh.decide([])["abort"] is False, "empty")

    # ---- 6. end-to-end offline rehearsal, idempotent ----------------------
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "shadow")
        rc1 = sh.main(["--source", "offline", "--outdir", out, "--equity", "100000"])
        rc2 = sh.main(["--source", "offline", "--outdir", out, "--equity", "100000"])
        with open(os.path.join(out, "intents.jsonl"), encoding="utf-8") as f:
            lines = [json.loads(x) for x in f if x.strip()]
        with open(os.path.join(out, "state.json"), encoding="utf-8") as f:
            state = json.load(f)
        header = lines[0]
        check("offline run logs one header + 17 intents",
              rc1 == 0 and header["type"] == "session" and len(lines) == 18,
              f"{len(lines)} lines")
        check("second run for the same session writes nothing",
              rc2 == 0 and len(lines) == 18, "idempotent")
        check("state records the session and target lots",
              state["sessions"] == 1 and len(state["lots"]) == 17,
              f"sessions={state['sessions']}")
        check("nothing in the log is an order", all("order_send" not in json.dumps(x) for x in lines),
              "no order fields")
        check("real quoted spreads are inside the backtest assumption",
              header["abort"] is False and header["median_spread_ratio"] < 1.0,
              f"median ratio {header['median_spread_ratio']}x")
        check("crypto exposure is disclosed on every session",
              header["labelled_crypto_beta"] is True
              and header["crypto_share_of_exposure"] is not None,
              f"crypto {header['crypto_share_of_exposure'] * 100:.1f}% of exposure")

    failed = [n for n, ok in CHECKS if not ok]
    print()
    print(f"{len(CHECKS) - len(failed)}/{len(CHECKS)} checks passed")
    if failed:
        for n in failed:
            print(f"  FAILED: {n}")
        return 1
    print("OK - the shadow measures and logs; it cannot send.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
