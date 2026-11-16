"""Collect the pre-2021 event table for the out-of-sample reversal test (SPECS_P3B.md).

Thin wrapper: reuses the validated P3 parser, but overrides the window and the output path
so the frozen `events_p3.csv` / `events_p3_excluded.csv` are never touched. No test logic here.

Run:  python research/alpha/p3b_collect.py
"""
import datetime as dt
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import p3_probe as p  # noqa: E402

p.START = dt.date(2016, 11, 6)
p.END = dt.date(2021, 10, 31)
sys.argv = ["p3b_collect", "--out", os.path.join(HERE, "events_p3_pre2021.csv")]
raise SystemExit(p.main())
