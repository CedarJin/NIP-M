# Reference regression cases

These JSON files are used for CI regression tests only. They are **not** a statistical benchmark and must not be used for performance estimation.

Each file contains:

- `case_id`: unique identifier
- `stratum`: classification of the case
- `raw_text`: the ingredient list text
- `declared_panel`: simplified declared nutrient panel
- `serving_size`: serving size text
- `category`: product category
- `expected_features`: assertions used by `tests/test_spans.py`

Strata covered (30 cases, `case_001`–`case_030`):

1. `flat_label` — simple comma-separated list
2. `nested_composite` — parenthesized sub-ingredients
3. `low_amount_declaration` — `CONTAINS x% OR LESS OF`
4. `fortificant` — `VITAMINS AND MINERALS:` paragraph
5. `organic_marker` — leading `*` markers
6. `explicit_percentage` — `n%` attached to ingredients
7. `allergen_certification` — `CONTAINS:` allergen line
8. `mixed_delimiter` — semicolon separators
9. `bilingual` — bilingual ingredient list
