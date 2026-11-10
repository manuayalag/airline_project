"""Safety audit guarantees (Week 10): every check of plan §4.6 must pass."""

import pytest

from stormdesk.safety import audit


@pytest.fixture(scope="module")
def checks(built):
    return audit.run()


def test_all_safety_checks_pass(checks):
    failed = [f"{c.layer}: {c.evidence}" for c in checks if c.result != "PASS"]
    assert not failed, failed


def test_audit_covers_every_layer(checks):
    layers = {c.layer for c in checks}
    for must in ("Rules kernel in code", "Tiers and Approval Gate", "Tool allowlist per agent", "Passenger text is data",
                 "Degraded mode", "Spending guard", "Audit and override statistics"):
        assert must in layers
