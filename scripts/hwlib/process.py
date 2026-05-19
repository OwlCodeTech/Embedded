from __future__ import annotations

import subprocess
from pathlib import Path


class CommandError(RuntimeError):
    def __init__(self, args: list[str], returncode: int, step: str | None = None):
        self.args_list = args
        self.returncode = returncode
        self.step = step
        label = f"{step} failed" if step else "Command failed"
        super().__init__(f"{label} with exit code {returncode}: {' '.join(args)}")


def run(args: list[str], cwd: Path | None = None, check: bool = True, step: str | None = None) -> subprocess.CompletedProcess[str]:
    print("$ " + " ".join(args), flush=True)
    result = subprocess.run(args, cwd=cwd, text=True, check=False)
    if check and result.returncode != 0:
        raise CommandError(args, result.returncode, step)
    return result


def capture(args: list[str]) -> tuple[int, str]:
    try:
        result = subprocess.run(args, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
        return result.returncode, result.stdout.strip()
    except OSError as exc:
        return 127, str(exc)

