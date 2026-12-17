# Yoga Slim 7x 83ED · macOS 27.3 开发交接

**2026-12-17 上午，外接 26C60 已实机启动。内置默认仍为 b7eb8dd 全高版。** 两套引导使用同一个 26C60 系统盘。关机后直接按电源会进入内置版，Wi-Fi、无药丸、照片和天气修复保留。512 GB 外接盘已正常推出。Windows 仍是固件第二项。

**换维护电脑先读 [本次验收和下一步](docs/26c60-trial.md)** · [三轮 NPU 数据](evidence/26c60-trial.json) · [精度问题复现](docs/26c60-npu-repro.md) · [两套引导的文件摘要](evidence/b7eb8dd.json)

| 区别 | 内置默认 | 外接试验 |
|---|---|---|
| Darwin / KPI | 25.5.0 / 27.2.0 | 27.3.0 / 27.3.0 |
| 已匹配加载项 | 91 | 92，含 CdspNpu |
| 启动菜单 | 首项 Full height - b7eb8dd | 仅在 Yoga 83ED USB - 32 GiB 中选第 4 项 26C60 - 27.3 - Full height + NPU |

**内置第 4 项是旧的 subtype 1986，会重新出现药丸。** 外接第 4 项已验收，无需为了确认版本而重复试启动。NPU 的 FP16 图测试有输出，W8A8 与 Q4 转 FP16 精度检查未通过。未安装系统级替代服务。下一步是内置迁移，需用 Ubuntu Live，重启前先通知机主。

在签出目录用 Python 3.11+ 运行 `python3 tools/verify-b7eb8dd.py` 核对记录。带私有副本的用法见[验收记录](docs/26c60-trial.md#核对两套文件)。[当日早先的构建和回退记录](docs/2026-12-17.md)仍保留。不要把旧 0034 叠加到这套构建。

---

## 2026-12-16 历史快照

下文的“当前”“现役”和启动顺序均指 12 月 16 日的状态。涉及配置、版本和菜单时请先对照上面的新记录。

**2026-12-16 晚｜第一台已按长期默认项自动进入桌面。** Snapdragon X Elite，32 GiB，26C60，原生 Adreno Metal v59 加纹理修复。内屏 2944 × 1840、200%（1472 × 920 点）、90 Hz、Display P3。无空闲胶囊。机主确认音量与亮度提示、访达全屏和点击正常。

| 目标 | 从这里开始 |
| --- | --- |
| 今晚在另一台电脑继续 | [按优先级排查、只读命令与未完成项](docs/next.md) |
| 理解今天做了什么、哪些尝试失败 | [12 月 16 日实机交接与经验教训](docs/2026-12-16.md) |
| 给第二台同型号 Yoga 装同样配置 | [制盘、构建、文件摆放、回退与验收](docs/second-83ed.md) |
| 和其他 AI 或维护者对照 | [当前结构化记录](evidence/panel34.json) · [现役三份菜单](config/panel34/) · [作者固定版本](https://github.com/sqlsec/Snapdragon-Hackintosh/tree/3563c007c6de461a9c6899f8e0ffe091dbd8e971) |

## 第一台怎么开机

正常启动即可。固件第一个入口仍显示 `Yoga 83ED Full height test`。倒计时 10 秒选第 1 项，含 0034 内存补丁。要保留无胶囊而回到上一套内核，选同菜单第 2 项 `Full height - verified fallback`。菜单加载失败时按 F12 选 `Yoga 83ED RAM trial`。它还提供外屏和 CPU 60 Hz 模式。Windows 和原版 UniXNU 8 GiB 入口保留。

**不要将第一台的磁盘文件复制到第二台。** 设备身份、APFS 标识与磁盘安全写入范围必须逐机核对。这里提供配置、源码差异和验证方法。Apple 系统与 SDK、内核、EFI、固件、设备树成品、备份和访问资料均留在本地。

## 在另一台电脑继续

```sh
git clone https://github.com/dumike/yoga-83ed-macos-handoff.git
cd yoga-83ed-macos-handoff
python3 tools/verify.py
python3 tools/verify-panel.py
```

已有仓库先检查 `git status -sb`，在干净的 main 上执行 `git pull --ff-only`。使用 Python 3.11 以上，Windows 可用 `py -3.13`。这两条检查均为离线操作。

- [当前菜单核验](tools/verify-panel.py)可选核对独立装机目录。[显示配置生成器](tools/prepare-panel.py)从本机私有 ADT 派生显示配置。[显示选择器 v3.1](macos/YogaDisplay-v3.1.js)用于 macOS。
- **旧版证据保留原路径**。`baseline.json`、`config/y83ram.toml`、`config/unixnu.toml`、`tools/verify.py` 及 `tools/build-efi.sh` 描述或核验 [912b399 时的版本](https://github.com/dumike/yoga-83ed-macos-handoff/tree/912b39996da49c53201b274ca832d45f0af5e9ae)。这些记录包括旧版 sRGB 方案、已归档的内核和先前 9 GiB 测试。当前菜单以 `config/panel34/` 为准。
- [已核验的广色域构建](https://github.com/dumike/x1e-metal-build/actions/runs/49730370597)与[较早的音频及视频构建](https://github.com/dumike/x1e-metal-build/actions/runs/49503837906)有不同用途。构建产物可能过期，复现时核对固定提交。

## 分项资料

| 主题 | 资料 |
| --- | --- |
| 输入 | [轻点、拖移、手势](docs/trackpad.md) · [只读检查](tools/trackpad83.sh) |
| 启动与内存 | [基础 EFI 构建](docs/development.md) · [高地址引导](docs/memory.md) · [早期内核样本](docs/kernel.md) · [面板选择器](patches/yoga-panel-choice.patch) |
| 无线与外设 | [AWDL 和 HiDPI 历史测试](docs/wireless-display.md) · [初始化脚本](macos/yoga83ed-audio-awdl) · [服务定义](macos/local.yoga83ed.audio-awdl.plist) · [传感器](tools/sensor-copy.py) |
| 早期故障 | [启动和图形](docs/changes.md) · [内存和磁盘](docs/updates.md) · [照片故障记录](docs/photos.md) · [实机复查](docs/checks.md) |

下一轮重点是冷启动、Wi-Fi 私有地址、隔空投送实传、传感器完成状态和 0034 稳定性。合盖睡眠与摄像头等待上游。
