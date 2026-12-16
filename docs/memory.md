# Yoga 83ED · 内存接管和引导验证

> 历史快照 · 保留早期做法和当时读数。当前引导、P3、缩放与验收请先看[12 月 16 日晚交接](2026-12-16.md)和[现役菜单](../config/panel34/)。

## 当前状态

**已将 32 GiB 入口设为永久默认。** 从 Ubuntu 试用环境二次复查了 22 个文件和新的 Boot0003 所指的路径。通过固件变量及 `efibootmgr` 两种读数核对 `BootOrder = 0003,0001,0002,0000`，未设置 `BootNext`。三个主要入口依次为已验证的 32 GiB macOS、Windows Boot Manager、原版 8 GiB macOS。原启动记录和 GPT 均未改动。新入口仍使用 `Yoga 83ED RAM trial` 名称，标题中的 trial 保留以便区分。恢复原来的入口可在开机时按 F12 选原 UniXNU。

**一次性试验已经通过。** 运行中的内核 UUID 与复核内核相同，`hw.memsize` 为 34,359,738,368 字节（32 GiB），`hw.memsize_usable` 为 32,210,157,568 字节（29.998 GiB）。内核日志记录 `5766656 pages adopted, 0 refused`。独立进程写入后逐块重新生成数据，比对了全部 9,663,676,416 字节（9 GiB），峰值检查时驻留 9,527,324 KiB，交换空间使用及换入换出均为零。系统有 12 个逻辑核，启动参数摘要与试验前一致，APFS 数据卷和 Wi‑Fi 可用。音频扬声器和麦克风的驱动自检、隔空投送接口模式、环境光及色温上报正常。未传送用户文件，也未测试全部物理内存单元。

**默认启动复验已通过（2026 年 12 月 16 日，UTC+8）。** 用户确认自动进入 macOS 并已登录。第二次读取固件传入的区间、加载地址、内核 UUID、启动参数摘要以及 12 个逻辑核，均符合预期。8 GiB 启动窗口起点仍为 `0xdffe04000`，窗口外的目标区间仍从 `0x880000000` 开始。日志再次显示 `5766656 pages adopted, 0 refused`，系统装机读数为 32 GiB，可用容量为 32,210,157,568 字节。再次写入并逐块核对 9,663,676,416 字节，驻留量采样为 9,527,376 KiB，交换用量、换入、换出均为零。这次没有进 Windows 验证，也没有把原来的 8 GiB 入口移除。

已在 [上游 #4 补充实测和改动](https://github.com/sqlsec/Snapdragon-Hackintosh/issues/4#issuecomment-7742640269)。[两轮核对数据](../evidence/Yoga-83ED-verification.json)和[重建方法](development.md)已归档。原始引导文件和备份只留在本地。

已在内置盘 UniXNU 分区独立放置 3 个测试文件。重挂载后校验全部 22 个文件，原 19 个与操作前逐一一致，写入前后的只读 FAT 检查均通过。另存并回读了 256 MiB 分区镜像、两份 GPT 及原始启动项，校验无误。GPT 和原始启动项均未变。第一次测试的一次性启动指向 Boot0003，原顺序为 Boot0002（原 UniXNU）、Boot0001（Windows）、Boot0000。

## 为什么原启动项只得到 8 GiB

实机有 32 GiB 物理内存。设备树为系统声明了起始地址 `0x880000000`、长度 30 GiB 的高地址内存。其余区域有平台保留或设备专用用途，不能把全部地址都交给通用内存分配器。实机原来的 `hw.memsize` 和 `hw.memsize_usable` 均为 8,589,934,592 字节。内核页大小为 4096 字节。

1. [作者的构建脚本](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/tools/stage1-kc/build-kc-x1e.sh#L852) 给启动窗口传入 8 GiB。[30 GiB 补丁](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/patches/efi/darwinboot-window-30gib.patch) 放宽了加载器上限。直接向内核传 30 GiB 的旧试验曾触发启动失败，已撤下。
2. 根据原启动时设备树中的 TrustCache、GpuAddon 实际地址，代入同版加载器的镜像布局函数，两者都反推出 `0x880004000`。8 GiB 窗口到 `0xa80004000` 结束。窗口外表的前 14 段低于设备树声明的 DRAM 起点。第 15 段起于 `0xa80010000`，长 `0x57fff0000`，共 5,767,152 页。末槽为空。
3. [0035 第 402 行](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/patches/xnu-x1e/0035-x1e-outside-dram-adoption-and-48p-tables.patch#L383-L425) 要求接管段位于声明的 DRAM 中，且结束地址不高于启动窗口起点。以上各段都被提前过滤，所以日志同时显示接管 0 页、拒绝 0 页。用实机表运行原函数复现了这一结果。
4. [作者的 Wi‑Fi 代码注释](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/3563c007c6de461a9c6899f8e0ffe091dbd8e971/tools/stage1-kc/native-wifi/X1EWifi.cpp#L220-L228) 描述了窗口在高处的布局。公开固定版本没有给出如何在本机重现该布局的开关。[向作者提出的问题](https://github.com/sqlsec/Snapdragon-Hackintosh/issues/4) 记录了可复现条件。

## 本次新增的试验

以下两处为本机专用改动，未经原作者背书。沿用原始内核、8 GiB 设备树、启动参数、信任缓存及 GPU 附件，保留 4 个系统入口和 2 个菜单动作。

- 测试版 DarwinBoot 仅当固件内存表覆盖完整的 30 GiB 常规可用区、窗口为 8 GiB 且内核对齐偏移为 16 KiB 时，尝试在 `0xdffe04000` 分配。若条件不符或固件拒绝分配，则回到原先选址代码。没有改写 XNU 的筛选、保留区扣除、页探测或计数机制。引导器在分配之后若发生其他故障，仍可能需要手动重启。
- 独立 UniXNU 的配置路径改为同一目录的 `y83ram.toml`。相同编译环境下与未改版逐字节比较，只有路径名的 6 个字节变化，代码段完全相同。这个菜单只改标题和驱动路径。使用独立文件名与一次性启动入口，验证完成后再调永久顺序，原入口仍可回退。

## 本地试验和实机对照

| 项目 | 结果 |
|---|---|
| 实机数据和原版函数 | 复现原窗口和 0 个符合条件的区间 |
| 试验代码与同版 0035 区间判断 | 模拟得到 `[0x880000000, 0xdffe00000)`，5,766,656 个候选页。其余 14 个低地址段不参与接管 |
| 模型容量上限 | 若候选页全部通过，8 GiB 加上 23,620,222,976 字节，合计 32,210,157,568 字节，约 29.998 GiB。对齐留下约 2 MiB。两次实机读数均与该上限相同 |
| C 代码边界检查 | 固件拒绝、少末页、相邻块、保留区、间隙、其他窗口和偏移、空表均符合预期 |
| ARM64 编译产物 | 从试验版 EFI 载入分配代码段，分别在两套 Unicorn 环境执行。每套 8 组都通过。固件分配调用由测试程序模拟，不覆盖完整引导和硬件运行 |
| 文件检查 | 对新增文件做 SHA‑256 校验。在临时目录验证只创建 3 个文件、原内容保留、重复写入被拒绝 |

## 编译记录

- sqlsec 主仓库固定提交 `3563c007c6de461a9c6899f8e0ffe091dbd8e971`
- UniXNU 固定提交 `60f73051caf28c05c8833412d10a07d5dab2943e`
- DarwinBoot 固定提交 `5243c68ec332a227fe3680cd5da6d5a0e127035c`
- mu_basecore 固定提交 `20fa8d2f08786804a45a048d82aa705b1717fa3b`
- 控制电脑的独立 Ubuntu 24.04 WSL 构建环境，Clang 18.1.3，AARCH64、RELEASE、CLANGPDB。先应用作者的两个 DarwinBoot 补丁并编译基准，再在暂存副本上应用本次差异。基准和试验版均通过编译。新编基准与机器原有 EFI 的散列不同，原机的完整工具链记录不详。

以下为内存测试当时的记录。菜单后续已更新，恢复前请看[现用版本和回退方式](wireless-display.md)。

| 独立文件 | SHA‑256 |
|---|---|
| `EFI/UniXNU/Y83RAM.efi` | `5726952405744711fe54caac9a3a9f385c14b20d6e26f522764642e4e29daa3d` |
| `EFI/UniXNU/Drivers/Y83RAM.efi` | `ad0e423e63be8728f55573e9ed901df52fac402341db66c670912095bd45181f` |
| `EFI/UniXNU/y83ram.toml` | `927898196754826a8edc1bb5a3da8b6e4c15fd06e561fd9c8f19dbb406f3a259` |

## 验收

比较实机的可用容量 `hw.memsize_usable`、内核启动日志和窗口外区间。可用量超过 28 GiB 时，作者的实现会单独把装机容量报告为 32 GiB。只有在系统有足够空闲内存时才进行超过原 8 GiB 的分块回读测试，同时检查交换空间和基本外设。不把“关于本机”显示的数字单独作为验收依据。
