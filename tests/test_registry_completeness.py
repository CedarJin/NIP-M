"""Registry completeness tests."""

from __future__ import annotations

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
REGISTRY_DIR = REPO_ROOT / "src" / "nip_m" / "registry"
TOOLS_DIR = REPO_ROOT / "src" / "nip_m" / "tools"


def _load(name: str) -> dict:
    with (REGISTRY_DIR / name).open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def test_tools_have_directories() -> None:
    data = _load("tools.yaml")
    for tool in data["registry"]["tools"]:
        assert (TOOLS_DIR / tool["name"]).is_dir(), f"Missing directory for {tool['name']}"


def test_tools_have_contract_and_baseline() -> None:
    data = _load("tools.yaml")
    for tool in data["registry"]["tools"]:
        tool_dir = TOOLS_DIR / tool["name"]
        assert (tool_dir / "contract.py").is_file()
        assert (tool_dir / "baseline.py").is_file()


def test_tool_schemas_registered() -> None:
    tools = _load("tools.yaml")["registry"]["tools"]
    schemas = _load("schemas.yaml")["registry"]["schemas"]
    schema_names = {s["name"] for s in schemas}
    for tool in tools:
        assert tool["input_schema"] in schema_names, tool["input_schema"]
        assert tool["output_schema"] in schema_names, tool["output_schema"]


def test_only_t11_has_side_effects() -> None:
    data = _load("tools.yaml")
    for tool in data["registry"]["tools"]:
        if tool["name"] == "record_expert_review":
            assert tool["side_effects"] is True
        else:
            assert tool["side_effects"] is False, tool["name"]


def test_error_codes_unique() -> None:
    data = _load("error_codes.yaml")
    codes = [e["code"] for e in data["registry"]["error_codes"]]
    assert len(codes) == len(set(codes))


def test_rule_ids_unique() -> None:
    data = _load("rule_sets.yaml")
    ids = [e["id"] for e in data["registry"]["entries"]]
    assert len(ids) == len(set(ids))
