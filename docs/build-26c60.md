# 第二台的 26C60 构建与文件装配

> **第 5 项补充**　下文构建原版和第 1 项。已有可启动的第 1 项时请原样保留。在独立工作副本上完成 D 节准备和关机补丁，再按[第 5 项说明](second-fixes.md)补齐平台与 GPU、无线修改，之后完整编译主 KC。不同机器的附件和磁盘边界不能互用。

[回到装机流程](second-83ed.md) · [作者 4–8 节](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/docs/zh-CN/install.md) · [第一台的差距和证据](upstream-gap.md)

这些命令只准备本地文件。分区、写入和启动顺序请回到装机流程按实际布局操作。第一台现在的主项已上机。**第二台工具经过源码和文件级演练，尚未在第二台编译、写盘或启动。** 新机按相同功能目标生成独立配置，回退使用新建的 legacy。第一台历史上保留的 `kc-b38` 与 8 GiB 引导不随本模板复制。

<a id="kit"></a>
## A　固定版本与文本模板

以下使用 Bash、带持久存储的 Linux 工作区、Python 3.11+。先装作者第 1 节的依赖以及 LLVM 21、lld、Git、make、patch、uuid 开发头文件，以及运行关机回归程序的 GCC、G++、ASan 和 UBSan 运行库。准备 83ED 对应的 GPU、ADSP、CDSP、WCN7850、蓝牙和传感器固件。建议在能保留 Linux 权限的卷上操作。直接在 Linux 检出固定版本，保留 LF 换行。实测 Windows 转出的 CRLF 会让下面的 `grep -Fx` 无法匹配 `0020`。若出现这种情况，先用 `cat -v "$BOARD/patches/xnu-x1e/series"` 看行末，另建干净的 LF 工作区，不要跳过检查。每个代码块出错即停，先查原因再继续。

```bash
set -eu
umask 077
export WORK="$HOME/yoga2-26c60"
mkdir "$WORK"
cd "$WORK"
export HANDOFF="$WORK/handoff" BOARD="$WORK/board" KIT="$WORK/kit"
export DVM_DIR="$WORK/xnulinux-dvm"
git clone https://github.com/dumike/yoga-83ed-macos-handoff.git "$HANDOFF"
git clone -c core.autocrlf=false https://github.com/sqlsec/Snapdragon-Hackintosh.git "$BOARD"
git -C "$BOARD" switch --detach b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6
git clone -c core.autocrlf=false https://github.com/Droid-VM/macOS-DroidVM.git "$DVM_DIR"
git -C "$DVM_DIR" switch --detach 524d27bf57ae92375aa39e3a81e11727c08973ff
git -C "$HANDOFF" rev-parse HEAD
python3 -B "$HANDOFF/tools/verify.py"
grep -Fx '0020-x1e-reboot-trace-and-watchdog.patch' "$BOARD/patches/xnu-x1e/series"
grep -F 'uint32_t slumberArg = 0u;' "$BOARD/tools/stage1-kc/native-gpu/X1EAdrenoGmu.cpp"
python3 -B "$HANDOFF/tools/prepare-second.py" --board "$BOARD" --out "$KIT" --shutdown-90
python3 -B "$HANDOFF/tools/prepare-hidpi.py" "$BOARD" "$WORK/hidpi"
```

记录这次交接仓库的提交。若已有工作区，用 `git status -sb` 检查，保留自己的改动，不直接覆盖或强制复位。下次打开终端需重新导出上述路径。`prepare-second.py` 验证上游参考文件，要求目标目录全新，生成九份文本（根目录五份，`shutdown/` 四份）。即使手头已有旧版工具包，也要重新生成到空闲的新路径。保留旧目录用作对照。

**主项选择。** 上面按第一台的 90 秒配置生成。先核对 `0020-x1e-reboot-trace-and-watchdog.patch` 和 `x1e-gpu-slumber` 的零默认值。`--shutdown-90` 只把主项中显式的零默认值换成 `x1e-shutdown-timeout=90`，保留末尾面板选择器。参数从 1,004 变为 1,010 字节，直接追加会超过 1,023 字节。第 3 项 CPU 60 Hz 仍是首次默认。生成工具不会修改目标盘或编译补丁，**必须继续执行 [D 节](#shutdown)**。

为了复查历史迁移模板，可以同时省略生成时的 `--shutdown-90` 和校验时的 `--require-90`。命令行不加开关会保留迁移参数，仍随附两份本地补丁和配套测试。上游变更时先复查默认值和同类修复，不要为通过检查而删除保护。

**转运前核对。** 第一条要求 90 秒参数、配套的首启和验收菜单、当前音频脚本、两份补丁和两份测试。第二条用模拟输入检查脚本分支，不运行硬件初始化。

```bash
python3 -B "$HANDOFF/tools/verify-shutdown.py" --kit "$KIT" --require-90
bash "$HANDOFF/tools/test-profiles.sh" "$KIT/yoga83ed-audio-awdl"
```

| 输出 | 用途 |
| --- | --- |
| `y83top.toml` | 首次试验菜单，20 秒默认第 3 项 CPU 60 Hz |
| `after-acceptance.toml` | 与上一份只有默认 ID 不同。验收后才以 `y83top.toml` 的文件名部署，默认第 1 项 26C60 |
| `build-y83-efi.sh` | 由固定的上游构建脚本派生，改用独立工作与输出目录，在暂存源码上配置引导路径 |
| `yoga-panel-choice.patch` | 在上游两个 EFI 补丁之后应用，按菜单读取 `.adt` 或 `.zro` |
| `yoga83ed-audio-awdl` | 与[第一台实机安装版](26c60-audio.md)一致，摘要以 `c345a5bf` 开头。兼容迁移主项、90 秒主项、legacy 和外屏。CPU 仅供恢复，仍排除 |
| `shutdown/sensor.patch`、`shutdown/shutdown.patch` | 处理只读配置文件引用、卸载诊断和关机超时分支。只应用到主内核的构建源码 |
| `shutdown/test_sensor.py`、`shutdown/test_sd.py` | 在 Linux 板级源码根目录运行，依赖同目录的补丁。不放入 EFI，也不在 Yoga 上模拟断电 |

## B　提前准备制盘和驱动

1. 依[固定版 DroidVM](https://github.com/Droid-VM/macOS-DroidVM/tree/524d27bf57ae92375aa39e3a81e11727c08973ff) 的 `REPO-LAYOUT.md` 和作者 4.1 节，依次准备 `scripts/setup-env.py` 的 `toolchain`、`x12377`、`sources`，再用 `scripts/product.py inputs` 和 `configs/macos-27.2-26B123.json` 准备回退所需的 `out/kc/kc27.bin`。检查 `toolchains/`、`out/x12377/un/build/platform-12377-arm64e/` 和 `out/k27/xnu`。确认 XNU 提交为 `2681bf70974903c0243181ce1f4c106650d49305`，不对 DroidVM 增删 KC 布局。
2. 在 Apple 芯片 Mac 为制盘与回退准备 [xnulinux v2026.12.6](https://github.com/AFK-surf/xnulinux/tree/v2026.12.6/gpu/xnu-cpu-metal) 的 CPU Metal。检查 [16 行跨度修复](../patches/XnuCpuMetal-row-pitch.patch) 和 [双平面拷贝修复](../patches/XnuMetal-2plane-copy.patch)，用 `git apply --check`、`git apply` 依次应用到对应版本的干净源码。重建并签名整个 `XnuCpuMetal.bundle`，核对内嵌 `libxnu_m2v.dylib` 也是修复版。差异沿用上游 GPL-2.0-or-later。新版本若已修复同一逻辑，勿重复打补丁。CPU 图形链路和原生链路需分别测。
3. 原生插件采用 [0e66b2b 的开源构建](https://github.com/dumike/x1e-metal-build/tree/0e66b2b1ada7b3bbb1567db00df3af7ef8bd8d41)与[已验收运行记录](https://github.com/dumike/x1e-metal-build/actions/runs/49837267655)。保留作者 NativeMetal `f884d7e`、Mesa `85fda3b`、v59 与 AIR 改动，再按顺序合入 `tiled-levels.patch`、`xr10.patch`。确认版本、bundle 目录、arm64e 架构、签名和归档摘要。旧版普通 v59 会丢掉天气与照片修复。公开构建只处理开放源码，不能上传磁盘、身份文件和自有固件。
4. 按[上游脚本和说明](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/docs/zh-CN/install.md#8-进入桌面后的设置)提前编好 `X1EAudio.driver`、`x1e-vt-encoderd`、`x1e-dp0d` 与 `x1e-bluetool`，先核验再中转。`tools/stage4-absentd/build.sh` 需指定可用的 `MACOS_SDK`，产物在 `build/stage4-absentd/x1e-absentd`。在 Mac 校验签名，将它放到新系统的 `/usr/local/libexec/`。注意原制盘脚本的禁用列表，不能让音频和蓝牙一直处于禁用状态。
5. 回到[装机流程第四节](second-83ed.md)完成系统盘准备和分区核对。若第二台已有自己的系统，先还原本机配置并核对，跳过制盘与生成新身份。

## C　生成并核对第二台专有参数

仅在**第二台**已有正确 Apple 分区、`DISK` 已指向核实过的内置整盘时执行。运行两个 `detect-disk-layout.py` 命令的用户空间环境需要能访问同一份源码，检查工作目录所有者。已有身份的机器不再运行第一条生成命令。

```bash
cd "$BOARD"
test -n "${DISK:?verified target disk on second 83ED}"
test "$(sudo blockdev --getss "$DISK")" = 512
tools/gen-identity.py
sudo tools/detect-disk-layout.py "$DISK"
```

对照 GPT，人工检查安全写入区不覆盖任何 Windows、EFI 和 Linux 分区，日志区落在 iSC 尾部。确认后执行 `sudo tools/detect-disk-layout.py "$DISK" --write`。这个选项更新本地 `config/machine.env` 里的磁盘字段。若构建在另一台 Linux 主机上，磁盘探测仍须在目标 Yoga 做，私密传回同一配置文件。

| 核对的十个字段 | 来源 |
| --- | --- |
| `X1E_SERIAL`、`X1E_MLB`、`X1E_ECID`、`X1E_MAC_PREFIX` | 本机唯一身份 |
| `X1E_NVME_SAFE_FIRST`、`X1E_NVME_SAFE_LAST`、`X1E_NVME_LOG_RING_LBA`、`X1E_APFS_CONTAINER_UUID` | 本机实盘探测 |
| `X1E_ROOT_UUID`、`X1E_BOOT_UUID` | 本机 `mac.conf` 的 `ROOT_UUID` 和 `BOOT_UUID`。核对 System 卷与 Preboot 下卷组目录，不能拿 APFS 容器标识代替 |

配置中不得含未知 shell 语句，构建脚本会读取它。十个字段要逐一核实。只要改变分区、系统卷组或设备身份，就重新评估边界和相关产物，不能只换菜单文件。

<a id="shutdown"></a>
## D　构建 EFI 和两个独立 KC

**先完成 legacy，再在共享源码上合入两份补丁，全量重编 26C60 主项。** 两套配置有各自的输出目录，但共用板级驱动头文件和准备好的 XNU 树。已有可靠回退的机器保留实测包，勿用后来重编的文件覆盖。首次安装先完成下面的 legacy 构建，再改共享源码。若在另一台维护电脑上准备文件，请将 `$KIT` 里的 `shutdown/` 子目录和工具包一同转运。

先确认引用仓库和固件齐备。新目录内执行一次。若某个补丁不能干净应用，先查源码修订与工作区，别强制忽略冲突。

```bash
cd "$BOARD"
test "$(git -C "$DVM_DIR/out/k27/xnu" rev-parse HEAD)" = 2681bf70974903c0243181ce1f4c106650d49305
tools/fetch-refs.sh
Y83_BOARD="$BOARD" bash "$KIT/build-y83-efi.sh"
git apply --check "$HANDOFF/patches/X1EWifi-83ED.patch" "$HANDOFF/patches/X1EWifiAwdl-83ED.patch"
git apply "$HANDOFF/patches/X1EWifi-83ED.patch" "$HANDOFF/patches/X1EWifiAwdl-83ED.patch"
tools/stage1-kernel/prepare-tree.sh
grep -F '"x1e-shutdown-timeout"' build/xnu-x1e/xnu/osfmk/arm/arm_init.c
tools/stage5-wifi/prepare-ath12k.sh
```

上游脚本要求 UniXNU `60f7305`、DarwinBoot `5243c68`、mu_basecore `20fa8d2`，无线源码以作者锁定的 Ath12kWifi 为准。模板先应用两份官方 EFI 改动，再加面板选择器，且将 UniXNU 的 `PcdUniXNUConfigPath` 指向 `\EFI\UniXNU\y83top.toml`。输出到 `build/y83-efi/out/`。只把普通文件改名无法改变内嵌路径。**不要另外套早期 `y83-high.patch`、`ionet-source.patch` 或 `0034`。**

用本人拥有的 26C60 恢复包。按[作者 6.1 节](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/docs/zh-CN/install.md)提取 `kernelcache.release.vma2`，解开 IM4P 内 LZFSE，放到 `build/26C60/kc-26C60-vma2.bin`。`IPSW` 指向同一个恢复包。要与第一台相同的 13 个板级驱动，`X1E_CAMERA_LINUX` 指向 Linux v7.3.8 源码根目录；加入相机模块不会自动开启取景。以下使用默认 DEVELOPMENT 文件名。

```bash
cd "$BOARD"
: "${IPSW:?path to the 26C60 IPSW}" "${X1E_CAMERA_LINUX:?path to Linux v7.3.8 source}"
export X1E_MACOS_BUILD=custom X1E_CAMERA_LINUX
export PATH="/usr/lib/llvm-21/bin:$PATH" CLANG=clang-21
command -v "$CLANG"
unset KC_ONLY
test -f "$IPSW"
test -s "$DVM_DIR/out/kc/kc27.bin"
test -f "$X1E_CAMERA_LINUX/drivers/media/i2c/ov02c10.c"
test -f "$X1E_CAMERA_LINUX/drivers/media/platform/qcom/camss/camss-csiphy-3ph-1-0.c"
echo '96d4d0ca6f528aebf92d6ed4cd6c0abce454d044f85d0c89cb117187ff771c3c  build/26C60/kc-26C60-vma2.bin' | sha256sum -c -
L="$BOARD/build/efi/kc-x1e.macho"
N="$BOARD/build/xnu-x1e/26C60/efi/kc-x1e.macho"
tools/build-trustcache.py --ipsw "$IPSW" --out "$L.trustcache"
X1E_KC_PROFILE=legacy tools/stage1-kc/build-kc-x1e.sh
sha256sum "$L" "$L.adt" "$L.trustcache" "$L.gpuaddon" > "$WORK/legacy.sha256"
```

### 在主内核中落实关机修复

第一台本轮沿用了自己已验证的 `.gpuaddon`。新装第二台须按自己的输入生成全部配套文件。上游无线编译脚本默认查找 `clang-23`，上例显式指定本次构建环境中的 `clang-21`。本页复现关机增量，第一台其他历史定制仍按[差距表](upstream-gap.md)逐项比对。

1. 在 `prepare-tree.sh` 和作者 42 项补丁之后操作。`sensor.patch` 修改 `tools/stage1-kc/native-display/X1EFastRpcStd.h`。`shutdown.patch` 修改 `build/xnu-x1e/xnu/` 内四个文件，不能打到原始 DroidVM 或 Apple 安装包里。
2. 在 Linux 执行下面这组命令，使用带断言的 Python，保持 `set -e`。先在新工作树完成一次正向检查，失败时停止。若之前已应用，分别用 `git apply -R --check "$FIX/sensor.patch"` 和 `git apply -R --check "$FIX/shutdown.patch"` 查清当前状态，不要重复叠加。重新生成 XNU 树可能只覆盖其中的四个文件，应重新核对两处，再运行两套测试。
3. 两项测试通过后重新编译。`KC_ONLY=1` 可能复用旧内核，造成驱动已变而内核仍旧。最后验证回退产物未变。下面命令衔接上节新装流程，已有独立回退的机器用自己的回退清单。不要在已使用的 26C60 输出目录上做增量拼装。

```bash
set -eu
cd "$BOARD"
FIX="$KIT/shutdown"
python3 -B "$HANDOFF/tools/verify-shutdown.py" --kit "$KIT" --require-90
git apply --check --whitespace=error "$FIX/sensor.patch" "$FIX/shutdown.patch"
git apply --whitespace=error "$FIX/sensor.patch" "$FIX/shutdown.patch"
python3 -B "$FIX/test_sensor.py"
python3 -B "$FIX/test_sd.py"
unset KC_ONLY
tools/build-trustcache.py --ipsw "$IPSW" --out "$N.trustcache"
X1E_KC_PROFILE=26C60 tools/stage1-kc/build-kc-x1e.sh
python3 -B tools/stage1-kc/verify_26c60.py "$N" --apple-kc build/26C60/kc-26C60-vma2.bin
python3 -B "$HANDOFF/tools/verify-shutdown.py" --kit "$KIT" --require-90 --kc "$N"
sha256sum -c "$WORK/legacy.sha256"
```

**通过条件。** 模拟对端漏关文件，旧实现在关闭前持有 1 个磁盘引用，新实现为 0。15,501 份副本均回收，503 次故障注入通过。看门狗模拟通过 16,384 组条件。作者校验器验证 KC 结构和输入，本仓库的 `--kc` 另查 `com.apple.kernel` 及 `com.x1e.driver.GopDisplay` 中的标记。记下第二台的内核 UUID 与整包 SHA-256，稍后比对暂存目录、内置读回副本和开机实测。不能用第一台的摘要代替。

```bash
test -s "$N.gpuaddon"
test -s "$L.gpuaddon"
```

两套 KC 的系统盘和信任缓存都用 **26C60**。`legacy` 单独使用 26B123 的 Apple 驱动输入，`26C60` 使用同版 27.3。`custom` 便于使用与自己系统匹配的信任缓存。保留校验，不使用对照组或第一台的身份。检查 `.gpuaddon` 已生成。若系统固件或 Apple 输入缺失，停止装配。

## E　先在私有目录装配

以下代码接续上节，用全新 `$WORK/stage`。只在工作区复制本机刚生成的文件。它不查找或挂载 EFI 分区。`$WORK`、`$L`、`$N`、`$HANDOFF`、`$KIT` 和 `$BOARD` 都应为绝对路径。

```bash
(
  set -eu
  : "${WORK:?}" "${L:?}" "${N:?}" "${HANDOFF:?}" "${KIT:?}" "${BOARD:?}"
  STAGE="$WORK/stage"
  U="$STAGE/EFI/UniXNU"
  mkdir "$STAGE"
  mkdir -p "$U/Drivers" "$U/Payloads"
  cp "$BOARD/build/y83-efi/out/Y83TOP.efi" "$U/"
  cp "$BOARD/build/y83-efi/out/Y83B7.efi" "$U/Drivers/"
  cp "$KIT/y83top.toml" "$U/"
  for tag in kc-26 kc-b7; do
    case "$tag" in
      kc-26) src="$N" ;;
      kc-b7) src="$L" ;;
    esac
    dst="$U/Payloads/$tag.macho"
    for ext in '' .adt .trustcache .gpuaddon; do
      test -s "$src$ext"
      cp "$src$ext" "$dst$ext"
      cmp "$src$ext" "$dst$ext"
    done
    python3 -B "$HANDOFF/tools/prepare-panel.py" "$dst.adt" --dest "$WORK/panel-$tag"
    cp "$WORK/panel-$tag/$tag.macho.zro" "$dst.zro"
  done
  python3 -B "$HANDOFF/tools/verify-shutdown.py" --kit "$KIT" --require-90 --kc "$U/Payloads/kc-26.macho"
  cd "$STAGE"
  find EFI -type f -print0 | sort -z | xargs -0 sha256sum > "$WORK/stage.sha256"
  sha256sum -c "$WORK/stage.sha256"
)
```

此最小模板为 13 个文件。检查 `Y83TOP.efi` 与 `Drivers/Y83B7.efi` 的 AArch64 类型、菜单内嵌路径、参数、五件套同源和磁盘安全边界。`.top` 是旧几何试验，不参与这两份菜单。签名和文件清单需要在第二台单独保留。切换默认项后只应变化 `y83top.toml`，重新保存清单并回读。

| 新菜单项 | KC | 面板 | 用法 |
| --- | --- | --- | --- |
| 1 | `kc-26` | `.zro` | 最终 27.3 主项 |
| 2 | `kc-b7` | `.zro` | 旧驱动原生 90 Hz，先上机验证才可称为回退 |
| 3 | `kc-b7` | `.adt` | CPU 60 Hz 安全试验，首次默认，允许看到旧样式 |
| 4 | `kc-b7` | `.adt` | 外接 DP 专项，既不等同于第一台内置第 4 项，也不等同于外盘第 4 项 |

## F　macOS 侧逐项落地

在新系统自身或制作镜像的 Mac 上操作，先备份要改的文件。安装前检查实际目标卷和路径，确保改到第二台。`/usr/local/libexec` 下的辅助程序使用正确架构和签名，系统级服务使用 root 所有权，plist 装到 `/Library/LaunchDaemons/` 前先 `plutil -lint`。不能照抄第一台远程授权或账号。

| 顺序 | 做法与验收 |
| --- | --- |
| 1　登录 | 先有本地管理员、CPU Metal 和 `/usr/local/libexec/x1e-absentd`。核对两种 Metal bundle 位于 `/Library/GPUBundles/`。用 [install-native-metal.sh](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6/tools/macos/install-native-metal.sh)核对发布标记、所有权与缓存；若用该脚本，先读清其 SSH 目标与输入路径 |
| 2　图形 | 目标使用 `NativeAdrenoMetalV2.bundle` 和 `NativeAdrenoMetal.publish`。第一台 `/Library/Preferences/com.apple.windowserver` 与 `/Library/Preferences/.GlobalPreferences` 的 `CAEnableDeepFramebuffer` 都为布尔假。先记录第二台原值，按[当时的故障和取舍](changes.md)复现兼容设置，确保能稳定进入桌面。它会限制部分深色显示路径 |
| 3　无线 | 在 Yoga 上读出 `sysctl -b debug.x1e_wifi_install`，保存到本人私有临时目录，核对再按上游方式用管理员权限运行。只在本机选网和输入密码。确认 en0 和 awdl0 各自匹配。按 `tools/stage5-bt/` 准备 `x1e-bluetool` 与 `org.x1e.bluetool.plist`，先处理重复注册，最终只运行一个同名服务 |
| 4　音视频 | 放好 `/Library/Audio/Plug-Ins/HAL/X1EAudio.driver`，恢复必要的 CoreAudio 服务。`x1e-vt-encoderd` 搭配 `com.x1e.vt-encoderd.plist`。从本机 `/lib/firmware/qcom/x1e80100/LENOVO/83ED/` 取得固件，放入 `/private/var/firmware/qcom/x1e80100/LENOVO/83ED/`。传感器见[整理工具](../tools/sensor-copy.py) |
| 5　初始化 | 使用 `$KIT/yoga83ed-audio-awdl` 作为 `/usr/local/libexec/yoga83ed-audio-awdl`，配合[本地服务定义](../macos/local.yoga83ed.audio-awdl.plist)。先核对本机启动参数、两份 ADSP 固件、62 份传感器文件和权限。按[第二台 macOS 预检、部署和回退流程](second-83ed.md#audio)核对实际参数并检查退出码。请使用生成文件，避免误装仓库里的历史基线 |
| 6　显示和电池 | 配对安装 `x1e-dp0d`、`x1e-display-ready.sh` 及 `org.x1e.dp0.plist`、`org.x1e.display-ready.plist`。按 `tools/macos/` 配对安装 `x1e-smc-boot.sh` 和 `com.x1e.smc-enable.plist`。核对 `x1e-powerlog.sh status` 与 CPU，参照作者关闭高开销轮询。勿直接沿用旧版禁用统计服务或代改充电上限 |
| 7　缩放与输入 | 核对目标显示器后，备份并安装 `$WORK/hidpi` 的四个文件到 `/Library/Displays/Contents/Resources/Overrides/DisplayVendorID-610/`，保留文件名。显示器重新枚举后预览 2944 × 1840、200%、90 Hz、P3。按[手势说明](trackpad.md)设轻点、双轻点拖移、关闭拖移锁定，保留三指轻扫。按机主需要设上海时区 |

在第二台 macOS 的交接仓库根目录运行以下命令，将显示选择器装到当前用户的“应用程序”。若应用已存在先比对，避免覆盖。外屏可选比例由实际模式决定。

```sh
(
  set -eu
  app="$HOME/Applications/Yoga 显示缩放.app"
  mkdir -p "$HOME/Applications"
  test ! -e "$app" && test ! -L "$app" || exit 1
  /usr/bin/osacompile -l JavaScript -o "$app" macos/YogaDisplay-v3.1.js
)
```

最后按[装机流程第六、七节](second-83ed.md)回读、启动、核对与转正。尚未解决的 NPU 精度、摄像头签名和睡眠不列为默认启用项。
