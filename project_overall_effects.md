# 整个项目的预期效果与完整工作流

本文档总结 `F:\Embedded` 这个项目的整体定位、最终效果、日常使用方式，以及后续扩展新板子的完整逻辑。

## 当前阶段基线

截至 2026 年 6 月 23 日，以下能力已经通过真实环境验证：

- Native Windows 构建与运行。
- STM32F103 BluePill 交叉编译及四类固件产物。
- 中文和空格工程路径兼容。
- ST-LINK/OpenOCD 真实烧录与校验。
- OpenOCD + GDB 命令行断点调试。
- Status、Dashboard 和 VS Code Cortex-Debug 配置。

当前工程仍属于“单板闭环已经可靠，多板卡管理能力待完成”的阶段。

近期目标：

```text
validate-board
↓
new-board
↓
第二块 Cortex-M 板卡
↓
串口 monitor
```

注意：`.build-config/current.yaml` 表示当前工作树唯一选中的板卡，不应在同一个工作树中并行执行不同板卡的 configure/build 流程。

## 1. 项目定位

本项目的目标不是只配置一个单独的 STM32 工程，而是构建一个可复用、可扩展、可观察的嵌入式开发模板。

它的核心定位是：

```text
VS Code + Python 命令入口 + CMake + 多 Board Profile + 交叉编译 + 烧录 + 调试 + Dashboard
```

最终希望达到的效果：

```text
一套工程模板
支持多块板子
每块板子有独立 profile
通过 configure 切换目标板
通过 build/flash/debug 执行开发动作
通过 dashboard 查看当前状态
```

## 2. 项目的核心思想

项目围绕以下概念组织：

### 2.1 Board Profile

每块板子使用一个 YAML 文件描述，例如：

```text
boards/examples/stm32f103_bluepill.yaml
```

Board Profile 负责描述：

- 板子名称
- MCU 型号
- CPU 架构
- FPU / float ABI
- startup 文件
- linker script
- 构建产物格式
- flash 配置
- debug 配置
- 硬件规格
- 关键引脚
- 接线方式
- 板子图片
- 引脚图

### 2.2 Backend

不同类型硬件使用不同 backend。

当前已有：

```text
native
cortex_m
```

未来可扩展：

```text
esp32
rp2040
riscv_mcu
linux_cross
```

### 2.3 Toolchain

不同平台使用不同工具链文件。

当前已有：

```text
toolchains/native.cmake
toolchains/arm-none-eabi.cmake
```

未来可扩展：

```text
toolchains/riscv-none-elf.cmake
toolchains/aarch64-linux-gnu.cmake
```

### 2.4 当前目标配置

当前选中的板子和构建参数保存在：

```text
.build-config/current.yaml
```

执行 `configure` 后，后续 `build / size / flash / debug / status / dashboard` 都默认基于当前配置。

## 3. 最终命令体系

项目最终应形成以下命令体系。

### 3.1 板子管理

```powershell
python scripts/hw.py list-boards
python scripts/hw.py new-board --backend cortex_m --id stm32f407_discovery
python scripts/hw.py validate-board --board stm32f407_discovery
```

用途：

- 查看已有板子
- 创建新板子模板
- 校验 board profile 是否完整

### 3.2 配置当前目标

```powershell
python scripts/hw.py configure --board stm32f103_bluepill --build-type Debug --generator Ninja --non-interactive
```

用途：

- 选择当前 board
- 设置 build type
- 设置 CMake generator
- 写入 `.build-config/current.yaml`

### 3.3 构建相关

```powershell
python scripts/hw.py build
python scripts/hw.py rebuild
python scripts/hw.py clean
python scripts/hw.py size
```

用途：

- 编译
- 重新编译
- 清理
- 查看产物大小

### 3.4 烧录相关

```powershell
python scripts/hw.py flash --dry-run
python scripts/hw.py flash
```

用途：

- `flash --dry-run`：只预览 OpenOCD 命令，不碰硬件
- `flash`：真实烧录，执行前必须输入 `yes`

### 3.5 调试相关

```powershell
python scripts/hw.py debug-server
python scripts/hw.py debug
```

用途：

- `debug-server`：启动 OpenOCD GDB server
- `debug`：启动 arm-none-eabi-gdb 并连接目标

### 3.6 状态与可视化

```powershell
python scripts/hw.py status
python scripts/hw.py dashboard
python scripts/hw.py dashboard --open
python scripts/hw.py dashboard-live
```

用途：

- 终端查看状态
- 生成静态 HTML Dashboard
- 打开 Dashboard
- 启动实时 Dashboard 页面

## 4. 日常开发流程

当板子已经添加好以后，日常开发流程应非常简单。

以 STM32F103 BluePill 为例：

```powershell
cd F:\Embedded

python scripts/hw.py configure --board stm32f103_bluepill --build-type Debug --generator Ninja --non-interactive
python scripts/hw.py build
python scripts/hw.py size
python scripts/hw.py flash --dry-run
python scripts/hw.py flash
```

如果需要调试：

终端 1：

```powershell
python scripts/hw.py debug-server
```

终端 2：

```powershell
python scripts/hw.py debug
```

如果需要查看状态：

```powershell
python scripts/hw.py dashboard-live
```

## 5. 添加新板子的完整预期流程

假设未来添加：

```text
stm32f407_discovery
```

完整流程应该是：

```powershell
cd F:\Embedded

python scripts/hw.py new-board --backend cortex_m --id stm32f407_discovery
```

然后手动补充：

```text
boards/examples/stm32f407_discovery.yaml
startup/stm32/startup_stm32f407xx.s
linker/stm32f407vgt6.ld
assets/boards/stm32f407_discovery/board.jpg
assets/boards/stm32f407_discovery/pinout.png
```

补完后校验：

```powershell
python scripts/hw.py validate-board --board stm32f407_discovery
python scripts/hw.py list-boards
```

然后构建：

```powershell
python scripts/hw.py configure --board stm32f407_discovery --build-type Debug --generator Ninja --non-interactive
python scripts/hw.py build
python scripts/hw.py size
```

查看 Dashboard：

```powershell
python scripts/hw.py dashboard-live
```

烧录前 dry-run：

```powershell
python scripts/hw.py flash --dry-run
```

真实烧录：

```powershell
python scripts/hw.py flash
```

调试：

```powershell
python scripts/hw.py debug-server
python scripts/hw.py debug
```

## 6. 切换不同板子的逻辑

切换目标板只需要重新 configure。

切换到 F103：

```powershell
python scripts/hw.py configure --board stm32f103_bluepill --build-type Debug --generator Ninja --non-interactive
python scripts/hw.py build
```

切换到 F407：

```powershell
python scripts/hw.py configure --board stm32f407_discovery --build-type Debug --generator Ninja --non-interactive
python scripts/hw.py build
```

不同板子的构建目录隔离：

```text
build/stm32f103_bluepill/Ninja/Debug
build/stm32f407_discovery/Ninja/Debug
```

因此多个板子的构建产物不会互相覆盖。

## 7. Dashboard 的整体目标

Dashboard 的定位不是执行命令，而是查看状态。

它应重点展示：

- 当前板子
- 板子实物图
- 引脚图
- 硬件规格
- 关键引脚
- 接线方式
- 当前 demo 状态
- 最近 build / flash / debug 结果
- 构建产物
- flash/debug 配置
- 最近操作历史

Dashboard 不应该主动执行：

```text
build
flash
debug
erase
reset
```

网页按钮只能复制命令，不能执行命令。

## 8. 当前适合优先补充的能力

当前暂时不继续做 UI 打磨时，后续最有价值的能力是：

```text
new-board
validate-board
```

### 8.1 new-board

用于生成新板子的 YAML 模板。

预期：

```powershell
python scripts/hw.py new-board --backend cortex_m --id stm32f407_discovery
```

效果：

```text
生成 boards/examples/stm32f407_discovery.yaml
不覆盖已有文件
不自动生成 startup/linker
不自动 build/flash/debug
```

### 8.2 validate-board

用于检查 board profile 是否完整。

预期：

```powershell
python scripts/hw.py validate-board --board stm32f407_discovery
```

检查内容：

- YAML 是否存在
- 必要字段是否完整
- backend 是否支持
- toolchain 是否存在
- startup 文件是否存在
- linker script 是否存在
- flash interface / target 是否合理
- 图片路径是否存在
- hardware/key_pins/wiring/demo 是否完整

## 9. 项目最终效果总结

这个项目最终应形成一个完整嵌入式开发工作台：

```text
板子管理
↓
配置当前目标
↓
编译
↓
查看大小
↓
烧录 dry-run
↓
真实烧录
↓
命令行调试
↓
Dashboard 查看状态
```

它的核心价值是：

```text
让不同硬件板子的差异集中在 board profile 中
让构建/烧录/调试流程统一在 hw.py 命令入口下
让当前状态通过 dashboard 可视化
让后续扩展新板子有标准流程
```

当前已经实现的是 STM32F103 BluePill 的完整闭环。

后续完善 `new-board` 和 `validate-board` 后，就会从“单板可用模板”升级成真正的：

```text
多板卡可扩展嵌入式工程模板
```
