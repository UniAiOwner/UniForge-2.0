"""Deterministic 14-Layer Static Audit Engine (`WS-04` - `WS-06`)."""

from __future__ import annotations

import hashlib
import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from uniforge.ui_designer.architecture.layers import CANONICAL_LAYERS
from uniforge.ui_designer.core.contracts import UniDesignContract, validate_udc
from uniforge.ui_designer.core.models import (
    AuditReport,
    AuditSeverity,
    AuditSummary,
    EvidenceType,
    LayerAuditResult,
    LayerDefinition,
    LayerFinding,
    LayerId,
    LayerStatus,
    RequirementLevel,
    SourceDiscoveryStats,
)
from uniforge.ui_designer.verification.accessibility import AccessibilityStaticAnalyzer

_IGNORED_DIRS = {
    ".git",
    ".gradle",
    "build",
    ".idea",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
}
_SUPPORTED_EXTENSIONS = {".kt", ".xml", ".json", ".yaml", ".yml"}
_DEFAULT_MAX_FILE_BYTES = 1_048_576  # 1 MiB safety limit
_ROUTE_DEF_RE = re.compile(r'composable\s*\(\s*["\']([^"\']+)["\']\s*\)')


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:16]


def _make_static_finding(
    *,
    rule_id: str,
    check_id: str,
    layer_id: LayerDefinition | LayerStatus | str,
    status: LayerStatus,
    file_path: str,
    line: Optional[int],
    severity: AuditSeverity,
    evidence: str,
    evidence_type: EvidenceType,
    confidence: float,
    source_hash: Optional[str],
    remediation: str,
    limitations: Optional[List[str]] = None,
) -> LayerFinding:
    lid = layer_id.layer_id if isinstance(layer_id, LayerDefinition) else layer_id
    loc = f"{file_path}:{line or 0}:{rule_id}"
    return LayerFinding(
        finding_id=f"{rule_id}:{abs(hash(loc)) % 100000:05d}",
        rule_id=rule_id,
        check_id=check_id,
        layer_id=lid,  # type: ignore[arg-type]
        status=status,
        static_status=status,
        runtime_status=LayerStatus.UNVERIFIED,
        tool="uniforge.ui_designer.layer_audit",
        file_path=file_path,
        line=line,
        severity=severity,
        evidence=evidence,
        evidence_type=evidence_type,
        confidence=confidence,
        source_hash=source_hash,
        remediation=remediation,
        limitations=limitations or [],
    )


class _SourceCorpus:
    """Safely discovered, deterministically sorted repository source files."""

    def __init__(self, root: Path, max_file_bytes: int) -> None:
        self.root = root
        self.max_file_bytes = max_file_bytes
        self.kt_files: List[Tuple[str, str, str]] = []
        self.xml_files: List[Tuple[str, str, str]] = []
        self.token_files: List[Tuple[str, str, str]] = []
        self.other_supported: List[Tuple[str, str, str]] = []
        self.stats = self._scan()

    def _scan(self) -> SourceDiscoveryStats:
        discovered = 0
        excluded = 0
        supported_paths: List[str] = []
        unsupported_paths: List[str] = []
        unreadable_paths: List[str] = []
        tree_hasher = hashlib.sha256()

        all_paths = sorted(self.root.rglob("*"), key=lambda p: p.as_posix())
        for candidate in all_paths:
            if any(part in _IGNORED_DIRS for part in candidate.parts):
                excluded += 1
                continue
            if candidate.is_symlink():
                try:
                    resolved = candidate.resolve(strict=True)
                    if not resolved.is_relative_to(self.root):
                        excluded += 1
                        continue
                except OSError:
                    excluded += 1
                    continue
            if not candidate.is_file():
                continue

            discovered += 1
            rel = candidate.relative_to(self.root).as_posix()
            suffix = candidate.suffix.lower()
            if suffix not in _SUPPORTED_EXTENSIONS:
                unsupported_paths.append(rel)
                continue

            try:
                size = candidate.stat().st_size
                if size > self.max_file_bytes:
                    unreadable_paths.append(f"{rel} (exceeds {self.max_file_bytes} bytes)")
                    continue
                raw_bytes = candidate.read_bytes()
                text = raw_bytes.decode("utf-8")
            except (OSError, UnicodeDecodeError) as exc:
                unreadable_paths.append(f"{rel} ({exc.__class__.__name__})")
                continue

            file_hash = _sha256_bytes(raw_bytes)
            tree_hasher.update(f"{rel}:{file_hash}\n".encode("utf-8"))
            supported_paths.append(rel)

            if suffix == ".kt":
                self.kt_files.append((rel, text, file_hash))
            elif suffix == ".xml":
                self.xml_files.append((rel, text, file_hash))
            elif suffix == ".json" and "token" in candidate.name.lower():
                self.token_files.append((rel, text, file_hash))
            else:
                self.other_supported.append((rel, text, file_hash))

        return SourceDiscoveryStats(
            discovered_files=discovered,
            supported_files=supported_paths,
            excluded_files=excluded,
            unsupported_files=unsupported_paths,
            unreadable_files=unreadable_paths,
            source_tree_hash=tree_hasher.hexdigest()[:16],
        )


def _aggregate_static_status(findings: List[LayerFinding], default_when_empty: LayerStatus) -> LayerStatus:
    if not findings:
        return default_when_empty
    statuses = {f.static_status for f in findings}
    if LayerStatus.FAIL in statuses:
        return LayerStatus.FAIL
    if LayerStatus.UNVERIFIED in statuses:
        return LayerStatus.UNVERIFIED
    if LayerStatus.WARN in statuses:
        return LayerStatus.WARN
    return LayerStatus.PASS


class LayerAuditEngine:
    """Deterministic 14-Layer Static Audit Engine with strict static/runtime separation."""

    def __init__(self, max_file_bytes: int = _DEFAULT_MAX_FILE_BYTES) -> None:
        self.max_file_bytes = max_file_bytes
        self.accessibility = AccessibilityStaticAnalyzer()

    def audit(
        self,
        contract: UniDesignContract,
        target_path: Path,
    ) -> AuditReport:
        """Audit `target_path` against `contract` across all 14 canonical layers."""
        validation = validate_udc(contract)
        if not validation.valid:
            raise ValueError(f"Invalid UDC contract: {'; '.join(validation.errors)}")

        resolved_root = Path(target_path).resolve(strict=True)
        if not resolved_root.is_dir():
            raise NotADirectoryError(f"Audit target is not a directory: {target_path}")

        corpus = _SourceCorpus(resolved_root, max_file_bytes=self.max_file_bytes)
        token_findings = self.accessibility.analyze_tokens_contrast(corpus.token_files, contract)
        kt_a11y = self.accessibility.analyze_kotlin_accessibility(corpus.kt_files, contract)

        evaluators: Dict[LayerId, Callable[[LayerDefinition], Tuple[List[LayerFinding], List[str], List[str]]]] = {
            LayerId.L01: lambda d: self._eval_l01(corpus),
            LayerId.L02: lambda d: self._eval_l02(corpus, contract, token_findings),
            LayerId.L03: lambda d: self._eval_l03(corpus, kt_a11y.get(LayerId.L03, [])),
            LayerId.L04: lambda d: self._eval_l04(corpus),
            LayerId.L05: lambda d: self._eval_l05(corpus, contract),
            LayerId.L06: lambda d: self._eval_l06(corpus, contract),
            LayerId.L07: lambda d: self._eval_l07(corpus, contract),
            LayerId.L08: lambda d: self._eval_l08(corpus, contract),
            LayerId.L09: lambda d: self._eval_l09(corpus, kt_a11y.get(LayerId.L09, [])),
            LayerId.L10: lambda d: self._eval_l10(corpus),
            LayerId.L11: lambda d: self._eval_l11(corpus),
            LayerId.L12: lambda d: self._eval_l12(corpus, contract),
            LayerId.L13: lambda d: self._eval_l13(corpus, kt_a11y.get(LayerId.L13, []), token_findings),
            LayerId.L14: lambda d: self._eval_l14(corpus),
        }

        layer_results: List[LayerAuditResult] = []
        all_unsupported: List[str] = []
        for layer_def in CANONICAL_LAYERS:
            lid = layer_def.layer_id
            if lid in contract.architecture.excluded_layers:
                reason = contract.architecture.excluded_layers[lid]
                layer_results.append(
                    LayerAuditResult(
                        layer_id=lid,
                        layer_name=layer_def.name,
                        applicable=False,
                        exclusion_reason=reason,
                        status=LayerStatus.NOT_APPLICABLE,
                        static_status=LayerStatus.NOT_APPLICABLE,
                        runtime_status=LayerStatus.NOT_APPLICABLE,
                        findings=[],
                        checks_executed=0,
                    )
                )
                continue

            findings, unsupported, limitations = evaluators[lid](layer_def)
            default_status = LayerStatus.PASS if corpus.stats.supported_files else LayerStatus.UNVERIFIED
            static_status = _aggregate_static_status(findings, default_when_empty=default_status)
            runtime_status = LayerStatus.UNVERIFIED
            overall_layer_status = static_status if static_status != LayerStatus.PASS else LayerStatus.PASS

            all_unsupported.extend(unsupported)
            layer_results.append(
                LayerAuditResult(
                    layer_id=lid,
                    layer_name=layer_def.name,
                    applicable=True,
                    status=overall_layer_status,
                    static_status=static_status,
                    runtime_status=runtime_status,
                    findings=sorted(findings, key=lambda f: (f.file_path, f.line or 0, f.rule_id)),
                    checks_executed=len(layer_def.static_checks),
                    unsupported_checks=unsupported,
                    limitations=limitations + [f"Runtime checks UNVERIFIED in P2 static audit: {', '.join(layer_def.runtime_checks)}"],
                )
            )

        summary = self._build_summary(layer_results)
        static_overall = self._aggregate_overall_static(layer_results, corpus)
        runtime_required = (
            contract.verification.visual_regression == RequirementLevel.REQUIRED
            or contract.verification.runtime_ui_test == RequirementLevel.REQUIRED
        )
        if static_overall == LayerStatus.FAIL:
            overall = LayerStatus.FAIL
        elif runtime_required or static_overall == LayerStatus.UNVERIFIED:
            overall = LayerStatus.UNVERIFIED
        elif static_overall == LayerStatus.WARN:
            overall = LayerStatus.WARN
        else:
            overall = LayerStatus.PASS

        global_limitations = [
            "Static audit does NOT certify runtime behavior (TalkBack, IME layout, process death, frame timing, visual diff).",
        ]
        if corpus.stats.unreadable_files:
            global_limitations.append(f"Unreadable/oversized files skipped: {len(corpus.stats.unreadable_files)}")
        if corpus.stats.unsupported_files:
            global_limitations.append(f"Unsupported non-Android/token files ignored: {len(corpus.stats.unsupported_files)}")

        return AuditReport(
            audit_id=f"audit-{corpus.stats.source_tree_hash or 'empty'}",
            contract_id=contract.contract_id,
            contract_version=contract.contract_version,
            target_path=resolved_root.name,
            timestamp=datetime.now(timezone.utc).isoformat(),
            overall_status=overall,
            static_overall_status=static_overall,
            runtime_overall_status=LayerStatus.UNVERIFIED,
            discovery=corpus.stats,
            layers=layer_results,
            summary=summary,
            unsupported_checks=sorted(set(all_unsupported)),
            limitations=global_limitations,
        )

    def _eval_l01(self, corpus: _SourceCorpus) -> Tuple[List[LayerFinding], List[str], List[str]]:
        findings: List[LayerFinding] = []
        manifests = [item for item in corpus.xml_files if item[0].endswith("AndroidManifest.xml")]
        for rel, text, sha in manifests:
            try:
                ET.fromstring(text)
            except ET.ParseError as exc:
                findings.append(
                    _make_static_finding(
                        rule_id="UD-L01-001",
                        check_id="manifest_xml_valid",
                        layer_id=LayerId.L01,
                        status=LayerStatus.FAIL,
                        file_path=rel,
                        line=1,
                        severity=AuditSeverity.HIGH,
                        evidence=f"Malformed AndroidManifest.xml: {exc}",
                        evidence_type=EvidenceType.MANIFEST_XML,
                        confidence=1.0,
                        source_hash=sha,
                        remediation="Fix XML syntax in AndroidManifest.xml.",
                    )
                )
        activities = [item for item in corpus.kt_files if "Activity" in item[1]]
        for rel, text, sha in activities:
            if "enableEdgeToEdge" not in text:
                findings.append(
                    _make_static_finding(
                        rule_id="UD-L01-002",
                        check_id="edge_to_edge_entry",
                        layer_id=LayerId.L01,
                        status=LayerStatus.WARN,
                        file_path=rel,
                        line=1,
                        severity=AuditSeverity.MEDIUM,
                        evidence="Activity source does not reference enableEdgeToEdge().",
                        evidence_type=EvidenceType.STATIC_PATTERN,
                        confidence=0.85,
                        source_hash=sha,
                        remediation="Call enableEdgeToEdge() before setContent {} in ComponentActivity.",
                    )
                )
        if not manifests and not activities:
            findings.append(
                _make_static_finding(
                    rule_id="UD-L01-001",
                    check_id="os_shell_presence",
                    layer_id=LayerId.L01,
                    status=LayerStatus.UNVERIFIED,
                    file_path=".",
                    line=None,
                    severity=AuditSeverity.INFO,
                    evidence="No AndroidManifest.xml or Activity file found in target.",
                    evidence_type=EvidenceType.RUNTIME_ABSENT,
                    confidence=0.7,
                    source_hash=None,
                    remediation="Include AndroidManifest.xml and MainActivity.kt for L01 verification.",
                )
            )
        return findings, [], []

    def _eval_l02(
        self, corpus: _SourceCorpus, contract: UniDesignContract, token_findings: List[LayerFinding]
    ) -> Tuple[List[LayerFinding], List[str], List[str]]:
        findings = [f for f in token_findings if f.layer_id == LayerId.L02]
        if not corpus.token_files and not any("Theme.kt" in p or "Color.kt" in p for p, _, _ in corpus.kt_files):
            findings.append(
                _make_static_finding(
                    rule_id="UD-L02-001",
                    check_id="token_or_theme_presence",
                    layer_id=LayerId.L02,
                    status=LayerStatus.FAIL,
                    file_path=".",
                    line=None,
                    severity=AuditSeverity.HIGH,
                    evidence="Neither design_tokens.json nor Theme.kt/Color.kt found.",
                    evidence_type=EvidenceType.TOKEN_SCHEMA,
                    confidence=0.95,
                    source_hash=None,
                    remediation="Generate or add design_tokens.json and Theme.kt/Color.kt.",
                )
            )
            return findings, [], []

        for rel, text, sha in corpus.token_files:
            try:
                data = json.loads(text)
            except json.JSONDecodeError:
                continue
            if isinstance(data, dict):
                for req_theme in contract.design_tokens.themes:
                    if req_theme not in data:
                        findings.append(
                            _make_static_finding(
                                rule_id="UD-L02-001",
                                check_id="required_theme_coverage",
                                layer_id=LayerId.L02,
                                status=LayerStatus.FAIL,
                                file_path=rel,
                                line=1,
                                severity=AuditSeverity.HIGH,
                                evidence=f"Token file missing required theme '{req_theme}'.",
                                evidence_type=EvidenceType.TOKEN_SCHEMA,
                                confidence=1.0,
                                source_hash=sha,
                                remediation=f"Add '{req_theme}' color token palette to {rel}.",
                            )
                        )
        return findings, [], []

    def _eval_l03(
        self, corpus: _SourceCorpus, l03_a11y: List[LayerFinding]
    ) -> Tuple[List[LayerFinding], List[str], List[str]]:
        if not corpus.kt_files:
            return (
                [
                    _make_static_finding(
                        rule_id="UD-L03-001",
                        check_id="typography_kt_presence",
                        layer_id=LayerId.L03,
                        status=LayerStatus.UNVERIFIED,
                        file_path=".",
                        line=None,
                        severity=AuditSeverity.INFO,
                        evidence="No Kotlin files found to inspect typography scale.",
                        evidence_type=EvidenceType.RUNTIME_ABSENT,
                        confidence=0.7,
                        source_hash=None,
                        remediation="Include Kotlin UI files for typography inspection.",
                    )
                ],
                [],
                [],
            )
        return list(l03_a11y), [], []

    def _eval_l04(self, corpus: _SourceCorpus) -> Tuple[List[LayerFinding], List[str], List[str]]:
        findings: List[LayerFinding] = []
        for rel, text, sha in corpus.kt_files:
            for idx, line in enumerate(text.splitlines(), start=1):
                if "Row(" in line and "Text(" in line and "weight(" not in line and "Spacer(" not in line:
                    findings.append(
                        _make_static_finding(
                            rule_id="UD-L04-001",
                            check_id="row_anti_starvation",
                            layer_id=LayerId.L04,
                            status=LayerStatus.WARN,
                            file_path=rel,
                            line=idx,
                            severity=AuditSeverity.MEDIUM,
                            evidence="Inline Row contains Text without flexible weight/Spacer; verify sibling control cannot starve.",
                            evidence_type=EvidenceType.STATIC_PATTERN,
                            confidence=0.75,
                            source_hash=sha,
                            remediation="Apply Modifier.weight(1f, fill = false) on flexible text in constrained Rows.",
                        )
                    )
        return findings, [], []

    def _eval_l05(
        self, corpus: _SourceCorpus, contract: UniDesignContract
    ) -> Tuple[List[LayerFinding], List[str], List[str]]:
        findings: List[LayerFinding] = []
        if not corpus.kt_files:
            return findings, [], []
        needs_multi = len(contract.target.form_factors) > 1
        has_adaptive = any(
            any(tok in text for tok in ("BoxWithConstraints", "WindowSizeClass", "NavigationSuiteScaffold"))
            for _, text, _ in corpus.kt_files
        )
        if needs_multi and not has_adaptive:
            findings.append(
                _make_static_finding(
                    rule_id="UD-L05-001",
                    check_id="adaptive_form_factor",
                    layer_id=LayerId.L05,
                    status=LayerStatus.FAIL,
                    file_path=corpus.kt_files[0][0],
                    line=1,
                    severity=AuditSeverity.HIGH,
                    evidence="Multi-form-factor UDC has no WindowSizeClass or BoxWithConstraints evidence.",
                    evidence_type=EvidenceType.STATIC_PATTERN,
                    confidence=0.85,
                    source_hash=corpus.kt_files[0][2],
                    remediation="Adapt layout using WindowSizeClass or BoxWithConstraints.",
                )
            )
        for rel, text, sha in corpus.kt_files:
            if ("TextField(" in text or "OutlinedTextField(" in text) and "imePadding" not in text:
                findings.append(
                    _make_static_finding(
                        rule_id="UD-L05-002",
                        check_id="ime_insets",
                        layer_id=LayerId.L05,
                        status=LayerStatus.WARN,
                        file_path=rel,
                        line=1,
                        severity=AuditSeverity.MEDIUM,
                        evidence="Text input composable lacks imePadding() modifier.",
                        evidence_type=EvidenceType.STATIC_PATTERN,
                        confidence=0.8,
                        source_hash=sha,
                        remediation="Add Modifier.imePadding() to scrollable/input containers.",
                    )
                )
        return findings, [], []

    def _eval_l06(
        self, corpus: _SourceCorpus, contract: UniDesignContract
    ) -> Tuple[List[LayerFinding], List[str], List[str]]:
        findings: List[LayerFinding] = []
        seen_routes: Dict[str, str] = {}
        for rel, text, sha in corpus.kt_files:
            for idx, line in enumerate(text.splitlines(), start=1):
                for match in _ROUTE_DEF_RE.finditer(line):
                    route = match.group(1)
                    if route in seen_routes:
                        findings.append(
                            _make_static_finding(
                                rule_id="UD-L06-001",
                                check_id="duplicate_nav_route",
                                layer_id=LayerId.L06,
                                status=LayerStatus.FAIL,
                                file_path=rel,
                                line=idx,
                                severity=AuditSeverity.HIGH,
                                evidence=f"Duplicate navigation route '{route}' (first seen in {seen_routes[route]}).",
                                evidence_type=EvidenceType.STATIC_PATTERN,
                                confidence=0.95,
                                source_hash=sha,
                                remediation="Ensure every composable() route identifier is unique.",
                            )
                        )
                    else:
                        seen_routes[route] = rel
        if contract.navigation and contract.navigation.predictive_back:
            has_back = any(
                "PredictiveBackHandler" in text or "BackHandler" in text for _, text, _ in corpus.kt_files
            )
            if corpus.kt_files and not has_back:
                findings.append(
                    _make_static_finding(
                        rule_id="UD-L06-002",
                        check_id="predictive_back_presence",
                        layer_id=LayerId.L06,
                        status=LayerStatus.WARN,
                        file_path=corpus.kt_files[0][0],
                        line=1,
                        severity=AuditSeverity.LOW,
                        evidence="UDC declares predictive_back=true without BackHandler/PredictiveBackHandler reference.",
                        evidence_type=EvidenceType.STATIC_PATTERN,
                        confidence=0.75,
                        source_hash=corpus.kt_files[0][2],
                        remediation="Verify predictive back gesture support in navigation host.",
                    )
                )
        return findings, [], []

    def _eval_l07(
        self, corpus: _SourceCorpus, contract: UniDesignContract
    ) -> Tuple[List[LayerFinding], List[str], List[str]]:
        findings: List[LayerFinding] = []
        seen_ids: set[str] = set()
        for comp in contract.components:
            if comp.id in seen_ids:
                findings.append(
                    _make_static_finding(
                        rule_id="UD-L07-001",
                        check_id="component_id_unique",
                        layer_id=LayerId.L07,
                        status=LayerStatus.FAIL,
                        file_path="contract",
                        line=None,
                        severity=AuditSeverity.HIGH,
                        evidence=f"Duplicate UDC component id '{comp.id}'.",
                        evidence_type=EvidenceType.CONTRACT_RULE,
                        confidence=1.0,
                        source_hash=None,
                        remediation="Give every component in UDC a unique id.",
                    )
                )
            seen_ids.add(comp.id)
        return findings, [], []

    def _eval_l08(
        self, corpus: _SourceCorpus, contract: UniDesignContract
    ) -> Tuple[List[LayerFinding], List[str], List[str]]:
        findings: List[LayerFinding] = []
        if not corpus.kt_files:
            return findings, [], []
        combined = "\n".join(text for _, text, _ in corpus.kt_files).lower()
        for st in contract.states:
            if st.lower() not in combined:
                findings.append(
                    _make_static_finding(
                        rule_id="UD-L08-001",
                        check_id="declared_state_coverage",
                        layer_id=LayerId.L08,
                        status=LayerStatus.FAIL,
                        file_path=corpus.kt_files[0][0],
                        line=1,
                        severity=AuditSeverity.HIGH,
                        evidence=f"UDC-declared screen state '{st}' not referenced in Kotlin UI sources.",
                        evidence_type=EvidenceType.STATIC_PATTERN,
                        confidence=0.85,
                        source_hash=corpus.kt_files[0][2],
                        remediation=f"Implement explicit UI state branch for '{st}' in sealed UiState.",
                    )
                )
        if "viewmodel" in combined and "savedstatehandle" not in combined:
            findings.append(
                _make_static_finding(
                    rule_id="UD-L08-002",
                    check_id="saved_state_handle",
                    layer_id=LayerId.L08,
                    status=LayerStatus.WARN,
                    file_path=corpus.kt_files[0][0],
                    line=1,
                    severity=AuditSeverity.MEDIUM,
                    evidence="ViewModel detected without SavedStateHandle for process-death state restoration.",
                    evidence_type=EvidenceType.STATIC_PATTERN,
                    confidence=0.8,
                    source_hash=corpus.kt_files[0][2],
                    remediation="Inject SavedStateHandle or persist transient screen state.",
                )
            )
        return findings, [], []

    def _eval_l09(
        self, corpus: _SourceCorpus, l09_a11y: List[LayerFinding]
    ) -> Tuple[List[LayerFinding], List[str], List[str]]:
        return list(l09_a11y), [], []

    def _eval_l10(self, corpus: _SourceCorpus) -> Tuple[List[LayerFinding], List[str], List[str]]:
        findings: List[LayerFinding] = []
        for rel, text, sha in corpus.kt_files:
            if "rememberInfiniteTransition" in text and "DurationScale" not in text and "reducedMotion" not in text:
                findings.append(
                    _make_static_finding(
                        rule_id="UD-L10-001",
                        check_id="reduced_motion_guard",
                        layer_id=LayerId.L10,
                        status=LayerStatus.WARN,
                        file_path=rel,
                        line=1,
                        severity=AuditSeverity.MEDIUM,
                        evidence="Infinite animation lacks explicit reduced-motion guard.",
                        evidence_type=EvidenceType.STATIC_PATTERN,
                        confidence=0.8,
                        source_hash=sha,
                        remediation="Respect system animator duration scale / reduced-motion preference.",
                    )
                )
        return findings, [], []

    def _eval_l11(self, corpus: _SourceCorpus) -> Tuple[List[LayerFinding], List[str], List[str]]:
        findings: List[LayerFinding] = []
        for rel, text, sha in corpus.xml_files:
            if rel.endswith("AndroidManifest.xml") and "android.permission.CAMERA" in text:
                has_rationale = any(
                    "shouldShowRequestPermissionRationale" in kt_txt or "Permission" in kt_txt
                    for _, kt_txt, _ in corpus.kt_files
                )
                if not has_rationale:
                    findings.append(
                        _make_static_finding(
                            rule_id="UD-L11-001",
                            check_id="camera_permission_rationale",
                            layer_id=LayerId.L11,
                            status=LayerStatus.WARN,
                            file_path=rel,
                            line=1,
                            severity=AuditSeverity.MEDIUM,
                            evidence="Manifest requests CAMERA permission without detectable permission rationale UI.",
                            evidence_type=EvidenceType.MANIFEST_XML,
                            confidence=0.85,
                            source_hash=sha,
                            remediation="Implement permission rationale and denied-state UI.",
                        )
                    )
        return findings, [], []

    def _eval_l12(
        self, corpus: _SourceCorpus, contract: UniDesignContract
    ) -> Tuple[List[LayerFinding], List[str], List[str]]:
        findings: List[LayerFinding] = []
        if not corpus.kt_files:
            return findings, [], []
        combined = "\n".join(text for _, text, _ in corpus.kt_files)
        if contract.security_privacy.flag_secure and "FLAG_SECURE" not in combined:
            findings.append(
                _make_static_finding(
                    rule_id="UD-L12-001",
                    check_id="flag_secure_policy",
                    layer_id=LayerId.L12,
                    status=LayerStatus.FAIL,
                    file_path=corpus.kt_files[0][0],
                    line=1,
                    severity=AuditSeverity.CRITICAL,
                    evidence="UDC requires flag_secure=true, but FLAG_SECURE is absent from Kotlin sources.",
                    evidence_type=EvidenceType.STATIC_PATTERN,
                    confidence=0.95,
                    source_hash=corpus.kt_files[0][2],
                    remediation="Set WindowManager.LayoutParams.FLAG_SECURE on sensitive screen window.",
                )
            )
        if contract.security_privacy.destructive_confirm_required and re.search(
            r"\b(?:delete|wipe|reset)\b", combined, re.IGNORECASE
        ) and "AlertDialog" not in combined and "Confirm" not in combined:
            findings.append(
                _make_static_finding(
                    rule_id="UD-L12-002",
                    check_id="destructive_confirmation",
                    layer_id=LayerId.L12,
                    status=LayerStatus.WARN,
                    file_path=corpus.kt_files[0][0],
                    line=1,
                    severity=AuditSeverity.HIGH,
                    evidence="Destructive action keywords found without AlertDialog/Confirm safeguard.",
                    evidence_type=EvidenceType.STATIC_PATTERN,
                    confidence=0.75,
                    source_hash=corpus.kt_files[0][2],
                    remediation="Add explicit confirmation dialog before destructive actions.",
                )
            )
        return findings, [], []

    def _eval_l13(
        self, corpus: _SourceCorpus, l13_a11y: List[LayerFinding], token_findings: List[LayerFinding]
    ) -> Tuple[List[LayerFinding], List[str], List[str]]:
        findings = list(l13_a11y) + [f for f in token_findings if f.layer_id == LayerId.L13]
        return findings, [], []

    def _eval_l14(self, corpus: _SourceCorpus) -> Tuple[List[LayerFinding], List[str], List[str]]:
        findings: List[LayerFinding] = []
        for rel, text, sha in corpus.kt_files:
            if "data class " in text and "UiState" in text and "@Immutable" not in text and "@Stable" not in text:
                findings.append(
                    _make_static_finding(
                        rule_id="UD-L14-001",
                        check_id="uistate_stability_annotation",
                        layer_id=LayerId.L14,
                        status=LayerStatus.WARN,
                        file_path=rel,
                        line=1,
                        severity=AuditSeverity.LOW,
                        evidence="UiState data class lacks @Immutable or @Stable Compose stability annotation.",
                        evidence_type=EvidenceType.STATIC_PATTERN,
                        confidence=0.8,
                        source_hash=sha,
                        remediation="Annotate immutable UiState models with @Immutable.",
                    )
                )
        return findings, [], []

    def _build_summary(self, layers: List[LayerAuditResult]) -> AuditSummary:
        all_findings = [f for layer in layers for f in layer.findings]
        sev_counts = {sev.value: 0 for sev in AuditSeverity}
        for f in all_findings:
            sev_counts[f.severity.value] += 1
        applicable = sum(1 for layer in layers if layer.applicable)
        not_app = sum(1 for layer in layers if layer.status == LayerStatus.NOT_APPLICABLE)
        return AuditSummary(
            total_layers=len(layers),
            applicable_layers=applicable,
            not_applicable_layers=not_app,
            pass_layers=sum(1 for layer in layers if layer.static_status == LayerStatus.PASS),
            warn_layers=sum(1 for layer in layers if layer.static_status == LayerStatus.WARN),
            fail_layers=sum(1 for layer in layers if layer.static_status == LayerStatus.FAIL),
            unverified_layers=sum(1 for layer in layers if layer.static_status == LayerStatus.UNVERIFIED),
            total_findings=len(all_findings),
            findings_by_severity=sev_counts,
            static_checks_executed=sum(layer.checks_executed for layer in layers),
            runtime_checks_verified=0,
            runtime_checks_unverified=applicable,
        )

    def _aggregate_overall_static(self, layers: List[LayerAuditResult], corpus: _SourceCorpus) -> LayerStatus:
        if not corpus.stats.supported_files:
            return LayerStatus.UNVERIFIED
        statuses = {layer.static_status for layer in layers if layer.applicable}
        if LayerStatus.FAIL in statuses:
            return LayerStatus.FAIL
        if LayerStatus.UNVERIFIED in statuses:
            return LayerStatus.UNVERIFIED
        if LayerStatus.WARN in statuses:
            return LayerStatus.WARN
        return LayerStatus.PASS
