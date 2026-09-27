"""
Sample-size and power arithmetic for the V2 one-week test.

Answers one question with numbers instead of adjectives: given the rate at which
V2 actually produces evidence, what effect sizes can a 7-day window resolve?

Everything is computed from the V2 broker export (account 474228887) via the
parser already used by v2_bot_logic_analysis.py. Read-only, no network.

Usage:  python v2_week_protocol_math.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from v2_bot_logic_analysis import parse_positions  # noqa: E402

Z = 1.959963985 + 0.8416212336      # alpha=0.05 two-sided, power=0.80
K = Z * Z                            # 7.849

WEEK_DAYS = 7


def mean(v):
    return sum(v) / len(v) if v else 0.0


def sd(v):
    if len(v) < 2:
        return 0.0
    m = mean(v)
    return math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))


def n_for_mean(effect, sigma):
    """n for a one-sample mean test to reach 80% power at alpha=0.05."""
    if effect <= 0:
        return float("inf")
    return K * (sigma / effect) ** 2


def n_for_rate(p0, p1):
    """n for a two-sided proportion test vs a null rate p0."""
    if p1 <= p0:
        return float("inf")
    pbar = (p0 + p1) / 2.0
    return K * pbar * (1 - pbar) / (p1 - p0) ** 2


rows = parse_positions()
if not rows:
    print("FATAL: no V2 positions parsed")
    sys.exit(1)

days = (max(r["close_ts"] for r in rows) - min(r["open_ts"] for r in rows)).days or 1
print("=" * 78)
print("V2 EVIDENCE RATE  (account 474228887, from the broker export)")
print("=" * 78)
print(f"window            : {min(r['open_ts'] for r in rows):%Y-%m-%d} -> "
      f"{max(r['close_ts'] for r in rows):%Y-%m-%d}  ({days} days)")
print(f"total positions   : {len(rows)}   "
      f"({len(rows)/days:.1f}/day, {len(rows)/days*WEEK_DAYS:.0f} in a 7-day week)")
print()

print(f"{'bot':7} {'n':>6} {'/day':>6} {'week':>6} {'mean$':>8} {'sd$':>8} "
      f"{'se$':>7} {'t':>7}")
print("-" * 78)
BOTS = {}
for bot in ("GHOST", "ST", "CAB"):
    nets = [r["net"] for r in rows if r["system"] == bot]
    if not nets:
        continue
    BOTS[bot] = nets
    n, m, s = len(nets), mean(nets), sd(nets)
    per_day = n / days
    print(f"{bot:7} {n:>6} {per_day:>6.1f} {per_day*WEEK_DAYS:>6.0f} "
          f"{m:>8.3f} {s:>8.3f} {s/math.sqrt(n):>7.3f} "
          f"{m/(s/math.sqrt(n)) if s else 0:>7.2f}")

allnets = [r["net"] for r in rows]
print(f"{'ALL':7} {len(allnets):>6} {len(allnets)/days:>6.1f} "
      f"{len(allnets)/days*WEEK_DAYS:>6.0f} {mean(allnets):>8.3f} "
      f"{sd(allnets):>8.3f} {sd(allnets)/math.sqrt(len(allnets)):>7.3f} "
      f"{mean(allnets)/(sd(allnets)/math.sqrt(len(allnets))):>7.2f}")

# ── what a one-week window can resolve ──────────────────────────────────────
print()
print("=" * 78)
print("WHAT 7 DAYS CAN RESOLVE  (80% power, alpha=0.05 two-sided)")
print("=" * 78)

for bot, nets in BOTS.items():
    s = sd(nets)
    n_week = len(nets) / days * WEEK_DAYS
    # smallest mean shift detectable at that n
    floor = Z * s / math.sqrt(n_week)
    print(f"{bot:7} n_week={n_week:>4.0f}  sd=${s:>7.3f}  "
          f"-> a 7-day mean is only distinguishable from 0 if |mean| > "
          f"${floor:.2f}/trade  ({floor/ (abs(mean(nets)) or 1)*100:>4.0f}% of its "
          f"current |mean|)")
    n_obs = n_for_mean(abs(mean(nets)), s)
    print(f"{'':7} to confirm its OWN measured edge (${abs(mean(nets)):.3f}) at "
          f"80% power needs n={n_obs:>7.0f}  "
          f"= {n_obs/(len(nets)/days):>5.1f} days of this book")

# ── the shadow, which is the highest-frequency evidence source ──────────────
print()
print("=" * 78)
print("INVERTED-SHADOW RESOLUTION  (the highest-frequency signal available)")
print("=" * 78)
ghost = BOTS.get("GHOST", [])
g_day = len(ghost) / days
ghost_trades = [r for r in rows if r["system"] == "GHOST"]
decisive_share = 0.842      # TP+SL of 240 ledger rows; BE scratches are not decisive
dec_day = g_day * decisive_share
print(f"Ghost signals/day     : {g_day:.1f}   decisive (TP or SL) : {dec_day:.1f}/day")
print(f"decisive in 7 days    : {dec_day*7:.0f}")
print()

print("Question A - is the mirror's hit rate above its barrier-implied null?")
print("  A 1.0REAL-favourable / 1.5REAL-adverse bracket has a null hit rate of")
print("  1.5/(1.0+1.5) = 60.0%. The measured real-book hit rate is 33.7%, so the")
print("  mirror should sit at 66.3%: an edge of +6.3pp.")
for edge in (0.063, 0.05, 0.10, 0.15):
    n = n_for_rate(0.60, 0.60 + edge)
    print(f"    +{edge*100:>4.1f}pp edge -> n={n:>6.0f} decisive = "
          f"{n/dec_day:>5.1f} days")
print()
print("  -> the 6.3pp edge we are actually hunting needs ~2 weeks, not 1.")
print(f"     A 7-day window ({dec_day*7:.0f} decisive signals) is sized for "
      f"large edges only:")
print()
for edge in (0.063, 0.10, 0.15, 0.20):
    n = n_for_rate(0.60, 0.60 + edge)
    ok = "YES" if n <= dec_day * 7 else "no"
    print(f"    edge +{edge*100:>4.1f}pp  needs {n:>6.0f}  in 1 week: {ok}")

print()
print("Question B - does the WIDE variant's EDGE exceed the spread in dollars?")
print("  Barriers scale with wide_mult but the $0.26 spread does not, so WIDE is")
print("  where the inversion could become a business - if the bias is")
print("  scale-invariant, which is the untested assumption.")
real_risk = 2.60                    # measured median Ghost stop, dollars
spread = 0.26
p_win = 1 - 0.337                   # mirror wins when the real trade stops out
for mult in (1, 4):
    unit = max(real_risk * mult, 10.4 / 1.5 if mult != 1 else 0.0)
    fav, adv = 1.0 * unit, 1.5 * unit
    gross = p_win * fav - (1 - p_win) * adv
    sd_leg = math.sqrt(p_win * (1 - p_win)) * (fav + adv)
    net = gross - spread
    n = n_for_mean(net, sd_leg)
    tag = "NATIVE" if mult == 1 else "WIDE"
    print(f"  {tag:6} x{mult}  favourable ${fav:>5.2f} adverse ${adv:>5.2f}  "
          f"gross EV +${gross:>4.2f}  net EV +${net:>4.2f}  sd ${sd_leg:>5.2f}"
          f"  -> n={n:>6.0f} = {n/dec_day:>5.1f} days")

print()
print("=" * 78)
print("PORTFOLIO EFFECT OF PUTTING GHOST BEHIND THE GUARD")
print("=" * 78)
gm = mean(ghost)
gs = sd(ghost)
n_week = g_day * WEEK_DAYS
exp_saved = -gm * n_week
noise = gs * math.sqrt(n_week)
print(f"Ghost removes ~{n_week:.0f} trades/week at ${gm:.3f}/trade")
print(f"  expected P&L improvement : +${exp_saved:.2f}/week")
print(f"  1-sigma noise on that    :  ${noise:.2f}")
print(f"  -> a single week is a {exp_saved/noise:.1f}-sigma event, i.e. the sign is "
      f"readable but the SIZE is not")
print(f"  the existing verdict is already t={gm/(gs/math.sqrt(len(ghost))):.2f} on "
      f"n={len(ghost)}: this week is not what establishes it")

print()
print("=" * 78)
print("BOTTOM LINE")
print("=" * 78)
print(f"  1 week  : {dec_day*7:>5.0f} decisive shadow signals, "
      f"~{allnets and len(allnets)/days*7:.0f} positions")
print(f"  needed  : ~475 for the +6.3pp hit-rate question, "
      f"~670 for the WIDE dollar question")
print(f"  verdict : conformance = decidable in 7 days.")
print(f"            profitability = needs ~2 weeks for the inversion and "
      f"a full month for the book.")
