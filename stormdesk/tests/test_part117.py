import pytest

from stormdesk.rules import part117


@pytest.mark.parametrize("report,segments,expected", [
    (700, 1, 14), (1159, 2, 14), (700, 7, 11.5), (1200, 4, 13), (1300, 5, 11.5),
    (1700, 3, 11), (2200, 2, 11), (2330, 4, 9), (30, 1, 9), (430, 5, 9), (530, 6, 11), (615, 3, 12),
])
def test_table_b(report, segments, expected):
    assert part117.max_fdp_hours(report, segments) == expected


def test_not_acclimated_subtracts_half_hour():
    assert part117.max_fdp_hours(700, 1, acclimated=False) == 13.5


def test_segments_cap_at_seven():
    assert part117.max_fdp_hours(800, 9) == part117.max_fdp_hours(800, 7)


def test_table_a():
    assert part117.max_flight_time_hours(300) == 8
    assert part117.max_flight_time_hours(600) == 9
    assert part117.max_flight_time_hours(2100) == 8


def test_hhmm_wraps():
    assert part117.hhmm(-20) == 2340
    assert part117.hhmm(6 * 60 + 5) == 605


def test_bad_input():
    with pytest.raises(ValueError):
        part117.max_fdp_hours(2400, 1)
    with pytest.raises(ValueError):
        part117.max_fdp_hours(800, 0)
