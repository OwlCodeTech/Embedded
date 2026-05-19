from __future__ import annotations

import argparse
import sys

from . import cmake as cmake_cmds
from .boards import list_boards
from .dashboard import dashboard as dashboard_cmd
from .dashboard_live import dashboard_live
from .debug import debug as debug_cmd
from .debug import debug_server as debug_server_cmd
from .doctor import run_doctor
from .flash import flash as flash_cmd
from .status import print_status, record_operation


def _cmd_list_boards(_args: argparse.Namespace) -> int:
    boards = list_boards()
    if not boards:
        print("No board profiles found in boards/examples")
        return 1
    for board in boards:
        board_id = board.get("id", "unknown")
        name = board.get("name", board_id)
        backend = board.get("backend", "unknown")
        description = board.get("description", "")
        print(f"{board_id:24} backend={backend:10} {name}")
        if description:
            print(f"{'':24} {description}")
    return 0


def _cmd_configure(args: argparse.Namespace) -> int:
    cmake_cmds.configure(board=args.board, build_type=args.build_type, generator=args.generator, interactive=not args.non_interactive)
    return 0


def _run_action(action, action_name: str | None = None, record: bool = True) -> int:
    try:
        action()
        if record and action_name:
            record_operation(action_name, "success", f"{action_name} completed")
        return 0
    except Exception as exc:
        if record and action_name:
            record_operation(action_name, "fail", str(exc))
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="hw.py", description="Hardware template command entry")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor", help="Check local development tools").set_defaults(func=lambda args: run_doctor())
    sub.add_parser("list-boards", help="List available board profiles").set_defaults(func=_cmd_list_boards)
    sub.add_parser("status", help="Read and print current project status").set_defaults(func=lambda args: _run_action(print_status, "status"))

    dashboard = sub.add_parser("dashboard", help="Generate a static local HTML status dashboard")
    dashboard.add_argument("--open", action="store_true", help="Open the generated dashboard in the default browser")
    dashboard.set_defaults(func=lambda args: _run_action(lambda: dashboard_cmd(open_browser=args.open), record=False))

    live = sub.add_parser("dashboard-live", help="Serve the local dashboard with live status.json refresh")
    live.add_argument("--port", type=int, default=8765, help="Local HTTP port, default 8765")
    live.set_defaults(func=lambda args: _run_action(lambda: dashboard_live(port=args.port), record=False))

    configure = sub.add_parser("configure", help="Configure the current board selection")
    configure.add_argument("--board", default=None, help="Board profile id, for example native or stm32f103_bluepill")
    configure.add_argument("--build-type", choices=cmake_cmds.BUILD_TYPES, help="CMake build type")
    configure.add_argument("--generator", choices=cmake_cmds.GENERATORS, help="CMake generator")
    configure.add_argument("--non-interactive", action="store_true", help="Use defaults unless options are provided")
    configure.set_defaults(func=_cmd_configure)

    flash = sub.add_parser("flash", help="Flash current firmware board with safety confirmation")
    flash.add_argument("--dry-run", action="store_true", help="Print the OpenOCD command without executing it")
    flash.set_defaults(func=lambda args: _run_action(lambda: flash_cmd(dry_run=args.dry_run), "flash-dry-run" if args.dry_run else "flash"))

    sub.add_parser("debug-server", help="Start OpenOCD GDB server in the foreground").set_defaults(func=lambda args: _run_action(debug_server_cmd, "debug-server"))
    sub.add_parser("debug", help="Start arm-none-eabi-gdb and connect to localhost:3333").set_defaults(func=lambda args: _run_action(debug_cmd, "debug"))

    sub.add_parser("build", help="Configure and build the current selection").set_defaults(func=lambda args: _run_action(cmake_cmds.build, "build"))
    sub.add_parser("clean", help="Remove the current build directory only").set_defaults(func=lambda args: _run_action(cmake_cmds.clean, "clean"))
    sub.add_parser("rebuild", help="Clean and build").set_defaults(func=lambda args: _run_action(cmake_cmds.rebuild, "rebuild"))
    sub.add_parser("size", help="Show native executable size or Cortex-M firmware size").set_defaults(func=lambda args: _run_action(cmake_cmds.size, "size"))
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))
