"""Safety kernel and scoring engine behave as specified (AGENT_INTERACTIONS.md §4, research/04 §9)."""

import pytest

from stormdesk.rules import kernel
from stormdesk.scoring import engine, scorecard


def test_pilots_pass_warn_fail():
    ok = kernel.check_pilots("C", 5.0, 800, 3, delay_min=60, remaining_block_h=1.5)
    assert ok.status == "PASS" and ok.margin == 2.5
    ext = kernel.check_pilots("C", 2.0, 800, 3, delay_min=60, remaining_block_h=1.5)
    assert ext.status == "WARN" and ext.rule_id == "R3"          # needs a 0.5 h extension
    bad = kernel.check_pilots("C", 1.0, 800, 3, delay_min=120, remaining_block_h=1.5)
    assert bad.status == "FAIL" and bad.margin < -2


def test_extra_segments_shrink_limit():
    base = kernel.check_pilots("C", 4.0, 800, 3)
    more = kernel.check_pilots("C", 4.0, 800, 3, extra_segments=2)   # 13 h -> 12.5 h at 5 segments
    assert more.margin == pytest.approx(base.margin - 0.5)


def test_flight_attendants_and_rest():
    assert kernel.check_flight_attendants("C", 3.0, 60, 1.5).status == "PASS"
    assert kernel.check_flight_attendants("C", 2.0, 60, 1.5).status == "FAIL"
    assert kernel.check_rest("C", 9.5).status == "FAIL"
    assert kernel.check_rest("C", 10).status == "PASS"


def test_maintenance():
    now = "2026-10-07T07:00"
    assert kernel.check_maintenance("A", "2026-10-07T06:00", "Routine", "2026-10-07T09:00", now).status == "FAIL"   # AOG
    assert kernel.check_maintenance("A", "2026-10-07T12:00", "Routine", "2026-10-07T13:00", now).status == "FAIL"   # ends after
    assert kernel.check_maintenance("A", "2026-10-09T12:00", "Inspection due", "2026-10-07T13:00", now).status == "WARN"
    assert kernel.check_maintenance("A", "2026-10-09T12:00", "Routine", "2026-10-07T13:00", now).status == "PASS"


def test_minors():
    assert kernel.check_minors("F06", 2, international=True, diversion_risk=False).status == "FAIL"
    assert kernel.check_minors("F", 1, international=False, diversion_risk=True).status == "WARN"
    assert kernel.check_minors("F", 0, False, False).status == "PASS"


def test_tarmac_and_notification():
    assert kernel.check_tarmac("F", 185, international=False, food_water_given=True).status == "FAIL"
    assert kernel.check_tarmac("F", 185, international=True, food_water_given=True).status == "PASS"
    assert kernel.check_tarmac("F", 125, international=False, food_water_given=False).status == "FAIL"
    assert kernel.check_tarmac("F", 155, international=False, food_water_given=True).status == "WARN"
    assert kernel.check_notification("F", 31, notified=False).status == "FAIL"
    assert kernel.check_notification("F", 10, notified=False).status == "WARN"


def test_refunds_and_amenities():
    assert kernel.refund_due(True, 0, False, accepted_alternative=False).data["refund_due"]
    assert not kernel.refund_due(False, 2.5, False, False).data["refund_due"]
    assert kernel.refund_due(False, 3, False, False).data["refund_due"]
    assert not kernel.refund_due(False, 5, True, False).data["refund_due"]          # 6 h for international
    weather = kernel.amenities("uncontrollable", 4, misses_last_flight=True)
    assert not weather["hotel"] and weather["discounted_hotel_rate"]
    ctrl = kernel.amenities("controllable", 4, misses_last_flight=True)
    assert ctrl["hotel"] and ctrl["meal"] and ctrl["voucher_usd"] == 75


def test_hotels_and_lightning():
    res = kernel.check_hotel_allocation({"H-A": 30, "H-B": 10}, {"H-A": 28, "H-B": 25})
    assert [r.status for r in res] == ["FAIL", "PASS"]
    assert not kernel.ramp_status(2.5, None)["ramp_open"]
    assert kernel.ramp_status(4.0, None)["fueling"] is False
    assert not kernel.ramp_status(12, 5)["ramp_open"]          # all-clear clock still running
    assert kernel.ramp_status(12, 20)["ramp_open"]


def test_pcs_blocks_any_fail():
    good = [kernel.RuleResult("R1", "C", "PASS", "", data={"flight_id": "F1"})]
    warn = good + [kernel.RuleResult("R3", "C", "WARN", "", data={"flight_id": "F2"})]
    bad = warn + [kernel.RuleResult("R6", "C", "FAIL", "", data={"flight_id": "F3"})]
    assert engine.plan_compliance_score(good) == {**engine.plan_compliance_score(good), "score": 100.0, "status": "OK"}
    assert engine.plan_compliance_score(warn)["score"] == pytest.approx((100 + 94) / 2)
    out = engine.plan_compliance_score(bad)
    assert out["status"] == "BLOCKED" and out["fails"] == 1


def test_flight_scores_full_day(built):
    out = scorecard.run()
    s = out["scores"]
    assert len(s) == 67
    assert s.FPS.between(0, 100).all() and s.FRS.between(0, 100).all()
    assert sum(out["quadrants"].values()) == 67
    f06 = s.set_index("flight_id").loc["F06"]
    assert f06.rule_um == "FAIL"                       # UMs on the Cancun flight
    assert f06.c_handling_complexity == 1.0
    assert out["baseline"]["status"] == "BLOCKED"      # operating the original plan under the storm is not compliant
    # the early bank (before the storm window) carries less storm risk than the window
    early = s[s.window == "outside"].c_storm_exposure.mean()
    inwin = s[s.window == "in_window"].c_storm_exposure.mean()
    assert inwin > early
