# Bad tree regression cases

Ten deliberately malformed IngredientTree instances used by `tests/test_validate_ingredient_tree.py` to verify that T3's `validate_single` mode detects all known defect classes.

Each JSON file:

- Is a valid IngredientTree under Pydantic schema validation (has `schema_version`, `raw_text`, `nodes`, `groups`).
- Contains a specific structural defect that T3 should detect and report.
- Carries `case_id`, `description`, and `expected_error_contains` metadata for the test harness.

## Defect coverage

| Case | Defect class | Expected detection message |
|------|-------------|---------------------------|
| bad_001 | Parent chain cycle (A→B→A) | "Cycle detected" |
| bad_002 | Missing parent reference (parent_id → nonexistent) | "Missing parent" |
| bad_003 | Span overlap between sibling nodes | "Span overlap" |
| bad_004 | Percentage upper bound > 1.0 (150%) | "Percentage out of [0,1]" |
| bad_005 | Group references a node not in tree | "references missing node" |
| bad_006 | Duplicate node_id across two nodes | "Duplicate node_id" |
| bad_007 | Parent lists child but child points to different parent | "Child parent mismatch" |
| bad_008 | Group with zero members | "has no member nodes" |
| bad_009 | Node with self-referential parent_id | "Self-parent cycle" |
| bad_010 | Parent's children_ids references nonexistent node | "Missing child" |
