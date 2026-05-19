from pathlib import Path


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def rel_to_root(value: str | Path) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path
    return project_root() / path


def as_posix_relative(path: Path) -> str:
    try:
        return path.relative_to(project_root()).as_posix()
    except ValueError:
        return path.as_posix()
