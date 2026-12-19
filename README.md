# Yoga Slim 7x 83ED · macOS 27.3 交接

**2026-12-19 更新（双机 `5057ceb` 与遗留问题总账）｜两台 83ED 均已更新至上游 [`5057ceb`](https://github.com/sqlsec/Snapdragon-Hackintosh/commit/5057ceb07ad04c1c72740349e64fd7367c243d57)（含 PR #17 HID 死锁修复、PR #20 Metal 修复、`FairPlayIOKit`、SMC 电池健康），并完成 GPU 共享着色器缓存同步与第二台 Clash TUN 劫持 NTP 校时修复。不启 NPU 时两台已连续稳定运行近 4 小时、长时熄屏零重启。** 详见 [**双机当前状态、已排雷项与待等上游修复的问题总账**](docs/2026-12-19-status-and-known-issues.md)（含 NPU/CDSP 重启、上游 #24 `mockfs`、#22 SMMU 偏移、5103 改密、摄像头激活前置条件等完整避坑清单）。

**2026-12-18 更新（摄像头）｜第二台原生 OV02C10 CMIO 系统摄像头已完成免付费开发者账号激活、`WindowServer` 隐私指示灯（`SILManagerAssets`）修复，并验证重启切回原默认第 5 项（`lp-sip0=2050`）后仍自动保持 `[activated enabled]`、枚举 `X1E FaceTime HD Camera`，且 `second-runtime.sh --entry-5` 113 项检查零回归通过。** [详细根因、实测与回退步骤](docs/second-camera-cmio.md)。默认启动项仍为第 5 项 `fix48`（`lp-sip0=2050`），第 6 项 `cam2051` 仅为手动按 6 进入的一次性维护入口。第 5 项下的实拍复测及微信/腾讯会议待安装后补测。

**2026-12-18 更新｜第二台找回第一台六项改动，分成五份补丁，内置默认第 5 项已拔盘启动，Siri 设置和手势实测通过。** [本次验收与回退步骤](docs/second-fixes.md)。固件顺序未改，macOS 在 Windows 前面。UniXNU 倒计时 20 秒，原第 1 项完整保留，可用方向键选回。第 3 项曾两次无法进入桌面。

**2026-12-17 更新｜第一台关机卡住后自行重启的修复已装入内置主内核。** 只延长超时到 90 秒后曾复发。本次修复传感器文件引用并细化关机保护。机主从苹果菜单关机，电源灯很快熄灭，观察 1 分钟仍保持关机。新内核实测通过 1 次，连续稳定性及上次 APFS 卸载状态待复查。

| 任务 | 入口 |
| --- | --- |
| **2026-12-19 双机状态与遗留问题总账** | [**`5057ceb` 已修复项、未修 BUG、避坑红线与未测清单（先看这里）**](docs/2026-12-19-status-and-known-issues.md) |
| **新机装机与全量 Bug Fix 清单** | [按阶段逐项核对的 22 项检查清单（防漏掉）](docs/new-machine-checklist.md) |
| 第二台原生 CMIO 摄像头 | [激活、SIL 修复与重启持久性记录](docs/second-camera-cmio.md) · [含维护项的 6 项菜单](config/second-camera/y83top.toml) · [脱敏验收记录](evidence/second-camera-cmio.json) · [离线校验](tools/verify-second-camera.py) · [桌面只读检查](tools/second-camera-check.sh) |
| 第二台从安装到自动启动 | [安装实录、故障及逐项对照](docs/second-install.md) · [第二台菜单](config/second-26c60/y83top.toml) · [自动开机实测](evidence/second-autoboot.json) |
| 第二台最新内核和补丁 | [五份补丁与六项验收](docs/second-fixes.md) · [新菜单](config/second-fixes/y83top.toml) · [检查新版](tools/verify-second-fixes.py) · [桌面检查，传入 `--entry-5`](tools/second-runtime.sh) |
| 登录密码更改失败（5103） | [管理员已成功改密一次，临时标记已撤回](docs/26c60-login-password.md) · [脱敏验收记录](evidence/26c60-login-password.json) |
| 关机实测 | [复发原因、内核修复和验收](docs/26c60-shutdown-fix.md) · [两份补丁与回归程序](patches/26c60-shutdown/) · [脱敏读数](evidence/26c60-shutdown-fix.json) |
| 从另一台电脑接手 | [下一步](docs/next.md) · [音频和环境光](docs/26c60-audio.md) · [此前的 90 秒配置与启动项整理](docs/26c60-shutdown.md) |
| 核对第一台当前版本 | [主菜单](config/26c60-shutdown/y83top.toml) · [主内核身份与回读](docs/26c60-shutdown-fix.md#verify) · [只读校验器](tools/verify-shutdown.py) |
| 追溯迁移基线 | [26C60 迁入内置](docs/26c60-internal.md) · [当时的 34 个文件](evidence/26c60-internal.json) |
| 核对作者已做的功能 | [上游差距及后续变化](docs/upstream-gap.md) · [固定上游 b7eb8dd](https://github.com/sqlsec/Snapdragon-Hackintosh/tree/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6) |
| 给第二台同型号电脑装机 | [两块盘的复用方法与从零安装步骤](docs/second-83ed.md) · [新版模板生成与验证](docs/build-26c60.md#kit) · [关机补丁必查项](docs/second-83ed.md#shutdown) · [音频检查](docs/second-83ed.md#audio) |

## 第一台的启动和回退

| 场景 | 选择 |
| --- | --- |
| 日常开机 | 固件第一项 `Yoga 83ED - macOS 27.3`。内置 UniXNU 倒计时 10 秒，默认第 1 项 `macOS 27.3  (32 GB, 90 Hz)`，`kc-26` |
| 默认内核异常 | 同一菜单第 2 项 `macOS  (previous kernel, 90 Hz)`，独立 `kc-b38`，保留无胶囊全高屏和旧超时值 |
| Windows | F12 选 Windows Boot Manager，仍为固件第二项。旧 RAM trial 和 8 GiB 已从启动顺序收起，文件保留 |

**内置菜单只列两项 macOS。** 最新主项 `kc-26` 的 SHA-256 以 `1ea19596` 开头。主项保留 `x1e-shutdown-timeout=90`。若 Data 卷仍未卸载，保护仍可能复位。旧外盘第 4 项、单看 Darwin 版本和超时参数都不能证明有这两份补丁。

本轮 87 项加载记录匹配。12 核、32 GiB、2944 × 1840、200%（1472 × 920 点）、90 Hz、Display P3、顶部安全区 0 点、Wi-Fi IPv4 正常。音频和环境光任务已验证开机自动运行，退出码 0，音频阶段 70，传感器 11/11。第二台用新工具包生成脚本并单独编译主内核。NPU 安装和复测仍暂停。

## 在维护电脑复核

使用 Python 3.11 或更高版本。已有仓库先检查 `git status -sb`，确认本地更改已保存，在干净的 main 上用 `git pull --ff-only`。首次接手可运行以下命令。

```sh
git clone https://github.com/dumike/yoga-83ed-macos-handoff.git
cd yoga-83ed-macos-handoff
python3 -B tools/verify-shutdown.py
python3 -B tools/verify-26c60.py
python3 -B tools/verify.py
```

Windows 可用 `py -3.13` 代替 `python3`。三条校验命令依次检查当前菜单、补丁与验收记录、历史迁移基线及仓库校验和。核对实际文件时区分[当前私有副本](docs/26c60-shutdown-fix.md#verify)和[迁移时副本](docs/26c60-internal.md#verify)。这些命令不会连接 Yoga 或启动系统。

## 版本索引

- 12 月 17 日的[夜间构建](docs/2026-12-17.md)、[外接试启动](docs/26c60-trial.md)、[NPU 复现](docs/26c60-npu-repro.md)和[内置迁移](docs/26c60-internal.md)按发生顺序排列。`verify-b7eb8dd.py` 只对应迁移前的那一组内外盘。
- [12 月 16 日记录](docs/2026-12-16.md)、[旧内存方案](docs/memory.md)、[无线和 HiDPI](docs/wireless-display.md)、[触控板](docs/trackpad.md)、[早期图形问题](docs/changes.md)供追溯。早期 `0034`、停用功耗服务、全局 sRGB 和旧主菜单不再作为装机步骤。
- [原作者安装说明](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/docs/zh-CN/install.md) · [本机图形构建源](https://github.com/dumike/x1e-metal-build/tree/0e66b2b1ada7b3bbb1567db00df3af7ef8bd8d41) · [面板选择器](patches/yoga-panel-choice.patch) · [缩放应用源码](macos/YogaDisplay-v3.1.js)。

本仓库公开操作方法、配置模板、源码差异和脱敏结果。**第二台必须重新生成身份、磁盘边界和引导包。** Apple 文件、固件、真实设备树、引导镜像、私有备份、原始日志、账号与 SSH 授权资料均不随仓库分发。
