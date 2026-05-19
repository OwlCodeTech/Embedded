from __future__ import annotations

import shutil
from pathlib import Path

from .boards import board_ids, find_board
from .config import default_current, load_current, make_current, save_current
from .paths import project_root, rel_to_root
from .process import CommandError, run


BUILD_TYPES = ["Debug", "Release", "RelWithDebInfo", "MinSizeRel"]
GENERATORS = ["Ninja", "MinGW Makefiles", "MSYS Makefiles", "NMake Makefiles", "Visual Studio 17 2022"]


def ensure_current(auto_configure: bool = False) -> dict[str, str]:
    current = load_current()
    if current is None:
        if not auto_configure:
            raise RuntimeError("Project is not configured. Run: python scripts/hw.py configure")
        current = default_current()
        save_current(current)
        print("No current configuration found; using native defaults: board=native build_type=Debug generator=Ninja")
    return {str(k): str(v) for k, v in current.items()}


def _choose(prompt: str, options: list[str], default: str) -> str:
    print(prompt)
    for index, option in enumerate(options, start=1):
        marker = " default" if option == default else ""
        print(f"  {index}. {option}{marker}")
    raw = input(f"Select [default: {default}]: ").strip()
    if not raw:
        return default
    if raw.isdigit():
        selected = int(raw)
        if 1 <= selected <= len(options):
            return options[selected - 1]
    if raw in options:
        return raw
    print(f"Unknown selection '{raw}', using default: {default}")
    return default


def configure(
    board: str | None = None,
    auto: bool = False,
    build_type: str | None = None,
    generator: str | None = None,
    interactive: bool = True,
) -> Path:
    selected_board = board or "native"
    selected_build_type = build_type or "Debug"
    selected_generator = generator or "Ninja"
    if interactive and not auto and board is None:
        selected_board = _choose("Board", board_ids(), "native")
    if interactive and not auto and build_type is None:
        selected_build_type = _choose("Build type", BUILD_TYPES, "Debug")
    if interactive and not auto and generator is None:
        selected_generator = _choose("CMake generator", GENERATORS, "Ninja")

    board_profile = find_board(selected_board)
    current = make_current(board_profile, selected_build_type, selected_generator)
    path = save_current(current)
    if auto:
        print("Configured native defaults.")
    else:
        print(f"Configured board: {current['board']}")
        print(f"Backend: {current['backend']}")
        print(f"Build type: {current['build_type']}")
        print(f"Generator: {current['generator']}")
    print(f"Wrote {path}")
    return path


def _append_if_present(args: list[str], current: dict[str, str], key: str, cmake_name: str) -> None:
    value = current.get(key)
    if value:
        args.append(f"-D{cmake_name}={value}")


def _read_cache_value(cache_path: Path, key: str) -> str | None:
    if not cache_path.exists():
        return None
    prefix = f"{key}:"
    for line in cache_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.startswith(prefix) and "=" in line:
            return line.split("=", 1)[1].strip()
    return None


def _normalized_path_text(path_text: str) -> str:
    return str(Path(path_text).resolve()).replace("\\", "/").lower()


def _maybe_add_toolchain(args: list[str], build_dir: Path, current: dict[str, str]) -> None:
    toolchain_file = current.get("cmake_toolchain_file")
    if not toolchain_file:
        return
    toolchain_path = rel_to_root(toolchain_file).resolve()
    cache_path = build_dir / "CMakeCache.txt"
    cached_toolchain = _read_cache_value(cache_path, "CMAKE_TOOLCHAIN_FILE")
    if cached_toolchain is None:
        args.append(f"-DCMAKE_TOOLCHAIN_FILE={toolchain_path}")
        return
    if _normalized_path_text(cached_toolchain) != _normalized_path_text(str(toolchain_path)):
        raise RuntimeError(
            "Existing CMake cache uses a different toolchain file. "
            f"Cached: {cached_toolchain}; requested: {toolchain_path}. "
            "Run: python scripts/hw.py clean"
        )


def cmake_configure(current: dict[str, str]) -> None:
    root = project_root()
    build_dir = rel_to_root(current["build_dir"])
    build_dir.mkdir(parents=True, exist_ok=True)
    generator = current.get("generator", "Ninja")
    args = [
        "cmake",
        "-S", str(root),
        "-B", str(build_dir),
        "-G", generator,
    ]
    _maybe_add_toolchain(args, build_dir, current)
    args.extend([
        f"-DCMAKE_BUILD_TYPE={current.get('build_type', 'Debug')}",
        f"-DHW_BOARD={current.get('board', 'native')}",
        f"-DHW_BACKEND={current.get('backend', 'native')}",
    ])
    _append_if_present(args, current, "cpu", "CORTEX_M_CPU")
    _append_if_present(args, current, "fpu", "CORTEX_M_FPU")
    _append_if_present(args, current, "float_abi", "CORTEX_M_FLOAT_ABI")
    _append_if_present(args, current, "startup_file", "HW_STARTUP_FILE")
    _append_if_present(args, current, "linker_script", "HW_LINKER_SCRIPT")

    try:
        run(args, cwd=root, step="CMake configure")
    except CommandError as exc:
        hints = [
            f"CMake configure failed for board '{current.get('board')}' with generator '{generator}'.",
            "Check that CMake, the selected generator, and the required compiler are available in this shell.",
        ]
        if current.get("backend") == "cortex_m":
            hints.append("For Cortex-M, verify: arm-none-eabi-gcc --version and arm-none-eabi-size --version")
        elif generator == "Ninja":
            hints.append("For Ninja, verify: ninja --version")
        elif generator in {"MinGW Makefiles", "MSYS Makefiles"}:
            hints.append("For Makefiles, verify the matching make tool and gcc/g++ are in PATH.")
        elif generator.startswith("Visual Studio"):
            hints.append("For Visual Studio generators, install Visual Studio Build Tools and use a compatible shell.")
        raise RuntimeError(" ".join(hints)) from exc


def cmake_build(current: dict[str, str]) -> None:
    build_dir = rel_to_root(current["build_dir"])
    try:
        run(["cmake", "--build", str(build_dir)], cwd=project_root(), step="CMake build")
    except CommandError as exc:
        raise RuntimeError("CMake build failed. Review the compiler errors above; no dependencies were installed or changed.") from exc


def build() -> None:
    current = ensure_current(auto_configure=True)
    print(f"Using board={current.get('board')} backend={current.get('backend')} build_type={current.get('build_type')} generator={current.get('generator')}", flush=True)
    cmake_configure(current)
    cmake_build(current)


def clean() -> None:
    current = ensure_current(auto_configure=False)
    build_dir = rel_to_root(current["build_dir"]).resolve()
    root = project_root().resolve()
    allowed_root = (root / "build").resolve()
    if build_dir == root or allowed_root not in [build_dir, *build_dir.parents]:
        raise RuntimeError(f"Refusing to clean unsafe build_dir: {build_dir}")
    print(f"Clean target: {build_dir}")
    if build_dir.exists():
        shutil.rmtree(build_dir)
        print(f"Removed {build_dir}")
    else:
        print(f"Build directory does not exist: {build_dir}")


def rebuild() -> None:
    print("Step 1/2: clean")
    clean()
    print("Step 2/2: build")
    build()


def _native_size(current: dict[str, str]) -> None:
    exe_name = "embedded_native"
    build_dir = rel_to_root(current["build_dir"])
    candidates = [build_dir / f"{exe_name}.exe", build_dir / exe_name]
    for path in candidates:
        if path.exists():
            print(f"Executable: {path}")
            print(f"Size: {path.stat().st_size} bytes")
            return
    raise RuntimeError(f"Executable not found in {build_dir}. Run: python scripts/hw.py build")


def _cortex_m_size(current: dict[str, str]) -> None:
    build_dir = rel_to_root(current["build_dir"])
    board = current.get("board", "firmware")
    elf = build_dir / f"{board}.elf"
    if not elf.exists():
        raise RuntimeError(f"ELF file not found: {elf}. Run: python scripts/hw.py build")
    size_tool = current.get("size_tool", "arm-none-eabi-size")
    try:
        run([size_tool, str(elf)], cwd=project_root(), step="Cortex-M size")
    except CommandError as exc:
        raise RuntimeError(f"{size_tool} failed. Check that Arm GNU Toolchain bin directory is in PATH.") from exc


def size() -> None:
    current = ensure_current(auto_configure=False)
    backend = current.get("backend", "native")
    if backend == "native":
        _native_size(current)
    elif backend == "cortex_m":
        _cortex_m_size(current)
    else:
        raise RuntimeError(f"Unsupported backend for size: {backend}")
