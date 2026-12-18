#!/bin/bash
# 第二台 Yoga 83ED 原生 CMIO 摄像头只读检查脚本（不使用 sudo，不拍照，不上传）
export LC_ALL=C PATH=/usr/bin:/bin:/usr/sbin:/sbin
set -uo pipefail

issues=0
ok()  { printf 'OK     %s\n' "$*"; }
bad() { printf 'CHECK  %s\n' "$*"; issues=$((issues+1)); }

[ "$(uname -s)" = Darwin ] || { echo 'Run on macOS.'; exit 2; }

boot_sha=$(sysctl -n kern.bootargs | shasum -a 256 | cut -c1-64)
if [ "$boot_sha" = 990c52ca466a0a3a325d4a4702fb77b9fed693d475cb673f0291227f05c9fe2e ]; then
  ok "bootargs default entry 5 (lp-sip0=2050)"
else
  bad "bootargs sha256=$boot_sha"
fi

if csrutil status 2>&1 | grep -q 'enabled\.'; then
  ok "SIP status enabled"
else
  bad "SIP status unexpected: $(csrutil status 2>&1)"
fi

if systemextensionsctl list 2>&1 | grep -Eq '^\*[[:space:]]+\*[[:space:]]+-[[:space:]]+com\.x1e\.camera\.sysext\.Extension .*\[activated enabled\]'; then
  ok "CMIO system extension [activated enabled]"
else
  bad "CMIO system extension not activated enabled"
fi

if system_profiler SPCameraDataType 2>&1 | grep -q 'X1E FaceTime HD Camera'; then
  ok "Camera enumerated: X1E FaceTime HD Camera"
else
  bad "Camera not enumerated by system_profiler SPCameraDataType"
fi

if pgrep -f 'com\.x1e\.camera\.sysext\.Extension' >/dev/null 2>&1; then
  ok "CMIO extension process running"
else
  bad "CMIO extension process not running"
fi

sil="/System/Cryptexes/ExclaveOS/System/ExclaveKit/System/Library/PrivateFrameworks/SILManagerAssets.framework/cam_mic_mac.plist"
if [ -r "$sil" ]; then
  ok "ExclaveOS SILManagerAssets.framework readable"
else
  bad "Missing $sil (WindowServer CASecureIndicatorLayer crash risk)"
fi

if mount | grep -q '/System/Volumes/Preboot .*read-only'; then
  ok "Preboot mounted read-only"
else
  bad "Preboot mount flags unexpected"
fi

[ -d "/Applications/X1E Camera.app" ] && ok "X1E Camera.app preserved" || bad "X1E Camera.app missing"
[ -d "/Applications/X1E Camera Extension.app" ] && ok "X1E Camera Extension.app present" || bad "X1E Camera Extension.app missing"

cam_st=$(sysctl -n debug.x1e_camera_status 2>/dev/null | head -n 1)
printf 'INFO   debug.x1e_camera_status: %s\n' "$cam_st"
printf 'Issues: %d\n' "$issues"
exit $((issues > 0 ? 2 : 0))
