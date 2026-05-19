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


def _require_stm32_current() -> dict[str, str]:
    current = _require_current()
    if current.get("board") != "stm32f103_bluepill" or current.get("backend") != "cortex_m":
        raise RuntimeError("Debug is currently supported only for board=stm32f103_bluepill with backend=cortex_m")
    return current


def _board_openocd_config(board_id: str) -> tuple[str, str]:
    board = find_board(board_id)
    flash_cfg = board.get("flash")
    if not isinstance(flash_cfg, dict) or flash_cfg.get("method") != "openocd":
        raise RuntimeError(f"Board {board_id} does not define an OpenOCD configuration")
    return (
        str(flash_cfg.get("interface", "interface/stlink.cfg")),
        str(flash_cfg.get("target", "target/stm32f1x.cfg")),
    )


def _elf_path(current: dict[str, str]) -> Path:
    board = current.get("board", "")
    return rel_to_root(current["build_dir"]) / f"{board}.elf"


def debug_server() -> None:
    current = _require_stm32_current()
    if shutil.which("openocd") is None:
        raise RuntimeError("openocd not found in PATH. Install OpenOCD and add the directory containing openocd.exe to PATH.")

    interface, target = _board_openocd_config(current["board"])
    args = ["openocd", "-f", interface, "-f", target]
    print("OpenOCD debug server command:")
    print(_command_display(args))
    print("GDB server listening on localhost:3333 once OpenOCD finishes startup.")
    print("Open another terminal and run: python scripts/hw.py debug")
    print("This command stays in the foreground. Press Ctrl+C to stop OpenOCD.")

    try:
        run(args, cwd=project_root(), step="OpenOCD debug server")
    except CommandError as exc:
        raise RuntimeError("OpenOCD debug server failed. Review the OpenOCD output above; ST-Link may be disconnected or busy.") from exc


def debug() -> None:
    current = _require_stm32_current()
    if shutil.which("arm-none-eabi-gdb") is None:
        raise RuntimeError("arm-none-eabi-gdb not found in PATH. Add the official Arm GNU Toolchain bin directory to PATH.")

    elf = _elf_path(current)
    if not elf.exists():
        raise RuntimeError(f"ELF artifact not found: {elf}. Run: python scripts/hw.py build")

    args = [
        "arm-none-eabi-gdb",
        str(elf),
        "-ex", "target remote localhost:3333",
        "-ex", "monitor reset halt",
        "-ex", "break main",
        "-ex", "continue",
    ]
    print("GDB command:")
    print(_command_display(args))
    print("This command does not execute 'load', erase, or flash. It uses the firmware already programmed on the target.")
    print("If connection fails, start OpenOCD first in another terminal: python scripts/hw.py debug-server")

    try:
        run(args, cwd=project_root(), step="GDB debug")
    except CommandError as exc:
        raise RuntimeError("GDB debug failed. If localhost:3333 refused the connection, start python scripts/hw.py debug-server in another terminal first.") from exc
