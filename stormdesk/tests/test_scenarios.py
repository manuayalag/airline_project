"""Scenarios: the thunderstorm keeps its behaviour, an outage gives no warning, snow adds deicing time."""

import pytest

from stormdesk.sim import storm_sim as S


@pytest.fixture(scope="module")
def data(built):
    return S.Data()


def test_thunderstorm_defaults_are_unchanged():
    s = S.draw_storm(1000)
    assert (s.kind, s.forecast, s.blocks_departures, s.overhead, s.deice) == ("storm", True, False, True, 0)


def test_outage_blocks_departures_for_the_whole_stop_and_has_no_lightning():
    s = S.draw_outage(1000)
    assert s.kind == "outage" and not s.forecast and not s.closures and s.gdp_delay == 0
    assert not s.ramp_open(s.gs_start) and not s.ramp_open(min(s.gs_end, S.DAY_END) - 1)
    assert s.ramp_open(s.gs_start - 1)
    lo, hi = (S._m(x) for x in S.OUTAGE_PARAMS["ground_stop_start"])
    assert lo <= s.gs_start <= hi


def test_without_warning_stormdesk_makes_no_day_before_plan(data):
    for seed in range(1000, 1004):
        day = S.Day(data, S.draw_outage(seed), "stormdesk")
        day.run()
        assert "proactive day before" not in day.cancel_why.values()
        assert all(t >= 0 for t in day.cancel_at.values())          # nothing decided on Day 1


def test_snow_adds_deicing_inside_its_window_only():
    s = S.draw_snow(1000)
    assert s.kind == "snow" and s.forecast and s.deice > 0 and not s.blocks_departures
    assert s.deice_at(s.window[0]) == s.deice and s.deice_at(s.window[1]) == 0


@pytest.mark.parametrize("kind", list(S.SCENARIOS))
def test_every_scenario_runs_both_policies_legally(data, kind):
    df = S.simulate(seeds=3, start=1000, data=data, scenario=kind)
    assert set(df.policy) == {"baseline", "stormdesk"} and set(df.scenario) == {kind}
    assert (df.illegal_departures == 0).all()


def test_simulator_snow_day_runs_and_protects():
    """The Simulator's snow day (approved assumptions): both policies run, no illegal departure, vulnerable passengers kept."""
    from stormdesk.ui import simulator as U
    storm, outs = U.run_snow(S._m("05:00"), 8, 25, 3, 45, 90, S._m("09:00"), 120, False, False, False, 0.8, "staged")
    assert storm["kind"] == "snow" and storm["deice"] == 25 and len(storm["closures"]) == 3
    base, sd = outs
    assert base["illegal_departures"] == 0 and sd["illegal_departures"] == 0
    assert sd["vulnerable_without_seat"] <= base["vulnerable_without_seat"]
