from __future__ import annotations

from pathlib import Path
from typing import Any

from .config import read_simple_yaml
from .paths import project_root


def examples_dir() -> Path:
    return project_root() / "boards" / "examples"


def list_boards() -> list[dict[str, Any]]:
    boards: list[dict[str, Any]] = []
    for path in sorted(examples_dir().glob("*.yaml")):
        data = read_simple_yaml(path)
        data.setdefault("id", path.stem)
        data["profile"] = path.as_posix()
        boards.append(data)
    return boards


def board_ids() -> list[str]:
    return [str(board.get("id")) for board in list_boards()]


def find_board(board_id: str) -> dict[str, Any]:
    for board in list_boards():
        if board.get("id") == board_id:
            return board
    known = ", ".join(board_ids()) or "none"
    raise KeyError(f"Unknown board: {board_id}. Known boards: {known}")
