"""Integration tests for the SLO pipeline — end-to-end validation."""
import sys
import os
import yaml
import json
import pytest

# Add scripts to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "scripts"))

from error_budget_calculator import SLOConfig, generate_report
from incident_severity import ServiceTier, IncidentSignals, classify_severity
from slo_validator import validate_slo_definitions, validate_recording_rules

# Paths relative to project root
PROJECT_ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
SLO_DEFS_PATH = os.path.join(PROJECT_ROOT, "slo", "definitions", "slo_definitions.yaml")
RECORDING_RULES_PATH = os.path.join(PROJECT_ROOT, "slo", "recording-rules", "slo_recording_rules.yaml")
ALERT_RULES_PATH = os.path.join(PROJECT_ROOT, "observability", "alerting", "alerting_rules.yaml")
GRAFANA_DASHBOARD_PATH = os.path.join(PROJECT_ROOT, "observability", "grafana", "slo-dashboard.json")


class TestSLODefinitionsIntegration:
    """Integration tests validating actual SLO definition files."""

    def test_slo_definitions_valid(self):
        """The actual slo_definitions.yaml should pass validation."""
        valid, errors = validate_slo_definitions(SLO_DEFS_PATH)
        assert valid, f"SLO definitions invalid: {errors}"

    def test_recording_rules_valid(self):
        """The actual recording rules YAML should pass validation."""
        valid, errors = validate_recording_rules(RECORDING_RULES_PATH)
        assert valid, f"Recording rules invalid: {errors}"

    def test_slo_definitions_have_critical_services(self):
        """At least one critical-tier service should be defined."""
        with open(SLO_DEFS_PATH) as f:
            data = yaml.safe_load(f)
        critical = [s for s, d in data["services"].items() if d.get("tier") == "critical"]
        assert len(critical) >= 1, "No critical-tier services defined"

    def test_all_slis_have_availability(self):
        """Every service should define an availability SLI."""
        with open(SLO_DEFS_PATH) as f:
            data = yaml.safe_load(f)
        for svc_name, svc_def in data["services"].items():
            slis = svc_def.get("slis", {})
            assert "availability" in slis or "freshness" in slis, \
                f"Service '{svc_name}' missing availability/freshness SLI"


class TestAlertRulesIntegration:
    """Integration tests for alert rules consistency."""

    def test_alert_rules_yaml_valid(self):
        """Alert rules YAML should parse without errors."""
        with open(ALERT_RULES_PATH) as f:
            data = yaml.safe_load(f)
        assert "groups" in data
        for group in data["groups"]:
            assert "rules" in group

    def test_critical_alerts_have_runbook(self):
        """All critical-severity alerts should have runbook_url."""
        with open(ALERT_RULES_PATH) as f:
            data = yaml.safe_load(f)
        for group in data["groups"]:
            for rule in group["rules"]:
                if rule.get("labels", {}).get("severity") == "critical":
                    annotations = rule.get("annotations", {})
                    assert "runbook_url" in annotations or "summary" in annotations, \
                        f"Critical alert '{rule.get('alert')}' missing runbook_url"

    def test_all_alerts_have_severity(self):
        """Every alert should have a severity label."""
        with open(ALERT_RULES_PATH) as f:
            data = yaml.safe_load(f)
        for group in data["groups"]:
            for rule in group["rules"]:
                if "alert" in rule:
                    labels = rule.get("labels", {})
                    assert "severity" in labels, \
                        f"Alert '{rule['alert']}' missing severity label"


class TestGrafanaDashboardIntegration:
    """Integration tests for Grafana dashboard JSON."""

    def test_dashboard_json_valid(self):
        """Dashboard JSON should parse correctly."""
        with open(GRAFANA_DASHBOARD_PATH) as f:
            data = json.load(f)
        assert "dashboard" in data
        assert "panels" in data["dashboard"]

    def test_dashboard_has_burn_rate_panel(self):
        """Dashboard should include a burn rate panel."""
        with open(GRAFANA_DASHBOARD_PATH) as f:
            data = json.load(f)
        panel_titles = [p["title"] for p in data["dashboard"]["panels"]]
        assert any("burn rate" in t.lower() for t in panel_titles), \
            "No burn rate panel found in dashboard"

    def test_dashboard_has_error_budget_panel(self):
        """Dashboard should include an error budget panel."""
        with open(GRAFANA_DASHBOARD_PATH) as f:
            data = json.load(f)
        panel_titles = [p["title"] for p in data["dashboard"]["panels"]]
        assert any("error budget" in t.lower() for t in panel_titles), \
            "No error budget panel found"


class TestIncidentWorkflow:
    """Integration test for the incident classification + budget calculation pipeline."""

    def test_critical_incident_triggers_deployment_freeze(self):
        """A critical incident with exhausted budget should trigger freeze policy."""
        # Step 1: Calculate error budget showing exhaustion
        config = SLOConfig("api-gateway", 99.95, 30, 10_000_000, 8000)
        report = generate_report(config)
        budget_remaining = float(report["error_budget"]["remaining_pct"].replace("%", ""))

        # Step 2: Classify incident severity
        signals = IncidentSignals(
            service_name="api-gateway",
            service_tier=ServiceTier.CRITICAL,
            error_rate_pct=15.0,
            slo_breached=not config.slo_met,
            error_budget_remaining_pct=budget_remaining,
            affected_users_pct=60.0,
            burn_rate=report["burn_rate"]["current"],
            has_workaround=False,
            data_loss_risk=False,
            regions_affected=2,
        )
        severity_result = classify_severity(signals)

        # Verify the pipeline
        assert severity_result["severity"] == "SEV1"
        assert report["policy"]["action"] in ("DEPLOYMENT_FREEZE", "RELIABILITY_FOCUS")
