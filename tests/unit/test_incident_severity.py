"""Unit tests for the Incident Severity Classifier."""
import sys
import os
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "scripts"))

from incident_severity import (
    Severity,
    ServiceTier,
    IncidentSignals,
    classify_severity,
)


def make_signals(**kwargs):
    """Helper to create IncidentSignals with defaults."""
    defaults = {
        "service_name": "test-service",
        "service_tier": ServiceTier.STANDARD,
        "error_rate_pct": 0.1,
        "slo_breached": False,
        "error_budget_remaining_pct": 80.0,
        "affected_users_pct": 0.0,
        "burn_rate": 0.5,
        "has_workaround": True,
        "data_loss_risk": False,
        "regions_affected": 1,
    }
    defaults.update(kwargs)
    return IncidentSignals(**defaults)


class TestSeverityClassification:
    """Tests for severity classification logic."""

    def test_low_impact_is_sev4(self):
        """Minimal signals should result in SEV4."""
        signals = make_signals()
        result = classify_severity(signals)
        assert result["severity"] == "SEV4"

    def test_critical_service_high_errors_is_sev1(self):
        """Critical service with high error rate and SLO breach should be SEV1."""
        signals = make_signals(
            service_tier=ServiceTier.CRITICAL,
            error_rate_pct=15.0,
            slo_breached=True,
            affected_users_pct=60.0,
            burn_rate=20.0,
        )
        result = classify_severity(signals)
        assert result["severity"] == "SEV1"

    def test_data_loss_risk_elevates_severity(self):
        """Data loss risk should significantly elevate severity."""
        signals = make_signals(
            data_loss_risk=True,
            service_tier=ServiceTier.CRITICAL,
        )
        result = classify_severity(signals)
        assert result["severity"] in ("SEV1", "SEV2")

    def test_multi_region_impact(self):
        """Multi-region impact should increase severity score."""
        single = make_signals(regions_affected=1)
        multi = make_signals(regions_affected=3)
        result_single = classify_severity(single)
        result_multi = classify_severity(multi)
        assert result_multi["score"] > result_single["score"]

    def test_slo_breach_increases_score(self):
        """SLO breach should add to severity score."""
        no_breach = make_signals(slo_breached=False)
        breach = make_signals(slo_breached=True)
        assert classify_severity(breach)["score"] > classify_severity(no_breach)["score"]

    def test_exhausted_budget_increases_score(self):
        """Exhausted error budget should increase severity."""
        healthy = make_signals(error_budget_remaining_pct=80.0)
        exhausted = make_signals(error_budget_remaining_pct=0.0)
        assert classify_severity(exhausted)["score"] > classify_severity(healthy)["score"]

    def test_no_workaround_increases_score(self):
        """No workaround available should increase severity."""
        with_wa = make_signals(has_workaround=True)
        without_wa = make_signals(has_workaround=False)
        assert classify_severity(without_wa)["score"] > classify_severity(with_wa)["score"]

    def test_high_burn_rate_critical_threshold(self):
        """Burn rate above 14.4 should trigger critical threshold."""
        signals = make_signals(burn_rate=15.0)
        result = classify_severity(signals)
        assert any("critical threshold" in r for r in result["reasons"])

    def test_response_actions_sev1(self):
        """SEV1 should have 5-minute response time."""
        signals = make_signals(
            service_tier=ServiceTier.CRITICAL,
            error_rate_pct=20.0,
            slo_breached=True,
            affected_users_pct=80.0,
            data_loss_risk=True,
        )
        result = classify_severity(signals)
        assert result["severity"] == "SEV1"
        assert result["response"]["response_time"] == "5 minutes"

    def test_response_actions_contain_required_fields(self):
        """All severity levels should have response actions with required fields."""
        signals = make_signals()
        result = classify_severity(signals)
        response = result["response"]
        assert "response_time" in response
        assert "notification" in response
        assert "update_cadence" in response
        assert "post_mortem" in response

    def test_reasons_populated(self):
        """Result should contain reasons for the classification."""
        signals = make_signals(
            service_tier=ServiceTier.CRITICAL,
            slo_breached=True,
        )
        result = classify_severity(signals)
        assert len(result["reasons"]) > 0
