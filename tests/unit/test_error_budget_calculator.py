"""Unit tests for the Error Budget Calculator."""
import sys
import os
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "scripts"))

from error_budget_calculator import (
    SLOConfig,
    calculate_burn_rate,
    time_to_exhaustion_hours,
    evaluate_error_budget_policy,
    generate_report,
)


class TestSLOConfig:
    """Tests for SLOConfig dataclass properties."""

    def test_error_budget_ratio_99_95(self):
        """99.95% SLO should allow 0.05% failures."""
        config = SLOConfig("svc", 99.95, 30, 1_000_000, 0)
        assert abs(config.error_budget_ratio - 0.0005) < 1e-10

    def test_error_budget_ratio_99_99(self):
        """99.99% SLO should allow 0.01% failures."""
        config = SLOConfig("svc", 99.99, 30, 1_000_000, 0)
        assert abs(config.error_budget_ratio - 0.0001) < 1e-10

    def test_allowed_failures_calculation(self):
        """10M requests at 99.95% should allow 5000 failures."""
        config = SLOConfig("svc", 99.95, 30, 10_000_000, 0)
        assert config.allowed_failures == 5000

    def test_current_error_ratio(self):
        """2500 failures out of 10M should be 0.025%."""
        config = SLOConfig("svc", 99.95, 30, 10_000_000, 2500)
        assert abs(config.current_error_ratio - 0.00025) < 1e-10

    def test_current_error_ratio_zero_requests(self):
        """Zero total requests should return 0 error ratio."""
        config = SLOConfig("svc", 99.95, 30, 0, 0)
        assert config.current_error_ratio == 0.0

    def test_budget_consumed_50_pct(self):
        """Half the allowed failures should show 50% consumed."""
        config = SLOConfig("svc", 99.95, 30, 10_000_000, 2500)
        assert abs(config.budget_consumed_pct - 50.0) < 0.1

    def test_budget_remaining_50_pct(self):
        """Half consumed should mean 50% remaining."""
        config = SLOConfig("svc", 99.95, 30, 10_000_000, 2500)
        assert abs(config.budget_remaining_pct - 50.0) < 0.1

    def test_budget_over_consumed(self):
        """More failures than allowed should cap at 0% remaining."""
        config = SLOConfig("svc", 99.95, 30, 10_000_000, 10000)
        assert config.budget_remaining_pct == 0.0

    def test_remaining_failures(self):
        """Should correctly compute remaining failure allowance."""
        config = SLOConfig("svc", 99.95, 30, 10_000_000, 2000)
        assert config.remaining_failures == 3000

    def test_remaining_failures_over_budget(self):
        """Over-budget should return 0 remaining failures."""
        config = SLOConfig("svc", 99.95, 30, 10_000_000, 10000)
        assert config.remaining_failures == 0

    def test_current_availability(self):
        """Should calculate current availability correctly."""
        config = SLOConfig("svc", 99.95, 30, 10_000_000, 2500)
        assert abs(config.current_availability - 99.975) < 0.001

    def test_slo_met_true(self):
        """SLO should be met when availability exceeds target."""
        config = SLOConfig("svc", 99.95, 30, 10_000_000, 2500)
        assert config.slo_met is True

    def test_slo_met_false(self):
        """SLO should not be met when availability is below target."""
        config = SLOConfig("svc", 99.95, 30, 10_000_000, 8000)
        assert config.slo_met is False


class TestBurnRate:
    """Tests for burn rate calculation."""

    def test_burn_rate_normal(self):
        """Burn rate 1.0 means consuming at exactly sustainable rate."""
        rate = calculate_burn_rate(0.0005, 0.0005)
        assert abs(rate - 1.0) < 1e-10

    def test_burn_rate_double(self):
        """Double the error rate should give 2x burn rate."""
        rate = calculate_burn_rate(0.001, 0.0005)
        assert abs(rate - 2.0) < 1e-10

    def test_burn_rate_critical(self):
        """14.4x error rate should give 14.4 burn rate."""
        rate = calculate_burn_rate(0.0005 * 14.4, 0.0005)
        assert abs(rate - 14.4) < 1e-5

    def test_burn_rate_zero_errors(self):
        """Zero error rate should give 0 burn rate."""
        rate = calculate_burn_rate(0, 0.0005)
        assert rate == 0.0

    def test_burn_rate_zero_budget(self):
        """Zero budget with errors should give infinity."""
        rate = calculate_burn_rate(0.001, 0)
        assert rate == float("inf")

    def test_burn_rate_zero_budget_zero_errors(self):
        """Zero budget zero errors should give 0."""
        rate = calculate_burn_rate(0, 0)
        assert rate == 0.0


class TestTimeToExhaustion:
    """Tests for time-to-exhaustion calculation."""

    def test_exhaustion_1x_full_budget(self):
        """At 1x burn, full budget (100%) should last 720 hours (30 days)."""
        hours = time_to_exhaustion_hours(1.0, 100.0, 720.0)
        assert abs(hours - 720.0) < 0.1

    def test_exhaustion_14_4x(self):
        """At 14.4x burn, full budget should last 50 hours."""
        hours = time_to_exhaustion_hours(14.4, 100.0, 720.0)
        assert abs(hours - 50.0) < 0.1

    def test_exhaustion_zero_burn(self):
        """Zero burn rate should return None (never exhausts)."""
        result = time_to_exhaustion_hours(0, 100.0)
        assert result is None

    def test_exhaustion_partial_budget(self):
        """50% budget at 1x should last 360 hours."""
        hours = time_to_exhaustion_hours(1.0, 50.0, 720.0)
        assert abs(hours - 360.0) < 0.1


class TestErrorBudgetPolicy:
    """Tests for error budget policy evaluation."""

    def test_policy_normal(self):
        """Above 50% should be normal operations."""
        policy = evaluate_error_budget_policy(75.0)
        assert policy["action"] == "NORMAL_OPERATIONS"

    def test_policy_freeze_non_critical(self):
        """Between 25-50% should freeze non-critical."""
        policy = evaluate_error_budget_policy(40.0)
        assert policy["action"] == "FREEZE_NON_CRITICAL"

    def test_policy_reliability_focus(self):
        """Between 0-25% should be reliability focus."""
        policy = evaluate_error_budget_policy(15.0)
        assert policy["action"] == "RELIABILITY_FOCUS"

    def test_policy_deployment_freeze(self):
        """0% or below should be deployment freeze."""
        policy = evaluate_error_budget_policy(0.0)
        assert policy["action"] == "DEPLOYMENT_FREEZE"

    def test_policy_negative_budget(self):
        """Negative budget should still be deployment freeze."""
        policy = evaluate_error_budget_policy(-10.0)
        assert policy["action"] == "DEPLOYMENT_FREEZE"


class TestGenerateReport:
    """Tests for full report generation."""

    def test_report_contains_all_fields(self):
        """Report should contain all expected top-level keys."""
        config = SLOConfig("api-gateway", 99.95, 30, 10_000_000, 2500)
        report = generate_report(config)
        assert "service" in report
        assert "slo_target" in report
        assert "current_availability" in report
        assert "slo_met" in report
        assert "error_budget" in report
        assert "burn_rate" in report
        assert "policy" in report

    def test_report_budget_fields(self):
        """Error budget section should have all sub-fields."""
        config = SLOConfig("api-gateway", 99.95, 30, 10_000_000, 2500)
        report = generate_report(config)
        eb = report["error_budget"]
        assert "total_allowed_failures" in eb
        assert "current_failures" in eb
        assert "remaining_failures" in eb
        assert "consumed_pct" in eb
        assert "remaining_pct" in eb
