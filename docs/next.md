# 下一次接手 · 2026-12-17 内置迁移后

[已完成的迁移](26c60-internal.md) · [上游差距表](upstream-gap.md) · [第二台操作手册](second-83ed.md) · [迁移前历史待办](https://github.com/dumike/yoga-83ed-macos-handoff/blob/92061cc75690271f3785b80da3ae3885a41d792f/docs/next.md)

**从第一台目前的桌面继续。** 内置第 1 项已经是 26C60。没有再次迁移、重分区、补旧 `0034` 或重装服务的任务。以下按解决价值和操作成本排序。能在一次正常开机完成的检查放到一起。

<a id="boot"></a>
## 0　五分钟确认当前环境

在 Yoga 的 macOS 终端运行。原始输出只留在本人设备。若切换了系统或登录账户，先记录差异。

```sh
sw_vers -buildVersion
uname -r
sysctl hw.ncpu hw.memsize hw.memsize_usable
sysctl -n kern.bootargs | shasum -a 256
kmutil showloaded --list-only | grep -Ec 'com[.]apple[.]kpi[.].*27[.]3[.]0'
kmutil showloaded --list-only | grep -c 'com[.]x1e[.]driver[.]'
sysctl -n debug.x1e_smc
defaults read /Library/Preferences/com.apple.powerlogd SMCMonitorCadence
system_profiler SPPowerDataType | grep -Ei 'Condition|Maximum Capacity|Cycle Count'
```

期望系统 26C60、Darwin 27.3.0、12 核、32 GiB、7 个 27.3 KPI、13 个板级驱动、SMC 1、轮询 0。`kern.bootargs` 的 SHA-256 含行尾换行，见[记录中的 profile](../evidence/26c60-internal.json)。语言、访问权限和输出格式都可能影响命令，空结果先检查原命令。需重新核对加载身份时在本机保存 `kmutil showloaded --list-only`，用[作者校验器](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/tools/stage1-kc/verify_26c60.py)的 `--loaded` 选项逐项比对。总数受外设影响。

**若仍是 25.5.0 或 KPI 27.2，先查当前选择的菜单、内核和外接盘。** 回退项本来就使用旧内核。若无法登录，先用内置第 2 项，留存错误和上次启动记录，再决定是否需要 Ubuntu。不要根据一条历史错误直接改主项。

## 1　先做电池和 Wi-Fi 的低风险检查

### 电池健康、限充和统计

- [ ] 记录电源连接状态、是否刚校过时、系统电池健康与最大容量、驱动上报原始容量和当前限充设定。先查 `powerd` 和 SMC 的数据是否一致。当前显示异常不能单独诊断电芯。
- [ ] 保留当前 100/95。作者的 80/75 是特定设定下的冷启动结果。仅在机主选择限充并安排测试后，再观察设定值、下发结果和重启后是否被恢复。不应为了匹配一个数字而写电池控制。
- [ ] 用[作者统计脚本](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/tools/macos/x1e-powerlog.sh)的 `status` 查状态，隔一段时间复核电池设置中的曲线、最近记录时间和同一进程 CPU 增量。只读抽样 300 秒已正常。等跨日再评估 24 小时曲线，不沿用最早的停用策略。
- **通过条件**　冷启动后容量和健康度可读，设置与实际阈值一致，校时后持续写入且无长期占满一核。若原始容量正常而界面空白，优先对照 [X1EBattery](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/tools/stage1-kc/native-display/X1EBattery.h) 和 SMC 映射。

### 无线启动和私有地址

- [ ] 不切网先运行 `bash tools/wifi-timeline.sh`，按单调时钟记录接口挂接、自动加入、收到连接请求、关联和 IPv4 五个时间。外接试验在接近 100 秒才取到地址，内置本次未计时。区分系统发起请求前的等待与发起后的握手。
- [ ] 核对当前网络实际选择的隐私模式。待有物理操作和备用管理通路时，再单独安排一次受控重连。只在本地对比系统申请、接口读回、路由器**本次新关联**三者，排除 DHCP 历史缓存。仅公开“一致/不一致”和错误阶段。
- **通过条件**　日常开机自动联网、DNS 和 HTTPS 可用，隐私模式开启时系统请求值、网卡和接入点三者一致。若关闭则记录“本次未测”。`reason 34` 是早前的一次无线断开，与补丁编号无关。

<a id="photos"></a>
## 2　在现有桌面完成的回归

| 目标 | 测法与通过条件 |
| --- | --- |
| 显示与手势 | 确认 2944 × 1840、1472 × 920 点、90 Hz、P3。按音量和亮度能看见提示，收起后无黑胶囊。访达全屏顶边无黑带，四角点击无偏移。用两个空间测三指轻扫，用双轻点按住拖移 |
| 天气、照片、Safari | 先用空白图库或测试图，观察天气动态视图、缩放、裁切、滚动和重新打开。只统计本次新增崩溃。比较 04、13 需同一渲染基准与相同输入。深色帧缓冲仍关，单独保留回退后才安排切换测试 |
| 声音与传感器 | 低音量确认左右声道与四扬声器，取得同意后用空白测试录音回放。对照光线事件与实际屏幕明暗响应 |
| NPU | 先按[三轮复现](26c60-npu-repro.md)核对打包与参考计算，保留固定输入和数值容差。先消除 W8A8、Q4 转 FP16 偏差，再谈授权、签名和混合 OCR 对照。保持现有 Apple 推理服务 |
| 内存和稳定性 | 等空闲且工作已保存再做受限的 9 GiB 写读，记录可用内存、错误数和系统稳定性。旧版已通过的结果不计入本版 |

## 3　等外设到位再测

- [ ] 双向 AirDrop 实传同一测试文件，校验 SHA-256。测试蓝牙鼠标和耳机同时在线、断开后重连、不同 Wi-Fi 模式。
- [ ] 在有合适线材与显示器时验证三处 USB-C、镜像和扩展、外屏缩放、热插拔与触控归属。记录所用菜单和 KC。若要给 26C60 新增 DP 入口，应单独备份测试，保持已验收入口。
- [ ] 用自有测试片验证硬编解码，包括 4K 播放、掉帧与所用引擎。按[上游差距表](upstream-gap.md)核对支持格式。
- [ ] 保留 QRTR 和 AWDL BA 的原失败，分别验证测试桩是否跟得上固定版本。补一个可公开、不含显示器序列号的外屏模式样本。

## 4　一次正常冷启动可顺便验完

下次**本来就要关机再开机**时，先拔掉两块外接盘，让内置默认项自动启动。先不点 Wi-Fi，同时记下开机时间、第一次出现桌面的时间、校时和联网顺序、显示缩放、通知音和电池健康。进入桌面后重复第 0、1 节，记录是否有意外复位。无需专为本清单进入 Ubuntu。

摄像头、合盖睡眠按机主要求暂缓。USB4 隧道及连续互通按上游进展另排。任何需要中断当前桌面、修改固件或替换系统服务的操作均与本轮只读核查分开。
