"""14 CFR Part 117 flight-duty limits (pilots). Source: research/04 §3 (eCFR Table A/B, 117.19, 117.25).

Only the pieces needed so far: Table B maximum flight duty period (FDP) and Table A maximum flight
time, for unaugmented operations. The full legality engine is milestone M4.
"""

from __future__ import annotations

# Table B: rows = scheduled start (acclimated local time), columns = segments 1..7+
_TABLE_B = [
    ((0, 359), [9, 9, 9, 9, 9, 9, 9]),
    ((400, 459), [10, 10, 10, 10, 9, 9, 9]),
    ((500, 559), [12, 12, 12, 12, 11.5, 11, 10.5]),
    ((600, 659), [13, 13, 12, 12, 11.5, 11, 10.5]),
    ((700, 1159), [14, 14, 13, 13, 12.5, 12, 11.5]),
    ((1200, 1259), [13, 13, 13, 13, 12.5, 12, 11.5]),
    ((1300, 1659), [12, 12, 12, 12, 11.5, 11, 10.5]),
    ((1700, 2159), [12, 12, 11, 11, 10, 9, 9]),
    ((2200, 2259), [11, 11, 10, 10, 9, 9, 9]),
    ((2300, 2359), [10, 10, 10, 9, 9, 9, 9]),
]

MIN_REST_H = 10.0          # 117.25: 10 consecutive hours incl. 8 h sleep opportunity
MAX_EXTENSION_H = 2.0      # 117.19: up to 2 h before takeoff (PIC + certificate holder)


def max_fdp_hours(report_hhmm: int, segments: int, acclimated: bool = True) -> float:
    """Maximum FDP in hours for a report time (HHMM, local acclimated) and number of segments."""
    if not 0 <= report_hhmm <= 2359:
        raise ValueError(f"report time out of range: {report_hhmm}")
    if segments < 1:
        raise ValueError("segments must be >= 1")
    col = min(segments, 7) - 1
    for (lo, hi), row in _TABLE_B:
        if lo <= report_hhmm <= hi:
            limit = float(row[col])
            return limit - 0.5 if not acclimated else limit
    raise ValueError(f"no Table B row for {report_hhmm}")


def max_flight_time_hours(report_hhmm: int) -> float:
    """Table A maximum flight time (unaugmented)."""
    if 0 <= report_hhmm <= 459 or 2000 <= report_hhmm <= 2359:
        return 8.0
    return 9.0


def hhmm(minutes_from_midnight: int) -> int:
    """Convert minutes after local midnight to an HHMM integer (wraps across midnight)."""
    m = minutes_from_midnight % (24 * 60)
    return (m // 60) * 100 + (m % 60)
