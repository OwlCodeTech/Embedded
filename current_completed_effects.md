# 当前已经完成的效果

本文档总结 `F:\Embedded` 当前阶段已经实现并验证通过的功能效果。

最后验证日期：2026 年 6 月 23 日。

本轮实际完成并验证：

- Native 配置、编译、运行、size 和 readiness 状态全部正常。
- STM32F103 BluePill 成功生成 ELF、BIN、HEX、MAP。
- 修复 Windows 中文和空格路径下 `objcopy` 无法生成 BIN/HEX 的问题。
- 在包含中文和空格的临时路径中同时完成 Native 与 STM32 构建回归。
- ST-LINK V2 成功识别，目标电压约 3.23V，STM32F1 Cortex-M3 SWD 探测成功。
- 固件已真实烧录，OpenOCD 返回 `Verified OK`。
- GDB 已连接真实目标、命中 `main` 硬件断点，并读取 PC、SP、xPSR 和向量表。
- STM32F103 中断向量表已补齐到 `USBWakeUp_IRQHandler`。
- VS Code 调试配置已移除本机绝对 GDB 路径，并增加专用 STM32 构建前置任务。
- Status/Dashboard 不再把 Native 错误显示成 STM32 调试环境，也不会混用不同板卡的最近操作。

## 1. 工程基础能力

当前工程已经从一个普通 VS Code/CMake 模板，扩展成了一个面向嵌入式硬件开发的本地工作台模板。

已经具备：

- 统一命令入口：`python scripts/hw.py`
- 模块化脚本结构：`scripts/hwlib/`
- Board Profile 管理：`boards/examples/*.yaml`
- CMake Toolchain 管理：`toolchains/*.cmake`
- Cortex-M 构建逻辑：`cmake/CortexM.cmake`
- VS Code Tasks 集成
- README / AGENTS 规则文档

当前工程路径：

```text
F:\Embedded
```

## 2. Native 本机构建闭环

已经实现并验证：

```powershell
python scripts/hw.py configure --board native --build-type Debug --generator Ninja --non-interactive
python scripts/hw.py build
python scripts/hw.py size
```

效果：

- 可以编译本机测试程序
- 可以生成 `embedded_native.exe`
- 用于验证模板、Python 脚本、CMake、Ninja、GCC/G++ 是否正常
- 作为后续所有硬件扩展的回归测试基线

## 3. STM32F103 BluePill 交叉编译闭环

已经实现并验证：

```powershell
python scripts/hw.py configure --board stm32f103_bluepill --build-type Debug --generator Ninja --non-interactive
python scripts/hw.py build
python scripts/hw.py size
```

当前支持的目标板：

```text
stm32f103_bluepill
```

当前后端：

```text
cortex_m
```

当前工具链：

```text
arm-none-eabi
```

已生成固件产物：

```text
stm32f103_bluepill.elf
stm32f103_bluepill.bin
stm32f103_bluepill.hex
stm32f103_bluepill.map
```

当前固件大小示例：

```text
text data bss dec hex
264  0    0   264 108
```

## 4. ARM 工具链检测与使用

当前已检测并使用：

- `arm-none-eabi-gcc`
- `arm-none-eabi-g++`
- `arm-none-eabi-objcopy`
- `arm-none-eabi-size`
- `arm-none-eabi-gdb`

CMake 已确认真实使用 ARM 工具链：

```text
CMAKE_C_COMPILER = arm-none-eabi-gcc
CMAKE_ASM_COMPILER = arm-none-eabi-gcc
CMAKE_TOOLCHAIN_FILE = toolchains/arm-none-eabi.cmake
```

并且 native 和 cortex_m 构建目录已隔离：

```text
build/native/Ninja/Debug
build/stm32f103_bluepill/Ninja/Debug
```

## 5. OpenOCD + ST-Link 烧录能力

已经实现：

```powershell
python scripts/hw.py flash --dry-run
python scripts/hw.py flash
```

`flash --dry-run` 只打印命令，不触碰硬件。

真实 `flash` 会在执行前要求输入：

```text
yes
```

确认后才会执行烧录。

当前真实烧录已成功验证，OpenOCD 输出曾包含：

```text
** Programming Finished **
** Verified OK **
** Resetting Target **
```

说明：

- ST-Link 可识别
- STM32F103 可识别
- Flash 写入成功
- Verify 校验成功
- Reset 成功

## 6. LED Blink 可观察固件

当前 `src/main.c` 已实现 STM32F103 BluePill 的最小寄存器版 LED Blink。

效果：

- 直接操作 STM32F103 寄存器
- 启用 GPIOC 时钟
- 配置 PC13 为推挽输出
- 循环翻转 PC13
- 使用简单软件延时

硬件行为：

```text
BluePill 板载 LED 已成功闪烁
```

这说明：

- startup 正常
- linker script 正常
- main 正常运行
- 烧录后程序能从 Flash 启动
- GPIO 控制正常

## 7. OpenOCD + GDB 命令行调试

已经实现：

```powershell
python scripts/hw.py debug-server
python scripts/hw.py debug
```

使用方式：

终端 1：

```powershell
python scripts/hw.py debug-server
```

终端 2：

```powershell
python scripts/hw.py debug
```

已经验证：

- GDB 能连接 `localhost:3333`
- 能读取 ELF 符号
- 能在 `main` 设置断点
- 能停在 `main`
- 能执行 `next`
- 能查看寄存器
- 能查看外设寄存器地址

调试命令不会自动执行：

```text
load
erase
flash
```

因此调试和烧录仍然保持分离。

## 8. VS Code Cortex-Debug 配置

已经创建 VS Code 图形化调试配置：

```text
.vscode/launch.json
```

配置名：

```text
HW: Debug STM32F103 BluePill
```

当前状态：

- OpenOCD 可启动
- GDB 使用 PATH 中的 `arm-none-eabi-gdb`，不再硬编码本机安装目录
- 启动调试前会先配置并构建 `stm32f103_bluepill` Debug/Ninja 目标
- 命令行 GDB 调试已成功
- Cortex-Debug 图形界面配置已经就绪，仍需要在 VS Code UI 中做最终人工交互确认

## 9. Status 命令

已经实现：

```powershell
python scripts/hw.py status
```

可以显示：

- 当前 board
- 当前 backend
- 当前 build type
- 当前 generator
- build_dir
- toolchain
- board profile 信息
- 工具链状态
- 构建产物状态
- flash 配置
- debug 配置
- 常用命令
- 图片资源状态
- readiness 状态

## 10. Dashboard 静态页面

已经实现：

```powershell
python scripts/hw.py dashboard
python scripts/hw.py dashboard --open
```

生成位置：

```text
reports/dashboard/index.html
```

当前 Dashboard 包含：

- Summary
- Current Board
- Board Visuals
- Operation Status
- Build Artifacts Summary
- Flash Configuration
- Debug Configuration
- Recent Operations
- Environment Details

Dashboard 是只读页面，不会执行：

```text
build
flash
debug
erase
reset
```

## 11. Dashboard Live 实时页面

已经实现：

```powershell
python scripts/hw.py dashboard-live
```

默认服务地址：

```text
http://localhost:8765/index.html
```

特性：

- 本地轻量 HTTP 服务
- 页面每 2 秒轮询 `status.json`
- 不执行 build / flash / debug
- 不启动复杂后台框架
- 用于实时查看当前工程状态

## 12. 板子实物图和引脚图支持

已经支持在 board profile 中配置：

```yaml
images:
  board_photo: assets/boards/stm32f103_bluepill/board.jpg
  pinout: assets/boards/stm32f103_bluepill/pinout.png
```

支持多种后缀：

- `.jpg`
- `.jpeg`
- `.png`
- `.webp`
- `.bmp`
- `.gif`
- `.svg`
- 常见大写后缀

当前图片状态已经能在 `status.json` 中记录：

- `configured`
- `resolved`
- `path`
- `relative`
- `exists`
- `dashboard_relative`

并支持 Dashboard 显示图片。

## 13. 已经明确不做或暂缓的内容

当前没有实现：

- 串口 monitor
- erase
- reset 独立命令
- 网页直接执行 build / flash / debug
- ESP32 backend
- RP2040 backend
- RISC-V backend
- Linux ARM backend
- 自动联网下载板子图片
- 自动安装工具链
- 自动修改 PATH

## 14. 当前整体效果总结

当前已经实现了一个可用的 STM32F103 BluePill 嵌入式开发闭环：

```text
选择板子
↓
CMake 配置
↓
ARM GCC 交叉编译
↓
生成 elf/bin/hex/map
↓
OpenOCD + ST-Link 烧录
↓
LED Blink 实际运行
↓
OpenOCD + GDB 命令行调试
↓
Dashboard / dashboard-live 查看状态
```

当前项目已经从“VS Code 交叉编译配置”升级为一个初步可用的：

```text
嵌入式硬件开发工作台模板
```

## 15. 接下来需要完成

下一阶段目标按优先级排列：

1. 实现 `validate-board`，在构建前检查 profile、startup、linker、图片和 OpenOCD 配置。
2. 实现 `new-board`，从模板安全生成新板卡 profile，且不覆盖已有文件。
3. 解决 `.build-config/current.yaml` 的并发共享限制，至少增加文件锁或明确的冲突检测。
4. 在 VS Code 中完成人工 Cortex-Debug 图形化单步验证。
5. 根据实际 USB-UART 硬件增加独立的串口 monitor 阶段。
6. 完成上述基础设施后，再增加第二块 Cortex-M 板卡验证扩展能力。
