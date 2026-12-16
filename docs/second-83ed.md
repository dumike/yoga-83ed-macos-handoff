# 第二台同型号 Yoga 的安装与验收

[首页](../README.md) · [第一台实测](2026-12-16.md) · [作者中文安装手册，锁定版](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/docs/zh-CN/install.md) · [版本和产物](../evidence/panel34.json)

目标为 Yoga Slim 7x Gen 9 / YOGA Air 14s 骁龙版 **83ED、X1E-78-100、32 GiB、2944 × 1840 OLED**。这份指南把第一台的实测经验补到原安装流程中。第二台尚未装机验证。先保留能启动的 Windows 和完整备份。这里没有系统镜像、可直接启动的 EFI、内核、设备身份或密钥。

**安排时间前先确认制盘条件。** 从零制盘按作者第 4.2 节需要 Apple 芯片 Mac。第一台接手时已有系统盘。后来用 GitHub 的 Mac 编译了开源组件，这只解决编译问题。若只有 Windows 和空白第二台，优先落实制作独立系统盘的条件，再动分区。

## 1　先确认哪些能沿用

| 可以拿走 | 第二台须独立取得或生成 |
| --- | --- |
| 固定提交、开源补丁、[三个菜单模板](../config/panel34/)、应用设置、测试程序 | 本机 GPT、磁盘保护范围、APFS 容器和各卷组标识、日志区、UEFI 条目及顺序 |
| 编译脚本和[维护者的组件构建仓库](https://github.com/dumike/x1e-metal-build/tree/6ba2b8dd7b73111f36e8e8a71bb332ba20d75bb8) | 本机 `machine.env`、序列号、MLB、ECID、MAC 前缀、设备树、内核集合、固件及匹配该系统版本的信任缓存 |
| 轻点拖移、Display P3、时区、缩放目标 | 新用户和密码、SSH 主机密钥、自己的客户端公钥、GitHub / Codex 登录、网络和代理配置 |

同型号也不要整盘克隆第一台。它的内核里有磁盘写入边界。直接换一份菜单无法改变这些边界。已安装第一台的 `0004`、分区号和容量都不应当作第二台命令参数。任何一条识别信息不符，先停在只读核对。

## 2　准备独立的工作目录

在 Linux 文件系统上使用干净目录，构建目录路径不含空格。下面的命令取源码并检查交接资料，不写启动盘。第一台是在已有安装上升级，完整从零流程仍须在第二台按阶段验证。

```sh
git clone https://github.com/dumike/yoga-83ed-macos-handoff.git handoff
git clone https://github.com/sqlsec/Snapdragon-Hackintosh.git board
git -C board checkout --detach 3563c007c6de461a9c6899f8e0ffe091dbd8e971
python3 handoff/tools/verify.py
python3 handoff/tools/verify-panel.py
git -C handoff rev-parse HEAD
git -C board rev-parse HEAD
```

- Python 3.11 以上。按作者第 1 节准备 Linux 工具链、固件和足够的构建空间。若使用试用 Ubuntu，注意它重启会丢临时文件，备份和工程应放在独立持久存储上。
- 在目标 Yoga 上用 `lsblk -o NAME,SIZE,MODEL,FSTYPE,PARTLABEL,MOUNTPOINTS`、`sudo efibootmgr -v` 和 `cat /sys/class/dmi/id/product_name` 做只读核对。输出留本地。备份个人数据、Windows 恢复资料、GPT、EFI 分区和启动变量。先用 F12 试过可用的恢复盘。
- 第一台的独立引导分区只有 256 MiB，最后只余约 8 MiB。第二台规划时给两套内核、附件及未来替换留余量，空间允许时建议独立 FAT32 引导区预留 512 MiB 或更多。这是本地容量建议。不要格式化现有 Windows EFI 分区。安装手册的引导部署脚本会找已挂载的 EFI 分区，执行前核对实际挂载点和写入目标。

## 3　按第 3–5 节制盘，顺序不能颠倒

1. 用作者方案保留 Windows，在可用空间规划主 APFS 分区及紧邻其后的 501 MiB iSC 分区。为日志留足尾部空间。写盘前用磁盘型号、容量、起止位置和恢复路径二次核对。分区和镜像写入有数据丢失风险，具体写入步骤以[作者原文](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/docs/zh-CN/install.md)和第二台现场布局为准。
2. Linux 端准备 [DroidVM](https://github.com/Droid-VM/macOS-DroidVM/tree/60437aa1d0b4ecc7d4ef1bf06062c028165b90c4) 工具链和 `out/kc/kc27.bin`。Apple 内核组件用 **27.2 / 26B123**，系统盘和信任缓存用 **27.3 / 26C60**。这是作者列明的版本组合。[维护者说明](https://github.com/sqlsec/Snapdragon-Hackintosh/issues/2#issuecomment-7703578606)
3. Mac 端用自己的 IPSW、Tart 和 Apple 安装器得到独立系统盘，再核对 [xnulinux 的制盘脚本](https://github.com/AFK-surf/xnulinux/blob/main/scripts/mk-macvm-disk.sh)。第一台走密码登录，预建可见的本地管理员，完成首次设置标记，保留 CPU Metal 插件。不要照搬默认密码或自动登录。记录本次生成的 `mac.conf`。检查系统、Data、Preboot、iSCPreboot、xART、Hardware 卷。第一台曾只看到 xART，不能把这一差异复制成标准做法。
4. 按作者第 4.2 节核验镜像中两个源分区及其各自的目标。不要把整个虚拟磁盘写到 NVMe。不要抹掉 iSC 的日志预留。第一台已经做过扩容，扩容参数不能长期放在菜单里。
5. 在第二台重新执行 `tools/gen-identity.py` 和 `tools/detect-disk-layout.py`。先只读检查后者输出，确认设备后才按原文保存。`X1E_ROOT_UUID` 取 System 卷标识，`X1E_BOOT_UUID` 取卷组标识，另有独立容器标识。核完 `config/machine.env` 的 10 项。这个文件留在第二台的私有构建目录。

## 4　先构建可回退版本，再加 0034

在 `board` 按第 6 节执行 `tools/fetch-refs.sh`，用固定版本构建原始 UniXNU 和 DarwinBoot。准备板级 XNU 与无线源码，使用 `prepare-tree.sh` 和 `prepare-ath12k.sh`。无线是 `61c3fac` 加板级 overlay，再按锁定版本生成依赖。新版 NativeMetal v59、Mesa 的累积补丁也按锁定版本使用，不把历史补丁再叠一遍。

第一台本地另有三份源码差异。以下命令在含 `board` 和 `handoff` 的父目录执行。只在干净固定版本上执行一次，先检查，再用同一次 `git apply` 写入构建目录。若检查失败，先比较源文件，已经应用的改动不要重复叠加。

```sh
H="$(cd handoff && pwd)"
(
  set -eu
  cd board
  test "$(git rev-parse HEAD)" = 3563c007c6de461a9c6899f8e0ffe091dbd8e971
  set -- "$H/patches/ionet-source.patch" "$H/patches/X1EWifi-83ED.patch" "$H/patches/X1EWifiAwdl-83ED.patch"
  git apply --check "$@"
  git apply "$@"
  git diff --check
)
```

- **A 版**用原 `series` 的 39 项，不加 0034。按第 6 节用完整构建工具生成 DEVELOPMENT 内核、设备树、无线固件附件和本机信任缓存。单独保存为 `kc-b38.macho` 及同前缀附件。这个名字表示回退角色，第二台的摘要应独立记录。
- **B 版**在独立干净的构建目录用相同输入再做一次。在 39 项准备完成后、第一次编译前，将 [0034](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/patches/xnu-x1e/0034-x1e-inner-shareable-normal-memory.patch)应用到 `build/xnu-x1e/xnu`。仅 `osfmk/arm64/proc_reg.h` 应变化。不要复用 A 的链接产物或跳过内核编译。保存为 `kc-m34.macho` 及同前缀附件。先证明 A 能进入桌面。
- 在各自的构建环境中，按原文设置 `X1E_MACOS_BUILD=custom`，运行 `tools/stage1-kc/build-kc-x1e.sh`，再用 `tools/build-trustcache.py --ipsw` 读取自己的 26C60 IPSW。缺少匹配信任缓存时先排查制盘和构建输入。每版都要有自己的 `.adt`、`.gpuaddon`、`.trustcache`。用作者的 `verify_stage1_kc.py` 中 `verify_kc` 和 `verify_trustcache` 核对各自文件。完整 stage1 测试另含临时 RAMDisk 假设。第一台升级时复用了本机已验证的附件，第二台需从自己的素材生成。`ionet-source.patch` 分开网卡源码与 IONetworkingFamily 头文件目录，解决编译时把目录当 C++ 文件的问题。
- 录入清单，比较两套内核的文件集。参考值为 110 个成员、52 个要求保留的成员全部在内、11 个 X1E 驱动。显示插件是用户态依赖，文件集通过后还要装插件。

## 5　补齐第一次进入系统所需的文件

先按[作者第 7–8 节](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/docs/zh-CN/install.md)做一次性启动，首次优先 CPU 60 Hz，保留 Windows 的恢复入口。核对早期引导器使用的默认内核文件名，勿提前改名导致原始菜单找不到内核。

| 检查点 | 第一台采用的组合与常见故障 |
| --- | --- |
| 登录 | 预备 `XnuCpuMetal.bundle` 和 [x1e-absentd](https://github.com/sqlsec/Snapdragon-Hackintosh/tree/3563c007c6de461a9c6899f8e0ffe091dbd8e971/tools/stage4-absentd)，后者位于 `/usr/local/libexec/x1e-absentd`。漏装时可能卡在头像下转圈。优先在 Mac 制盘时备好，避免反复从 Linux 写 APFS |
| 原生 GPU | [构建仓库的固定版本](https://github.com/dumike/x1e-metal-build/tree/6ba2b8dd7b73111f36e8e8a71bb332ba20d75bb8)含深度纹理和 XR10 修复。核对 `xr10.yml`、产物摘要、arm64e 和签名，再按上游安装流程处理 `/Library/GPUBundles/NativeAdrenoMetalV2.bundle`、发布文件与缓存。不要随后又用普通 v59 覆盖它。共享构建环境只处理公开源代码 |
| 图形故障 | 原生模式首次失败时检查 WindowServer 报告。第一台曾用 `CAEnableDeepFramebuffer=false` 解开登录循环，详见[早期记录](changes.md)。新插件的 P3 验收与开启所有深色帧缓冲功能分开核对 |
| Wi‑Fi 和蓝牙 | 检查内核提供的无线安装脚本内容后再按原文执行。服务运行仍要确认接口绑定和自动连接。使用仓库版 BlueTool，同一个服务只留一个注册者 |
| 显示、音频、视频 | 装 `x1e-display-ready.sh`、`x1e-dp0d` 和对应服务。按第 8 节放置本机板级固件、`X1EAudio.driver` 与 `x1e-vt-encoderd`。恢复音频服务，保留[本机初始化脚本](../macos/yoga83ed-audio-awdl)和[服务定义](../macos/local.yoga83ed.audio-awdl.plist)的机型及摘要检查。传感器准备参见[早期配置](updates.md) |
| 便携设置 | 设上海时区。启用轻点点按和[不使用拖移锁定](trackpad.md)，保留三指轻扫。第一台停用了异常占用一核的 PerfPowerServices，损失部分功耗统计。第二台先确认是否复现，保留温控和电池管理 |

只有登录、输入、无线和原生插件都核验过，才从 CPU 60 Hz 转到内屏原生 90 Hz。先备份已工作的版本，确认 Safari 能加载并滚动网页。

## 6　建立独立 32 GiB 入口与无胶囊菜单

1. 按[重建说明](development.md)构建 `Y83RAM.efi` 和 `Drivers/Y83RAM.efi`。`tools/build-efi.sh` 生成的菜单属于旧快照，只用作早期构建校验。**最终菜单都取自 [config/panel34](../config/panel34/)**。不要把两套同名 EFI 对调。先独立验证原始 8 GiB 和高地址 32 GiB 路径。
2. 为顶层菜单单独构建 UniXNU 应用。在原始 UniXNU 源码上用 [y83-menu.patch](../patches/y83-menu.patch) 的同一配置项，将 `PcdUniXNUConfigPath` 目标改成 `\EFI\UniXNU\y83top.toml`，按原脚本编译，命名 `Y83TOP.efi`。第一台用已验证加载器的独立副本调整了等长路径。新编译后要核对内嵌路径，不能只改文件名。
3. 在另一个独立的 DarwinBoot 构建目录，按原顺序应用板级两份 EFI 补丁、`y83-high.patch`，最后加 [yoga-panel-choice.patch](../patches/yoga-panel-choice.patch)，编译输出命名为 `Drivers/Y83LAB.efi`。驱动在送给 XNU 前移除尾部的 `y83-panel` 选择项，保持初始化脚本校验的参数不变。旧 `Drivers/Y83TOP.efi` 不参与新链路。
4. 用下面的离线工具在私有目录生成每台机器自己的显示变体。假定当前目录是 `handoff`，同级的 `private` 下已经有第二台的两份原始 ADT。省略 `--dest` 只检查，不写文件。输出目录必须尚不存在，避免覆盖已有文件。

```sh
python3 tools/prepare-panel.py ../private/kc-b38.macho.adt --dest ../private/panel-b38
python3 tools/prepare-panel.py ../private/kc-m34.macho.adt --dest ../private/panel-m34
```

工具检查机型和形状属性，只修改 `/product`。第一台原始 ADT 20,332 字节，`.top` 和 `.zro` 各 20,196 字节。不同模板会拒绝转换。原始 ADT 要保留。输出文件同样含有私有身份，不能上传。

### 最终文件摆放

以下均相对第二台**独立引导分区**的 `EFI/UniXNU/`。只在离线副本中组装，文件哈希、驱动路径、菜单引用、空间和恢复方案都验证通过后再部署。不要拿本表覆盖其他 ESP 内容。

| 固件启动的应用 | 读取菜单 | 菜单指定的驱动 |
| --- | --- | --- |
| `Y83TOP.efi` | `y83top.toml` | `Drivers/Y83LAB.efi` |
| `Y83RAM.efi` | `y83ram.toml` | `Drivers/Y83RAM.efi` |
| `UniXNU.efi` | `unixnu.toml` | `Drivers/DarwinBoot.efi` |

```text
Payloads/
  kc-b38.macho
  kc-b38.macho.adt
  kc-b38.macho.gpuaddon
  kc-b38.macho.trustcache
  kc-b38.macho.top
  kc-b38.macho.zro
  kc-m34.macho
  kc-m34.macho.adt
  kc-m34.macho.gpuaddon
  kc-m34.macho.trustcache
  kc-m34.macho.zro
```

第一台回读的 36 份文件包含历史备份，第二台不需要凑到 36 份。用 `python3 tools/verify-panel.py /path/to/private/stage` 检查上表的相对路径、模板和显示变体。`stage` 是包含 `EFI` 子目录的离线副本。该检查不能代替内核、签名、固件和实机验证。

### 缩放工具放到应用程序，不放桌面

在第二台的 macOS 已登录桌面上，从交接仓库根目录操作。先执行 `--check` 枚举该机实际可选比例。编译目标只在当前用户的应用程序目录，若已有同名应用则保留原件。

```sh
(
  set -eu
  /usr/bin/osascript -l JavaScript macos/YogaDisplay-v3.1.js --check
  app="$HOME/Applications/Yoga 显示缩放.app"
  mkdir -p "$HOME/Applications"
  if [ ! -e "$app" ] && [ ! -L "$app" ]; then
    /usr/bin/osacompile -l JavaScript -o "$app" macos/YogaDisplay-v3.1.js
  fi
)
```

若列表没有某档比例，先看显示器支持的模式，勿假定任意比例都能保持像素一一对应。若使用外接屏，先选对目标显示器。

## 7　验收，最后才设默认

1. 先用单次引导测试无胶囊菜单，手动选第 2 项。确认 32 GiB、无空闲胶囊、全屏到顶、指针无偏移、音量和亮度两个提示可见。再单次测试第 1 项，复查 TCR 为 3 / 3。仅在两项都通过后才让第二台自己的无胶囊入口成为首选，保留独立回退和 Windows。不要跨机复制固件变量。
2. 用 `python3 tools/prepare-hidpi.py /path/to/board /path/to/new-output` 生成四份显示覆盖文件，按[显示说明](wireless-display.md)核对。备份后将这四份文件放进第二台的 `/Library/Displays/Contents/Resources/Overrides/DisplayVendorID-610/`，保留生成的文件名。确认系统重新枚举后再选缩放。用[新缩放选择器](../macos/YogaDisplay-v3.1.js)设 **2944 × 1840、200%、90 Hz**，预览确认后保存。逻辑桌面应为 1472 × 920。色彩设 Display P3，复查照片空白视图、天气和 Safari。
3. 保持 Wi‑Fi 自动连接，检查 AWDL、音频阶段、传感器及蓝牙。一个开关变亮不能替代实际网络、配对和声音测试。外屏另从 32 GiB 回退菜单选 USB-C 项。当前默认项只针对内屏。
4. 拔掉安装介质，再验证一次无 BootNext 的冷启动。按[验收单](next.md)记录第二台独立结果。若 0034 不稳，回第 2 项。若整个高地址加载器失败，从 F12 选择原版 UniXNU 或 Windows。不要把第一台的整分区备份恢复到第二台。
