# 26C60 外接实机验收与换机接手

> **迁移前的历史记录。** 内置第 1 项已升级并独立启动。请从[内置验收](26c60-internal.md)和[当前任务](next.md)继续。下文的外接第 4 项与旧内置摘要仅供追溯，无需再次迁移。

2026 年 12 月 17 日上午。第一台 Yoga 83ED 沿用同一系统盘，仅更换维护电脑。[构建和回退记录](2026-12-17.md) · [文件摘要](../evidence/b7eb8dd.json) · [实测摘要](../evidence/26c60-trial.json)

## 外接测试结束时的状态

- 512 GB USB 盘已执行同步和普通推出，系统返回成功，FAT32 与 NTFS 卷均已从挂载列表消失。已关闭远程维护会话。关机由机主操作，未远程观察关机结果。
- 机内第一项 `Full height - b7eb8dd (default)` 仍加载 `kc-b7.macho`。保留 32 GiB、全高、两份 83ED Wi-Fi 修复和已安装的照片、天气插件。固件顺序沿用 macOS、Windows、旧内存回退。此次未写内置 EFI、Windows、BootOrder 或 BootNext。
- 已成功从 F12 的 SKHynix 512 GB 外接硬盘进入 `Yoga 83ED USB - 32 GiB`，第 4 项标题为 `26C60 - 27.3 - Full height + NPU`。该盘倒计时仍选第 2 项。**内置第 4 项 Previous test - subtype 1986 会带回药丸。** 外接第 5 项对照组未启动。
- 维护电脑无需复制 Apple 系统、密钥或固件。使用原外接盘保存的这台 Yoga 的成品和仓库摘要即可核对。不要用别台机器的引导文件。SSH 连接应重新核对主机指纹。

## 当时拟定的下一次维护（现已完成）

目标为这台 Yoga 不接外盘时自动进已实测的全高 27.3 内核。系统盘已经是 26C60。先检查 `sysctl kern.osversion kern.osrelease hw.memsize hw.memsize_usable`。单看系统版本无法区分内置与外接。

1. 告知机主进入 Ubuntu Live 的时间，待机主准备好再重启。当前 [NVMe 驱动](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd/tools/stage1-kc/native-nvme/X1ENVMeBlock.cpp#L633-L669) 仅允许符合条件的 APFS 和 iSC 写入。在 macOS 下不要尝试写 EFI。
2. 在 Ubuntu 只读识别内置 UniXNU、外接 YOGA83ED 和 Windows EFI。用下方命令分别核对内外副本，确认固件入口，备份内置分区、菜单和启动顺序并校验可恢复性。不要按以往磁盘编号写入。
3. 外接 `EFI/UniXNU/Payloads/kc-26.macho` 及同名前缀的 `.adt`、`.zro`、`.gpuaddon`、`.trustcache` 共 100,565,832 字节。内置上次读回空闲 36,984,832 字节，无法直接并排放入。当前首项五件套为 100,090,344 字节，差额 475,488 字节。先在离线副本演练，保留可独立启动的全高回退及原首项备份，禁止盲删、改分区或把整张 USB 菜单覆盖到内置。确认实机状态一致后再定落盘方式。
4. 两套菜单的 Y83B7 驱动和目标项参数已按副本核对相同。保留 `y83-panel=2`、对应全高 `.zro`、`x1e-camera=3` 及既有音频任务校验，不自动取景。保持 Windows 第二。写完重挂读回，确认菜单引用与回退完整。重启前告知机主。永久生效的验收条件为不接外盘，默认启动到 Darwin 和 KPI 均为 27.3.0，并复核加载标识、联网和顶部安全区。
5. 内核迁移与系统 NPU 服务是两件事。本次仅在运行期按作者步骤启动 CDSP，未新增开机任务。没有运行 `install-aned.sh`，没有停用 Apple 服务。精度问题和签名要求尚待解决。

## 核对两套文件

Python 3.11 或以上。两项参数均指向包含 `EFI/` 的私有目录，可用只读挂载点或已核对的本机副本。路径须按实际情况替换。

```sh
python3 tools/verify-b7eb8dd.py
python3 tools/verify-b7eb8dd.py --internal /path/to/internal-copy --external /path/to/external-copy
```

命令只读。默认核对已提交的证据和补丁，传入路径后核对 8 个内置和 13 个外接文件。本次在维护机用两个版本的本地成品副本跑过带路径检查。历史清单和旧版脚本不用于确认这次是否从内置启动。

## 结果与未完成项

| 项目 | 12 月 17 日上午实测 |
|---|---|
| 作者基线 | [b7eb8dd](https://github.com/sqlsec/Snapdragon-Hackintosh/tree/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6)，比较时 main 一致。11 项补丁共 35 处静态样本，42 项默认清单未额外叠加 0034。 |
| 外接 26C60 | [作者校验器](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd/tools/stage1-kc/verify_26c60.py) 对照源 KC 和已加载清单通过。107 个成员，440 段不重叠，93 个 Apple 驱动标识与源包相同。已加载 7 个 KPI、72 个 Apple 扩展、13 个其他扩展，92 项全匹配。Darwin 和 KPI 27.3.0，APFS 3288.60.11，IOSurface 403.1.3。 |
| 内存和显示 | 12 核，32 GiB，实际可用 31,941,722,112 字节。未重复旧版的 9 GiB 压测。2944×1840，2 倍，90 Hz，P3，顶部安全区 0 点、菜单栏 30 点。 |
| Wi-Fi | 97.29 秒连上，98.72 秒出现 IPv4 事件，4 次绑定 en0 的 HTTPS 返回 200，未记录断开。开机等待仍长。 |
| 图形与应用 | 21 组输出与这台 Yoga 上一版逐字节相同。此前虚拟 GPU 参照 19/21，04 抗锯齿和 13 图标合成有偏差。照片和天气分别后台启动 20 秒后正常退出，未新增崩溃。未测完整编辑、HDR 和所有特效。 |
| 音频与传感器 | 音频阶段 70，错误 0。传感器请求 11/11，光线报告从 7,125 增至 7,735。相机允许级别 3，取流关闭。 |
| NPU | 00075 固件 55 ms 就绪。3,000 次 ECHO 和 1,500 次 HMX 压测无调用失败。六层 CNN、八层 VTCM 已独立运行。W8A8 和 Q4 转 FP16 三轮数值异常。[复现和代码定位](26c60-npu-repro.md)。不把 ANE 打开次数当成系统应用推理证据。 |
| 电池与时间 | 系统仍显示建议维修，最大容量空白，powerd 返回 `0xe00002ca`，不能从这里判定硬件故障。阈值 100/95 未动。[驱动时钟](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd/patches/drivers/ArmDTPlatform-x1e-rtc-clock.patch) 从 12 月 2 日开始，约 08:21 自动校时。校时前 PowerLog 有 25 条，至 08:34 未观察到校时后的新记录。作者 guard 60 秒平均 CPU 占用 0.017%。历史曲线仍需观察。 |

[上一版未解决项和备份说明](2026-12-17.md)继续保留。未把本次未覆盖的外屏、蓝牙、双向隔空投送、CMIO、睡眠和长期稳定性记作通过。
