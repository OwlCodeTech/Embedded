from __future__ import annotations

import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from .boards import find_board
from .config import load_current
from .paths import project_root, rel_to_root
from .process import capture


TOOLS = [
    ("python", [sys.executable, "--version"]),
    ("cmake", ["cmake", "--version"]),
    ("ninja", ["ninja", "--version"]),
    ("gcc", ["gcc", "--version"]),
    ("g++", ["g++", "--version"]),
    ("arm-none-eabi-gcc", ["arm-none-eabi-gcc", "--version"]),
    ("arm-none-eabi-size", ["arm-none-eabi-size", "--version"]),
    ("arm-none-eabi-gdb", ["arm-none-eabi-gdb", "--version"]),
    ("openocd", ["openocd", "--version"]),
]
HISTORY_LIMIT = 20
IMAGE_EXTENSIONS = {
    "board_photo": [".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".svg"],
    "pinout": [".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".svg"],
}


def report_dir() -> Path:
    path = project_root() / "reports" / "dashboard"
    path.mkdir(parents=True, exist_ok=True)
    return path


def history_path() -> Path:
    return report_dir() / "history.json"


def status_path() -> Path:
    return report_dir() / "status.json"


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def current_board_id() -> str:
    current = load_current()
    if isinstance(current, dict):
        return str(current.get("board", "unknown"))
    return "unknown"


IMPORTANT_HISTORY_ACTIONS = {"configure", "build", "size", "flash-dry-run", "flash", "debug-server", "debug", "dashboard-live"}
BOARD_OPERATION_ACTIONS = {"configure", "build", "size", "flash-dry-run", "flash", "debug-server", "debug"}


def load_history() -> list[dict[str, Any]]:
    path = history_path()
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            return []
        return [row for row in data if row.get("action") in IMPORTANT_HISTORY_ACTIONS]
    except Exception:
        return []


def save_history(rows: list[dict[str, Any]]) -> None:
    filtered = []
    dashboard_live_seen = False
    for row in rows:
        action = row.get("action")
        if action not in IMPORTANT_HISTORY_ACTIONS:
            continue
        if action == "dashboard-live":
            if dashboard_live_seen:
                continue
            dashboard_live_seen = True
        filtered.append(row)
    history_path().write_text(json.dumps(filtered[:HISTORY_LIMIT], indent=2), encoding="utf-8")


def record_operation(action: str, result: str, summary: str, board: str | None = None) -> None:
    if action not in IMPORTANT_HISTORY_ACTIONS:
        return
    row = {
        "time": _now(),
        "action": action,
        "board": board or current_board_id(),
        "result": result,
        "summary": summary,
    }
    save_history([row] + load_history())


def command_display(args: list[str]) -> str:
    return " ".join(f'"{arg}"' if any(ch.isspace() for ch in arg) else arg for arg in args)


def _first_line(output: str) -> str:
    return output.splitlines()[0] if output else ""


def tool_status() -> list[dict[str, str]]:
    rows = []
    for name, version_args in TOOLS:
        exe = sys.executable if name == "python" else shutil.which(name)
        if not exe:
            rows.append({"name": name, "status": "WARN", "path": "not found", "version": ""})
            continue
        code, output = capture(version_args)
        rows.append({"name": name, "status": "OK" if code == 0 else "WARN", "path": str(exe), "version": _first_line(output)})
    return rows


def _file_info(path: Path) -> dict[str, Any]:
    exists = path.exists()
    stat = path.stat() if exists else None
    return {
        "name": path.name,
        "path": str(path),
        "exists": exists,
        "size": stat.st_size if stat else None,
        "mtime": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S") if stat else None,
    }


def artifact_rows(current: dict[str, str]) -> list[dict[str, Any]]:
    build_dir = rel_to_root(current.get("build_dir", "build/unknown"))
    backend = current.get("backend", "")
    board = current.get("board", "")
    if backend == "native":
        executable = "embedded_native.exe" if os.name == "nt" else "embedded_native"
        return [_file_info(build_dir / executable)]
    if backend == "cortex_m":
        return [_file_info(build_dir / f"{board}.{ext}") for ext in ["elf", "bin", "hex", "map"]]
    return []


def _tcl_braced_posix(path: Path) -> str:
    return "{" + path.resolve().as_posix() + "}"


def flash_info(current: dict[str, str], board: dict[str, Any]) -> dict[str, str]:
    flash_cfg = board.get("flash") if isinstance(board, dict) else None
    if not isinstance(flash_cfg, dict):
        return {}
    artifact = rel_to_root(current.get("build_dir", "build/unknown")) / f"{current.get('board', 'firmware')}.elf"
    interface = str(flash_cfg.get("interface", ""))
    target = str(flash_cfg.get("target", ""))
    command = ["openocd", "-f", interface, "-f", target, "-c", f"program {_tcl_braced_posix(artifact)} verify reset exit"]
    return {"method": str(flash_cfg.get("method", "")), "interface": interface, "target": target, "artifact": str(flash_cfg.get("artifact", "")), "dry_run_command": command_display(command)}


def debug_info(current: dict[str, str], board: dict[str, Any]) -> dict[str, str]:
    if current.get("backend") != "cortex_m":
        return {
            "debug_server_command": "",
            "debug_command": "",
            "gdb": "",
            "openocd": "",
            "cli_status": "n/a",
            "vscode_status": "n/a",
            "note": "Debug is not applicable to the native backend.",
        }
    flash_cfg = board.get("flash") if isinstance(board, dict) else None
    interface = "interface/stlink.cfg"
    target = "target/stm32f1x.cfg"
    if isinstance(flash_cfg, dict):
        interface = str(flash_cfg.get("interface", interface))
        target = str(flash_cfg.get("target", target))
    elf = rel_to_root(current.get("build_dir", "build/unknown")) / f"{current.get('board', 'firmware')}.elf"
    return {
        "debug_server_command": command_display(["openocd", "-f", interface, "-f", target]),
        "debug_command": command_display(["arm-none-eabi-gdb", str(elf), "-ex", "target remote localhost:3333", "-ex", "monitor reset halt", "-ex", "break main", "-ex", "continue"]),
        "gdb": "arm-none-eabi-gdb",
        "openocd": "openocd",
        "cli_status": "supported",
        "vscode_status": "configured",
        "note": "Flash and debug remain separate operations; debug does not load firmware.",
    }


def image_info(board: dict[str, Any]) -> dict[str, dict[str, Any]]:
    images = board.get("images") if isinstance(board, dict) else None
    result: dict[str, dict[str, Any]] = {}
    for key, label in [("board_photo", "board image not available"), ("pinout", "pinout image not available")]:
        rel = images.get(key) if isinstance(images, dict) else None
        configured = str(rel or "")
        configured_path = rel_to_root(configured) if configured else None
        resolved_path = _resolve_image(configured_path, key) if configured_path else None
        resolved = project_root_relative(resolved_path) if resolved_path else ""
        result[key] = {
            "configured": configured,
            "resolved": resolved,
            "path": str(resolved_path) if resolved_path else "",
            "relative": resolved,
            "exists": bool(resolved_path and resolved_path.exists()),
            "placeholder": label,
        }
    return result


def project_root_relative(path: Path) -> str:
    try:
        return path.relative_to(project_root()).as_posix()
    except ValueError:
        return path.as_posix()


def _resolve_image(configured_path: Path, image_key: str) -> Path | None:
    candidates: list[Path] = []
    if configured_path.suffix:
        candidates.append(configured_path)
        base = configured_path.with_suffix("")
    else:
        base = configured_path
    for ext in IMAGE_EXTENSIONS.get(image_key, IMAGE_EXTENSIONS["board_photo"]):
        candidates.extend([base.with_suffix(ext), base.with_suffix(ext.upper())])
    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            return candidate
    return _case_insensitive_image_match(candidates)


def _case_insensitive_image_match(candidates: list[Path]) -> Path | None:
    for candidate in candidates:
        parent = candidate.parent
        if not parent.exists() or not parent.is_dir():
            continue
        expected = candidate.name.lower()
        for child in parent.iterdir():
            if child.is_file() and child.name.lower() == expected:
                return child
    return None


def readiness(current: dict[str, str], tools: list[dict[str, str]], artifacts: list[dict[str, Any]]) -> dict[str, Any]:
    required = ["cmake", "ninja"]
    if current.get("backend") == "cortex_m":
        required += ["arm-none-eabi-gcc", "arm-none-eabi-size", "arm-none-eabi-gdb", "openocd"]
    ok_tools = {tool["name"] for tool in tools if tool["status"] == "OK"}
    missing_tools = [tool for tool in required if tool not in ok_tools]
    missing_artifacts = [item["name"] for item in artifacts if not item["exists"]]
    state = "ready" if not missing_tools and not missing_artifacts else "warn"
    summary = "Ready for configured workflow" if state == "ready" else "Missing: " + ", ".join(missing_tools + missing_artifacts)
    return {"state": state, "summary": summary, "missing_tools": missing_tools, "missing_artifacts": missing_artifacts}


def operation_status(current: dict[str, str], tools: list[dict[str, str]], history: list[dict[str, Any]]) -> dict[str, dict[str, str]]:
    board_id = current.get("board", "")

    def latest(*names: str) -> dict[str, str]:
        for row in history:
            if row.get("board") == board_id and row.get("action") in names:
                return {"result": str(row.get("result", "warn")), "time": str(row.get("time", "-")), "summary": str(row.get("summary", "-"))}
        return {"result": "no record", "time": "-", "summary": "no recent record"}
    last_error = next((row for row in history if row.get("board") == board_id and row.get("result") == "fail"), None)
    is_cortex_m = current.get("backend") == "cortex_m"
    ok_tools = {tool["name"] for tool in tools if tool["status"] == "OK"}
    cli_tools_ready = {"openocd", "arm-none-eabi-gdb"}.issubset(ok_tools)
    cli_capability = (
        {"result": "supported", "time": "-", "summary": "OpenOCD and arm-none-eabi-gdb are available"}
        if is_cortex_m and cli_tools_ready
        else {"result": "warn", "time": "-", "summary": "OpenOCD or arm-none-eabi-gdb is missing"}
        if is_cortex_m
        else {"result": "n/a", "time": "-", "summary": "not applicable to native backend"}
    )
    vscode_capability = (
        {"result": "configured", "time": "-", "summary": "Cortex-Debug launch configuration is available"}
        if is_cortex_m
        else {"result": "n/a", "time": "-", "summary": "not applicable to native backend"}
    )
    return {
        "last_build": latest("build"),
        "last_flash_dry_run": latest("flash-dry-run"),
        "last_real_flash": latest("flash"),
        "command_line_debug_capability": cli_capability,
        "command_line_debug_recent": latest("debug", "debug-server"),
        "vscode_gui_debug": vscode_capability,
        "last_status_refresh": {"result": "success", "time": _now(), "summary": "status collected"},
        "last_error": {"result": "fail", "time": str(last_error.get("time")), "summary": str(last_error.get("summary"))} if last_error else {"result": "success", "time": "-", "summary": "no recent errors"},
    }


def board_history(history: list[dict[str, Any]], board_id: str) -> list[dict[str, Any]]:
    return [
        row
        for row in history
        if row.get("board") == board_id
        and (row.get("action") in BOARD_OPERATION_ACTIONS or row.get("result") == "fail")
    ]


def system_events(history: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [row for row in history if row.get("action") == "dashboard-live"][:1]


def collect_status() -> dict[str, Any]:
    current = load_current()
    if current is None:
        raise RuntimeError("Project is not configured. Run: python scripts/hw.py configure --board native --build-type Debug --generator Ninja --non-interactive")
    current = {str(k): str(v) for k, v in current.items()}
    board = find_board(current.get("board", "native"))
    tools = tool_status()
    artifacts = artifact_rows(current)
    history = load_history()
    ops = operation_status(current, tools, history)
    artifact_count = sum(1 for item in artifacts if item["exists"])
    ready = readiness(current, tools, artifacts)
    summary_bar = {
        "board": board.get("name") or current.get("board", "-"),
        "readiness": ready["state"],
        "build_status": ops["last_build"]["result"],
        "flash_dry_run_status": ops["last_flash_dry_run"]["result"],
        "real_flash_recent": ops["last_real_flash"]["result"],
        "command_line_debug_capability": ops["command_line_debug_capability"]["result"],
        "vscode_gui_debug_status": ops["vscode_gui_debug"]["result"],
        "artifacts_summary": f"{artifact_count}/{len(artifacts)} present",
        "last_refresh_time": _now(),
    }
    return {
        "generated_at": _now(),
        "workspace_root": str(project_root()),
        "current": current,
        "board": board,
        "hardware": board.get("hardware", {}),
        "key_pins": board.get("key_pins", {}),
        "wiring": board.get("wiring", []),
        "demo": board.get("demo", {}),
        "images": image_info(board),
        "tools": tools,
        "tool_summary": {tool["name"]: tool["status"] for tool in tools},
        "artifacts": artifacts,
        "flash": flash_info(current, board),
        "debug": debug_info(current, board),
        "readiness": ready,
        "summary_bar": summary_bar,
        "operation_status": ops,
        "history": board_history(history, current.get("board", "")),
        "system_events": system_events(history),
        "common_commands": [
            "python scripts/hw.py configure --board native --build-type Debug --generator Ninja --non-interactive",
            "python scripts/hw.py configure --board stm32f103_bluepill --build-type Debug --generator Ninja --non-interactive",
            "python scripts/hw.py build",
            "python scripts/hw.py size",
            "python scripts/hw.py flash --dry-run",
            "python scripts/hw.py flash",
            "python scripts/hw.py debug-server",
            "python scripts/hw.py debug",
            "python scripts/hw.py status",
            "python scripts/hw.py dashboard",
            "python scripts/hw.py dashboard-live",
        ],
    }


def write_status_json() -> Path:
    path = status_path()
    save_history(load_history())
    path.write_text(json.dumps(collect_status(), indent=2), encoding="utf-8")
    return path


def _print_kv(title: str, rows: list[tuple[str, Any]]) -> None:
    print(); print(title); print("-" * len(title))
    for key, value in rows:
        print(f"{key:22} {value if value not in [None, ''] else '-'}")


def print_status() -> None:
    data = collect_status()
    current = data["current"]; board = data["board"]
    _print_kv("Current Board", [("board", current.get("board")), ("name", board.get("name")), ("backend", current.get("backend")), ("mcu", board.get("mcu")), ("cpu", board.get("cpu")), ("build_type", current.get("build_type")), ("generator", current.get("generator")), ("readiness", data["readiness"]["summary"])])
    _print_kv("Build Configuration", [("build_dir", current.get("build_dir")), ("toolchain", current.get("toolchain")), ("cmake_toolchain_file", current.get("cmake_toolchain_file")), ("startup_file", current.get("startup_file")), ("linker_script", current.get("linker_script"))])
    print(); print("Operation Status"); print("----------------")
    for name, row in data["operation_status"].items():
        print(f"{name:22} {row['result']:8} {row['time']:20} {row['summary']}")
    print(); print("Tool Summary"); print("------------")
    for tool in data["tools"]:
        print(f"{tool['status']:4} {tool['name']:20} {tool['version']}")
    print(); print("Build Artifacts"); print("---------------")
    for item in data["artifacts"]:
        state = "OK" if item["exists"] else "MISS"; size = item["size"] if item["size"] is not None else "-"; mtime = item["mtime"] or "-"
        print(f"{state:4} {item['name']:32} {size:>10} bytes  {mtime}")
    flash = data["flash"]
    if flash:
        _print_kv("Flash Configuration", [("method", flash.get("method")), ("interface", flash.get("interface")), ("target", flash.get("target")), ("artifact", flash.get("artifact")), ("dry-run command", flash.get("dry_run_command"))])
    debug = data["debug"]
    _print_kv("Debug Configuration", [("debug-server", debug.get("debug_server_command")), ("debug", debug.get("debug_command")), ("note", debug.get("note"))])
    print(); print("Common Commands"); print("---------------")
    for command in data["common_commands"]:
        print(command)
    write_status_json()
