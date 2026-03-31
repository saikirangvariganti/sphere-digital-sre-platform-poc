"""Unit tests for the SLO Validator."""
import sys
import os
import pytest
import tempfile
import yaml

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "scripts"))

from slo_validator import validate_slo_definitions, validate_recording_rules


def write_yaml(data):
    """Write data to a temp YAML file and return path."""
    f = tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False)
    yaml.dump(data, f)
    f.close()
    return f.name


class TestValidateSLODefinitions:
    """Tests for SLO definition validation."""

    def test_valid_definitions(self):
        """Valid SLO definitions should pass validation."""
        data = {
            "services": {
                "api-gateway": {
                    "tier": "critical",
                    "slis": {
                        "availability": {"query": "sum(rate(...))"}
                    },
                    "slos": {
                        "availability": {"target": 99.95, "window": "30d"}
                    },
                }
            }
        }
        path = write_yaml(data)
        valid, errors = validate_slo_definitions(path)
        os.unlink(path)
        assert valid is True
        assert len(errors) == 0

    def test_missing_services_key(self):
        """Missing 'services' should fail."""
        path = write_yaml({"foo": "bar"})
        valid, errors = validate_slo_definitions(path)
        os.unlink(path)
        assert valid is False

    def test_missing_slis(self):
        """Missing 'slis' should produce error."""
        data = {
            "services": {
                "svc": {
                    "tier": "standard",
                    "slos": {"availability": {"target": 99.9, "window": "30d"}},
                }
            }
        }
        path = write_yaml(data)
        valid, errors = validate_slo_definitions(path)
        os.unlink(path)
        assert valid is False
        assert any("slis" in e for e in errors)

    def test_invalid_tier(self):
        """Invalid tier value should produce error."""
        data = {
            "services": {
                "svc": {
                    "tier": "mega-critical",
                    "slis": {"a": {"query": "q"}},
                    "slos": {"a": {"target": 99.9, "window": "30d"}},
                }
            }
        }
        path = write_yaml(data)
        valid, errors = validate_slo_definitions(path)
        os.unlink(path)
        assert valid is False
        assert any("tier" in e.lower() for e in errors)

    def test_slo_target_out_of_range(self):
        """SLO target above 99.999 should fail."""
        data = {
            "services": {
                "svc": {
                    "tier": "critical",
                    "slis": {"a": {"query": "q"}},
                    "slos": {"a": {"target": 100.0, "window": "30d"}},
                }
            }
        }
        path = write_yaml(data)
        valid, errors = validate_slo_definitions(path)
        os.unlink(path)
        assert valid is False

    def test_file_not_found(self):
        """Non-existent file should return error."""
        valid, errors = validate_slo_definitions("/nonexistent/file.yaml")
        assert valid is False


class TestValidateRecordingRules:
    """Tests for Prometheus recording rules validation."""

    def test_valid_rules(self):
        """Valid recording rules should pass."""
        data = {
            "groups": [
                {
                    "name": "slo_rules",
                    "rules": [
                        {"record": "sli:api:availability:rate5m", "expr": "sum(rate(...))"}
                    ],
                }
            ]
        }
        path = write_yaml(data)
        valid, errors = validate_recording_rules(path)
        os.unlink(path)
        assert valid is True

    def test_missing_groups(self):
        """Missing 'groups' key should fail."""
        path = write_yaml({"rules": []})
        valid, errors = validate_recording_rules(path)
        os.unlink(path)
        assert valid is False

    def test_missing_expr(self):
        """Rule without 'expr' should fail."""
        data = {
            "groups": [
                {
                    "name": "test",
                    "rules": [{"record": "test:metric:rate5m"}],
                }
            ]
        }
        path = write_yaml(data)
        valid, errors = validate_recording_rules(path)
        os.unlink(path)
        assert valid is False
        assert any("expr" in e for e in errors)
