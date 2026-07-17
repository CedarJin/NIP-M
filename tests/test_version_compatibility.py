"""Version compatibility tests."""

from __future__ import annotations

from nip_m.models import SCHEMAS, ProductContext, __version__


def test_protocol_version() -> None:
    assert __version__ == "0.6.0"


def test_all_schemas_have_version_literal() -> None:
    for _name, model_cls in SCHEMAS.items():
        schema_field = model_cls.model_fields["schema_version"]
        assert schema_field is not None
        # For Phase 0 we accept a string default; strict literal check is v1.0.
        default = schema_field.default
        assert default.endswith("@0.6")


def test_product_context_ignores_unknown_minor_fields() -> None:
    # Minor version fields should be ignored (extra="ignore").
    data = {
        "schema_version": "ProductContext@0.6",
        "product_name": "Test",
        "future_minor_field": "should be ignored",
    }
    obj = ProductContext.model_validate(data)
    assert obj.product_name == "Test"
