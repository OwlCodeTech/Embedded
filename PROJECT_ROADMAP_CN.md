# 嵌入式通用开发模板：项目目标与路线规划

## 1. 项目最终目标

本项目的目标不是只支持某一块 STM32 开发板，而是建立一套尽可能适合嵌入式领域的通用开发模板。

希望最终能够做到：

- 支持多种类型、不同架构的开发板。
- 用户主要在 `src/` 中编写应用代码、驱动代码和板级代码。
- 通过 `scripts/` 中的统一命令完成配置、编译、烧录、调试、状态查看和串口监控。
- 使用 Board Profile 描述不同开发板、MCU、工具链、引脚、存储和调试方式之间的差异。
- 后续开发 VS Code 插件，实时可视化开发板引脚、寄存器、外设配置和运行状态。

项目的核心开发流程应当是：

```text
用户编写 src 中的代码
↓
scripts 读取当前 Board Profile
↓
选择对应 backend、工具链、startup 和 linker
↓
编译并生成固件
↓
烧录、调试、监控和状态采集
↓
VS Code 插件展示开发板与运行状态
```

需要特别说明：

> 不是 `src` 调用 `scripts`，而是 `scripts` 驱动构建系统去编译、烧录和调试 `src` 中的代码。

## 2. 核心目录职责

### 2.1 `src/`

用于存放用户实际编写的嵌入式程序。

后续可逐渐扩展为：

```text
src/
├── main.c
├── app/
├── drivers/
├── bsp/
└── config/
```

各目录建议职责：

- `main.c`：程序入口。
- `app/`：应用层业务逻辑。
- `drivers/`：可复用设备驱动。
- `bsp/`：与开发板相关的板级支持代码。
- `config/`：应用和外设配置。

### 2.2 `scripts/`

提供统一的工程操作入口。

主要职责：

- 选择当前开发板。
- 检查本机工具链。
- 驱动 CMake 配置与编译。
- 执行固件烧录。
- 启动调试服务器。
- 启动 GDB 调试。
- 查看固件大小。
- 采集项目、开发板和工具链状态。
- 后续提供串口监控、复位和其他通用操作。

用户主要通过以下形式调用：

```powershell
python scripts/hw.py <command>
```

### 2.3 `boards/`

使用 Board Profile 描述开发板差异。

Board Profile 应逐步包含：

- 开发板名称和唯一 ID。
- 厂商、系列和 MCU 型号。
- CPU 架构、内核、FPU 和浮点 ABI。
- Flash、RAM 和时钟信息。
- 构建 backend 和工具链。
- startup 文件和 linker script。
- 固件输出格式。
- 烧录方式和调试方式。
- OpenOCD interface 和 target 配置。
- 开发板引脚及复用功能。
- 板载 LED、按键、串口和其他资源。
- 外设和寄存器描述信息。
- CMSIS-SVD 文件。
- 开发板图片和引脚图。

Board Profile 应成为以下模块共用的唯一板卡信息来源：

- 命令行构建工具。
- 烧录和调试工具。
- Dashboard。
- 后续的 VS Code 插件。

### 2.4 `cmake/` 与 `toolchains/`

负责构建系统和工具链差异。

主要职责：

- 设置交叉编译器。
- 设置 CPU、FPU 和 ABI 编译参数。
- 管理不同平台的编译选项。
- 管理源文件和头文件。
- 链接 startup 和 linker script。
- 生成 ELF、BIN、HEX、MAP、UF2 等产物。

### 2.5 `startup/` 与 `linker/`

用于保存不同 MCU 的启动文件和链接脚本。

这些文件应由 Board Profile 引用，不应在通用脚本中硬编码具体路径。

### 2.6 VS Code 插件

插件是未来的可视化入口，但不应重新实现编译和烧录逻辑。

插件应复用 `scripts/` 提供的能力，例如：

```powershell
python scripts/hw.py build
python scripts/hw.py flash
python scripts/hw.py debug-server
python scripts/hw.py status --json
```

插件主要负责：

- 调用统一命令。
- 显示命令执行状态。
- 读取 JSON 状态数据。
- 展示板卡、引脚、寄存器和外设信息。

## 3. 建议的 Backend 结构

不同平台应使用独立 backend，避免把所有平台逻辑混在一起。

初步规划：

```text
native
cortex_m
esp32
rp2040
riscv_mcu
linux_arm
```

每个 backend 应尽量提供统一能力：

```text
configure()
build()
size()
flash()
debug_server()
debug()
reset()
monitor()
```

不同 backend 可以分别调用：

- CMake。
- OpenOCD。
- ESP-IDF。
- Pico SDK。
- RISC-V GNU Toolchain。
- Linux 交叉编译工具链。

上层 `hw.py` 只负责统一命令入口，不直接包含大量平台专用细节。

## 4. 第一阶段：稳定核心命令层

当前应继续保持并完善以下命令：

```text
doctor
list-boards
configure
build
clean
rebuild
size
flash
debug-server
debug
status
dashboard
dashboard-live
```

要求：

- 命令行能力不依赖 VS Code 插件。
- Native 始终作为基础构建验证目标。
- 危险操作必须明确触发。
- 烧录前保留 dry-run 和确认机制。
- 调试不能默认执行固件擦除或重新烧录。
- 不在代码中写死用户电脑上的绝对工具路径。

## 5. 第二阶段：建立真正的多开发板能力

下一步最优先实现：

```text
validate-board
new-board
```

### 5.1 `validate-board`

目标命令：

```powershell
python scripts/hw.py validate-board --board stm32f103_bluepill
```

应检查：

- Board Profile 是否存在。
- YAML 格式是否正确。
- 必填字段是否完整。
- backend 是否受支持。
- 工具链配置是否存在。
- startup 文件是否存在。
- linker script 是否存在。
- CPU、FPU、ABI 参数是否合理。
- 固件输出格式是否有效。
- Flash 和 Debug 配置是否完整。
- OpenOCD interface 和 target 是否配置。
- 图片和引脚图是否存在。
- 引脚、硬件资源和接线信息是否完整。
- SVD 文件是否存在。

### 5.2 `new-board`

目标命令：

```powershell
python scripts/hw.py new-board --backend cortex_m --id stm32f407_discovery
```

应做到：

- 从对应 backend 模板生成 Board Profile。
- 不覆盖已有文件。
- 不自动生成不可靠的 startup 和 linker 文件。
- 不自动烧录或调试。
- 明确提示用户下一步需要补充的文件。

### 5.3 第二块板卡验证

STM32F103 只能证明单板闭环可用。

只有增加第二块不同型号或不同架构的板卡，才能验证项目是否真正具备可扩展性。

可选择：

- STM32F407 Discovery：验证同一 Cortex-M backend 下不同 MCU。
- RP2040：验证不同 SDK 和构建方式。
- ESP32：验证非 CMake 通用流程之外的 ESP-IDF backend。
- RISC-V MCU：验证不同 CPU 架构和工具链。

建议先增加 STM32F407，再扩展到 RP2040 或 ESP32。

## 6. 第三阶段：完善 `src/` 代码模型

当前工程主要编译固定的 `src/main.c`。

后续应支持：

- 自动收集 `src/app/`、`src/drivers/` 和 `src/bsp/`。
- Board Profile 指定额外源码目录。
- Board Profile 指定头文件目录。
- Board Profile 指定编译宏。
- 开发板专用 BSP 与应用代码分离。
- 用户应用代码尽量不直接依赖构建脚本。

理想结构：

```text
src/
├── main.c
├── app/
│   └── app_main.c
├── drivers/
│   └── sensor.c
├── bsp/
│   └── board_led.c
└── config/
    └── app_config.h
```

## 7. 第四阶段：统一烧录、调试和监控

需要逐步形成统一操作：

```text
flash
reset
erase
debug-server
debug
monitor
```

安全原则：

- `flash` 支持 dry-run。
- 真实烧录需要明确确认。
- `erase` 和 mass erase 必须单独确认。
- `debug` 默认不执行 `load`。
- `debug` 使用已经烧录的固件和当前 ELF 符号。
- `monitor` 与 ST-Link 调试分离。
- 串口监控应使用 USB-UART 或板卡实际提供的串口通道。

## 8. 第五阶段：为插件提供稳定数据接口

在开发插件前，应先建立脚本层 JSON 接口。

建议逐步增加：

```powershell
python scripts/hw.py status --json
python scripts/hw.py inspect-board --json
python scripts/hw.py inspect-pins --json
python scripts/hw.py inspect-registers --json
python scripts/hw.py inspect-artifacts --json
```

这些命令应输出稳定的数据结构，使以下模块使用同一份数据：

- 命令行。
- Dashboard。
- VS Code 插件。
- 其他编辑器插件。
- 自动化工具。

插件不应直接解析内部 Python 文件，也不应复制 Board Profile 解析逻辑。

## 9. 第六阶段：VS Code 插件规划

### 9.1 开发板视图

- 显示当前开发板。
- 显示开发板图片和引脚图。
- 显示 MCU、Flash、RAM 和时钟。
- 显示板载 LED、按键、串口和调试接口。

### 9.2 交互式引脚视图

- 点击引脚查看名称和功能。
- 显示 GPIO 方向和电平。
- 显示引脚复用功能。
- 显示当前引脚被哪个外设占用。
- 标记电源、地、调试和危险引脚。
- 显示用户代码中的引脚配置来源。

### 9.3 寄存器视图

寄存器信息应优先使用厂商提供的 CMSIS-SVD 文件。

插件可提供：

- 外设树。
- 寄存器列表。
- 位域名称和说明。
- 当前寄存器值。
- 位域实时变化。
- 十六进制、二进制和枚举值显示。
- 调试暂停时读取寄存器。
- 对关键寄存器设置观察项。

### 9.4 外设配置视图

- GPIO 配置。
- UART 波特率和引脚。
- SPI 模式、频率和片选。
- I2C 地址和速率。
- 定时器和 PWM 参数。
- ADC 通道。
- 中断和 NVIC 配置。
- RCC 时钟树。

### 9.5 操作面板

- 配置板卡。
- 编译。
- 查看固件大小。
- 烧录 dry-run。
- 真实烧录。
- 启动调试。
- 打开串口监控。
- 查看最近操作结果。

所有按钮都应调用 `scripts/hw.py` 的统一接口，而不是在插件内直接拼接底层命令。

## 10. 插件与调试器的边界

静态信息可直接来自：

- Board Profile。
- SVD 文件。
- 构建配置。
- ELF 文件。
- MAP 文件。

实时信息通常需要通过：

- GDB/MI。
- OpenOCD TCL 或 telnet 接口。
- Debug Adapter Protocol。
- 串口协议。
- 用户固件提供的诊断接口。

插件不能在 MCU 正常运行时无条件读取所有寄存器。

部分实时数据需要：

- 暂停 CPU。
- 使用调试接口。
- 或由固件主动上报。

因此插件需要区分：

```text
静态配置
构建结果
调试暂停状态
实时运行状态
```

## 11. 当前最合理的下一步

当前不应立即开始开发插件。

最优先任务是：

> 统一 Board Profile 规范，并实现 `validate-board`。

原因：

- 多板卡构建依赖 Board Profile。
- 烧录和调试依赖 Board Profile。
- 引脚可视化依赖 Board Profile。
- 寄存器视图需要通过 Board Profile 定位 SVD。
- Dashboard 和插件都需要消费同一份板卡数据。

建议近期执行顺序：

```text
1. 定义 Board Profile v1 规范
2. 实现 validate-board
3. 实现 new-board
4. 整理 src 多目录构建
5. 增加第二块 Cortex-M 开发板
6. 建立稳定 JSON 状态接口
7. 开始 VS Code 插件原型
8. 增加引脚和 SVD 寄存器视图
```

## 12. 项目设计原则

后续开发应长期遵守：

1. 用户主要在 `src/` 中编写程序。
2. 通用操作集中在 `scripts/`。
3. 硬件差异集中在 `boards/`。
4. 工具链差异集中在 `toolchains/`。
5. 构建逻辑集中在 `cmake/` 和 backend。
6. startup 和 linker 不应写死在通用代码中。
7. 命令行始终可以独立使用。
8. VS Code 插件只作为统一能力的可视化入口。
9. Dashboard 和插件共享同一套 JSON 数据。
10. 危险硬件操作必须明确、可预览、可取消。
11. 不将用户电脑的绝对路径写入仓库。
12. 每增加一种开发板，都必须验证不会破坏已有板卡流程。

## 13. 最终理想项目树

下面是项目发展成熟后较理想的整体目录结构。

```text
Embedded/
├── src/                                # 用户主要编写代码的位置
│   ├── main.c                          # 程序入口
│   ├── app/                            # 应用层业务逻辑
│   │   ├── app_main.c
│   │   └── app_main.h
│   ├── drivers/                        # 与具体开发板弱耦合的设备驱动
│   │   ├── sensor/
│   │   ├── display/
│   │   └── storage/
│   ├── bsp/                            # Board Support Package
│   │   ├── board.c
│   │   ├── board.h
│   │   ├── board_led.c
│   │   └── board_button.c
│   └── config/                         # 用户应用配置
│       ├── app_config.h
│       └── peripheral_config.h
│
├── include/                            # 项目公共头文件
│   ├── app/
│   ├── drivers/
│   └── bsp/
│
├── scripts/                            # 通用命令入口和工程操作逻辑
│   ├── hw.py                           # 唯一推荐的主命令入口
│   └── hwlib/
│       ├── cli.py                      # 命令行参数和命令注册
│       ├── config.py                   # 当前工程配置管理
│       ├── boards.py                   # Board Profile 读取和查询
│       ├── board_schema.py             # Board Profile 规范和校验
│       ├── cmake.py                    # CMake 配置、构建和清理
│       ├── flash.py                    # 烧录统一入口
│       ├── debug.py                    # 调试统一入口
│       ├── monitor.py                  # 串口和运行监控
│       ├── status.py                   # 状态采集
│       ├── inspect.py                  # 引脚、寄存器和产物信息查询
│       ├── dashboard.py                # 本地状态页面
│       ├── process.py                  # 子进程执行封装
│       ├── paths.py                    # 路径管理
│       └── backends/                   # 不同平台的具体实现
│           ├── base.py                 # Backend 公共接口
│           ├── native.py
│           ├── cortex_m.py
│           ├── esp32.py
│           ├── rp2040.py
│           ├── riscv_mcu.py
│           └── linux_arm.py
│
├── boards/                             # 开发板数据中心
│   ├── schema/                         # Board Profile JSON/YAML Schema
│   │   └── board-profile-v1.schema.json
│   ├── templates/                      # 新建板卡使用的模板
│   │   ├── cortex_m.yaml
│   │   ├── esp32.yaml
│   │   ├── rp2040.yaml
│   │   ├── riscv_mcu.yaml
│   │   └── linux_arm.yaml
│   └── profiles/                       # 正式支持的开发板
│       ├── stm32f103_bluepill/
│       │   ├── board.yaml              # 板卡核心描述
│       │   ├── pins.yaml               # 引脚及复用功能
│       │   ├── peripherals.yaml        # 板载外设和连接关系
│       │   ├── debug.yaml              # 烧录器和调试器配置
│       │   └── README.md               # 板卡说明和接线方式
│       ├── stm32f407_discovery/
│       │   └── ...
│       ├── raspberry_pi_pico/
│       │   └── ...
│       └── esp32_devkitc/
│           └── ...
│
├── devices/                            # MCU/SoC 级别的数据
│   ├── stm32f103c8t6/
│   │   ├── device.yaml                 # MCU 架构、内存和能力
│   │   ├── registers.svd               # CMSIS-SVD 寄存器描述
│   │   ├── interrupts.yaml             # 中断信息
│   │   └── memory.yaml                 # Flash/RAM 地址空间
│   ├── stm32f407vgt6/
│   │   └── ...
│   ├── rp2040/
│   │   └── ...
│   └── esp32/
│       └── ...
│
├── startup/                            # MCU 启动文件
│   ├── stm32/
│   │   ├── startup_stm32f103xb.s
│   │   └── startup_stm32f407xx.s
│   ├── rp2040/
│   └── riscv/
│
├── linker/                             # MCU 链接脚本
│   ├── stm32f103c8t6.ld
│   ├── stm32f407vgt6.ld
│   ├── rp2040.ld
│   └── riscv_mcu.ld
│
├── toolchains/                         # CMake 工具链文件
│   ├── native.cmake
│   ├── arm-none-eabi.cmake
│   ├── riscv-none-elf.cmake
│   └── aarch64-linux-gnu.cmake
│
├── cmake/                              # 通用构建模块
│   ├── EmbeddedCommon.cmake
│   ├── SourceDiscovery.cmake
│   ├── FirmwareArtifacts.cmake
│   ├── Native.cmake
│   ├── CortexM.cmake
│   ├── RP2040.cmake
│   └── RiscVMcu.cmake
│
├── vendor/                             # 可选的厂商 SDK、HAL 或子模块
│   ├── cmsis/
│   ├── stm32/
│   ├── pico-sdk/
│   └── README.md
│
├── assets/                             # 开发板图片和可视化资源
│   └── boards/
│       ├── stm32f103_bluepill/
│       │   ├── board.jpg
│       │   └── pinout.png
│       └── ...
│
├── examples/                           # 不同功能的示例应用
│   ├── blink/
│   ├── uart_echo/
│   ├── gpio_interrupt/
│   ├── i2c_sensor/
│   ├── spi_display/
│   └── freertos_demo/
│
├── plugins/                            # 编辑器插件
│   └── vscode-embedded-workbench/
│       ├── package.json
│       ├── src/
│       │   ├── extension.ts
│       │   ├── commands/
│       │   ├── board-view/
│       │   ├── pin-view/
│       │   ├── register-view/
│       │   ├── peripheral-view/
│       │   └── debug-adapter/
│       ├── media/
│       └── README.md
│
├── docs/                               # 项目设计和使用文档
│   ├── getting-started.md
│   ├── board-profile-spec.md
│   ├── backend-development.md
│   ├── adding-a-board.md
│   ├── plugin-architecture.md
│   └── safety-rules.md
│
├── config/                             # 默认配置和本机配置示例
│   ├── defaults.yaml
│   └── toolchains.example.yaml
│
├── .vscode/                            # 轻量 VS Code 任务和调试入口
│   ├── tasks.json
│   ├── launch.json
│   ├── settings.json
│   └── extensions.json
│
├── build/                              # 本地生成的构建产物，不提交
├── reports/                            # Dashboard 和状态报告，不提交
├── .build-config/                      # 当前板卡和构建状态，不提交
├── CMakeLists.txt                      # 项目顶层构建入口
├── CMakePresets.json                   # 通用构建预设
├── requirements.txt                    # scripts 所需 Python 依赖
├── README.md                           # 项目入口说明
├── PROJECT_ROADMAP_CN.md               # 中文长期规划
├── AGENTS.md                           # 自动化修改约束
└── .gitignore
```

### 13.1 必须长期保持简单的核心路径

虽然最终目录可能较多，但用户的日常使用路径必须保持简单：

```text
编写代码：
src/

选择开发板：
python scripts/hw.py configure --board <board_id>

编译：
python scripts/hw.py build

烧录：
python scripts/hw.py flash

调试：
python scripts/hw.py debug-server
python scripts/hw.py debug

查看状态：
python scripts/hw.py status
```

### 13.2 框架内部的数据关系

```text
Board Profile
├── 引用 Device 数据
├── 引用 startup
├── 引用 linker
├── 指定 toolchain
├── 指定 backend
├── 描述引脚和板载资源
└── 描述烧录与调试方式

Device 数据
├── MCU 架构
├── 内存布局
├── 中断信息
└── SVD 寄存器描述

scripts/backend
├── 读取 Board Profile
├── 驱动 CMake 或厂商 SDK
├── 生成固件
├── 执行烧录和调试
└── 输出统一 JSON 状态

VS Code 插件
├── 调用 scripts
├── 读取统一 JSON
├── 展示开发板和引脚
├── 展示寄存器和外设
└── 展示编译、烧录和调试状态
```

### 13.3 最终结构的关键边界

- `src/` 是用户项目代码，不放工程管理脚本。
- `scripts/` 是通用操作层，不放具体应用业务。
- `boards/` 描述开发板，不存放用户程序。
- `devices/` 描述 MCU，不描述某块开发板的板载资源。
- `startup/` 和 `linker/` 由 Board Profile 引用。
- `plugins/` 只负责交互和可视化，不复制底层构建逻辑。
- `build/`、`reports/` 和 `.build-config/` 都是可删除、可重新生成的本地状态。
