# Yoga 83ED 关机后自动重启排查

2026 年 12 月 17 日，macOS 27.3，构建号 26C60。以下时间为上海时间。

**本次实测通过。** 第一台使用内置默认项进入桌面，随后通过苹果菜单关机，机主看到电源灯熄灭，未再自动开机。保持关机即可。下次正常开机优先[检查启动脚本和上次卸载记录](#follow-up)。

[当前菜单](../config/26c60-shutdown/y83top.toml) · [脱敏验收和文件差异](../evidence/26c60-shutdown.json) · [离线校验器](../tools/verify-shutdown.py) · [接手顺序](next.md)

## 和早先的内置迁移分开核对

[迁入内置时的记录](26c60-internal.md)保留了当时 34 个文件的摘要。从那次迁移到这次关机验收，第一台有两次独立变动。核对内置副本时按下表依次应用差异。移动硬盘上当时的包只代表迁移时的版本。

| 阶段 | 独立 UniXNU 分区中唯一变化的文件 | 验收边界 |
| --- | --- | --- |
| 下午更新主内核 | `EFI/UniXNU/Payloads/kc-26.macho`，摘要从 `550f484a…` 变为 `f03e9413…` | 26C60，Darwin 27.3.0。未接外盘，作者校验器对上 7 个 KPI、67 个 Apple 扩展和 13 个板级驱动。机主确认自动联网、窗口拖动及 Siri 设置页显示和滚动正常 |
| 关机超时和启动项整理 | `EFI/UniXNU/y83top.toml`，摘要从 `1129cc49…` 变为 `0ad1eb83…` | 内核、设备树和引导程序未变。固件中的名称和顺序另见下表。16:03 启动参数回读，16:06 关机实测 |

前一轮内核对缺失的 `platform-name` 补值，处理重复的 `options`，加入 IORTC、GPU 超时恢复、Wi-Fi 缓存扫描和 AWDL 协商调整。未开通 Siri 或测试语音交互，未强制制造 GPU 超时，也没有验收双向隔空投送。系统电池显示正常、100%、19 次循环，原始满充和设计容量的比值约 96.7%，仍需跨冷启动对照。限充保留 100/95。一次内置启动获得 IPv4 约 100.05 秒，xART 挂载完成至下一次启动任务间仍隔约 60.28 秒，等待对象未定。私有地址申请值和实际地址仍不一致。14:15 左右日常使用中冻屏复位的原因未定，NPU 按机主要求暂停安装和复测。

## 关机过程

- 15:16 首次排查时，登录服务执行了 `shutdown -h now`，launchd 收到 `0x8`。下一次启动，系统和数据所在的 APFS 容器报告上次卸载未完成。单凭这条记录不能判断文件已损坏。
- 15:48:55 再次在苹果菜单关机。15:49:02，launchd 带着标志 `0x8` 进入内核。XNU 将它定义为 `RB_HALT`，即要求关机。联想标志再次自动出现时，通过 F12 进入试用 Ubuntu，保留了这一轮日志。
- 在 Ubuntu 中按照作者的[日志读取方法](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/tools/fetch-xnu-log.sh)两次只读核对日志区。第一轮卸载完成，第二轮进入 `/System/Volumes/Data` 的卸载。从进入内核关机流程起累计超过 15 秒时，仍停留在 `vfs_unmountall_2`，关机看门狗强制执行 `PSCI SYSTEM_RESET`。未到达系统卸载完成或正常断电标记。
- 已确认强制重启的触发路径。尚不能确定数据卷卸载为什么没有及时返回。这次日志没有定位到某个应用，也没有证据能将本次关机故障归因于合盖睡眠、开盖开机、自动唤醒计划，或更早发生的使用中冻屏。

## 本次处理

使用原作者 [0020 补丁](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/patches/xnu-x1e/0020-x1e-reboot-trace-and-watchdog.patch#L193-L249) 的 `x1e-shutdown-timeout=90`。90 秒是本机的试验值，作者默认 15 秒。它控制进入内核关机流程后的总等待上限，关机和重新启动共用，正常完成无需等满 90 秒。若持续卡住仍可能强制复位。没有绕过磁盘同步、强制断电或停用看门狗。

内置 F12 第一项改为 `Yoga 83ED - macOS 27.3`，继续使用同一份 Y83TOP 引导，Windows Boot Manager 保持第二。旧的 32 GB 测试入口和 8 GB 入口移出 BootOrder，保留引导文件。外接盘、USB 引导项和 Windows 引导文件未修改。

UniXNU 菜单现在默认进入 macOS 27.3，第二项可回到之前验证过的无胶囊内核。移除了两个旧屏幕试验项。回退内核参数原样保留，未套用 90 秒设置。不要把回退项当作关机问题的修复版。

| 入口 | 当前行为 |
| --- | --- |
| 固件第一项 | 本机 `Boot0004`，`Yoga 83ED - macOS 27.3`，沿用 `\EFI\UniXNU\Y83TOP.efi` |
| 固件第二项 | 本机 `Boot0001`，Windows Boot Manager |
| UniXNU 第 1 项 | `macOS 27.3  (32 GB, 90 Hz)`，`Payloads/kc-26.macho`，开机菜单倒计时 10 秒，关机超时 90 秒 |
| UniXNU 第 2 项 | `macOS  (previous kernel, 90 Hz)`，`Payloads/kc-b38.macho`，保留此前无胶囊配置，原有 15 秒超时 |

本次固件顺序由 `0004,0001,0003,0002,0005,0000` 变为 `0004,0001,0005,0000`。`0003` 和 `0002` 只从顺序中收起，原变量与文件均保留。顶层旧 `original` 和 `noshape` 两个显示选项已移出菜单，退出和重启操作仍在。固件编号只用于核对这台机器当时的状态，勿复制到第二台。

主菜单的参数原来为 1,004 字节，直接追加会超过引导程序 1,023 字节限制。省略显式的 `x1e-gpu-slumber=0`，使用当前 [GPU 驱动的零默认值](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/tools/stage1-kc/native-gpu/X1EAdrenoGmu.cpp#L1754-L1758)，加入超时参数后共 1,010 字节。面板选择仍在末尾。以后更换驱动时要重新检查默认值。

## 验收与回退

维护前已备份256 MiB 独立引导分区、两份 GPT 和固件启动项。在副本演练菜单替换及恢复，固件变量以副本校验。写入后逐项核对 34 个文件和两份 FAT，仅 `EFI/UniXNU/y83top.toml` 改变。固件变动限于 Boot0004 的名称和 BootOrder。没有替换内核或修改存储驱动、iSC、macOS 数据卷。备份 `Yoga-UniXNU-before-43.tar` 含本机专用信息，仅供原机回退，勿公开或复制给另一台机器。

16:03 从内置盘启动，登录桌面后未接外置磁盘。运行中的内核 UUID 与本次维护前一致，整行参数逐字节比对通过。关机超时参数为 90 秒且只出现一次，GPU 空闲休眠仍为 0。核对了 12 核、32 GiB、无线链路及 IPv4、2944×1840、1472×920 点、90 Hz、Display P3、开孔安全区 0 和顶部预留 30 点。此次开机的 APFS 提示对应上一次使用 15 秒设置发生的复位。

**16:06 苹果菜单关机实测通过 1 次。机主在现场确认电源灯熄灭，未再自动开机。** 到 16:11 多次检查 SSH 均未重新连接，作为辅助证据。下一次自然开机再查 APFS 是否仍报告上次卸载未完成。一次成功不能证明今后不再复现。

若默认项出现异常，在内置 UniXNU 倒计时中选择第 2 项。若要精确恢复本次修改，先对照私有备份复核当前磁盘与设备路径。在 Ubuntu 下恢复[维护前的主菜单](../config/26c60/y83top.toml)和 `Boot0004` 原标签 `Yoga 83ED Full height test`，按当时实际设备列表将原 0003、0002 重新列在 Windows 后面。不要覆盖 GPT 或用旧 USB 编号替换当前设备。

关机验证时，保存工作，保持开盖，供电和外设保持不变，使用苹果菜单关机。等待电源指示灯熄灭，观察约两分钟。若再出现联想标志，在回到 macOS 前用 F12 进入试用 Ubuntu，读取同一轮日志。若仍停在相同位置，应继续查找卸载时具体的等待点，避免盲目增加超时或对仍在写入的卷强行断电。

<a id="follow-up"></a>
## 下一次自然开机的两项只读核对

1. **查音频和传感器初始化。** [本机启动脚本](../macos/yoga83ed-audio-awdl)会核对完整启动参数。按[上一次验证的补丁](../patches/b7eb8dd-audio-allowlist.patch)还原出的脚本摘要以 `33131611` 开头。新的参数摘要由 `f4260a6f…` 变为 `990c52ca…`，旧脚本在离线分支测试中对后者返回 4。更换超时前音频曾达到阶段 70、错误 0。新配置下尚未读取实际退出码或测试声音，不能沿用那个结论。
2. **查本次关机后的 APFS 记录。** 16:03 看到的是旧设置强制复位后的记录。下次启动只看新一轮日志，核对卷和时序。日志不可访问或没有匹配行时，记录为证据不足。

```sh
sysctl -n kern.bootargs | shasum -a 256
shasum -a 256 /usr/local/libexec/yoga83ed-audio-awdl
launchctl print system/local.yoga83ed.audio-awdl | grep -E 'state =|last exit code'
sysctl -n debug.x1e_audio_status
sysctl -n debug.x1e_sns_status
sysctl -n debug.x1e_als_status
/usr/bin/log show --last boot --style compact --predicate 'process == "kernel" AND eventMessage CONTAINS[c] "unclean unmount"'
```

只在本人设备查看输出。先看任务是否仍在运行。若已退出且代码为 4，先核对脚本、启动参数和当前内核，再决定是否应用[单行候选补丁](../patches/26c60-shutdown-audio.patch)。该补丁以已包含 `b7eb8dd-audio-allowlist.patch` 的脚本为基准，仅增加新内屏配置的精确摘要。保留旧主项、回退、DP 和未知参数拒绝逻辑。**仅已离线验证，未在 Yoga 安装。** 两次补丁在临时副本上按顺序应用，保留 LF，完成语法检查，分别验证五条摘要路径。未启动实际服务。若实机基线不同，应先对照差异。后续安装需备份现有脚本，复核权限、服务状态、低音量播放与光线计数增量。

## 从维护电脑复查

```sh
python3 -B tools/verify-shutdown.py
# 有本次维护后提取的只读私有目录时，传入包含 EFI 子目录的那一层
python3 -B tools/verify-shutdown.py --internal /path/to/private-copy
```

不带参数时只核对公开记录、参数和回退配置。有效参数摘要按 `sysctl -n kern.bootargs` 的输出计算，去掉引导器消费的末尾 ` y83-panel=2` 再保留一个 LF。带目录时还会叠加两次文件差异并核对 34 个文件和面板配置。额外文件不参与比对。该检查不会读取固件或判定电脑已断电。发布前已用本次回读副本验证通过，并确认修改副本中的超时值可以触发校验失败。
