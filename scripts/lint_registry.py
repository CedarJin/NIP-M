"""Registry lint — ensure registry/ is the single source of truth.

Usage:
    python scripts/lint_registry.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
REGISTRY_DIR = REPO_ROOT / "src" / "nip_m" / "registry"
TOOLS_DIR = REPO_ROOT / "src" / "nip_m" / "tools"


def load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def lint() -> list[str]:
    issues: list[str] = []

    tools_data = load_yaml(REGISTRY_DIR / "tools.yaml").get("registry", {})
    schemas_data = load_yaml(REGISTRY_DIR / "schemas.yaml").get("registry", {})
    errors_data = load_yaml(REGISTRY_DIR / "error_codes.yaml").get("registry", {})
    rules_data = load_yaml(REGISTRY_DIR / "rule_sets.yaml").get("registry", {})

    registered_schemas = {s["name"] for s in schemas_data.get("schemas", [])}
    registered_errors = {e["code"] for e in errors_data.get("error_codes", [])}
    registered_rules = {r["id"] for r in rules_data.get("entries", [])}

    # 1. Tool directory existence and files.
    for tool in tools_data.get("tools", []):
        name = tool["name"]
        tool_dir = TOOLS_DIR / name
        if not tool_dir.is_dir():
            issues.append(f"Tool directory missing: {tool_dir}")
            continue
        if not (tool_dir / "contract.py").is_file():
            issues.append(f"Missing contract.py for {name}")
        if not (tool_dir / "baseline.py").is_file():
            issues.append(f"Missing baseline.py for {name}")

        # Schema references.
        in_schema = tool.get("input_schema")
        out_schema = tool.get("output_schema")
        if in_schema and in_schema not in registered_schemas:
            issues.append(f"Tool {name} references unknown input_schema: {in_schema}")
        if out_schema and out_schema not in registered_schemas:
            issues.append(f"Tool {name} references unknown output_schema: {out_schema}")

        # Side effects.
        if tool.get("side_effects") and name != "record_expert_review":
            issues.append(f"Only record_expert_review may have side_effects; found {name}")

    # 2. Schema registry files exist.
    for schema in schemas_data.get("schemas", []):
        json_file = schema.get("json_schema_file")
        if json_file:
            path = REPO_ROOT / json_file
            if not path.is_file():
                issues.append(f"JSON Schema file missing: {json_file}")

    # 3. Error codes referenced in tools.
    error_pattern = re.compile(r'code\s*=\s*["\']([A-Z_]+)["\']')
    for tool in tools_data.get("tools", []):
        name = tool["name"]
        baseline_path = TOOLS_DIR / name / "baseline.py"
        if not baseline_path.exists():
            continue
        text = baseline_path.read_text(encoding="utf-8")
        for match in error_pattern.finditer(text):
            code = match.group(1)
            if code not in registered_errors:
                issues.append(f"Tool {name} references unregistered error code: {code}")

    # 4. Rule IDs referenced in tools.
    rule_pattern = re.compile(r'["\'](US_[A-Z_]+_V\d+)["\']')
    for tool in tools_data.get("tools", []):
        name = tool["name"]
        baseline_path = TOOLS_DIR / name / "baseline.py"
        if not baseline_path.exists():
            continue
        text = baseline_path.read_text(encoding="utf-8")
        for match in rule_pattern.finditer(text):
            rule_id = match.group(1)
            if rule_id not in registered_rules:
                issues.append(f"Tool {name} references unregistered rule: {rule_id}")

    return issues


def main(argv: list[str] | None = None) -> int:
    issues = lint()
    if issues:
        print("Registry lint failed:")
        for issue in issues:
            print(f"  - {issue}")
        return 1
    print("Registry lint passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
