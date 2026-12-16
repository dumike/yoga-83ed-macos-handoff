#!/usr/bin/env bash
# Rebuild only, in a new directory. Never mount disks or change UEFI variables.
set -euo pipefail
export LC_ALL=C
repo=$(cd "$(dirname "$0")/.." && pwd -P)
if [[ $# != 1 ]]; then echo 'Usage: bash tools/build-efi.sh NEW_LINUX_BUILD_DIRECTORY' >&2; exit 2; fi
mkdir -- "$1"
root=$(cd "$1" && pwd -P)
if [[ "$root" =~ [[:space:]] ]]; then echo 'Choose a path without whitespace' >&2; exit 2; fi
cd "$root"
jobs=4
board=3563c007c6de461a9c6899f8e0ffe091dbd8e971
darwin=5243c68ec332a227fe3680cd5da6d5a0e127035c
menu=60f73051caf28c05c8833412d10a07d5dab2943e
mu=20fa8d2f08786804a45a048d82aa705b1717fa3b
fetch_pin() {
    git init -q "$1"
    git -C "$1" remote add origin "https://github.com/$2.git"
    git -C "$1" fetch --depth=1 origin "$3"
    git -C "$1" -c core.autocrlf=false checkout -q --detach FETCH_HEAD
    test "$(git -C "$1" rev-parse HEAD)" = "$3"
}
# The optional offline input is a trusted unpacked SDK with the original directory layout.
if [[ -n "${Y83_SDK:-}" ]]; then
    [[ "$Y83_SDK" = /* ]] || exit 2
    mkdir -p board/patches
    cp -a "$Y83_SDK/patches/efi" board/patches/
    cp -a "$Y83_SDK/refs/UniXNU_UniXNU/package" package
    cp -a "$Y83_SDK/refs/UniXNU_DarwinBoot" DarwinBoot
    cp -a "$Y83_SDK/build/edk2-env/mu_basecore" mu_basecore
else
    fetch_pin board sqlsec/Snapdragon-Hackintosh "$board"
    fetch_pin UniXNU UniXNU/UniXNU "$menu"
    cp -a UniXNU/package package
    fetch_pin DarwinBoot UniXNU/DarwinBoot "$darwin"
    fetch_pin mu_basecore microsoft/mu_basecore "$mu"
    git -C mu_basecore submodule update --init --depth 1 \
        MdePkg/Library/BaseFdtLib/libfdt \
        MdePkg/Library/MipiSysTLib/mipisyst \
        BaseTools/Source/C/BrotliCompress/brotli
fi
for p in board/patches/efi/darwinboot-{ebs-diag-and-fb-flush,window-30gib}.patch; do
    patch -p1 --batch --forward --fuzz=0 -d DarwinBoot -i "$root/$p"
done
echo '8fcd59888704b5a2432f36c8689af39f76b92667893357e5be75081db606c05f  DarwinBoot/DarwinBootPkg/Driver/DarwinBoot.c' | sha256sum -c -
patch -p1 --batch --forward --fuzz=0 -d DarwinBoot -i "$repo/patches/y83-high.patch"
patch -p1 --batch --forward --fuzz=0 -i "$repo/patches/y83-menu.patch"
export WORKSPACE="$root/work"
export PACKAGES_PATH="$root/package:$root/DarwinBoot:$root/mu_basecore"
export EDK_TOOLS_PATH="$root/mu_basecore/BaseTools"
export CONF_PATH="$WORKSPACE/Conf"
export PYTHON_COMMAND=python3 CLANG_BIN=/usr/bin/
export PATH="$EDK_TOOLS_PATH/BinWrappers/PosixLike:$EDK_TOOLS_PATH/Source/C/bin:$PATH"
mkdir -p "$CONF_PATH" out/EFI/UniXNU/Drivers
for f in target tools_def build_rule; do cp "$EDK_TOOLS_PATH/Conf/$f.template" "$CONF_PATH/$f.txt"; done
# SafeString.c embeds its absolute __FILE__ path. Use the original path at compile time.
python3 - "$CONF_PATH/tools_def.txt" "$root" <<'PY'
from pathlib import Path
import re,sys
p=Path(sys.argv[1])
data=p.read_bytes()
option=b' -fmacro-prefix-map='+sys.argv[2].encode()+b'/mu_basecore=/opt/y83/build/edk2-env/mu_basecore -fno-file-reproducible'
result,n=re.subn(rb'(?m)^RELEASE_CLANGPDB_AARCH64_CC_FLAGS[^\r\n]*',lambda m:m[0]+option,data)
if n!=1: raise SystemExit("Unexpected EDK2 tool configuration")
p.write_bytes(result)
PY
clang --version
make -C "$EDK_TOOLS_PATH/Source/C" -j"$jobs"
build -p DarwinBootPkg/DarwinBoot.dsc -a AARCH64 -b RELEASE -t CLANGPDB -n "$jobs"
build -p UniXNUPkg/UniXNUPkg.dsc -a AARCH64 -b RELEASE -t CLANGPDB -n "$jobs"
dest="$root/out/EFI/UniXNU"
cp "$WORKSPACE/build/DarwinBoot/RELEASE_CLANGPDB/AARCH64/DarwinBoot.efi" "$dest/Drivers/Y83RAM.efi"
cp "$WORKSPACE/Build/UniXNU/RELEASE_CLANGPDB/AARCH64/UniXNU.efi" "$dest/Y83RAM.efi"
cp "$repo/config/y83ram.toml" "$dest/"
cd "$root/out"
sha256sum EFI/UniXNU/{Y83RAM.efi,Drivers/Y83RAM.efi,y83ram.toml}
