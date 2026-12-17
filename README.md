# Yoga Slim 7x 83ED · macOS 27.3 交接

**2026-12-17 更新｜第一台音频与环境光初始化已恢复。** 保留 90 秒关机设置，启动任务退出码从 4 变为 0，音频阶段 70，传感器 11 项请求全部成功。在 macOS 完成，未重启。下一次正常开机先[复查自动运行](docs/26c60-audio.md#verify)，避免重复安装。

| 任务 | 入口 |
| --- | --- |
| 最新实测 | [音频与传感器修复、听测边界和回退](docs/26c60-audio.md) · [第一台实际读数](evidence/26c60-shutdown.json) |
| 从另一台电脑接手 | [关机证据、启动项整理、验收和回退](docs/26c60-shutdown.md) · [下一步](docs/next.md) |
| 核对第一台当前版本 | [主菜单](config/26c60-shutdown/y83top.toml) · [两次文件差异及验收](evidence/26c60-shutdown.json) · [只读校验器](tools/verify-shutdown.py) |
| 追溯迁移基线 | [26C60 迁入内置](docs/26c60-internal.md) · [当时的 34 个文件](evidence/26c60-internal.json) |
| 核对作者已做的功能 | [上游差距及后续变化](docs/upstream-gap.md) · [固定上游 b7eb8dd](https://github.com/sqlsec/Snapdragon-Hackintosh/tree/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6) |
| 给第二台同型号电脑装机 | [两块盘的复用方法与从零安装步骤](docs/second-83ed.md) · [新版模板生成与验证](docs/build-26c60.md#kit) · [音频安装检查](docs/second-83ed.md#audio) |

## 第一台的启动和回退

| 场景 | 选择 |
| --- | --- |
| 日常开机 | 固件第一项 `Yoga 83ED - macOS 27.3`。内置 UniXNU 倒计时 10 秒，默认第 1 项 `macOS 27.3  (32 GB, 90 Hz)`，`kc-26` |
| 默认内核异常 | 同一菜单第 2 项 `macOS  (previous kernel, 90 Hz)`，独立 `kc-b38`，保留无胶囊全高屏和旧超时值 |
| Windows | F12 选 Windows Boot Manager，仍为固件第二项。旧 RAM trial 和 8 GiB 已从启动顺序收起，文件保留 |

**内置菜单只列两项 macOS。** 早先外盘第 4 项已迁入，随后内置主内核单独更新。请按名称辨认。此次关机维护只整理菜单和固件启动项，使用作者提供的超时参数，将主项关机和重启共用的看门狗上限从 15 秒改为 90 秒。正常关机无需等满 90 秒，数据卷卸载延迟原因仍待查。

16:03 已核对 26C60、12 核、32 GiB、内屏 2944 × 1840、200%（1472 × 920 点）、90 Hz、Display P3、顶部安全区 0 点和 Wi-Fi IPv4。机主已确认苹果菜单关机后电源灯熄灭，未再自动开机。随后安装的[脚本补丁](patches/26c60-shutdown-audio.patch)已回读通过。第二台使用新生成的 `yoga83ed-audio-awdl`，不要直接复制仓库 `macos/` 下的历史基线。NPU 安装和复测继续暂停。

## 在维护电脑复核

使用 Python 3.11 或更高版本。已有仓库先检查 `git status -sb`，确认本地更改已保存，在干净的 main 上用 `git pull --ff-only`。首次接手可运行以下命令。

```sh
git clone https://github.com/dumike/yoga-83ed-macos-handoff.git
cd yoga-83ed-macos-handoff
python3 -B tools/verify-shutdown.py
python3 -B tools/verify-26c60.py
python3 -B tools/verify.py
```

Windows 可用 `py -3.13` 代替 `python3`。三条校验命令依次检查当前菜单与音频传感器记录、历史迁移基线及仓库校验和。核对实际文件时区分[当前私有副本](docs/26c60-shutdown.md#从维护电脑复查)和[迁移时副本](docs/26c60-internal.md#verify)。这些命令不会连接 Yoga 或启动系统。

## 版本索引

- 12 月 17 日的[夜间构建](docs/2026-12-17.md)、[外接试启动](docs/26c60-trial.md)、[NPU 复现](docs/26c60-npu-repro.md)和[内置迁移](docs/26c60-internal.md)按发生顺序排列。`verify-b7eb8dd.py` 只对应迁移前的那一组内外盘。
- [12 月 16 日记录](docs/2026-12-16.md)、[旧内存方案](docs/memory.md)、[无线和 HiDPI](docs/wireless-display.md)、[触控板](docs/trackpad.md)、[早期图形问题](docs/changes.md)供追溯。早期 `0034`、停用功耗服务、全局 sRGB 和旧主菜单不再作为装机步骤。
- [原作者安装说明](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/docs/zh-CN/install.md) · [本机图形构建源](https://github.com/dumike/x1e-metal-build/tree/0e66b2b1ada7b3bbb1567db00df3af7ef8bd8d41) · [面板选择器](patches/yoga-panel-choice.patch) · [缩放应用源码](macos/YogaDisplay-v3.1.js)。

本仓库公开操作方法、配置模板、源码差异和脱敏结果。**第二台必须重新生成身份、磁盘边界和引导包。** Apple 文件、固件、真实设备树、引导镜像、私有备份、原始日志、账号与 SSH 授权资料均不随仓库分发。
