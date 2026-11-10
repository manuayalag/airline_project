"""Synthetic data must stay consistent with the class files and be deterministic."""

import hashlib

import pandas as pd

from stormdesk import config
from stormdesk.data import loaders, reconcile, synth


def test_passengers_match_flight_counts(built):
    t = built["tables"]
    f = t["flights"].set_index("flight_id")
    g = t["passengers"].groupby("flight_id").agg(
        n=("pax_id", "size"), um=("unaccompanied_minor", "sum"), wc=("wheelchair_service", "sum"),
        conn=("connecting", "sum"), intl=("international_itinerary", "sum"))
    for fid, row in f.iterrows():
        assert g.loc[fid, "n"] == row.booked
        assert g.loc[fid, "um"] == row.um
        assert g.loc[fid, "wc"] == row.wheelchair
        assert g.loc[fid, "conn"] == row.connecting
        expected_intl = row.booked if row.is_international else min(row.international, row.booked - row.um)
        assert g.loc[fid, "intl"] == expected_intl


def test_um_travel_alone_and_are_children(built):
    p = built["tables"]["passengers"]
    um = p[p.unaccompanied_minor]
    assert um.party_size.eq(1).all()
    assert um.age.between(5, 11).all()


def test_every_departure_has_an_aircraft_source(built):
    legs = built["tables"]["aircraft_legs"]
    deps = legs[legs.kind == "mci_departure"]
    inbound = set(legs[legs.kind == "inbound"].linked_mci_flight)
    first_wave = set(deps.sort_values("dep_min").head(config.OVERNIGHT_AIRCRAFT).linked_mci_flight)
    assert len(deps) == 67
    assert set(deps.linked_mci_flight) == inbound | first_wave
    assert len(inbound) == 67 - config.OVERNIGHT_AIRCRAFT


def test_a31_inbound_from_denver(built):
    legs = built["tables"]["aircraft_legs"]
    a31 = legs[(legs.aircraft_id == "A31") & (legs.kind == "inbound")].iloc[0]
    assert a31.origin == "DEN" and a31.dest == "MCI"
    assert a31.arr_time <= "2026-10-07T12:35"


def test_turns_and_block_times_positive(built):
    legs = built["tables"]["aircraft_legs"].sort_values(["aircraft_id", "dep_min"])
    assert (legs.block_min > 0).all()
    for _, g in legs.groupby("aircraft_id"):
        gaps = g.dep_min.values[1:] - g.arr_min.values[:-1]
        assert (gaps >= config.TURN_MIN).all()


def test_crew_model_reproduces_dataset(built):
    c = built["tables"]["crew_duty"]
    assert len(c) == 67
    assert c.model_error_h.mean() < 0.25
    assert c.model_error_h.max() <= 1.0


def test_hotels_keep_class_inventory(built):
    h = built["tables"]["hotels"]
    assert len(h) == 20
    assert h[~h.synthetic].rooms_available.sum() == 207


def test_stakeholders_cover_class_board(built):
    s = built["tables"]["stakeholders"]
    for name in ["Cabin crew", "ATC", "Pilots", "Mechanics", "Customs and Border Protection", "Fuel consortium", "Hotels and transport"]:
        assert name in set(s.name)
    assert s.loc[s.name == "Pilots", "ai_role"].item() == "NO gen AI"


def test_deterministic():
    def digest():
        rec = reconcile.reconcile(loaders.load_all())
        out = synth.generate(rec)
        blob = pd.util.hash_pandas_object(out["passengers"].drop(columns=["inbound_leg_id"]).astype(str), index=False).sum()
        return hashlib.md5(str(blob).encode()).hexdigest()
    assert digest() == digest()
