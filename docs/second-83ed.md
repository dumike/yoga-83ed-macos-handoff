# 第二台 83ED 安装手册 · 先选路线，再动磁盘

> **2026-12-18 更新**　第二台无需重装。内置默认已经改为第 5 项，原第 1 项作回退。先看[新版构建、验收与回退步骤](second-fixes.md)。下文及[安装实录](second-install.md)描述第 1 项基线。从头准备时请在保留原件的独立副本上补齐五份差异。第 2 项还未验证，第 3 项两次无法进入桌面。

> **新装时把关机修复编进主内核。** 第一台只延长到 90 秒后仍卡在 Data 卸载并自动复位，换内核后才取得[新的关机通过记录](26c60-shutdown-fix.md)。先用新目录生成九份文本，执行[主内核补丁检查](#shutdown)和[音频与环境光检查](#audio)。旧五文件工具包、旧外盘、版本号相同或菜单已有 90 秒参数，都不足以确认这两份补丁在运行。

[首页](../README.md) · [构建与装配命令](build-26c60.md) · [第一台最新验收](26c60-shutdown-fix.md) · [仍有的差距](upstream-gap.md) · [原作者安装指南](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/docs/zh-CN/install.md)

适用机型为 Lenovo Yoga Slim 7x Gen 9 / YOGA Air 14s 骁龙版 **83ED、X1E-78-100、32 GiB、2944 × 1840 OLED**。目标是内置 26C60、Darwin 和 KPI 27.3.0、32 GiB、高地址窗口、原生 Adreno、90 Hz、2×、Display P3、无胶囊且保留两种提示，另有可验证的回退。第二台在新建的 p7 使用[本机独立菜单](../config/second-26c60/y83top.toml)。原模板和最终默认入口不同。

## 一、两块盘都能复用

| 现有介质 | 给第二台的用途 | 需要保留的内容 |
| --- | --- | --- |
| 约 31 GB 的 Ubuntu ARM64 启动 U 盘 | 直接用 F12 进“试用 Ubuntu”，识别设备、备份、部署和恢复。先试能否进入桌面和联网 | 保持原有启动结构，不格式化，不当作项目盘。临时系统重启会丢失本地改动 |
| 512 GB SKHynix 移动硬盘的 NTFS 卷，之前 Windows 显示 E 盘“新加卷” | 建议新建 `Yoga2/`，按 `Input/`、`Backup/`、`Verified/` 分目录放 IPSW、第二台专用镜像、校验清单和备份 | 先查实际可用空间。稀疏镜像在复制后可能占满标称大小。macOS 未必能写 NTFS，大文件优先用 Windows 或 Linux 转运 |
| 同一移动硬盘上的 FAT32 卷，之前为 F 盘 `YOGA83ED`，约 100 GiB | 维护脚本、小文件、离线资料。需要中转第二台的引导目录时只放在 `Yoga2/Stage/` 下面 | 根目录 `EFI/`、`Y83-saved-26C60/` 和原脚本全部保留，属于第一台的历史或恢复资料。FAT32 单文件需小于 4 GiB，见 [Microsoft 文件系统对照](https://learn.microsoft.com/en-us/windows/win32/fileio/filesystem-functionality-comparison) |

**这次不用重新制作两块盘，也不要从移动硬盘的根 EFI 给第二台开机。** 分目录并不能隔离固件自动搜索的 `EFI/BOOT`。先只接 Ubuntu U 盘，进 Live 桌面后再接移动盘。Ubuntu 下看卷标、容量和型号，不能依赖 E/F 盘符或某个 `/dev/sdX`。E 和 F 是同一块实体盘，重要备份至少另存到维护电脑或另一块介质。

### 复用现有 SSH 脚本

1. 在 Ubuntu 文件管理器打开 `YOGA83ED`，右键空白处打开终端。先确认当前维护端是哪台电脑。
2. 原天选电脑可用 `bash ./tianxuan-ubuntu.sh`。脚本检查 Live 环境、83ED 机型，并限制维护端的源地址和公钥。另一台原维护电脑用其对应的 `Ubuntu-Live-SSH.sh`。两者互不覆盖。脚本在第一台试过，第二台仍需确认相同前提。
3. 若维护端换了网段、源地址或密钥，先准备新的独立脚本，更新授权公钥和允许的来源，保留旧文件。别把私钥放到盘上，也不要关闭主机指纹核对。新装 macOS 的远程登录要另行授权。
4. 每次 Live 启动都核对本次终端显示的 IP 和 ED25519 指纹。需要重看时运行下列命令。不要在 GitHub、日志或截图里发布设备地址、指纹或口令。

```sh
hostname -I
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```

## 二、先决定需要做到哪一步

| 第二台的起点 | 走哪条路线 |
| --- | --- |
| 已有这台机器自己的 26C60，能正常进桌面 | 先查 `uname -r`、`sysctl -n kern.uuid`、`kmutil showloaded --list-only`、本机主 KC 和[计数器](#shutdown)。已核实包含修复就跳过重编。只缺关机修复时保留已验证回退，按第五、六节更新自己的主包，别重装系统。若仅脚本退出 4，走[音频步骤](#audio) |
| 已有第二台自己实测成功的外接 26C60 方案 | 先核对本机身份、磁盘布局、配置和回退，再查[主内核标记](#shutdown)。已含两项修复、与运行版本匹配且关机实测通过才可沿用。旧包缺补丁时先重建主包再迁入，避免多一次 Ubuntu 维护 |
| 只有 Windows 或没有第二台自己的系统盘 | 从第三节完整做。先解决 Mac 制盘与持久构建目录，再安排改盘 |
| 只有第一台的备份、外接引导或现成系统 | 保留作参考。第一台使用过的系统包含账号、密钥和设备身份，不能拿来整盘克隆。找不到第二台自己可核对的系统输入就先停在备份阶段 |

**工具链条件。** 原作者[第 4.2 节](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/docs/zh-CN/install.md#42-系统盘在-apple-silicon-mac-上制作)在 Apple 芯片 Mac 上用 Tart 和 Apple 安装器创建系统盘。第一台接手时已经有系统盘。公开 GitHub Mac 构建处理的是开源组件，不能据此认为已有一份能直接装到第二台的系统镜像。没有 Mac 时，先核对自己是否已有第二台专用的合适镜像；若没有，安排支持该流程的 Apple 芯片 Mac。第一台 Yoga 本身未验证过能运行这个制盘流程。

## 三、动盘前一次备齐

1. 先在 Windows 备份个人数据、恢复凭据和可用的系统恢复介质。确认 BitLocker 状态及恢复密钥可用，涉及固件验证变化时按 [Microsoft 指引](https://learn.microsoft.com/en-us/troubleshoot/windows-client/windows-security/suspend-bitlocker-protection-non-microsoft-updates)处理保护暂停与恢复。不要清 TPM。保留 Windows Boot Manager。
2. 准备持久化 Linux 构建环境。原作者使用 ARM64 Linux，构建产物另需约 60 GB，另算 IPSW、镜像与备份。Live U 盘适合维护。源码和中间文件需能保留 Linux 权限、大小写与符号链接，推荐独立 ext4 工作区。先在构建机完成[工具链、模板和插件准备](build-26c60.md)，减少反复进 Ubuntu。
3. 在第二台 F12 进入原 Ubuntu U 盘，点“试用 Ubuntu”。接上移动盘，可按第一节开 SSH。以下为只读检查。核对内盘型号、容量、扇区、EFI 分区与外接盘挂载点。若产品、CPU、内存或屏幕不同，先按原作者 `tools/board-info.py` 评估移植。

```sh
cat /sys/class/dmi/id/product_name
uname -m
lscpu
lsblk -o NAME,MODEL,TRAN,SIZE,LOG-SEC,FSTYPE,LABEL,PARTLABEL,MOUNTPOINTS
sudo efibootmgr -v
```

4. 用实际内置盘的稳定设备路径设置 `DISK`，用**外接盘上第二台独享的全新目录**设置 `BACKUP`。先以 `findmnt -T "$BACKUP"` 核实目标，绝不能落到 Live 内存盘或待改内盘。以下命令只读内盘，在已存在的备份父目录下新建子目录。记录主副 GPT、固件列表、各个旧 EFI 分区及本机已有的 UniXNU 分区。整机资料另备，GPT 文件不能恢复分区里的数据。

```sh
(
  set -eu
  : "${DISK:?select the verified internal disk}"
  : "${BACKUP:?select the verified external backup directory}"
  test -b "$DISK"
  test -d "$BACKUP"
  test "$(sudo blockdev --getss "$DISK")" = 512
  mkdir "$BACKUP/before"
  cd "$BACKUP/before"
  sudo sgdisk --verify "$DISK"
  sudo sgdisk --backup=gpt.bin "$DISK"
  sudo sfdisk --dump "$DISK" > layout.txt
  sudo efibootmgr -v > boot-before.txt
  sha256sum gpt.bin layout.txt boot-before.txt > SHA256SUMS
  sha256sum -c SHA256SUMS
)
```

对每个要保存的已卸载引导分区，分别设 `ESP` 为已核定的源分区，`IMAGE` 为新的私有备份文件。确认源为分区，目标为外盘文件。若任何分区有 I/O 错误或读回不符，停止部署。

```sh
(
  set -eu
  : "${ESP:?source partition}" "${IMAGE:?new file on verified backup storage}"
  test "$(lsblk -dnro TYPE "$ESP")" = part
  test ! -e "$IMAGE"
  sudo dd if="$ESP" of="$IMAGE" bs=4M conv=excl,fsync status=progress
  sudo cmp -n "$(sudo blockdev --getsize64 "$ESP")" "$ESP" "$IMAGE"
  sudo sha256sum "$IMAGE"
)
```

作者 `tools/backup-boot.sh` 有已安装 Linux 的挂载假设，Live 环境不能直接把 `/boot` 当成内置引导。提前确认能从 U 盘恢复，再变更布局。

## 四、从零安装才做的系统盘步骤

1. **先制盘。** 在 Apple 芯片 Mac 使用本人获取的 `UniversalMac_27.3_26C60_Restore.ipsw`，按作者 4.2 节以全新 VM 名创建 Tart 虚拟机。示例使用 100 GB，按实际目标容量调整。作者本人经历过较旧版本升级到 26C60，直接新建 26C60 仍须验证。正常关停虚拟机再定制。

```sh
tart create yoga2-26c60 --from-ipsw UniversalMac_27.3_26C60_Restore.ipsw --disk-size 100
```

2. **定制第二台自己的 Data 卷。** 先检查 [xnulinux 制盘脚本](https://github.com/AFK-surf/xnulinux/blob/main/scripts/mk-macvm-disk.sh)的源文件、目标目录、默认账户、登录策略、停用服务和末尾传输动作。在本地副本里指定 `SRC=$HOME/.tart/vms/yoga2-26c60/disk.img`、全新的 `W` 工作目录、`GPU` 指向已验证的 CPU Metal bundle。用第二台专属管理员、密码登录，跳过会卡住的设置助理，不保留脚本示例凭据和自动登录。保留 cryptex、Preboot、`x1e-absentd`。处理完临时禁用项后再恢复真实音频、蓝牙与功耗支持。先保存输入，再检查生成的 `mac.img`、`mac.conf`。禁止向未确认的 hosted 虚拟机上传。
3. **留出连续空间。** 在 Windows 磁盘管理中只压缩适合缩小的卷，留未分配空间。原作者要求至少 100 GB，实际按镜像的分区字节再留余量。建议另留独立的 512 MiB 或更大的 FAT32 ESP 供 UniXNU，位于 Apple 分区对之外。第一台 256 MiB 的独立分区只余约 35 MiB，曾多次需要先归档才能更新。保留原 Windows、MSR、恢复和 EFI 分区。
4. **核对镜像。** 回到 Ubuntu 核对备份和磁盘布局，设 `IMG` 为第二台镜像，运行 `LOOP=$(sudo losetup --read-only --partscan --find --show "$IMG")` 和 `lsblk -b -o NAME,SIZE,TYPE,PARTLABEL "$LOOP"`。镜像 p1 应为 iSC，含 iSCPreboot、xART、Hardware；p2 是主 APFS，含 System、Data 与带 cryptex 的 Preboot。卷内容在 Mac 端核实。p3 Recovery 不写。镜像内部次序与目标分区次序不同。
5. **建分区并写入。** 严格按[作者第 3、4.2 节](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/docs/zh-CN/install.md)的 GPT 类型，在已核准的未分配区依次建立主 APFS、紧邻 iSC。iSC 至少 501 MiB，给 500 MiB 容器和末端 1 MiB 日志预留。只对新建的独立 UniXNU ESP 格式化 FAT32。**逐一确认源、目标分区、字节长度、未挂载状态后，才写镜像 p2 → 新 APFS，p1 → 新 iSC。** 不写整盘，不把 iSC 尾部预留区填满。若已有 APFS/iSC、多组同类型分区或扇区非 512 字节，停下重新评估。
6. **两次回读。** 对每一对源、目标，用 `sudo blockdev --getsize64` 确认长度，写入并同步后以 `sudo cmp -n "$(sudo blockdev --getsize64 "$SRC_PART")" "$SRC_PART" "$DST_PART"` 比较源分区的完整长度。两对全过后 `sudo losetup -d "$LOOP"`。不要把 Linux 下反复写 APFS 当作常规装插件办法。

## 五、逐机重建并保留回退

进入[构建与装配命令](build-26c60.md#kit)。第二台需要自己的 `machine.env`、System 与卷组 UUID、真实安全 LBA、信任缓存来源、内核集合、原始设备树及全高副本。用自己的固件目录，保留已验证的两处无线适配、图形修复和音频初始化条件。

- **已有本机系统**时先找回这台的身份和原配置，核对当前分区边界后使用。不要随意重抽序列号。现有回退、原固件项和正常工作的驱动全部保留。
- **从零安装**时准备 26C60 主包和针对第二台重建的 `legacy` 包。原始模板默认 CPU 60 Hz。`after-acceptance.toml` 是本机原第 1 项的初装验收模板。此后新增的[第 5 项菜单](../config/second-fixes/y83top.toml)只用于已经装好新版五份文件的后续阶段。不要拿首启模板覆盖已验证的菜单。使用现成的第二台专用外接包时，若已经实测过这些步骤，可直接做内容核验。
- 不直接复制第一台 `Y83TOP.efi` 目录、`kc-b38`、`kc-26`、设备树、ADSP 目录、分区镜像或 GPT。菜单文本可以参考，二进制来源、身份和磁盘边界必须能追溯。

<a id="shutdown"></a>
### 主内核关机补丁检查

1. **核对输入。** 使用[构建说明 A 节](build-26c60.md#kit)固定的板级、DroidVM 和 XNU 版本。确认作者的 `0020-x1e-reboot-trace-and-watchdog.patch` 已纳入，`x1e-gpu-slumber` 默认值为 0。用 `prepare-second.py --shutdown-90` 生成到全新目录。主项使用 90 秒关机保护，菜单仍保留 20 秒初次选择时间，两者与屏幕 90 Hz 分别设置。
2. **核对并编译。** [构建说明 D 节](build-26c60.md#shutdown)先准备好独立的 legacy 回退，再在主项构建树合入 `shutdown/sensor.patch` 和 `shutdown/shutdown.patch`，运行同目录两项测试，全量重编主项。重新运行 `prepare-tree.sh` 后要重新核对 XNU 补丁。只改音频脚本或把补丁拷到 EFI 都无法更新内核。
3. **核对候选文件。** 下面从维护电脑读取私有副本。`HANDOFF` 是交接仓库，`KIT` 是此次新生成的目录，`COPY` 是第二台含 `EFI/` 的目录。已装系统可对自有主 KC 单独运行第二条，不依赖旧模板的文件名。记录本机结果。

```bash
python3 -B "$HANDOFF/tools/verify-shutdown.py" --kit "$KIT" --require-90
python3 -B "$HANDOFF/tools/verify-shutdown.py" --kc "$COPY/EFI/UniXNU/Payloads/kc-26.macho"
```

4. **分开判定。** 第一条能发现漏带的补丁或测试、旧音频脚本、菜单混用或未配置 90 秒。第二条检查候选的 XNU 诊断标签和传感器计数器，得到内核 UUID 与 KC 摘要。另用作者校验器核对完整 KC 和加载项。若缺标记，先核对版本、是否复用了旧构建和上游是否已改实现。**不要用 `--internal` 验第二台**，它只匹配第一台的 34 个文件。
5. **核对只读配置。** 在第二台自己的传感器文件副本中检查非空和单份不超过 32 KiB。出现超限时保留原件，核对固件版本和代码限制，不能截短或删文件。62 个文件的转换和权限见[音频与传感器](#audio)。

## 六、一次维护尽量做完的部署

1. 把待部署的整棵 `EFI/UniXNU/` 放在私有工作目录。先在副本上检查菜单的默认项、驱动和每个路径。清点总字节、可用空间与旧包恢复能力，保存 SHA-256 清单。既有系统要先在整分区副本演练替换和恢复，确认原有可用回退不会丢失。
2. 仅挂载核对过的**第二台独立 ESP**，再次用 `findmnt` 确定不是 Windows ESP、Ubuntu U 盘或移动盘。只放核准的新文件，先放配套文件，最后切菜单。同步、卸载、只读重挂，用部署前清单逐项核对。对卸载的 FAT 分区可运行 `sudo fsck.fat -n "$ESP"`。若出现错误，停止引导试验。
   - 在只读回挂的 `EFI/` 上一层重复[主内核检查](#shutdown)。核对 SHA-256、UUID、菜单实际指向和回退清单。仅升级现有主项时，只有逐一核实设备树、全高副本、信任缓存和 GPU 附件不变才可只换 `kc-26.macho`。配套文件已变时按同次构建成套核验，保留可启动旧包。
3. 新装才需在固件里登记独立入口。使用 `efibootmgr --create-only`，参数为第二台实际内盘、独立 ESP 分区号、新的可辨识名称和 `\EFI\UniXNU\Y83TOP.efi`。读回 `sudo efibootmgr -v`，核准路径和原顺序后用 `--bootnext` 指定本次新编号。**不要套用第一台的 Boot 编号。** 若本机已经有正确入口，无需重建。自定义菜单别用上游面向 `unixnu.toml` 的自动部署脚本覆盖。
4. 关闭停在外盘目录的终端，推出移动盘两个卷并拔盘。Live 关机或重启时按提示移除 Ubuntu U 盘。本机用第 1 项 26C60。前两轮第 3 项分别遇到 watchdogd 退出和只更新光标区域的问题。先离线核对 launchd 覆盖项、WindowServer 两种压缩偏好、色深和电量轮询。注意停用 watchdogd 会减少一项用户态卡死监测。黑屏时回原入口或恢复环境，不盲改 Windows 引导。
5. **下方音频核对与第七节实测通过后**，再将 `after-acceptance.toml` 作为 `y83top.toml` 核验后替换，并把新入口置为日常首选，保留 Windows 和所有原回退。若固件和磁盘保护要求回 Ubuntu，把变更合并到同一次维护。最后拔掉所有外设自动开机，再核对版本。全新第二台需要独立验证，不能承诺一次重启。新系统部署完成后恢复原有 Windows 保护策略。

<a id="audio"></a>
### 第六节补充　音频、AWDL 和环境光

**先确认正在使用的入口。** 以下步骤在第二台的 macOS 内置主项上完成。CPU 60 Hz 仅用于恢复，脚本有意排除这组参数。早期系统或其他机型不要强行套用。若机器已经能启动、只是旧脚本退出 4，直接在 macOS 核对和更新脚本，无需重复制盘、改 EFI 或重启。

**1．在构建机验证。** 按[构建说明 A 节](build-26c60.md#kit)选择一个全新 `KIT` 目录。运行下列两条命令。第一条检查两份菜单是否都含 90 秒主项，核对脚本、补丁与测试。仅复查历史迁移模板时才省略 `--require-90`。第二条使用模拟输入，验证内屏、外屏、未知参数及 AWDL 分支。

```bash
python3 -B "$HANDOFF/tools/verify-shutdown.py" --kit "$KIT" --require-90
bash "$HANDOFF/tools/test-profiles.sh" "$KIT/yoga83ed-audio-awdl"
```

| 第二台菜单 | 有效参数摘要开头 | 预期 |
| --- | --- | --- |
| 第 1 项，迁移基线 | `f4260a6f` | 内屏可用 |
| 第 1 项，本次推荐的 90 秒超时 | `990c52ca` | 内屏可用。关机超时与 90 Hz 刷新率分开设置 |
| 第 2 项，legacy 90 Hz | `f5ebbdfe` | 音频脚本接受该参数，第二台的回退桌面尚未验证 |
| 第 3 项，CPU 60 Hz | `6a08fd5a` | 两次启动没有可用桌面。不要放宽脚本检查 |
| 第 4 项，外屏 DP | `3c32edf0` | 进入 DP 分支，另测实物外屏 |

**2．备齐本机输入。** 先完成[构建说明中的音频与显示服务](build-26c60.md)，核实 HAL、CoreAudio、`x1e-display-ready.sh` 和两份 ADSP 文件。用第二台专属副本运行 `python3 -B "$HANDOFF/tools/sensor-copy.py" "$SENSOR_SOURCE" "$SENSOR_OUTPUT"`，输入是 62 份原始传感器文件所在目录，输出必须是尚不存在的新目录。若原始版本不同或已转换，停下查差异。不要覆盖第一台资料、修改 Windows 原件或把未处理的目录直接投入使用。

将核验后的输出目录内容部署到第二台固件目录 `/private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors`。目录为 `root:wheel 0755`，62 个普通文件为 `root:wheel 0644`，不含额外的隐藏文件、软链接或硬链接。已有内容先备份、比对。脚本会检查清单和文件权限。缺失整个目录时任务可以正常退出，但环境光不会就绪。

**3．在第二台 macOS 核对实际参数。** 把新工具包和同一提交的交接仓库带到本机，重新设定 `KIT` 和 `HANDOFF` 为第二台上的实际目录。下列命令只读，不打印整行启动参数。脚本输出 `OK` 才继续。它核对实际系统、机型、脚本全文件摘要和当前生效的内核参数。不要按上表的前八位手工放行。

```bash
/bin/bash "$HANDOFF/tools/desktop83.sh" --check-audio-script "$KIT/yoga83ed-audio-awdl"
shasum -a 256 "$KIT/yoga83ed-audio-awdl" "$HANDOFF/macos/local.yoga83ed.audio-awdl.plist"
plutil -lint "$HANDOFF/macos/local.yoga83ed.audio-awdl.plist"
```

完整摘要见[实机文件表](26c60-audio.md)。如果已有安装，先用 `/bin/bash "$HANDOFF/tools/desktop83.sh"` 查现状并核对已装脚本、服务路径及退出码。已匹配且硬件就绪时直接验收。若实际参数未知，核对引导路径、机型和参数顺序，不能删检查或自动接受陌生摘要。

**4．按照实际状态部署。** 只在第二台确认具备管理员权限、备份原件并核对摘要后操作。既有任务运行中应等它结束。已有本机定制或未知版本先比对差异，勿直接覆盖。

| 文件 | 来源与目标 | 权限 |
| --- | --- | --- |
| 脚本 | `$KIT/yoga83ed-audio-awdl` → `/usr/local/libexec/yoga83ed-audio-awdl` | `root:wheel 0755` |
| 开机任务 | `$HANDOFF/macos/local.yoga83ed.audio-awdl.plist` → `/Library/LaunchDaemons/local.yoga83ed.audio-awdl.plist` | `root:wheel 0644` |

- 新装时先放脚本，再放任务配置。先在同目录临时文件上验摘要、权限及语法，再替换并回读。确认服务尚未注册后，用 `sudo launchctl bootstrap system /Library/LaunchDaemons/local.yoga83ed.audio-awdl.plist` 加载一次，`RunAtLoad` 会启动任务。
- 已装且原任务配置相同，若旧脚本为 `33131611…`、退出码 4 且新脚本预检通过，只替换并回读脚本。确认任务已停止、音频仍在阶段 1、传感器未启动、保护检查正常，再用 `sudo launchctl kickstart system/local.yoga83ed.audio-awdl` 运行一次。不要再次注册服务或强制打断已有任务。
- 先比对[实机验收与回退](26c60-audio.md#verify)，再决定是否切为默认。失败时保留退出码和阶段，只从第二台自己的备份恢复有变化的文件。若首次注册的任务需撤回，先核对路径和任务已结束再卸载，保留原本存在的任务。

## 七、验收表

在第二台通过第 1 项启动后，等启动任务完成，先不手动运行初始化。在交接仓库根目录做两次只读采样。若刚装好任务且曾手动运行，下一次自然开机再独立核对自动执行情况。

```sh
sysctl -n kern.uuid
/bin/bash tools/desktop83.sh
sleep 3
/bin/bash tools/desktop83.sh
```

| 检查 | 通过条件 |
| --- | --- |
| 独立启动 | 拔掉两块盘可启动；默认 26C60、Darwin 27.3.0、7 个同版 KPI，确认 13 个板级驱动（含可选相机的构建）。实际通过一条回退；保留 Windows 可启动路径 |
| 屏幕 | 2944 × 1840、200%、1472 × 920 点、90 Hz、P3；安全区 0、顶部预留约 30 点。无空闲胶囊，音量和亮度提示可见，全屏到顶、角落点击准确 |
| 输入与系统 | 时区 Asia/Shanghai，轻点和双轻点拖移正常，拖移锁定关；两个空间间三指切换。桌面登录需要第二台自己的密码 |
| 网络 | en0 正常关联、取得 IPv4 并能访问 HTTPS，AWDL 启动与挂接。记录开始联网的时间。新机私有地址、蓝牙和 AirDrop 另测 |
| 图形 | 原生 GPU 发布标记与加载正常，Safari、天气、照片测试图无新增崩溃 |
| 音频与环境光 | [读回任务和驱动](26c60-audio.md#verify)。退出码 0，音频阶段 70、错误 0，扬声器和麦克风均就绪。传感器 11/11、错误 0，硬件光照报告数增加。低音量听测、经许可录放音和自动亮度另记实测 |
| 关机修复实际加载 | `kern.uuid` 与第二台主 KC 记录匹配，`Argument set 26C60-shutdown-90`。检查 `fastrpc` 行有 `roCopy`、`roFree`、`roErr`，初始化后复制数应有增长或已有成功计数，`roErr=0`。差值是内存副本数，勿要求等于第一台的 2 |
| 苹果菜单关机 | 保存工作、开盖关机。分别记确认到熄灯的用时和熄灯后至少 60 秒的观察结果。没有长时间卡住或自行出现联想标志，才记本次通过。不能用 SSH 断开代替 |
| 默认项复查 | 下一次自然开机先核对[上次 APFS 卸载证据](26c60-shutdown.md#follow-up)和任务自启。查询空白记未知。逐次记录多轮关机，不把一次成功标成长期稳定 |
| 电池与恢复 | 健康和容量、当前限充、CPU 抽样、PowerLog 增长分别记录。单独保存第二台备份、构建版本、启动顺序和恢复步骤 |

**若再次自行开机**，看到联想标志马上按 F12 进入“试用 Ubuntu”，先不要让 macOS 覆盖本轮日志。按[复发处置](26c60-shutdown-fix.md#follow-up)只读保留阶段标签。未完成 Data 卸载时仍会保护复位。若新内核无法启动，选第二台已经实际验证的回退项，按第二台自己的私有清单和备份恢复。

本机当前仍存在的[未完成项](next.md)在第二台也要单独记结果。第二台的公开验收只放去标识的状态、源码版本和测试通过条件。
