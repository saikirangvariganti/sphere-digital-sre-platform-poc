"""
Incident Severity Classifier — Determines incident severity based on
impact metrics, SLO breach status, and affected service tier.
"""
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional


class Severity(Enum):
    SEV1 = "SEV1"  # Critical — immediate war room
    SEV2 = "SEV2"  # High — page on-call, investigate
    SEV3 = "SEV3"  # Medium — next business day
    SEV4 = "SEV4"  # Low — ticket-based


class ServiceTier(Enum):
    CRITICAL = "critical"    # Revenue-impacting, customer-facing
    STANDARD = "standard"    # Important but not revenue-critical
    INTERNAL = "internal"    # Internal tooling


@dataclass
class IncidentSignals:
    """Signals used to classify incident severity."""
    service_name: str
    service_tier: ServiceTier
    error_rate_pct: float               # Current error rate %
    slo_breached: bool                  # Is the SLO currently breached?
    error_budget_remaining_pct: float   # % of error budget left
    affected_users_pct: float           # % of users affected
    burn_rate: float                    # Current burn rate multiplier
    has_workaround: bool                # Is there a user workaround?
    data_loss_risk: bool                # Risk of data loss?
    regions_affected: int               # Number of regions impacted


def classify_severity(signals: IncidentSignals) -> dict:
    """
    Classify incident severity based on multiple signals.
    Returns severity level and reasoning.
    """
    reasons: List[str] = []
    score = 0

    # Service tier weight
    if signals.service_tier == ServiceTier.CRITICAL:
        score += 3
        reasons.append(f"Critical-tier service: {signals.service_name}")
    elif signals.service_tier == ServiceTier.STANDARD:
        score += 1

    # Error rate impact
    if signals.error_rate_pct > 10:
        score += 4
        reasons.append(f"Error rate {signals.error_rate_pct}% > 10% threshold")
    elif signals.error_rate_pct > 1:
        score += 2
        reasons.append(f"Error rate {signals.error_rate_pct}% elevated")

    # SLO breach
    if signals.slo_breached:
        score += 3
        reasons.append("SLO is currently breached")

    # Error budget
    if signals.error_budget_remaining_pct <= 0:
        score += 3
        reasons.append("Error budget exhausted")
    elif signals.error_budget_remaining_pct <= 25:
        score += 2
        reasons.append(f"Error budget critically low: {signals.error_budget_remaining_pct}%")

    # User impact
    if signals.affected_users_pct > 50:
        score += 4
        reasons.append(f"{signals.affected_users_pct}% users affected")
    elif signals.affected_users_pct > 10:
        score += 2

    # Burn rate
    if signals.burn_rate > 14.4:
        score += 3
        reasons.append(f"Burn rate {signals.burn_rate}x — critical threshold")
    elif signals.burn_rate > 6.0:
        score += 1

    # Multi-region
    if signals.regions_affected > 1:
        score += 2
        reasons.append(f"Multi-region impact: {signals.regions_affected} regions")

    # Data loss risk
    if signals.data_loss_risk:
        score += 4
        reasons.append("Risk of data loss detected")

    # Workaround availability
    if not signals.has_workaround:
        score += 1
        reasons.append("No user workaround available")

    # Map score to severity
    if score >= 10:
        severity = Severity.SEV1
    elif score >= 6:
        severity = Severity.SEV2
    elif score >= 3:
        severity = Severity.SEV3
    else:
        severity = Severity.SEV4

    return {
        "severity": severity.value,
        "score": score,
        "reasons": reasons,
        "response": _get_response_actions(severity),
    }


def _get_response_actions(severity: Severity) -> dict:
    """Get expected response actions for a severity level."""
    actions = {
        Severity.SEV1: {
            "response_time": "5 minutes",
            "notification": "Page on-call + engineering lead + war room",
            "update_cadence": "Every 15 minutes",
            "post_mortem": "Required within 48 hours",
        },
        Severity.SEV2: {
            "response_time": "15 minutes",
            "notification": "Page on-call engineer",
            "update_cadence": "Every 30 minutes",
            "post_mortem": "Required within 5 business days",
        },
        Severity.SEV3: {
            "response_time": "Next business day",
            "notification": "Slack alert to team channel",
            "update_cadence": "Daily",
            "post_mortem": "Optional — team discretion",
        },
        Severity.SEV4: {
            "response_time": "Within sprint",
            "notification": "Ticket created",
            "update_cadence": "On resolution",
            "post_mortem": "Not required",
        },
    }
    return actions[severity]
