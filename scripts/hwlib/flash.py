from __future__ import annotations

import shutil
from pathlib import Path

from .boards import find_board
from .config import load_current
from .paths import project_root, rel_to_root
from .process import CommandError, run


def _quote_for_display(arg: str) -> str:
    if any(ch.isspace() for ch in arg):
        return f'"{arg}"'
    return arg


def _command_display(args: list[str]) -> str:
    return " ".join(_quote_for_display(arg) for arg in args)


def _require_current() -> dict[str, str]:
    current = load_current()
    if current is None:
        raise RuntimeError("Project is not configured. Run: python scripts/hw.py configure --board stm32f103_bluepill --build-type Debug --generator Ninja --non-interactive")
    return {str(k): str(v) for k, v in current.items()}


def _artifact_path(current: dict[str, str]) -> Path:
    board = current.get("board", "")
    build_dir = rel_to_root(current["build_dir"])
    return build_dir / f"{board}.elf"


def _tcl_braced_path(path: Path) -> str:
    # OpenOCD passes -c text through Tcl, where Windows backslashes are escapes.
    # Use a resolved POSIX-style path and Tcl braces so spaces remain safe.
    return "{" + path.resolve().as_posix() + "}"


def openocd_command(current: dict[str, str]) -> list[str]:
    board_id = current.get("board", "")
    backend = current.get("backend", "")
    if board_id != "stm32f103_bluepill" or backend != "cortex_m":
        raise RuntimeError("Flash is currently supported only for board=stm32f103_bluepill with backend=cortex_m")

    board = find_board(board_id)
    flash_cfg = board.get("flash")
    if not isinstance(flash_cfg, dict) or flash_cfg.get("method") != "openocd":
        raise RuntimeError(f"Board {board_id} does not define an OpenOCD flash configuration")

    artifact = _artifact_path(current)
    if not artifact.exists():
        raise RuntimeError(f"ELF artifact not found: {artifact}. Run: python scripts/hw.py build")

    interface = str(flash_cfg.get("interface", "interface/stlink.cfg"))
    target = str(flash_cfg.get("target", "target/stm32f1x.cfg"))
    return [
        "openocd",
        "-f", interface,
        "-f", target,
        "-c", f"program {_tcl_braced_path(artifact)} verify reset exit",
    ]


def flash(dry_run: bool = False) -> None:
    current = _require_current()
    args = openocd_command(current)
    print("OpenOCD command:")
    print(_command_display(args))

    if dry_run:
        print("Dry run only: OpenOCD was not executed and no hardware was touched.")
        if shutil.which("openocd") is None:
            print("WARN: openocd was not found in PATH. Install OpenOCD and add its bin directory to PATH before real flashing.")
        return

    if shutil.which("openocd") is None:
        raise RuntimeError("openocd not found in PATH. Install OpenOCD to a non-C-drive path such as E:\\Tools\\openocd or E:\\EmbeddedTools\\openocd, then add the directory containing openocd.exe to PATH.")

    print()
    print("This will write the firmware ELF to the target board Flash using OpenOCD.")
    print("Make sure the correct STM32F103 BluePill board and ST-Link are connected.")
    answer = input("Type yes to continue: ").strip()
    if answer != "yes":
        print("Flash cancelled.")
        return

    try:
        run(args, cwd=project_root(), step="OpenOCD flash")
    except CommandError as exc:
        raise RuntimeError(
            "OpenOCD flash failed. Review the OpenOCD output above. Common causes: ST-Link not detected, target voltage not detected, access denied, wrong target config, or BOOT0/BOOT1/reset state issues."
        ) from exc
