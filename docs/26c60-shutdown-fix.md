# 关机卡住后自行重启 · 内核修复与验收

**2026-12-17，第一台 Yoga Slim 7x 83ED，内置第 1 项，26C60 / Darwin 27.3.0。** 机主从苹果菜单关机，电源灯很快熄灭，再观察 1 分钟，未出现联想标志。新内核实测通过 **1 次**。没有为增加样本再次开机。连续关机稳定性和这次 APFS 卸载状态仍待后续使用验证。

[脱敏记录](../evidence/26c60-shutdown-fix.json) · [两份补丁与测试](../patches/26c60-shutdown/) · [旧菜单维护](26c60-shutdown.md) · [第二台安装](second-83ed.md#shutdown) · [后续检查](next.md)

## 为什么点关机会重启

| 顺序 | 观察 | 结论 |
| --- | --- | --- |
| 早先的 15 秒保护 | 第二轮文件系统卸载期间复位，最后处理的是 Data | 沿用[作者 0020 保护机制](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/patches/xnu-x1e/0020-x1e-reboot-trace-and-watchdog.patch)，主项改用 `x1e-shutdown-timeout=90` |
| 仅改菜单后 | 16:06 关机成功一次，之后又卡住，联想标志自行出现 | 延长超时仍会复发。两次成功样本属于不同内核，不能相加算连续通过 |
| 复发后先用 F12 进 Ubuntu Live | `launchd` 请求 `0x8 / RB_HALT`。第一轮卸载结束，第二轮 `vfs_unmountall_2` 处理 `/System/Volumes/Data` 时没有完成记录。看门狗明确执行了 `PSCI SYSTEM_RESET` | 复位由关机超时保护触发。90 秒从进入内核关机流程计时，不能全算作 Data 等待时间 |
| 更换主内核后 | 新内核与驱动加载身份匹配，传感器和音频自动启动，正常关机一次 | 未人为制造实机超时。关机总时长未精确计秒，1 分钟指熄灯后的观察时间 |

旧日志没有具体等待栈或被占用的文件节点。可复现的问题是传感器配置读取时，磁盘文件引用可能跨请求保留。它能解释一种卸载阻塞路径，证据不足以认定它是历次卡机的唯一原因。日常使用中冻屏、合盖睡眠另行跟踪。

## 两份本地增量

基线为 [sqlsec/Snapdragon-Hackintosh 的 b7eb8dd](https://github.com/sqlsec/Snapdragon-Hackintosh/tree/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6)。以下两份差异由本项目维护。第二台请按[固定输入与顺序](build-26c60.md#shutdown)应用。更换上游版本时，先核对是否已包含同等修复。

### 1．传感器配置读取

[原读取代码](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/tools/stage1-kc/native-display/X1EFastRpcStd.h#L503-L550)等 DSP 发来关闭请求才释放文件。若对端未关闭，内核仍持有 Data 卷上文件的 I/O 引用，卸载时可能要等待它释放。

[`sensor.patch`](../patches/26c60-shutdown/sensor.patch) 让 FastRPC 先读入内存，在返回只读描述符前关闭磁盘文件。处理分配或读取失败、描述符耗尽和索引过大的路径。关闭描述符或会话退出时回收内存。单个只读配置上限 32 KiB，第一台 62 份配置最大 11,521 字节。保留原虚拟文件和可写内存目录的操作。

### 2．关机诊断与超时处理

[`shutdown.patch`](../patches/26c60-shutdown/shutdown.patch) 在作者已打补丁的 XNU 源码上增加 `vfs` 和 `wait` 两个阶段标签。超时记录可区分挂载引用、写锁、`vflush`、`vnode-iocount` 和 `fs-unmount` 等等待位置。只记录固定标签，不收集路径或调用栈。

保持 90 秒保护、同步、两轮卸载和原有等待。仅当请求严格为 `RB_HALT`、两轮卸载完成、最终剩余挂载和错误均为零、忙缓冲区为零，并已进入最终 HALT 阶段，超时处理才允许选择 `SYSTEM_OFF`。**若仍卡在 Data 卸载，超时仍会触发 `SYSTEM_RESET`。** 普通重启也保留复位路径。不要跳过同步、强制提前断电或关闭看门狗。

## 补丁与写盘核对

| 检查 | 结果 |
| --- | --- |
| [传感器回归程序](../patches/26c60-shutdown/test_sensor.py) | 在 Linux 编译新旧处理函数，模拟对端未关闭。旧实现保留 1 个文件引用，新实现 0 个。15,501 份内存副本全部释放，覆盖 503 次故障注入，ASan 和 UBSan 未报错 |
| [看门狗回归程序](../patches/26c60-shutdown/test_sd.py) | 16,384 组模拟条件通过。未完成卸载或非关机请求均未选断电分支。对照同步、等待、锁和卸载调用。测试不执行真实断电 |
| 独立 UniXNU 分区 | 先完整备份，在副本演练替换和恢复。读回核对 34 个文件和两份 FAT。仅 `EFI/UniXNU/Payloads/kc-26.macho` 改变，其余 33 个文件保持一致 |
| 变更范围 | 设备树、信任缓存、GPU 附件、菜单、有效启动参数、启动顺序、GPT 和第 2 项保持原样。本轮未改 NVMe 驱动、iSC 布局、Apple 卷、NPU 或音频启动脚本 |

第一台主内核的身份如下。SHA-256 对应整个 KC，UUID 对应其中的 `com.apple.kernel` 成员。第二台按本机编译结果另记。

| 第一台 | 值 |
| --- | --- |
| 更新前 SHA-256 | `f03e9413a749cc681735eeae8c3c4cf9a75628fca03cc94113911d2453d336a5` |
| 更新后 SHA-256 | `1ea19596ea3c2a233d3643b3ab073db2efa56ccfde831ece4fd9c3c98ccd9c7f` |
| 更新后内核 UUID | `E78E90B2-0FBA-319C-94AF-63D449CB55AB` |

## 实机开机回读

- 无外接盘，从内置第 1 项启动。核对运行内核 UUID，87 项加载记录全部匹配，其中 7 个 KPI、67 个 Apple 扩展、13 个板级驱动。
- 12 核、32 GiB，2944 × 1840、1472 × 920 点、200%、90 Hz、Display P3，顶部安全区 0 点、预留 30 点。Wi-Fi 获得 IPv4。
- [音频和传感器任务](26c60-audio.md#verify)自动运行 1 次、退出码 0。音频阶段 70，错误和周期错误均为 0，扬声器与麦克风驱动就绪。传感器 11/11 成功，环境光事件从 232 增至 386。本轮未做主观听测、录音或自动亮度跟随测试。
- 两次采样均为 `roCopy=63 roFree=61 roErr=0`。三项分别统计复制成功、已释放的内存副本和失败次数。相差 2 表示当时仍有两个内存副本，不代表持有两个磁盘文件。不要要求不同机器或每次启动都出现相同计数。

<a id="verify"></a>
## 在维护电脑离线复核

在交接仓库根目录用 Python 3.11+ 运行。只有手头已有相应私有副本才运行最后两条。`COPY` 指向包含 `EFI/` 的第一台只读副本，`KC` 指向待查的主内核文件。

```sh
python3 -B tools/verify.py
python3 -B tools/verify-shutdown.py
python3 -B tools/verify-shutdown.py --internal "$COPY"
python3 -B tools/verify-shutdown.py --kc "$KC"
```

`--internal` 从迁入时的清单依次叠加主内核更新、菜单更新和本次主内核修复，检查 34 个记录文件、面板配置、内核标记与 UUID。额外文件不在这份清单内。`--menu-snapshot` 只用于复查历史版本。`--kc` 在指定的 Mach-O 成员内查找必要标记，输出构建 UUID 与 SHA-256。它不能单独证明补丁语义、实际加载或关机成功。发布前用读回副本复查通过，修复前的 27.3 内核未通过新版检查。

<a id="follow-up"></a>
## 下次自然开机与复发处置

1. 先不手动启动音频任务。在 Yoga 上运行 `sysctl -n kern.uuid` 和 `/bin/bash tools/desktop83.sh`，对照上表及本机启动记录。按[APFS 查询方法](26c60-shutdown.md#follow-up)检查对应上次关机的记录。若查询没有输出，只记“未取得证据”。
2. 日常关机时保存工作，从苹果菜单确认关机。记录确认到熄灯的大致时长、外设和供电状态，保持开盖，熄灯后至少观察 60 秒。按不同启动分别记录。SSH 断开只能作为辅助信号。
3. 若联想标志自行出现，立即按 F12 进“试用 Ubuntu”，避免下一次 macOS 覆盖上一轮内核日志。按本机已核对的布局只读保留该轮日志。私下比对 `RB_HALT`、`stage`、`vfs`、`wait`、最后处理的卷及 `SYSTEM_RESET` / `SYSTEM_OFF`。公开记录只留脱敏结论。
4. 主项无法启动时，在内置 UniXNU 倒计时选第 2 项 `kc-b38`。它是较早的可启动回退，仍为 15 秒。若要精确撤销本次修改，须先匹配原机、分区、时间点和私有备份。保存现状，在副本确认仅主 KC 有差异，恢复更新前的 `f03e9413…` 并核对全清单。若配套文件已变化，先查版本，勿混装或覆盖 Windows 引导。
