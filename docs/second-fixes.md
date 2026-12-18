# 第二台 83ED · 26C60 第 5 项维护记录

2026-12-18，上海时间。此记录只适用于第二台。接手时先确认本次内核 UUID，再判断哪些改动已生效。

| 机内菜单 | 内核路径 | 内核 UUID | 用途 |
| --- | --- | --- | --- |
| 第 5 项 `27.3 26C60 - system fixes` | `Payloads/kc-fix.macho` | `79F0BF9D-6D08-3E45-86DA-D793F60613A7` | 新默认，包含找回的六项修改及原关机补丁 |
| 第 1 项 `27.3 26C60 - full height` | `Payloads/kc-26.macho` | `FF39219F-706F-3794-9785-40F9EB3CB5E3` | 保留的原日常入口，更新前已确认可进入桌面 |

## 本次上机结果

更新前，第 1 项的 87 个加载成员与 113 个固定文件匹配。系统报告电池建议维修、最大容量空白、循环 2 次，缺平台名和 IORTC 资源。按启动会话过滤，SiriPreferenceExtension 有 1 份崩溃记录，axassetsd 有 4 份。

已备份本机引导分区，macOS 两次读取与 Ubuntu 原始镜像的 SHA-256 相同。离线 FAT32 镜像和 Ubuntu 内存副本均完成 13 → 18 → 13 演练。内置仅更换菜单、新增五份文件。写入后独立回读 18 项、双 FAT、引导扇区副本、分区尾部、分区表、固件顺序均通过，剩余约 734 MiB。首次向维护端传回的压缩副本不完整，补齐后压缩包与解压后的整分区摘要均逐项对上，随后才重启。未更换默认固件路径，仍由 macOS、Windows、外接设备依次启动。

**已拔掉两只外接盘，从内置默认第 5 项进入桌面。** 本轮从 Ubuntu 自动重启一次。原第 1 项的全部文件与本次更新前一致，未再重启去选它。下列记录来自本次启动，不能代替多次冷启动或长时间使用。

| 检查 | 结果 |
| --- | --- |
| 构建和磁盘 | 第 5 项内核 UUID 及启动参数正确，32 GiB、12 核、第二台 APFS 容量和位置均匹配。作者校验器核对 87 个已加载成员，其中 7 个 KPI、67 个 Apple 扩展、13 个板级驱动。113 份固定文件匹配。原版检查仍可单独执行 |
| Siri 与手势 | 根平台名为 `x1e80100`。打开 Siri 设置页后进程正常，机主确认页面、滚动、拖窗、单指轻点正常。复查未见同次启动的 SiriPreferenceExtension、sirittsd、axassetsd 崩溃。未开启语音服务 |
| 电池 | 一个 options 节点由 IODTNVRAM 管理。系统显示正常、最大容量 100%、循环 2 次。原始满充与设计容量均为 9067，限充值仍为 100/95。筛选到的 powerd 日志未见 NVRAM 写入失败，另有 1 次电池包健康校验失败，紧接着初始化认证。未改电池数据。下次冷启动再查健康历史能否延续 |
| 显示与 GPU | 2944×1840，逻辑 1472×920，2 倍缩放，90 Hz，P3，顶部安全区 0、菜单预留 30 点。系统默认设备为 Adreno，P3 的 80、552、554 三档纹理及视图通过，空命令缓冲完成。抽查时未见抢占、围栏超时或 GPU 重置，真实超时恢复仍待自然事件验证 |
| Wi-Fi 与 AWDL | 日志记录自动入网，默认路由 en0，直连 HTTPS 返回 200，证书验证通过。6 次类型 3 扫描含 1 次空缓存。awdl0 已挂接，MTU 1500，接口等待超时 0 次。私有地址设置仍报错 9 次，未做双向投送 |
| 音频和传感器 | 首次早期检查时一次性启动任务尚未退出，随后自行以 0 退出，没有手动重跑。扬声器、麦克风初始化、VPU、FastRPC 检查通过，光线报告持续增长。未录音或试听。新版检查脚本仅在任务仍运行时等待最多 60 秒，不启动服务 |

### 仍要继续查

1. **启动长等待。** 用同一轮启动的单调时钟计时。xART 在 25.24 秒完成挂载，下一条 launchd 启动任务在 85.55 秒出现，间隔 60.31 秒，Data 在 85.71 秒完成。Wi-Fi 首次自动尝试在 87.74 秒，驱动收到加入请求在 96.11 秒，连接在 96.50 秒，首次 IPv4 事件在 97.65 秒。此轮没有把那一分钟花在无线扫描上。等待的具体对象未定位。另见 iSCPreboot 缺失提示，尚不能据此归因，未改 iSC。
2. **联网前时间。** 已看到一个 IOResources IORTC 属性，IORTC 类实例为零。作者固定版本的[平台时钟补丁](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/patches/drivers/ArmDTPlatform-x1e-rtc-clock.patch)将初值定为 `1796200000` 秒，即上海时间 2026-12-02 16:26:40。此次第 25 秒的日志为 12 月 2 日 16:27:05，第 97 秒仍为 12 月 2 日，联网后恢复到 12 月 18 日。要继续查引导层能否提供可信时间，单独发布资源无法持久保存实时时钟。
3. **复查顺序。** 先在日常关机、冷启动时补齐是否自行复位、电池包校验与历史记录，再查私有地址申请与驱动实际使用的地址。不要公开网络名或地址。最后补齐双向隔空投送和长期稳定性。保留第 1 项，禁止拿第 3 项做已验证回退。

## 五份补丁怎样对应六项改动

第一台 12 月 17 日下午的内核摘要以 `f03e9413` 开头，最后补上关机修复的版本以 `1ea19596` 开头。两份内核和构建目录均已找回。先保留原构建现场，再在断网副本上工作。作为基线的 [作者板级版本 b7eb8dd](https://github.com/sqlsec/Snapdragon-Hackintosh/tree/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6) 和[上次交接 66b8470](https://github.com/dumike/yoga-83ed-macos-handoff/tree/66b8470dfeb82a367515e7a829ed28367b9f1582) 都要保留。下面五份是从第一台工程取回的差分，不能全部算成原作者的默认配置。

| 目标 | 差分和适用范围 | 验收边界 |
| --- | --- | --- |
| 电池信息、时钟服务 | [options 与 IORTC](../patches/26c60-fixes/platform/ArmDTPlatform-x1e-z-options-iortc.patch) 让 IODTNVRAM 接管 options，避免再生成通用节点。依照 [ArmDTPlatform 6efa85bb](https://github.com/UniXNU/ArmDTPlatform/commit/6efa85bb)，设备树没有 RTC 时发布 IORTC 资源 | 分开检查健康状态、原始容量、powerd 写入和下次冷启动。IOResources 上的属性与 IORTC 类实例分别计数，资源发布不能保证断电后走时 |
| Siri 和辅助功能 | [平台名补值](../patches/26c60-fixes/platform/ArmDTPlatform-x1e-zz-platform-name.patch) 仅在根属性缺失时写入带终止符的 `x1e80100`，保留已有值 | 看设备树与本次启动的崩溃记录，打开设置页即可，不必激活语音服务 |
| GPU | [抢占超时恢复](../patches/26c60-fixes/board/04-X1EAdrenoCp-recovery.patch) 在恢复已启用时处理切换超时，修正复位后的环状态与等待计数 | 宿主模拟、日常桌面和真实故障恢复分开记录，不在用户机器主动制造卡死 |
| Wi-Fi | [缓存扫描](../patches/26c60-fixes/board/03-X1EApple80211-cached-scan.patch) 让类型 3 在缓存为空时也立即返回 | 仍需核对真实自动入网时间。未修改私有地址，不承诺消除整段启动等待 |
| 隔空投送 | [AWDL 协商](../patches/26c60-fixes/board/05-WiFi-BA.patch) 调整构建脚本，在临时副本补齐 BA 协商差异，校验原始和生成内容 | en0 正常、awdl0 挂接与双向传输分别验证。双向验收需双方同意，用无隐私测试文件对照摘要 |

### 为什么原来的 44 项对比不够

对照第一台最终工程和[第二台原始记录](../evidence/second-sources.json)，只有 `ArmDTPlatform.cpp` 和 `X1EAdrenoCp.cpp` 显示差异。无线原有的 10 个路径全匹配，但没有覆盖 `X1EApple80211.cpp`、`build-ath12k-objs.py`、新增的桥接补丁及其原始输入。补上这四处后共 48 条。原始桥接文件应保持不变，实际编译副本需另验。五份补丁在隔离目录逆向撤回后，44 条历史摘要和两条额外的上游摘要全匹配，正向重放后逐字节对齐构建输入。原来给 en0 和 awdl0 做的两份适配只有补丁上下文行数不同，实际代码一致，不要叠加。

## 重新构建和检验

在 Linux 的全新工作副本按[构建手册](build-26c60.md)固定版本，保留本机配置、板级适配、作者 42 项修改、完整 32 GiB 配置、音频和环境光脚本，以及[关机与传感器两份修复](26c60-shutdown-fix.md)。先准备好 ath12k、XNU 及生成的 ArmDTPlatform。下列命令用于**还没应用这五份补丁**的副本。若从第一台最终工程复制，先执行末尾的 `--board` 检查，通过就跳过应用步骤。反复执行 prepare-tree 可能覆盖生成树，重做后务必复查。

```bash
set -eu
cd "$BOARD"
P="$HANDOFF/patches/26c60-fixes"
for f in "$P"/board/*.patch; do
  git apply --check --whitespace=nowarn "$f"
  git apply --whitespace=nowarn "$f"
done
# 生成目录可能在 Git 忽略范围内，显式以板级根目录为基准。
for f in "$P"/platform/*.patch; do
  git apply --check --directory=build/xnu-x1e/platform "$f"
  git apply --directory=build/xnu-x1e/platform "$f"
done
python3 -B "$HANDOFF/tools/verify-second-fixes.py" --board "$BOARD"
python3 -B "$P/tests/scan-check.py"
python3 -B "$P/tests/test-gpu.py"
tmp=$(mktemp -d)
g++ -std=c++17 "$P/tests/platform-test.cpp" -o "$tmp/platform"
"$tmp/platform"
python3 -B tools/stage5-wifi/test-awdl-ba.py
python3 -B tools/stage5-wifi/test-awdl-host.py
```

两份平台补丁按 `z-options-iortc`、`zz-platform-name` 顺序应用。无线 05 内嵌补丁的空白属于上下文，勿执行会重写空白的格式化。原始桥接文件的摘要以 `e62202ce` 开头，临时副本应为 `d06acdb9` 开头。不要再向原始文件手工套用内层补丁。宿主机的 AWDL 测试需可用的 ASan/UBSan 运行库。本次宿主 Clang 缺这两项，使用 GCC 执行两项宿主测试，目标仍为 LLVM 21。

再按[关机构建步骤](build-26c60.md#shutdown)做传感器与关机测试，清掉环境变量 `KC_ONLY`，在独立的新 26C60 输出目录全量构建。无线依赖来自私有构建快照，强制重新生成桥接对象，核对日志中的 `AWDL rebuilt src_nw_awdl_bridge.o` 和 128 个无线对象。此轮本地打包脚本仅在生成无线附件的步骤改为复用第二台已核验的附件。不要把另一台的 `machine.env`、设备树、磁盘写入范围或附件带入。新设备树与第二台原件只有随机种子不同，故这次保留原四个附件。若新设备树有别的差异，先查明原因。

```bash
# N 指向本次输出，保留配套的 trustcache。在本次启动后才可追加 --loaded。
python3 -B tools/stage1-kc/verify_26c60.py "$N" --apple-kc build/26C60/kc-26C60-vma2.bin
python3 -B "$HANDOFF/tools/verify-shutdown.py" --kc "$N"
python3 -B "$HANDOFF/tools/verify-second-fixes.py"
# 以下两项仅核对此次确切的产物。另一次构建需另立清单。
python3 -B "$HANDOFF/tools/verify-second-fixes.py" --kc "$N" --internal "$SECOND_COPY"
```

[本轮证据](../evidence/second-fixes.json)包括 107 个成员、440 个不重叠段、93 个原始 Apple 扩展 UUID、3 个信任模块。两版 KC 的成员 UUID 只有内核不同，因此仅凭已加载扩展的 UUID 不能证明修改已编入。主机侧通过 30 例缓存扫描、1,657 项 AWDL 宿主检查及独立协商测试、GPU 模拟和四组上游用例。传感器取得和释放快照各 15,501 次，注入 503 次失败，关机判断测试 16,384 种组合。上述计数均来自构建侧。

## 安装、回退与后续复测

- macOS 下先备份第二台专用的 1 GiB 引导分区，双份 GPT、两份 FAT、13 份原文件及独立读取摘要均须一致。不要把分区号当作跨机器通用常量。新旧内核已对照本机写入边界、日志区和 APFS 目标。
- 使用原有 Ubuntu Live U 盘和移动硬盘上的维护脚本即可。每次凭本次指纹验证 SSH，用本机 GPT 和原件清单复核目标。先在分区副本演练 13 → 18 → 13。只新增 `kc-fix.macho` 与对应的 `.adt`、`.zro`、`.gpuaddon`、`.trustcache`，全部核对后最后切换菜单。原第 1 项和其余旧入口完整保留。菜单更换前后都要独立核对文件、两份 FAT、分区尾部和固件顺序。不要改动 Windows EFI、APFS、iSC 或进行扩容。
- [新菜单](../config/second-fixes/y83top.toml)只在原第 4 项后新增第 5 项并调整默认值。参数与第 1 项完全一致，仍为 20 秒倒计时、90 秒关机保护及 `y83-panel=2`。若启动异常，进入本机 UniXNU 菜单，在倒计时结束前用方向键选第 1 项。第 3 项此前两次没有进入桌面。永久撤回应在核验备份后恢复[原菜单](../config/second-26c60/y83top.toml)，再从本机专用引导分区移除仅此测试新增的五份文件，确认 13 项原始摘要。
- macOS 桌面执行 `bash tools/second-runtime.sh --entry-5`，回退后用 `--entry-1`。两者独立检查内核构建 UUID、启动参数、13 个板级驱动、7 个 KPI、113 份固定文件、显示、手势、无线和服务。无参数时沿用旧的第 1 项。原 `tools/compare-second.py --internal` 检查旧清单，在第 5 项菜单上会发现菜单不同，不能据此覆盖原件。
- 后续按[逐项验收条件](second-kernel-next.md)记录自然关机、下一次冷启动、联网前的时间、电池持久化和双向隔空投送。保留 100/95 充电设置，NPU 暂停，不改存储驱动。私有地址、启动长停顿、睡眠和摄像头另行跟进。
