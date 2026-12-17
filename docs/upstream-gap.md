# 第一台和原作者还差什么

> **下表记录迁移时的对照。** [下午更新](26c60-shutdown.md)补充了 Siri 设置页、平台名、电池显示及无线计时的实测。[音频和环境光脚本](26c60-audio.md)已验证开机自启。NPU 暂停。私有地址、约一分钟的启动等待与日常冻屏仍待查。

**关机更新。** 作者 0020 提供超时参数，第一台设为 90 秒后仍在第二轮卸载期间复位。[两份本地补丁](26c60-shutdown-fix.md)分别处理传感器文件引用、卸载诊断和最终关机保护。它们需在固定版上游之外单独合入。第一台修复后通过一次关机，尚无多次稳定性和后续 APFS 证据。

**核对日期 2026-12-17，Yoga Slim 7x 83ED，32 GiB。** 以 [sqlsec/Snapdragon-Hackintosh 的 b7eb8dd](https://github.com/sqlsec/Snapdragon-Hackintosh/tree/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6) 为界，交叉看了[支持表](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/README.md#硬件支持)、[安装说明](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/docs/zh-CN/install.md)、[分阶段实测](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/docs/zh-CN/benchmarks.md)、板级脚本、作者回复和第一台的实际启动记录。作者的成果分属多个构建，不能当成某一份镜像的完整验收。

**最值得先做的是电池健康显示和限充策略。** 上游已给出冷启动成功的样例，本机读数仍有差异。其后是无线隐私、联网等待、NPU 数值误差。其余较多是缺少相同条件的测试。下文用“本次”表示内置 26C60 启动，用“早前”标明来源不同的结果。

[内置迁移记录](26c60-internal.md) · [下一步及通过条件](next.md) · [逐项摘要](../evidence/26c60-internal.json) · [复核命令](26c60-internal.md#verify)

## 一、逐项核对构建与启动

| 比对对象 | 查到的结果 | 处理结论 |
| --- | --- | --- |
| 27.3 路线 | 上游仍保留 `legacy` 默认构建，另有[同版 KC 和对照组](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/tools/stage1-kernel/x1e-profile.sh)。第一台选择 `26C60`，Darwin 与 KPI 均为 27.3.0 | 迁移完成。别再退回旧混合内核，也别选 `26C60-control` |
| 补丁顺序 | [series](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/patches/xnu-x1e/series) 有 42 行，两个不同的 `0020`，跳过 `0034`，包含 `0035` 和 `0040–0042`。本次核对了清单摘要、文件存在性和原构建记录 | 按实际文件名和清单顺序。此前的 11 项、35 处静态抽样只能证明抽样范围。还没有从干净环境逐件重构并验证全部二进制 |
| 内存布局 | [作者 #4 的修复](https://github.com/sqlsec/Snapdragon-Hackintosh/issues/4#issuecomment-7772970172)已经进入上游 EFI。当前 32 GiB，系统可用 31,941,722,112 字节。SH0/SH1 读回 2/2 | 不再叠加旧 `y83-high.patch`、`0034`。早前 9 GiB 压测通过的是旧组合，27.3 尚待同测 |
| 内屏首项 | [上游菜单](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/config/unixnu.toml) 的 57 个参数逐字、顺序全匹配。末尾增加 `x1e-camera=3` 和 `y83-panel=2`。引导层消费最后一个参数，实机余 58 个，含换行的摘要与音频脚本一致 | 两项有意定制。相机级别只给出试验上限。全高屏由[选择器](../patches/yoga-panel-choice.patch)和每套 KC 自己的 `.zro` 实现 |
| 回退与外屏 | 全高第 2 项等于作者的 57 项加面板选择。两个旧回退菜单的原生项 57/57、DP 项 60/60。CPU 保留作者 16 项，额外加 `x1e-awdl-dp=4`、`x1e-fb-bgra=1`、`x1e-awdl=1`、`x1e-wifi-aj=0`、`x1e-wifi-irq=1` | 第一台这些入口仍指向旧 `kc-b38`。内置新 KC 的 DP、CPU 模式没有完成同等验收。菜单参数一致不能证明外接屏实测一致 |
| 无线 | [网卡头文件处理](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/tools/stage1-kc/build-kc-x1e.sh#L145-L153)已在上游。两份按角色和提供者匹配的 [en0](../patches/X1EWifi-83ED.patch) 和 [awdl0](../patches/X1EWifiAwdl-83ED.patch) 差异仍能应用 | 不再套旧 `ionet-source.patch`。保留两份已救回联网的本地差异。要删除差异须分别验证自动联网和 AWDL 挂接 |
| 图形 | 使用[本机合并构建](https://github.com/dumike/x1e-metal-build/actions/runs/49837267655)，保留作者 v59、AIR 及本机多级纹理与 XR10 修复。可执行文件摘要匹配。系统 WindowServer 及全局偏好仍为 `CAEnableDeepFramebuffer=0` | 广色域和深色帧缓冲是两项独立条件。[作者 #5](https://github.com/sqlsec/Snapdragon-Hackintosh/issues/5#issuecomment-7773182945)也区分显示输出与应用纹理。保留已能登录的配置，不能宣称完整 10 位、HDR 均通过 |
| 音频与输入 | 初始化脚本先加入[迁移主项摘要](../patches/b7eb8dd-audio-allowlist.patch)，再加入[90 秒主项摘要](../patches/26c60-shutdown-audio.patch)。`x1e-absentd`、两种 Metal 插件、原生发布标记、HAL 均在。四份 HiDPI 覆盖文件与生成结果一致 | 第二台用[新版生成脚本和实机预检](second-83ed.md#audio)，保留未知参数拒绝逻辑 |
| 面板与信任缓存 | 每个全高文件都从各自原始 ADT 复算过。空闲胶囊靠显示子类型归零与三项几何属性调整消除，保留系统提示。26C60 主包使用三个信任缓存模块 | 未采用作者私有的重签 MenuBarAgent，也不需要从第一台复制它。只删几何属性的旧测试仍有黑条 |

## 二、七份上游服务文件

把本机已安装文件的 SHA-256 与作者固定版本的 LF 文件逐个比较，七份都一致。完整摘要在 [installed_upstream_services_sha256](../evidence/26c60-internal.json)。这一项只覆盖脚本和服务配置，未将运行中的可执行文件一律视为与作者构建相同。

| 功能 | 与作者一致的文件 | 本机状态 |
| --- | --- | --- |
| 电池 SMC | `x1e-smc-boot.sh`、`com.x1e.smc-enable.plist` | 开机任务退出 0，`debug.x1e_smc=1` |
| 外屏与显示就绪 | `x1e-display-ready.sh`、`org.x1e.display-ready.plist`、`org.x1e.dp0.plist` | 显示就绪任务退出 0，DP 服务已运行 |
| 蓝牙 | `org.x1e.bluetool.plist` | 仓库版任务已运行 |
| 视频 | `com.x1e.vt-encoderd.plist` | 编码服务已运行 |

## 三、哪些还有实质差距

| 项目 | 作者结果 | 第一台证据和结论 |
| --- | --- | --- |
| 电池健康与充电 | 作者 5.55d 冷启动后能读最大容量，恢复 80% 停、75% 续 | 仍显示“建议维修”和空白容量，驱动有原始容量值，阈值 100/95。早前 `powerd` 返回 `0xe00002ca`。本次是重启，尚不能判定硬件故障或断言未装补丁。未代改阈值 |
| PowerLog 与时间 | 上游用延迟 SMC 和关闭轮询降低统计开销，24 小时曲线仍待验 | 服务已恢复，`SMCMonitorCadence=0`。本次 300 秒累计 CPU 0.52 秒，按单核计约 0.173%。09:26–09:51 记录 202 条电池采样，5 条 BatteryUI。早前校时跳变后短时没写入的问题本次好转。仍需验证跨日连续性。时区上海，开机早期错误日期另看 [RTC 补丁](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/patches/drivers/ArmDTPlatform-x1e-rtc-clock.patch) |
| Wi-Fi | 作者报告菜单选网、自动连接、WPA2 与 WPA3 可用。未找到承诺私有地址和特定启动时限的同条件证据 | 本次进桌面已联网，三次 en0 HTTPS 200。早前外接试验约 97 秒关联、99 秒有 IPv4。私有地址曾申请失败，这次接口地址的本地管理位为 0，单看这一位无法判断系统是否请求或 AP 是否接受。仍需三方对照 |
| NPU | 作者 5.57、5.59 的实况文本有部分混合推理实测，后续不同模型路径仍有误识别 | 本次加载 CdspNpu，CDSP 未在运行，`x1e-npud` 文件在。早前独立测试通信和压力调用无失败，W8A8 与 Q4 转 FP16 三次偏差重现。没有替换 Apple 服务。不能把 OCR 结果与独立张量误差直接等同。见[复现记录](26c60-npu-repro.md) |
| 相机 | 作者已有 OV02C10 和 CMIO 取流、开关控制实测，通话与画质待验 | 本机有相机驱动，本次允许级别 3、运行 0、流 0，系统扩展列表为空。完成路径还涉及开发签名与用户批准。依机主安排暂缓，不启动取景 |
| 图形正确性 | 作者以 M1 Max 作参照报告 21/21 | 早前同机前后版本输出 21/21 相同，与 Apple 虚拟 GPU 参照为 19/21，差异在 04 MSAA4 和 13 小图标合成。缺作者同源参考，不能据此判为落后两项。本次只复核插件、模式和运行参数 |

## 四、已配置但缺同等使用证据的项目

| 范围 | 已验证 | 仍缺的实验 |
| --- | --- | --- |
| CPU、内存、温控与 SSD | 12 核，调频 governor 3、memlat 已配置并运行、错误 0。内置 SSD 独立启动，迁移没有改写 Apple 卷与保护边界 | CPU/GPU 带宽、持续负载和温控降频；本版大内存校验与冷启动。不要通过写受保护分区测试写保护 |
| GPU、面板与应用 | 90 Hz、P3、2×、安全区 0、菜单栏预留 30 点。GPU swap/anim/boost/preempt 为 6/10/11/3，2 MiB 页和 LLCC 开启，slumber 关闭。早前机主确认音量亮度提示与全屏点击，外接试验中照片和天气各运行约 20 秒 | 逐场景帧率、OpenCL、复杂照片编辑、天气特效、HDR、自动亮度与原彩。90 Hz 是刷新率，帧率另测 |
| 触控与手势 | 本次轻点与拖移偏好打开，拖移锁定和三指拖移关闭，三指轻扫保留。早前机主确认轻点和双轻点拖动 | 建立两个空间验证三指切换。触摸屏四角、旋转与外屏触控映射另测 |
| 音频与传感器 | 音频阶段 70、错误 0、扬声器与麦克风就绪。62 份传感器配置、11/11 应答，光线事件增加 | 四扬声器、内置麦克风实录回放、亮度跟随和长期运行 |
| 蓝牙、AWDL 与隔空投送 | BlueTool 已运行。AWDL 启动并挂接，DP 模式 4、MTU 1500 | 耳机与鼠标配对、重连、与另一台 Mac 双向收发并校验文件；WPA3 和蓝牙共存 |
| USB 和外屏 | USB 存储接入、识别、推出已验。具备 DP 菜单与服务 | 作者三口 DP、CYS 2560 × 1600 的 60/120/144 Hz、十档外屏缩放及多点触控依赖相应显示器。当前尚无同条件结果 |
| 视频 | 编码服务运行 | H.264、HEVC 双向，VP9、AV1 解码，核对硬件路径和掉帧。能播放不能单独证明硬解 |

## 五、上游也没有完整结论的项目

- [合盖与 S2Idle](https://github.com/sqlsec/Snapdragon-Hackintosh/issues/1#issuecomment-7773192335) 有 `0038` 代码，默认未依此开启睡眠。按机主安排等待，外出前正常关机。
- USB4 隧道、iPhone 镜像、随航和接力缺可靠的上游完成记录。普通 USB 存储和 DP Alt Mode 成功不能覆盖这些项目。
- 早前两套源码都出现过 QRTR 测试第 118 行断言和 AWDL BA 测试桩接口不匹配，DP HiDPI 样本缺失。保留失败，分别固定输入后复现。不能从这些离线测试直接推导当前联网故障。
- 上游 5.57 有首次启动意外复位的记录，本机这一次从内置正常重启未复现。不同机器与外设组合产生的加载数不能作相等要求。
