# Yoga Slim 7x 83ED · macOS 27.3 开发交接

**2026-12-16 · Snapdragon X Elite 32 GiB · 26C60 · Adreno Metal v59 · 90 Hz · 2 倍 HiDPI**

Yoga 已在未指定一次性启动项的情况下自动进入 macOS。当前首选项仍显示 `Yoga 83ED RAM trial`，其次是 Windows Boot Manager、原版 UniXNU 8 GiB 回退。[无线、显示和启动任务更新](docs/wireless-display.md)｜AWDL 修复后首次实测从加入网络至认证约 0.057 秒，内屏和外屏 90 Hz 共用修复版内核。

实机复测通过。两轮加入网络到链路可用分别为 0.30544 秒、0.29462 秒。作者的 **9 档 HiDPI** 均已枚举。桌面 [Yoga 显示缩放](docs/wireless-display.md#桌面缩放选择器) 只列内屏 90 Hz 的 2 倍模式，推荐 1472 × 920。

## 换电脑接着做

```sh
git clone https://github.com/dumike/yoga-83ed-macos-handoff.git
cd yoga-83ed-macos-handoff
python3 tools/verify.py
```

校验使用 Python 3.11 或更新版本及标准库，在 Windows 也可用 `py -3.13 tools/verify.py`。拉取、校验、修改源码均无需连接 Yoga。已克隆这个仓库的电脑可以在干净的 main 分支执行 `git pull --ff-only`。

| 开发任务 | 可编辑文件与记录 |
| --- | --- |
| 排查触控板 | [轻点拖移、拖移锁定和桌面切换](docs/trackpad.md) · [只读检查](tools/trackpad83.sh) |
| 核对无线和显示 | [两份菜单和无线修复](docs/wireless-display.md) · [模式与外设复查](tools/desktop83.sh) · [脱敏数据](evidence/wireless-display.json) |
| 重建独立引导程序 | [构建步骤](docs/development.md) · [DarwinBoot 选址补丁](patches/y83-high.patch) · [UniXNU 配置路径补丁](patches/y83-menu.patch) · [菜单](config/y83ram.toml) |
| 核实内存和扩容 | [内存接管原理](docs/memory.md) · [磁盘与其他改动](docs/updates.md) · [两轮启动数据](evidence/Yoga-83ED-verification.json) |
| 调整开机初始化 | [音频、AWDL、传感器脚本](macos/yoga83ed-audio-awdl) · [LaunchDaemon](macos/local.yoga83ed.audio-awdl.plist) · [传感器副本处理](tools/sensor-copy.py) |
| 排查网络、应用和显示 | [复查任务](docs/next.md) · [筛选 Wi‑Fi 时间线](tools/wifi-timeline.sh) · [照片与内屏色彩配置](docs/photos.md) |
| 核对内核 | [11 项核查说明](docs/kernel.md) · [35 个代码样本摘要](evidence/Yoga-83ED-kernel-evidence.json) · [本地验证脚本](tools/verify-kernel.py) |
| 了解前后差异 | [当前基线](baseline.json) · [第一轮修复](docs/changes.md) · [第二轮修改](docs/updates.md) · [实机只读核验](docs/checks.md) |

## 已确认的实机状态

- **内存**　保留 8 GiB 启动窗口并移到高地址，现有内核额外接管 5,766,656 页。装机读数为 32 GiB，系统可用 29.998 GiB。一次性启动与永久默认启动各完成 9 GiB 逐块读写，交换用量为零。
- **启动和磁盘**　默认菜单首项为内屏原生 GPU，倒计时 8 秒。第二项外屏，第三、四项分别是旧版 CPU 60 Hz 和旧版原生内屏 90 Hz 回退。8 GiB 菜单另由固件 F12 进入。APFS 已从 48 GiB 扩至 914.03 GB。临时扩容项和失败的直接 30 GiB 项均已撤下。
- **显示与应用**　内屏采用 sRGB，照片 4 次未新增崩溃，代价是限制广色域。天气 3 次未复现渲染目标分配异常，根因待查。
- **触控板**　[单指轻点拖移](docs/trackpad.md)已由使用者实测通过。轻点两下标题栏，第二下不抬手就能移动窗口。保留三指轻扫，拖移锁定关闭。
- **外设**　自动初始化后音频阶段 70、AWDL 启动和挂接为 1、模式 4、传感器响应 11/11。未完成隔空投送实传、蓝牙配对、外屏热插拔、长时间睡眠和续航测试。

## 来源与范围

基础版本为 [sqlsec/Snapdragon-Hackintosh @ 3563c00](https://github.com/sqlsec/Snapdragon-Hackintosh/tree/3563c007c6de461a9c6899f8e0ffe091dbd8e971)。[图形、音频和视频构建记录](https://github.com/dumike/x1e-metal-build/actions/runs/49503837906)保留在原构建仓库。本次高地址引导与开机脚本是这台机器的独立改动。已向上游反馈 [内存 #4](https://github.com/sqlsec/Snapdragon-Hackintosh/issues/4#issuecomment-7742640269) 和 [照片 #5](https://github.com/sqlsec/Snapdragon-Hackintosh/issues/5)。无线问题在本机处理。

[12 月 15 日最初的交接快照](https://github.com/dumike/yoga-83ed-macos-handoff/tree/f8128af571d51d519773534737adc3ea8f582da8)可用于对照。此仓库公开源码差异、配置与技术记录。系统镜像、内核集合、固件、实际 EFI 文件、密钥、账户、网络标识、整份日志及个人数据留在本地。不要把构建输出直接覆盖到另一台电脑的启动分区。
