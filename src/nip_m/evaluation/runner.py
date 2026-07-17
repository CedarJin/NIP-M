"""Benchmark runner for reference-case partitions (B0–B3 reporting)."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, TypedDict, cast

from nip_m.adapters.solvers.nusol_t.adapter import attach_constraints
from nip_m.evaluation.baselines import score_components
from nip_m.evaluation.metrics import edge_f1, rate, span_f1
from nip_m.evidence_store.loader import bridge_entry
from nip_m.models.food_candidate_set import FoodCandidate, FoodCandidateSet
from nip_m.models.ingredient_intent import IngredientIntent
from nip_m.models.ingredient_tree import IngredientTree
from nip_m.models.mapped_ingredient_graph import MappedIngredientGraph, SelectedCandidate
from nip_m.models.product_context import ProductContext
from nip_m.models.shared import DeclaredValue, ToolContext
from nip_m.paths import SPLITS_DIR
from nip_m.tools.classify_ingredient_role.contract import Input as T7Input
from nip_m.tools.classify_ingredient_role.contract import run as t7_run
from nip_m.tools.evaluate_mapping_with_solver.contract import Input as T10Input
from nip_m.tools.evaluate_mapping_with_solver.contract import run as t10_run
from nip_m.tools.interpret_ingredient.contract import Input as T4Input
from nip_m.tools.interpret_ingredient.contract import run as t4_run
from nip_m.tools.normalize_product_context.contract import Input as T1Input
from nip_m.tools.normalize_product_context.contract import run as t1_run
from nip_m.tools.parse_ingredient_label.contract import Input as T2Input
from nip_m.tools.parse_ingredient_label.contract import run as t2_run
from nip_m.tools.resolve_label_constraints.contract import Input as T9Input
from nip_m.tools.resolve_label_constraints.contract import run as t9_run
from nip_m.tools.search_food_database.contract import Input as T5Input
from nip_m.tools.search_food_database.contract import run as t5_run
from nip_m.tools.select_nutrient_proxy.contract import Input as T8Input
from nip_m.tools.select_nutrient_proxy.contract import run as t8_run
from nip_m.tools.validate_food_record.contract import Input as T6Input
from nip_m.tools.validate_food_record.contract import run as t6_run
from nip_m.tools.validate_ingredient_tree.contract import Input as T3Input
from nip_m.tools.validate_ingredient_tree.contract import run as t3_run

REPO_ROOT = Path(__file__).resolve().parents[3]
REF_CASES_DIR = REPO_ROOT / "examples" / "reference_cases"
CALIBRATION_PARTITION = "validation"
BLIND_PARTITION = "blind_test"


class ParserResult(TypedDict, total=False):
    tree_valid: bool
    node_count_match: bool
    node_text_match: bool
    exact_tree_match: bool
    span_f1: float
    edge_f1: float
    product: dict[str, Any]
    tree: dict[str, Any]


@dataclass
class ParserMetrics:
    cases: int = 0
    tree_valid: int = 0
    node_count_match: int = 0
    node_text_match: int = 0
    exact_tree_match: int = 0
    span_f1_total: float = 0.0
    span_f1_count: int = 0
    edge_f1_total: float = 0.0
    edge_f1_count: int = 0


@dataclass
class MapperMetrics:
    intents_evaluated: int = 0
    recall_at_20: int = 0
    top1_bridge_match: int = 0
    top3_bridge_match: int = 0
    t8_abstain: int = 0
    t8_evaluated: int = 0


@dataclass
class BaselineMetrics:
    evaluated: int = 0
    b0_top1: int = 0
    b1_top1: int = 0
    b2_top1: int = 0


@dataclass
class SolverMetrics:
    attempted: int = 0
    feasible: int = 0
    infeasible: int = 0
    abstain: int = 0
    expert_recommended: int = 0
    combinations_total: int = 0


@dataclass
class BenchmarkReport:
    partition: str
    case_ids: list[str]
    parser: ParserMetrics = field(default_factory=ParserMetrics)
    mapper: MapperMetrics = field(default_factory=MapperMetrics)
    baselines: BaselineMetrics = field(default_factory=BaselineMetrics)
    solver: SolverMetrics = field(default_factory=SolverMetrics)
    profiles: list[str] = field(default_factory=lambda: ["B0", "B1", "B2", "B3"])
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def rates(self) -> dict[str, Any]:
        parser = self.parser
        mapper = self.mapper
        baselines = self.baselines
        solver = self.solver
        return {
            "parser": {
                "tree_valid_rate": rate(parser.tree_valid, parser.cases),
                "node_count_match_rate": rate(parser.node_count_match, parser.cases),
                "node_text_match_rate": rate(parser.node_text_match, parser.cases),
                "exact_tree_match_rate": rate(parser.exact_tree_match, parser.cases),
                "mean_span_f1": (
                    round(parser.span_f1_total / parser.span_f1_count, 4)
                    if parser.span_f1_count
                    else None
                ),
                "mean_edge_f1": (
                    round(parser.edge_f1_total / parser.edge_f1_count, 4)
                    if parser.edge_f1_count
                    else None
                ),
            },
            "mapper": {
                "recall_at_20": rate(mapper.recall_at_20, mapper.intents_evaluated),
                "top1_bridge_rate": rate(mapper.top1_bridge_match, mapper.intents_evaluated),
                "top3_bridge_rate": rate(mapper.top3_bridge_match, mapper.intents_evaluated),
                "t8_abstain_rate": rate(mapper.t8_abstain, mapper.t8_evaluated),
            },
            "baselines": {
                "B0_top1": rate(baselines.b0_top1, baselines.evaluated),
                "B1_top1": rate(baselines.b1_top1, baselines.evaluated),
                "B2_top1": rate(baselines.b2_top1, baselines.evaluated),
            },
            "B3": {
                "feasible_rate": rate(solver.feasible, solver.attempted),
                "abstain_rate": rate(solver.abstain, solver.attempted),
                "expert_review_rate": rate(solver.expert_recommended, solver.attempted),
                "avg_combinations_tested": (
                    round(solver.combinations_total / solver.attempted, 2)
                    if solver.attempted
                    else None
                ),
            },
        }

    def full_report(self) -> dict[str, Any]:
        payload = self.to_dict()
        payload["rates"] = self.rates()
        return payload


def load_split_manifest() -> dict[str, Any]:
    return cast(
        dict[str, Any], json.loads((SPLITS_DIR / "manifest.json").read_text(encoding="utf-8"))
    )


def partition_case_ids(partition: str) -> list[str]:
    manifest = load_split_manifest()
    partitions = manifest["dataset_partitions"]
    if partition not in partitions:
        raise KeyError(f"Unknown partition: {partition}")
    return list(partitions[partition]["case_ids"])


def assert_calibration_partition(partition: str) -> None:
    if partition != CALIBRATION_PARTITION:
        raise ValueError(
            f"Calibration is only allowed on the {CALIBRATION_PARTITION} partition; got {partition}."
        )


def assert_blind_test_access() -> None:
    if os.environ.get("NIP_M_ALLOW_BLIND_TEST") != "1":
        raise PermissionError(
            "Blind test access requires NIP_M_ALLOW_BLIND_TEST=1 and a frozen config hash."
        )


def load_reference_case(case_id: str) -> dict[str, Any]:
    matches = sorted(REF_CASES_DIR.glob(f"{case_id}*.json"))
    if not matches:
        raise FileNotFoundError(case_id)
    return cast(dict[str, Any], json.loads(matches[0].read_text(encoding="utf-8")))


def _declared_panel(raw: list[dict[str, Any]] | None) -> list[DeclaredValue]:
    if not raw:
        return []
    return [
        DeclaredValue(
            value=item["value"], unit=item["unit"], basis=item.get("basis", "per_serving")
        )
        for item in raw
    ]


def _score_candidate(candidate: FoodCandidate, profile: str) -> float:
    scores = candidate.scores
    taxonomy_label = str(scores.get("taxonomy", "exact"))
    total, _ = score_components(
        profile=profile,
        name=float(scores.get("name", 0.0)),
        taxonomy=1.0 if taxonomy_label == "exact" else 0.7,
        state=float(scores.get("state", 1.0)),
        nutrient_prior=float(scores.get("nutrient_prior", 0.0)),
        record_quality=1.0 if candidate.snapshot_hash else 0.0,
    )
    return total


def _best_bridge_candidate(
    candidates: list[FoodCandidate], bridge_record_id: str, profile: str
) -> bool:
    if not candidates:
        return False
    ranked = sorted(candidates, key=lambda c: _score_candidate(c, profile), reverse=True)
    return ranked[0].record_id == bridge_record_id


def evaluate_parser(case: dict[str, Any], ctx: ToolContext) -> ParserResult:
    t1 = t1_run(
        T1Input(
            product_name=case.get("case_id", "reference"),
            category=case.get("category", "unknown"),
            ingredient_text=case["raw_text"],
            serving_size_text=case.get("serving_size", "1 serving"),
            declared_panel=_declared_panel(case.get("declared_panel")),
        ),
        ctx,
    )
    if not t1.is_ok:
        return {"tree_valid": False, "node_count_match": False, "node_text_match": False}
    t2 = t2_run(T2Input(product_context=t1.output), ctx)
    if not t2.is_ok:
        return {"tree_valid": False, "node_count_match": False, "node_text_match": False}
    t3 = t3_run(T3Input(tree=t2.output), ctx)
    expected = case.get("expected_features", {})
    nodes = t2.output.get("nodes", [])
    node_count_match = expected.get("node_count") == len(nodes)
    node_text_match = False
    expected_texts = expected.get("node_texts")
    if expected_texts is not None:
        actual_texts = [n.get("text") for n in nodes]
        node_text_match = actual_texts == expected_texts
    exact_tree_match = node_count_match and node_text_match
    actual_spans = [{"start": n["span"]["start"], "end": n["span"]["end"]} for n in nodes]
    span_score = span_f1(expected.get("spans"), actual_spans)
    actual_edges = []
    if expected.get("parent_child_edges"):
        for node in nodes:
            parent_text = node.get("text")
            child_texts = [
                next(n["text"] for n in nodes if n["node_id"] == cid)
                for cid in node.get("children_ids", [])
            ]
            if child_texts:
                actual_edges.append({"parent": parent_text, "children": child_texts})
    edge_score = edge_f1(expected.get("parent_child_edges"), actual_edges or None)
    return {
        "tree_valid": t3.is_ok,
        "node_count_match": node_count_match,
        "node_text_match": node_text_match,
        "exact_tree_match": exact_tree_match,
        "span_f1": span_score if span_score is not None else 0.0,
        "edge_f1": edge_score if edge_score is not None else 0.0,
        "product": t1.output,
        "tree": t2.output,
    }


def evaluate_mapper_and_baselines(
    tree: dict[str, Any],
    ctx: ToolContext,
) -> tuple[MapperMetrics, BaselineMetrics, list[SelectedCandidate], dict[str, list[FoodCandidate]]]:
    mapper = MapperMetrics()
    baselines = BaselineMetrics()
    selections: list[SelectedCandidate] = []
    alternatives: dict[str, list[FoodCandidate]] = {}

    t4 = t4_run(T4Input(tree=IngredientTree.model_validate(tree)), ctx)
    if not t4.is_ok:
        return mapper, baselines, selections, alternatives

    for intent in t4.output["intents"]:
        concept = intent.get("canonical_concept")
        if not concept:
            continue
        bridge = bridge_entry(concept)
        if bridge is None:
            continue
        mapper.intents_evaluated += 1
        baselines.evaluated += 1
        t5 = t5_run(T5Input(intent=intent, top_k=20), ctx)
        if not t5.is_ok:
            continue
        cs = FoodCandidateSet.model_validate(t5.output)
        record_ids = [c.record_id for c in cs.candidates]
        if bridge["record_id"] in record_ids:
            mapper.recall_at_20 += 1
        if record_ids and record_ids[0] == bridge["record_id"]:
            mapper.top1_bridge_match += 1
        if bridge["record_id"] in record_ids[:3]:
            mapper.top3_bridge_match += 1
        if _best_bridge_candidate(cs.candidates, bridge["record_id"], "B0"):
            baselines.b0_top1 += 1
        if _best_bridge_candidate(cs.candidates, bridge["record_id"], "B1"):
            baselines.b1_top1 += 1
        if _best_bridge_candidate(cs.candidates, bridge["record_id"], "B2"):
            baselines.b2_top1 += 1

        t6 = t6_run(T6Input(candidate_set=cs), ctx)
        if t6.status != "success":
            continue
        validated = FoodCandidateSet.model_validate(t6.output)
        t7_run(T7Input(intent=IngredientIntent.model_validate(intent)), ctx)
        mapper.t8_evaluated += 1
        t8 = t8_run(T8Input(candidate_set=validated), ctx)
        if t8.status == "abstain":
            mapper.t8_abstain += 1
            continue
        if not t8.is_ok:
            continue
        top = validated.candidates[0]
        selections.append(
            SelectedCandidate(
                node_id=intent["node_id"], candidate_id=top.candidate_id, candidate=top
            )
        )
        alternatives[intent["node_id"]] = validated.candidates[1:3]

    return mapper, baselines, selections, alternatives


def evaluate_solver(
    *,
    product: dict[str, Any],
    tree: dict[str, Any],
    intents: list[dict[str, Any]],
    selections: list[SelectedCandidate],
    alternatives: dict[str, list[FoodCandidate]],
    ctx: ToolContext,
) -> SolverMetrics:
    metrics = SolverMetrics()
    if not selections or not product.get("declared_panel"):
        return metrics

    product_ctx = ProductContext.model_validate(product)
    tree_model = IngredientTree.model_validate(tree)
    intent_models = [IngredientIntent.model_validate(i) for i in intents]

    t9 = t9_run(
        T9Input(product_context=product_ctx, ingredient_tree=tree_model, intents=intent_models),
        ctx,
    )
    if not t9.is_ok:
        return metrics

    graph = attach_constraints(
        MappedIngredientGraph(
            product_context=product_ctx,
            intents=intent_models,
            selections=selections,
            candidate_alternatives=alternatives,
        ),
        t9.output["constraints"],
    )
    metrics.attempted += 1
    try:
        t10 = t10_run(T10Input(graph=graph), ctx)
    except Exception:
        metrics.infeasible += 1
        metrics.expert_recommended += 1
        return metrics
    if t10.recommended_next_tool == "record_expert_review":
        metrics.expert_recommended += 1
    if t10.status == "success":
        metrics.feasible += 1
        metrics.combinations_total += int(t10.output.get("combinations_tested", 0))
    elif t10.status == "abstain":
        metrics.abstain += 1
        if t10.output:
            metrics.combinations_total += int(t10.output.get("combinations_tested", 0))
    else:
        metrics.infeasible += 1
    return metrics


def run_benchmark(partition: str, ctx: ToolContext | None = None) -> BenchmarkReport:
    ctx = ctx or ToolContext(trace_id=f"benchmark-{partition}")
    case_ids = partition_case_ids(partition)
    report = BenchmarkReport(partition=partition, case_ids=case_ids)
    if partition == BLIND_PARTITION:
        report.notes.append(
            "Blind partition: report-only. Do not tune policies after viewing these metrics."
        )

    for case_id in case_ids:
        case = load_reference_case(case_id)
        parser_result = evaluate_parser(case, ctx)
        report.parser.cases += 1
        if parser_result.get("tree_valid"):
            report.parser.tree_valid += 1
        if parser_result.get("node_count_match"):
            report.parser.node_count_match += 1
        if parser_result.get("node_text_match"):
            report.parser.node_text_match += 1
        if parser_result.get("exact_tree_match"):
            report.parser.exact_tree_match += 1
        expected = case.get("expected_features", {})
        if expected.get("spans"):
            report.parser.span_f1_total += float(parser_result.get("span_f1", 0.0))
            report.parser.span_f1_count += 1
        if expected.get("parent_child_edges"):
            report.parser.edge_f1_total += float(parser_result.get("edge_f1", 0.0))
            report.parser.edge_f1_count += 1

        tree = parser_result.get("tree")
        product = parser_result.get("product")
        if tree is None or product is None:
            continue

        mapper, baselines, selections, alternatives = evaluate_mapper_and_baselines(tree, ctx)
        report.mapper.intents_evaluated += mapper.intents_evaluated
        report.mapper.recall_at_20 += mapper.recall_at_20
        report.mapper.top1_bridge_match += mapper.top1_bridge_match
        report.mapper.top3_bridge_match += mapper.top3_bridge_match
        report.mapper.t8_abstain += mapper.t8_abstain
        report.mapper.t8_evaluated += mapper.t8_evaluated
        report.baselines.evaluated += baselines.evaluated
        report.baselines.b0_top1 += baselines.b0_top1
        report.baselines.b1_top1 += baselines.b1_top1
        report.baselines.b2_top1 += baselines.b2_top1

        t4 = t4_run(T4Input(tree=IngredientTree.model_validate(tree)), ctx)
        if t4.is_ok and selections:
            solver = evaluate_solver(
                product=product,
                tree=tree,
                intents=t4.output["intents"],
                selections=selections,
                alternatives=alternatives,
                ctx=ctx,
            )
            report.solver.attempted += solver.attempted
            report.solver.feasible += solver.feasible
            report.solver.infeasible += solver.infeasible
            report.solver.abstain += solver.abstain
            report.solver.expert_recommended += solver.expert_recommended
            report.solver.combinations_total += solver.combinations_total

    return report


def write_report(report: BenchmarkReport, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(report.full_report(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
