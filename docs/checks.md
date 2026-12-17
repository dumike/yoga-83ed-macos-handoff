# 只读核验

> 历史快照。当前配置见[交接首页](../README.md)。音频脚本已更新，参阅[实机记录](26c60-audio.md)和[第二台安装步骤](second-83ed.md#audio)。勿把下文的早期基线直接装到新菜单。

先在 Yoga 用 `/bin/bash tools/desktop83.sh` 确认当前模式、挂接状态、音频、光感和视频状态。[本轮记录](wireless-display.md) 列出了两份菜单与检查范围。

[交接首页](../README.md) · [基线 JSON](../baseline.json) · [下一轮任务](next.md)

在 Yoga 的 macOS 终端里逐段运行。以下命令不修改偏好、不切换显示模式、不调用 sudo。核对结果时只记录必要的字段，原始日志和账户信息留在本机。

## 1　识别本次启动

```bash
sw_vers -productVersion
sw_vers -buildVersion
sysctl hw.memsize hw.memsize_usable hw.pagesize
sysctl -n kern.bootargs | shasum -a 256
sysctl -n debug.x1e_dpu_90hz
```

上次内屏结果为 27.3、26C60、装机 34359738368 字节、可用 32210157568 字节、4096 字节页、摘要前缀 `f5ebbdfe6efe`、驱动值 `2`。摘要包含管道中 sysctl 输出的最后一个换行符。内屏和外屏参数的完整摘要见基线。外屏只做过静态比对。参数摘要覆盖启动参数，不能证明内核、附件或图形插件版本相同。

## 2　复核屏幕和桌面

用当前桌面用户运行 `/bin/bash tools/trackpad83.sh`，分别查看用户偏好和 I²C 设备的 `MultitouchPreferences`。本机轻点拖移通过时 `Clicking=Yes`、`Dragging=Yes`、`DragLock=No`。如果只有一个桌面，先增加一个空间再试三指横扫。详见[手势测试步骤](trackpad.md)。

```bash
/usr/bin/osascript -l JavaScript <<'JS'
ObjC.import("AppKit")
ObjC.import("CoreGraphics")
var s = $.NSScreen.mainScreen
var m = $.CGDisplayCopyDisplayMode($.CGMainDisplayID())
console.log("logical", $.CGDisplayModeGetWidth(m), $.CGDisplayModeGetHeight(m))
console.log("pixels", $.CGDisplayModeGetPixelWidth(m), $.CGDisplayModeGetPixelHeight(m))
console.log("scale", s.backingScaleFactor, "Hz", $.CGDisplayModeGetRefreshRate(m))
JS
defaults read com.apple.AppleMultitouchTrackpad Clicking
ps -A -o pid,etime,comm | grep -E '/(WindowServer|Finder|Dock|Safari)$'
```

仅接内屏时预期 `logical 1472 920`、`pixels 2944 1840`、`scale 2 Hz 90`，轻点为 1。要看当前模式，单看模式列表或屏幕支持的最高刷新率可能误判。观察 5 分钟，重复查 WindowServer 的 PID 和运行时长，正常使用中进程不应反复更换。Safari 需要先手动打开。

```bash
for f in /Library/Preferences/com.apple.windowserver.displays.plist "$HOME"/Library/Preferences/ByHost/com.apple.windowserver.displays.*.plist
do
  plutil -p "$f" | grep -E '"(Wide|High|Scale|Hz)"'
done
for f in /Library/Preferences/com.apple.WindowServer.plist /Library/Preferences/.GlobalPreferences.plist
do
  plutil -extract CAEnableDeepFramebuffer raw "$f"
done
```

单内屏已保存的两组配置均为 `Wide=1472 High=920 Scale=2 Hz=90`。显示设置可能要数秒才写完。有其他显示器历史记录时会出现多组，先确认当前内屏模式。两个深色帧缓冲偏好均为 false。

## 3　确认装的是哪次构建

```bash
shasum -a 256 \
  /Library/GPUBundles/NativeAdrenoMetalV2.bundle/Contents/MacOS/NativeAdrenoMetalV2 \
  /Library/Audio/Plug-Ins/HAL/X1EAudio.driver/Contents/MacOS/X1EAudio \
  /usr/local/libexec/x1e-vt-encoderd
system_profiler SPDisplaysDataType | grep -iE 'Metal|Adreno'
sysctl -n debug.x1e_vtpv_status
```

将三个文件摘要与基线中的 `published_build_executable_sha256` 比较。换 SDK、重签名或重编后应记录新版本和原因。系统报告使用了兼容的 GPU 名称，硬件仍为 Adreno。识别到 Metal 或视频服务只能证明对应层已被识别，还需实际应用测试。

## 4　确认网络、温度和服务

```bash
route -n get default | awk '/interface:/{print $2}'
launchctl print-disabled system | grep -E 'PerfPowerServices|audio.coreaudiod|audiomxd'
ps -A -o pcpu,etime,comm | grep -E '/(PerfPowerServices|powerd|thermalmonitord|coreaudiod|audiomxd)$'
sysctl -n debug.x1e_tsens
```

确认无线连接且没有 VPN 或其他优先网卡时，默认接口应为 en0。可手动访问正常使用的网站，分别核对联网和网页渲染。上次停用的是 `com.apple.PerfPowerServices`。温控、电源和音频进程当时均在运行。温度要在相同环境和负载下比较。

## 5　检查更新后的启动任务和网络

从本仓库根目录按需执行。前两项只读。最后一项使用本机统一日志，可能需要管理员权限。脚本只输出筛选后的阶段、时间与状态码。

~~~sh
sh tools/check-after.sh
sh tools/basic83.sh
sudo sh tools/wifi-timeline.sh
~~~

预期音频阶段 70、错误 0，传感器请求 11/11，环境光计数增长，AWDL started=1、attached=1、模式 4、MTU 1500。开机任务为一次性任务，退出码 0 且不常驻符合设计。没有在短期日志中找到接管页数时，同时核对可用内存和设备树。网络要看加入到认证之间的时间，不能只看连接成功。

## 6　把结果交给下一位开发者

每轮只记录发生变化的字段。推荐为每个差异写一行。

| 检查项 | 上次基线 | 这次结果 | 证据 | 下一步 |
| --- | --- | --- | --- | --- |
| 冷启动后缩放 | 关机前是 2 倍 | 待测 | 当前模式及两组已保存配置 | 若回到 1 倍，检查发生在登录前还是登录后 |

基线中 `null` 或列在 `not_verified` 内表示未验证。原始基线保留作历史对照，新数据另存日期和系统构建号。不要把含本机标识符的完整系统报告放在公开仓库。
