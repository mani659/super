"""P3 feasibility probe: can the frozen event set be assembled from free sources?

Frozen definitions: research/alpha/SPECS_W18.md section 3. This script does NOT test
an edge. It collects the event table and counts usable events against the pre-declared
discard condition (<100 usable -> P3 closed as unmeasurable on this account).

SOURCE
------
ForexFactory weekly calendar pages: server-rendered HTML, free, no key. Weekly, because
the `month=` URL silently ignores the year (`month=oct2025` serves Oct 2026) while
`week=mmmDD.YYYY` respects the historical year. Verified 2026-11-16.

TIMESTAMPS
----------
FF renders times in the viewer's timezone (Asia/Riyadh, UTC+3 for these requests). Each
event row carries `data-day-dateline`, the local midnight expressed as a UTC epoch, so

    event_utc = dateline_epoch + displayed_clock_time

is timezone-agnostic and DST-safe: the dateline already encodes the local day boundary,
and adding the displayed time yields the UTC instant. Blank time cells belong to the same
timestamp group as the nearest preceding timed row (FF's row grouping: the BoE time sits
on "BOE Monetary Policy Report", not on "Official Bank Rate"), so they carry forward
within a day; a day-breaker resets the carry. Nine known releases are asserted below.

EVENT SET (one fixed FF series per frozen family)
-------------------------------------------------
Only the numeric release row has actual + consensus; the statement/press-conference rows
do not. So each family maps to the release that prints the number, at the same timestamp:

  FOMC -> Federal Funds Rate (USD)        ECB -> Main Refinancing Rate (EUR)
  BoE  -> Official Bank Rate (GBP)        RBA -> Cash Rate (AUD)
  US CPI -> CPI m/m (USD)                 NFP -> Non-Farm Employment Change (USD)
  EA HICP -> CPI Flash Estimate y/y (EUR) UK CPI -> CPI y/y (GBP)

The choice of m/m or y/y is frozen here, before collection: US CPI uses headline m/m,
EA HICP and UK CPI use headline y/y, NFP uses the monthly change, rate families use the
policy rate level. A surprise is `actual - consensus` in those native units.

WINDOW
------
2021-11-07 (Sun) -> 2026-10-31 (Sat), 261 weeks. Chosen before fetching: five years span
the 2022 hiking cycle and the 2023-26 hold/cut cycle, so surprises are not all zero, and
the expected raw count (~415 at 83/yr) is comfortably above 100. A 12-month window could
not exceed 83 by construction and therefore could not test the discard condition.

USABLE
------
Timestamp (a real clock time, not "All Day"/"Tentative"), numeric actual, numeric
consensus, release date present in the exposed asset's own daily series, and closes for
+1/+3/+5 of that asset's own trading days. Exclusions are counted by reason, never
imputed (frozen rule 5).

OUTPUT
------
research/alpha/events_p3.csv: family, utc_timestamp, actual, consensus, surprise_z,
asset, ret_1d, ret_3d, ret_5d. `surprise_z` is causal: (s - mean(prior s)) /
std(prior s), expanding with at least 8 priors, so the first 8 events per family have
NaN and the current event never sets its own scale.
"""
import argparse
import collections
import datetime as dt
import os
import re
import sys
import time

import numpy as np
import pandas as pd
import requests
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data  # noqa: E402

START = dt.date(2021, 11, 7)      # Sunday
END = dt.date(2026, 10, 31)       # Saturday
CACHE = os.path.join(HERE, "cache", "ff_weeks")
OUT = os.path.join(HERE, "events_p3.csv")
DELAY = 0.7
TIMEOUT = 40

UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
    "Connection": "keep-alive",
}

FAMILIES = {
    "FOMC":    ("USD", {"federal funds rate"}),
    "ECB":     ("EUR", {"main refinancing rate"}),
    "BoE":     ("GBP", {"official bank rate"}),
    "RBA":     ("AUD", {"cash rate"}),
    "US_CPI":  ("USD", {"cpi m/m"}),
    "NFP":     ("USD", {"non-farm employment change", "nonfarm payrolls"}),
    "EA_HICP": ("EUR", {"cpi flash estimate y/y"}),
    "UK_CPI":  ("GBP", {"cpi y/y"}),
}

ASSET = {
    "FOMC": "^GSPC", "US_CPI": "^GSPC", "NFP": "^GSPC",
    "ECB": "EURUSD=X", "EA_HICP": "EURUSD=X",
    "BoE": "GBPUSD=X", "UK_CPI": "GBPUSD=X",
    "RBA": "AUDUSD=X",
}

# Known releases, checked against the parser. If these are wrong, every timestamp is
# suspect and the count must not be trusted.
KNOWN = [
    ("FOMC",    "2025-09-17", "18:00"),
    ("ECB",     "2025-09-11", "12:15"),
    ("BoE",     "2025-11-06", "12:00"),
    ("BoE",     "2025-09-18", "11:00"),
    ("RBA",     "2025-11-04", "03:30"),
    ("US_CPI",  "2025-09-11", "12:30"),
    ("NFP",     "2025-02-07", "13:30"),
    ("EA_HICP", "2025-10-31", "10:00"),
    ("UK_CPI",  "2025-09-17", "06:00"),
]

CLOCK_RE = re.compile(r"^(\d{1,2}):(\d{2})\s*([ap])\.?\s*m\.?$", re.I)


def week_starts(start, end):
    d = start
    while d.weekday() != 6:            # Monday=0, Sunday=6
        d += dt.timedelta(days=1)
    while d <= end:
        yield d
        d += dt.timedelta(days=7)


def week_url(sunday):
    return ("https://www.forexfactory.com/calendar?week="
            + f"{sunday.strftime('%b').lower()}{sunday.day}.{sunday.year}")


def fetch(session, sunday, refresh=False):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, f"{sunday.isoformat()}.html")
    if os.path.exists(path) and not refresh:
        html = open(path, "r", encoding="utf-8", errors="replace").read()
        if len(html) > 50_000 and "calendar__table" in html:
            return html, False
    url = week_url(sunday)
    last = None
    for attempt in range(6):
        try:
            r = session.get(url, timeout=TIMEOUT)
            if r.status_code in (403, 429, 500, 502, 503, 504):
                raise RuntimeError(f"HTTP {r.status_code}")
            r.raise_for_status()
            html = r.text
            if "calendar__table" not in html:
                raise RuntimeError("no calendar table in response")
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(html)
            return html, True
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(min(2.0 ** attempt, 30.0))
    raise RuntimeError(f"{url}: {last}")


def numbers_only(text):
    return re.sub(r"\s+", " ", (text or "")).strip()


def parse_clock(epoch, text):
    m = CLOCK_RE.match((text or "").strip())
    if not m:
        return None
    h, mi, ap = int(m.group(1)) % 12, int(m.group(2)), m.group(3).lower()
    if ap == "p":
        h += 12
    if h > 23 or mi > 59:
        return None
    return dt.datetime.utcfromtimestamp(epoch + h * 3600 + mi * 60)


def to_number(text):
    s = numbers_only(text).replace(",", "").replace("\u2212", "-")
    if not s or s.lower() in {"n/a", "na", "none", "-", "--", ""}:
        return None
    mult = 1.0
    if s.endswith("%"):
        s = s[:-1].strip()
    elif s[-1].upper() in "KMB":
        mult = {"K": 1e3, "M": 1e6, "B": 1e9}[s[-1].upper()]
        s = s[:-1].strip()
    s = s.lstrip("<>").strip()
    try:
        return float(s) * mult
    except ValueError:
        return None


def family_of(currency, title):
    t = numbers_only(title).lower()
    for fam, (cur, titles) in FAMILIES.items():
        if currency == cur and t in titles:
            return fam
    return None


def parse_page(html, sunday):
    """Return (rows, warnings). rows keep every event row; family filtering is later."""
    soup = BeautifulSoup(html, "lxml")
    table = soup.find("table", class_="calendar__table")
    if table is None:
        raise ValueError("no calendar__table")
    rows = []
    cur_epoch = None
    cur_time = None
    fresh_day = False
    warnings = collections.Counter()

    for tr in table.find_all("tr"):
        cls = tr.get("class") or []
        if "calendar__row--day-breaker" in cls:
            cur_time, cur_epoch, fresh_day = None, None, True
            continue
        if not tr.get("data-event-id"):
            continue

        ep = tr.get("data-day-dateline")
        if ep:
            cur_epoch = int(ep)
            fresh_day = False
        elif fresh_day or cur_epoch is None:
            warnings["missing_epoch_on_fresh_day"] += 1

        tcell = tr.find("td", class_="calendar__time")
        if tcell is not None:
            t = numbers_only(tcell.get_text(" ", strip=True))
            if t:
                cur_time = t

        title_el = tr.find("span", class_="calendar__event-title")

        def cell(name):
            td = tr.find("td", class_=name)
            return numbers_only(td.get_text(" ", strip=True)) if td is not None else ""

        impact_td = tr.find("td", class_="calendar__impact")
        impact = ""
        if impact_td is not None:
            span = impact_td.find("span")
            if span is not None:
                impact = " ".join(span.get("class", []))

        rows.append({
            "week": sunday,
            "title": numbers_only(title_el.get_text(" ", strip=True)) if title_el else "",
            "currency": cell("calendar__currency"),
            "time_text": cur_time or "",
            "dt_utc": parse_clock(cur_epoch, cur_time) if cur_epoch and cur_time else None,
            "actual": cell("calendar__actual"),
            "forecast": cell("calendar__forecast"),
            "previous": cell("calendar__previous"),
            "impact": impact,
        })

    # the served week must be the requested week, or the URL was silently overridden
    eps = [int(x) for x in re.findall(r'data-day-dateline="(\d+)"', html)]
    if eps:
        first = dt.datetime.utcfromtimestamp(min(eps)).date()
        last = dt.datetime.utcfromtimestamp(max(eps)).date()
        if abs((first - sunday).days) > 1:
            warnings["wrong_week"] += 1
        if abs((last - (sunday + dt.timedelta(days=6))).days) > 1:
            warnings["wrong_week_end"] += 1
    else:
        warnings["no_datelines"] += 1
    return rows, warnings


def build_series():
    panel = data.daily_panel()
    out = {}
    for asset in sorted(set(ASSET.values())):
        if asset not in panel.columns:
            raise SystemExit(f"panel lacks {asset}")
        s = panel[asset].dropna()
        if not s.index.is_unique:
            raise SystemExit(f"{asset} index is not unique")
        out[asset] = s
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--weeks", type=int, default=0,
                    help="debug: only the first N weeks; skips the full-window verdict")
    ap.add_argument("--known-only", action="store_true",
                    help="debug: fetch only the weeks containing the known-answer events")
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args()

    sundays = list(week_starts(START, END))
    if args.weeks:
        sundays = sundays[:args.weeks]
    if args.known_only:
        wanted = set()
        for fam, day, _ in KNOWN:
            d = dt.date.fromisoformat(day)
            wanted.add(d - dt.timedelta(days=(d.weekday() + 1) % 7))
        sundays = sorted(wanted)
    print(f"P3 feasibility probe | {START} -> {END} | {len(sundays)} weeks")
    print(f"source: ForexFactory weekly pages | cache: {CACHE}\n", flush=True)

    session = requests.Session()
    session.headers.update(UA)
    pages, failures = [], []
    for i, sunday in enumerate(sundays, 1):
        try:
            html, did_fetch = fetch(session, sunday, args.refresh)
            pages.append((sunday, html))
        except Exception as e:  # noqa: BLE001
            failures.append((sunday, str(e)))
            print(f"  [FAIL] week {sunday}: {e}", flush=True)
        if i % 25 == 0 or i == len(sundays):
            print(f"  fetched {i}/{len(sundays)} weeks ({len(failures)} failed)", flush=True)
        if did_fetch and i < len(sundays):
            time.sleep(DELAY)

    rows, warns = [], collections.Counter()
    for sunday, html in pages:
        try:
            r, w = parse_page(html, sunday)
            rows.extend(r)
            warns.update(w)
        except Exception as e:  # noqa: BLE001
            failures.append((sunday, f"parse: {e}"))

    print(f"\nparsed {len(rows)} event rows from {len(pages)} pages")
    if warns:
        print(f"parse warnings: {dict(warns)}")

    # ---- family rows, deduped by (family, timestamp) ----
    fam_rows = []
    for r in rows:
        fam = family_of(r["currency"], r["title"])
        if fam:
            fam_rows.append((fam, r))
    dedup = {}
    for fam, r in fam_rows:
        key = (fam, r["dt_utc"])
        old = dedup.get(key)
        if old is None or (not old["actual"] and r["actual"]) or (not old["forecast"] and r["forecast"]):
            dedup[key] = r
    events = [(fam, r) for (fam, _), r in dedup.items()]

    # ---- known-answer timestamp checks ----
    ok_weeks = {s for s, _ in pages}
    found = {}
    for fam, r in events:
        if r["dt_utc"] is not None:
            found[(fam, r["dt_utc"].strftime("%Y-%m-%d"))] = r["dt_utc"]
    known_fail = []
    for fam, day, hhmm in KNOWN:
        d = dt.date.fromisoformat(day)
        week = d - dt.timedelta(days=(d.weekday() + 1) % 7)
        if week not in ok_weeks:
            print(f"  [SKIP] known {fam} {day}: its week {week} was not fetched")
            continue
        got = found.get((fam, day))
        if got is None:
            known_fail.append(f"{fam} {day}: not found")
        elif got.strftime("%H:%M") != hhmm:
            known_fail.append(f"{fam} {day}: got {got.strftime('%H:%M')}Z want {hhmm}Z")
    if known_fail:
        print("\nKNOWN-ANSWER FAILURES - timestamps are not trustworthy:")
        for f in known_fail:
            print("  " + f)
        return 2
    if not args.weeks:
        print(f"known-answer timestamps: {len(KNOWN)}/{len(KNOWN)} pass")

    # ---- usability ----
    series = build_series()
    reasons = collections.Counter()
    usable, excluded = [], []

    def drop(fam, r, reason):
        reasons[(fam, reason)] += 1
        excluded.append({
            "family": fam,
            "utc_timestamp": r["dt_utc"].strftime("%Y-%m-%dT%H:%M:%SZ") if r["dt_utc"] else "",
            "actual": r["actual"],
            "consensus": r["forecast"],
            "reason": reason,
        })

    for fam, r in events:
        if r["dt_utc"] is None:
            drop(fam, r, "no_timestamp")
            continue
        actual = to_number(r["actual"])
        consensus = to_number(r["forecast"])
        if actual is None:
            drop(fam, r, "no_actual")
            continue
        if consensus is None:
            drop(fam, r, "no_consensus")
            continue
        asset = ASSET[fam]
        px = series[asset]
        day = pd.Timestamp(r["dt_utc"].date())
        if day not in px.index:
            drop(fam, r, "no_price_date")
            continue
        pos = int(px.index.get_loc(day))
        if pos + 5 >= len(px):
            drop(fam, r, "no_forward")
            continue
        p0, p1, p3, p5 = (float(px.iloc[pos]), float(px.iloc[pos + 1]),
                          float(px.iloc[pos + 3]), float(px.iloc[pos + 5]))
        if not all(np.isfinite(x) for x in (p0, p1, p3, p5)):
            drop(fam, r, "nan_price")
            continue
        usable.append({
            "family": fam,
            "utc_timestamp": r["dt_utc"],
            "actual": actual,
            "consensus": consensus,
            "asset": asset,
            "ret_1d": p1 / p0 - 1.0,
            "ret_3d": p3 / p0 - 1.0,
            "ret_5d": p5 / p0 - 1.0,
        })

    df = pd.DataFrame(usable)
    if df.empty:
        print("\nNO USABLE EVENTS")
        return 1
    df = df.sort_values(["family", "utc_timestamp"]).reset_index(drop=True)
    df["surprise"] = df["actual"] - df["consensus"]
    df["surprise_z"] = np.nan
    for fam, g in df.groupby("family"):
        s = g["surprise"]
        prior = s.shift(1)
        mu = prior.expanding(min_periods=8).mean()
        sd = prior.expanding(min_periods=8).std()
        z = (s - mu) / sd.replace(0.0, np.nan)
        df.loc[g.index, "surprise_z"] = z

    # ---- summary ----
    print(f"\nfamily rows (deduped): {len(events)} | usable: {len(df)}"
          f" | target for P3 to stay open: >=100")
    print(f"window of usable events: {df.utc_timestamp.min()} -> {df.utc_timestamp.max()}")
    print(f"\n{'family':<9}{'raw':>6}{'usable':>8}  exclusions")
    for fam in FAMILIES:
        raw = sum(1 for f, _ in events if f == fam)
        use = int((df.family == fam).sum())
        exc = ", ".join(f"{k[1]}={v}" for k, v in sorted(reasons.items()) if k[0] == fam)
        print(f"{fam:<9}{raw:>6}{use:>8}  {exc or '-'}")

    print("\ntime-of-day (UTC) per family - must be the real release slots, not scattered:")
    for fam in FAMILIES:
        times = collections.Counter(df.loc[df.family == fam, "utc_timestamp"]
                                    .dt.strftime("%H:%M"))
        print(f"  {fam:<9} {dict(sorted(times.items()))}")

    nz = int((df.surprise != 0).sum())
    z_ok = int(df.surprise_z.notna().sum())
    print(f"\nnonzero surprises: {nz}/{len(df)} | causal z available: {z_ok}/{len(df)}")
    print(f"failed weeks: {len(failures)}")
    for s, e in failures[:10]:
        print(f"  {s}: {e}")

    out_cols = ["family", "utc_timestamp", "actual", "consensus", "surprise_z",
                "asset", "ret_1d", "ret_3d", "ret_5d"]
    out = df[out_cols].copy()
    out["utc_timestamp"] = out["utc_timestamp"].dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    out.to_csv(args.out, index=False, float_format="%.8g")
    print(f"\nwrote {args.out} ({len(out)} rows)")
    exc_path = (args.out[:-4] if args.out.endswith(".csv") else args.out) + "_excluded.csv"
    pd.DataFrame(excluded).to_csv(exc_path, index=False)
    print(f"wrote {exc_path} ({len(excluded)} excluded rows)")

    if args.weeks or args.known_only:
        print("\n(debug subset: no verdict)")
        return 0

    print("\n" + "=" * 78)
    if len(df) >= 100:
        print(f"P3 DATA FEASIBLE: {len(df)} usable events >= 100. Discard condition NOT met.")
        print("Next: one preregistered run of the Spec B rule (no new families, no re-tuning).")
        return 0
    print(f"P3 CLOSED: {len(df)} usable events < 100. The event set is unmeasurable on")
    print("free data with these definitions. No further text work; record and stop.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
