"""The storm simulation is deterministic, safe under both policies, and shows the expected trade-offs."""

import pytest

from stormdesk.sim import storm_sim as S


@pytest.fixture(scope="module")
def sim(built):
    return S.simulate(seeds=8, start=1000)


def test_deterministic(sim, built):
    again = S.simulate(seeds=2, start=1000)
    first = sim[sim.seed.isin([1000, 1001])].reset_index(drop=True)
    cols = ["policy", "seed", "cancelled", "late_cancels", "pax_without_seat_today"]
    assert first[cols].equals(again[cols])


def test_no_illegal_departures_under_either_policy(sim):
    assert (sim.illegal_departures == 0).all()


def test_stormdesk_protects_vulnerable_and_tomorrow(sim):
    b, s = sim[sim.policy == "baseline"], sim[sim.policy == "stormdesk"]
    assert s.vulnerable_without_seat.sum() < b.vulnerable_without_seat.sum()
    assert s.first_wave_uncovered.sum() <= b.first_wave_uncovered.sum()
    assert s.late_cancels.mean() < b.late_cancels.mean()
