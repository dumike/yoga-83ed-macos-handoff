# Yoga Slim 7x 83ED · 新机装机与全量 Bug Fix 检查清单

面向基于 [sqlsec/Snapdragon-Hackintosh @ b7eb8dd](https://github.com/sqlsec/Snapdragon-Hackintosh/tree/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6) 装机的新一台 Lenovo Yoga Slim 7x 83ED（32 GiB，macOS 27.3 `26C60`）。

本清单汇总了本仓库自第一台、第二台演进至今**全部现役有效的 Bug Fix、建盘易漏配置、已踩坑项与不可跨机复制红线**，方便每台新机按阶段逐项打勾，避免遗漏。

> 历史已被替代的旧方案（如早期停用 `PerfPowerServices`、强制切 `sRGB` 绕过照片崩溃、早期 `0034` 内存方案、仅用于旧 CPU 回退的 `XnuCpuMetal` 补丁）均已标注排除，不再作为新机步骤。

---

## 阶段 0：装机前铁律与单机隔离红线

- [ ] **独立生成单机身份与磁盘边界**：重新生成新机自己的 `machine.env`、真实 `.adt` 设备树、随机种子、NVMe LBA 写入白名单和账户凭据；**严禁复制旧机的 EFI 引导包、设备树、GPT、钥匙串或无线凭据**。
- [ ] **禁止同源底包冲突挂载**：若使用同一底包镜像装机，切勿将两台机器的 APFS 系统卷同时接到同一台主机下挂载。
- [ ] **写盘前先全量备份**：在 Ubuntu Live 中完整备份新机的原 GPT、Windows EFI、固件 `BootOrder` 及独立 `UNIXNU` 分区，并在离线副本上先做核对。
- [ ] **首启只用一次性 `BootNext`**：试机阶段不改固件永久顺序，确认桌面验收通过后再把 macOS 调整到 `BootOrder` 首位，始终保留 Windows Boot Manager 与已验证可进桌面的旧内核回退项。
- [ ] **不要拿 Legacy CPU 60 Hz（旧第 3 项）当成已验证回退**：该项在第二台曾两次无法进入桌面，必须保留一份已实测可进桌面的原生内核作为真实回退。

---

## 阶段 1：引导层（EFI / 32 GiB 内存 / 全高无胶囊屏幕）

- [ ] **1. 32 GiB 高地址内存接管修复**（[`patches/y83-high.patch`](../patches/y83-high.patch)、[`patches/y83-menu.patch`](../patches/y83-menu.patch) → `Y83B7.efi` + `Y83TOP.efi`）
  - **修复问题**：上游默认 8 GiB 启动窗口位于 `0x880004000`，导致 `0035` 过滤高地址内存段，32 GiB 机型只识别 8 GiB。
  - **检查标准**：`hw.memsize = 34359738368`，`hw.memsize_usable ≈ 31.94 GB`（约 `29.75–30 GiB`），无 `refused` 页。
- [ ] **2. 无胶囊全高内屏选择修复**（[`patches/yoga-panel-choice.patch`](../patches/yoga-panel-choice.patch)、[`tools/prepare-panel.py`](../tools/prepare-panel.py)、菜单末尾参数 `y83-panel=2`）
  - **修复问题**：默认带刘海/胶囊安全区占位，损失顶部屏幕高度。
  - **检查标准**：生成匹配新机设备树的 `.zro` 副本；主项参数含 `y83-panel=2`（由 `Y83B7.efi` 消费，不会出现在 `sysctl -n kern.bootargs`）；进桌面后顶部安全区为 `0` 点、菜单预留 `30` 点、保留音量和亮度弹窗。
- [ ] **3. APFS 扩容完成后立即撤掉 `x1e-apfs-grow=1`**
  - **避坑**：仅首启临时使用一次，扩满容器后立刻从菜单移除该参数，避免留在日常启动项中。

---

## 阶段 2：内核补丁与用户态图形插件（上游 `b7eb8dd` 之外必合入的增量）

在按 [构建手册](build-26c60.md) 准备好上游 `b7eb8dd` 42 份补丁后，逐项核对以下 **9 份本地内核补丁 + 1 份合并构建 Metal 插件**：

### A. 无线与隔空投送（4 份）

- [ ] **4. Wi-Fi 主网卡匹配修复**（[`patches/X1EWifi-83ED.patch`](../patches/X1EWifi-83ED.patch)）
  - **修复问题**：原逻辑依赖 `IOInterfaceName=en0` 在本机绑定失败，导致 Wi-Fi 开关强制关闭、无法扫描。
  - **修复方式**：改为匹配 `X1EEthernet` 发布的 `IO80211InterfaceRole=Infrastructure`。
- [ ] **5. AWDL 对等接口匹配修复**（[`patches/X1EWifiAwdl-83ED.patch`](../patches/X1EWifiAwdl-83ED.patch)）
  - **修复问题**：只修主网卡时 `awdl0` 不挂接，启动反复报接口超时。
  - **修复方式**：匹配 `X1EEthernet` 发布的 `IO80211InterfaceRole=AirLink`。
- [ ] **6. Wi-Fi 类型 3 缓存扫描修复**（[`patches/26c60-fixes/board/03-X1EApple80211-cached-scan.patch`](../patches/26c60-fixes/board/03-X1EApple80211-cached-scan.patch)）
  - **修复问题**：扫描缓存为空时类型 3 扫描不立即返回。
  - **离线测试**：运行 `python3 -B patches/26c60-fixes/tests/scan-check.py`（30 组用例通过）。
- [ ] **7. AWDL BA 协商构建补丁**（[`patches/26c60-fixes/board/05-WiFi-BA.patch`](../patches/26c60-fixes/board/05-WiFi-BA.patch)）
  - **修复问题**：`ath12k` 桥接对象缺失 BA 协商差异。
  - **避坑**：由构建脚本自动作用于临时副本 `nw_awdl_bridge.c`，**切勿手动对原始文件重复打内层补丁**，也不要改写空白格式；构建日志需出现 `AWDL rebuilt src_nw_awdl_bridge.o`。

### B. 平台 / Siri / 电池 / 时钟（2 份，必须按顺序打在 `build/xnu-x1e/platform`）

- [ ] **8. NVRAM `options` 去重接管与 `IORTC` 资源发布**（[`patches/26c60-fixes/platform/ArmDTPlatform-x1e-z-options-iortc.patch`](../patches/26c60-fixes/platform/ArmDTPlatform-x1e-z-options-iortc.patch)）
  - **修复问题**：`options` 未由 `IODTNVRAM` 接管导致 `powerd` 写入报 `0xe00002ca`、电池界面显示“建议维修”且最大容量空白；同时设备树无 RTC 时发布 `IORTC` 资源属性。
  - **检查标准**：`ioreg -r -d 1 -n options` 归属 `IODTNVRAM`，`IOResources` 有 1 条 `IORTC` 属性，电池显示 `Condition: Normal` 与 `Maximum Capacity: 100%`。
- [ ] **9. 根设备树 `platform-name` 补值（修 Siri / 辅助功能崩溃）**（[`patches/26c60-fixes/platform/ArmDTPlatform-x1e-zz-platform-name.patch`](../patches/26c60-fixes/platform/ArmDTPlatform-x1e-zz-platform-name.patch)）
  - **修复问题**：缺少 `platform-name` 导致 `SiriPreferenceExtension`、`sirittsd`、`axassetsd` 在 `NeuralTTSUtils::is_ane_available` 反复崩溃，Siri 设置页无法打开。
  - **检查标准**：先打 `z-options-iortc` 再打 `zz-platform-name`；`ioreg -p IODeviceTree -d 2 -w0 -l` 可见 `"platform-name" = <"x1e80100">`，Siri 设置页可正常打开和滚动。

### C. GPU 稳定性与 Photos / Weather 显示修复

- [ ] **10. Adreno GPU 抢占超时恢复修复**（[`patches/26c60-fixes/board/04-X1EAdrenoCp-recovery.patch`](../patches/26c60-fixes/board/04-X1EAdrenoCp-recovery.patch)）
  - **修复问题**：抢占切换超时后环状态与等待计数未正确复位。
  - **离线测试**：运行 `python3 -B patches/26c60-fixes/tests/test-gpu.py`。
- [ ] **11. 用户态原生 Metal 插件（Photos XR10 & Weather 多级纹理修复）**（见 [x1e-metal-build](https://github.com/dumike/x1e-metal-build/tree/0e66b2b1ada7b3bbb1567db00df3af7ef8bd8d41)）
  - **修复问题**：纯上游 v59 在 Display P3 下打开“照片”（拒绝格式 552/554）或“天气”会崩溃。
  - **检查标准**：安装合并版 `NativeAdrenoMetalV2.bundle`（含 v59 + AIR 缓存 + XR10 + 多级纹理修复），无需为了“照片”降级切 sRGB；用 `layer_formats` 探针确认 P3 下 `80 / 552 / 554` 均接受。

### D. 关机卡住后自行重启修复（2 份补丁 + 启动参数）

- [ ] **12. FastRPC 传感器只读文件引用泄漏修复**（[`patches/26c60-shutdown/sensor.patch`](../patches/26c60-shutdown/sensor.patch)）
  - **修复问题**：传感器配置打开 Data 卷文件后等待 DSP 关闭，未关闭会阻塞关机时的 `/System/Volumes/Data` 卸载，触发看门狗重启。
  - **修复方式**：先将配置读入内存（单份上限 32 KiB），返回只读描述符前立即关闭磁盘文件。
  - **检查标准**：离线通过 `test_sensor.py`；运行态 `debug.x1e_fastrpc_status` 中 `roCopy>0`、`roErr=0`。
- [ ] **13. XNU 关机卸载诊断与断电保护修复**（[`patches/26c60-shutdown/shutdown.patch`](../patches/26c60-shutdown/shutdown.patch) + 主项参数 `x1e-shutdown-timeout=90`）
  - **修复问题**：原 15 秒超时偏短且超时后直接复位；缺乏卡顿阶段标签。
  - **检查标准**：离线通过 `test_sd.py`（16,384 组组合）及 `tools/verify-shutdown.py --kc`；实机从苹果菜单关机观察电源灯熄灭后 60 秒内不自行重启。

> **重建提示**：Linux 侧重建主 KC 时清掉 `KC_ONLY`，完整生成配套 `.trustcache` / `.gpuaddon` / `.adt` / `.zro`，并用 `tools/stage1-kc/verify_26c60.py` 与 `tools/verify-second-fixes.py --board` 复核（核对 7 KPI、67 Apple kext、13 板级驱动）。

---

## 阶段 3：macOS 系统盘（Data 卷 / Preboot 卷）必查配置与服务修复

以下几项在第二台初装时曾发生漏配并直接导致 **kernel panic、黑屏只有光标、无声无光感或开摄像头弹回登录界面**，新机务必逐条核对：

- [ ] **14. 安装并签名 `x1e-absentd`**（防认证登录后转圈无法启动 Finder / Dock）
  - **检查标准**：`x1e-absentd` 存在且通过静态签名核对，首次登录任务退出 `0`。
- [ ] **15. 在 launchd `disabled.plist` 中禁用 `com.apple.watchdogd`（必查！漏配必 panic）**
  - **修复问题**：第二台首次启动遗漏此项，开机约 85–95 秒触发 `watchdogd exited` 内核 panic。
  - **检查标准**：`launchctl print-disabled system` 确认 `com.apple.watchdogd => disabled`、`com.apple.BlueTool => disabled`，而 **`com.apple.PerfPowerServices` 保持 `enabled`**（勿照抄早期停用 PerfPowerServices 的旧文档）。
- [ ] **16. 配置 WindowServer 与全局 3 项显示偏好（必查！漏配易黑屏/仅见鼠标）**
  - `/Library/Preferences/com.apple.windowserver.plist`：
    - `CAEnableFramebufferCompression = 0`
    - `CAEnableIOSurfaceCompression = 0`
    - `CAEnableDeepFramebuffer = 0`（防请求 Metal 格式 550 导致 `WindowServer` 退出）
  - `/Library/Preferences/.GlobalPreferences.plist`：
    - `CAEnableDeepFramebuffer = 0`
- [ ] **17. 配置 PowerLog 轮询节流（防单核满载发热至 86°C）**
  - **修复方式**：`/Library/Preferences/com.apple.powerlogd.plist` 设置 `SMCMonitorCadence = 0`，同时确保 `com.x1e.smc-enable` 任务退出 `0`（`debug.x1e_smc = 1`）。
- [ ] **18. 音频 + AWDL + 62 份传感器开机任务（`local.yoga83ed.audio-awdl`）**
  - **修复问题与大坑**：该脚本会严格校验 `sysctl -n kern.bootargs`（含末尾 LF，不含 `y83-panel=2`）的 SHA-256；**凡改动启动参数（如加 `x1e-shutdown-timeout=90`、`x1e-camera=3`），必须用 [`tools/prepare-second.py`](../tools/prepare-second.py) 同步生成新版脚本**（已顺序合入 `b7eb8dd-audio-allowlist.patch` 与 `26c60-shutdown-audio.patch`），切勿直接安装早期基线 `macos/yoga83ed-audio-awdl`，否则会以 `exit 4` 静默退出导致**无声音、无环境光**。
  - **传感器固件**：从新机自身 Windows 分区只读提取 62 份传感器配置，修正换行和 `tmd2755.json`（每份 ≤ 32 KiB），核对 `adsp_dtbs.elf` 与 `qcadsp8380.mbn`。
  - **检查标准**：`local.yoga83ed.audio-awdl` 退出 `0`；`debug.x1e_audio_status` 为 `st=70 err=0 periodErr=0 spk(ok=1) mic(ok=1)`；`awdl0` `started=1 attached=1 mode=4`；`debug.x1e_sns_status` `req=11 respOk=11 respErr=0`；`debug.x1e_als_status` 报告数持续递增。
- [ ] **19. 补建 `Preboot` 中 `ExclaveOS` 隐私指示灯资源符号链接（必查！漏配开原生摄像头必导致 `WindowServer` 闪退）**
  - **修复问题**：按 `mk-macvm-disk.sh` 新建的 `26C60` 系统盘在 `/System/Volumes/Preboot/Cryptexes/` 下只有 `App` 和 `OS -> /`，缺少 `ExclaveOS`；开启任意原生 CMIO 摄像头时，`WindowServer` 渲染绿色隐私指示灯（`CASecureIndicatorLayer` → `SILServer`）因读不到 `SILManagerAssets.framework` 直接 `SIGABRT` 把用户踢回登录界面。
  - **修复命令**（未改任何苹果二进制，重启后 Preboot 自动恢复只读挂载）：
    ```sh
    sudo mount -t apfs -u -o rw /dev/disk2s3 /System/Volumes/Preboot
    sudo mkdir -p /System/Volumes/Preboot/Cryptexes/ExclaveOS/System/ExclaveKit/System/Library/PrivateFrameworks
    sudo ln -s /System/Library/PrivateFrameworks/SILManagerAssets.framework \
      /System/Volumes/Preboot/Cryptexes/ExclaveOS/System/ExclaveKit/System/Library/PrivateFrameworks/SILManagerAssets.framework
    ```
  - **检查标准**：`/System/Cryptexes/ExclaveOS/System/ExclaveKit/System/Library/PrivateFrameworks/SILManagerAssets.framework/cam_mic_mac.plist` 可读。

---

## 阶段 4：首次登录桌面后的必查修复

- [ ] **20. HiDPI 200% + 90 Hz + Display P3 色彩**
  - **修复问题**：首次登录默认可能落在 1× 2944×1840 或出厂默认描述文件。
  - **修复方式**：放置 4 份缩放设置与 [`macos/YogaDisplay-v3.1.js`](../macos/YogaDisplay-v3.1.js)（`Yoga 显示缩放.app`），切换为逻辑 `1472×920` / 物理 `2944×1840` / `2×` / `90 Hz`，通过 ColorSync 为当前用户内屏选用系统自带 `Display P3.icc`。
- [ ] **21. 触控板单指轻点与双轻点拖移修复**（见 [`docs/trackpad.md`](trackpad.md)）
  - **修复问题**：首次登录的用户偏好会覆盖系统级设置，且单独修改 plist 的 `Dragging` 不会同步到 I²C 实时状态。
  - **修复方式**：在「系统设置 → 触控板」开启“轻点来点按”，在「无障碍/辅助功能 → 指针控制 → 触控板选项」开启“使用触控板进行拖移（不使用拖移锁定）”（或经 `MTTGestureBackEnd` 将 `com.apple.mouse.tapBehavior` 设为 `2`）。
  - **检查标准**：运行 `bash tools/trackpad83.sh`，核对 I²C `MultitouchPreferences` 实时值为 `Clicking=Yes, Dragging=Yes, DragLock=No, TrackpadThreeFingerDrag=No, TrackpadThreeFingerHorizSwipeGesture=2`。
- [ ] **22. 原生 OV02C10 CMIO 系统摄像头免开发者账号激活**（见 [`docs/second-camera-cmio.md`](second-camera-cmio.md)）
  - **前提**：主项启动参数含 `x1e-camera=3`，已先完成第 19 项 `SILManagerAssets.framework` 修复，并保留 `/Applications/X1E Camera.app` 预览器。
  - **修复步骤**：
    1. 将 ad-hoc 签名的 `X1E Camera Extension.app` 复制到 `/Applications/X1E Camera Extension.app`（`codesign --verify --strict` 通过）。
    2. 在 `y83top.toml` 中保留原默认项（`lp-sip0=2050`）不变，仅追加一条非默认临时维护项（将 `lp-sip0=2050` 改为 `2051`，放开 `CSR_ALLOW_UNTRUSTED_KEXTS = 0x1` 这一单个 SIP 位；注意因 `X1ENVMeBlock` 保护，需在 Ubuntu Live 或 Windows 写 `UNIXNU` 分区）。
    3. 重启手动选该临时项进系统，运行 `"/Applications/X1E Camera Extension.app/Contents/MacOS/X1ECameraInstaller"`，并在「系统设置 → 通用 → 登录项与扩展 → 相机扩展」打开 **X1E Camera** 开关（无需付费 Apple 开发者账号、无需开启 `developer on`）。
    4. 重启回到**未修改的默认项（`lp-sip0=2050`）**，验证扩展仍保持 `[activated enabled]` 且 `system_profiler SPCameraDataType` 枚举出 `X1E FaceTime HD Camera`；实测系统应用与微信/腾讯会议出图及退出后物理灯熄灭。

---

## 阶段 5：已知未根治 / 暂缓项（新机避坑，勿误操作）

- [ ] **本地账户改密 5103（SEP 凭据写入失败）**：底层未修。**严禁**将 `;DisabledTags;SecureToken` 写入装机模板或开机任务；仅在确需改密且核实 FileVault 关闭、无安全令牌时，按 [`docs/26c60-login-password.md`](26c60-login-password.md) 单次临时追加并在改密完成后立即撤回。
- [ ] **NPU / Hexagon 精度问题（暂缓启用）**：W8A8 与 Q4 存在显著数值误差（见 [`docs/26c60-npu-repro.md`](26c60-npu-repro.md)），新机保持 `debug.x1e_cdsp_pas=0`，不安装 `x1e-npud` / `x1e-aned`。
- [ ] **合盖睡眠（暂缓启用）**：保持 `debug.x1e_sleep_enable=0`。
- [ ] **已知现象（勿误判为漏装）**：开机 `xART` 挂载到 `Data` 间存在约 60 秒等待；联网前平台时钟为静态初值（联网后自动校时）；Wi-Fi 日志仍会有数条私有地址设置报错（不影响联网）。

---

## 阶段 6：新机收尾一键核验命令

### 1. 维护端离线核验（不连机器）
```sh
python3 -B tools/verify-second-fixes.py
python3 -B tools/verify-second-camera.py
python3 -B tools/verify-shutdown.py
```

### 2. macOS 桌面只读总检（在登录桌面用户下运行，无需 `sudo`）
```sh
bash tools/second-runtime.sh --entry-5
bash tools/second-camera-check.sh
bash tools/trackpad83.sh
bash tools/wifi-timeline.sh
```
> 若新机重新编译了内核，其 `kern.uuid` 与固定文件列表会按新机构建结果变化，请先对比新机自己的构建清单，再对照上述 22 项逐一确认无遗漏。
