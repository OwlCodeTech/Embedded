from __future__ import annotations

import importlib.util
import platform
from pathlib import Path
import shutil
import sys

from .process import capture


ARM_GNU_TOOLS = [
    "arm-none-eabi-gcc",
    "arm-none-eabi-g++",
    "arm-none-eabi-objcopy",
    "arm-none-eabi-size",
    "arm-none-eabi-gdb",
]


def _rich_console():
    try:
        from rich.console import Console  # type: ignore
        return Console()
    except Exception:
        return None


def _print(status: str, name: str, detail: str) -> None:
    console = _rich_console()
    colors = {"OK": "green", "WARN": "yellow", "FAIL": "red"}
    if console:
        console.print(f"[{colors.get(status, 'white')}]{status:4}[/] {name}: {detail}")
    else:
        print(f"{status:4} {name}: {detail}")


def _tool(name: str, version_args: list[str], required: bool = True) -> bool:
    exe = shutil.which(name)
    if not exe:
        _print("FAIL" if required else "WARN", name, "not found in PATH")
        return False
    code, output = capture(version_args)
    first = output.splitlines()[0] if output else exe
    if code == 0:
        _print("OK", name, first)
        return True
    _print("WARN", name, f"found at {exe}, but version check failed: {first}")
    return True


def _optional_tool_with_path(name: str, version_args: list[str]) -> bool:
    exe = shutil.which(name)
    if not exe:
        _print("WARN", name, "not found in PATH")
        return False
    code, output = capture(version_args)
    first = output.splitlines()[0] if output else "version output unavailable"
    if code == 0:
        _print("OK", name, f"{exe} | {first}")
        return True
    _print("WARN", name, f"found at {exe}, but version check failed: {first}")
    return False


def _module(module_name: str, package_name: str) -> bool:
    if importlib.util.find_spec(module_name):
        _print("OK", package_name, "available")
        return True
    _print("FAIL", package_name, "missing Python package")
    return False


def _check_msys2_hint() -> None:
    if platform.system().lower() != "windows":
        return
    candidates = [
        Path("E:/msys64/ucrt64/bin"),
        Path("E:/msys64/mingw64/bin"),
    ]
    found = [path for path in candidates if path.exists()]
    if found:
        joined = ", ".join(str(path) for path in found)
        _print("WARN", "MSYS2", f"detected {joined}; it can be a Windows tool source, but PATH was not modified")


def _check_arm_gnu_toolchain() -> bool:
    print()
    print("Arm GNU Toolchain readiness for the future Cortex-M stage:")
    results = [_optional_tool_with_path(tool, [tool, "--version"]) for tool in ARM_GNU_TOOLS]
    ready = all(results)
    if ready:
        _print("OK", "Arm GNU Toolchain", "all required arm-none-eabi tools were detected; Cortex-M build preparation is satisfied")
    else:
        _print("WARN", "Arm GNU Toolchain", "not fully detected; native build can still work, but Cortex-M/STM32 stages will need it")
    return ready


def _check_openocd() -> bool:
    print()
    print("OpenOCD readiness for the flash dry-run/flash stage:")
    ready = _optional_tool_with_path("openocd", ["openocd", "--version"])
    if ready:
        _print("OK", "OpenOCD", "detected; you can use python scripts/hw.py flash --dry-run before real flashing")
        _print("WARN", "ST-Link", "hardware connection is not checked by doctor; connect ST-Link only when you are ready to flash")
    else:
        _print("WARN", "OpenOCD", "not detected; STM32 flash requires OpenOCD, but native and Cortex-M builds can still work")
    return ready
def run_doctor() -> int:
    failures = 0
    py_version = platform.python_version()
    if sys.version_info >= (3, 10):
        _print("OK", "Python", py_version)
    else:
        failures += 1
        _print("FAIL", "Python", f"{py_version}; Python 3.10+ is recommended")

    if not _tool("pip", [sys.executable, "-m", "pip", "--version"]):
        failures += 1

    for name, args in [("cmake", ["cmake", "--version"]), ("git", ["git", "--version"])]:
        if not _tool(name, args):
            failures += 1

    if not _tool("ninja", ["ninja", "--version"]):
        failures += 1

    for module_name, package_name in [("yaml", "pyyaml"), ("rich", "rich")]:
        if not _module(module_name, package_name):
            failures += 1

    gcc_ok = _tool("gcc", ["gcc", "--version"], required=False)
    gxx_ok = _tool("g++", ["g++", "--version"], required=False)
    cl_ok = _tool("cl", ["cl"], required=False)
    _tool("mingw32-make", ["mingw32-make", "--version"], required=False)
    _tool("make", ["make", "--version"], required=False)

    if not gcc_ok and not gxx_ok and cl_ok:
        _print("WARN", "compiler", "gcc/g++ not found, but MSVC cl.exe is available; try a Visual Studio generator")
    elif not gcc_ok and not gxx_ok and not cl_ok:
        _print("WARN", "compiler", "no gcc/g++ or cl.exe found in this shell; native build may fail until a compiler is available")

    _check_msys2_hint()
    arm_ready = _check_arm_gnu_toolchain()
    openocd_ready = _check_openocd()

    print()
    print("Install guidance only; this script will not install anything automatically.")
    print("Windows: prefer non-C-drive locations such as E:\\Tools, E:\\SDK, E:\\Toolchains, E:\\msys64, or E:\\vscode_code\\Tools.")
    print("Ninja: recommended default generator; install to E:\\Tools\\ninja or E:\\vscode_code\\Tools\\ninja, then add that directory to PATH.")
    print("Python packages: create .venv inside the project, then run: python -m pip install -r requirements.txt")
    print("CMake/Git/compilers: install manually or with your package manager, and add their bin directories to PATH.")
    print("MSYS2: E:\\msys64 with UCRT64 or MINGW64 can provide gcc, cmake, ninja, and make; avoid mixing tool sources in one shell.")
    if not openocd_ready:
        print("OpenOCD: STM32 flash requires OpenOCD. Recommended Windows paths: E:\\Tools\\openocd, E:\\EmbeddedTools\\openocd, or E:\\vscode_code\\Tools\\openocd.")
        print("After installation, add the directory containing openocd.exe to PATH, then verify: where openocd and openocd --version.")
        print("This script will not install OpenOCD or modify PATH.")
    if not arm_ready:
        print("Arm GNU Toolchain: for the future Cortex-M stage, install the official Arm GNU Toolchain for Arm Embedded, not the MSYS2 arm-none-eabi package by default.")
        print("Recommended Windows paths: E:\\Toolchains\\arm-gnu-toolchain, E:\\Tools\\arm-gnu-toolchain, E:\\EmbeddedTools\\arm-gnu-toolchain, or E:\\vscode_code\\Tools\\arm-gnu-toolchain.")
        print("After installation, add the toolchain bin directory to PATH, then verify arm-none-eabi-gcc --version and related commands.")
        print("If using reasonix to install/manage it, choose the official Arm GNU Toolchain release and keep the install path outside the C drive when possible.")
    return 1 if failures else 0


