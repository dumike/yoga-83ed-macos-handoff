# 无线、显示和启动任务复测

> 历史快照。当前配置见[交接首页](../README.md)。音频脚本已更新，参阅[实机记录](26c60-audio.md)和[第二台安装步骤](second-83ed.md#audio)。勿把下文的早期基线直接装到新菜单。

2026 年 12 月 16 日，Yoga Slim 7x 83ED，macOS 27.3（26C60）。本页更新 [2220e91 交接快照](https://github.com/dumike/yoga-83ed-macos-handoff/tree/2220e9192d61a00eafe9ef67eda0acefab8945b5)。[本轮脱敏数据](../evidence/wireless-display.json) 保留了两次修复之间的边界。

## 两个无线接口

[作者的驱动](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/tools/stage1-kc/native-display/X1EEthernet.cpp#L680-L695) 在注册前就设置了虚拟接口角色。原机先修主接口，未一起处理 awdl0。故障时模式 4 和 MTU 1500 都正确，AWDL 仍然没有启动或挂接。旧启动记录出现 21 次超时。这个问题按本机适配处理，先前的上游反馈已经撤回。

[主网卡补丁](../patches/X1EWifi-83ED.patch) 用 Infrastructure 选择主接口，[AWDL 补丁](../patches/X1EWifiAwdl-83ED.patch) 用 AirLink 选择对等接口。两处都保留对 X1EEthernet 的检查。作者补发的 [Ath12k overlay](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/tools/stage5-wifi/prepare-ath12k.sh) 仍是独立的构建输入。两个源码差异可在固定版本 3563c00 上做 `git apply --check`。本机使用的是对已有内核集合做过核验的局部改动，源码补丁表达等价的接口选择逻辑，未做完整同源重建。

| 加入已保存网络后的阶段 | 旧版 | AWDL 修复后的首次启动 |
|---|---|---|
| 开始认证 | 约 77.46 秒 | 0.05690 秒 |
| 链路可用 | 约 77.75 秒 | 0.30544 秒 |

时间按 24 MHz 单调计数器计算。首次验证在启动后约 97.55 秒才进入加入流程，表中数值不包含开机及登录。5 次 HTTPS 请求均成功，约 29 分钟复查未见相同超时或断开事件。长期掉线、私有地址返回码和真实隔空投送仍需分别验证。

## 两份菜单

| 入口 | 默认项 | 第二项 | 第三项 | 第四项 |
|---|---|---|---|---|
| [32 GiB](../config/y83ram.toml) | 新内屏 90 Hz | 新外屏 90 Hz | 旧 CPU 60 Hz | 旧内屏 90 Hz |
| [8 GiB 恢复](../config/unixnu.toml) | 旧内屏 90 Hz | 新外屏 90 Hz | 旧 CPU 60 Hz | 新内屏 90 Hz |

表中的新内核指 `kc-b38.macho`，文件名沿用早期显示测试，SHA-256 以 `c7ccc1a7` 开头。旧内核为 `kc-wifi.macho`，以 `4308e1d3` 开头。完整摘要见 [基线](../baseline.json)。本轮菜单更新前验证了 24 个文件的完整备份，在副本测试写入、中断和回退后，更新两个菜单并各存一份旧菜单。卸载后重新只读挂载复查，26 个文件全部匹配，22 个原文件不变，长期引导顺序未改。

## 缩放与初始化

[上游九档配置](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/tools/perf-suite/hidpi-override.sh#L21-L60) 用两个显示器产品标识，各有无扩展名与 .plist 两份。应用前实际桌面为 1472 × 920，面板 2944 × 1840、2 倍、90 Hz。原先在作者的九种 2 倍分辨率中仅枚举出两种。已按上游生成并核验四个文件。可用 `python3 tools/prepare-hidpi.py <板级仓库> <新目录>` 在本地重建。这个工具只在指定的新目录创建文件，不执行安装。

[启动任务](../macos/yoga83ed-audio-awdl) 接受作者内屏 57 项和外屏 60 项的原文摘要，排除其他启动参数。外屏需要时最多等 210 秒，由上游显示助手负责判定就绪，不在音频脚本里关闭保护。无线检查分别核对挂接、工作模式、MTU，失败时保留音频和传感器初始化，最后以非零状态报告。退出码 4 表示参数不符，11 表示保护检查失败，47 表示没有确认 AWDL 启动并挂接。

## 复验

在仓库根目录运行 `python3 tools/verify.py`。`bash tools/test-profiles.sh` 用模拟输入复查 7 项显示和保护场景、8 项无线场景。`/bin/bash tools/desktop83.sh` 供 Yoga 当前桌面只读检查，包含重复分辨率下的 2 倍模式。启动时间线用 `/bin/bash tools/wifi-timeline.sh` 查看。`tools/verify-kernel.py` 支持两份固定内核，并保留旧版 11 组补丁、35 个样本核验。菜单参数相同无法证明实际加载的内核相同。

**第二次实机验证通过。** 菜单更新后经一次性引导进入 32 GiB 内屏桌面，自动连接网络。加入到认证 0.04847 秒，加入到链路可用 0.29462 秒。三次 HTTPS 均成功，启动后约 326 秒时未见匹配的 AWDL 超时和断开事件。启动任务运行一次，退出码为 0，音频阶段 70，无周期错误，传感器 11 次请求均成功，光感报告计数增加。内屏 90 Hz，作者指定的 9 个 2 倍档位均可用。

### 桌面缩放选择器

[Yoga-HiDPI.js](../macos/Yoga-HiDPI.js) 是本机新增的选择器，调用 CoreGraphics 枚举作者的九档，筛选内屏、2 倍、90 Hz 和可用于桌面的模式，按尺寸重新匹配后[持久保存](https://developer.apple.com/documentation/coregraphics/cgconfigureoption/permanently)。不依赖模式编号。当前逻辑 1472 × 920、实际 2944 × 1840。直接选 2944 × 1840 的 1 倍模式会缩小界面。若主屏是外屏，选择器不会切换。

在已登录的 macOS 桌面运行以下命令可只读检查并在新的临时目录生成应用。生成后可双击使用，无需管理员权限。工具没有安装显示覆盖文件的权限或步骤。

```bash
osascript -l JavaScript macos/Yoga-HiDPI.js --check
dest=$(mktemp -d) && osacompile -l JavaScript -o "$dest/Yoga 显示缩放.app" macos/Yoga-HiDPI.js && open "$dest"
```

外屏参数和启动条件已在副本验证，未外接实物测试。需要补测隔空投送、外屏热插拔和音频、蓝牙配对、冷启动、完整色域与长期稳定性。iSC 在 macOS 只枚举到 xART。按 [Apple File System Reference](https://developer.apple.com/support/downloads/Apple-File-System-Reference.pdf) 的容器超级块结构，对 Ubuntu 只读取得的块零及检查点记录做校验。共找到五个校验通过的 NXSB，每个都只列出一个非零卷标识。与[作者制盘示例](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/docs/zh-CN/install.md#L119-L126)的三个卷有差异，未建立与故障的因果关系。未修改 iSC。
