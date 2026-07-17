"""T2 parse_ingredient_label — baseline implementation."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from nip_m.models.ingredient_tree import (
    AlternativeParse,
    CharSpan,
    DeclaredPercentage,
    IngredientGroup,
    IngredientNode,
    IngredientTree,
)
from nip_m.models.shared import Interval, RelationEnum, ToolContext
from nip_m.models.tool_result import ToolResult
from nip_m.tools.common import error_result, ok_result

if TYPE_CHECKING:
    from nip_m.tools.parse_ingredient_label.contract import Input

_INGREDIENTS_PREFIX = re.compile(r"^[^:]*ingredients?[^:]*:", re.IGNORECASE)
_LOWAMOUNT_RE = re.compile(
    r"contains\s+(?P<pct>\d+(?:\.\d+)?)%?\s+or\s+less\s+of\s*:",
    re.IGNORECASE,
)
_VITAMINS_RE = re.compile(r"vitamins\s+and\s+minerals\s*:", re.IGNORECASE)
_PERCENT_RE = re.compile(r"(?P<pct>\d+(?:\.\d+)?)%")
_ALLERGEN_RE = re.compile(r"(?:may\s+)?contains?:", re.IGNORECASE)


def _split_top_level(text: str, start_offset: int = 0) -> list[tuple[int, int, str]]:
    """Split text by commas/semicolons at top level (outside parentheses)."""
    parts: list[tuple[int, int, str]] = []
    depth = 0
    start = 0
    for idx, ch in enumerate(text):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        elif depth == 0 and ch in (",", ";"):
            segment = text[start:idx]
            stripped = segment.strip()
            if stripped:
                start_adj = segment.index(stripped[0])
                end_adj = segment.rindex(stripped[-1]) + 1
                parts.append(
                    (
                        start_offset + start + start_adj,
                        start_offset + start + end_adj,
                        stripped,
                    )
                )
            start = idx + 1
    segment = text[start:]
    stripped = segment.rstrip(" .").strip()
    if stripped:
        start_adj = segment.index(stripped[0])
        end_adj = segment.rindex(stripped[-1]) + 1
        parts.append(
            (
                start_offset + start + start_adj,
                start_offset + start + end_adj,
                stripped,
            )
        )
    return parts


def _strip_organic_markers(text: str) -> tuple[str, list[str], int]:
    """Strip leading * markers and return adjusted character offset."""
    markers: list[str] = []
    offset = 0
    while text.startswith("*"):
        markers.append("organic")
        text = text[1:].lstrip()
        offset += 1
    return text, markers, offset


def _strip_trailing_percentage(text: str) -> tuple[str, DeclaredPercentage | None, int]:
    """Strip trailing percentage (including parenthesized) and return adjusted offset."""
    match = _PERCENT_RE.search(text)
    if not match:
        return text, None, 0
    pct = float(match.group("pct"))
    cleaned = (text[: match.start()] + text[match.end() :]).strip()
    cleaned = re.sub(r"\(\s*\)", "", cleaned).strip()
    declared_pct = DeclaredPercentage(
        displayed_value=pct,
        relation="eq",
        interval=Interval(lower=pct / 100, upper=pct / 100, relation=RelationEnum.EQ),
        source_phrase=match.group(0),
    )
    removed = len(text) - len(cleaned)
    return cleaned, declared_pct, removed


def _clean_segment(
    text: str, start: int, end: int
) -> tuple[str, int, int, list[str], DeclaredPercentage | None]:
    """Clean a segment and return adjusted span plus metadata.

    Returns (cleaned_text, new_start, new_end, markers, percentage).
    """
    # Strip trailing whitespace/period.
    while end > start and text[end - 1 - start] in " .":
        end -= 1

    text, pct, pct_removed = _strip_trailing_percentage(text)
    end -= pct_removed

    text, markers, marker_offset = _strip_organic_markers(text)
    start += marker_offset

    # Re-trim whitespace after marker removal.
    leading = len(text) - len(text.lstrip())
    trailing = len(text) - len(text.rstrip())
    text = text.strip()
    start += leading
    end -= trailing

    return text, start, end, markers, pct


def _find_balanced_paren(text: str) -> tuple[int, int] | None:
    """Find the first balanced pair of parentheses in text."""
    depth = 0
    start = -1
    for idx, ch in enumerate(text):
        if ch == "(":
            if depth == 0:
                start = idx
            depth += 1
        elif ch == ")":
            if depth == 0:
                return None  # unbalanced
            depth -= 1
            if depth == 0:
                return start, idx
    return None if depth == 0 else None


def _node_id(counter: list[int]) -> str:
    node_id = f"ing_{counter[0]:03d}"
    counter[0] += 1
    return node_id


def _parse_segment(
    text: str,
    start: int,
    end: int,
    counter: list[int],
    parent_id: str | None = None,
    group_id: str | None = None,
    declaration_group: str = "main",
) -> tuple[list[IngredientNode], list[AlternativeParse]]:
    """Recursively parse a segment into nodes and alternative parses."""
    nodes: list[IngredientNode] = []
    alternatives: list[AlternativeParse] = []

    text, start, end, markers, pct = _clean_segment(text, start, end)
    if not text:
        return nodes, alternatives

    paren = _find_balanced_paren(text)
    if paren is None and "(" in text:
        # Unbalanced parentheses — caller handles.
        return nodes, alternatives

    if paren is None:
        node_id = _node_id(counter)
        nodes.append(
            IngredientNode(
                node_id=node_id,
                text=text,
                span=CharSpan(start=start, end=end),
                parent_id=parent_id,
                group_id=group_id,
                declaration_group=declaration_group,
                percentage=pct,
                markers=markers,
            )
        )
        return nodes, alternatives

    paren_start, paren_end = paren
    head = text[:paren_start].rstrip()
    inner = text[paren_start + 1 : paren_end].strip()

    if not head:
        # Parentheses-only segment; treat inner as siblings.
        inner_start = start + paren_start + 1
        inner_end = start + paren_end
        return _parse_siblings(
            inner,
            inner_start,
            inner_end,
            counter,
            parent_id=parent_id,
            group_id=group_id,
            declaration_group=declaration_group,
        )

    node_id = _node_id(counter)
    head_end = start + paren_start
    parent_node = IngredientNode(
        node_id=node_id,
        text=head,
        span=CharSpan(start=start, end=head_end),
        parent_id=parent_id,
        group_id=group_id,
        declaration_group=declaration_group,
        percentage=pct,
        markers=markers,
    )
    nodes.append(parent_node)

    inner_start = start + paren_start + 1
    inner_end = start + paren_end
    children, child_alts = _parse_siblings(
        inner,
        inner_start,
        inner_end,
        counter,
        parent_id=node_id,
        group_id=group_id,
        declaration_group=declaration_group,
    )
    parent_node.children_ids = [c.node_id for c in children]
    nodes.extend(children)
    alternatives.extend(child_alts)

    # Alternative parse: same segment as a single flat leaf.
    alt_node = IngredientNode(
        node_id=_node_id(counter),
        text=text,
        span=CharSpan(start=start, end=end),
        group_id=group_id,
        declaration_group=declaration_group,
        percentage=pct,
        markers=list(markers),
    )
    alternatives.append(
        AlternativeParse(
            branch_id=f"alt_{alt_node.node_id}",
            branch_reason="parenthetical_segment_as_flat_leaf",
            nodes=[alt_node],
        )
    )

    return nodes, alternatives


def _parse_siblings(
    text: str,
    start: int,
    end: int,
    counter: list[int],
    parent_id: str | None = None,
    group_id: str | None = None,
    declaration_group: str = "main",
) -> tuple[list[IngredientNode], list[AlternativeParse]]:
    """Parse a comma/semicolon separated list of sibling segments."""
    nodes: list[IngredientNode] = []
    alternatives: list[AlternativeParse] = []
    parts = _split_top_level(text, start)
    for seg_start, seg_end, segment in parts:
        if _ALLERGEN_RE.match(segment):
            continue
        seg_nodes, seg_alts = _parse_segment(
            segment,
            seg_start,
            seg_end,
            counter,
            parent_id=parent_id,
            group_id=group_id,
            declaration_group=declaration_group,
        )
        nodes.extend(seg_nodes)
        alternatives.extend(seg_alts)
    return nodes, alternatives


def parse_text(raw_text: str) -> IngredientTree:
    """Parse raw ingredient text into an IngredientTree."""
    raw_text = raw_text.strip()
    prefix_match = _INGREDIENTS_PREFIX.match(raw_text)
    prefix_end = prefix_match.end() if prefix_match else 0
    body = raw_text[prefix_end:].lstrip()
    content_offset = prefix_end + (len(raw_text[prefix_end:]) - len(body))

    nodes: list[IngredientNode] = []
    groups: list[IngredientGroup] = []
    unresolved: list[str] = []
    alternatives: list[AlternativeParse] = []
    counter = [0]

    # Split off allergen lines before structural parsing.
    allergen_match = _ALLERGEN_RE.search(body)
    if allergen_match:
        allergen_start = allergen_match.start()
        unresolved.append(body[allergen_start:].strip(" ."))
        body = body[:allergen_start].rstrip(" ,;")

    # Find group blocks.
    group_blocks: list[tuple[int, int, str, str, float | None]] = []
    for pattern, kind, has_pct in [
        (_LOWAMOUNT_RE, "two_percent_or_less", True),
        (_VITAMINS_RE, "vitamins_and_minerals", False),
    ]:
        for match in pattern.finditer(body):
            intro_end = match.end()
            block_start = match.start()
            block_text = body[intro_end:]
            pct = float(match.group("pct")) if has_pct and match.group("pct") else None
            group_blocks.append((block_start, intro_end, block_text, kind, pct))

    group_blocks.sort(key=lambda x: x[0])

    # Parse main segments.
    cursor = 0
    for block_start, intro_end, _block_text, _kind, _pct in group_blocks:
        if cursor < block_start:
            main_nodes, main_alts = _parse_siblings(
                body[cursor:block_start],
                content_offset + cursor,
                content_offset + block_start,
                counter,
            )
            nodes.extend(main_nodes)
            alternatives.extend(main_alts)
        cursor = block_start + len(_block_text) + (intro_end - block_start)
    if cursor < len(body):
        main_nodes, main_alts = _parse_siblings(
            body[cursor:],
            content_offset + cursor,
            content_offset + len(body),
            counter,
        )
        nodes.extend(main_nodes)
        alternatives.extend(main_alts)

    # Parse group blocks.
    group_counter = 0
    for block_start, intro_end, block_text, kind, pct in group_blocks:
        group_id = f"grp_{group_counter:03d}"
        group_counter += 1
        group_node_ids: list[str] = []
        group_start = content_offset + block_start
        group_end = max(content_offset + intro_end + len(block_text), content_offset + intro_end)

        declaration_group = "two_percent_or_less" if kind == "two_percent_or_less" else "main"
        group_nodes, group_alts = _parse_siblings(
            block_text,
            content_offset + intro_end,
            content_offset + intro_end + len(block_text),
            counter,
            group_id=group_id,
            declaration_group=declaration_group,
        )

        for node in group_nodes:
            nodes.append(node)
            group_node_ids.append(node.node_id)
            if kind == "two_percent_or_less" and pct is not None and node.percentage is None:
                node.percentage = DeclaredPercentage(
                    displayed_value=pct,
                    relation="le",
                    interval=Interval(
                        lower=0.0,
                        upper=pct / 100,
                        relation=RelationEnum.LE,
                    ),
                    source_phrase=f"CONTAINS {pct}% OR LESS OF",
                )

        alternatives.extend(group_alts)
        groups.append(
            IngredientGroup(
                group_id=group_id,
                kind=kind,
                span=CharSpan(start=group_start, end=group_end),
                node_ids=group_node_ids,
            )
        )

    # Detect unbalanced parentheses.
    depth = 0
    for ch in body:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
    if depth != 0:
        unresolved.append("UNBALANCED_PARENTHESES")

    return IngredientTree(
        raw_text=raw_text,
        nodes=nodes,
        groups=groups,
        unresolved_items=unresolved,
        alternative_parses=alternatives,
    )


def run(input: Input, ctx: ToolContext) -> ToolResult:
    try:
        text = input.product_context.ingredient_text or ""
        if not text:
            return error_result(
                "parse_ingredient_label",
                input.model_dump(),
                ctx,
                code="TREE_VALIDATION_FAILED",
                message="No ingredient_text provided in ProductContext.",
            )
        tree = parse_text(text)
        return ok_result("parse_ingredient_label", input.model_dump(), ctx, tree.model_dump())
    except Exception as exc:  # noqa: BLE001
        return error_result(
            "parse_ingredient_label",
            input.model_dump(),
            ctx,
            code="TREE_VALIDATION_FAILED",
            message=str(exc),
        )
