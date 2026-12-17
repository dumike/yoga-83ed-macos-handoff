# 当前交接

请先读 [12 月 17 日上午实机验收和下一步](26c60-trial.md)。外接试验已完成，内置迁移待办。下面保留 12 月 16 日任务与当时的机器状态。当前内置默认项已经更换，不要重放下文旧版配置。

## 12 月 16 日任务存档

[首页](../README.md) · [今天的变更与教训](2026-12-16.md) · [第二台安装](second-83ed.md) · [前一版待办存档](https://github.com/dumike/yoga-83ed-macos-handoff/blob/912b39996da49c53201b274ca832d45f0af5e9ae/docs/next.md)

**第一台已通过默认重启。今晚先做冷启动与只读检查。** 正常开机，无需 Ubuntu。能进桌面就先不改缩放、代理或无线开关。旧的测试入口、以前的固件编号、截图里的时间和早期刷屏都不能独立判断本次启动结果。

## 在另一台维护电脑上

- 新环境用 `git clone https://github.com/dumike/yoga-83ed-macos-handoff.git`，已有仓库先看 `git status -sb`。在干净的 main 上用 `git pull --ff-only`。保护本地未提交内容。
- 在仓库根目录运行 `python3 tools/verify.py` 和 `python3 tools/verify-panel.py`。Windows 上可用 `py -3.13` 替换 `python3`。第一次检查保留旧证据，第二次核对新菜单，两者都不连接设备。
- 新电脑需自己的授权。GitHub CLI、Git 提交身份、Codex、代理和 Yoga 的 SSH 分别核对。可用 `gh auth status`、`gh auth setup-git`、`git config --local --get user.name` 确认当前项目。第一台此前启用自启动的密钥 SSH，端口 22083。新客户机需要单独授权公钥，先在设备旁核验主机指纹。没有授权就直接用 Yoga 本机终端。不要复制旧私钥、上传令牌、记录订阅地址或公开网络标识。
- 第一台的整分区备份只在原维护电脑上。换电脑做只读验证完全可行，下一次写盘前重新取得可回读的备份。不要从本仓库猜测磁盘号。

<a id="boot"></a>
## P0　开机和显示

在已登录的 Yoga 终端、仓库根目录执行。以下只读取摘要，未授权访问时报告未确认。

```sh
bash tools/desktop83.sh
sysctl -n machdep.cpu.sysreg_TCR_EL1 | perl -ne 'print "SH0=",($_>>12)&3," SH1=",($_>>28)&3,"\n" if /^\d+$/'
sysctl -bn debug.x1e_sns_status | tr '\000' '\n' | cut -c1-64
/usr/bin/osascript -l JavaScript <<'JS'
ObjC.import('AppKit')
var app = $.NSApplication.sharedApplication, s = $.NSScreen.mainScreen
var f = s.frame, v = s.visibleFrame
console.log(JSON.stringify({points:[f.size.width,f.size.height],scale:s.backingScaleFactor,
  top:f.origin.y+f.size.height-v.origin.y-v.size.height,safe:s.safeAreaInsets.top,
  profile:ObjC.unwrap(s.colorSpace.localizedName)}))
JS
```

- [ ] 默认项自动到桌面，12 个 CPU、32 GiB、SH0=3 和 SH1=3。旧脚本中的 `sRGB false` 与 Display P3 相容，另读 profile 确认。两个内核的有效启动参数一样，单看 bootargs 不能证明 0034 已加载。
- [ ] 用内屏、退出全屏、打开系统菜单栏后核对 2944 × 1840 像素、1472 × 920 点、2×、90 Hz、P3、safe 0、top 30。空闲无黑胶囊，分别调音量和亮度，访达绿色按钮全屏，移开指针后顶边无固定黑带。试点左右上角和双轻点拖移。
- [ ] 等初始化完成再看传感器。早先稳定读数为 `req=11 respOk=11 respErr=0`。末次新内核采样时仍为 0。若持续不变，检查 `launchctl print system/local.yoga83ed.audio-awdl` 的退出码、62 份传感器文件和启动参数摘要，避免重复启动服务。
- [ ] 若第 1 项不稳，重启时用菜单第 2 项。若菜单没有出来，F12 选 `Yoga 83ED RAM trial`。保留故障时间和菜单选择。不要直接覆盖唯一正常入口。额外重启、写入、发布前与机主确认。

## P1　无线与内存

1. Wi-Fi 已可用。仍需复核「私有 Wi-Fi 地址」在系统申请、接口读回和路由器新关联记录三处是否一致。之前曾看到芯片使用出厂地址。只记录是否一致，排除路由器缓存，别在唯一 SSH 通路上强制断网。`reason 34` 是无线断开记录，与 `0034` 内存补丁是两件事。
2. 用不含隐私的文件双向测试隔空投送，分开记录发现、接受、传输和校验。另测屏幕共享活动时的顶部提示。启动时 AWDL 挂接正常只能说明接口已就绪。
3. 0034 尚无同负载对照。先测日常稳定性，再在有维护窗口时对两内核比较相同负载、温度、内存压力和交换使用量。`tools/test9g.sh` 临时占用大量内存，先保存工作，检查适用条件后再决定是否跑。避免把旧 9 GiB 成绩挪给 0034。

<a id="photos"></a>
## P2　应用和外设

- [ ] 用非个人样图测照片打开、缩放、编辑、导出与再打开。用不同天气效果复查前台应用。若失败，把当前会话新增报告按进程、格式、纹理级数和尺寸归类。历史报告数不能用作本次失败次数。
- [ ] 从独立 32 GiB 菜单试 USB-C 显示项。记录每块屏的可用比例、刷新率、插拔和指针位置。复测蓝牙配对、扬声器、麦克风、视频编码与长播放。按需验证 Windows 启动。
- [ ] 摄像头、合盖睡眠按机主要求等待上游。当前没有可靠的合盖睡眠结论，装包带走前正常关机。

## 离线测试还剩哪些问题

固定源码 `3563c00`，Linux 隔离环境。16 项原生组件测试有 15 项原样通过，包括触控板、USB 触控、显示、音频、视频和 GPU。内存延迟测试含 ARM 指令，在 AArch64 用户态模拟下通过 71 条消息。其余以 x86-64 主机编译、ASan / UBSan 检查。它们不能代替装机验证。

| 项目 | 可复查的结果 | 下一步 |
| --- | --- | --- |
| QRTR | [原测试第 118 行](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/tools/stage1-kc/native-display/test_qrtr_probe.cpp#L112-L118)期望发端 5/99。[驱动](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/tools/stage1-kc/native-display/X1EQrtrProbe.h#L365-L371)与本地锁定 Linux 的 `qrtr_send_resume_tx` 使用收端 1/1。仅在临时副本修改两项期望后通过 | 独立复现，保留原始失败。没有为测试去改驱动 |
| AWDL | [主机测试](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/tools/stage5-wifi/test-awdl-host.py)通过 1,657 项和静态检查。另一份 [BA 测试](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/tools/stage5-wifi/test-awdl-ba.py)编译失败，涉及 `hwdp_active`、`ba_tx_token` 和调用参数数量 | [patched_bridge](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/tools/stage5-wifi/build-ath12k-objs.py#L86-L97)直接读入已套 overlay 的代码。核对测试目标版本。现有源码可反向匹配 no-icmpv6-wake，deadline / session 补丁均不能无冲突正向叠加。保持本机已工作的组合，先补传输证据 |

两个差异只在本地研究，未向上游提交。若需要转交其他 AI，先让其阅读本文与 [交接记录](2026-12-16.md)，区分原作者发布状态、本机源码补丁和仍缺的实测，再提出变更。
