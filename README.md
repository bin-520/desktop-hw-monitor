# 桌面硬件温度显示（desktop-hw-monitor）

Windows 桌面上的迷你硬件温度挂件：一个 174×190 的浅色圆角小卡片，常驻屏幕角落，实时显示 7 项硬件指标，带进度条与颜色预警。

- **CPU 温度** / **显卡温度** / **硬盘温度** / **主板温度**
- **风扇转速**
- **内存使用率** / **CPU 使用率**

数据来自 [LibreHardwareMonitorLib](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor)（通过 pythonnet 调用 .NET 库读取主板 Super I/O、CPU、GPU、硬盘传感器），界面用 tkinter Canvas 全自绘，无任何第三方 GUI 依赖。

<!-- 截图：把界面截图放到 docs/screenshot.png 后取消下一行注释 -->
<!-- ![界面截图](docs/screenshot.png) -->

## 特性

- 单文件 Python 源码（`mini.py`，约 460 行），无 GUI 框架依赖
- 无边框悬浮窗，鼠标左键拖动移动位置，位置自动记忆（`hwmon.cfg.json`）
- 按 DPI 自动缩放，高 DPI 屏不糊
- 温度分级配色：正常绿 / 预警橙 / 危险红；无权限读到数据时显示 `--`
- 底部三个快捷操作：**优化内存**（压缩各进程工作集把物理内存还给系统）、**置顶**、**退出**
- 右键菜单同功能；`Esc` 退出
- 后台线程 1 秒采样、界面 400ms 刷新，互不阻塞

## 目录结构

```
mini.py               主程序（界面 + 传感器读取）
libs/                 第三方 .NET DLL（不随仓库提供，见下方“准备依赖”）
HWTempMonitor.spec    PyInstaller 打包：目录版（onedir）
slim.spec             打包：裁剪体积的目录版
onefile_admin.spec    打包：单文件管理员版（当前交付用的就是这个）
deploy4.py            打包产物部署脚本（重命名 exe、写使用说明）
fetch_libs.py         自动下载 libs 下两个 DLL
```

## 准备依赖

### 1. Python 依赖

```bash
pip install -r requirements.txt
```

需要 **Python 3.9+（64 位）**，且必须带 **tkinter**（Windows 官方安装包默认包含；精简版/绿色版 Python 常常缺失，会提示“当前 Python 缺少 tkinter”）。

`pythonnet` 提供 `clr` 模块，用来加载 .NET 的传感器库。

### 2. 两个第三方 DLL

`libs/LibreHardwareMonitorLib.dll` 和 `libs/HidSharp.dll` 是 NuGet 上的二进制包，仓库不存放二进制文件，用脚本自动拉取：

```bash
python fetch_libs.py
```

脚本从 nuget.org 下载 `LibreHardwareMonitorLib 0.9.4` 与 `HidSharp 2.1.0`，把 DLL 解到 `libs/` 下。也可以手动下载 nupkg（本质是 zip）后解压，取 `lib/net472/LibreHardwareMonitorLib.dll` 与 `lib/net45/HidSharp.dll`。

### 3. 图标（仅打包需要）

打包配置里引用了 `icon.ico`。直接跑源码不需要；要打包 exe 时请放一个 `icon.ico` 到项目根目录，或把三个 spec 里的 `icon=['icon.ico']` 和 `datas` 中的 `('icon.ico', '.')` 删掉。

## 运行

```bash
python mini.py
```

程序启动时会检测管理员权限，非管理员会自动用 `ShellExecuteW(..., "runas", ...)` 提权重启（读 CPU 温度、主板温度、硬盘温度、风扇转速都依赖 LibreHardwareMonitor 的内核驱动，**必须管理员**）。

不想提权（例如调试界面、或做开机静默自启）时：

```bash
python mini.py --no-elevate
```

此时只有 **显卡温度 / 内存使用 / CPU 使用** 能读到，其余显示 `--`。

## 打包成 exe

三个 spec 都指向 `mini.py`，区别只是打包形态和体积优化：

```bash
# 目录版（onedir），产物 dist/HWTempMonitor/
python -m PyInstaller HWTempMonitor.spec --noconfirm --clean

# 裁剪体积版（onedir），产物 dist_slim/HWTempMonitor/
python -m PyInstaller slim.spec --noconfirm --distpath dist_slim --workpath build_slim

# 单文件版（onefile，管理员清单），产物 dist_oneadmin/HWTempMonitor.exe
python -m PyInstaller onefile_admin.spec --noconfirm --distpath dist_oneadmin --workpath build_oneadmin
```

三个 spec 都设置了 `uac_admin=True`，打出来的 exe 带 `requireAdministrator` 清单，双击即弹 UAC。

体积优化说明：`slim.spec` / `onefile_admin.spec` 通过 `excludes` 排除 ssl、hashlib、lzma、bz2、decimal、multiprocessing、sqlite3、asyncio、email、http、urllib、xml 等未使用模块，目录体积从 29MB 降到约 24.7MB、单文件约 12MB。**注意 `socket` / `select` 不能排除**（psutil 依赖，排除后启动即报 `ModuleNotFoundError: No module named 'socket'`）。

## 实现要点 / 踩过的坑

- **主板温度为什么以前读不到**：温度传感器挂在主板的 `SuperIO` 子设备（Nuvoton NCT6798D）下，`hw.HardwareType` 返回的是 `SuperIO` 而不是 `Motherboard`。代码里必须遍历 `hw.SubHardware` 再取 `Temperature`，否则会被 `elif htype == "Motherboard"` 过滤掉。风扇转速同理。
- **主板温度取值**：优先取名称以 `#1` 结尾的那路温度（实测即 CPU 附近温度），否则取多路中的最大值；并过滤 5–110°C 之外的无效读数。
- **onefile + uac_admin**：老版本 PyInstaller 会破坏自解压归档（报 `Could not load PyInstaller's embedded PKG archive`），6.x 实测正常。另外**不要**用二进制方式改 exe 里的 `requireAdministrator` 字符串，会破坏并行配置（`WinError 14001`），要换权限必须用 spec 重新打包。
- **PyInstaller `--clean` 大批量删除**：会触发系统的批量删除保护，改用 `--distpath` / `--workpath` 换新目录更稳。
- **LHM 驱动文件**：管理员版运行时会在程序目录生成 `*.sys` 驱动（服务名 `R0<exe名>`）；进程被强杀后驱动仍驻留，文件删不掉，需重启或管理员权限清理。
- **高 DPI**：窗口尺寸、字体、坐标全部乘以 `dpi/96`，避免缩放屏上文字与进度条错位。

## 已知限制

- 仅 Windows。依赖 LibreHardwareMonitor 支持的硬件；个别主板/笔记本的传感器命名不同，可能读不到主板温度或风扇转速（显示 `--`）。
- 读取 CPU/主板/硬盘温度需要管理员权限，这是内核驱动读 MSR / SMBus 的硬性要求，不是程序选择。
- 内存“优化”调用 `EmptyWorkingSet` 压缩工作集，属于温和做法，实际释放量取决于系统负载。

## 第三方组件

- [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor) — MPL-2.0
- [HidSharp](https://github.com/IntergatedCircuits/HidSharp) — Apache-2.0
- [psutil](https://github.com/giampaolo/psutil) — BSD-3-Clause

## License

MIT
