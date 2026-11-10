"""Loading and reconciliation reproduce the known facts of the class files."""


def test_schedule_docx(raw):
    s = raw["schedule"]
    assert len(s) == 67
    assert s.dep_time.iloc[0] == "05:45" and s.dep_time.iloc[-1] == "22:10"
    assert s.dep_time.is_monotonic_increasing          # AM/PM carry-forward parsed correctly
    assert s.loc[s.aircraft_id == "A02", "aircraft_type"].item() == "737 MAX 8"
    assert s.priority.isna().sum() == 1                # flight 67 has no priority in the docx


def test_dataset_xlsx_totals(raw):
    p = raw["dataset"]["passengers"]
    assert len(p) == 67
    assert p["Booked Pax"].sum() == 9017
    assert p["Connecting Pax"].sum() == 2206
    assert p["Unaccompanied Minors"].sum() == 69
    assert p["Wheelchair/Service"].sum() == 291
    assert raw["dataset"]["hotels"]["Rooms Available"].sum() == 207


def test_conflict_counts(rec):
    c = rec.conflicts_df()
    assert (c.field == "type").sum() == 37             # aircraft type docx vs xlsx
    assert (c.field == "priority").sum() == 53         # priority docx vs xlsx
    assert (c.field == "booked").sum() == 67           # every flight's pax count differs
    totals = c[c.field == "departing_pax_total"].sources.item()
    assert "docx_booked=9888" in totals and "xlsx_booked=9017" in totals
    assert (c.field == "date").sum() == 1              # schedule dated Oct 6, storm on Oct 7
    assert (c.field == "mx_deadline_date_basis").sum() == 1


def test_mx_deadline_date_basis(rec):
    a = rec.aircraft.set_index("aircraft_id")
    assert a.loc["A02", "mx_deadline_literal"] == "2026-10-06T16:00"
    assert a.loc["A02", "mx_deadline"] == "2026-10-07T16:00"     # shifted to the storm day (default mode)


def test_precedence_rules(rec):
    f = rec.flights.set_index("flight_id")
    assert f.loc["F01", "aircraft_type"] == "737 MAX 8"     # xlsx wins for operational fields
    assert f.loc["F01", "dep_time"] == "05:45"              # docx wins for schedule fields
    assert f.loc["F01", "booked"] == 133 and f.loc["F01", "booked_docx"] == 168
    assert f.loc["F01", "priority_docx"] == "P1" and f.loc["F01", "priority_xlsx"] == "P3"


def test_network_typo_fixes(rec):
    n = rec.network.set_index("airport")
    assert n.loc["MDW", "tier"] == "Tier 1"
    assert n.loc["BOS", "tier"] == "Tier 2"
