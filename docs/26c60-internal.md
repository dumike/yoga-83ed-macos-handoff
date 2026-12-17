# Yoga 83ED · 2026 年 12 月 17 日内置 26C60 迁移

> **这是刚迁入内置时的历史快照。** 后续先更新了主内核并整理固件顺序和菜单，关机超时复发后又更新了一次主内核。下文所述旧 F12 名称、四项菜单、参数及文件摘要只供还原当时状态。请先读[当前配置、关机验收和回退](26c60-shutdown-fix.md)。

对应 [维护交接 92061cc](https://github.com/dumike/yoga-83ed-macos-handoff/blob/92061cc75690271f3785b80da3ae3885a41d792f/docs/26c60-trial.md) 与 [作者 b7eb8dd 的 26C60 分支说明](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/docs/zh-CN/install.md)。这份记录只适用于这台 Yoga。另一台同型号电脑需要准备自己的设备树、系统和备份。

[首页](../README.md) · [新内置清单](../evidence/26c60-internal.json) · [上游对照](upstream-gap.md) · [待办](next.md) · [第二台安装](second-83ed.md)

**迁移已完成。** 第一台的系统盘原来就是 26C60。这次更换的是内置 UniXNU 的默认内核集合及其配套文件。无需外接硬盘。

## 开机和恢复

- 日常直接开机即可。内置第一项 `1  Full height - 27.3 26C60 (default)` 通过 `Y83TOP.efi`、`y83top.toml`、`Drivers/Y83B7.efi` 加载 `Payloads/kc-26.macho`，全高屏使用同前缀的 `.zro`。
- 若新版无法进入桌面，在内置菜单倒计时结束前选第 2 项 `Full height - verified fallback`。它独立使用旧的 `kc-b38`，仍为全高内屏。第 4 项是会显示黑胶囊的旧对照，不能按外接盘的编号选。
- 若上述菜单不出现，按 F12 选 `Yoga 83ED RAM trial` 使用其他回退选项。Windows Boot Manager 排在固件第二位。没有设置一次性 BootNext。
- 更换前的 `kc-b7` 与菜单保存在维护电脑的完整备份中。第 2 项与该备份是两个不同的恢复途径。这次只迁移了独立 UniXNU 分区中的文件。未改动 Windows、APFS、iSC、分区表、固件顺序、NPU 系统服务或电池策略。

## 实施与核对

1. 维护前通过固定 SSH 主机密钥读到原系统 26C60、Darwin 25.5.0、KPI 27.2.0、91 项加载记录。系统版本号本身不足以辨认内核。
2. 仓库检查器通过内置 8 个和外接 13 个关键文件，外接第 4 项参数与内置第 1 项逐字相同，包含 `y83-panel=2` 与 `x1e-camera=3`。保留两处本机 Wi-Fi 修复，据构建记录沿用作者的 42 项默认补丁，未另加旧 0034。未选外接第 5 项对照组。
3. 取自 Apple 26C60 恢复包的 vma2 文件 SHA-256 与作者构建脚本一致。使用[作者校验器](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/tools/stage1-kc/verify_26c60.py)和交接固定的解析器，核对 107 个成员、440 个不重叠段、93 个 Apple 扩展标识及 3 个信任缓存模块。重新从设备树派生全高模式，结果与外接的 `.zro` 一致。
4. 临时 Ubuntu 下按分区标识、GPT、固件路径和机型筛选目标。迁移前可用 36,984,832 字节。备份整份 256 MiB UniXNU 分区、主副 GPT、原菜单和固件启动项，在副本上演练替换、完整读回和恢复。
5. 仅替换原首项的五件套，共 100,565,832 字节，并修改内置首项的标题与路径。保留其余 28 个文件的原有内容。首项的启动参数和音频校验条件不变。剩余 36,507,648 字节。文件系统检查通过，在维护电脑上独立解析回读的整份镜像，核对 FAT32 两份分配表、34 个文件和全部菜单依赖。确认 512 GB 移动硬盘已断开后执行一次正常重启。
6. 外接盘根目录另加 `tianxuan-ubuntu.sh`，沿用原电脑单独的 `Ubuntu-Live-SSH.sh`。新脚本已在第一台 83ED 的试用 Ubuntu 上验证，限定当前维护电脑来源地址和公钥。维护电脑换 IP 后需先核对来源限制。私钥留在对应维护电脑。

### 文件变化

[当前菜单](../config/26c60/y83top.toml)首项从 `Payloads/kc-b7.macho` 切换到 `Payloads/kc-26.macho`，一起更换同名前缀的 `.adt`、`.zro`、`.trustcache`、`.gpuaddon`。其余菜单条目、两份备用菜单、EFI 应用和驱动均保持原样。旧包已经归档，`kc-m34.macho.gz` 也仅作历史保留。没有把它们当成现役内核。

## 备份核验

| 文件或数据 | SHA-256 |
| --- | --- |
| 本机私有备份 `Yoga-UniXNU-before-26C60.tar` | `a73109497655b9d1b60b5046474bf82856a71eea4d5e57177331f3805c4cec8f` |
| 迁移前完整 FAT 镜像 | `e5ac1d4cf0642860c8f3d718eef411a75e9a3b1c28522c88cae7f3ec211f6931` |
| 写入后、重启前 FAT 镜像 | `578bddb28a7eb0b1568a02e156ae9f6a7434a69d4d5cb8ca6925ea4ad245f1e3` |
| `kc-26.macho` | `550f484afef6c6a924ddb73ff33cebe65a14f7d28b9cd28b225bf7e58b5e9c3d` |
| `y83top.toml` | `1129cc4950b6804888ddfeff7090b89c8b98c86ae91c3a477d03ac87000c5da3` |

备份含本机专用信息，留在维护电脑本地。不要上传原始镜像、日志或凭据。

## 这次默认启动的验收

拔掉 512 GB 移动硬盘后，使用固件长期顺序重启了一次。机主确认进入桌面且 Wi-Fi 已连接。远程读到外接物理盘数为零。未重复进行冷启动。

| 检查 | 本次实测 |
| --- | --- |
| 内核及版本 | macOS 26C60，Darwin 27.3.0，7 个 KPI 均为 27.3.0。APFS 3288.60.11，IOSurface 403.1.3。 |
| 内存 | 12 个 CPU 核心，系统识别 34,359,738,368 字节，可用 31,941,722,112 字节。 |
| 显示 | 内屏 2944 × 1840，2 倍缩放，等效 1472 × 920 点，90 Hz，Display P3。顶部安全区 0 点，桌面顶部预留 30 点。设备树显示子类型 0。 |
| Wi-Fi 和 AWDL | en0 有 IPv4，AWDL 已启动并挂接。插回移动硬盘前两次、推出后一次通过 en0 直连 Apple 中国网站，均返回 HTTP 200。未计时重测冷启动自动联网。 |
| 图形及音频 | GPU 插件与音频脚本 SHA-256 和交接记录一致。音频阶段 70、错误 0，扬声器与麦克风均报告就绪。未做录放音测试。 |
| 传感器和相机 | 62 个配置文件通过。传感器应答 11/11，错误 0，光线事件持续增加。相机授权级别 3，运行级别 0，视频流未开启。 |
| NPU | CdspNpu 驱动已加载。本次没改系统推理服务，没有重跑精度实验。W8A8 与 Q4 转 FP16 的已知问题仍见[早间记录](https://github.com/dumike/yoga-83ed-macos-handoff/blob/92061cc75690271f3785b80da3ae3885a41d792f/docs/26c60-npu-repro.md)。 |

### 为什么拔盘启动只有 87 项

无外接盘时，作者的 `--loaded` 对 7 个 KPI、67 个 Apple 扩展和 13 个板级扩展全部核对成功。机主在同一次登录中接回 512 GB 盘，重新核对了 92 项，原先的 87 项标识和版本都未改变。新增 5 项如下。

- `com.apple.driver.AppleUSBMassStorageInterfaceNub`
- `com.apple.driver.usb.AppleUSBHostCompositeDevice`
- `com.apple.driver.usb.cdc`
- `com.apple.driver.usb.networking`
- `com.apple.iokit.IOSCSIBlockCommandsDevice`

已正常推出整块移动硬盘，确认两个卷都已卸载，推出后的显示、联网、音频与传感器状态正常。以后对照加载项时记得同时记录外设连接状态。

本轮主要验证内置迁移，不包含所有应用、外屏、蓝牙、休眠或长时间稳定性测试。无需为这些项目立刻再次重启。

## 迁移后追加检查

- 09:26:13 至 09:51:03，仅读取 PowerLog 的计数和时间范围，开机时间之后有 202 条电池采样，5 条 BatteryUI 记录。对同一 `PerfPowerServices` 进程每 60 秒读一次累计 CPU 时间，300 秒共增加 0.52 秒，折合单核平均 0.173%。这是普通用户会话的独立抽样，未执行上游需要管理员权限的 guard。电池界面仍报建议维修、最大容量空白。
- 再次比对内屏、外屏和 CPU 菜单，7 个已安装的上游服务文件与固定源码一致。`x1e-absentd`、两种 Metal 插件、原生插件发布标记和音频 HAL 均可见。`CAEnableDeepFramebuffer` 仍为 0。差异、测试条件和证据边界见[上游核对](upstream-gap.md)。

<a id="verify"></a>
## 如何独立复核

在交接仓库根目录使用 Python 3.11+。三个命令按手头材料选用，参数也可以组合。

```sh
python3 -B tools/verify-26c60.py
python3 -B tools/verify-26c60.py --board /path/to/Snapdragon-Hackintosh
python3 -B tools/verify-26c60.py --internal /path/to/after-migration-copy
```

- 默认把[本次内置记录](../evidence/26c60-internal.json)与[原清单](../evidence/b7eb8dd.json)、[外接实测](../evidence/26c60-trial.json)及三份现役菜单交叉比对。检查旧包归档关系、菜单引用、首项启动参数摘要、7 个 KPI、13 个板级标识与插盘变化。脚本不执行远程命令。
- `--board` 核对上游配置、系列清单、两份 EFI 补丁、构建脚本和七个服务文件，以 LF 为准。另查默认清单条目对应文件都在。它无法从二进制独立证明每个补丁都被编进内核。
- `--internal` 只用于第一台**迁移后**的私有文件副本，参数指向含 `EFI/` 的目录。逐一读回记录里的 34 个文件，重算两套内核的面板派生结果。忽略额外文件，不检测 FAT 结构。分配表在本次迁移时另用原始镜像验证。已在该镜像离线提取的目录上跑通。
- 若只有迁移前备份，请用 `verify-b7eb8dd.py --internal`。不要对第二台使用第一台的摘要作为装机门槛。固件顺序、冷启动和真实硬件需要实机核对。

## 留给下一位维护者

1. 先看 `uname -r`、KPI、主菜单指向的 KC 和实际外设。仅根据“关于本机”、固件标题或扩展总数都会误判。
2. 先在副本测试，再切换默认项。256 MiB 分区仍放不下第三套完整内核。另存启动文件不能替代原机 Windows 恢复资料和 APFS 数据备份。
3. 恢复时优先用第 2 项。若确需退回迁移前的 `kc-b7`，先核对原机、分区布局和备份摘要，保存现状，再在副本演练将原五个文件与当时的菜单作为一组恢复。不要把旧 GPT 或整盘镜像写入另一台机器。
4. 分开记录“参数存在”“服务运行”“机主可用”“通过同一基准”四件事。将外接测试、旧版冷启动或其他机器的跑分移植成本次结论，会掩盖还没验证的地方。
