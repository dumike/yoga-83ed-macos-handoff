# 下一次接手 · 2026-12-17 关机内核修复后

[当前配置和关机验收](26c60-shutdown-fix.md) · [已完成的迁移](26c60-internal.md) · [上游差距表](upstream-gap.md) · [第二台操作手册](second-83ed.md) · [迁移前历史待办](https://github.com/dumike/yoga-83ed-macos-handoff/blob/92061cc75690271f3785b80da3ae3885a41d792f/docs/next.md)

**第一台目前已关机。** 90 秒保护曾在 Data 卸载时触发复位，随后已更新内置主内核。等下一次正常使用再检查。无需专门重启、重装音频或再进 Ubuntu。第二台先读[关机补丁与核对步骤](second-83ed.md#shutdown)。

## 下次自然启动

- [x] 旧脚本在 90 秒主项下退出 4，已备份后加入精确摘要，原任务重新运行退出 0。音频阶段 70，传感器请求 11/11，光照数据持续更新。
- [x] [关机修复](26c60-shutdown-fix.md)安装后，任务自动运行一次，退出 0，音频和光照驱动读数正常。机主关机后很快熄灯，持续观察 60 秒未见再次开机。
- [ ] 继续按[只读步骤](26c60-audio.md#verify)观察，另记低音量听测、麦克风录放音和实际亮度跟随。
- [ ] [下次自然启动](26c60-shutdown-fix.md#follow-up)检查 APFS 上一次卸载记录，后续按使用情况累计多次关机结果。若再次自动复位，看到联想标志时按 F12 先进入试用 Ubuntu，保留同一轮 `stage`、`vfs` 和 `wait`。日常冻屏另查。

<a id="boot"></a>
## 0　五分钟确认当前环境

在 Yoga 的 macOS 终端运行。原始输出只留在本人设备。若切换了系统或登录账户，先记录差异。

```sh
sw_vers -buildVersion
uname -r
sysctl -n kern.uuid
sysctl hw.ncpu hw.memsize hw.memsize_usable
sysctl -n kern.bootargs | shasum -a 256
kmutil showloaded --list-only | grep -Ec 'com[.]apple[.]kpi[.].*27[.]3[.]0'
kmutil showloaded --list-only | grep -c 'com[.]x1e[.]driver[.]'
sysctl -n debug.x1e_smc
defaults read /Library/Preferences/com.apple.powerlogd SMCMonitorCadence
system_profiler SPPowerDataType | grep -Ei 'Condition|Maximum Capacity|Cycle Count'
```

第一台主内核 UUID 应为 `E78E90B2-0FBA-319C-94AF-63D449CB55AB`。前后两版参数相同，只核对启动参数会漏掉旧内核。在交接仓库运行 `/bin/bash tools/desktop83.sh`，核对 `fastrpc` 三个只读副本计数及启动任务。期望系统 26C60、Darwin 27.3.0、12 核、32 GiB、7 个 27.3 KPI、13 个板级驱动、SMC 1、轮询 0。`kern.bootargs` 的 SHA-256 含行尾换行，应为 `990c52ca…`，完整值见[当前 profile](../evidence/26c60-shutdown.json)。语言、访问权限和输出格式都可能影响命令，空结果先检查原命令。需重新核对加载身份时在本机保存 `kmutil showloaded --list-only`，用[作者校验器](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/tools/stage1-kc/verify_26c60.py)的 `--loaded` 选项逐项比对。总数受外设影响。

**若仍是 25.5.0 或 KPI 27.2，先查当前选择的菜单、内核和外接盘。** 回退项本来就使用旧内核。若无法登录，先用内置第 2 项，留存错误和上次启动记录，再决定是否需要 Ubuntu。不要根据一条历史错误直接改主项。

## 1　先做电池和 Wi-Fi 的低风险检查

### 电池健康、限充和统计

- [ ] 记录电源连接状态、是否刚校过时、系统电池健康与最大容量、驱动上报原始容量和当前限充设定。先查 `powerd` 和 SMC 的数据是否一致。下午内核更新后显示正常、100%、19 次循环，原始容量比约 96.7%。下一次冷启动重点核对是否保留记录。
- [ ] 保留当前 100/95。作者的 80/75 是特定设定下的冷启动结果。仅在机主选择限充并安排测试后，再观察设定值、下发结果和重启后是否被恢复。不应为了匹配一个数字而写电池控制。
- [ ] 用[作者统计脚本](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/tools/macos/x1e-powerlog.sh)的 `status` 查状态，隔一段时间复核电池设置中的曲线、最近记录时间和同一进程 CPU 增量。只读抽样 300 秒已正常。等跨日再评估 24 小时曲线，不沿用最早的停用策略。
- **通过条件**　冷启动后容量和健康度可读，设置与实际阈值一致，校时后持续写入且无长期占满一核。若原始容量正常而界面空白，优先对照 [X1EBattery](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/tools/stage1-kc/native-display/X1EBattery.h) 和 SMC 映射。

### 无线启动和私有地址

- [ ] 不切网先运行 `bash tools/wifi-timeline.sh`，按单调时钟记录接口挂接、自动加入、收到连接请求、关联和 IPv4 五个时间。下午内置实测约 100.05 秒获得 IPv4。xART 挂载后仍约有 60.28 秒间隔，需定位等待对象。区分系统发起请求前的等待与发起后的握手。
- [ ] 实测申请的私有地址和网卡使用值不同。先核对当前网络实际选择的隐私模式。待有物理操作和备用管理通路时，再单独安排一次受控重连。只在本地对比系统申请、接口读回、路由器**本次新关联**三者，排除 DHCP 历史缓存。仅公开“一致/不一致”和错误阶段。
- **通过条件**　日常开机自动联网、DNS 和 HTTPS 可用，隐私模式开启时系统请求值、网卡和接入点三者一致。若关闭则记录“本次未测”。`reason 34` 是早前的一次无线断开，与补丁编号无关。

<a id="photos"></a>
## 2　下次进入桌面后的回归

| 目标 | 测法与通过条件 |
| --- | --- |
| 显示与手势 | 确认 2944 × 1840、1472 × 920 点、90 Hz、P3。按音量和亮度能看见提示，收起后无黑胶囊。访达全屏顶边无黑带，四角点击无偏移。用两个空间测三指轻扫，用双轻点按住拖移 |
| 天气、照片、Safari | 先用空白图库或测试图，观察天气动态视图、缩放、裁切、滚动和重新打开。只统计本次新增崩溃。比较 04、13 需同一渲染基准与相同输入。深色帧缓冲仍关，单独保留回退后才安排切换测试 |
| 声音与传感器 | 先核实脚本执行状态，再低音量确认左右声道与四扬声器，取得同意后用空白测试录音回放。对照光线事件与实际屏幕明暗响应 |
| NPU | **机主暂停安装和复测。** 保留原库和 Apple 推理服务。[历史复现](26c60-npu-repro.md)仅供阅读。冻屏原因尚未确定 |
| 内存和稳定性 | 等空闲且工作已保存再做受限的 9 GiB 写读，记录可用内存、错误数和系统稳定性。旧版已通过的结果不计入本版 |

## 3　等外设到位再测

- [ ] 双向 AirDrop 实传同一测试文件，校验 SHA-256。测试蓝牙鼠标和耳机同时在线、断开后重连、不同 Wi-Fi 模式。
- [ ] 在有合适线材与显示器时验证三处 USB-C、镜像和扩展、外屏缩放、热插拔与触控归属。记录所用菜单和 KC。若要给 26C60 新增 DP 入口，应单独备份测试，保持已验收入口。
- [ ] 用自有测试片验证硬编解码，包括 4K 播放、掉帧与所用引擎。按[上游差距表](upstream-gap.md)核对支持格式。
- [ ] 保留 QRTR 和 AWDL BA 的原失败，分别验证测试桩是否跟得上固定版本。补一个可公开、不含显示器序列号的外屏模式样本。

## 4　一次正常冷启动可顺便验完

下次正常开机时，先拔掉两块外接盘，让内置默认项自动启动。先不点 Wi-Fi，同时记下开机时间、第一次出现桌面的时间、校时和联网顺序、显示缩放、通知音和电池健康。进入桌面后重复第 0、1 节，记录是否有意外复位。无需专为本清单进入 Ubuntu。

摄像头、合盖睡眠按机主要求暂缓。USB4 隧道及连续互通按上游进展另排。任何需要中断当前桌面、修改固件或替换系统服务的操作均与本轮只读核查分开。
