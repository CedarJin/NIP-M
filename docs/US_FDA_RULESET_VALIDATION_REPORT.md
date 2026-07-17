# US FDA Rule-Set Validation Report

**Rule set:** US_FDA_RULESET  
**Version:** 0.6.0  
**Status:** Phase 0 skeleton — pending expert validation

## Summary

This document will contain the validated interpretation of each rule referenced by `src/nip_m/registry/rule_sets.yaml`. During Phase 0, entries exist as placeholders with citations and mathematical structure; expert review and unit tests will be completed before v1.0 freeze.

## Rule entries

### US_FDA_LOWAMOUNT_DECLARATION_V1

- **Citation:** 21 CFR 101.4
- **Applicability:** Grouped minor ingredients declared with a percentage-or-less phrase.
- **Mathematical interpretation:** Each member of the group has individual mass fraction ≤ declared threshold.
- **Status:** pending
- **Reviewed by:** —
- **Review date:** —

### US_FDA_INGREDIENT_PERCENT_DECLARATION_V1

- **Citation:** 21 CFR 101.4
- **Applicability:** Individual ingredient with explicit percentage claim.
- **Mathematical interpretation:** Ingredient mass fraction equals displayed percentage; rounding and tolerance applied separately.
- **Status:** pending
- **Reviewed by:** —
- **Review date:** —

### US_FDA_ROUNDING_ENERGY_V1

- **Citation:** 21 CFR 101.9(c)(1)
- **Applicability:** Energy declarations on Nutrition Facts panels.
- **Mathematical interpretation:** <5 kcal may be declared 0; 5–50 kcal rounds to nearest 5 kcal; >50 kcal rounds to nearest 10 kcal.
- **Status:** pending
- **Reviewed by:** —
- **Review date:** —

### US_FDA_ROUNDING_FAT_V1

- **Citation:** 21 CFR 101.9(c)(2)
- **Applicability:** Total fat declarations.
- **Mathematical interpretation:** <0.5 g may be declared 0; otherwise round to nearest 0.5 g.
- **Status:** pending
- **Reviewed by:** —
- **Review date:** —

### US_FDA_ROUNDING_SODIUM_V1

- **Citation:** 21 CFR 101.9(c)(4)
- **Applicability:** Sodium declarations.
- **Mathematical interpretation:** <5 mg may be declared 0; 5–140 mg rounds to nearest 5 mg; >140 mg rounds to nearest 10 mg.
- **Status:** pending
- **Reviewed by:** —
- **Review date:** —

### US_FDA_ROUNDING_CARB_PROTEIN_V1

- **Citation:** 21 CFR 101.9(c)(3), (7)
- **Applicability:** Carbohydrate and protein declarations.
- **Mathematical interpretation:** <0.5 g may be declared 0; otherwise round to nearest 1 g.
- **Status:** pending
- **Reviewed by:** —
- **Review date:** —

### US_FDA_ROUNDING_SUGARS_V1

- **Citation:** 21 CFR 101.9(c)(6)(ii)
- **Applicability:** Sugars declarations.
- **Mathematical interpretation:** <0.5 g may be declared 0; otherwise round to nearest 1 g.
- **Status:** pending
- **Reviewed by:** —
- **Review date:** —

### US_FDA_TOLERANCE_CLASS_I_V1

- **Citation:** FDA Compliance Policy Guide 510.400
- **Applicability:** Vitamins, minerals, protein, dietary fiber, potassium added to fortified foods.
- **Mathematical interpretation:** Analyzed value ≥ 80% of declared value for added/fortified nutrients.
- **Status:** pending
- **Reviewed by:** —
- **Review date:** —

### US_FDA_TOLERANCE_CLASS_II_V1

- **Citation:** FDA Compliance Policy Guide 510.400
- **Applicability:** Calories, sugars, total fat, saturated fat, cholesterol, sodium.
- **Mathematical interpretation:** Analyzed value ≤ 120% of declared value for Class II nutrients.
- **Status:** pending
- **Reviewed by:** —
- **Review date:** —

### US_FDA_RACC_SERVING_V1

- **Citation:** 21 CFR 101.12
- **Applicability:** Serving size basis by product category.
- **Mathematical interpretation:** Label serving size is expressed relative to the RACC for the category.
- **Status:** pending
- **Reviewed by:** —
- **Review date:** —

### US_DENSITY_TABLE_V1

- **Citation:** Internal category density table
- **Applicability:** T1 mass/volume conversion when only volume serving size is declared.
- **Mathematical interpretation:** mass_g = volume_mL × density_g_per_mL; confidence recorded per category.
- **Status:** pending
- **Reviewed by:** —
- **Review date:** —

## Validation checklist

- [ ] Each rule has a nutrition expert reviewer and review date.
- [ ] Each rule has a structured mathematical interpretation.
- [ ] Unit tests cover each rule's directionality and boundary cases.
- [ ] Sodium, fat, protein, and at least one fortificant have dedicated tests.
- [ ] General x% parsing tests are separated from rule-coverage tests.
