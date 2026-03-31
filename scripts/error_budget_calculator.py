"""
Error Budget Calculator — Computes remaining error budget and burn rates
for SLO-driven reliability decisions.
"""
import json
from dataclasses import dataclass
from typing import Optional


@dataclass
class SLOConfig:
    """Service Level Objective configuration."""
    service_name: str
    slo_target: float       # e.g., 99.95 (percentage)
    window_days: int        # e.g., 30
    total_requests: int     # Total requests in window
    failed_requests: int    # Failed requests in window

    @property
    def error_budget_ratio(self) -> float:
        """Maximum allowed failure ratio."""
        return 1.0 - (self.slo_target / 100.0)

    @property
    def allowed_failures(self) -> int:
        """Maximum number of allowed failures in the window."""
        return round(self.total_requests * self.error_budget_ratio)

    @property
    def current_error_ratio(self) -> float:
        """Current failure ratio."""
        if self.total_requests == 0:
            return 0.0
        return self.failed_requests / self.total_requests

    @property
    def budget_consumed_pct(self) -> float:
        """Percentage of error budget consumed."""
        if self.allowed_failures == 0:
            return 100.0
        return min(100.0, (self.failed_requests / self.allowed_failures) * 100.0)

    @property
    def budget_remaining_pct(self) -> float:
        """Percentage of error budget remaining."""
        return max(0.0, 100.0 - self.budget_consumed_pct)

    @property
    def remaining_failures(self) -> int:
        """Number of failures still allowed."""
        return max(0, self.allowed_failures - self.failed_requests)

    @property
    def current_availability(self) -> float:
        """Current availability percentage."""
        if self.total_requests == 0:
            return 100.0
        return ((self.total_requests - self.failed_requests) / self.total_requests) * 100.0

    @property
    def slo_met(self) -> bool:
        """Whether the SLO is currently being met."""
        return self.current_availability >= self.slo_target


def calculate_burn_rate(
    error_rate_current: float,
    error_budget_ratio: float,
) -> float:
    """
    Calculate burn rate: how fast error budget is being consumed.
    burn_rate = 1.0 means consuming at exactly the sustainable rate.
    burn_rate > 1.0 means consuming faster than sustainable.
    """
    if error_budget_ratio == 0:
        return float("inf") if error_rate_current > 0 else 0.0
    return error_rate_current / error_budget_ratio


def time_to_exhaustion_hours(
    burn_rate: float,
    budget_remaining_pct: float,
    window_hours: float = 720.0,
) -> Optional[float]:
    """
    Estimate hours until error budget is exhausted at current burn rate.
    Returns None if burn rate <= 0 (budget not being consumed).
    """
    if burn_rate <= 0:
        return None
    return (budget_remaining_pct / 100.0) * window_hours / burn_rate


def evaluate_error_budget_policy(budget_remaining_pct: float) -> dict:
    """
    Evaluate which error budget policy action should be taken.
    Based on Google SRE Workbook error budget policy recommendations.
    """
    if budget_remaining_pct <= 0:
        return {
            "action": "DEPLOYMENT_FREEZE",
            "description": "Error budget exhausted. Full deployment freeze until budget replenishes.",
            "severity": "critical",
        }
    elif budget_remaining_pct <= 25:
        return {
            "action": "RELIABILITY_FOCUS",
            "description": "Error budget critically low. All engineering focus on reliability.",
            "severity": "high",
        }
    elif budget_remaining_pct <= 50:
        return {
            "action": "FREEZE_NON_CRITICAL",
            "description": "Error budget below 50%. Freeze non-critical deployments.",
            "severity": "medium",
        }
    else:
        return {
            "action": "NORMAL_OPERATIONS",
            "description": "Error budget healthy. Normal deployment cadence.",
            "severity": "low",
        }


def generate_report(config: SLOConfig) -> dict:
    """Generate a full error budget report for a service."""
    burn_rate = calculate_burn_rate(config.current_error_ratio, config.error_budget_ratio)
    exhaustion = time_to_exhaustion_hours(burn_rate, config.budget_remaining_pct)
    policy = evaluate_error_budget_policy(config.budget_remaining_pct)

    return {
        "service": config.service_name,
        "slo_target": f"{config.slo_target}%",
        "current_availability": f"{config.current_availability:.4f}%",
        "slo_met": config.slo_met,
        "error_budget": {
            "total_allowed_failures": config.allowed_failures,
            "current_failures": config.failed_requests,
            "remaining_failures": config.remaining_failures,
            "consumed_pct": f"{config.budget_consumed_pct:.2f}%",
            "remaining_pct": f"{config.budget_remaining_pct:.2f}%",
        },
        "burn_rate": {
            "current": round(burn_rate, 2),
            "hours_to_exhaustion": round(exhaustion, 1) if exhaustion else None,
        },
        "policy": policy,
    }


if __name__ == "__main__":
    # Example: API Gateway SLO report
    config = SLOConfig(
        service_name="api-gateway",
        slo_target=99.95,
        window_days=30,
        total_requests=10_000_000,
        failed_requests=2_500,
    )
    report = generate_report(config)
    print(json.dumps(report, indent=2))
