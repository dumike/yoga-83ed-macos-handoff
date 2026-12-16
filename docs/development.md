# 在另一台电脑继续开发

> 历史快照 · 保留早期做法和当时读数。当前引导、P3、缩放与验收请先看[12 月 16 日晚交接](2026-12-16.md)和[现役菜单](../config/panel34/)。

[首页](../README.md) · [本轮改动](updates.md) · [内存实测](memory.md)

## 先核对版本

从仓库根目录运行 `python3 tools/verify.py`，用 Python 3.11 或更新版本检查菜单、开机任务与证据文件。该命令不会连接设备、加载驱动或生成 EFI。对照旧版本可执行 `git diff f8128af HEAD -- baseline.json docs`。修改前先保留已通过校验的提交。

这次部署的两个 EFI、内核集合、TrustCache、设备树、固件、GPU 附件和磁盘备份没有上传。引导构建脚本只重建表内三份文件，内核、配套文件和其他引导内容需使用自己的副本。

## 从源码重建

在 Linux 或 WSL 的 Linux 文件系统中运行。复核环境为 Ubuntu 24.04、Clang 18.1.3、AARCH64 RELEASE CLANGPDB。需要 Git、Bash、Python 3、Make、C/C++ 构建工具、Clang、LLD、LLVM、GNU patch、NASM、iasl 和 uuid 开发头文件。脚本只向指定的新目录构建，不挂载分区或设置启动项。使用无空格的绝对路径，并预留足够空间。

```sh
build_dir="$(mktemp -d)/build"
bash tools/build-efi.sh "$build_dir"
python3 tools/verify.py "$build_dir/out"
```

[构建脚本](../tools/build-efi.sh)默认按下表取固定源码，初始化 mu_basecore 的三个指定子模块。也支持设置绝对路径 `Y83_SDK`，使用已经核对的离线源码目录。离线目录需包含 `patches/efi`、`refs/UniXNU_UniXNU/package`、`refs/UniXNU_DarwinBoot` 和含子模块的 `build/edk2-env/mu_basecore`。本轮重建测试使用离线模式。

| 基础项目 | 固定版本 |
| --- | --- |
| [sqlsec/Snapdragon-Hackintosh](https://github.com/sqlsec/Snapdragon-Hackintosh/tree/3563c007c6de461a9c6899f8e0ffe091dbd8e971) | `3563c007c6de461a9c6899f8e0ffe091dbd8e971` |
| [UniXNU/UniXNU](https://github.com/UniXNU/UniXNU/tree/60f73051caf28c05c8833412d10a07d5dab2943e) | `60f73051caf28c05c8833412d10a07d5dab2943e` |
| [UniXNU/DarwinBoot](https://github.com/UniXNU/DarwinBoot/tree/5243c68ec332a227fe3680cd5da6d5a0e127035c) | `5243c68ec332a227fe3680cd5da6d5a0e127035c` |
| [microsoft/mu_basecore](https://github.com/microsoft/mu_basecore/tree/20fa8d2f08786804a45a048d82aa705b1717fa3b) | `20fa8d2f08786804a45a048d82aa705b1717fa3b` |

先应用板级仓库的两个 DarwinBoot 补丁，核对原始 C 文件摘要，再应用本仓库的 [高地址窗口](../patches/y83-high.patch)和[菜单路径](../patches/y83-menu.patch)差异。需要调整算法时，可先在全新构建目录查阅 `DarwinBoot/DarwinBootPkg/Driver/DarwinBoot.c` 的 `AllocateWindow`，把修改整理到版本库的补丁后再用另一个目录重建。

`SafeString.c` 会把编译时绝对路径带入 EFI。交接脚本使用 Clang 的路径映射和 Linux 分隔符保持原有路径字符串。用固定离线源码在新目录编译，两个程序和配置文件均与装机版本逐字节一致。不同编译器或修改后的输出可能改变摘要，需独立验证。

| 输出目录下的位置 | 功能 |
| --- | --- |
| `EFI/UniXNU/Y83RAM.efi` | UniXNU 应用，读取独立菜单 |
| `EFI/UniXNU/Drivers/Y83RAM.efi` | DarwinBoot 驱动，尝试高地址分配 |
| `EFI/UniXNU/y83ram.toml` | 实机菜单，默认启动内屏原生 GPU |

两个同名的 EFI 不能调换。32 GiB 主菜单与 8 GiB 回退菜单的驱动路径不同。详见[内核与入口对照](wireless-display.md)。改动默认启动参数会改变参数摘要，开机任务有对应的机型、构建号及启动参数检查。

## 可选回归测试

```sh
python3 -m venv .venv
.venv/bin/python -m pip install unicorn==2.1.4 capstone==5.0.9
.venv/bin/python tools/emulate.py "$build_dir/out/EFI/UniXNU/Drivers/Y83RAM.efi"
python3 tools/check36.py "$build_dir/board"
.venv/bin/python tools/verify-kernel.py "$build_dir/board" /path/to/private/kc-b38.macho
```

- [模拟测试](../tools/emulate.py)限定原驱动散列，覆盖选址和回退的八个分支。驱动改动后需按新代码地址更新测试，不能仅跳过散列检查。[原结果](../evidence/emulation-results.txt)。
- [0036 检查](../tools/check36.py)只测试声明作用域。[六组结果](../evidence/guard36.txt)。
- 后两项的板级目录应是固定版本的 Git 检出。默认联网构建会生成该目录。离线构建只复制 EFI 依赖，请把命令中的 `"$build_dir/board"` 替换为本地板级项目完整检出路径。没有本机内核副本时可读[现有证据](kernel.md)，无法重新运行内核二进制检查。
- 仅在 Yoga 上使用[只读检查](checks.md)。`sh tools/test9g.sh` 是可选的 9 GiB 压力测试，会临时占用大量内存，需先保存工作。脚本要求 4 KiB 页、系统容量超过 28 GiB、空闲超过 15 GiB，并监测空闲页。不要在日常校验时自动运行。
- 新程序未经实机验证前保留两个现有 macOS 入口和 Windows，不覆盖可用文件。固件编号及分区标识依设备而定。修改这些源文件本身不需要 Ubuntu Live 或重启。
