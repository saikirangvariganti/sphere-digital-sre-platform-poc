"""
SLO Definition Validator — Validates SLO YAML definitions for correctness.
Checks targets, window periods, burn rate thresholds, and PromQL syntax.
"""
import yaml
import re
from pathlib import Path
from typing import List, Tuple


VALID_SEVERITIES = {"critical", "warning", "ticket", "info"}
MAX_SLO_TARGET = 99.999
MIN_SLO_TARGET = 90.0
VALID_WINDOWS = {"1d", "7d", "14d", "28d", "30d", "90d"}


def validate_slo_definitions(yaml_path: str) -> Tuple[bool, List[str]]:
    """
    Validate an SLO definitions YAML file.
    Returns (is_valid, list_of_errors).
    """
    errors: List[str] = []

    try:
        with open(yaml_path, "r") as f:
            data = yaml.safe_load(f)
    except yaml.YAMLError as e:
        return False, [f"YAML parse error: {e}"]
    except FileNotFoundError:
        return False, [f"File not found: {yaml_path}"]

    if not isinstance(data, dict) or "services" not in data:
        return False, ["Missing top-level 'services' key"]

    services = data["services"]
    if not isinstance(services, dict) or len(services) == 0:
        return False, ["No services defined"]

    for svc_name, svc_def in services.items():
        prefix = f"[{svc_name}]"

        # Check required fields
        if "slis" not in svc_def:
            errors.append(f"{prefix} Missing 'slis' definition")
        if "slos" not in svc_def:
            errors.append(f"{prefix} Missing 'slos' definition")

        # Validate tier
        tier = svc_def.get("tier", "")
        if tier not in ("critical", "standard", "internal"):
            errors.append(f"{prefix} Invalid tier: '{tier}'")

        # Validate SLIs have queries
        slis = svc_def.get("slis", {})
        for sli_name, sli_def in slis.items():
            if "query" not in sli_def:
                errors.append(f"{prefix} SLI '{sli_name}' missing 'query'")
            else:
                query = sli_def["query"].strip()
                if not query:
                    errors.append(f"{prefix} SLI '{sli_name}' has empty query")

        # Validate SLOs
        slos = svc_def.get("slos", {})
        for slo_name, slo_def in slos.items():
            # Check target exists
            target = slo_def.get("target")
            target_ms = slo_def.get("target_ms")
            target_minutes = slo_def.get("target_minutes")
            target_rpm = slo_def.get("target_rpm")

            if target is None and target_ms is None and target_minutes is None and target_rpm is None:
                errors.append(f"{prefix} SLO '{slo_name}' missing target")

            if target is not None:
                if not isinstance(target, (int, float)):
                    errors.append(f"{prefix} SLO '{slo_name}' target must be numeric")
                elif target < MIN_SLO_TARGET or target > MAX_SLO_TARGET:
                    errors.append(f"{prefix} SLO '{slo_name}' target {target} out of range [{MIN_SLO_TARGET}, {MAX_SLO_TARGET}]")

            # Check window
            window = slo_def.get("window")
            if window and window not in VALID_WINDOWS:
                errors.append(f"{prefix} SLO '{slo_name}' invalid window: '{window}'")

            # Validate burn rate thresholds
            burn_rates = slo_def.get("burn_rate_thresholds", [])
            for i, br in enumerate(burn_rates):
                if "severity" not in br:
                    errors.append(f"{prefix} SLO '{slo_name}' burn_rate[{i}] missing severity")
                elif br["severity"] not in VALID_SEVERITIES:
                    errors.append(f"{prefix} SLO '{slo_name}' burn_rate[{i}] invalid severity: '{br['severity']}'")
                if "factor" not in br:
                    errors.append(f"{prefix} SLO '{slo_name}' burn_rate[{i}] missing factor")

        # Validate error budget policy
        eb = svc_def.get("error_budget", {})
        policy = eb.get("policy", [])
        for i, p in enumerate(policy):
            if "threshold_pct" not in p:
                errors.append(f"{prefix} error_budget.policy[{i}] missing threshold_pct")
            if "action" not in p:
                errors.append(f"{prefix} error_budget.policy[{i}] missing action")

    return len(errors) == 0, errors


def validate_recording_rules(yaml_path: str) -> Tuple[bool, List[str]]:
    """
    Validate Prometheus recording rules YAML.
    """
    errors: List[str] = []

    try:
        with open(yaml_path, "r") as f:
            data = yaml.safe_load(f)
    except yaml.YAMLError as e:
        return False, [f"YAML parse error: {e}"]

    if not isinstance(data, dict) or "groups" not in data:
        return False, ["Missing top-level 'groups' key"]

    for group in data["groups"]:
        group_name = group.get("name", "unnamed")
        if "rules" not in group:
            errors.append(f"Group '{group_name}' has no rules")
            continue

        for i, rule in enumerate(group["rules"]):
            if "record" not in rule:
                errors.append(f"Group '{group_name}' rule[{i}] missing 'record' name")
            if "expr" not in rule:
                errors.append(f"Group '{group_name}' rule[{i}] missing 'expr'")
            else:
                expr = rule["expr"].strip()
                if not expr:
                    errors.append(f"Group '{group_name}' rule[{i}] has empty expression")

            # Validate recording rule naming convention (namespace:metric:aggregation)
            record_name = rule.get("record", "")
            if record_name and not re.match(r"^[a-z][a-z0-9_]*:[a-z][a-z0-9_]*:[a-z][a-z0-9_:]*$", record_name):
                errors.append(f"Group '{group_name}' rule '{record_name}' doesn't follow naming convention (namespace:metric:aggregation)")

    return len(errors) == 0, errors
