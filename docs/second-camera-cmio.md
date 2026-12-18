# 第二台 83ED · 原生 OV02C10 摄像头 CMIO 系统扩展激活与持久化记录

2026-12-18，上海时间。此记录对应第二台 Lenovo Yoga Slim 7x 83ED（macOS 27.3 `26C60`，Darwin `27.3.0`，默认第 5 项内核 UUID `79F0BF9D-6D08-3E45-86DA-D793F60613A7`）。

**结论摘要**：无需购买 Apple 付费开发者账号、无需 Apple ID、无需安装 Xcode 或配置证书，仅需在临时启动项中放开 **1 个 SIP 位**（`lp-sip0=2050` → `2051`）完成一次性注册与系统设置批准，并补齐本机缺失的 `ExclaveOS` 隐私指示灯（`SILManagerAssets.framework`）符号链接；随后重启回到**完全未修改的默认第 5 项（`lp-sip0=2050`）**，原生 CMIO 系统摄像头依然保持 `[activated enabled]` 并自动启动，且 `second-runtime.sh --entry-5` 全部 113 项固定文件及音频/环境光/Wi-Fi/AWDL/GPU/90Hz/200% 缩放检查零回归通过。

---

## 一、两处根因定位（二进制分析 + 实机日志）

### 1. 为什么原 `lp-sip0=2050` 下 ad-hoc 签名激活报 `Code 8 / -67050`

- **宿主程序 `amfid -424/-67688` 并非真正阻断点**（已实测日志）：虽然 `amfid` 对带 `com.apple.developer.system-extension.install` 的 ad-hoc 宿主程序报错且 AMFI 打印 `hook..execve() killing`，但上游 XNU 补丁 `0017`（`x1e_amfi_off()` 在 `amfi_get_out_of_my_way=1` 时将 `imgp->ip_mac_return` 清零）阻止了杀进程。宿主进程随后正常连接 `sysextd`，`sysextd` 成功读取宿主权限、通过 `/Applications` 路径检查并将内层扩展暂存到 `/Library/SystemExtensions/.staging/`。
- **真正拦截点在 `sysextd` 校验阶段唯一一处 `_csr_check(0x1)`**（本机 `26C60` `/System/Library/Frameworks/SystemExtensions.framework/Versions/A/Helpers/sysextd` 反汇编）：
  - `sysextd` 调用 `_csr_check(0x1)`（`CSR_ALLOW_UNTRUSTED_KEXTS`，bit 0）。
  - 当前默认项 `lp-sip0=2050`（`0x802` = `CSR_ALLOW_UNRESTRICTED_FS | CSR_ALLOW_UNAUTHENTICATED_ROOT`）未置位 bit 0，因此 `sysextd` 走入 Apple 证书链/公证要求，导致 ad-hoc 签名包在 `SecStaticCodeCheckValidity` 报 `-67050`（`OSSystemExtensionErrorDomain Code 8`）。
  - 当 bit 0 置 1（最小即 `lp-sip0=2051` = `0x803`）时，`sysextd` 直接切换代码要求为字面量 `"always"`（日志：`code signing information: SIP is off, requirement string is "always"`），ad-hoc 签名包直接通过校验并进入系统设置批准流程，**连 `systemextensionsctl developer on` 都不需要**。
- **CMIO 分类代理无 Team ID 校验**（本机 `com.apple.cmio.registerassistantservice` 反汇编）：不调用 `_csr_check` 或 `SecRequirement`，仅检查 `CMIOExtensionMachServiceName`（`com.x1e.camera.service`）与 `com.apple.security.application-groups`（`com.x1e.camera`）前缀匹配。
- **重启后恢复不重跑签名要求校验**（本机 `sysextd` `restoring state from extensions DB` 分析 + 实机验证）：重启时 `sysextd` 从 `/Library/SystemExtensions/db.plist` 恢复已处于 `activated_enabled` 的扩展，不再调用 `SecStaticCodeCheckValidity`。

### 2. 为什么首次打开 Photo Booth 时 `WindowServer` 崩溃并弹回登录界面

- 激活后首次打开 Photo Booth 时，内核驱动和 CMIO 扩展实际已正常采集 16 帧（`late 0`，`max gap 44 ms`）并干净停流。
- 导致退出登录的是 `WindowServer` `SIGABRT`（栈顶：`PKGSystemStatusIndicatorsRebuildIfNeeded` → `-[CASecureIndicatorLayer _copyRenderLayer:layerFlags:commitFlags:]` → `+[NSException raise:format:]`）：
  - 摄像头启用后，`WindowServer` 的 `SILServer` 尝试从 `/System/Cryptexes/ExclaveOS/System/ExclaveKit/System/Library/PrivateFrameworks/SILManagerAssets.framework/` 加载绿色相机隐私指示灯资源。
  - 本机 `/System/Volumes/Preboot/Cryptexes/` 下仅有 `App` 与 `OS -> /`，缺少 `ExclaveOS`；而苹果原版 `SILManagerAssets.framework`（含 `cam_mic_mac.plist`、`cam_mic_mac.bin` 及约束文件）本身就位于 `/System/Library/PrivateFrameworks/SILManagerAssets.framework`。
  - 找不到清单文件导致 `CASecureIndicatorLayer` 在 Swift 调用栈内抛出异常并中止 `WindowServer`。

---

## 二、实施步骤与改动清单

1. **部署 CMIO 宿主应用**
   - 将按上游 `b7eb8dd` 脚本构建的 ad-hoc 签名应用部署至 `/Applications/X1E Camera Extension.app`（外层 CDHash `62f986779ce37a9520daacf27c2868920059a0f2`，内层扩展 CDHash `4b8d1f498ec5a429e43788b8448ab1055f22a686`，均通过 `codesign --verify --strict`）。
   - 原 `/Applications/X1E Camera.app` 保持原样未改动。
2. **新增非默认维护启动项 `cam2051`（仅改 1 个 SIP 位）**
   - 因 `X1ENVMeBlock` 驱动对非 APFS 分区实施内核只读保护（`kIOReturnNotWritable`），在 Ubuntu Live 中定位独立 `UNIXNU` 分区，核对原 `EFI/UniXNU/y83top.toml`（SHA-256 `9b492c17…670511b`）并备份为同目录 `y83top.toml.bak-cam`。
   - 写入 [新菜单](../config/second-camera/y83top.toml)（SHA-256 `8563a4cd…46a7a78`）：**保留 `default = "fix48"` 与原 1–5 项完全不变**，仅在 `fix48` 后新增第 6 项 `cam2051`（与 `fix48` 仅差 `lp-sip0=2050` → `lp-sip0=2051`）。写入前后均通过 `fsck.fat -n` 及只读重挂 SHA-256 回读核验。
3. **一次性激活与批准**
   - 重启手动选择第 6 项 `cam2051` 进入 macOS，运行 `"/Applications/X1E Camera Extension.app/Contents/MacOS/X1ECameraInstaller"`，扩展直接进入 `[activated waiting for user]`。
   - 在 **系统设置 → 通用 → 登录项与扩展 → 相机扩展** 打开 **X1E Camera** 开关，`systemextensionsctl list` 变为 `[activated enabled]`，`system_profiler SPCameraDataType` 枚举出 `X1E FaceTime HD Camera`（`OV02C10 (Yoga Slim 7x)`）。
4. **修复 `WindowServer` 隐私指示灯资源路径**
   - 临时将 `/System/Volumes/Preboot` 挂载为可写，仅补建单一符号链接指向系统自带原版资源：
     ```sh
     sudo mount -t apfs -u -o rw /dev/disk2s3 /System/Volumes/Preboot
     sudo mkdir -p /System/Volumes/Preboot/Cryptexes/ExclaveOS/System/ExclaveKit/System/Library/PrivateFrameworks
     sudo ln -s /System/Library/PrivateFrameworks/SILManagerAssets.framework \
       /System/Volumes/Preboot/Cryptexes/ExclaveOS/System/ExclaveKit/System/Library/PrivateFrameworks/SILManagerAssets.framework
     ```
   - 未修改任何苹果系统二进制文件；下次重启后 `Preboot` 自动恢复只读挂载，符号链接持久保留。

---

## 三、实机验收结果与当前边界

| 检查项 | 结果 | 实测依据 |
| --- | --- | --- |
| 第 6 项（`lp-sip0=2051`）CMIO 扩展激活 | **已实测通过** | `systemextensionsctl list` 显示 `[activated enabled]`，无付费开发者账号、无证书、`Developer mode is off` |
| 第 6 项 Photo Booth 1080p 实拍与停流 | **已实测通过** | 修复 SIL 链接后 `WindowServer` 零崩溃；持续取流 293 帧（实测窗口 26.81 / 25.44 FPS，1920×1080），退出后 `undo left 0`，机主确认物理摄像头指示灯正常熄灭 |
| 重启回默认第 5 项（`lp-sip0=2050`）持久性 | **已实测通过** | `sysextd` 启动日志直接将 `com.x1e.camera.sysext.Extension` 恢复为 `activated_enabled`，`_cmiodalassistants` 下扩展进程自动运行，`system_profiler SPCameraDataType` 枚举出 `X1E FaceTime HD Camera`，`Preboot` 已自动恢复 `read-only, nobrowse` 且 SIL 链接可读 |
| 原有系统功能无回归（第 5 项） | **已实测通过** | 运行 [`tools/second-runtime.sh --entry-5`](../tools/second-runtime.sh) 返回 `0`：内核 UUID、`bootargs` SHA-256、7 KPI / 13 板级驱动、音频/环境光（`local.yoga83ed.audio-awdl` 退出 `0`、ALS 递增）、Wi-Fi/AWDL、2944×1840 @ 90 Hz / 200% Display P3、触控板手势、电池及 113 项固定文件零差异 |
| 默认第 5 项（`lp-sip0=2050`）下实拍与三方应用 | **待机主复测** | 重启回第 5 项后的 Photo Booth / FaceTime 实时取流，以及安装后的**微信**、**腾讯会议**选镜与熄灯尚待机主进一步实测 |

---

## 四、重启持久性与安全影响说明

- **持久性**：已实测验证，扩展状态保存在 `/Library/SystemExtensions/db.plist` 且符号链接保存在 APFS `Preboot` 卷，重启回原默认第 5 项（`lp-sip0=2050`）后自动恢复 `[activated enabled]` 并加载扩展进程，无需每次走第 6 项。
- **长期安全影响**：**零永久性 SIP/AMFI 降级**。日常默认第 5 项 `fix48` 的 `lp-sip0=2050`、`yoga83ed-audio-awdl` 启动参数白名单及 `csrutil status: enabled.` 与调整前 100% 一致。第 6 项 `cam2051` 仅为手动按 `6` 才会进入的维护项（以后重装/更新 ad-hoc CMIO 扩展时可用），如希望彻底清理也可随时还原 `y83top.toml.bak-cam`，不影响已激活的摄像头扩展。

---

## 五、校验与回退步骤

- 维护端离线校验菜单与记录：
  ```sh
  python3 -B tools/verify-second-camera.py
  ```
- macOS 桌面只读检查摄像头与原第 5 项回归：
  ```sh
  bash tools/second-camera-check.sh
  bash tools/second-runtime.sh --entry-5
  ```
- 完整回退步骤：
  1. 卸载 CMIO 扩展：运行 `"/Applications/X1E Camera Extension.app/Contents/MacOS/X1ECameraInstaller" deactivate`（或临时进入第 6 项执行 `sudo systemextensionsctl reset`），随后移除 `/Applications/X1E Camera Extension.app`。
  2. 移除 Preboot 符号链接：挂载 `/System/Volumes/Preboot` 可写后执行 `sudo rm -rf /System/Volumes/Preboot/Cryptexes/ExclaveOS`。
  3. 还原引导菜单（可选）：在 Ubuntu Live 挂载独立 `UNIXNU` 分区，将 `EFI/UniXNU/y83top.toml.bak-cam` 覆盖回 `EFI/UniXNU/y83top.toml` 并用 `fsck.fat -n` 与 SHA-256（`9b492c17…670511b`）复核。
