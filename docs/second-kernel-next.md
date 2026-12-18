# 接手第二台 83ED，找回 12 月 17 日下午的六项改动

> **2026-12-18 已找回差分。** 本文保留取证时的基线与六项验收要求。[第 5 项实录](second-fixes.md)列出已找回的源码、构建次序和当前进度。对第 5 项使用 `tools/verify-second-fixes.py` 和 `bash tools/second-runtime.sh --entry-5`。

**请先保住原维护电脑上的构建现场。** 先复制原工程、未提交改动、构建日志、生成源码以及当时的内核，再运行任何清理或重建命令。特别是 `build/xnu-x1e/`，单看 Git 提交可能会漏掉手工修改。把副本保存在自己能控制的私有位置。不要公开整树或把第一台 EFI 直接写到第二台。

[第二台实录](second-install.md) · [第一台下午改动的原始文字记录](26c60-shutdown.md) · [随后的关机修复](26c60-shutdown-fix.md) · [第二台 44 份构建源摘要](../evidence/second-sources.json) · [运行数据](../evidence/second-26c60.json)

## 先弄清手里是哪一版

两台都报 26C60，成员和版本号相同也可能编入不同代码。第一台下午只换了主 KC，晚些时候改的是菜单，最后才再次换主 KC 修关机。当前维护电脑找到的两份第一台内核都属于最早那版。截止第二台装机时，交接库能还原关机补丁，**六项下午改动只有效果记录，尚未取得完整差分，均未按源码验收**。

| 工具输出 | SHA-256 | 用途 |
| --- | --- | --- |
| first-internal | `550f484afef6c6a924ddb73ff33cebe65a14f7d28b9cd28b225bf7e58b5e9c3d` | 第一台迁入内置时。用作下午改动前的对照 |
| first-afternoon | `f03e9413a749cc681735eeae8c3c4cf9a75628fca03cc94113911d2453d336a5` | 优先找这一版的实际源码、工作区、生成文件、链接输入和日志 |
| first-shutdown | `1ea19596ea3c2a233d3643b3ab073db2efa56ccfde831ece4fd9c3c98ccd9c7f` | 第一台最新已记录关机修复。若只找到这棵树，分离已知的两份关机补丁后再比 |
| second-main | `e835ccf7d5470ef499561a7825c4a32174266cbeda243c20c3d4ac317415c536` | 第二台可进入桌面的第 1 项。构建 UUID 为 `FF39219F-706F-3794-9785-40F9EB3CB5E3` |
| second-legacy | `d41b01005df73d398838df87a6af8bf046a0b7bbcade0ac4f5f5d48a5cc4f213` | 第二台第 2 至 4 项共用。第 3 项两次未进可用桌面 |

### 在原维护电脑上先做只读比对

用 Python 3.11+。在这份交接仓库根目录运行，先把两个变量改成原维护电脑上的绝对路径。`FIRST_BOARD` 应能直接找到 `tools/stage1-kc/` 和当时的 `build/xnu-x1e/`。要核对几个 KC，就传几个 `--kc`。

```bash
HANDOFF="$PWD"
FIRST_BOARD='/path/to/first/board'
KC='/path/to/first/EFI/UniXNU/Payloads/kc-26.macho'
python3 -B tools/compare-second.py
git -C "$FIRST_BOARD" rev-parse HEAD
git -C "$FIRST_BOARD" status --short --untracked-files=normal
git -C "$FIRST_BOARD" diff --stat HEAD
python3 -B tools/compare-second.py --board "$FIRST_BOARD" --kc "$KC"
```

- 裸跑只核对仓库内的证据与预期，不连接机器。`--kc` 只识别文件摘要，全新构建得到 unknown 很正常。`--board` 读取实际文件，含 Git 忽略的生成源码，只把 CRLF 规范为 LF。第二台实测结果是平台 13/13、GPU 12/12、无线 10/10、关机 5/5、构建 4/4。
- 返回 2 时先看输出。DIFF 是内容不同，MISSING 是没有可对照文件，CHECK 是内置副本不匹配。这些都不自动等同于某项补丁丢失。44 个路径只覆盖优先排查范围。即使全部一致，也要查未跟踪文件、构建开关、链接对象、补丁应用日志和内核 UUID。
- 找到第一台前后两份实际目录时，在私有副本上用 `git diff --no-index -- "$OLD/file" "$NEW/file"` 逐文件看差分。保留作者、时间、旧摘要、新摘要、适用文件和回退方法。若只拿到二进制，先记录身份，原始实现仍待取证。不要根据名字重写六份猜测性补丁。
- 可从第二台的私有构建副本提取可分发的源码差异。保留自己的 `machine.env`、设备树、种子、Windows 盘边界、固件和用户设置。禁止复制另一台的身份或账户。本文列出的文件都是**查找入口**，实际修改位置等原始差分确认。

## 六项逐条验收

### 1. 缺少 platform-name 时补值

- **观测**　第二台第三轮设备树未见该属性。按启动会话归类，SiriPreferenceExtension 1 份、sirittsd 17 份、axassetsd 17 份。抽查堆栈共经 `NeuralTTSUtils::is_ane_available` 和 `CFStringCompare`。第一台下午可以滚动 Siri 设置页，未做语音交互。拔盘自动启动后，在早期检查时又有 sirittsd 5 份、axassetsd 4 份。单凭堆栈不能确定唯一根因，也不能推断必须开 NPU。
- **定位**　先查 `ArmDTPlatform.cpp`、`IOPlatformExpert.cpp`、`IODeviceTreeSupport.cpp` 及 `build_x1e_adt.py`。核对在何处补属性、何时保留已存在的值、字符串类型与长度。不能从第一台手填机器标识。
- **通过条件**　只读确认属性及类型符合原改动。比较两次同样时长的启动会话，打开、滚动、关闭 Siri 设置，不新增上述同栈异常，并记录空闲期间后台崩溃数。无需开启 Siri、录音或在系统里停用出错服务。

### 2. 重复 options 与电池健康

- **观测**　第二台这次只见一个 `options` 节点，不能证明代码已去重。powerd 报 NVRAM 写入 `0xe00002ca`，用户界面建议维修、最大容量空白。原始满充与设计容量各 9067，循环 2 次。第一台当时健康正常、界面 100%、循环 19 次。数值来自不同电池，不能用第一台的值填第二台。
- **定位**　核对建树和合并顺序，以及 `IONVRAM.cpp`、两套 NVRAM handler、`IONVRAMController.cpp`、`X1EAppleSmc.h`、`X1EBattery.h` 的路径。单列 powerd 写入失败和电量历史增长这两个结果，二者可能并存。
- **通过条件**　无重复节点，系统能持久化健康数据，检查本次写入日志和下次正常开机后的系统界面、原始容量、循环、供电状态。若仍报错，继续定位存储链路。保留 100/95 限充值，不清空 NVRAM，不伪造健康数值。

### 3. IORTC 及启动时间

- **观测**　第二台第一次登录所见为 12 月 2 日，联网校时后回到上海当地日期。再次自动启动后，PowerLog 最早一条样本仍显示 12 月 2 日 16 时 28 分，同次读取系统时间为 12 月 18 日 01 时 03 分。未观察到 IORTC 注册实例。已有上游 RTC 补丁，仍需找出下午实际增加的内容。
- **定位**　比对 `ArmDTPlatform-x1e-rtc-clock.patch`、生成的 `ArmDTPlatform.cpp`、`IORTC.cpp`、时钟初始化和平台服务注册，追踪早期时间来源。不要仅看校时后的桌面时间。
- **通过条件**　下次自然冷启动时记录联网前的时间、系统服务注册、网络成功和校时后的时间，与独立时钟比对。事件排序优先用同次启动的单调时间，不为此远程断开 Wi‑Fi。

### 4. GPU 超时恢复

- **观测**　当前为原生 Adreno v59、AIR 缓存及保留的照片 XR10 和天气纹理修复。P3 下 80/552/554 格式接受，空指令缓冲完成，照片与天气短时启动正常。第一台也没有做过人为卡死试验。
- **定位**　先查 `X1EAdrenoCp.cpp`、`X1EAdrenoGmu.cpp`、`X1EAdrenoService.cpp` 及相关头文件的超时判定、队列清理和恢复分支，区分内核与用户态 Metal 构建。不要覆盖已经匹配的签名插件。
- **通过条件**　源码或编译证据确认恢复代码被包含。复查 90 Hz、2×、安全区、P3、窗口拖动、照片编辑和天气特效。另记重置次数和长时冻屏。未触发超时就标记为恢复路径未实测，不在日用系统主动制造挂死。

### 5. Wi‑Fi 缓存扫描

- **观测**　两处控制器匹配修改已经保留，首次辅助联网中驱动约 3.86 秒挂接，87.13 秒首次自动尝试，138.89 秒收到加入请求，139.18 秒连接，142.43 秒出现 IPv4 事件。包含人工操作，不能当成自动连网耗时。第一台下午也曾约 100 秒才出现 IPv4。第二台拔盘自动开机后又测了一次，3.90 秒挂接，87.84 秒首次自动尝试，101.35 秒发出请求，101.69 秒连接，103.17 秒出现 IPv4。
- **定位**　查 `X1EWifi.cpp`、`X1EWifiProbe.cpp`、`WifiScan*.h`，核对缓存读取、过期与重新扫描路径，记录真实差异。保留已验证的 en0 和 AWDL 控制器适配。单独分析 xART 挂载后的等待及私有地址错误，不能把整段延迟归给扫描。
- **通过条件**　在同一已保存网络自然启动，按 `tools/wifi-timeline.sh` 分别记录挂接、自动加入、请求、关联、IPv4 和断开事件。核对默认路由和 HTTPS。分别报告是否需要人工干预及私有地址是否真正使用，公开记录不包含网络名称和地址。

### 6. AWDL 协商

- **观测**　当前任务已挂接，模式 4、MTU 1500，空闲 `awdl0` 为 inactive。第三轮等待接口超时计数为 0。第一台也没有核实双向传输。
- **定位**　查 `X1EWifiAwdl.cpp`、`X1EWifiAwdl.h`、`WifiAwdlCore.h`、`WifiAwdlIoucRing.h`，把协商逻辑与启动任务开启接口分开。检查本仓库的 AWDL 测试与实际运行事件。
- **通过条件**　普通网络持续可用、无新增接口超时。经两端用户同意，用临时无私密内容的小文件双向隔空投送，各自核对摘要。只看见对端或接口已挂接，只能记录发现或挂接成功。

## 取回差分以后怎样合并和验收

1. 对照 [b7eb8dd](https://github.com/sqlsec/Snapdragon-Hackintosh/tree/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6)、[24ee55f](https://github.com/dumike/yoga-83ed-macos-handoff/tree/24ee55fcfb556acbcc92f4b7bf893c0dd1723051) 以及第一台对应时点的工程。确认哪些是跟踪文件、生成树补丁、单纯的编译选项。把能重放的六项分开保存，记录每项依赖和依据。若上游已有同一实现，先验证，避免重复叠加。
2. 照[构建流程](build-26c60.md#shutdown)在第二台干净副本准备作者 42 项补丁和机器专用输入，保留本机两处无线适配、32 GiB、高地址窗口、全高设备树、照片与天气修复、音频任务和关机两份补丁。关机补丁分别作用于板级头文件和准备后的 XNU 树。重复执行 prepare-tree 后应复查，不用旧内核只打包驱动。
3. 以下是验证节点。变量来自构建指南，N 为新生成的主 KC，KIT 为带 90 秒配置的第二台工具包，LOADED 为该候选版本启动后用 `kmutil showloaded --list-only` 得到的私有文本。前两项模拟在源码打好补丁后执行，后两项在完整重建后执行。

```bash
set -eu
cd "$BOARD"
python3 -B "$KIT/shutdown/test_sensor.py"
python3 -B "$KIT/shutdown/test_sd.py"
unset KC_ONLY
# 按构建指南生成匹配的信任缓存、主 KC 和附件
python3 -B tools/stage1-kc/verify_26c60.py "$N" --apple-kc build/26C60/kc-26C60-vma2.bin
python3 -B "$HANDOFF/tools/verify-shutdown.py" --kit "$KIT" --require-90 --kc "$N"
# 仅在新版本启动后，使用该次启动自己的清单
python3 -B tools/stage1-kc/verify_26c60.py "$N" --loaded "$LOADED"
```

4. 先备份当前 13 个文件并在离线副本跑 `tools/compare-second.py --internal`。另作测试入口，保留已验证的第二台第 1 项和 Windows 原入口。不得改写 Windows ESP、重分区、重复扩容或直接覆盖唯一可用主项。临时入口按路径识别，避免记住可变的 Boot 编号。试机前与机主协调拔盘和重启。
5. 启动后先看实际 UUID、参数、APFS、87 个加载成员和 113 个固定文件。新 KC 必然要单独比对新清单，旧的 `second-runtime.sh` 会把不同的构建 UUID 标为差异。保留旧证据，不改旧摘要来掩盖差异。再按上面六项和[安装实录](second-install.md)复测。未通过时选回本机原有日常入口，保存当次日志。通过后再决定切换默认并单独记录关机和冷启动。
