"""UniForge Screen Studio v3: Roborazzi + Paparazzi + Compose @Preview + UiState-Aware Simulator."""

import html
import http.server
import json
import os
import shutil
import socketserver
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict

from PIL import Image, ImageDraw, ImageFont
from rich.console import Console

from .screen_blueprint import (
    ScreenBlueprint,
    ScreenComponentNode,
    _build_component_index,
    _classify_node_kind,
    _collect_snapshot_pngs,
    _extract_strings,
    _extract_ui_state_defaults,
    _find_project_root,
    extract_screen_blueprint,
    extract_theme_tokens,
)
from .screen_snapshot_engines import (
    _find_matching_snapshot_tests,
    _inject_toml_entries,
    _resolve_gradle_bin,
    _run_gradle_screenshot_task,
    _starter_snapshot_test,
    build_screen_audit,
    detect_screenshot_engines,
    diff_screen_images,
    setup_screenshot_engine,
    verify_screen_snapshots,
)

__all__ = [
    "ScreenBlueprint",
    "ScreenComponentNode",
    "_build_component_index",
    "_build_studio_html",
    "_classify_node_kind",
    "_collect_snapshot_pngs",
    "_export_snapshot_to_out",
    "_extract_strings",
    "_extract_ui_state_defaults",
    "_find_matching_snapshot_tests",
    "_find_project_root",
    "_inject_toml_entries",
    "_render_via_playwright",
    "_resolve_gradle_bin",
    "_run_gradle_screenshot_task",
    "_starter_snapshot_test",
    "_try_exact_compose_preview",
    "build_screen_audit",
    "detect_screenshot_engines",
    "diff_screen_images",
    "extract_screen_blueprint",
    "extract_theme_tokens",
    "render_interactive_preview",
    "render_screen_bundle",
    "render_screen_image",
    "serve_interactive_preview",
    "setup_screenshot_engine",
    "verify_screen_snapshots",
]

console = Console()


def _try_exact_compose_preview(bp: ScreenBlueprint, out_path: Path) -> bool:
    """Attempt pixel-exact Compose rendering via `android preview render` when @Preview exists."""
    android_bin = shutil.which("android")
    if not android_bin or not bp.preview_functions:
        return False
    try:
        proc = subprocess.run(
            [android_bin, "preview", "render", bp.source_path, "-o", str(out_path)],
            cwd=bp.project_root,
            capture_output=True,
            text=True,
            timeout=90,
        )
        return proc.returncode == 0 and out_path.exists()
    except Exception:
        return False


def _build_studio_html(bp: ScreenBlueprint, initial_theme: str = "light", initial_device: str = "phone", watch: bool = False, standalone_frame: bool = False) -> str:
    bp_json = json.dumps(bp.to_dict())
    screen_title = html.escape(bp.screen_name)
    device_cls = f"device {initial_theme.lower()}" + (" tablet" if initial_device.lower() == "tablet" else "")
    reload_script = (
        """
        let lastMtime = null;
        setInterval(async () => {
          try {
            const r = await fetch('/__mtime');
            const d = await r.json();
            if (lastMtime !== null && d.mtime !== lastMtime) location.reload();
            lastMtime = d.mtime;
          } catch (_) {}
        }, 1200);
        """
        if watch
        else ""
    )
    inspector_display = "none" if standalone_frame else "flex"
    body_bg = "transparent" if standalone_frame else "#0b1117"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>UniForge Screen Studio — {screen_title}</title>
<style>
  :root {{ --primary: {bp.theme_tokens['primary']}; --secondary: {bp.theme_tokens['secondary']}; --purple: {bp.theme_tokens['purple']}; --warning: {bp.theme_tokens['warning']}; --critical: {bp.theme_tokens['critical']}; }}
  * {{ box-sizing: border-box; font-family: 'Inter', system-ui, -apple-system, sans-serif; }}
  body {{ margin: 0; background: {body_bg}; color: #e2e8f0; display: flex; min-height: 100vh; }}
  .stage {{ flex: 1; display: flex; align-items: center; justify-content: center; padding: {0 if standalone_frame else 24}px; }}
  .device {{ width: 390px; height: 844px; border-radius: 34px; border: 6px solid #1e293b; overflow: hidden; display: flex; flex-direction: column; box-shadow: 0 24px 60px rgba(0,0,0,0.45); }}
  .device.tablet {{ width: 960px; height: 600px; border-radius: 22px; flex-direction: row; }}
  .device.light {{ background: {bp.theme_tokens['bg_light']}; color: #0f172a; }}
  .device.dark {{ background: {bp.theme_tokens['bg_dark']}; color: #f8fafc; }}
  .status-bar {{ display: flex; justify-content: space-between; padding: 8px 18px 4px; font-size: 11px; font-weight: 600; opacity: 0.75; }}
  .nav-rail {{ display: none; width: 76px; padding: 16px 8px; border-right: 1px solid rgba(148,163,184,0.22); flex-direction: column; gap: 10px; }}
  .device.tablet .nav-rail {{ display: flex; }}
  .device.tablet .bottom-bar {{ display: none; }}
  .screen-wrap {{ flex: 1; display: flex; flex-direction: column; overflow: hidden; }}
  .scroll {{ flex: 1; overflow-y: auto; padding: 12px 16px; display: flex; flex-direction: column; gap: 12px; }}
  .topbar {{ display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 6px 2px; }}
  .brand {{ display: flex; align-items: center; gap: 10px; }}
  .brand-badge {{ width: 36px; height: 36px; border-radius: 10px; background: var(--primary); color: #fff; display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 20px; }}
  .pill {{ padding: 4px 10px; border-radius: 999px; font-size: 11px; font-weight: 600; background: rgba(22,163,74,0.14); color: #16a34a; border: 1px solid rgba(22,163,74,0.3); }}
  .card {{ padding: 14px; border-radius: 18px; border: 1px solid rgba(148,163,184,0.24); cursor: pointer; box-shadow: 0 4px 14px rgba(15,23,42,0.05); }}
  .light .card {{ background: #ffffff; }}
  .dark .card {{ background: {bp.theme_tokens['surface_dark']}; }}
  .hero {{ background: linear-gradient(135deg, rgba(0,137,123,0.14), rgba(0,137,123,0.04)); border: 1.5px solid var(--primary); }}
  .dark .hero {{ background: linear-gradient(135deg, rgba(0,137,123,0.28), rgba(0,137,123,0.08)); }}
  .search-input {{ width: 100%; padding: 12px 16px; border-radius: 26px; border: 1px solid rgba(148,163,184,0.32); background: rgba(255,255,255,0.9); color: #0f172a; font-size: 13px; box-shadow: 0 2px 10px rgba(15,23,42,0.04); }}
  .dark .search-input {{ background: {bp.theme_tokens['surface_dark']}; color: #f8fafc; }}
  .grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }}
  .tablet .grid {{ grid-template-columns: repeat(4, 1fr); }}
  .tile-icon {{ width: 34px; height: 34px; border-radius: 10px; display: flex; align-items: center; justify-content: center; color: #fff; font-weight: 700; font-size: 13px; margin-bottom: 8px; }}
  .bottom-bar {{ display: flex; justify-content: space-around; padding: 8px 6px; border-top: 1px solid rgba(148,163,184,0.22); }}
  .tab-btn {{ min-width: 48px; min-height: 48px; border: none; background: transparent; color: inherit; cursor: pointer; font-size: 11px; border-radius: 14px; font-weight: 600; }}
  .tab-btn.active {{ color: var(--primary); background: rgba(0,137,123,0.12); }}
  .touch-debug .card, .touch-debug .tab-btn {{ outline: 2px dashed #22c55e; }}
  .inspector {{ width: 320px; background: #111827; border-left: 1px solid #1f2937; padding: 18px; display: {inspector_display}; flex-direction: column; gap: 14px; }}
  .btn {{ padding: 10px 12px; border-radius: 10px; border: 1px solid #334155; background: #1e293b; color: #f8fafc; cursor: pointer; font-weight: 600; }}
  .btn.primary {{ background: var(--primary); border-color: var(--primary); }}
  .sheet {{ display: none; padding: 16px; border-top: 2px solid var(--primary); background: rgba(15,23,42,0.96); color: #f8fafc; }}
  .sheet.open {{ display: block; }}
  .chip {{ display: inline-block; padding: 4px 10px; border-radius: 999px; font-size: 11px; background: rgba(0,137,123,0.16); color: var(--primary); margin: 2px; cursor: pointer; }}
</style>
</head>
<body>
  <div class="stage">
    <div id="device" class="{device_cls}">
      <div class="nav-rail" id="navRail"></div>
      <div class="screen-wrap">
        <div class="status-bar"><span>23:58</span><span>5G • 100%</span></div>
        <div class="scroll" id="screenBody"></div>
        <div id="sheetDrawer" class="sheet"></div>
        <div class="bottom-bar" id="bottomBar"></div>
      </div>
    </div>
  </div>
  <aside class="inspector">
    <h3 style="margin:0">UniForge Screen Studio</h3>
    <div style="font-size:12px;color:#94a3b8" id="metaInfo"></div>
    <button class="btn primary" onclick="toggleDevice()">Toggle Phone / Tablet</button>
    <button class="btn" onclick="toggleTheme()">Toggle Light / Dark</button>
    <button class="btn" onclick="toggleTouchBounds()">48dp Touch Bounds</button>
    <button class="btn" id="snapToggleBtn" style="display:none" onclick="toggleSnapshotMode()">Real PNG Snapshot</button>
    <select class="btn" id="snapSelect" style="display:none" onchange="selectSnapshotFrame(this.value)"></select>
    <div>
      <div style="font-size:12px;color:#94a3b8;margin-bottom:6px">Sheets & Modals:</div>
      <div id="sheetButtons"></div>
    </div>
    <div style="font-size:12px;color:#94a3b8" id="clickLog">Click any component to inspect...</div>
  </aside>
<script>
const BP = {bp_json};
let activeTab = 'Home';
let searchQ = '';
let showRealSnapshot = Array.isArray(BP.real_snapshots) && BP.real_snapshots.length > 0;
let activeSnapIdx = 0;
const tabs = ['Home', 'Sales', 'Inventory', 'Reports', 'More'];
const tileColors = [BP.theme_tokens.primary, BP.theme_tokens.purple, BP.theme_tokens.critical, BP.theme_tokens.secondary];

function render() {{
  document.getElementById('metaInfo').textContent = BP.screen_name + ' • ' + BP.nodes.length + ' components';
  const snapBtn = document.getElementById('snapToggleBtn');
  const snapSel = document.getElementById('snapSelect');
  if (BP.real_snapshots && BP.real_snapshots.length > 0) {{
    snapBtn.style.display = 'block';
    snapBtn.textContent = showRealSnapshot ? 'Interactive Wireframe' : 'Real PNG Snapshot (' + BP.real_snapshots.length + ')';
    snapSel.style.display = showRealSnapshot ? 'block' : 'none';
    snapSel.innerHTML = '';
    BP.real_snapshots.forEach((s, idx) => {{
      const opt = document.createElement('option');
      opt.value = idx;
      opt.textContent = s.name;
      if (idx === activeSnapIdx) opt.selected = true;
      snapSel.appendChild(opt);
    }});
  }}
  const rail = document.getElementById('navRail');
  const bar = document.getElementById('bottomBar');
  rail.innerHTML = ''; bar.innerHTML = '';
  tabs.forEach(t => {{
    const b1 = document.createElement('button');
    b1.className = 'tab-btn' + (t === activeTab ? ' active' : '');
    b1.textContent = t;
    b1.onclick = () => {{ activeTab = t; logClick('NavTab -> ' + t); render(); }};
    rail.appendChild(b1);
    const b2 = b1.cloneNode(true);
    b2.onclick = b1.onclick;
    bar.appendChild(b2);
  }});

  const body = document.getElementById('screenBody');
  body.innerHTML = '';
  if (showRealSnapshot && BP.real_snapshots && BP.real_snapshots.length > 0) {{
    const s = BP.real_snapshots[activeSnapIdx] || BP.real_snapshots[0];
    const wrap = document.createElement('div');
    wrap.className = 'card';
    wrap.innerHTML = '<div style="font-size:12px;font-weight:700;margin-bottom:8px">' + s.name + ' (Real Compose PNG)</div><img src="' + s.data_uri + '" style="width:100%;border-radius:12px;display:block"/>';
    body.appendChild(wrap);
    return;
  }}
  BP.nodes.forEach((n, idx) => {{
    if (searchQ && !JSON.stringify(n).toLowerCase().includes(searchQ.toLowerCase())) return;
    if (n.kind === 'topbar') {{
      const tb = document.createElement('div');
      tb.className = 'topbar';
      tb.innerHTML = '<div class="brand"><div class="brand-badge">+</div><div><div style="font-weight:800;font-size:16px">' + (n.labels[0] || BP.screen_name) + '</div><div style="font-size:11px;opacity:0.7">' + (n.labels[1] || 'Compose Screen') + '</div></div></div><span class="pill">Offline Ready</span>';
      body.appendChild(tb);
    }} else if (n.kind === 'search') {{
      const inp = document.createElement('input');
      inp.className = 'search-input';
      inp.placeholder = n.labels[0] || 'Search medicine, customer, invoice...';
      inp.value = searchQ;
      inp.oninput = (e) => {{ searchQ = e.target.value; render(); }};
      body.appendChild(inp);
    }} else if (n.kind === 'action_grid') {{
      const g = document.createElement('div');
      g.className = 'grid';
      const items = (n.labels.length ? n.labels : n.actions).slice(0, 4);
      (items.length ? items : [n.name]).forEach((lbl, i) => {{
        const c = document.createElement('div');
        c.className = 'card';
        c.innerHTML = '<div class="tile-icon" style="background:' + tileColors[i % tileColors.length] + '">' + (i + 1) + '</div><div style="font-weight:700;font-size:13px">' + lbl + '</div>';
        c.onclick = () => logClick('Action: ' + lbl);
        g.appendChild(c);
      }});
      body.appendChild(g);
    }} else {{
      const c = document.createElement('div');
      c.className = 'card' + (n.kind === 'hero_cta' ? ' hero' : '');
      const titleText = n.labels[0] || n.name;
      const subText = n.labels.slice(1, 3).join(' • ') || n.source_file;
      c.innerHTML = '<div style="font-weight:800;font-size:14px">' + titleText + '</div><div style="font-size:12px;opacity:0.75;margin-top:4px">' + subText + '</div>';
      c.onclick = () => logClick('Clicked ' + n.name + ' (' + n.source_file + ')');
      body.appendChild(c);
    }}
  }});

  const sb = document.getElementById('sheetButtons');
  sb.innerHTML = '';
  BP.sheets.forEach(s => {{
    const chip = document.createElement('span');
    chip.className = 'chip';
    chip.textContent = s;
    chip.onclick = () => openSheet(s);
    sb.appendChild(chip);
  }});
}}
function openSheet(name) {{
  const d = document.getElementById('sheetDrawer');
  d.className = 'sheet open';
  d.innerHTML = '<strong>' + name + '</strong><p style="font-size:12px;margin:6px 0">Interactive modal preview</p><button class="btn" onclick="closeSheet()">Close</button>';
  logClick('Opened sheet: ' + name);
}}
function closeSheet() {{ document.getElementById('sheetDrawer').className = 'sheet'; }}
function toggleDevice() {{ document.getElementById('device').classList.toggle('tablet'); }}
function toggleTheme() {{
  const el = document.getElementById('device');
  el.classList.toggle('light'); el.classList.toggle('dark');
}}
function toggleSnapshotMode() {{ showRealSnapshot = !showRealSnapshot; render(); }}
function selectSnapshotFrame(idx) {{ activeSnapIdx = parseInt(idx, 10) || 0; render(); }}
function toggleTouchBounds() {{ document.getElementById('device').classList.toggle('touch-debug'); }}
function logClick(msg) {{ document.getElementById('clickLog').textContent = 'Last Event: ' + msg; }}
render();
{reload_script}
</script>
</body>
</html>"""


def _render_via_playwright(html_content: str, out_path: Path, is_tablet: bool) -> bool:
    """Use Playwright + Chromium/Chrome to capture crisp high-DPI pixel screenshot of #device."""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return False

    tmp_html = Path(tempfile.gettempdir()) / f"uniforge_studio_{os.getpid()}.html"
    tmp_html.write_text(html_content, encoding="utf-8")
    try:
        with sync_playwright() as p:
            exe = shutil.which("google-chrome") or shutil.which("chromium")
            browser = p.chromium.launch(executable_path=exe, headless=True) if exe else p.chromium.launch(headless=True)
            vw, vh = (1080, 720) if is_tablet else (480, 920)
            page = browser.new_page(viewport={"width": vw, "height": vh}, device_scale_factor=2)
            page.goto(f"file://{tmp_html}")
            page.wait_for_selector("#device")
            loc = page.locator("#device")
            if out_path.suffix.lower() in {".jpg", ".jpeg"}:
                loc.screenshot(path=str(out_path), type="jpeg", quality=92)
            else:
                loc.screenshot(path=str(out_path), type="png")
            browser.close()
        return out_path.exists()
    except Exception:
        return False
    finally:
        tmp_html.unlink(missing_ok=True)


def _export_snapshot_to_out(snap_path: Path, out_path: Path) -> Path:
    if out_path.suffix.lower() in {".jpg", ".jpeg"}:
        with Image.open(snap_path) as im:
            im.convert("RGB").save(out_path, format="JPEG", quality=92)
    else:
        shutil.copy2(snap_path, out_path)
    return out_path


def render_screen_bundle(
    screen_path: Path,
    out_path: Path,
    theme: str = "light",
    device: str = "phone",
    exact: bool = False,
    engine: str = "auto",
    no_daemon: bool = False,
    write_audit: bool = True,
) -> Dict[str, Any]:
    """Render Screen.kt and return structured image + audit bundle for CLI/AI agents."""
    bp = extract_screen_blueprint(screen_path)
    out = Path(out_path).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    project_root = Path(bp.project_root)

    eng = engine.lower()
    if eng == "auto":
        info = detect_screenshot_engines(project_root)
        if info["recommended"] in {"roborazzi", "paparazzi"}:
            eng = info["recommended"]

    used_engine = "ast"
    if eng in {"roborazzi", "paparazzi"}:
        ok, msg, snaps = _run_gradle_screenshot_task(
            project_root, engine=eng, mode="record", screen_name=bp.screen_name, no_daemon=no_daemon
        )
        if ok and snaps:
            _export_snapshot_to_out(snaps[0], out)
            used_engine = eng
        else:
            console.print(f"[yellow]⚠ {eng.title()} capture unavailable ({msg[:120]}); falling back to Studio render.[/yellow]")

    if used_engine == "ast":
        if exact and _try_exact_compose_preview(bp, out):
            used_engine = "android-preview"
        else:
            html_doc = _build_studio_html(bp, initial_theme=theme, initial_device=device, watch=False, standalone_frame=True)
            if _render_via_playwright(html_doc, out, is_tablet=(device.lower() == "tablet")):
                used_engine = "playwright"
            else:
                is_dark = theme.lower() == "dark"
                is_tablet = device.lower() == "tablet"
                width, height = (1280, 800) if is_tablet else (540, 1140)
                bg = (7, 11, 14) if is_dark else (248, 250, 252)
                surface = (15, 23, 30) if is_dark else (255, 255, 255)
                img = Image.new("RGB", (width, height), bg)
                draw = ImageDraw.Draw(img)
                draw.rounded_rectangle([20, 20, width - 20, 90], radius=16, fill=surface)
                draw.text((36, 44), bp.screen_name, fill=(0, 137, 123), font=ImageFont.load_default())
                fmt = "JPEG" if out.suffix.lower() in {".jpg", ".jpeg"} else "PNG"
                img.save(out, format=fmt)
                used_engine = "pillow"

    audit = build_screen_audit(bp, out)
    audit["engine"] = used_engine
    audit["output_path"] = str(out)
    if write_audit:
        audit_path = out.with_suffix(".audit.json")
        audit_path.write_text(json.dumps(audit, indent=2), encoding="utf-8")
        audit["audit_path"] = str(audit_path)
    return audit


def render_screen_image(
    screen_path: Path,
    out_path: Path,
    theme: str = "light",
    device: str = "phone",
    exact: bool = False,
    engine: str = "auto",
) -> Path:
    """Render Screen.kt using Roborazzi/Paparazzi, @Preview (--exact), Playwright Chromium, or Pillow."""
    res = render_screen_bundle(
        screen_path=screen_path,
        out_path=out_path,
        theme=theme,
        device=device,
        exact=exact,
        engine=engine,
        write_audit=False,
    )
    return Path(res["output_path"])


def render_interactive_preview(screen_path: Path, out_html: Path, watch: bool = False) -> Path:
    """Generate a self-contained HTML5 interactive Phone/Tablet simulator with Inspector controls."""
    bp = extract_screen_blueprint(screen_path)
    doc = _build_studio_html(bp, initial_theme="light", initial_device="phone", watch=watch, standalone_frame=False)
    out = Path(out_html).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    return out


def serve_interactive_preview(screen_path: Path, out_html: Path, port: int = 8765) -> None:
    """Serve the interactive HTML5 preview with hot-reload on .kt changes."""
    sp = Path(screen_path).resolve()
    render_interactive_preview(sp, out_html, watch=True)

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(out_html.parent), **kwargs)

        def do_GET(self):
            if self.path == "/__mtime":
                mtime = os.path.getmtime(sp) if sp.exists() else 0.0
                render_interactive_preview(sp, out_html, watch=True)
                payload = json.dumps({"mtime": mtime}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(payload)
                return
            if self.path == "/":
                self.path = "/" + out_html.name
            return super().do_GET()

        def log_message(self, format, *args):
            return

    with socketserver.TCPServer(("127.0.0.1", port), Handler) as httpd:
        console.print(f"[bold green]UniForge Screen Studio Live:[/bold green] http://127.0.0.1:{port}/")
        httpd.serve_forever()
