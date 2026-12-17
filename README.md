# Yoga Slim 7x 83ED · macOS 27.3 交接

**2026-12-17 更新｜第一台已从内置 SSD 默认启动 26C60。** 512 GB 移动硬盘已安全推出。开机等倒计时选第 1 项即可。机主确认已进入桌面并连上 Wi-Fi。无需再进 Ubuntu 做这次迁移。

| 现在要做的事 | 入口 |
| --- | --- |
| 从另一台电脑接手 | [本次改动、验收和回退](docs/26c60-internal.md) · [接下来的顺序和通过条件](docs/next.md) |
| 核对作者已做的功能 | [逐项差距、来源与证据](docs/upstream-gap.md) · [固定上游 b7eb8dd](https://github.com/sqlsec/Snapdragon-Hackintosh/tree/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6) |
| 给第二台同型号电脑装机 | [两块盘的复用方法与从零安装步骤](docs/second-83ed.md) · [生成第二台的文本模板](tools/prepare-second.py) |
| 检查本次迁移记录 | [内置主菜单](config/26c60/y83top.toml) · [34 个文件的摘要和加载项](evidence/26c60-internal.json) · [只读校验器](tools/verify-26c60.py) |

## 第一台的启动和回退

| 场景 | 选择 |
| --- | --- |
| 日常开机 | 内置第 1 项 `Full height - 27.3 26C60 (default)`，`kc-26`，Darwin 和 7 个 KPI 均为 27.3.0 |
| 新版异常 | 同菜单第 2 项 `Full height - verified fallback`，独立的 `kc-b38`，保留无胶囊全高屏 |
| 顶层菜单异常 | F12 选 `Yoga 83ED RAM trial`。另有外屏、CPU 60 Hz 和早期 8 GiB 恢复路径。Windows Boot Manager 仍排固件第二位 |

**不要按移动硬盘的编号选内置项。** 外接第 4 项的内容已迁入内置第 1 项。内置第 4 项是旧显示对照，会重新出现胶囊。两个旧回退菜单仍使用 [y83ram.toml](config/panel34/y83ram.toml) 和 [unixnu.toml](config/panel34/unixnu.toml)。该目录里的旧 `y83top.toml` 已退役。

本次读回 12 核、32 GiB、内屏 2944 × 1840、200%（1472 × 920 点）、90 Hz、Display P3、顶部安全区 0 点。未接盘加载 87 项，接回后 92 项，差值已对上。**仍需跟进电池健康和限充、联网耗时和私有地址、NPU 精度、广色域下的深色帧缓冲与外设实测。** 冷启动留到下次正常开机观察。

## 在维护电脑复核

使用 Python 3.11 或更高版本。已有仓库先检查 `git status -sb`，确认本地更改已保存，在干净的 main 上用 `git pull --ff-only`。首次接手可运行以下命令。

```sh
git clone https://github.com/dumike/yoga-83ed-macos-handoff.git
cd yoga-83ed-macos-handoff
python3 -B tools/verify-26c60.py
python3 -B tools/verify.py
```

Windows 可用 `py -3.13` 代替 `python3`。第一条检查迁移的公开记录，第二条还检查早期基线和文件校验和。只有传入[对应的私有副本](docs/26c60-internal.md#verify)才会比对实际文件。这些命令不会连接 Yoga 或启动系统。

## 版本索引

- 12 月 17 日的[夜间构建](docs/2026-12-17.md)、[外接试启动](docs/26c60-trial.md)、[NPU 复现](docs/26c60-npu-repro.md)和[内置迁移](docs/26c60-internal.md)按发生顺序排列。`verify-b7eb8dd.py` 只对应迁移前的那一组内外盘。
- [12 月 16 日记录](docs/2026-12-16.md)、[旧内存方案](docs/memory.md)、[无线和 HiDPI](docs/wireless-display.md)、[触控板](docs/trackpad.md)、[早期图形问题](docs/changes.md)供追溯。早期 `0034`、停用功耗服务、全局 sRGB 和旧主菜单不再作为装机步骤。
- [原作者安装说明](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/docs/zh-CN/install.md) · [本机图形构建源](https://github.com/dumike/x1e-metal-build/tree/0e66b2b1ada7b3bbb1567db00df3af7ef8bd8d41) · [面板选择器](patches/yoga-panel-choice.patch) · [缩放应用源码](macos/YogaDisplay-v3.1.js)。

本仓库公开操作方法、配置模板、源码差异和脱敏结果。**第二台必须重新生成身份、磁盘边界和引导包。** Apple 文件、固件、真实设备树、引导镜像、私有备份、原始日志、账号与 SSH 授权资料均不随仓库分发。
