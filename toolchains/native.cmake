# Native builds use the compiler selected by CMake for the host platform.
# Keep this file intentionally small so user-specific compiler paths can live in
# CMakeUserPresets.json or config/toolchains.local.yaml instead of Git-tracked files.
set(CMAKE_SYSTEM_NAME "${CMAKE_HOST_SYSTEM_NAME}")
