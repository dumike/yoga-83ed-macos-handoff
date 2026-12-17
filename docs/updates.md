# 12 月 15 日至 16 日的实机修改

> 历史快照。当前配置见[交接首页](../README.md)。音频脚本已更新，参阅[实机记录](26c60-audio.md)和[第二台安装步骤](second-83ed.md#audio)。勿把下文的早期基线直接装到新菜单。

[交接首页](../README.md) · [第一轮修复记录](changes.md) · [下一轮任务](next.md)

## 启动和存储

原交接使用一次性启动。先从 Ubuntu Live 恢复内置 UniXNU 的默认顺序，再在确认已备份的前提下，按[作者安装说明](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/docs/zh-CN/install.md)临时使用 `x1e-apfs-grow=1`。容器从 51,539,607,552 字节增至 914,032,701,440 字节。扩容后以 `fsck_apfs -n -l` 核对容器和 7 个卷，返回 0。分区边界未改，恢复菜单不会缩回文件系统。**不要再执行扩容。**

旧第 6 项把启动窗口直接扩大至 30 GiB，两次均未成功启动。恢复原菜单后校验 19 个原文件。后来单独放置新引导程序、驱动和菜单，保留 19 个原文件。原内核和 8 GiB 设备树继续使用。通过一次性启动后设为默认，无 BootNext 再次自动进入 macOS。Windows 排第二，这一轮未启动 Windows。详见[内存实测和回退](memory.md)。

## 开机任务与传感器

| 仓库内的实机文件 | 机内位置 | 属主和权限 |
| --- | --- | --- |
| [运行脚本](../macos/yoga83ed-audio-awdl) | `/usr/local/libexec/yoga83ed-audio-awdl` | root:wheel 0755 |
| [任务配置](../macos/local.yoga83ed.audio-awdl.plist) | `/Library/LaunchDaemons/local.yoga83ed.audio-awdl.plist` | root:wheel 0644 |

脚本使用作者已有接口。先核对机型、26C60、内屏启动参数和固件摘要，检查电池应答，再启动 ADSP、音频及 AWDL。音频按 10、20、30、40 四步到达阶段 15、35、50、70。手工和自动初始化后各做过三次低电平回路测试。未逐只检查扬声器和麦克风。AWDL 模式 4、MTU 1500，实际传文件待验。

传感器目录为 `/private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors`。第一次使用未经修改的设备副本曾出现注册错误、音频失败和电池停止更新，已撤回。后续只在 macOS 副本中修改以下 3 个文件，Windows 原件未改。

| 文件 | 修改 |
| --- | --- |
| `sns_reg_config` | 10 处 CRLF 转 LF |
| `json.lst` | 69 处 CRLF 转 LF |
| `tmd2755.json` | 末尾补一个右花括号，从 1050 字节变为 1051 字节 |

两类修正一起通过实测，无法单独归因。60 个 JSON 均能解析，整个目录的 62 项内容、权限与属主均通过校验。目录为 root:wheel 0755，单个文件为 root:wheel 0644。音频与电池通过后才允许启用 FastRPC。传感器响应 11/11，照度计数递增，色温开启。若本轮新增监听后自检失败，脚本请求停止监听。失败后本次开机不自动重试。

[传感器副本工具](../tools/sensor-copy.py)是为交接新整理的离线工具。只有持有同版本原始 62 文件的本地副本时才需要。可在仓库外运行 `python3 tools/sensor-copy.py /path/to/original /path/to/new-copy`。两个路径应位于本地临时工作区，输出必须是全新目录。工具核对修正后的清单摘要，只产生普通文件副本，不安装、不设置系统属主。实际设备已有修正副本，无需重新生成。

**回退**　要临时停用传感器初始化，可先核对内容并在同级无重名项时，将该机的 `sensors` 目录改名留存。下次启动脚本找不到该目录会保留音频和 AWDL。停用整个任务可用 `sudo launchctl disable system/local.yoga83ed.audio-awdl`，恢复用 `sudo launchctl enable system/local.yoga83ed.audio-awdl`。这两项控制以后的加载，当前会话已经启动的功能不会立即复原。

## 图形缓存、颜色与视频

- 按[作者的共享缓存同步脚本](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/tools/stage4-native-metal/sync-shared-air-cache.sh#L14-L28)在 Mac 做一次同步。15 个位置的 1,136 项去重得到 858 个文件、5,140,086 字节，位于 `/Library/GPUBundles/NativeAdrenoMetal.cache/air-v3`。同步前后清单一致，保留应用原缓存。未安装常驻同步任务，未测提速幅度。
- 双阶段绘制 16,384 像素一致，最后一轮 64×64 离屏清屏通过。某些脚本接口的 `getBytes` 回读仍为零，需用原版 Objective-C 探针复核。未重编或覆盖 GPU 插件。
- 仅把当前用户内屏的 Color LCD 调为 sRGB，保留完整 HDR 偏好。切回 Color LCD 可能再次出现扩展像素格式错误。[照片复测](photos.md)给出了恢复位置。
- 合成样片完成 720p、4K 的 H.264 与 HEVC 双向硬件转码，VP9 和带 BT.709 信息的 AV1 样片通过硬解。一份无色彩信息的 AV1 样片超时，仅补元数据的对照样片成功。未全局修改视频设置。
- 较早的 2 倍 HiDPI、轻点、蓝牙、显示与 Wi‑Fi 兼容代码沿用[上次交接](changes.md)。本轮核对了固定提交的 363 个源文件、57 个默认启动参数及 39 项内核补丁清单。对其中原先缺构建证据的 11 项另做了[逐项校验](kernel.md)。
