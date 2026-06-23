from __future__ import annotations

import json
from html import escape
from pathlib import Path
import shutil
import webbrowser

from .paths import project_root
from .status import collect_status, record_operation, status_path


def dashboard_dir() -> Path:
    path = project_root() / "reports" / "dashboard"
    path.mkdir(parents=True, exist_ok=True)
    return path


def sync_dashboard_assets(data: dict) -> None:
    board_id = str(data.get("current", {}).get("board", "unknown"))
    images = data.get("images", {})
    for info in images.values():
        if not isinstance(info, dict) or not info.get("exists"):
            continue
        source = Path(str(info.get("path", "")))
        if not source.exists() or not source.is_file():
            continue
        relative = Path("assets") / "boards" / board_id / source.name
        target = dashboard_dir() / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        info["dashboard_relative"] = relative.as_posix()


def write_dashboard_status_json() -> tuple[Path, dict]:
    data = collect_status()
    sync_dashboard_assets(data)
    path = status_path()
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return path, data


def _html(data: dict) -> str:
    initial = json.dumps(data)
    return f"""<!doctype html>
<html lang='en'>
<head>
  <meta charset='utf-8'>
  <meta name='viewport' content='width=device-width, initial-scale=1'>
  <title>Embedded Board Dashboard</title>
  <style>
    :root {{ --bg:#f4f6f8; --panel:#fff; --ink:#18212f; --muted:#667085; --line:#d8dee8; --ok:#117a45; --warn:#a16207; --fail:#b42318; --neutral:#64748b; --accent:#1d4ed8; }}
    body {{ margin:0; font-family:Segoe UI,Arial,sans-serif; background:var(--bg); color:var(--ink); }}
    header {{ padding:22px 30px; background:#172033; color:white; display:grid; grid-template-columns:1fr auto; gap:20px; align-items:end; }}
    h1 {{ margin:0 0 4px; font-size:24px; }} header p {{ margin:0; color:#cbd5e1; }} .readonly {{ margin-top:8px; color:#e2e8f0; font-size:13px; }}
    main {{ padding:22px 30px; display:grid; grid-template-columns:repeat(12,1fr); gap:16px; }}
    .summary {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:10px; }}
    .summary-item {{ border:1px solid var(--line); border-radius:8px; padding:10px; background:#f8fafc; }}
    .summary-item strong {{ display:block; color:var(--muted); font-size:12px; margin-bottom:6px; }}
    section {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:16px; overflow:auto; }}
    .span-4 {{ grid-column:span 4; }} .span-6 {{ grid-column:span 6; }} .span-8 {{ grid-column:span 8; }} .span-12 {{ grid-column:1/-1; }}
    h2 {{ margin:0 0 12px; font-size:17px; }} h3 {{ margin:10px 0 8px; font-size:14px; }}
    table {{ width:100%; border-collapse:collapse; font-size:13px; }} th,td {{ text-align:left; border-bottom:1px solid var(--line); padding:7px 6px; vertical-align:top; }} th {{ color:var(--muted); width:160px; }}
    .badge {{ display:inline-block; padding:2px 9px; border-radius:999px; color:white; font-size:12px; min-width:48px; text-align:center; }} .ready,.success,.ok,.supported,.verified,.configured {{ background:var(--ok); }} .warn,.pending {{ background:var(--warn); }} .fail,.error,.missing,.miss {{ background:var(--fail); }} .neutral,.no-record,.n-a,.unknown {{ background:var(--neutral); }}
    .visuals {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; }} .imagebox {{ min-height:190px; display:flex; align-items:center; justify-content:center; border:1px dashed var(--line); border-radius:8px; background:#f8fafc; color:var(--muted); text-align:center; }} .imagebox img {{ max-width:100%; max-height:260px; border-radius:6px; }}
    .commands {{ display:grid; gap:8px; }} .cmd {{ display:grid; grid-template-columns:1fr auto; gap:8px; align-items:center; }} code,pre {{ background:#111827; color:#e5e7eb; border-radius:6px; }} code {{ padding:6px 8px; display:block; overflow:auto; }} button {{ border:1px solid var(--line); background:white; border-radius:6px; padding:6px 10px; cursor:pointer; }} button:hover {{ border-color:var(--accent); color:var(--accent); }}
    .note-list {{ margin:10px 0 0; color:var(--muted); font-size:13px; }}
    details {{ margin-top:8px; }} summary {{ cursor:pointer; color:var(--accent); font-weight:600; }}
    @media (max-width:900px) {{ .span-4,.span-6,.span-8 {{ grid-column:1/-1; }} header {{ display:block; }} .visuals {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
<header><div><h1>Embedded Board Dashboard</h1><p id='workspace'></p><p class='readonly'>Read-only page. It will not build, flash, debug, erase, or reset hardware.</p></div><div id='refresh'></div></header>
<main>
  <section class='span-12'><h2>Summary</h2><div id='summary' class='summary'></div></section>
  <section class='span-4'><h2>Current Board</h2><div id='current'></div></section>
  <section class='span-8'><h2>Board Visuals</h2><div class='visuals'><div><h3>Board Photo</h3><div id='boardPhoto' class='imagebox'></div></div><div><h3>Pinout</h3><div id='pinout' class='imagebox'></div></div></div></section>
  <section class='span-4'><h2>Hardware Specs</h2><div id='hardware'></div></section>
  <section class='span-4'><h2>Key Pins</h2><div id='pins'></div></section>
  <section class='span-4'><h2>Demo Status</h2><div id='demo'></div></section>
  <section class='span-12'><h2>Wiring / Connection</h2><div id='wiring'></div><p class='note-list'>GND must be common. Do not connect 5V to 3.3V. BOOT0 = 0 boots from Flash.</p></section>
  <section class='span-6'><h2>Operation Status</h2><div id='ops'></div></section>
  <section class='span-6'><h2>Build Artifacts Summary</h2><div id='artifacts'></div></section>
  <section class='span-6'><h2>Flash Configuration</h2><div id='flash'></div></section>
  <section class='span-6'><h2>Debug Configuration</h2><div id='debug'></div></section>
  <section class='span-12'><h2>Recent Operations</h2><div id='history'></div></section>
  <section class='span-12'><h2>Advanced</h2><details><summary>Quick Commands</summary><div id='commands' class='commands'></div></details><details><summary>Environment Details</summary><div id='tools'></div></details><details><summary>System Events</summary><div id='systemEvents'></div></details></section>
</main>
<script>
let DATA = {initial};
function esc(v) {{ return String(v ?? '-').replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c])); }}
function badge(v) {{ let text=String(v ?? 'n/a'); let c=text.toLowerCase().replaceAll(' ','-').replaceAll('/','-'); if (c === 'n/a') c='n-a'; return `<span class="badge ${{c}}">${{esc(text)}}</span>`; }}
function table(rows) {{ return '<table>' + rows.map(r => `<tr><th>${{esc(r[0])}}</th><td>${{r[1]}}</td></tr>`).join('') + '</table>'; }}
function imageBox(info) {{ if (info && info.exists) {{ const src=(info.dashboard_relative || info.resolved).replaceAll('\\\\','/'); return `<a href="${{esc(src)}}" target="_blank"><img src="${{esc(src)}}" alt="board image"></a>`; }} return esc(info ? info.placeholder : 'image not available'); }}
function rowsFromObject(obj) {{ return Object.entries(obj || {{}}).map(([k,v]) => [k.replaceAll('_',' '), typeof v === 'object' ? esc(v.pin || v.value || JSON.stringify(v)) + (v.note ? '<br>' + esc(v.note) : '') : esc(v)]); }}
function historyTable(rows) {{ if (!rows || rows.length === 0) return 'No recent record'; return '<table><tr><th>Time</th><th>Action</th><th>Board</th><th>Result</th><th>Summary</th></tr>' + rows.map(h => `<tr><td>${{esc(h.time)}}</td><td>${{esc(h.action)}}</td><td>${{esc(h.board)}}</td><td>${{badge(h.result)}}</td><td>${{esc(h.summary)}}</td></tr>`).join('') + '</table>'; }}
function render(data) {{
  document.getElementById('workspace').innerHTML = 'Workspace: ' + esc(data.workspace_root);
  document.getElementById('refresh').innerHTML = 'Last refresh: ' + esc(data.generated_at);
  const c=data.current, b=data.board, r=data.readiness, s=data.summary_bar;
  document.getElementById('summary').innerHTML = [
    ['Board', esc(s.board)],
    ['Readiness', badge(s.readiness)],
    ['Build', badge(s.build_status)],
    ['Flash Dry Run', badge(s.flash_dry_run_status)],
    ['Real Flash Recent', badge(s.real_flash_recent)],
    ['CLI Debug Capability', badge(s.command_line_debug_capability)],
    ['VS Code GUI debug', badge(s.vscode_gui_debug_status)],
    ['Artifacts', esc(s.artifacts_summary)],
    ['Last refresh', esc(s.last_refresh_time)]
  ].map(x => `<div class="summary-item"><strong>${{x[0]}}</strong>${{x[1]}}</div>`).join('');
  document.getElementById('current').innerHTML = table([['Board Name', esc(b.name)], ['Board ID', esc(b.id)], ['Vendor', esc(b.vendor)], ['Family', esc(b.family)], ['MCU', esc(b.mcu)], ['CPU', esc(b.cpu)], ['Backend', esc(c.backend)], ['Build Type', esc(c.build_type)], ['Generator', esc(c.generator)], ['Readiness', badge(r.state) + ' ' + esc(r.summary)]]);
  document.getElementById('boardPhoto').innerHTML = imageBox(data.images.board_photo);
  document.getElementById('pinout').innerHTML = imageBox(data.images.pinout);
  document.getElementById('hardware').innerHTML = table(rowsFromObject(data.hardware));
  document.getElementById('pins').innerHTML = table(rowsFromObject(data.key_pins));
  document.getElementById('demo').innerHTML = table([['Demo', esc(data.demo.name)], ['Status', badge(data.demo.status)], ['LED Pin', esc(data.demo.led_pin)], ['LED Polarity', esc(data.demo.led_polarity)], ['Note', esc(data.demo.note)]]);
  document.getElementById('wiring').innerHTML = '<table><tr><th>Probe / Signal</th><th>Board</th><th>Note</th></tr>' + (data.wiring || []).map(w => `<tr><td>${{esc(w.probe)}}</td><td>${{esc(w.board)}}</td><td>${{esc(w.note || '')}}</td></tr>`).join('') + '</table>';
  document.getElementById('ops').innerHTML = table(Object.entries(data.operation_status).map(([k,v]) => [k.replaceAll('_',' '), `${{badge(v.result)}} ${{esc(v.time)}}<br>${{esc(v.summary)}}`]));
  const totalSize = data.artifacts.reduce((n,a) => n + (a.exists ? Number(a.size || 0) : 0), 0);
  const readyArtifacts = data.artifacts.every(a => a.exists);
  document.getElementById('artifacts').innerHTML = '<table><tr><th>File</th><th>Status</th><th>Size</th><th>Modified</th></tr>' + data.artifacts.map(a => `<tr><td>${{esc(a.name)}}</td><td>${{badge(a.exists ? 'ok' : 'missing')}}</td><td>${{esc(a.size || '-')}}</td><td>${{esc(a.mtime || '-')}}</td></tr>`).join('') + `</table><p class="note-list">Total artifact size: ${{totalSize}} bytes. Firmware ready: ${{readyArtifacts ? 'yes' : 'no'}}.</p>`;
  document.getElementById('commands').innerHTML = data.common_commands.map(cmd => `<div class="cmd"><code>${{esc(cmd)}}</code><button onclick="navigator.clipboard.writeText(${{JSON.stringify(cmd)}})">Copy</button></div>`).join('');
  document.getElementById('flash').innerHTML = table([['method', esc(data.flash.method)], ['interface', esc(data.flash.interface)], ['target', esc(data.flash.target)], ['artifact', esc(data.flash.artifact)], ['dry-run command', '<div class="cmd"><code>'+esc(data.flash.dry_run_command)+'</code><button onclick="navigator.clipboard.writeText('+JSON.stringify(data.flash.dry_run_command)+')">Copy</button></div>']]);
  document.getElementById('debug').innerHTML = table([['debug-server command', '<code>'+esc(data.debug.debug_server_command)+'</code>'], ['debug command', '<code>'+esc(data.debug.debug_command)+'</code>'], ['GDB', esc(data.debug.gdb)], ['OpenOCD', esc(data.debug.openocd)], ['Command-line GDB', badge(data.debug.cli_status)], ['VS Code Cortex-Debug', badge(data.debug.vscode_status)], ['note', esc(data.debug.note)]]);
  document.getElementById('history').innerHTML = historyTable(data.history);
  document.getElementById('systemEvents').innerHTML = historyTable(data.system_events);
  document.getElementById('tools').innerHTML = '<table><tr><th>Status</th><th>Tool</th><th>Version</th><th>Path</th></tr>' + data.tools.map(t => `<tr><td>${{badge(t.status)}}</td><td>${{esc(t.name)}}</td><td>${{esc(t.version)}}</td><td>${{esc(t.path)}}</td></tr>`).join('') + '</table>';
}}
async function refresh() {{ try {{ const res = await fetch('status.json?ts=' + Date.now()); if (res.ok) {{ DATA = await res.json(); render(DATA); }} }} catch(e) {{ }} }}
render(DATA); setInterval(refresh, 2000);
</script>
</body></html>
"""


def render_dashboard() -> Path:
    _, data = write_dashboard_status_json()
    out_dir = dashboard_dir()
    out_file = out_dir / "index.html"
    out_file.write_text(_html(data), encoding="utf-8")
    return out_file


def dashboard(open_browser: bool = False) -> None:
    record_operation("dashboard", "success", "generated static dashboard")
    out_file = render_dashboard()
    print(f"Dashboard written to: {out_file}")
    print(f"Status JSON written to: {status_path()}")
    if open_browser:
        webbrowser.open(out_file.resolve().as_uri())
        print("Open requested in the default browser.")

