"""Canonical `uniforge ui` CLI group for UniUiDesigner (P1 Foundation)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from uniforge.ui_designer.android.ir import AndroidTargetConfig, CompilationStatus, ProjectMode
from uniforge.ui_designer.artifacts.audit_report import (
    format_audit_json,
    format_audit_markdown,
    write_audit_report,
)
from uniforge.ui_designer.core.contracts import load_contract_file
from uniforge.ui_designer.core.designer import UniUiDesigner
from uniforge.ui_designer.core.intelligence_models import ResearchSource, RichProductContext, TrustTier, UDCBundle
from uniforge.ui_designer.core.models import LayerId, LayerStatus
from uniforge.ui_designer.intelligence.research import LocalOnlyResearchProvider
from uniforge.ui_designer.verification.models import VisualComparisonStatus
from uniforge.ui_designer.verification.report import format_p5_json, format_p5_markdown

ui_app = typer.Typer(
    name="ui",
    help="UniUiDesigner (Pillar #10): Canonical UI/UX contracts, foundation status & engineering CLI",
    no_args_is_help=True,
)
contract_app = typer.Typer(
    name="contract",
    help="Validate and inspect UniDesign Contract (UDC) v1.0 specifications",
    no_args_is_help=True,
)
design_system_app = typer.Typer(
    name="design-system",
    help="Generate and validate four-tier W3C DTCG design systems",
    no_args_is_help=True,
)
verify_app = typer.Typer(
    name="verify",
    help="Run P5 Visual QA & Android Runtime Verification",
    no_args_is_help=True,
)
integrations_app = typer.Typer(
    name="integrations",
    help="Inspect and verify P6 UniForge ecosystem adapters",
    no_args_is_help=True,
)
workflow_app = typer.Typer(
    name="workflow",
    help="Plan, execute, and inspect P6 governed UI workflows",
    no_args_is_help=True,
)
ui_app.add_typer(contract_app, name="contract")
ui_app.add_typer(design_system_app, name="design-system")
ui_app.add_typer(verify_app, name="verify")
ui_app.add_typer(integrations_app, name="integrations")
ui_app.add_typer(workflow_app, name="workflow")

console = Console()


@ui_app.command("status")
def ui_status_cmd(
    json_out: bool = typer.Option(False, "--json", help="Output status as JSON"),
) -> None:
    """Show UniUiDesigner P1 foundation status and honest capability maturity."""
    status = UniUiDesigner().health()
    if json_out:
        typer.echo(status.model_dump_json(indent=2))
        return
    console.print(
        f"[bold cyan]{status.pillar}[/bold cyan] (Pillar #{status.pillar_number}, Phase {status.phase}) — [green]{status.status}[/green]"
    )
    console.print(
        f"  Versions: {', '.join(status.supported_contract_versions)} | "
        f"Platforms: {', '.join(status.supported_platforms)} | YAML: {status.yaml_available}"
    )
    for cap in status.capabilities:
        console.print(f"  • [{cap.phase}] {cap.name}: {cap.status.value} — {cap.detail}")


@contract_app.command("validate")
def contract_validate_cmd(
    contract_file: Path = typer.Argument(..., help="Path to a .json, .yaml, or .yml UDC contract file"),
    json_out: bool = typer.Option(False, "--json", help="Output validation result as JSON"),
) -> None:
    """Validate a UniDesign Contract (UDC) file without modifying the source file."""
    result = UniUiDesigner().validate_contract(Path(contract_file))
    if json_out:
        typer.echo(result.model_dump_json(indent=2))
    elif result.valid:
        console.print(
            f"[bold green]✓ UDC Valid:[/bold green] {result.contract_id} (v{result.contract_version})"
        )
    else:
        console.print(f"[bold red]✘ UDC Invalid:[/bold red] {contract_file}")
        for err in result.errors:
            console.print(f"  - {err}")
    if not result.valid:
        raise typer.Exit(code=1)


@ui_app.command("audit")
def ui_audit_cmd(
    target_path: Path = typer.Argument(..., help="Target repository/directory to audit"),
    contract: Path = typer.Option(..., "--contract", "-c", help="Path to .json/.yaml/.yml UDC v1.0 contract"),
    fmt: str = typer.Option("json", "--format", "-f", help="Output format: json | markdown"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Optional output file path"),
    report_only: bool = typer.Option(False, "--report-only", help="Return exit code 0 even when FAIL findings exist"),
) -> None:
    """Run deterministic 14-layer static UI audit against a UDC v1.0 contract."""
    designer = UniUiDesigner()
    try:
        report = designer.audit(Path(contract), Path(target_path))
    except (OSError, ValueError, TypeError, RuntimeError) as exc:
        console.print(f"[bold red]✘ Audit Error:[/bold red] {exc}")
        raise typer.Exit(code=2) from exc

    normalized_fmt = fmt.strip().lower()
    if normalized_fmt == "json":
        rendered = format_audit_json(report)
    elif normalized_fmt in {"md", "markdown"}:
        rendered = format_audit_markdown(report)
    else:
        console.print(f"[bold red]✘ Unsupported format:[/bold red] {fmt}")
        raise typer.Exit(code=2)

    if output is not None:
        write_audit_report(report, output, fmt=normalized_fmt)
        console.print(f"[bold green]✓ Audit report written:[/bold green] {output}")
    else:
        typer.echo(rendered, nl=False)

    if not report_only and report.static_overall_status == LayerStatus.FAIL:
        raise typer.Exit(code=1)


@ui_app.command("analyze")
def ui_analyze_cmd(
    product_description: str = typer.Argument(..., help="Product vision or requirements brief"),
    project_name: str = typer.Option("UniApp", "--name", "-n", help="Project name"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Optional output directory for context & UDC bundle"),
    json_out: bool = typer.Option(False, "--json", help="Output analysis JSON"),
) -> None:
    """Analyze product context and compose offline DTCG + UDC bundle (no Kotlin emission)."""
    designer = UniUiDesigner()
    res = designer.analyze(product_description, project_name=project_name, include_bundle=True)
    ctx: RichProductContext = res["product_context"]
    bundle = res["udc_bundle"]
    payload = {
        "product_context": ctx.model_dump(mode="json"),
        "udc_bundle": bundle.model_dump(mode="json") if bundle else None,
    }
    if output is not None:
        out_dir = Path(output)
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "product_context.json").write_text(
            json.dumps(payload["product_context"], indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        (out_dir / "udc_bundle.json").write_text(
            json.dumps(payload["udc_bundle"], indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    if json_out:
        typer.echo(json.dumps(payload, indent=2, sort_keys=True))
    else:
        console.print(
            f"[bold green]✓ Analyzed:[/bold green] domain={ctx.domain}, archetype={ctx.archetype}, "
            f"confidence={ctx.confidence}, screens={len(bundle.screens) if bundle else 0}"
        )


@design_system_app.command("generate")
def ds_generate_cmd(
    context_file: Optional[Path] = typer.Option(None, "--context", "-c", help="Optional product_context.json file"),
    archetype: str = typer.Option("LINEAR_MINIMAL_WORKSPACE", "--archetype", "-a", help="Fallback archetype if no context"),
    output: Path = typer.Option(Path("."), "--output", "-o", help="Output directory for DTCG & design system JSON"),
    json_out: bool = typer.Option(False, "--json", help="Output DesignSystemSpec JSON"),
) -> None:
    """Generate a validated four-tier W3C DTCG design system."""
    designer = UniUiDesigner()
    if context_file is not None:
        cpath = Path(context_file)
        if not cpath.is_file():
            console.print(f"[bold red]✘ Context file not found:[/bold red] {cpath}")
            raise typer.Exit(code=2)
        ctx = RichProductContext.model_validate(json.loads(cpath.read_text(encoding="utf-8")))
    else:
        ctx = designer.build_product_context(archetype, project_name="UniDesignSystem")
        ctx.archetype = archetype
    ds = designer.generate_design_system(ctx)
    out_dir = Path(output)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "design_tokens.dtcg.json").write_text(
        designer.token_engine.serialize_dtcg(ds.dtcg_tokens), encoding="utf-8"
    )
    (out_dir / "design_system_spec.json").write_text(ds.model_dump_json(indent=2) + "\n", encoding="utf-8")
    if json_out:
        typer.echo(ds.model_dump_json(indent=2))
    else:
        console.print(
            f"[bold green]✓ DTCG Design System Generated:[/bold green] archetype={ds.archetype}, "
            f"resolved_tokens={ds.validation.resolved_count}, valid={ds.validation.valid}"
        )
    if not ds.validation.valid:
        raise typer.Exit(code=1)


@ui_app.command("learn")
def ui_learn_cmd(
    source: Optional[Path] = typer.Option(None, "--source", "-s", help="Approved local HTML/doc path"),
    offline: bool = typer.Option(True, "--offline/--no-offline", help="Seed built-in offline baselines"),
    store: Optional[Path] = typer.Option(None, "--store", help="Optional JSON pattern store path"),
    json_out: bool = typer.Option(False, "--json", help="Output learning summary as JSON"),
) -> None:
    """Learn from offline baselines and/or approved local docs with provenance & trust tiers."""
    provider = LocalOnlyResearchProvider(allowed_root=source.parent.resolve()) if source is not None else None
    designer = UniUiDesigner(research_provider=provider, knowledge_store_path=store)
    src_obj: Optional[ResearchSource] = None
    if source is not None:
        if not source.is_file():
            console.print(f"[bold red]✘ Source file not found:[/bold red] {source}")
            raise typer.Exit(code=2)
        src_obj = ResearchSource(
            source_id=source.stem,
            source_type="local_doc",
            title=source.stem,
            url_or_path=str(source.resolve()),
            requested_trust=TrustTier.T2_CURATED,
        )
    res = designer.learn(src_obj, offline=offline)
    payload = {
        "seeded_baselines": res["seeded_baselines"],
        "ingested_pattern": res["ingested_pattern"].model_dump(mode="json") if res["ingested_pattern"] else None,
        "inserted_new": res["inserted_new"],
        "total_trusted": res["total_trusted"],
    }
    if json_out:
        typer.echo(json.dumps(payload, indent=2, sort_keys=True))
    else:
        console.print(
            f"[bold green]✓ Knowledge Updated:[/bold green] seeded={res['seeded_baselines']}, total_trusted={res['total_trusted']}"
        )


@ui_app.command("knowledge")
def ui_knowledge_cmd(
    query: str = typer.Argument("", help="Optional search text"),
    domain: Optional[str] = typer.Option(None, "--domain", "-d", help="Filter by domain"),
    layer: Optional[LayerId] = typer.Option(None, "--layer", "-l", help="Filter by canonical layer ID"),
    store: Optional[Path] = typer.Option(None, "--store", help="Optional JSON pattern store path"),
    json_out: bool = typer.Option(False, "--json", help="Output matching patterns as JSON"),
) -> None:
    """Query trusted design pattern knowledge (excludes quarantined/untrusted patterns)."""
    designer = UniUiDesigner(knowledge_store_path=store)
    if store is None or not Path(store).is_file():
        designer.learning_engine.seed_offline_baselines()
    cards = designer.knowledge(query, domain=domain, layer=layer, min_trust_tier=TrustTier.T2_CURATED)
    if json_out:
        typer.echo(json.dumps([c.model_dump(mode="json") for c in cards], indent=2, sort_keys=True))
    else:
        console.print(f"[bold cyan]Trusted Design Patterns ({len(cards)}):[/bold cyan]")
        for c in cards:
            console.print(f"  • [bold]{c.pattern_id}[/bold] [{c.trust_tier.value}] — {c.title}")


@ui_app.command("generate")
def ui_generate_cmd(
    platform: str = typer.Option("android", "--platform", "-p", help="Target platform (android)"),
    contract: Path = typer.Option(..., "--contract", "-c", help="Path to UDC v1.0 or UDCBundle JSON/YAML file"),
    output: Path = typer.Option(Path("generated-android"), "--output", "-o", help="Output directory"),
    mode: ProjectMode = typer.Option(ProjectMode.EXISTING, "--mode", "-m", help="existing | new"),
    package: Optional[str] = typer.Option(None, "--package", help="Android Kotlin package name (e.g. com.example.app)"),
    application_id: Optional[str] = typer.Option(None, "--application-id", help="Android applicationId"),
    fmt: str = typer.Option("json", "--format", "-f", help="Output format: json | markdown"),
    report: Optional[Path] = typer.Option(None, "--report", "-r", help="Optional path to write compilation report"),
    force: bool = typer.Option(False, "--force", help="Allow overwriting unmanaged existing files"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Compile in memory without writing files"),
) -> None:
    """Compile a validated UDC or UDCBundle into multi-screen Jetpack Compose code."""
    if platform.strip().lower() != "android":
        console.print(f"[bold red]✘ Unsupported platform:[/bold red] {platform} (P4 supports android only)")
        raise typer.Exit(code=2)

    designer = UniUiDesigner()
    cpath = Path(contract)
    if not cpath.is_file():
        console.print(f"[bold red]✘ Contract file not found:[/bold red] {cpath}")
        raise typer.Exit(code=2)

    try:
        raw_text = cpath.read_text(encoding="utf-8")
        parsed = json.loads(raw_text) if cpath.suffix.lower() == ".json" else None
        if isinstance(parsed, dict) and "contracts" in parsed and "screens" in parsed:
            bundle = UDCBundle.model_validate(parsed)
            ctx = designer.build_product_context(
                bundle.project_name,
                project_name=bundle.project_name,
                domain_hint=bundle.contracts[0].product_context.domain,
            )
            ds = designer.generate_design_system(ctx)
        else:
            udc = load_contract_file(cpath)
            ctx = designer.build_product_context(
                udc.product_context.project_name,
                project_name=udc.product_context.project_name,
                domain_hint=udc.product_context.domain,
                offline_first=udc.product_context.offline_first,
            )
            ds = designer.generate_design_system(ctx)
            bundle = designer.compose(ctx, ds)
            bundle = bundle.model_copy(update={"contracts": [udc]})
    except (OSError, ValueError, RuntimeError) as exc:
        console.print(f"[bold red]✘ Invalid contract/bundle:[/bold red] {exc}")
        raise typer.Exit(code=2) from exc

    pkg_default = package or f"com.uniforge.{bundle.project_name.lower().replace(' ', '')}"
    app_default = application_id or pkg_default
    cfg = AndroidTargetConfig(mode=mode, package_name=pkg_default, application_id=app_default)

    try:
        res = designer.generate_android(bundle, ds, output, cfg, force=force, dry_run=dry_run)
    except (OSError, ValueError, RuntimeError) as exc:
        console.print(f"[bold red]✘ Compilation failed:[/bold red] {exc}")
        raise typer.Exit(code=1) from exc

    rendered = res.model_dump_json(indent=2) if fmt.strip().lower() == "json" else (
        f"# P4 Android Compilation Report\n- Status: `{res.status.value}`\n- Files: {len(res.artifacts)}\n- Gradle: `{res.gradle_build_status}`\n"
    )
    if report is not None:
        rpath = Path(report)
        rpath.parent.mkdir(parents=True, exist_ok=True)
        rpath.write_text(rendered + "\n", encoding="utf-8")
    typer.echo(rendered)

    if res.status in {CompilationStatus.REQUIRES_INPUT, CompilationStatus.UNSUPPORTED}:
        raise typer.Exit(code=2)
    if res.status == CompilationStatus.FAILED:
        raise typer.Exit(code=1)


@verify_app.command("environment")
def verify_env_cmd(
    json_out: bool = typer.Option(False, "--json", help="Output environment JSON"),
) -> None:
    """Inspect Android SDK, Gradle, and connected ADB devices truthfully."""
    env = UniUiDesigner().verify_environment()
    if json_out:
        typer.echo(env.model_dump_json(indent=2))
    else:
        console.print(
            f"[bold cyan]Android Env:[/bold cyan] java={env.java_available}, gradle={env.gradle_available}, "
            f"adb={bool(env.adb_path)}, ready_devices={len(env.ready_device_serials)}"
        )


@verify_app.command("android")
def verify_android_cmd(
    project: Path = typer.Option(..., "--project", "-p", help="Generated Android project directory"),
    contract: Path = typer.Option(..., "--contract", "-c", help="Path to UDC v1.0 JSON/YAML file"),
    device: Optional[str] = typer.Option(None, "--device", "-d", help="Explicit ADB device serial"),
    artifacts: Optional[Path] = typer.Option(None, "--artifacts", help="Directory for captured screenshots/diffs"),
    baselines: Optional[Path] = typer.Option(None, "--baselines", help="Directory containing approved baselines"),
    fmt: str = typer.Option("json", "--format", "-f", help="json | markdown"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Optional output file path"),
) -> None:
    """Run P5 build gate, privacy check, runtime verification, and L01-L14 evidence mapping."""
    if not Path(contract).is_file() or not Path(project).is_dir():
        console.print("[bold red]✘ Invalid project or contract path[/bold red]")
        raise typer.Exit(code=2)
    try:
        rep = UniUiDesigner().verify_android_runtime(
            Path(contract),
            Path(project),
            device_serial=device,
            artifacts_dir=artifacts,
            baselines_dir=baselines,
        )
    except (OSError, ValueError, RuntimeError) as exc:
        console.print(f"[bold red]✘ Verification error:[/bold red] {exc}")
        raise typer.Exit(code=2) from exc

    rendered = format_p5_json(rep) if fmt.strip().lower() == "json" else format_p5_markdown(rep)
    if output is not None:
        out_p = Path(output)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(rendered, encoding="utf-8")
    else:
        typer.echo(rendered, nl=False)

    if rep.overall_runtime_status == LayerStatus.FAIL:
        raise typer.Exit(code=1)


@verify_app.command("visual")
def verify_visual_cmd(
    screenshot: Path = typer.Option(..., "--screenshot", "-s", help="Captured runtime PNG"),
    baseline: Path = typer.Option(..., "--baseline", "-b", help="Approved baseline PNG"),
    diff_out: Optional[Path] = typer.Option(None, "--diff-out", help="Optional diff image output path"),
    warn_threshold: float = typer.Option(0.005, "--warn", help="Warn diff ratio threshold"),
    fail_threshold: float = typer.Option(0.02, "--fail", help="Fail diff ratio threshold"),
    json_out: bool = typer.Option(False, "--json", help="Output JSON"),
) -> None:
    """Compare a captured screenshot against an approved visual baseline."""
    res = UniUiDesigner().compare_visual(
        Path(screenshot),
        Path(baseline),
        diff_output_path=diff_out,
        warn_threshold=warn_threshold,
        fail_threshold=fail_threshold,
    )
    if json_out:
        typer.echo(res.model_dump_json(indent=2))
    else:
        console.print(f"[bold cyan]Visual QA:[/bold cyan] {res.status.value} — {res.details}")
    if res.status == VisualComparisonStatus.VISUAL_FAIL:
        raise typer.Exit(code=1)


@integrations_app.command("list")
def integrations_list_cmd(
    json_out: bool = typer.Option(False, "--json", help="Output JSON"),
) -> None:
    """List all registered UniForge ecosystem adapters and their capabilities."""
    caps = [c.model_dump(mode="json") for c in UniUiDesigner().integration_registry().inspect_all()]
    if json_out:
        typer.echo(json.dumps(caps, indent=2))
    else:
        for c in caps:
            console.print(f"- [bold]{c['pillar_id']}[/bold]: {c['operational_state']} (available={c['available']}, operational={c['operational']})")


@integrations_app.command("inspect")
def integrations_inspect_cmd(
    pillar: str = typer.Argument(..., help="Target pillar ID"),
    json_out: bool = typer.Option(False, "--json", help="Output JSON"),
) -> None:
    """Inspect a specific pillar adapter capability."""
    cap = UniUiDesigner().integration_registry().inspect(pillar)
    if json_out:
        typer.echo(cap.model_dump_json(indent=2))
    else:
        console.print(f"[bold cyan]{cap.pillar_id}:[/bold cyan] {cap.operational_state.value} ({cap.health_status})")
    if not cap.available:
        raise typer.Exit(code=1)


@integrations_app.command("health")
def integrations_health_cmd(
    json_out: bool = typer.Option(False, "--json", help="Output JSON"),
) -> None:
    """Report aggregate health across all registered ecosystem adapters."""
    summary = UniUiDesigner().integration_registry().health_summary()
    if json_out:
        typer.echo(json.dumps(summary, indent=2))
    else:
        console.print(
            f"[bold cyan]Integrations Health:[/bold cyan] {summary['live_operational']}/{summary['total_registered']} live operational"
        )


@integrations_app.command("verify")
def integrations_verify_cmd(
    json_out: bool = typer.Option(False, "--json", help="Output JSON"),
) -> None:
    """Verify all registered adapters have valid contracts and health probes."""
    caps = UniUiDesigner().integration_registry().inspect_all()
    payload = {
        "verified_adapters": len(caps),
        "live_operational": sum(1 for c in caps if c.operational),
        "pillars": {c.pillar_id: c.operational_state.value for c in caps},
    }
    if json_out:
        typer.echo(json.dumps(payload, indent=2))
    else:
        console.print(f"[bold green]✔ Verified {payload['verified_adapters']} adapters[/bold green]")


@workflow_app.command("plan")
def workflow_plan_cmd(
    contract: Path = typer.Option(..., "--contract", "-c", help="Path to UDC v1.0 JSON/YAML file"),
    governed: bool = typer.Option(False, "--governed", help="Require UniGov approval gate"),
    json_out: bool = typer.Option(False, "--json", help="Output JSON"),
) -> None:
    """Build a deterministic P6 workflow execution plan from a UDC contract."""
    if not Path(contract).is_file():
        console.print(f"[bold red]✘ Contract not found:[/bold red] {contract}")
        raise typer.Exit(code=2)
    udc = load_contract_file(Path(contract))
    plan = UniUiDesigner().workflow_orchestrator().plan_workflow(udc, governed=governed)
    if json_out:
        typer.echo(json.dumps(plan, indent=2))
    else:
        console.print(f"[bold cyan]Workflow Plan:[/bold cyan] {len(plan['stages'])} stages (governed={governed})")


@workflow_app.command("execute")
def workflow_execute_cmd(
    contract: Path = typer.Option(..., "--contract", "-c", help="Path to UDC v1.0 JSON/YAML file"),
    output: Path = typer.Option(..., "--output", "-o", help="Output directory for generated Android project"),
    governed: bool = typer.Option(False, "--governed", help="Enforce UniGov approval gate"),
    approval_status: str = typer.Option("NOT_REQUIRED", "--approval-status", help="Explicit UniGov approval status"),
    state_dir: Optional[Path] = typer.Option(None, "--state-dir", help="Workflow state persistence directory"),
    enable_optional: bool = typer.Option(True, "--optional/--no-optional", help="Run optional ecosystem stages"),
    json_out: bool = typer.Option(False, "--json", help="Output JSON"),
) -> None:
    """Execute P6 governed UI workflow across P2/P4 and ecosystem adapters."""
    if not Path(contract).is_file():
        console.print(f"[bold red]✘ Contract not found:[/bold red] {contract}")
        raise typer.Exit(code=2)
    udc = load_contract_file(Path(contract))
    rep = UniUiDesigner().workflow_orchestrator(state_dir=state_dir).execute_workflow(
        udc,
        Path(output),
        governed=governed,
        approval_status=approval_status,
        enable_optional=enable_optional,
    )
    if json_out:
        typer.echo(rep.model_dump_json(indent=2))
    else:
        console.print(f"[bold cyan]Workflow {rep.workflow_id}:[/bold cyan] {rep.overall_status}")
    if rep.overall_status == "BLOCKED_BY_GOVERNANCE":
        raise typer.Exit(code=1)


@workflow_app.command("status")
def workflow_status_cmd(
    workflow_id: str = typer.Option(..., "--workflow-id", "-w", help="Workflow ID"),
    state_dir: Optional[Path] = typer.Option(None, "--state-dir", help="Workflow state persistence directory"),
    json_out: bool = typer.Option(False, "--json", help="Output JSON"),
) -> None:
    """Inspect persisted status of a P6 workflow execution."""
    rep = UniUiDesigner().workflow_orchestrator(state_dir=state_dir).load_report(workflow_id)
    if rep is None:
        console.print(f"[bold red]✘ Workflow not found:[/bold red] {workflow_id}")
        raise typer.Exit(code=2)
    if json_out:
        typer.echo(json.dumps({"workflow_id": rep.workflow_id, "overall_status": rep.overall_status, "governed": rep.governed}, indent=2))
    else:
        console.print(f"[bold cyan]{rep.workflow_id}:[/bold cyan] {rep.overall_status}")


@workflow_app.command("report")
def workflow_report_cmd(
    workflow_id: str = typer.Option(..., "--workflow-id", "-w", help="Workflow ID"),
    state_dir: Optional[Path] = typer.Option(None, "--state-dir", help="Workflow state persistence directory"),
    json_out: bool = typer.Option(False, "--json", help="Output JSON"),
) -> None:
    """Emit full persisted P6 workflow execution report."""
    rep = UniUiDesigner().workflow_orchestrator(state_dir=state_dir).load_report(workflow_id)
    if rep is None:
        console.print(f"[bold red]✘ Workflow not found:[/bold red] {workflow_id}")
        raise typer.Exit(code=2)
    if json_out:
        typer.echo(rep.model_dump_json(indent=2))
    else:
        console.print(f"[bold cyan]{rep.workflow_id}:[/bold cyan] {rep.overall_status} ({len(rep.stages)} stages)")
