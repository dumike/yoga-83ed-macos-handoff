# 83ED 音频与环境光传感器 · 修复和验收

2026 年 12 月 17 日，第一台 Yoga Slim 7x 83ED，macOS 27.3（26C60），内置 90 Hz 主项。

**开机自动运行也已验证。** 首次在 macOS 内安装脚本，当时未重启。随后[关机内核更新后](26c60-shutdown-fix.md)，任务自动运行 1 次，退出码 0，音频阶段 70，传感器 11/11。第二台请使用[安装手册的音频步骤](second-83ed.md#audio)，另做实机验收。

[首页](../README.md) · [关机内核修复](26c60-shutdown-fix.md) · [只读检查脚本](../tools/desktop83.sh) · [脱敏读数](../evidence/26c60-shutdown.json) · [下一步](next.md)

## 为什么关机参数会影响声音

`local.yoga83ed.audio-awdl` 是本地添加的开机任务。它先检查系统版本、机型和整行启动参数的 SHA-256，匹配后才初始化音频与光线传感器。主项换用 `x1e-shutdown-timeout=90`，并省略采用驱动默认值的 `x1e-gpu-slumber=0`。这使参数摘要从 `f4260a6f…` 变成 `990c52ca…`。旧脚本按设计在第 4 步退出。即使系统已经列出内置声音设备，底层音频仍停在阶段 1。

此次只为[迁移时的脚本](../patches/b7eb8dd-audio-allowlist.patch)增加[一条内屏摘要](../patches/26c60-shutdown-audio.patch)。仍接受旧主项、全高回退和 DP，继续拒绝 CPU 恢复模式及其他未知参数。未修改内核、启动菜单、固件、系统音量或充电设置。关机超时仍为 90 秒。

## 实机对照

| 项目 | 修复前 | 当前桌面执行修复后 |
| --- | --- | --- |
| launchd | 首次运行退出码 4 | 原任务 `kickstart` 一次，第 2 次运行退出码 0 |
| 音频 | 阶段 1，扬声器和麦克风 `ok=0` | 阶段 70，`err=0`、`periodErr=0`，扬声器和麦克风均 `ok=1` |
| 播放 | 未就绪 | 默认输出 Yoga Slim 7x Audio。低音量播放一次 `Glass.aiff`，驱动写入计数 `56/52 → 316/308` |
| 传感器 | 无请求，光线来源 `idle`，报告数 0 | 11 项请求全部应答，错误 0。光线来源 `tcs3701_hw`，3 秒内报告数 `630 → 662` |
| 无线 | AWDL 已挂接 | `started=1 attached=1`，模式 4、MTU 1500，Wi-Fi 有 IPv4 |

**验收边界**　播放数据已到驱动。尚未取得现场听音确认，未分声道逐只听测，未录音。传感器持续报告光照，系统亮度是否随光线变化仍需观察。尚未双向实传 AirDrop。本页保留首次手动运行的读数，后来的[开机读数](../evidence/26c60-shutdown-fix.json)单独记录。

## 文件与复现

- 已在 Yoga 和维护端分别备份旧脚本，核对两份 ADSP 固件和 62 个传感器文件。备份只留在原设备和私有维护目录。
- 对 `/usr/local/libexec/yoga83ed-audio-awdl` 先做语法和摘要验证，再原子替换，权限 `root:wheel 0755`。回读结果与生成文件逐字节相同。
- [原任务配置](../macos/local.yoga83ed.audio-awdl.plist)保持 `root:wheel 0644`、`RunAtLoad=true`。未变更 SSH 或开机任务注册方式。

| 核对对象 | SHA-256 |
| --- | --- |
| 第一台当前 `sysctl -n kern.bootargs` 输出，含末尾 LF | `990c52ca466a0a3a325d4a4702fb77b9fed693d475cb673f0291227f05c9fe2e` |
| 修复前脚本 | `331316113d65ed26e00835156eb79b0ebf7c8fc34735c7c9ba2da3dad08d4383` |
| 已装脚本与新模板输出 | `c345a5bf24eb2e357ea3765e187e0537e916d3991b6fedb0e5a1bbec215c80c6` |
| 未变的任务 plist | `cfd4fb8982fb3af5f8476096bb25f148cf06e83198ef4012569a93af94d23ac1` |

仓库的 `macos/yoga83ed-audio-awdl` 是早期基线，供历史验证使用。请使用 [prepare-second.py](../tools/prepare-second.py) 的生成结果。生成器自动按顺序合入两次修改。请勿直接安装基线、对已修复文件再打补丁，或把任意当前参数自动加入允许列表。

<a id="verify"></a>
## 下次正常开机先只读

登录后等启动任务结束，在 Yoga 的交接仓库根目录运行以下命令。无需管理员权限。只在本机查看输出。

```sh
/bin/bash tools/desktop83.sh --check-audio-script /usr/local/libexec/yoga83ed-audio-awdl
launchctl print system/local.yoga83ed.audio-awdl | grep -E '^[[:space:]]*(runs|state|last exit code) ='
sysctl -n debug.x1e_audio_status
sysctl -n debug.x1e_sns_status
sysctl -n debug.x1e_als_status
sleep 3
sysctl -n debug.x1e_als_status
```

- 脚本检查显示 `OK`，本次开机任务确实运行过，已退出且最后代码为 0。一次性任务成功后显示 `not running` 正常。若仍在运行，等结束再看，旧退出码可能仍然保留。
- 对照上表的阶段、错误数、设备就绪和请求应答。环境光报告数应增加，起始数字不必相同。任务可在缺少传感器目录时提前结束，单凭退出码 0 无法证明光线传感器可用。
- 经现场同意后用小音量验证左右声道，按需单独授权录音回放。用遮挡和恢复光线的方法核对读数，再单独观察屏幕亮度变化。避免上传原始设备输出。
- 若出现代码 4，优先核对菜单、脚本版本和实际参数。引导程序消耗末尾 ` y83-panel=2`，脚本对系统返回的完整行及一个 LF 取摘要。不要把菜单整行或去掉换行的字符串直接拿来比对。更换参数时同步跑[双模板检查](build-26c60.md)。
- 若已安装的脚本和参数匹配但任务仍失败，记录实际退出码、音频阶段和传感器状态，保留现场。不要循环启动任务、跳过固件或看门狗检查，也不要用 NPU 测试代替音频验证。

**回退**　如替换后出现新异常，先保存退出码和文件摘要。核对同一台机器的原件和备份后，仅恢复之前改动的文件及权限。恢复 `33131611…` 后，在 `990c52ca…` 主项下仍会退出 4。文件恢复不会撤销本次已经发生的硬件初始化，后续验证应记录所用菜单与实际运行方式。
