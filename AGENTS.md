# Codex Maintenance Rules

This repository is a reusable embedded and hardware cross-compilation template. Keep changes conservative and incremental.

1. Do not delete user source code or project files unless the user explicitly asks for it.
2. Do not hardcode absolute machine paths in tracked project logic.
3. Do not install software, SDKs, toolchains, Python packages, or VS Code extensions without explicit user approval.
4. Do not default installation guidance to the C drive. On Windows, recommend non-C-drive paths when possible, such as `E:\Tools`, `E:\SDK`, `E:\EmbeddedTools`, `E:\Toolchains`, or `E:\msys64`.
5. Do not write private machine paths into Git-tracked files. Use ignored files such as `.build-config/current.yaml`, `CMakeUserPresets.json`, or `config/toolchains.local.yaml`.
6. The current verified stage includes native and STM32F103 BluePill. Do not add ESP32, RP2040/RP2350, RISC-V, Linux ARM, or another MCU family unless the user explicitly starts that stage.
7. Keep the native backend working as the minimum regression target. Any new backend must not break native configure, build, clean, rebuild, or size.
8. Hardware differences belong in `boards/` board profiles.
9. Toolchain differences belong in `toolchains/` CMake toolchain files or ignored local config.
10. Shared command logic belongs in `scripts/hwlib/`.
11. Add a backend under `scripts/hwlib/backends/` when introducing a new platform family.
12. VS Code tasks must call `python scripts/hw.py <command>` and stay lightweight.
13. Do not put complex hardware logic into `.vscode/tasks.json`.
14. Update `README.md` when changing commands, configuration files, dependencies, generator behavior, or build behavior.
15. When adding generator support, keep Ninja as the default recommendation but do not make it the only possible path.
16. Future dangerous operations such as flash, erase, reset, or mass erase must require confirmation and should support dry-run output.
17. Cortex-M uses the official Arm GNU Toolchain for Arm Embedded as the default `arm-none-eabi` source.
18. Do not make the MSYS2 `arm-none-eabi` package the default embedded ARM toolchain path.
19. If reasonix is mentioned for tool installation, do not invoke it automatically; document that the user should select the official Arm GNU Toolchain release and a non-C-drive install path when possible.
20. Arm toolchain paths must stay in ignored local config files, not tracked project files.
21. The current STM32F103 stage includes build, guarded flash, OpenOCD/GDB debug, status, and dashboard. Serial monitor, standalone erase/reset, and additional platform families remain separate stages.
22. Keep `python scripts/hw.py configure --board native --build-type Debug --generator Ninja --non-interactive`, `build`, and `size` working before and after Cortex-M changes.
23. Cortex-M hardware facts must come from board profiles and CMake cache variables, not hardcoded project-root paths.
24. Flash, erase, and reset are dangerous operations. Keep them explicit and guarded.
25. Flash must support `--dry-run` and real flash must require the user to type `yes` before OpenOCD is executed.
26. Do not put raw OpenOCD commands into `.vscode/tasks.json`; tasks may only call `python scripts/hw.py flash` or `python scripts/hw.py flash --dry-run`.
27. Do not write OpenOCD absolute paths into Git-tracked files. Use PATH or ignored local config if a future stage needs local paths.
28. OpenOCD interface/target configuration should come from the board profile.
29. In this stage, flash is allowed only for `stm32f103_bluepill`.
30. Do not implement serial monitor or standalone reset/erase unless the user explicitly starts those stages.
31. `debug-server` and `debug` are debugging features only. They must not automatically erase, flash, or load firmware.
32. `debug` must not execute GDB `load` by default; it should use the already-flashed firmware and the current `.elf` symbols.
33. Keep flash and debug as separate user actions.
34. Serial monitor requires a separate stage and should not be added as part of OpenOCD/GDB debug support.
35. A common ST-LINK V2 is not a USB-to-serial adapter; do not imply it provides serial monitor support.
36. VS Code launch debugging must not automatically erase Flash.
37. VS Code launch debugging must not automatically load or flash firmware by default.
38. Keep flash and debug as separate user actions in both CLI and VS Code workflows.
39. `launch.json` must not hardcode local absolute toolchain paths such as `E:\Toolchains\...`; prefer command names in PATH or ignored local overrides.
40. If future work supports multiple build types or generators in launch configs, use variables or generated/local configs rather than hardcoding private paths.
41. Native backend remains the regression baseline after launch/debug configuration changes.
42. Update `README.md` whenever `launch.json` behavior changes.
43. `status` and `dashboard` are read-only status commands.
44. `status` and `dashboard` must not execute build, flash, debug, erase, or reset actions.
45. `dashboard` must not start a background service; it may only generate static local files and optionally open them with the user's browser.
46. `reports/dashboard/` is a local generated report and should remain ignored by Git.
47. Update `README.md` whenever status or dashboard content or behavior changes.
48. Dashboard pages should prioritize board state, readiness, recent operations, artifacts, and safe command references over fixed environment path details.
49. Dashboard copy buttons must only copy text; they must never execute commands.
50. `dashboard-live` may run a foreground local HTTP server, but must not run as a hidden background service.
51. `status.json` and `history.json` under `reports/dashboard/` are generated local report files and must remain ignored by Git.
52. Board image paths should come from board profiles. Missing images must show placeholders and must not break dashboard generation.
53. Dashboard operation status must distinguish flash dry-run from real flash.
54. Dashboard operation status must distinguish command-line GDB debug from VS Code GUI debug.
55. Automatic `status.json` refreshes must not spam operation history.
56. Dashboard summary bars may display status, but must not introduce executable web actions.
57. Dashboard main pages should behave like a board workbench: prioritize board visuals, hardware specs, pins, wiring, demo state, operation results, and artifacts.
58. Quick Commands and Environment Details belong in collapsed Advanced sections, not the main dashboard surface.
59. `no recent record` must be shown as neutral state, not as a warning.
60. Dashboard history should prioritize real board operations; `dashboard-live` belongs in system events or should be deduplicated.
61. `.build-config/current.yaml` is shared mutable state. Do not run different board configure/build workflows concurrently in one working tree.
