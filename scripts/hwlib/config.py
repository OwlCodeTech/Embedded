from __future__ import annotations

from pathlib import Path
from typing import Any

from .paths import project_root


def _yaml_module():
    try:
        import yaml  # type: ignore
        return yaml
    except Exception:
        return None


def _parse_scalar(value: str) -> Any:
    value = value.strip()
    if value in {"", "null", "None"}:
        return None
    if value in {"true", "True"}:
        return True
    if value in {"false", "False"}:
        return False
    return value.strip('"\'')


def read_simple_yaml(path: Path) -> dict[str, Any]:
    yaml = _yaml_module()
    if yaml is not None:
        with path.open("r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}
        if not isinstance(data, dict):
            raise ValueError(f"YAML root must be a mapping: {path}")
        return data

    data: dict[str, Any] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or ":" not in stripped:
            continue
        key, value = stripped.split(":", 1)
        if key and not key.startswith("-"):
            data[key.strip()] = _parse_scalar(value)
    return data


def write_simple_yaml(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    yaml = _yaml_module()
    if yaml is not None:
        with path.open("w", encoding="utf-8") as fh:
            yaml.safe_dump(data, fh, sort_keys=False, allow_unicode=False)
        return

    lines = []
    for key, value in data.items():
        rendered = "null" if value is None else str(value)
        lines.append(f"{key}: {rendered}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def current_config_path() -> Path:
    return project_root() / ".build-config" / "current.yaml"


def load_current() -> dict[str, Any] | None:
    path = current_config_path()
    if not path.exists():
        return None
    return read_simple_yaml(path)


def save_current(data: dict[str, Any]) -> Path:
    path = current_config_path()
    write_simple_yaml(path, data)
    return path


def generator_slug(generator: str) -> str:
    return "".join(ch if ch.isalnum() else "_" for ch in generator).strip("_")


def build_dir_for(board: str, build_type: str, generator: str = "Ninja") -> str:
    return f"build/{board}/{generator_slug(generator)}/{build_type}"


def make_current(board_profile: dict[str, Any], build_type: str = "Debug", generator: str = "Ninja") -> dict[str, Any]:
    board = str(board_profile.get("id", "native"))
    current: dict[str, Any] = {
        "board": board,
        "backend": str(board_profile.get("backend", "native")),
        "build_type": build_type,
        "generator": generator,
        "build_dir": build_dir_for(board, build_type, generator),
    }
    extra_keys = [
        "cmake_toolchain_file",
        "cpu",
        "fpu",
        "float_abi",
        "startup_file",
        "linker_script",
        "size_tool",
    ]
    if current["backend"] != "native":
        extra_keys.insert(0, "toolchain")
    for key in extra_keys:
        if key in board_profile and board_profile[key] is not None:
            current[key] = board_profile[key]
    return current


def default_current() -> dict[str, Any]:
    return make_current({"id": "native", "backend": "native"}, "Debug", "Ninja")

