"""UF-OG-ADAPT-01: UniGov 3-Pass Progressive Context Adapter for ObjectGraph (.og).

Implements deterministic 3-pass progressive retrieval over `.og` documents:
    Pass 1 (::index) -> Pass 2 (::dense) -> Pass 3 (::full + bounded dependency closure)

Converts `.og` nodes into `unibus.contracts.ContextCandidate` items and enforces
`TokenBudgetConfig`, `redact_secrets`, workspace confinement, and explicit
`ExclusionReason` via `unigov.progressive_context.ProgressiveContextBuilder`.

Security Invariant:
    `.og` role scopes, `::traverse` hints, `::warning`, and `::assertion` blocks
    are advisory metadata ONLY. They NEVER grant UniGov governance authority or
    bypass `AUTHORIZATION_PENDING`.
"""

from __future__ import annotations

import re
from collections import deque
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from pydantic import BaseModel, Field

from unibus.contracts import (
    ContextCandidate,
    ContextCategory,
    ContextProvenance,
    EpistemicKind,
    LoadingStage,
)
from unigov.progressive_context import (
    ExcludedContextItem,
    ExclusionReason,
    ProgressiveContextBuilder,
    ProgressiveContextContract,
    ProgressiveContextError,
    ProgressiveContextPackage,
    _default_trusted_skill_roots,
    _validate_workspace_path,
    estimate_tokens,
)
from unigov.turn_ledger import redact_secrets
from unimemory.objectgraph import (
    OGDocument,
    OGIndexEntry,
    OGNode,
    OGParseError,
    ValidationResult,
    parse_og,
    validate_og,
)

_STOP_WORDS = frozenset(
    {
        "a", "an", "the", "and", "or", "in", "on", "at", "to", "for", "with",
        "by", "is", "are", "was", "were", "be", "been", "have", "has", "had",
        "do", "does", "did", "can", "could", "should", "would", "will", "of",
        "from", "this", "that", "these", "those", "it", "as",
    }
)


def _tokenize(text: str) -> Set[str]:
    """Extract lowercase alphanumeric/hyphenated tokens excluding stop words."""
    tokens: Set[str] = set()
    for word in re.findall(r"[a-z0-9_\-]+", text.lower()):
        if len(word) > 1 and word not in _STOP_WORDS:
            tokens.add(word)
        if "-" in word:
            for sub in word.split("-"):
                if len(sub) > 1 and sub not in _STOP_WORDS:
                    tokens.add(sub)
    return tokens


def _score_relevance(query_tokens: Set[str], candidate_text: str, *, title: str = "") -> float:
    """Compute deterministic normalized relevance score in (0.0, 1.0]."""
    if not query_tokens:
        return 0.5
    text_tokens = _tokenize(candidate_text)
    title_tokens = _tokenize(title)
    overlap = query_tokens.intersection(text_tokens)
    title_overlap = query_tokens.intersection(title_tokens)
    if not overlap and not title_overlap:
        return 0.05
    base = len(overlap) / max(1, len(query_tokens))
    title_bonus = 0.25 * (len(title_overlap) / max(1, len(query_tokens)))
    return round(min(1.0, max(0.05, base + title_bonus)), 4)


def _format_node_full(node: OGNode) -> str:
    """Render an OGNode's full content, steps, code blocks, warnings, and assertions."""
    parts: List[str] = []
    header = f"[{node.node_id}] {node.title}".strip()
    parts.append(header)
    if node.full.strip():
        parts.append(node.full.strip())
    elif node.dense.strip():
        parts.append(node.dense.strip())
    if node.steps:
        parts.append("Steps:\n" + "\n".join(f"- {s}" for s in node.steps))
    for cb in node.code_blocks:
        lang = cb.language.strip()
        parts.append(f"```{lang}\n{cb.content}\n```")
    if node.warnings:
        parts.append("Warnings (advisory):\n" + "\n".join(f"- {w}" for w in node.warnings))
    if node.assertions:
        parts.append("Assertions (declarative):\n" + "\n".join(f"- {a}" for a in node.assertions))
    return "\n\n".join(parts)


class ObjectGraphPassStats(BaseModel):
    """Telemetry for 3-pass ObjectGraph progressive retrieval."""

    doc_id: str = ""
    pass1_index_count: int = 0
    pass1_selected_count: int = 0
    pass2_dense_count: int = 0
    pass2_selected_count: int = 0
    pass3_full_count: int = 0
    closure_nodes_added: int = 0
    role_filtered_count: int = 0
    validation_errors: int = 0
    pass1_tokens_scanned: int = 0
    pass2_tokens_loaded: int = 0
    pass3_tokens_loaded: int = 0
    total_full_doc_tokens: int = 0


class ObjectGraphLoadResult(BaseModel):
    """Result of 3-pass ObjectGraph progressive loading and budget enforcement."""

    package: ProgressiveContextPackage
    candidates: List[ContextCandidate] = Field(default_factory=list)
    excluded_pre_build: List[ExcludedContextItem] = Field(default_factory=list)
    pass_stats: ObjectGraphPassStats = Field(default_factory=ObjectGraphPassStats)
    validation: ValidationResult = Field(default_factory=ValidationResult)
    selected_node_ids: List[str] = Field(default_factory=list)
    closure_node_ids: List[str] = Field(default_factory=list)
    advisory_only: bool = True
    governance_authority_granted: bool = False
    authorization_pending_preserved: bool = True


class ObjectGraphProgressiveRetriever:
    """3-Pass Progressive Context Loader for `.og` documents."""

    def __init__(
        self,
        *,
        workspace_root: Optional[Path] = None,
        trusted_skill_roots: Optional[Tuple[Path, ...]] = None,
    ) -> None:
        self.workspace_root = Path(workspace_root).resolve() if workspace_root else None
        self.trusted_skill_roots = (
            trusted_skill_roots if trusted_skill_roots is not None else _default_trusted_skill_roots()
        )

    def _empty_result(
        self,
        contract: ProgressiveContextContract,
        excluded_pre: List[ExcludedContextItem],
        validation: ValidationResult,
        stats: ObjectGraphPassStats,
    ) -> ObjectGraphLoadResult:
        builder = ProgressiveContextBuilder(
            workspace_root=self.workspace_root,
            trusted_skill_roots=self.trusted_skill_roots,
        )
        package = builder.build(contract, [])
        merged_excluded = list(excluded_pre) + list(package.excluded_items)
        package = package.model_copy(
            update={
                "excluded_items": merged_excluded,
                "diagnostics": {
                    **package.diagnostics,
                    "excluded_count": len(merged_excluded),
                    "pre_build_excluded_count": len(excluded_pre),
                },
                "governance_authority_granted": False,
                "authorization_pending_preserved": contract.authorization_pending_preserved,
            }
        )
        return ObjectGraphLoadResult(
            package=package,
            candidates=[],
            excluded_pre_build=excluded_pre,
            pass_stats=stats,
            validation=validation,
            advisory_only=True,
            governance_authority_granted=False,
            authorization_pending_preserved=contract.authorization_pending_preserved,
        )

    def load_and_select(
        self,
        contract: ProgressiveContextContract,
        *,
        og_path: Optional[Path] = None,
        og_text: Optional[str] = None,
        document: Optional[OGDocument] = None,
        active_role: Optional[str] = None,
        top_k_dense: int = 5,
        top_k_full: int = 2,
        max_depth: Optional[int] = None,
        max_nodes: Optional[int] = None,
        follow_relations: Optional[Sequence[str]] = None,
        verify_hashes: bool = True,
        fail_on_invalid: bool = False,
        include_pass2_dense: bool = True,
    ) -> ObjectGraphLoadResult:
        """Execute Pass 1 (::index) -> Pass 2 (::dense) -> Pass 3 (::full + closure)."""
        excluded_pre: List[ExcludedContextItem] = []
        stats = ObjectGraphPassStats()

        # 1. Workspace confinement check BEFORE reading any file
        raw_path_str = str(og_path) if og_path is not None else None
        if raw_path_str is not None:
            path_err = _validate_workspace_path(
                raw_path_str,
                self.workspace_root,
                is_skill=False,
                trusted_skill_roots=self.trusted_skill_roots,
            )
            if path_err is not None:
                if fail_on_invalid:
                    raise ProgressiveContextError(path_err)
                excluded_pre.append(
                    ExcludedContextItem(
                        item_id=f"og_file:{raw_path_str}",
                        category=ContextCategory.RETRIEVED_EVIDENCE,
                        reason=ExclusionReason.SECURITY_REJECTED,
                        detail=path_err,
                        estimated_tokens=0,
                    )
                )
                return self._empty_result(contract, excluded_pre, ValidationResult(is_valid=False), stats)

        # 2. Load & parse OGDocument
        doc: Optional[OGDocument] = document
        if doc is None:
            text_to_parse = og_text
            if text_to_parse is None and og_path is not None:
                p = Path(og_path)
                if not p.exists():
                    err_msg = f"ObjectGraph file not found: {og_path}"
                    if fail_on_invalid:
                        raise ProgressiveContextError(err_msg)
                    excluded_pre.append(
                        ExcludedContextItem(
                            item_id=f"og_file:{og_path}",
                            category=ContextCategory.RETRIEVED_EVIDENCE,
                            reason=ExclusionReason.SOURCE_UNAVAILABLE,
                            detail=err_msg,
                            estimated_tokens=0,
                        )
                    )
                    return self._empty_result(contract, excluded_pre, ValidationResult(is_valid=False), stats)
                text_to_parse = p.read_text(encoding="utf-8")
            if text_to_parse is None:
                raise ProgressiveContextError("One of og_path, og_text, or document must be provided.")
            try:
                doc = parse_og(text_to_parse, strict=False, verify_hashes=False)
            except OGParseError as exc:
                if fail_on_invalid:
                    raise ProgressiveContextError(str(exc)) from exc
                excluded_pre.append(
                    ExcludedContextItem(
                        item_id=f"og_parse:{raw_path_str or 'inline'}",
                        category=ContextCategory.RETRIEVED_EVIDENCE,
                        reason=ExclusionReason.SECURITY_REJECTED,
                        detail=f"ObjectGraph parse error: {exc}",
                        estimated_tokens=0,
                    )
                )
                return self._empty_result(contract, excluded_pre, ValidationResult(is_valid=False), stats)

        doc_id = doc.meta.doc_id or (og_path.stem if og_path else "objectgraph")
        source_ref = str(og_path) if og_path is not None else (doc.meta.source_path or doc_id)
        stats.doc_id = doc_id
        stats.total_full_doc_tokens = sum(
            estimate_tokens(_format_node_full(n)) for n in doc.nodes.values()
        )

        # 3. Structural & integrity validation
        validation = validate_og(
            doc,
            verify_hashes_flag=verify_hashes,
            check_cycles=True,
            check_references=True,
        )
        stats.validation_errors = len(validation.errors)
        if not validation.is_valid:
            err_summary = "; ".join(e.message for e in validation.errors[:3])
            if fail_on_invalid:
                raise ProgressiveContextError(f"ObjectGraph validation failed: {err_summary}")
            excluded_pre.append(
                ExcludedContextItem(
                    item_id=f"og:{doc_id}",
                    category=ContextCategory.RETRIEVED_EVIDENCE,
                    reason=ExclusionReason.SECURITY_REJECTED,
                    detail=f"ObjectGraph integrity check failed: {err_summary}",
                    estimated_tokens=stats.total_full_doc_tokens,
                )
            )
            return self._empty_result(contract, excluded_pre, validation, stats)

        # 4. Pass 1 (::index) — lightweight index scan + advisory role filtering
        query_tokens = _tokenize(contract.task_description)
        index_entries: List[OGIndexEntry] = list(doc.index)
        if not index_entries:
            for nid in doc.node_order:
                node = doc.nodes[nid]
                index_entries.append(
                    OGIndexEntry(
                        node_id=node.node_id,
                        title=node.title,
                        roles=list(node.roles),
                        dense_tokens=estimate_tokens(node.dense),
                        full_tokens=estimate_tokens(_format_node_full(node)),
                        sha256=node.sha256,
                        summary=node.dense[:160],
                    )
                )

        stats.pass1_index_count = len(index_entries)
        pass1_scored: List[Tuple[float, OGIndexEntry]] = []
        for entry in index_entries:
            entry_line = f"{entry.node_id} {entry.title} {entry.summary}"
            stats.pass1_tokens_scanned += estimate_tokens(entry_line)
            if active_role and entry.roles and active_role not in entry.roles:
                stats.role_filtered_count += 1
                excluded_pre.append(
                    ExcludedContextItem(
                        item_id=f"og:{doc_id}:{entry.node_id}",
                        category=ContextCategory.RETRIEVED_EVIDENCE,
                        reason=ExclusionReason.OUT_OF_SCOPE,
                        detail=f"Advisory role scope {entry.roles} excludes '{active_role}'.",
                        estimated_tokens=entry.dense_tokens or entry.full_tokens,
                    )
                )
                continue
            sc = _score_relevance(query_tokens, f"{entry.node_id} {entry.title} {entry.summary}", title=entry.title)
            pass1_scored.append((sc, entry))

        pass1_scored.sort(key=lambda item: (-item[0], item[1].dense_tokens, item[1].node_id))
        pass1_selected = pass1_scored[: max(0, top_k_dense)]
        stats.pass1_selected_count = len(pass1_selected)

        # 5. Pass 2 (::dense) — load dense summaries and re-rank
        candidates: List[ContextCandidate] = []
        pass2_scored: List[Tuple[float, OGNode]] = []
        for p1_score, entry in pass1_selected:
            node = doc.nodes.get(entry.node_id)
            if node is None:
                continue
            if active_role and node.roles and active_role not in node.roles:
                stats.role_filtered_count += 1
                excluded_pre.append(
                    ExcludedContextItem(
                        item_id=f"og:{doc_id}:{node.node_id}:dense",
                        category=ContextCategory.RETRIEVED_EVIDENCE,
                        reason=ExclusionReason.OUT_OF_SCOPE,
                        detail=f"Advisory node role scope {node.roles} excludes '{active_role}'.",
                        estimated_tokens=estimate_tokens(node.dense),
                    )
                )
                continue

            redacted_dense = str(redact_secrets(node.dense.strip()))
            stats.pass2_dense_count += 1
            stats.pass2_tokens_loaded += estimate_tokens(redacted_dense)
            dense_score = _score_relevance(query_tokens, f"{node.title} {redacted_dense}", title=node.title)
            combined_score = round(max(p1_score, dense_score), 4)
            pass2_scored.append((combined_score, node))

            if include_pass2_dense and redacted_dense:
                candidates.append(
                    ContextCandidate(
                        item_id=f"og:{doc_id}:{node.node_id}:dense",
                        category=ContextCategory.RETRIEVED_EVIDENCE,
                        stage=LoadingStage.STAGE_2_TASK_CONTEXT,
                        content=f"[{node.node_id}] {node.title}\n{redacted_dense}".strip(),
                        priority=60,
                        relevance_score=combined_score,
                        file_path=raw_path_str,
                        project_scope=contract.project_scope,
                        provenance=ContextProvenance(
                            source_type="objectgraph",
                            source_id=f"{doc_id}:{node.node_id}",
                            source_ref=f"{source_ref}#{node.node_id}",
                            retrieval_method="objectgraph_pass2_dense",
                            selection_reason=f"Pass 2 dense summary (score={combined_score})",
                            epistemic_kind=EpistemicKind.OBSERVATION,
                        ),
                    )
                )

        pass2_scored.sort(key=lambda item: (-item[0], item[1].node_id))
        primary_nodes = pass2_scored[: max(0, top_k_full)]
        stats.pass2_selected_count = len(primary_nodes)

        # 6. Pass 3 (::full + bounded dependency closure)
        eff_max_depth = max_depth if max_depth is not None else doc.traverse.max_depth
        eff_max_nodes = max_nodes if max_nodes is not None else doc.traverse.max_nodes
        eff_relations = set(follow_relations if follow_relations is not None else doc.traverse.follow_relations)

        primary_ids: List[str] = [n.node_id for _, n in primary_nodes]
        primary_score_map: Dict[str, float] = {n.node_id: sc for sc, n in primary_nodes}
        visited: Set[str] = set()
        ordered_full_ids: List[str] = []
        closure_ids: List[str] = []

        queue: deque[Tuple[str, int, bool]] = deque()
        for nid in primary_ids:
            if nid not in visited and len(visited) < eff_max_nodes:
                visited.add(nid)
                queue.append((nid, 0, True))

        while queue:
            curr_id, depth, is_primary = queue.popleft()
            ordered_full_ids.append(curr_id)
            if not is_primary:
                closure_ids.append(curr_id)

            if depth >= eff_max_depth or len(visited) >= eff_max_nodes:
                continue
            curr_node = doc.nodes.get(curr_id)
            if curr_node is None:
                continue

            for edge in curr_node.edges:
                if eff_relations and edge.relation not in eff_relations:
                    continue
                if active_role and edge.role_scope and active_role not in edge.role_scope:
                    stats.role_filtered_count += 1
                    continue
                target_id = edge.target
                if target_id in visited or target_id not in doc.nodes:
                    continue
                target_node = doc.nodes[target_id]
                if active_role and target_node.roles and active_role not in target_node.roles:
                    stats.role_filtered_count += 1
                    excluded_pre.append(
                        ExcludedContextItem(
                            item_id=f"og:{doc_id}:{target_id}:closure",
                            category=ContextCategory.RETRIEVED_EVIDENCE,
                            reason=ExclusionReason.OUT_OF_SCOPE,
                            detail=f"Advisory target role scope {target_node.roles} excludes '{active_role}'.",
                            estimated_tokens=estimate_tokens(_format_node_full(target_node)),
                        )
                    )
                    continue
                if len(visited) >= eff_max_nodes:
                    break
                visited.add(target_id)
                queue.append((target_id, depth + 1, False))

        for nid in ordered_full_ids:
            node = doc.nodes[nid]
            is_primary = nid in primary_score_map
            full_text = str(redact_secrets(_format_node_full(node)))
            stats.pass3_full_count += 1
            stats.pass3_tokens_loaded += estimate_tokens(full_text)
            candidates.append(
                ContextCandidate(
                    item_id=f"og:{doc_id}:{node.node_id}:full",
                    category=ContextCategory.RETRIEVED_EVIDENCE,
                    stage=LoadingStage.STAGE_3_RETRIEVED_EVIDENCE if is_primary else LoadingStage.STAGE_4_LAZY_SCHEMA,
                    content=full_text,
                    priority=75 if is_primary else 45,
                    relevance_score=primary_score_map.get(nid, 0.5),
                    file_path=raw_path_str,
                    project_scope=contract.project_scope,
                    provenance=ContextProvenance(
                        source_type="objectgraph",
                        source_id=f"{doc_id}:{node.node_id}",
                        source_ref=f"{source_ref}#{node.node_id}",
                        retrieval_method="objectgraph_pass3_full" if is_primary else "objectgraph_pass3_closure",
                        selection_reason=(
                            "Pass 3 full node content"
                            if is_primary
                            else "Pass 3 bounded dependency closure"
                        ),
                        epistemic_kind=EpistemicKind.OBSERVATION,
                    ),
                )
            )

        stats.closure_nodes_added = len(closure_ids)

        # 7. Enforce TokenBudgetConfig, redact_secrets, and ExclusionReason via ProgressiveContextBuilder
        builder = ProgressiveContextBuilder(
            workspace_root=self.workspace_root,
            trusted_skill_roots=self.trusted_skill_roots,
        )
        package = builder.build(contract, candidates)
        merged_excluded = list(excluded_pre) + list(package.excluded_items)
        package = package.model_copy(
            update={
                "excluded_items": merged_excluded,
                "diagnostics": {
                    **package.diagnostics,
                    "excluded_count": len(merged_excluded),
                    "pre_build_excluded_count": len(excluded_pre),
                    "objectgraph_doc_id": doc_id,
                    "advisory_only": True,
                },
                "governance_authority_granted": False,
                "authorization_pending_preserved": contract.authorization_pending_preserved,
            }
        )

        return ObjectGraphLoadResult(
            package=package,
            candidates=candidates,
            excluded_pre_build=excluded_pre,
            pass_stats=stats,
            validation=validation,
            selected_node_ids=ordered_full_ids,
            closure_node_ids=closure_ids,
            advisory_only=True,
            governance_authority_granted=False,
            authorization_pending_preserved=contract.authorization_pending_preserved,
        )


def load_objectgraph_context(
    contract: ProgressiveContextContract,
    *,
    og_path: Optional[Path] = None,
    og_text: Optional[str] = None,
    document: Optional[OGDocument] = None,
    workspace_root: Optional[Path] = None,
    active_role: Optional[str] = None,
    top_k_dense: int = 5,
    top_k_full: int = 2,
    max_depth: Optional[int] = None,
    max_nodes: Optional[int] = None,
    verify_hashes: bool = True,
    fail_on_invalid: bool = False,
) -> ObjectGraphLoadResult:
    """Convenience entrypoint for 3-pass ObjectGraph progressive retrieval."""
    retriever = ObjectGraphProgressiveRetriever(workspace_root=workspace_root)
    return retriever.load_and_select(
        contract,
        og_path=og_path,
        og_text=og_text,
        document=document,
        active_role=active_role,
        top_k_dense=top_k_dense,
        top_k_full=top_k_full,
        max_depth=max_depth,
        max_nodes=max_nodes,
        verify_hashes=verify_hashes,
        fail_on_invalid=fail_on_invalid,
    )
