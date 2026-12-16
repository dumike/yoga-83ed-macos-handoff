# 修复过程与差异

> 历史快照 · 保留早期做法和当时读数。当前引导、P3、缩放与验收请先看[12 月 16 日晚交接](2026-12-16.md)和[现役菜单](../config/panel34/)。

[交接首页](../README.md) · [只读核验](checks.md) · [下一轮任务](next.md)

> 以下六节记录 12 月 15 日较早的状态。后续内存、显示、音频、传感器、磁盘和网络的变化见[第二轮修改](updates.md)。当前启动方式见[交接首页](../README.md)。

## 版本依据

| 组件 | 版本和出处 |
| --- | --- |
| 系统 | macOS 27.3，构建号 26C60，arm64。保留已有系统盘和机器专属配置 |
| 板级项目 | [sqlsec/Snapdragon-Hackintosh @ 3563c00](https://github.com/sqlsec/Snapdragon-Hackintosh/tree/3563c007c6de461a9c6899f8e0ffe091dbd8e971)。以[安装文档](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/docs/zh-CN/install.md)和[配置模板](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/config/unixnu.toml)为基线 |
| GPU | [UniXNU/NativeMetal @ f884d7e](https://github.com/UniXNU/NativeMetal/tree/f884d7ea60213e366d6b3da4d3427ac151b41ad2) 加板级项目的 [v59 补丁](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/tools/stage4-native-metal/patches/NativeMetal-x1e-v59.patch)，搭配 [Mesa @ 85fda3b](https://gitlab.freedesktop.org/mesa/mesa/-/tree/85fda3b36405bcaea8bffc64aa4f2651dc90770d) 和项目的 ir3 改动 |
| 编译环境 | [公开工作流](https://github.com/dumike/x1e-metal-build/blob/8680a70ef1813428cea353f17fe153506aa19f4c/.github/workflows/build.yml)在 GitHub 提供的 Apple Silicon 标准机上运行作者的 Mac 编译步骤。使用 Xcode 27。[成功运行记录](https://github.com/dumike/x1e-metal-build/actions/runs/49503837906)。归档有保留期限 |
| CPU 回退 | [xnulinux v2026.12.6](https://github.com/AFK-surf/xnulinux/releases/tag/v2026.12.6) 的 XnuCpuMetal，另有下述本机兼容改动 |

本次复用了制盘时的内核集合。原始构建环境的所有依赖版本无法逐一追溯。内屏、外屏启动参数与固定提交逐项对照过。本机保留了显示和无线兼容改动，整个启动包与作者模板存在差异。

## 1　从重复启动到可见的登录窗口

**故障**　早期 WindowServer 反复退出。系统盘缺少 CPU 图形插件和原生图形插件。补齐 CPU 插件后出现新的行跨度问题。后来鼠标可移动，主画面仍然黑屏。

**处理**　按作者的安全模式先建立 60 Hz 回退。CPU 路径修正了把 16 行的跨度当成一行的处理。对 `libxnu_m2v.dylib` 的图像拷贝长度也做了单独修正，复现样本原计算少 2944 字节。该修改属于 CPU 回退路径。

在[显示驱动](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/tools/stage1-kc/native-display/X1EGopDisplay.cpp)的本机副本中，补充对 `&b38` 主色平面的识别、偏移、行跨度处理和边界检查。单独的 BGRA 光标可见，只能证明光标图层能显示。回退内核以 `kc-b38.macho` 保留。

**保留项**　系统级 WindowServer 偏好中的 `CAEnableFramebufferCompression` 和 `CAEnableIOSurfaceCompression` 均为 false。没有独立证明这两个值都必需，后续不要同时变更多个显示变量。

## 2　从登录转圈到桌面

按[安装文档第 4.2 节](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/docs/zh-CN/install.md)的思路补齐本地用户和首次设置状态，保留密码登录。首次能看见登录窗口后，认证成功仍未能启动访达和程序坞。原镜像缺少 [x1e-absentd](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/tools/stage4-absentd/absentd.c)。核对项目中已停用的服务后安装该组件，让等待这些服务的客户端及时收到返回。之后能进入桌面。

内置键盘登记为 ANSI。开启用户的“轻点来点按”并刷新偏好。切换原生 GPU 前后，使用者都验证了单指轻点可以选中图标。仅凭驱动属性中的旧值判断此功能会误判。

## 3　Wi-Fi 有接口却不能打开

**现象**　无线服务和 airportd 均在运行。系统已公布 en0，但开关显示强制关闭，扫描及开机请求计数为零。内核先记录接口发布，约一分钟后无线驱动仍找不到对应控制器。第一版辅助工具还误把取地址命令成功当作已联网，后续改用实际关联、地址、路由和 HTTPS 验证。

**作者方案**　核对并运行启动包内的[无线安装脚本](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/tools/stage5-wifi/build-supplicant-macos.sh)，恢复模板的无线参数。只重装用户态服务仍无法让驱动绑定。

**本机差异**　在 [X1EWifi 的查找逻辑](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/tools/stage1-kc/native-wifi/X1EWifi.cpp#L1140-L1186)中，原先依赖 `IOInterfaceName=en0`，改为匹配 [X1EEthernet 发布的属性](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/tools/stage1-kc/native-display/X1EEthernet.cpp) `IO80211InterfaceRole=Infrastructure`。保留提供者必须是 `X1EEthernet` 的条件，以便区分虚拟接口。现场用已有内核副本做等价修改，未全量重编。源码等价差异和回退文件保存在本机。

**结果**　`kc-wifi.macho` 继承先前的显示兼容处理。CPU 回退项完成选网和联网，切换原生 GPU 后在登录前自动重连。此次为本机验证，尚未证明所有固件版本都需要同一改动。

## 4　恢复原生 Adreno 和 90 Hz

联网的 CPU 会话中 Safari 在图形初始化时退出。重新按[作者第 8 节](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/docs/zh-CN/install.md#L233-L243)编译并安装 `NativeAdrenoMetalV2.bundle`、`X1EAudio.driver` 和 `x1e-vt-encoderd`。经过归档摘要、架构、签名和安装后文件回读核对。GPU 安装参考[原项目脚本](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/tools/macos/install-native-metal.sh)。使用云端 Mac 是构建环境的变化。

在独立的 UniXNU 分区加入两项原生配置。内屏的 57 个启动参数及外屏的 60 个参数分别与模板原文一致。两者路径都指向保留无线修复的内核。另留两个 60 Hz 回退项。更早共用原内核的三个旧选项已归档，未调整分区大小。

**第一次原生启动仍失败。** 图形层请求 Metal 格式 550，驱动报告 IOSurface 格式或尺寸不受支持，WindowServer 在创建合成目标时退出。当时无线已经连接。启动参数中已有 `x1e-fb-bgra=1`。

参考 [UniXNU 的显示配置](https://github.com/UniXNU/UniXNU/blob/60f73051caf28c05c8833412d10a07d5dab2943e/scripts/add-gpu-plugin-data.py#L81-L95)中针对 backboardd 的做法，在这台 macOS 的系统级 WindowServer 和全局偏好中写入 `CAEnableDeepFramebuffer=false`。这是本机适配，会限制部分高位深显示效果。保留原生插件和 90 Hz。系统在同一次启动内重试，随后登录成功。WindowServer 连续运行超过 30 分钟，Safari 可加载网页。图形格式警告和“照片”问题见[待办](next.md#photos)。

## 5　恢复 200% HiDPI

启动日志列出了 2 倍模式，后续实际桌面使用的是 2944 × 1840 的 1 倍模式。通过 CoreGraphics 枚举包括同名分辨率在内的模式，选择同时满足逻辑 1472 × 920、物理 2944 × 1840、90 Hz 的选项。这对应[原作者列出的原生 2 倍模式](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/tools/perf-suite/hidpi-override.sh#L29-L35)。

通过 [CoreGraphics 持久显示配置](https://developer.apple.com/documentation/coregraphics/cgconfigureoption/permanently)提交后，AppKit 返回缩放因子 2。系统与用户配置都保存了 2 倍和 90 Hz，原显示设置已备份。未改变 EFI 或安装额外的分辨率覆盖文件。显示模式编号可能因机器或启动而变化，按尺寸和刷新率选择。

## 6　音视频、蓝牙和功耗

| 项目 | 做过的事 | 尚缺的证据 |
| --- | --- | --- |
| 音频 | 恢复此前暂时停用的 coreaudiod 和 audiomxd。安装[音频 HAL](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/tools/stage1-kc/native-audio/hal/build-hal-on-mac.sh)，保留 83ED 固件。CoreAudio 已识别默认输入、输出 | 实际扬声器输出和麦克风录音 |
| 视频 | 安装[视频辅助服务](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/tools/stage1-kc/native-video/daemon/build-daemon-on-mac.sh)，服务运行并注册解码路径 | 真实影片硬件解码与导出 |
| 蓝牙 | 已切至[仓库版 BlueTool](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/tools/stage5-bt/x1e-bluetool.c)。原生模式下控制器显示开启 | 蓝牙设备配对、重连、音频 |
| 外屏 | 已安装外屏辅助服务，保留第二启动项 | USB-C 显示器热插拔、唤醒和触控 |
| 功耗 | PerfPowerServices 连续约 28 分钟占用一个核心，采样指向对 Apple SMC 指标的反复查询。参考 [xnulinux 制盘脚本](https://github.com/AFK-surf/xnulinux/blob/main/scripts/mk-macvm-disk.sh#L65-L66)，只停用该项。没有照搬整张禁用清单 | 部分功耗统计会缺失。温控和电源管理继续运行。空闲最高传感器曾从约 86°C 降至约 50–59°C，尚缺同负载的长期测试 |

最初停用音频服务是早期排障措施。当前音频服务已经恢复。新的交接请以前面的实机状态和[基线文件](../baseline.json)为准。
