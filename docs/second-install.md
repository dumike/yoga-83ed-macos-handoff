# 第二台 Yoga 83ED 的 26C60 安装与修复实录

记录范围为 2026 年 12 月 17 日至 18 日，上海时间。两台均为 83ED，但内置盘、机器身份、启动文件、内核及运行记录须分别管理。

**已确认可进入桌面的入口**为内置的 `Yoga 2 83ED macOS 26C60` → `Yoga 83ED - second 32 GiB` → 第 1 项 `27.3 26C60 - full height`。第 3 项在这台机器上两次未能进桌面。下一位维护者请先读[六项待找回的内核修改](second-kernel-next.md)。日常开机无需插盘或按 F12。

[第二台菜单](../config/second-26c60/y83top.toml) · [第三轮实测与 13 项摘要](../evidence/second-26c60.json) · [分组源码摘要](../evidence/second-sources.json) · [离线比对工具](../tools/compare-second.py) · [桌面核查和 113 个文件](../tools/second-runtime.sh) · [最初安装手册](second-83ed.md)

## 最后一次固件维护

- 桌面验收后改用永久启动顺序。Ubuntu Live 复查机型、SSD、逻辑扇区、七个分区和 GPT 摘要，确认 macOS 三个分区均未挂载。以只读方式挂载 p7，全部 13 个文件与第三轮清单一致，默认项为 macos，所有项均已撤掉扩容参数。
- 核对加载路径、分区标识及启用状态后，先备份固件条目、启动顺序与详细文本，再只写 BootOrder。固件从 Windows、SanDisk、SKHynix 调为 **macOS、Windows、SanDisk、SKHynix**。内盘 p7 指向 `\EFI\UniXNU\Y83TOP.efi`，p1 指向 `\EFI\Microsoft\Boot\bootmgfw.efi`。两次复读时 BootNext 均为空，四条原有启动项的二进制内容未变。拔盘后 USB 条目可能消失或重新编号。
- 与安装前镜像比对，Windows EFI 的 120 个文件中有 117 个完全相同。变化的 3 个文件为 BCD、BCD.LOG、BOOTSTAT.DAT。只读解析 BCD 副本，发现新增 macOS 和两只 USB 盘的固件记录，原有键中只有固件管理器的显示顺序值不同，无键丢失。变化在本次调整顺序之前已存在。Windows 引导程序与原固件启动项均匹配原备份。此次固件调整前后整个 p1 分区的 SHA-256 保持一致，未写入 Windows 引导分区。
- 再进 Ubuntu 前，macOS 的上次**重启**日志显示 Data、xART、系统卷卸载结束，已挂载 APFS 卷数降至 0，经过 `vfs_unmountall(system) end` 到达 `platform_halt_restart`。其中也有 `pause_encryption_rolling_thread failed w/22` 提示。这个结果仅覆盖本次重启，断电关机仍需独立观察。

### 第四次，无外接盘自动启动验证

2026 年 12 月 18 日 01 时左右，固件永久顺序写入后，从 Ubuntu 正常重启。机主确认拔掉两只盘、未手选入口，自动进入 macOS。随后按原主机指纹重新连入，`diskutil list external physical` 检出 0 块外盘。[本次脱敏读数](../evidence/second-autoboot.json)与第三轮分别留存。

| 复测项 | 实测结果 |
| --- | --- |
| 版本、内存、分区 | 实际 26C60、Darwin 27.3.0、内核构建 UUID `FF39219F-706F-3794-9785-40F9EB3CB5E3`，启动参数摘要 `990c52ca…`，无扩容。12 核，32 GiB，系统可用 31,941,722,112 字节，disk0s5 容量 890,208,518,144 字节。 |
| 载入和文件 | 用上游 `verify_26c60.py` 对照本次实际加载清单，87/87 一致。启动后复核 113/113 个固定文件。Finder、Dock、WindowServer、loginwindow 在运行。 |
| 触控板和屏幕 | 轻点行为保持 2。两个用户域与实时 I²C 均为轻点、拖移开启，拖移锁定关闭。内屏 Display P3、2×、90 Hz、九个缩放档齐全，顶部安全区 0 点，菜单预留 30 点，两个压缩项及两处深色缓冲均为 0。 |
| 网络 | 驱动第 3.90 秒挂接，87.84 秒首次自动加入，101.35 秒驱动收到请求，101.69 秒连接，103.17 秒见 IPv4，默认路由 en0，HTTPS 200。仍记到 9 次私有地址设置错误。AWDL 模式 4、MTU 1500，等待接口超时数 0。 |
| 服务 | 音频任务初查还在运行，稍后自行结束，执行 1 次、退出 0。阶段 70，扬声器与麦克风就绪，周期错误 0。传感器 11/11 应答，光照计数 543 → 647 → 678 → 1152。FastRPC 和 VPU 计数与第三轮一致。 |
| 仍需解决 | 桌面检查返回 2，共三类警告。平台名仍缺失，早期抽样已有 sirittsd 5 份与 axassetsd 4 份报告。电池健康度空白、建议维修，仍有 powerd 写入错误。IORTC 实例数 0，当前电量库首个样本日期显示 12 月 2 日，同次系统时间为 12 月 18 日。一个 options 节点仍不能证明有去重代码。 |

本次确认了一次**不按键的重启**。尚未验证完全关机后再次上电、Windows 实际开机、回退项和长期稳定性。下表和安装各轮的时间、计数是当时的记录，以本节为最近一次读数。

## 来源与本次选择

截至部署时已核实个人交接库 [24ee55f 的第二台指南](https://github.com/dumike/yoga-83ed-macos-handoff/blob/24ee55fcfb556acbcc92f4b7bf893c0dd1723051/docs/second-83ed.md) 和上游 [b7eb8dd 的安装文档](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/docs/zh-CN/install.md)。个人库当天 7 次提交已在同一条 main 历史，采用最新合并状态本地构建。上游源码仓库未改动。

| 项目 | 本次做法与证据 |
| --- | --- |
| 系统底包 | 移动盘上的 26C60 分块镜像，已检查系统及数据卷，未见个人账户、主目录、登录设置或 SSH 主机密钥。底包原始制作过程没有完整日志。第一台缺少 Tart 支持，所以使用获准的离线隔离路线，在临时副本运行 DroidVM 524d27b 的账户和首次登录步骤。未在第一台挂载同标识卷。 |
| 新机身份与登录 | 本机独立生成硬件身份，通过本地窗口单独设置新机管理员凭据。未导入旧机用户数据、密码、无线凭据、SSH 授权或改密临时设置。底包 APFS 卷标识与第一台同源，不要把两台系统卷同时接到同一个系统下挂载。 |
| 系统与驱动落盘 | 分块写入后从内置 SSD 完整回读，全套 194 块校验通过。对系统版本、用户组及 126 个增补文件逐项复核。iSC 为底包的 500 MiB xART 布局，另保留 1 MiB 给内核日志。 |
| 主内核 | XNU 2681bf7 与上游 42 份补丁，按[构建指南](https://github.com/dumike/yoga-83ed-macos-handoff/blob/24ee55fcfb556acbcc92f4b7bf893c0dd1723051/docs/build-26c60.md)重建主项和独立 legacy 回退。主项校验得到 Darwin 与 KPI 27.3.0、107 个集合成员、440 段无重叠、93 个 Apple kext UUID 匹配、3 个信任缓存模块。 |
| 网络、图形与屏幕 | 保留交接库两处无线适配、32 GiB 高地址方案、全高显示与签名插件中的照片和天气修复，含 AIR 缓存。设备树按第二台重建。初始安全项为原面板 CPU 60 Hz，不能据此验收原生图形、无胶囊或 90 Hz。 |
| 音频、AWDL 与传感器 | 使用[新版音频任务](https://github.com/dumike/yoga-83ed-macos-handoff/blob/24ee55fcfb556acbcc92f4b7bf893c0dd1723051/docs/26c60-audio.md)，音频脚本摘要前缀 c345a5bf。主项与 legacy 全高参数摘要分别以 990c52ca、f5ebbdfe 开头。传感器来自新机 Windows 的只读副本，列表采用第一台核验版。只在副本修正换行和 tmd2755.json，最终 62 个文件。CPU 回退会跳过该初始化。 |
| 日常设置 | 安装匹配的图形、音频、蓝牙、DP、SMC、电量记录等组件，已放置 4 份缩放设置及显示工具。按交接设置中文、上海时区和触控板偏好。桌面回读后已补齐用户级触控板设置和 P3。 |
| 关机 | 主内核已合入[传感器和关机两份补丁](https://github.com/dumike/yoga-83ed-macos-handoff/blob/24ee55fcfb556acbcc92f4b7bf893c0dd1723051/docs/26c60-shutdown-fix.md)，主项参数为 90 秒关机保护。模拟检查 16,384 组关机组合、503 次注入失败和 15,501 次快照释放。第二台实际关机仍需单独观察。 |
| 范围 | [NPU 精度问题](https://github.com/dumike/yoga-83ed-macos-handoff/blob/24ee55fcfb556acbcc92f4b7bf893c0dd1723051/docs/26c60-npu-repro.md)尚未解决，按交接暂停启用。未自动取景，需签名批准的系统相机扩展未安装。未照搬仅有实测描述的第一台私有改动。未改 Windows 加密设置。 |

### 盘面、隔离和备份

新分区只占原未分配区域。原 Windows EFI、MSR、Windows 和恢复分区的四个分区表条目未变，安装写入完成时原 EFI 分区和备份逐字节一致。首次写入时原 BootOrder 0001,0000 和原固件启动项对照通过，使用 create-only 登记 0002，路径为 `\EFI\UniXNU\Y83TOP.efi`，仅用 BootNext 首启。该编号为首次记录，后续固件会重新分配。当时为了试机保留原顺序，最终顺序见本页开头。

| 内盘分区 | 容量 | 用途 |
| --- | ---: | --- |
| p5 | 890,208,518,144 字节，约 829.1 GiB | macOS 容器所在分区。初始 48 GiB。本次 macOS 和离线检查均确认扩至 829.07 GiB。 |
| p6 | 501 MiB | iSC 及末端日志区 |
| p7 | 1 GiB | 本机独立的 UniXNU FAT32 引导，已检查文件系统、全分区初次回读与最终 13 文件摘要 |

- 第 3 项临时加入 `x1e-apfs-grow=1`，相对已验证的原始菜单只增加 16 字节。主项、第二项和外接屏项的参数均未动。首次菜单与 13 个文件清单对应 first-grow.toml 和 first-grow.sha256。
- 外盘 YOGA83ED 下的 Yoga2/Backup/before 和 after 有安装前后的 GPT、原 EFI 镜像和固件记录。Yoga2/Verified 有菜单、清单和核查脚本。控制机私有目录另有 before、after、构建记录与 stage.tgz。Windows 上独立复核了安装前 7 项、安装后 7 项、维护资料 9 项的摘要。用本地 stage.tgz 与 first-grow.toml 在内存中重建的 13 项摘要和实际首启清单一致。上述内容仅供本机维护，未公开。备份不包含 Windows 个人数据。直接回写旧 GPT 会移除新增分区入口。
- 启动日志位置以第二台构建目录的 machine.env 和物理分区表为准，位于 iSC 末端预留区。先用 [fetch-xnu-log.sh](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/tools/fetch-xnu-log.sh) 的方法读取约 512 KiB 环形日志。避免下次 macOS 开机覆盖本轮记录。检查 apfs-grow、显示、输入、WindowServer 和 panic 记录，原始日志仅保存在本机。
- 模板、备份和原始日志只在对应的私有介质留存。新机独立构建目录里保留 board、kit、stage 和构建输出。切勿把系统映像、机器专用配置、无线配置、原始故障报告或内核二进制上传到公开仓库。已清理包含本地账户资料的临时构建层。

## 前三次试启动的顺序和结果

- 第 3 项初始使用 kc-b7.macho、原面板 .adt，目标 60 Hz。第 2 项共享这一版内核，改用全高 .zro 和原生 GPU。第 1 项使用独立构建的 kc-26.macho、全高 .zro、原生 GPU 和 90 秒关机保护。系统卷都是同一份 26C60。

### 第一次，默认第 3 项，在显示初始化附近停住

1. 现场画面确认新机第 3 项启动，最后显示驱动提交 2944 × 1840 的主图层，屏幕无响应。Ubuntu 读取 512 KiB 环形记录，按作者解码器核对得到 1,978 行。显示提交后日志仍有更新。watchdogd 三次因信号 5 退出，最后一行为 `panic(cpu 2 …): watchdogd[451] exited`。另有两份 26C60 崩溃报告记录 SIGTRAP，运行时间标记分别为 85、95 秒。尚未确认进程内部触发断言的原因。
2. 扩容日志返回 mkr=0、apfs_err=0。内盘主超级块和有效最新事务 926 都记录 890,208,518,144 字节。撤去第 3 项临时扩容参数后，13 个引导文件均与仓库模板的原构建清单 stage.sha256 一致。
3. 首装漏了第一台已停用的 com.apple.watchdogd。按批准范围使用 DroidVM 的 launchd 服务覆盖办法，在新机 Data 的 disabled.plist 中仅补这一条。保留原 8 项。此举会失去一项用户态卡死监测，主内核的 90 秒关机保护仍然保留。此项来自第一台的配置记录，第二台后续也未再见相同 panic。
4. 通过只读源和临时写时复制层在隔离虚拟机先验证，使用独立 APFS 读取器核对 7 卷，再对 80 个变化的 4 KiB 块做双向演练、私有备份和写后校验。刷新缓存后对照通过。事务 929 容量不变，账户与组、音频服务、图形设置无变化。原始记录与备份仅本机留存。开机后磁盘已发生新事务，不可直接回写旧块。
5. 固件重新枚举外设，将旧编号 0002 分给 SanDisk，启动顺序为 Windows、SanDisk、SKHynix。当时按路径登记新的 0003 并只设置 BootNext。Windows EFI 与 Boot0001 仍与原始副本相同。第二次启动依旧是第 3 项，永久顺序未改。外盘补充说明位于 Yoga2/After-boot-1。

### 第二次，第 3 项只能移动光标

第二次倒计时仍进第 3 项，能移动鼠标，指针经过的区域变蓝，始终不能完整显示登录窗口。上游解码器读取 4,678 行记录，未见第二次内核 panic、watchdogd、WindowServer 或 loginwindow 退出，能看到主图层和 128×128 光标图层。日志中另有 27 条 locationd 退出及 AMFI 验签提示，是否影响主项须实测，未据此更改安全策略。没有证据证明黑屏仅由某一偏好引起。

重新对照早期显示记录和作者 PowerLog 步骤。实盘检查在修复前确实检出了默认项仍指向无可用桌面的第 3 项、两条显示设置和电池设置缺失。先核对差分和可恢复性，再对新机 Data 仅改两个偏好文件的三条设置。将 `/Library/Preferences/com.apple.windowserver.plist` 中的 `CAEnableFramebufferCompression` 和 `CAEnableIOSurfaceCompression` 设为关闭，并将 `/Library/Preferences/com.apple.powerlogd.plist` 的 `SMCMonitorCadence` 设为 0。原有选项均保留。受影响的 89 个块已独立备份。其余 113 个固定文件、服务开关、账户组和 APFS 复读通过。将个人仓库生成的 after-acceptance.toml 提前用作这次试启动的菜单，只把默认选择从 safe 切换为 macos，防止再次倒计时进 CPU 项。新机的其余入口仍在。**此处提前使用菜单不代表已完成验收。**

外盘 `Yoga2/After-boot-2` 留有只读核查脚本和当时清单。该版固件检查仍以当时的试启动顺序为前提，永久顺序调整后应独立核对，不能为了让旧检查通过把 Windows 换回首位。

### 第三次，改用内置第 1 项

1. macOS 27.3 26C60，Darwin 27.3.0，内核标识与新机构建记录一致，87 项加载标识经原作者工具确认。系统识别 32 GiB，系统可用约 29.75 GiB。实际 APFS 容量 890,208,518,144 字节，本轮首次检查时没有外接盘。引导菜单和固件首选是两层设置。
2. 用户首次登录后的设置覆盖系统级触控板偏好。沿用第一台的设置面板方法，当前用户轻触行为 0 调至 2。内屏原本使用出厂描述文件，改为当前用户的系统 Display P3。重新读取 I²C 设备确认轻点和拖移已打开，拖移锁定关闭。登录后的图形和输入修正没有改 EFI，也没有退出会话或重启。
3. 90 Hz，2×，物理像素 2944×1840，安全区 0，顶部预留 30 点。无线、传感器、音频初始化、显卡格式试验和基本应用启动检查通过。正常关机与回退仍未实测，Siri 崩溃、电池健康写入、时钟和无线仍有差异。已按指示保留现状，等可访问原维护电脑后核对第一台 12 月 17 日下午的私有差分。

## 登录后实际修正

- **触控板**　系统级两个配置域原本已开启轻点和拖移。首次登录后的两个用户偏好域、实时 I²C 设备都为 0。依[第一台手势记录](https://github.com/dumike/yoga-83ed-macos-handoff/blob/24ee55fcfb556acbcc92f4b7bf893c0dd1723051/docs/trackpad.md)，使用本机设置面板相同的 MTTGestureBackEnd 将当前用户轻触行为从 0 设为 2。多次回读均一致，未改内核。可在触控板设置和辅助功能的指针控制里分别撤回。再次登录后两套用户偏好与设备读数仍保持。实际手感需由使用者确认。
- **颜色**　原为 Built-in PROLED XDR Display，ColorSync 无自定义项。依第一台最后的 P3 配置，通过 ColorSync 只选中当前用户、本机内屏的系统 Display P3.icc。新进程读到 Display P3。可在显示器设置切回原内建默认描述文件。未改变 HDR 和深色帧缓冲设置。
- **图形实测**　使用按上游源码构建的 [layer_formats.m](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/tools/stage4-native-metal/probes/layer_formats.m)，核对构建包和可执行文件摘要后运行并清理。P3 下 80、552、554 全部被接受。只检验像素格式设置，不涵盖呈现正确性。Photos 和 Weather 启动前均未运行，约 33 秒仍在，随后正常退出。未读取照片、截图、窗口标题，未录音、未取景。未重做 21 项像素对照、天气特效、照片编辑或 Safari 页面回归。
- **本轮核对的 Issue**　[内存 #4](https://github.com/sqlsec/Snapdragon-Hackintosh/issues/4)的高地址方案已用，[照片 #5](https://github.com/sqlsec/Snapdragon-Hackintosh/issues/5)的扩展格式已实测。另有用户报告的 [26C62 GPU 和显示问题 #15](https://github.com/sqlsec/Snapdragon-Hackintosh/issues/15) 及 [26C60 Apple 账户问题 #16](https://github.com/sqlsec/Snapdragon-Hackintosh/issues/16)，均未作为本机已确诊的缺陷，也没有据此更换组件。没有操作 Apple 账户。



## 第三轮的故障与待查项

| 优先级 | 证据 | 影响与后续 |
| --- | --- | --- |
| 高 · Siri 与辅助功能 | 按本次启动会话筛选，至 00:39 核到 SiriPreferenceExtension 1 份、sirittsd 17 份、axassetsd 17 份崩溃报告。抽查三者共同经过 SiriTTS 的 NeuralTTSUtils::is_ane_available 和 CFStringCompare。I/O 注册表未发现 platform-name。 | 第一台下午曾补平台名，随后能打开 Siri 设置。新机缺这次源码，现象有关联，但还没有单变量复测。没有停用服务掩盖崩溃，也未启动 NPU 实验。 |
| 高 · 电池健康 | 系统显示“建议维修”，最大容量空白。powerd 日志同时出现健康评估与 NVRAM 写入错误 0xe00002ca。原始设计容量、满充均读到 9067，循环 2 次。 | 第一台下午的健康状态已恢复。当前不能据此判定电池硬件故障。没有改限充、清 NVRAM 或写入模拟健康值。 |
| 高 · 引导和关机 | 上一轮第 3 项只显示光标。第三轮第 1 项成功，第 2 项没有在新机验证。之后已更新固件首选项。 | 第 1 项已自动重启通过，冷启动和回退未实测。保留两只维护盘。下一次关机时观察灯灭及至少 60 秒内是否重新开机。 |
| 中 · 时钟与无线 | 新机未看到 IORTC 服务，首次登录提示旧日期，联网后时钟已校正为上海时间。驱动约 3.86 秒挂接，87.14 秒首次自动加入流程，138.89 秒接到加入请求，139.18 秒连接，142.43 秒见 IPv4 事件。系统记了 8 次私有地址设置错误，AWDL 超时 0。 | 本轮含首次人工连接，不能当成冷启动自动联网耗时。接到请求后约 0.29 秒已连接。en0 本地管理位为 0，未比对路由器实际关联地址。没有关掉隐私选项或断开 Wi‑Fi。 |
| 中 · 验签 | 本轮内核日志有 8 条未指明文件的验签失败，另见 x1e-absentd、x1e-bluetool、x1e-dp0d 缺少 CMS 的记录。 | 两种 Metal 插件、音频 HAL 和五个工具通过 codesign 静态校验。静态校验不能解释全部内核提示。蓝牙及 DP 进程正在运行，未修改安全开关。 |

## 第三轮按安装和启动顺序逐项对照

第二台数据来自内盘离线读取及第三轮 macOS 登录后的运行检查。对照依据按时间区分，第一台较早的迁移记录用于核对文件与版本，后续关机修复记录用于核对最终运行状态。没有把第一台的硬件身份、登录钥匙串或整机镜像复制过来。

| 检查项 | 原作者的处理 | 第一台的证据 | 第二台的结果与差别 |
| --- | --- | --- | --- |
| 系统包 | 在支持 Tart 的 Apple 芯片 Mac 上制盘 | 已有 26C60，未检出 Tart 条件 | 按许可，使用移动盘无个人账户的底包，在 DroidVM 隔离环境补齐。实机 macOS 27.3 构建号 26C60。没有原制盘全过程记录。 |
| 机器身份与分区 | 按机器生成身份及 NVMe 安全边界 | 第一台自己的身份、分区和盘位 | 新机生成身份和边界。内盘 1,024,209,543,168 字节。离线可读 7 个卷，第三轮物理存储为 disk0s5，未接外盘。模板 APFS 标识同源，避免两台系统卷同时挂在同一主机。 |
| 内核 | 提供 legacy 和可选 26C60 | [正式主内核](https://github.com/dumike/yoga-83ed-macos-handoff/blob/24ee55fcfb556acbcc92f4b7bf893c0dd1723051/docs/26c60-shutdown-fix.md)用 26C60 | 本机重新构建并加载主内核 FF39219F…。42 项上游补丁清单、93 个 Apple kext UUID、3 个信任缓存模块离线通过。实机 87 项 UUID 与本机 KC 一致，成员名和版本也与第一台交接表完全一致。尚缺下午私有差异。 |
| 内存 | 高地址启动窗口 | 实机 32 GiB，可用 31,941,722,112 字节 | 实测 12 核、34,359,738,368 字节，系统可用 31,941,722,112 字节，约 29.75 GiB，与第一台一致。交换使用 0。交接 9 GiB 测试要求空闲大于 15 GiB，本轮空闲页约 8.25 GiB，未强跑。 |
| APFS | 临时启用 x1e-apfs-grow | 第一台已扩满 | 已从 48 GiB 扩到 890,208,518,144 字节，约 829.07 GiB。实机和离线读数一致。临时参数已撤。本轮日志未找到异常卸载提示，无法据此确认上轮干净卸载。 |
| Windows | 保留原 EFI 和启动顺序 | 第一台日常 macOS 第一 | 保留原 4 个 GPT 条目和 Windows EFI。试机阶段只用 BootNext，验收后调整固件顺序，差异见页首。未实测 Windows 启动。 |
| 菜单 | 首次从 CPU 60 Hz 起步 | 现行主菜单第 1 项为 26C60，倒计时 10 秒，另有 kc-b38 | 当前 20 秒，第 1 项进入主内核。前两项参数与第一台相同。第 2 至 4 项使用重新编译的 kc-b7。第 3 项先前两次均未得到可用桌面，当前尚无已验收回退。 |
| 系统监测 | DroidVM 允许逐条覆盖 launchd 设置 | 实机读取 com.apple.watchdogd 为 disabled | 第一轮遗漏导致内核停止。补齐后，本次服务为 disabled，原有 8 项仍保留。本轮没有新的 watchdogd 报告。少一项用户态卡死监测，主内核关机保护保留。 |
| 显示压缩 | CPU 路径处理部分压缩平面 | [早期经验](https://github.com/dumike/yoga-83ed-macos-handoff/blob/24ee55fcfb556acbcc92f4b7bf893c0dd1723051/docs/changes.md)保留两项压缩关闭 | 新机首装漏了两条。已补齐，本轮实读 CAEnableFramebufferCompression 和 CAEnableIOSurfaceCompression 均为 0。第三次同时切换入口，不能把恢复单独归因于两个偏好。 |
| 深色帧缓冲 | 原生图形插件加速 | 后期实测全局和 WindowServer 均关闭 | 系统级全局及 WindowServer 的 CAEnableDeepFramebuffer 均为 0。HDR、完整 10 位输出未验。 |
| 原生 Adreno | v59、AIR 缓存 | 用户签名构建加入 XR10 和多级纹理，修复照片与天气 | 原生发布标记和文件哈希一致。IORegistry 指向 NativeAdrenoMetalV2，Metal 默认设备报告 Qualcomm Adreno，空指令缓冲完成。P3 下作者探针 80、552、554 均接受。“照片”和“天气”后台启动超过 30 秒并正常退出。 |
| 全高内屏 | 标准面板与显示驱动 | 全高、安全区 0、顶部约 30 点，保留音量亮度提示 | 两套设备树分别重算 .zro，逐字节匹配。主项 artwork-device-subtype 为 0，顶部安全区 0 点、预留 30 点。亮度音量提示和四角触控待实测。 |
| HiDPI 和色彩 | 预设 9 个 2× 模式 | 最终为 P3，2944×1840，等效 1472×920，90 Hz | 四个文件和缩放工具正确，九个 2× 90 Hz 模式齐全。初始为出厂色彩。现已在当前用户内屏选用 Display P3。新进程复读 1472×920 点、2944×1840 像素、2×、90 Hz、P3。 |
| 无线和 AWDL | 原无线驱动与用户态服务 | 两处匹配控制器的实测修复。曾约 97 秒才联网 | 两份网卡补丁在构建树复核通过。默认路由 en0，IPv4 有效，三次 HTTPS 200，其中两次指定 en0。AWDL 启动并挂接，模式 4、MTU 1500。无传输时 awdl0 的接口状态为 inactive。私有地址仍有报错，双向传文件未验。 |
| 用户桌面 | x1e-absentd 配合本地账户 | 解决登录后访达和程序坞等待 | 本机新用户已登录，管理员和 staff 组、主目录属主正确，未发现自动登录配置。Finder、Dock、WindowServer 在运行。首次登录任务退出 0，x1e-absentd 文件和签名核对通过。简中、上海时区。未复制第一台临时改密例外。 |
| 输入 | 内置键盘和触控板驱动 | 轻点、双轻点拖移、无拖移锁定，三指横划 | 内置键盘两条类型均为 40。用户偏好初始覆盖了系统值，已用第一台的方法修正。触控板设备实读 Clicking=Yes、Dragging=Yes、DragLock=No、三指拖移 No、三指横扫 2。只有一个桌面，未实测跨桌面切换。 |
| 声音 | 音频 HAL 和启动任务 | [音频检查](https://github.com/dumike/yoga-83ed-macos-handoff/blob/24ee55fcfb556acbcc92f4b7bf893c0dd1723051/docs/26c60-audio.md)要求阶段 70，错误 0 | 主项参数与脚本摘要通过，任务运行一次并退出 0。阶段 70，错误和周期错误均为 0，扬声器、麦克风就绪。CoreAudio 显示双声道输入输出，48 kHz。没有听测或录音。 |
| 环境光与传感器 | 本机固件与传感器文件 | 62 份，11/11 应答，光照事件递增 | 本机 62 个传感器文件、6 个固件文件通过。11/11 应答，错误 0。环境光来源 tcs3701_hw，报告 4659 → 4882，末轮 3 秒内 13759 → 13790。尚未实测亮度跟随。 |
| 其他服务 | 蓝牙、SMC、DP、显示就绪、视频编码 | 7 个与上游同版服务文件 | 与上游一致的七个文件均逐一复核。蓝牙处于开启状态，蓝牙、DP 和视频编码服务各运行一个。VPU 阶段 20，无驱动或系统错误，复位计数 0。未测配对、外屏、硬编解码效果。 |
| 电池记录 | [x1e-powerlog.sh](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/tools/macos/x1e-powerlog.sh)启用两个服务并设置轮询为 0 | 第一台早期有异常，下午更新后读到健康状态和最大容量 | SMC=1，两个服务均启用，轮询 0。BatterySample 1 → 2 → 3，BatteryUI 2 → 5 → 7。同一进程 1,033 秒 CPU 增量约 0.98 秒，单核平均约 0.095%。充电阈值读回 100/95，未改。健康字段异常，24 小时曲线未验。 |
| 关机 | 提供超时和跟踪 | 加传感器与卸载保护，实机通过 1 次 | 90 秒参数、主内核 UUID 及 FastRPC 计数吻合。roCopy=63、roFree=61、roErr=0，与第一台相同。关机和随后自然启动仍须观察，当时尚未进行关机观察。 |
| 相机与 NPU | 可选实验性方案 | 用户同意相机参数，NPU 因数值精度问题暂停 | 相机允许级别 3，运行级别 0，流 0，系统扩展 0，未取景。CdspNpu 驱动已加载，CDSP 运行值 0。第一台曾留有 x1e-npud，新机未安装该工具或 x1e-aned，遵循暂停实验的决定。 |
| 仍未知 | 项目有实验边界 | [尚存差距](https://github.com/dumike/yoga-83ed-macos-handoff/blob/24ee55fcfb556acbcc92f4b7bf893c0dd1723051/docs/upstream-gap.md)含私有地址、日常冻结、待机、电池健康等 | 合盖睡眠保持禁用。未测休眠唤醒、USB4 隧道、随航、接力、iPhone 镜像和长期冻屏。自然关机和冷启动待验收，第四轮已记录 Wi‑Fi 自连。 |
| 调频、内存延迟与睡眠 | 按对应机型驱动和启动参数 | 调频档 3，内存延迟控制已运行，合盖睡眠暂缓 | 三个 CPU 簇在线，调频档 3，memlat 运行及配置值均为 1，失败 0/0。热上限读数 95°C，仅表示设定值。当前睡眠开关 0。没有做高负载温控试验。 |

## 怎么复核

对交接库的 57 个参考文件校验摘要。重新运行 verify-26c60、verify-shutdown 和 test-profiles，覆盖 7 个显示及保护条件、8 个 AWDL 用例。实盘读回包含 **13 个 EFI 文件、113 个固定文件和额外的可变偏好与账户条件**。初装的 126 个增补文件含可变项，与固定文件有重叠，不能相加。

只读程序绑定新机的分区表摘要、安装清单和第三轮主菜单。故意使用旧的 CPU 默认菜单、带扩容参数的首启菜单均返回失败。模拟去掉 watchdogd、两个显示偏好和电池轮询值，逐项触发失败。当时在 Ubuntu 以 `--check-next` 核验通过。此后固件顺序已改变，注意区别旧检查的试机条件与当前目标。该程序不对已经启动的 macOS 做运行时验收。

在可信的本仓库副本里用 Python 3.11 或更新版本复核。第三个命令需要指定本机内置引导分区的只读副本，路径应为包含 EFI 目录的那一层。

```bash
python3 -B tools/compare-second.py
python3 -B tools/verify-shutdown.py
python3 -B tools/compare-second.py --internal "$SECOND_ESP_COPY"
```

在第二台 macOS 当前已登录用户下运行以下只读检查。脚本不会上传数据。日志中只统计可读、可归到本次启动且在名单里的报告。旧版本或新编译的内核可能出现预期差异，先核对构建号和内核 UUID。

```bash
/bin/bash tools/second-runtime.sh
/bin/bash tools/desktop83.sh
/bin/bash tools/trackpad83.sh
/bin/bash tools/wifi-timeline.sh
```

第三轮运行时检查返回 2，需看电池、平台名和崩溃计数三类提示。完整已加载清单与[第一台内置迁移记录](../evidence/26c60-internal.json)的 `loaded_without_usb` 成员名称、版本一致，UUID 对照本机 KC。工具在本地临时副本上用旧默认菜单测试为 12/13，换成本机第三轮菜单后为 13/13，只多一行换行也会被检出。

## 进不了桌面时怎样回退

优先从 F12 按名称选 Windows Boot Manager，或用原 SanDisk 进「试用 Ubuntu」先取日志。不要使用外盘上第一台的旧菜单。若只是要恢复 Windows 优先，用固件界面把 Windows 移回第一，保留第二台的独立入口。若以后换新内核，保留本页已进入桌面的全套 13 文件和菜单，按本机记录回退整个匹配文件集。第 2 项仍待验证，第 3 项已出现两次故障，第 4 项只供外接显示测试。严禁直接写回旧事务的 APFS 块、旧 GPT 或另一台的 EFI。
