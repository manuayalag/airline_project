import os

import pytest

from stormdesk.adapters.base import ClassFilesAdapter, ScenarioTimelineAdapter
from stormdesk.llm.provider import FixtureMissing, FixtureProvider, LLMRequest


def test_timeline_replay(built):
    tl = ScenarioTimelineAdapter(ClassFilesAdapter())
    upto_gdp = list(tl.events_until("2026-10-07T11:15"))
    assert upto_gdp[-1].kind == "gdp"
    assert upto_gdp[0].time.startswith("2026-10-06T08:00")
    gs = tl.events_between("2026-10-07T12:00", "2026-10-07T12:30")
    kinds = {e.kind for e in gs}
    assert {"ground_stop", "airborne", "directive"} <= kinds
    a31 = next(e for e in gs if e.kind == "airborne")
    assert a31.payload["fuel_min"] == 55


def test_fixture_provider_roundtrip(tmp_path):
    fp = FixtureProvider(root=tmp_path)
    req = LLMRequest("orchestrator", "D2-1115-GDP", 3, "sys", "user")
    with pytest.raises(FixtureMissing):
        fp.complete(req)
    fp.save(req, {"phase": "GDP", "options": []})
    assert fp.complete(req)["phase"] == "GDP"
    other = LLMRequest("orchestrator", "D2-1115-GDP", 4, "sys", "changed input")
    out = fp.complete(other)
    assert out["_meta"]["fixture_fallback"].startswith("orchestrator__D2-1115-GDP")


@pytest.mark.skipif(os.environ.get("STORMDESK_LIVE_TESTS") != "1", reason="live network test (set STORMDESK_LIVE_TESTS=1)")
def test_live_public_feeds():
    from stormdesk.adapters.live import AviationWeatherAdapter, NASStatusAdapter
    assert isinstance(AviationWeatherAdapter().metar("KMCI"), list)
    NASStatusAdapter().airport("MCI")      # returns None when MCI is normal
