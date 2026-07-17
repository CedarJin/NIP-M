# Expert review examples (T11)

Each JSON file demonstrates one **evidence_scope** accepted by `record_expert_review`.

## Promotion workflow

1. **Record** — `record_expert_review` persists the review (`adjudication_status=pending`).
2. **Second review** — lead reviewer moves to `second_review` or adjudicates directly.
3. **Adjudication** — `approved` or `rejected`; disagreements use `resolve_disagreement`.
4. **Promotion** — approved reviews enter the target asset queue via `promote_review` or `complete_promotion_workflow`.

```python
from nip_m.evidence_store.adjudication import complete_promotion_workflow
from nip_m.tools.record_expert_review.contract import Input, run

result = run(Input.model_validate(payload), ctx)
promotion = complete_promotion_workflow(
    result.output["review_id"],
    lead_reviewer="lead.reviewer@nip-m.local",
)
```

## Scopes and promotion targets

| Scope | Target asset |
|-------|----------------|
| `parser_correction` | `reference_regression` |
| `semantic_mapping` | `canonical_concepts` |
| `database_proxy` | `bridge_seed` |
| `constraint_rule` | `rule_sets` |
| `solver_recipe` | `solver_feedback` |
| `benchmark_asset` | `statistical_benchmark` |

Live pipeline corrections must **not** bypass this workflow to enter benchmark assets.
