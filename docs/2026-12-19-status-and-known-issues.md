# 双机 Yoga 83ED（`5057ceb`）当前状态与遗留问题总账

> **记录时间**：2026-12-19 18:35（北京时间）  
> **硬件与系统**：两台 Lenovo Yoga Slim 7x Gen 9（83ED，X1E-78-100，32 GiB，2944×1840 OLED 90 Hz），均运行 macOS 27.3（`26C60` / Darwin `27.3.0`）  
> **上游基线**：[`sqlsec/Snapdragon-Hackintosh @ 5057ceb`](https://github.com/sqlsec/Snapdragon-Hackintosh/commit/5057ceb07ad04c1c72740349e64fd7367c243d57)（相对 `b7eb8dd` 共 15 个提交、105 个文件变化）  
> **本文用途**：汇总截至 2026-12-19 两台电脑**已经解决/排雷确认的项**、**仍在等上游修复的 BUG**、**无害但容易误判的背景报错**以及**尚未实测的功能清单**，供后续排错、重编内核或交接其他 AI 直接查阅，避免重复排查。

---

## 一、两台电脑当前实测基线（2026-12-19 18:35）

| 检查项目 | 第一台（Yoga #1） | 第二台（Yoga #2） |
| --- | --- | --- |
| 当前主内核 UUID 前八位 | `BBC5C178`（默认第 1 项，10 秒） | `1586A8B6`（默认第 7 项，20 秒） |
| 113 项固定文件验收（`accept-5057ceb.sh --new`） | 113/113 通过，0 差异 | 113/113 通过（仅含开机 88s 那条已知 `locationd` 报告） |
| 内存 / 核心 / 磁盘 | 32 GiB（可用 29.75 GiB）/ 12 核 / 851 GiB APFS | 32 GiB（可用 29.75 GiB）/ 12 核 / 829 GiB APFS |
| Metal 插件主文件 SHA-256 前缀 | `6a408cf946b2`（含 PR #20，严格验签通过） | `6a408cf946b2`（同版，严格验签通过） |
| GPU 共享着色器缓存（`NativeAdrenoMetal.cache/air-v3`） | 1,627 文件 / 13 MB（已同步） | 1,556 文件 / 11 MB（已补齐） |
| 触控板硬件批次 | 一供 Cirque（`0x0488:0x1054`），多指正常 | 一供 Cirque（`0x0488:0x1054`），多指正常 |
| 电池健康 / 限充设定 | Normal / 100%（19 循环）/ `10095` | Normal / 100%（3 循环）/ `10095` |
| 系统摄像头（CMIO 扩展） | 内核驱动 `allowed=3`，宿主 App 已装，**扩展待激活** | 已激活 `[activated enabled]`（`X1E FaceTime HD Camera`） |
| NPU / CDSP 当前状态 | 关闭未初始化（`stage=0 glinkUp=0 poller=0`） | 关闭未初始化（`stage=0 glinkUp=0 poller=0`） |
| 不启 NPU 连续稳定运行（截至 18:35） | **3 小时 39 分**（含 93 分钟连续熄屏，54.9°C，0 重启） | **3 小时 59 分**（含 33 分钟连续熄屏，52.1°C，0 重启） |

---

## 二、已修复与已排雷的项（后续不要再重复排查）

### 1. 已随 `5057ceb` 合并并实机验收通过的历史 BUG
- **Caps Lock LED / 触控板 ABBA 死锁（[PR #17](https://github.com/sqlsec/Snapdragon-Hackintosh/pull/17)）**：已合入两台内核。
- **Metal 渲染错误图层 / 早回调 / 提交等待超时（[PR #20](https://github.com/sqlsec/Snapdragon-Hackintosh/pull/20)）**：升级前探针错误 `32/90/8`，升级后全部归 `0/0/0`，连续运行数小时 GPU IRQ 累计 6 万–20 万次零超时零重置（`tmo=0 fail=0`）。
- **Apple ID 反复弹窗 / `-43004`（[Issue #16](https://github.com/sqlsec/Snapdragon-Hackintosh/issues/16)）**：原厂 `com.apple.driver.FairPlayIOKit (72.19.0)` 两台均已加载并注册 active。
- **电池显示「建议维修」/ 最大容量空白 / `powerd` 报错 `0xe00002ca`**：两台均已恢复 `Normal / 100%`，`powerd` 零 `0xe00002ca`。
- **第二台 `SiriPreferenceExtension` / `sirittsd` / `axassetsd` 崩溃**：补齐 `platform-name` 后 12/19 零复发。
- **32 GiB 高位内存（#4）、照片 P3（#5）、天气深度纹理、无药丸全高屏、90 Hz 2× HiDPI、触控板轻点拖移、Wi-Fi/AWDL 双补丁、90 秒关机保护**：全部保留并复核通过。
- **上游 [Issue #23](https://github.com/sqlsec/Snapdragon-Hackintosh/issues/23)（二供 ELAN 触控板 `0x04f3:0x3303` 无多指手势）**：实测两台均是一供 Cirque（`0x0488:0x1054`），**不受影响**。

### 2. 2026-12-19 免重启已处理完毕的 4 项
1. **第二台联网后无法自动校时（停在 12 月 2 日）——已定位真正根因并修复**：
   - **并非内核 RTC/时钟驱动故障**。实机抓 `timed` 日志发现：第二台代理工具（Clash Verge）开启了 TUN + Fake-IP，而本地规则未放行 UDP 123 且未配置 `dns.fake-ip-filter`，导致 `time.apple.com` / `time.asia.apple.com` 被解析为 Fake-IP 后经代理超时（`result=6`、`NTP failed 4 times`）。
   - **修复方式**：在两台 Clash 本地规则顶部加入 `DST-PORT,123,DIRECT`、`time.apple.com`、`time.asia.apple.com`、`ntp.org`、`time.windows.com` 直连规则，并在 `Merge.yaml` 补齐 `dns.fake-ip-filter`（含 `time.*.com`、`time.*.*.com`、`+.time.apple.com`、`+.ntp.org`）。热重载后实测 `sntp` 直连真实 Apple IP 校时成功，代理访问正常。
2. **GPU 共享着色器缓存（`sync-shared-air-cache.sh`）**：按原作者脚本同步 `/Library/GPUBundles/NativeAdrenoMetal.cache/air-v3`（`root:wheel`，`0755/0644`），第一台更新至 1,627 项，第二台从缺失补齐至 1,556 项，使 WebKit/Safari 等沙盒进程直接命中共享缓存。
3. **第一台旧版 `/usr/local/libexec/x1e-npud` 残留**：已归档至 `/private/var/db/yoga-5057ceb/`（`0600`），两台统一只保留 `/usr/local/bin/x1e-npud`。
4. **第一台补齐摄像头宿主应用**：已将第二台同版 ad-hoc 签名的 `/Applications/X1E Camera.app` 与 `/Applications/X1E Camera Extension.app` 同步到第一台并通过严格验签（激活流程见第四节避坑说明）。

---

## 三、当前仍然存在的问题（按处理策略分层）

### A. 明确已命中的核心内核 BUG（等待原作者合入主线后，一次性重编内核）

| # | 问题 | 实机证据 / 触发条件 | 当前避坑措施 | 上游跟踪与下次修复条件 |
| --- | --- | --- | --- | --- |
| **1** | **NPU / CDSP 初始化后残留状态疑似引发异常重启** | 12/19 两台完成单次 FP16 实测并退出 `x1e-npud` 后，内核 CDSP 仍保持 `stage=11 / glinkUp=1 / poller=1 / rootPdStage=5`；随后两台分别在熄屏 1 分钟 / 15 分钟（测后 14 / 22 分钟）发生未正常卸载 APFS 的整机重启。重启后不碰 NPU，两台分别连续稳定运行近 4 小时、连续熄屏 93 / 33 分钟未再复发。 | **暂不启动 NPU，不注册开机自启**；若不启 NPU 仍再重启，见联想 Logo 时按 **F12 进 Ubuntu Live** 读取 iSC 尾部 512 KiB 环形日志，切勿先回 macOS 覆盖现场。 | [作者 `docs/zh-CN/npu.md#startup-retest`](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/5057ceb07ad04c1c72740349e64fd7367c243d57/docs/zh-CN/npu.md#startup-retest) 同样记录了未查明根因的意外复位，等上游彻底解决。 |
| **2** | **Hexagon NPU 量化精度异常（W8A8 / Q4）未在新版复验** | 12/17 复现 `HMX_GEMM_W8A8_VERIFY` 最大误差 `0.7996`（阈值 `0.05`）、`PACK_Q4_F16` 最大误差 `0.7700`，且测试程序返回 `0`（[复现记录](26c60-npu-repro.md)）。`5057ceb` 仅验过单个 FP16 64×64，未验 W8A8 / Q4 / 实况文本。 | 随第 1 项一并暂缓启用 NPU。 | 等 CDSP 复位修稳后再按完整精度用例复测。 |
| **3** | **上游 [Issue #24](https://github.com/sqlsec/Snapdragon-Hackintosh/issues/24)：`mockfs` 导致 `netbiosd` / SMB 100% CPU 死循环** | **实机已确认命中**：两台 `sysctl vfs.generic.maxtypenum` 均返回 **`1836016492`**（`0x6D6F636C` = `'mock' + 1`）。任何调用 `getvfsbyname()` 查询未注册文件系统的操作（如 SMB 挂载 `mount_smbfs`、访达局域网共享、`lsvfs`）都会循环 18 亿次 `sysctl` 导致 100% 满载卡死。 | 日常**避免使用系统 SMB 挂载或 `lsvfs`**，平时 `netbiosd` 处于 0% 空闲不触发。 | 等上游修复补丁 `0009`（桌面内核移除 `mockfs` 或将 `FT_MOCKFS` 改为小数字），下次重编内核合入。 |
| **4** | **上游 [Issue #22](https://github.com/sqlsec/Snapdragon-Hackintosh/issues/22)：6 个驱动的 SMMU 全局 TLB 失效寄存器偏移写错** | `5057ceb` 源码中 `X1ECdspSmmu.h`、`X1EAudioEngine.h`、`X1ECamera.cpp`、`X1EFastRpcStd.h`、`X1EUsbXhci.cpp` 等 6 处将 `TLBIALLNSNH (0x68)` 误写为 `TLBIVAH (0x78)`，修改 SMR/S2CR 后全局失效未生效，可能残留脏 TLB 转换。 | 减少实验性外设/CDSP 频繁切换。 | 等上游合入修复，与 #24 打包在同一次内核重建中部署。 |

---

### B. 已知功能限制与低影响后台报错（原作者亦未彻底解决，不要误判为严重故障）

| # | 现象 / 报错 | 原因与实际影响 | 当前策略 |
| --- | --- | --- | --- |
| **5** | **合盖睡眠与唤醒不可用**（[Issue #1](https://github.com/sqlsec/Snapdragon-Hackintosh/issues/1)）及 **HID 唤醒并发窗口**（[Issue #21](https://github.com/sqlsec/Snapdragon-Hackintosh/issues/21)） | 两台 `debug.x1e_sleep_enable=0`，合盖/空闲仅熄屏不进 S2Idle；因此 #21 的唤醒瞬间上报竞争也暂不会触发。 | 保持禁用睡眠，等上游攻克 S2Idle 与 #21。 |
| **6** | **Wi-Fi 开机连网慢（~98–104 秒）+ 私有地址 `err=-19` + `airportd err=-3900` + 历史偶发 `reason=34`** | 开机到关联入网仍需等待约 100 秒；私有 Wi-Fi 地址下发报 `err=-19`，路由器 Beacon 扩展字段报 `err=-3900`，但实际收发 `fails=0 dropped=0`，本轮 4 小时 0 断线。 | 如介意 `err=-19` 可在该 Wi-Fi 详情关闭「私有无线局域网地址」；开机慢等上游优化。 |
| **7** | **「系统设置 → 用户与群组」改登录密码报 `5103`** | 缺少真苹果 SEP，两台 `SecureToken` 均 `DISABLED`，内核持续报 `apfs_keybag_init err=2`、`AppleVPKeyStore sel:84 ret:e00002f0`（[完整记录](26c60-login-password.md)）。 | 底层无解，以后确需改密时临时加一次延迟 SecureToken 标记，改完立刻撤回。 |
| **8** | **App Store iOS / iPadOS 应用无法启动**（[Issue #19](https://github.com/sqlsec/Snapdragon-Hackintosh/issues/19)，FairPlay `-42004`）& **`akd BAA failed`** | 启动参数屏蔽了 `mobileactivationd` 且无真机硬件 BAA 证书。普通 Apple ID 走 Anisette 正常，macOS 应用正常，仅 iOS/iPadOS App 启动报错。 | 等上游突破，日志里的 `akd BAA failed` 属于预期噪声，可忽略。 |
| **9** | **外接显示器（USB-C DP）与 USB4 / 雷电** | 上游仍处于链路训练/画面输出调试阶段。 | 等上游成熟。 |
| **10** | **`MTLAssetUpgraderD` 偶发 SIGABRT 崩溃** | 实机调用栈：`+[_MTLBinaryArchive deserializeBinaryArchiveHeader:]` → `+[MTLLoader sliceIDForDevice:]` → `MTLReportFailure`。系统升级旧 Metal 二进制归档时不认识 `NativeAdrenoMetalV2` 设备标识，**不会导致桌面崩溃或重启**。 | 已知图形兼容残留，无需排查，等上游在 Metal 插件补齐 `sliceID`。 |
| **11** | **`locationd` 开机 ~88s 崩一次（`PAC_EXCEPTION 261`）+ 离线“查找”信标日志刷屏** | 关用户态 PAC（补丁 0026）后的固定开机一次异常，系统自动拉起恢复；`CLAvengerObservationReporterService / searchpartyd Code=2` 警告属于离线查找缓存不可用。 | 不影响正常定位；若嫌刷屏可在「定位服务 → 系统服务」关掉「查找我的 Mac」。 |
| **12** | **冷启动联网前时钟先回 12 月 2 日** | `IORTC` 仅发布资源属性，断电冷启动未从硬件 RTC 读回实时时间，需联网后由 `timed` 校回（Clash NTP 修复后两台联网即可自动校回）。 | 等上游完善硬件 RTC 读回。 |
| **13** | **其他架构取舍与历史偶发未明项** | 两台均禁用 `com.apple.watchdogd`（防开机误杀，由内核 90s 关机保护兜底）；`CAEnableDeepFramebuffer` 等三项压缩偏好设为 `0`（无完整 HDR / 10-bit 帧缓冲）；历史上另遇到过第一台 12/17 晚亮屏无故日志中断、12/17 外接 FAT32 盘卸载卡死、12/16 USB 有线网卡 DHCP `169.254`（均未复现于当前会话）。 | 留档备查，再复现时优先留存现场日志。 |

---

## 四、本机配置差异、避坑红线与待手动操作

1. **第一台激活系统摄像头（CMIO 扩展）的正确姿势（切勿直接点！）**
   - 两个宿主 App 已装好在 `/Applications/`，但**不要在默认 `lp-sip0=2050` 下直接激活**（`sysextd` 会报 `Code 8 / -67050`），也**不要漏掉 `SILManagerAssets.framework` 符号链接**（否则打开 Photo Booth/FaceTime 时 `WindowServer` 会崩溃退回登录页）。
   - 如决定在第一台启用系统摄像头，务必严格按 [第二台 CMIO 摄像头激活记录](second-camera-cmio.md) 执行：① 临时使用 `lp-sip0=2051` 启动一次完成激活与系统设置批准；② 给 `/System/Volumes/Preboot/Cryptexes/ExclaveOS/.../SILManagerAssets.framework` 补符号链接；③ 切回默认 `lp-sip0=2050`。
2. **两台引导分区与应急回退项红线**
   - **第一台**：独立 UniXNU 分区仅 **256 MiB**（余约 35.7 MiB），装不下两份 90 MB 内核；菜单第 1 项为直接覆盖的 `5057ceb`，**第 2 项仍是陈旧的 `b38`（Darwin 25.5.0）内核**，与当前系统盘插件不配套且未复测。精确回退必须使用维护电脑保存的整分区镜像备份。
   - **第二台**：菜单 **第 3 项（CPU 60 Hz）为故障入口**（两次卡在蓝块+鼠标无桌面），**严禁作为回退项使用**；真正已验收的回退入口是 **第 5 项**（更新前日用版）。
3. **两台系统盘 APFS 容器与卷 UUID 完全同源**
   - 两台均源自同一底包，日常各自独立开机无影响，但**严禁将其中一台的系统盘或完整镜像挂载到另一台 macOS 主机**，否则会发生 APFS UUID 冲突。
4. **个人安全与电源偏好备忘（未擅自改动）**
   - 两台目前均开启屏幕共享（VNC `:5900`）、Apple 远程桌面（`:3283`）、远程 Apple 事件（`:3031`）等监听，且各自装有额外远程入口；按需在「系统设置 → 通用 → 共享」精简。
   - 电池限充两台均保持 `100/95`（`debug.x1e_batt_limit = 10095`）；如长期插电使用，可按上游说明改为 `80/75`。
   - 灵动岛（`dynamic_island.py`）与照片可选 XR 前端（PR #10）按当前全高无药丸及既有 P3/天气修复偏好，刻意未启用。

---

## 五、升到 `5057ceb` 后尚未真机实测的功能待办

以下项目目前仅完成驱动/配置静态核对，后续自然使用时逐项观察打勾即可，**无需为此专门折腾重启**：

- [ ] 新内核下**正常关机**（确认不会卡在 Data 卸载触发 90s 看门狗重启）与**完全断电冷启动**
- [ ] 从 F12 启动菜单**切入 Windows 11** 并正常切回 macOS
- [ ] **扬声器真实外放**与**内置麦克风录音回放**
- [ ] **隔空投送（AirDrop）**与另一台 Mac/iPhone 真实双向传输文件
- [ ] **蓝牙**真实配对耳机、鼠标及重连稳定性
- [ ] **第二台（及激活后的第一台）摄像头**在 FaceTime / Photo Booth 实拍出帧与机身物理遮挡开关
- [ ] **照片**真实图库浏览/编辑/导出、**天气**动态动效、**4K 硬件编解码**长视频播放

---

## 六、30 秒只读快速复核命令（接手时先跑）

在任一台 Yoga 的 macOS 终端运行（纯只读，不修改系统）：

```sh
echo "=== 基线与运行时间 ==="
sw_vers -buildVersion; uname -r; sysctl -n kern.uuid; uptime
echo "=== 温度 / NPU / 睡眠 / 电池限充 ==="
sysctl debug.x1e_tsens debug.x1e_cdsp_pas debug.x1e_sleep_enable debug.x1e_batt_limit debug.x1e_smc
echo "=== 上游 Issue #24 (mockfs) / #16 (FairPlay) / #23 (触控板) ==="
sysctl vfs.generic.maxtypenum
kmutil showloaded --list-only | grep -F com.apple.driver.FairPlayIOKit
ioreg -r -c SnapI2CHIDPointer -d 1 | grep -E 'VendorID|ProductID|Product'
echo "=== GPU 共享缓存 / NTP / 相机扩展 ==="
find /Library/GPUBundles/NativeAdrenoMetal.cache/air-v3 -type f 2>/dev/null | wc -l
sntp -t 3 time.apple.com
systemextensionsctl list
```
