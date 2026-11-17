"""Live layer: picture classification, movement detection, event monitor and the store. No network."""

import json

import pytest

from stormdesk.live import events, feeds, picture, store

MCI = feeds.MCI


def row(**kw):
    base = {"hex": "abc123", "callsign": "SWA1234", "reg": "N8500Z", "type": "B738", "lat": MCI["lat"], "lon": MCI["lon"],
            "alt_ft": 5000, "gs_kt": 200, "track": 0, "vrate_fpm": 0, "on_ground": False}
    base.update(kw)
    return picture.enrich(base)


def test_enrich_southwest_people_estimate_uses_pack_seats():
    r = row()
    assert r["southwest"] and r["airline"] and r["carrier"] == "Southwest"
    assert r["seats"] == 175 and r["est_people"] == round(175 * picture.LOAD_FACTOR)


def test_private_aircraft_hide_registration_and_people():
    r = row(callsign="N123AB", type="C172")
    assert not r["airline"] and r["reg"] is None and r["est_people"] is None


def test_phases():
    north = MCI["lat"] + 0.2                                   # ~12 NM north
    assert row(lat=north, alt_ft=4000, vrate_fpm=-900, track=180)["phase"] == "arriving"
    assert row(lat=north, alt_ft=4000, vrate_fpm=1500, track=0)["phase"] == "departing"
    assert row(on_ground=True, alt_ft=MCI["elev_ft"])["phase"] == "on_ground"
    assert row(lat=north, alt_ft=35000, vrate_fpm=0, track=90)["phase"] == "overflight"


def test_movement_arrival_and_departure_near_the_field():
    near = MCI["lat"] + 0.05                                   # ~3 NM
    arr = row(lat=near, alt_ft=MCI["elev_ft"] + 1200, vrate_fpm=-700, track=180)
    dep = row(lat=near, alt_ft=MCI["elev_ft"] + 1200, vrate_fpm=1800, track=0)
    far = row(lat=MCI["lat"] + 0.6, alt_ft=MCI["elev_ft"] + 1200, vrate_fpm=-700, track=180)       # ~36 NM
    assert picture.movement(None, arr) == "arrival"
    assert picture.movement(None, dep) == "departure"
    assert picture.movement(None, far) is None
    landed = row(on_ground=True, alt_ft=MCI["elev_ft"])
    assert picture.movement({"phase": "arriving", "agl_ft": 600}, landed) == "arrival"


def test_runway_direction():
    assert picture.runway_for(190) == "19" and picture.runway_for(12) == "01"
    assert picture.runway_for(268) == "27" and picture.runway_for(140) is None


def test_summary_only_counts_what_is_there():
    rows = [row(), row(hex="b", callsign="N1", type="C172", lat=MCI["lat"] + 0.2, alt_ft=4000, vrate_fpm=-900, track=180)]
    s = picture.summary(rows)
    assert s["aircraft_within_30nm"] == 2 and s["southwest"] == 1 and s["airline"] == 1


def test_nas_events_for_mci_and_southwest_station():
    gs = {"airportId": "MCI", "groundStop": {"impactingCondition": "thunderstorms"}}
    out = events.nas([], [gs])
    assert out and out[0]["kind"] == "faa_mci" and "thunderstorms" in out[0]["summary"]
    assert events.nas([gs], [gs]) == []                              # no change, no event
    back = events.nas([gs], [])
    assert back and "normal" in back[0]["summary"]
    other = events.nas([], [{"airportId": "DAL", "groundStop": {"impactingCondition": "wind"}}])
    assert other and other[0]["kind"] == "faa_network"
    assert events.nas([], [{"airportId": "ZZZ", "groundStop": {}}]) == []    # not a Southwest station


def test_metar_thunder_and_gusts():
    calm = [{"rawOb": "METAR KMCI 162153Z 18011KT 10SM CLR", "wspd": 11}]
    storm = [{"rawOb": "METAR KMCI 162253Z 24028G41KT 2SM +TSRA BKN015CB", "wspd": 28, "wgst": 41}]
    kinds = {e["severity"] for e in events.metar(calm, storm)}
    assert "high" in kinds and "medium" in kinds
    assert any("No thunder" in e["summary"] for e in events.metar(storm, calm))


def test_nws_new_alert_only_once():
    a = [{"id": "x1", "event": "Severe Thunderstorm Warning", "headline": "until 5 PM"}]
    assert events.nws([], a)[0]["severity"] == "high"
    assert events.nws(a, a) == []


def test_store_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setenv("STORMDESK_LIVE_DB", str(tmp_path / "live.db"))
    with store.connect() as c:
        store.save_aircraft(c, "2026-11-16T22:00:00+00:00", [row()])
        store.save_aircraft(c, "2026-11-16T22:01:00+00:00", [row(alt_ft=4000)])
        store.save_status(c, "2026-11-16T22:00:00+00:00", "metar", [{"rawOb": "x"}])
        at, rows = store.picture_at(c)
        assert at.endswith("22:01:00+00:00") and len(rows) == 1 and rows[0]["alt_ft"] == 4000
        assert store.latest_status(c, "metar")[1] == [{"rawOb": "x"}]
        assert len(store.trails(c, at)["abc123"]) == 2


def test_feed_parsers_on_recorded_shapes():
    os = json.dumps({"time": 100, "states": [["a1", "SWA1 ", "US", 99, 100, -94.7, 39.3, 1000.0, False, 100.0, 180.0,
                                               -5.0, None, 1010.0, "1200", False, 0]]})
    r = feeds._opensky_rows(os)[0]
    assert r["callsign"] == "SWA1" and r["alt_ft"] == round(1000 * feeds.M_TO_FT) and r["vrate_fpm"] < 0
    al = json.dumps({"ac": [{"hex": "b2", "flight": "SWA2 ", "r": "N1", "t": "B738", "lat": 39.3, "lon": -94.7,
                             "alt_baro": "ground", "gs": 10, "track": 90}]})
    g = feeds._adsblol_rows(al)[0]
    assert g["on_ground"] and g["alt_ft"] == MCI["elev_ft"]


def test_ground_at_other_airfields_is_not_mci():
    olathe = row(lat=MCI["lat"] - 0.45, on_ground=True, alt_ft=MCI["elev_ft"])     # ~27 NM south
    assert olathe["phase"] == "other_airfield"
    assert picture.summary([olathe])["on_ground"] == 0


def test_free_form_notices_are_not_events_at_other_stations():
    assert events.nas([], [{"airportId": "LAS", "freeForm": {"text": "GA parking PPR"}}]) == []
    mci = events.nas([], [{"airportId": "MCI", "freeForm": {"text": "notice"}}])
    assert mci and mci[0]["severity"] == "info"


def test_analyst_facts_ignore_system_events(tmp_path, monkeypatch):
    monkeypatch.setenv("STORMDESK_LIVE_DB", str(tmp_path / "live.db"))
    from stormdesk.live import analyst
    with store.connect() as c:
        store.save_aircraft(c, "2026-11-16T22:00:00+00:00", [row()])
        store.add_event(c, "2026-11-16T22:00:05+00:00", "system", "info", "Regulatory watch skipped: credit", {}, "regulatory")
        store.add_event(c, "2026-11-16T22:00:06+00:00", "weather", "high", "Thunder reported at or near MCI", {}, "metar")
        f = analyst.facts(c, "2026-11-16T22:01:00+00:00")
    assert any("Thunder" in e for e in f["recent_events"]) and not any("skipped" in e for e in f["recent_events"])


def test_track_rule_catches_departures_first_seen_high_and_ignores_offset_traffic():
    away = row(lat=MCI["lat"] + 0.15, alt_ft=MCI["elev_ft"] + 6000, vrate_fpm=2200, track=5)       # 9 NM north, climbing away
    assert picture.movement(None, away) == "departure"
    toward = row(lat=MCI["lat"] + 0.2, alt_ft=MCI["elev_ft"] + 5000, vrate_fpm=-1500, track=185)   # 12 NM north, descending in
    assert picture.movement(None, toward) == "arrival"
    offset = row(lat=MCI["lat"] + 0.15, lon=MCI["lon"] + 0.35, alt_ft=MCI["elev_ft"] + 6000, vrate_fpm=2200, track=5)
    assert picture.movement(None, offset) is None                      # climbing, but its track misses MCI by ~15 NM
    ga = row(callsign="N123AB", type="C172", lat=MCI["lat"] + 0.15, alt_ft=MCI["elev_ft"] + 6000, vrate_fpm=2200, track=5)
    assert picture.movement(None, ga) is None                          # the track rule is for airline-type flights
    cruise = row(lat=MCI["lat"] + 0.15, alt_ft=35000, vrate_fpm=0, track=5)
    assert picture.movement(None, cruise) is None


def test_failed_source_is_retried_after_a_minute(tmp_path, monkeypatch):
    import time
    from stormdesk.live import poller
    monkeypatch.setenv("STORMDESK_LIVE_DB", str(tmp_path / "live.db"))
    p = poller.Poller(use_llm=False)
    bad = lambda: feeds.FeedResult("metar", False, error="URLError: getaddrinfo failed")
    with store.connect() as c:
        p.status(c, store.now(), "metar", bad, force=True)
    wait = p.next_at["metar"] - time.time()
    assert 0 < wait <= poller.RETRY_S + 1                          # not the 10-minute METAR interval
