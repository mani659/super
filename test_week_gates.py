"""
test_week_gates.py
==================
Verification for the V2 week-test conformance gates C1..C5 and for the two
defect fixes that were blocking them (D1 shadow persistence, D2 ST logging).

Run from Super\\ folder:   python test_week_gates.py
No MT5 terminal required. No pytest required (pytest is not installed here).

What is covered
---------------
C1..C5  each gate is exercised twice -- once with a fixture that MUST pass and
        once with one that MUST fail -- so a gate that silently always returns
        True, or that never returns anything, is caught.
D1      open shadow legs survive a process restart, so rows == 2 x signals.
D2      SuperTrendBotV2 INFO reaches the FILE handler but not the console one.
"""

import csv
import json
import logging
import logging.handlers          # must be imported explicitly (and before mocking)
import shutil
import sys
import tempfile
import unittest
import datetime as dt
from pathlib import Path
from unittest.mock import MagicMock

# -- Mock MetaTrader5 before any project import (matches the other test files) --
mt5_mock = MagicMock()
mt5_mock.TIMEFRAME_M1 = 1
mt5_mock.TIMEFRAME_M15 = 900
mt5_mock.TIMEFRAME_M30 = 1800
mt5_mock.TIMEFRAME_H4 = 16380
mt5_mock.ORDER_TYPE_BUY = 0
mt5_mock.ORDER_TYPE_SELL = 1
sys.modules["MetaTrader5"] = mt5_mock

sys.path.insert(0, str(Path(__file__).parent))

import v2_week_gates as GATES  # noqa: E402


# ---------------------------------------------------------------------------
# fixtures
# ---------------------------------------------------------------------------
def guard_row(**kw):
    r = dict(timestamp_utc="2026-09-28 00:00:00", mode="log", decision="PASS",
             rule="ok", symbol="XAUUSDm", bot="GhostSniperV2", magic="202",
             mid_price=4200.0, spread=0.26, stop_dist_price=10.0,
             cost_pct_of_stop=2.6, atr=5.0, stop_atr_mult=2.0, volume=0.01,
             volume_min=0.01, at_min_lot=True, risk_usd=1.0,
             risk_pct_equity=0.02, symbol_open_risk_pct=0.02,
             actionable=True, reason="ok")
    r.update(kw)
    return r


def shadow_row(**kw):
    r = dict(signal_ts_utc="2026-09-28 01:00:00", variant="MIRROR_NATIVE",
             symbol="XAUUSDm", real_side="SELL", mirror_side="BUY",
             entry_price=4200.0, stop_price=4195.0, target_price=4205.0,
             real_risk_dist=5.0, mirror_risk_dist=7.5, mirror_wide_mult=1.0,
             entry_atr=3.0, conviction=50.0, resolved_ts_utc="2026-09-28 01:10:00",
             exit_reason="TP", hold_min=10.0, realized_R=0.66667, mfe_R=0.67,
             mae_R=-0.1, implied_usd=2.5, spread_cost=0.26,
             implied_usd_net=2.24, status="RESOLVED", meta="{}")
    r.update(kw)
    return r


def good_guard():
    """A guard census the protocol's C1 would accept."""
    rows = []
    # 200+ rows so the volume check passes, and every breach is Ghost.
    for i in range(210):
        rows.append(guard_row(decision="WOULD_VETO", rule="cost_of_stop",
                              bot="GhostSniperV2", symbol="XAUUSDm",
                              cost_pct_of_stop=9.5, actionable=True))
    # gold medians right on the protocol's expected values
    rows.append(guard_row(bot="SuperTrendBotV2", symbol="XAUUSDm", decision="PASS",
                          cost_pct_of_stop=1.90, stop_atr_mult=2.5))
    rows.append(guard_row(bot="CABSuperBotV2", symbol="XAUUSDm", decision="PASS",
                          cost_pct_of_stop=0.33, stop_atr_mult=8.0))
    return rows


def good_shadow(n=10):
    rows = []
    for i in range(n):
        ts = f"2026-09-28 01:{i:02d}:00"
        rows.append(shadow_row(signal_ts_utc=ts, variant="MIRROR_NATIVE",
                               exit_reason="TP", realized_R=0.66667,
                               implied_usd=2.5, implied_usd_net=2.24))
        rows.append(shadow_row(signal_ts_utc=ts, variant="MIRROR_WIDE",
                               exit_reason="TP", realized_R=0.66667,
                               implied_usd=10.0, implied_usd_net=9.74))
    return rows


def verdicts(res):
    """name -> bool, so a test can assert one specific gate."""
    return {name: passed for name, passed, _ in res}


# ===========================================================================
# C1 — risk-guard liveness
# ===========================================================================
class TestC1Guard(unittest.TestCase):
    def test_passing_fixture_passes(self):
        v = verdicts(GATES.c1_guard_liveness(good_guard()))
        self.assertTrue(v["rows >= 200"])
        self.assertTrue(v["zero VETO (mode=log)"])
        self.assertTrue(v["all rows mode=log"])
        self.assertTrue(v[">=99% of WOULD_VETO are GHOST"])
        self.assertTrue(v["gold GHOST median cost within 20% of 10.0%"])
        self.assertTrue(v["gold ST median cost within 20% of 1.9%"])
        self.assertTrue(v["gold CAB median cost within 20% of 0.33%"])
        self.assertTrue(v["ST WOULD_VETO <= 2%"])
        self.assertTrue(v["CAB WOULD_VETO <= 2%"])

    def test_too_few_rows_fails(self):
        v = verdicts(GATES.c1_guard_liveness(good_guard()[:50]))
        self.assertFalse(v["rows >= 200"])

    def test_veto_in_log_mode_fails(self):
        rows = good_guard() + [guard_row(decision="VETO")]
        self.assertFalse(verdicts(GATES.c1_guard_liveness(rows))["zero VETO (mode=log)"])

    def test_non_log_mode_fails(self):
        rows = good_guard() + [guard_row(mode="enforce")]
        self.assertFalse(verdicts(GATES.c1_guard_liveness(rows))["all rows mode=log"])

    def test_st_would_veto_fails_the_99pct_ghost_share(self):
        # The actual week-1 reading: ST and CAB carry real breaches, so the
        # Ghost share drops below 99% and C1 fails. This must NOT pass.
        rows = good_guard()
        for i in range(10):
            rows.append(guard_row(bot="SuperTrendBotV2", symbol="GBPUSDm",
                                  decision="WOULD_VETO", rule="cost_of_stop",
                                  cost_pct_of_stop=36.0))
        v = verdicts(GATES.c1_guard_liveness(rows))
        self.assertFalse(v[">=99% of WOULD_VETO are GHOST"])
        self.assertFalse(v["ST WOULD_VETO <= 2%"])

    def test_cab_would_veto_rate_fails(self):
        rows = good_guard()
        for i in range(5):
            rows.append(guard_row(bot="CABSuperBotV2", symbol="AUDNZDm",
                                  decision="WOULD_VETO", cost_pct_of_stop=5.9))
        self.assertFalse(verdicts(GATES.c1_guard_liveness(rows))["CAB WOULD_VETO <= 2%"])

    def test_gold_median_out_of_tolerance_fails(self):
        rows = good_guard()
        rows = [r for r in rows if r["bot"] != "SuperTrendBotV2"]
        rows.append(guard_row(bot="SuperTrendBotV2", symbol="XAUUSDm",
                              decision="PASS", cost_pct_of_stop=4.0))
        v = verdicts(GATES.c1_guard_liveness(rows))
        self.assertFalse(v["gold ST median cost within 20% of 1.9%"])
        # and it fails the *other* way too (a median far below tolerance)
        rows[-1] = guard_row(bot="SuperTrendBotV2", symbol="XAUUSDm",
                             decision="PASS", cost_pct_of_stop=0.5)
        v = verdicts(GATES.c1_guard_liveness(rows))
        self.assertFalse(v["gold ST median cost within 20% of 1.9%"])

    def test_missing_gold_rows_reports_fail_not_pass(self):
        rows = [r for r in good_guard() if r["symbol"] != "XAUUSDm"]
        v = verdicts(GATES.c1_guard_liveness(rows))
        self.assertFalse(v["gold GHOST median cost within 20% of 10.0%"])

    def test_no_would_veto_rows_fails_the_99pct_check(self):
        rows = [guard_row(decision="PASS", mode="log") for _ in range(205)]
        self.assertFalse(verdicts(GATES.c1_guard_liveness(rows))
                         [">=99% of WOULD_VETO are GHOST"])


# ===========================================================================
# C2 — inverted-shadow liveness
# ===========================================================================
class TestC2Shadow(unittest.TestCase):
    def test_passing_fixture_passes(self):
        v = verdicts(GATES.c2_shadow_liveness(good_shadow()))
        self.assertTrue(v["rows >= 14 (>= 7 signals x 2)"])
        self.assertTrue(v["no duplicate (signal_ts, variant) rows"])
        self.assertTrue(v["every signal has NATIVE and WIDE"])
        self.assertTrue(v["rows == 2 x signals"])
        self.assertTrue(v["no DROPPED/OPEN"])
        self.assertTrue(v["NATIVE barrier wins == +0.66667R"])
        self.assertTrue(v["NATIVE barrier losses == -1.0R"])
        self.assertTrue(v["implied_usd_net == implied_usd - 0.26"])

    def test_too_few_rows_fails(self):
        self.assertFalse(verdicts(GATES.c2_shadow_liveness(good_shadow(5)))
                         ["rows >= 14 (>= 7 signals x 2)"])

    def test_half_resolved_signal_fails_pairing(self):
        rows = good_shadow()
        # drop the WIDE leg of the first signal -> exactly the D1 defect
        rows = [r for r in rows
                if not (r["signal_ts_utc"] == rows[0]["signal_ts_utc"]
                        and r["variant"] == "MIRROR_WIDE")]
        v = verdicts(GATES.c2_shadow_liveness(rows))
        self.assertFalse(v["every signal has NATIVE and WIDE"])
        self.assertFalse(v["rows == 2 x signals"])

    def test_duplicate_variant_row_fails(self):
        rows = good_shadow() + [rows_copy(good_shadow()[0])]
        v = verdicts(GATES.c2_shadow_liveness(rows))
        self.assertFalse(v["no duplicate (signal_ts, variant) rows"])
        self.assertFalse(v["rows == 2 x signals"])

    def test_broken_r_geometry_fails(self):
        rows = good_shadow()
        rows[0]["realized_R"] = 0.5          # win must be exactly +0.66667
        self.assertFalse(verdicts(GATES.c2_shadow_liveness(rows))
                         ["NATIVE barrier wins == +0.66667R"])
        rows = good_shadow()
        rows[2]["exit_reason"] = "SL"
        rows[2]["realized_R"] = -0.9          # loss must be exactly -1.0
        self.assertFalse(verdicts(GATES.c2_shadow_liveness(rows))
                         ["NATIVE barrier losses == -1.0R"])

    def test_time_exit_is_not_held_to_barrier_geometry(self):
        # A TIME exit books whatever the clock left; it must not fail the
        # barrier check. This is the rule that made the first readout wrong.
        rows = good_shadow()
        rows[0]["exit_reason"] = "TIME"
        rows[0]["realized_R"] = -0.08907
        self.assertTrue(verdicts(GATES.c2_shadow_liveness(rows))
                        ["NATIVE barrier wins == +0.66667R"])
        self.assertTrue(verdicts(GATES.c2_shadow_liveness(rows))
                        ["NATIVE barrier losses == -1.0R"])

    def test_spread_not_subtracted_fails(self):
        rows = good_shadow()
        rows[0]["implied_usd_net"] = rows[0]["implied_usd"]   # forgot -0.26
        self.assertFalse(verdicts(GATES.c2_shadow_liveness(rows))
                         ["implied_usd_net == implied_usd - 0.26"])

    def test_dropped_leg_fails(self):
        rows = good_shadow()
        rows[0]["status"] = "DROPPED"
        self.assertFalse(verdicts(GATES.c2_shadow_liveness(rows))["no DROPPED/OPEN"])


def rows_copy(r):
    import copy
    return copy.deepcopy(r)


# ===========================================================================
# C3 — the ST change is in the market
# ===========================================================================
class TestC3StChange(unittest.TestCase):
    def test_passing_fixture_passes(self):
        guard = [guard_row(bot="SuperTrendBotV2", symbol="XAUUSDm",
                           stop_atr_mult=2.5) for _ in range(3)]
        v = verdicts(GATES.c3_st_change(guard, 3))
        self.assertTrue(v[">= 3 ST_M1_TIMING_PROBE lines"])
        self.assertTrue(v["gold ST median stop_atr_mult >= 2.3"])

    def test_no_probe_lines_fails(self):
        # The actual week-1 reading: D2 made this unreachable.
        guard = [guard_row(bot="SuperTrendBotV2", symbol="XAUUSDm",
                           stop_atr_mult=2.5) for _ in range(3)]
        self.assertFalse(verdicts(GATES.c3_st_change(guard, 0))
                         [">= 3 ST_M1_TIMING_PROBE lines"])

    def test_two_probe_lines_is_not_enough(self):
        guard = [guard_row(bot="SuperTrendBotV2", symbol="XAUUSDm",
                           stop_atr_mult=2.5)]
        self.assertFalse(verdicts(GATES.c3_st_change(guard, 2))
                         [">= 3 ST_M1_TIMING_PROBE lines"])

    def test_stop_still_at_2x_atr_fails(self):
        guard = [guard_row(bot="SuperTrendBotV2", symbol="XAUUSDm",
                           stop_atr_mult=2.0) for _ in range(3)]
        self.assertFalse(verdicts(GATES.c3_st_change(guard, 3))
                         ["gold ST median stop_atr_mult >= 2.3"])

    def test_no_gold_rows_fails_rather_than_passes(self):
        self.assertFalse(verdicts(GATES.c3_st_change([], 3))
                         ["gold ST median stop_atr_mult >= 2.3"])


# ===========================================================================
# C4 — no unintended vetoes (frequency)
# ===========================================================================
def trade(system):
    return {"system": system}


class TestC4Frequency(unittest.TestCase):
    def _run(self, pre_n, post_n, days=4.82):
        pre = [trade("ST")] * pre_n["ST"] + [trade("CAB")] * pre_n["CAB"]
        post = [trade("ST")] * post_n["ST"] + [trade("CAB")] * post_n["CAB"]
        return verdicts(GATES.c4_frequency(pre, post, days, days))

    def test_unchanged_rate_passes(self):
        v = self._run({"ST": 30, "CAB": 43}, {"ST": 30, "CAB": 43})
        self.assertTrue(v["ST rate within +/-30% of pre-change"])
        self.assertTrue(v["CAB rate within +/-30% of pre-change"])

    def test_doubled_rate_fails(self):
        # the actual week-1 reading: ST +70%, CAB +56%
        v = self._run({"ST": 30, "CAB": 43}, {"ST": 51, "CAB": 67})
        self.assertFalse(v["ST rate within +/-30% of pre-change"])
        self.assertFalse(v["CAB rate within +/-30% of pre-change"])

    def test_small_drift_within_tolerance_passes(self):
        v = self._run({"ST": 30, "CAB": 43}, {"ST": 34, "CAB": 39})
        self.assertTrue(v["ST rate within +/-30% of pre-change"])
        self.assertTrue(v["CAB rate within +/-30% of pre-change"])

    def test_missing_baseline_fails_closed(self):
        res = GATES.c4_frequency([], [trade("ST")], 4.82, 4.82)
        self.assertFalse(verdicts(res)["ST rate within +/-30% of pre-change"])

    def test_detail_reports_stale_protocol_constants(self):
        pre = [trade("ST")] * 30 + [trade("CAB")] * 43
        post = [trade("ST")] * 30 + [trade("CAB")] * 43
        res = GATES.c4_frequency(pre, post, 4.82, 4.82)
        detail = dict((n, d) for n, _, d in res)
        self.assertIn("protocol constant 120/wk", detail["CAB rate within +/-30% of pre-change"])


# ===========================================================================
# C5 — clock integrity
# ===========================================================================
class TestC5Clock(unittest.TestCase):
    @staticmethod
    def _snaps(n, step_min):
        t0 = dt.datetime(2026, 9, 28, 0, 0, 0)
        return [t0 + dt.timedelta(minutes=step_min * i) for i in range(n)]

    def test_passing_fixture_passes(self):
        v = verdicts(GATES.c5_clock(self._snaps(100, 5), 0))
        self.assertTrue(v["snapshot interval <= 5 min (median)"])
        self.assertTrue(v["no gap > 15 min"])
        self.assertTrue(v["zero IPC send failed"])

    def test_large_gap_fails(self):
        snaps = self._snaps(10, 5)
        # append a 40-minute hole at the end so the max gap is unambiguous
        snaps.append(snaps[-1] + dt.timedelta(minutes=40))
        v = verdicts(GATES.c5_clock(snaps, 0))
        self.assertFalse(v["no gap > 15 min"])
        self.assertTrue(v["snapshot interval <= 5 min (median)"],
                        "a single hole must not fail the median check too")

    def test_ipc_failure_fails(self):
        v = verdicts(GATES.c5_clock(self._snaps(10, 5), 3))
        self.assertFalse(v["zero IPC send failed"])

    def test_no_snapshots_fails(self):
        self.assertFalse(verdicts(GATES.c5_clock([], 0))["snapshots present"])


# ===========================================================================
# D1 — shadow legs survive a restart
# ===========================================================================
class TestD1ShadowPersistence(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="wk_shadow_"))
        import v2.execution.inverted_shadow as IS
        self.IS = IS
        self._saved = (IS.LOG_DIR, IS.SHADOW_CSV)
        IS.LOG_DIR = str(self.tmp)
        IS.SHADOW_CSV = str(self.tmp / "v2_shadow_inverted_ghost.csv")
        self.sidecar = Path(IS._sidecar_path())
        self.cfg = self.tmp / "config.json"
        self.cfg.write_text(json.dumps({
            "inverted_shadow": {"enabled": True, "wide_mult": 4.0,
                                "min_stop_distance": 10.4,
                                "max_hold_minutes": 240.0,
                                "spread_cost": 0.26}}), encoding="utf-8")

    def tearDown(self):
        (self.IS.LOG_DIR, self.IS.SHADOW_CSV) = self._saved
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _new(self):
        return self.IS.InvertedGhostShadow(MagicMock(), str(self.cfg))

    def test_signal_writes_sidecar_with_both_legs(self):
        s = self._new()
        s.on_signal(real_side=-1, entry_price=4200.0, real_stop=4197.4,
                    atr=3.0, conviction=50.0, symbol="XAUUSDm", ts=1000.0)
        self.assertEqual(len(s._open), 2)
        data = json.loads(self.sidecar.read_text(encoding="utf-8"))
        self.assertEqual(len(data["legs"]), 2)
        self.assertEqual(data["counts"]["signals"], 1)
        variants = {leg["variant"] for leg in data["legs"]}
        self.assertEqual(variants, {"MIRROR_NATIVE", "MIRROR_WIDE"})

    def test_restart_reloads_open_legs(self):
        """The D1 defect: this used to come back empty."""
        s1 = self._new()
        s1.on_signal(real_side=-1, entry_price=4200.0, real_stop=4197.4,
                     atr=3.0, conviction=50.0, symbol="XAUUSDm", ts=1000.0)
        self.assertEqual(len(s1._open), 2)

        s2 = self._new()          # simulates a process restart
        self.assertEqual(len(s2._open), 2,
                         "open legs were lost across restart (D1 regression)")
        self.assertEqual(s2._counts["signals"], 1)
        self.assertEqual({leg.variant for leg in s2._open},
                         {"MIRROR_NATIVE", "MIRROR_WIDE"})

    def test_reloaded_legs_resolve_and_write_both_rows(self):
        """After a restart the sample must still end up 2 rows per signal."""
        s1 = self._new()
        s1.on_signal(real_side=-1, entry_price=4200.0, real_stop=4197.4,
                     atr=3.0, conviction=50.0, symbol="XAUUSDm", ts=1000.0)
        del s1

        s2 = self._new()
        # time stop: 240 min == 14400 s, well past opened_ts
        s2.tick(price=4200.0, ts=1000.0 + 14401.0)
        with open(self.IS.SHADOW_CSV, encoding="utf-8", newline="") as f:
            rows = [r for r in csv.DictReader(f) if r.get("variant")]
        self.assertEqual(len(rows), 2, "restart must not truncate the sample")
        self.assertEqual({r["variant"] for r in rows},
                         {"MIRROR_NATIVE", "MIRROR_WIDE"})

    def test_resolve_updates_sidecar(self):
        s = self._new()
        s.on_signal(real_side=-1, entry_price=4200.0, real_stop=4197.4,
                    atr=3.0, conviction=50.0, symbol="XAUUSDm", ts=1000.0)
        s.tick(price=4200.0, ts=1000.0 + 14401.0)
        data = json.loads(self.sidecar.read_text(encoding="utf-8"))
        self.assertEqual(len(data["legs"]), 0)
        self.assertEqual(data["counts"]["resolved"], 2)

    def test_corrupt_sidecar_degrades_to_empty_not_crash(self):
        self.sidecar.write_text("{not json", encoding="utf-8")
        s = self._new()
        self.assertEqual(len(s._open), 0)
        self.assertEqual(s._counts["signals"], 0)

    def test_bad_leg_entry_in_sidecar_is_skipped(self):
        self.sidecar.write_text(json.dumps({
            "counts": {"signals": 1},
            "legs": ["not-a-dict", {"variant": "MIRROR_WIDE", "side": -1,
                                    "entry": 4200.0, "stop": 4190.0,
                                    "target": 4205.0, "risk_dist": 10.0,
                                    "real_risk_dist": 2.5, "wide_mult": 4.0,
                                    "atr": 1.0, "opened_ts": 1.0,
                                    "meta": {}}],
        }), encoding="utf-8")
        s = self._new()
        self.assertEqual(len(s._open), 1)
        self.assertEqual(s._counts["signals"], 1)


# ===========================================================================
# D2 — SuperTrendBotV2 logging reaches the file
# ===========================================================================
class TestD2StLogging(unittest.TestCase):
    def test_noisy_loggers_are_not_silenced_at_the_logger_level(self):
        """The old code did setLevel(WARNING) here, which killed the file too."""
        import v2_unified_runner as RUN
        for name in RUN._NOISY_CONSOLE:
            lvl = logging.getLogger(name).level
            self.assertNotEqual(lvl, logging.WARNING,
                                f"{name} is still suppressed at the logger level; "
                                "D2 regression — C3 would be blind again")
            self.assertIn(lvl, (logging.NOTSET, logging.INFO, logging.DEBUG))

    def test_super_trend_logger_is_wired_for_info(self):
        import v2_unified_runner as RUN
        st = logging.getLogger("SuperTrendBotV2")
        self.assertTrue(st.isEnabledFor(logging.INFO),
                        "SuperTrendBotV2 cannot emit INFO; C3 unmeasurable")
        # Production reaches the file by propagating to the root logger, which
        # carries the runner's file handler. If propagation were off the level
        # check above would pass while the line still went nowhere.
        self.assertTrue(st.propagate,
                        "SuperTrendBotV2 does not propagate to root; its lines "
                        "would never reach the runner's file handler")

    def test_probe_line_reaches_the_root_file_handler_by_propagation(self):
        """The real production path: ST logger -> root -> file handler.

        The runner's own file handler is swapped out for a twin so the live
        log file is never written to by the test suite.
        """
        import v2_unified_runner as RUN
        tmp = Path(tempfile.mkdtemp(prefix="wk_root_"))
        probe = tmp / "root_probe.log"
        root = logging.getLogger()
        st = logging.getLogger("SuperTrendBotV2")
        twin = logging.handlers.RotatingFileHandler(probe, maxBytes=10_000_000,
                                                    backupCount=1, encoding="utf-8")
        twin.setFormatter(RUN._fh.formatter)      # same formatter as production
        saved_lvl, saved_prop = st.level, st.propagate
        try:
            root.removeHandler(RUN._fh)           # keep the live log untouched
            root.addHandler(twin)
            st.setLevel(logging.NOTSET)
            st.propagate = True
            st.info("ST_M1_TIMING_PROBE | XAUUSDm | dir=BUY | offset_bps=12.5")
            twin.flush()
        finally:
            st.setLevel(saved_lvl)
            st.propagate = saved_prop
            root.removeHandler(twin)
            root.addHandler(RUN._fh)
            twin.close()

        txt = probe.read_text(encoding="utf-8")
        self.assertIn("ST_M1_TIMING_PROBE", txt,
                      "a probe INFO did not survive propagation to the file "
                      "handler — C3 would still be blind")
        self.assertIn("[SuperTrendBotV2]", txt)
        shutil.rmtree(tmp, ignore_errors=True)

    def test_console_handler_carries_the_noise_filter(self):
        import v2_unified_runner as RUN
        kinds = [type(f).__name__ for f in RUN._ch.filters]
        self.assertIn("_ConsoleNoiseFilter", kinds,
                      "console filter missing — console would flood")

    def test_filter_drops_noisy_names_and_keeps_everything_else(self):
        import v2_unified_runner as RUN
        filt = RUN._ConsoleNoiseFilter()
        for name in RUN._NOISY_CONSOLE:
            rec = logging.LogRecord(name, logging.INFO, __file__, 1, "m", None, None)
            self.assertFalse(filt.filter(rec), f"{name} should be hidden on console")
        for name in ("V2Runner", "SuperTrendBotV2", "OrderRouter"):
            if name in RUN._NOISY_CONSOLE:
                continue
            rec = logging.LogRecord(name, logging.INFO, __file__, 1, "m", None, None)
            self.assertTrue(filt.filter(rec), f"{name} should reach the console")

    def test_st_info_reaches_file_but_not_console(self):
        """End-to-end: emit through handlers built exactly like the runner's.

        The console filter keys on logger NAME, so a noisy logger is hidden
        from the console at every level — including warnings — while the file
        still gets them. That is the contract the original comment described.
        """
        import v2_unified_runner as RUN
        tmp = Path(tempfile.mkdtemp(prefix="wk_log_"))
        console_stream = None
        try:
            fpath = tmp / "probe.log"
            fh = logging.handlers.RotatingFileHandler(fpath, maxBytes=10_000_000,
                                                      backupCount=2, encoding="utf-8")
            fh.setFormatter(logging.Formatter("%(asctime)s [%(name)s] %(levelname)s | %(message)s",
                                              datefmt="%Y-%m-%d %H:%M:%S"))
            console_stream = open(tmp / "console.txt", "w", encoding="utf-8")
            ch = logging.StreamHandler(stream=console_stream)
            ch.addFilter(RUN._ConsoleNoiseFilter())

            # the runner keys suppression on the exact logger NAME
            st = logging.getLogger("SuperTrendBotV2")
            quiet = logging.getLogger("V2Runner")
            saved = {lg: (lg.level, lg.propagate, list(lg.handlers))
                     for lg in (st, quiet)}
            try:
                for lg in (st, quiet):
                    lg.setLevel(logging.NOTSET)
                    lg.propagate = False
                    lg.addHandler(fh)
                    lg.addHandler(ch)
                st.info("ST_M1_TIMING_PROBE | XAUUSDm | dir=BUY | offset_bps=12.5")
                st.warning("MT5 reconnect needed")
                quiet.info("snapshot heartbeat")
                for lg in (st, quiet):
                    for h in lg.handlers:
                        h.flush()
            finally:
                for lg, (lvl, prop, handlers) in saved.items():
                    for h in handlers:
                        lg.removeHandler(h)
                    lg.setLevel(lvl)
                    lg.propagate = prop
                fh.close()

            file_txt = Path(fpath).read_text(encoding="utf-8")
            con_txt = (tmp / "console.txt").read_text(encoding="utf-8")

            # The file must be complete — this is what C3 depends on.
            self.assertIn("ST_M1_TIMING_PROBE", file_txt,
                          "the probe line must reach the FILE (this is C3)")
            self.assertIn("MT5 reconnect needed", file_txt,
                          "a noisy logger's warnings must still hit the file")
            self.assertIn("snapshot heartbeat", file_txt)

            # The console must be quiet for that logger only.
            self.assertNotIn("ST_M1_TIMING_PROBE", con_txt,
                             "the probe line must stay off the console")
            self.assertNotIn("MT5 reconnect needed", con_txt,
                             "a noisy logger is hidden at every level")
            self.assertIn("snapshot heartbeat", con_txt,
                          "non-noisy loggers must still reach the console")
        finally:
            if console_stream is not None:
                console_stream.close()
            shutil.rmtree(tmp, ignore_errors=True)

    def test_old_suppression_pattern_is_gone_from_executable_code(self):
        """The old logger-level suppression must not survive in live code.

        Comments are stripped first because the fix documents the old line on
        purpose; only executable statements count.
        """
        import v2_unified_runner as RUN
        import inspect
        code = "\n".join(
            ln for ln in inspect.getsource(RUN).splitlines()
            if not ln.lstrip().startswith("#")
        )
        self.assertNotIn("getLogger(_noisy).setLevel", code,
                         "logger-level suppression is back; D2 regression")
        self.assertIn("_ch.addFilter(_ConsoleNoiseFilter())", code,
                      "the console filter is what keeps the console quiet")


# ===========================================================================
# integration — the readout must consume the module (single source of truth)
# ===========================================================================
class TestReadoutUsesGates(unittest.TestCase):
    def test_readout_imports_the_gate_module(self):
        import v2_week1_readout as R
        self.assertIs(R.GATES, GATES)

    def test_readout_gate_names_match_module(self):
        """Every gate name rendered by the readout must come from v2_week_gates."""
        import v2_week1_readout as R
        import inspect
        src = inspect.getsource(R)
        for call in ("GATES.c1_guard_liveness(guard)",
                     "GATES.c2_shadow_liveness(shadow)",
                     "GATES.c3_st_change(guard, probe)",
                     "GATES.c4_frequency(pre, post, pdays, days)",
                     "GATES.c5_clock(snaps, ipc)"):
            self.assertIn(call, src, f"readout does not use the shared gate: {call}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
