#!/bin/bash
# 在第二台 Yoga 83ED 的桌面账户运行。无参数核对原第 1 项，--entry-5 核对新增第 5 项。
# 不改设置，不读钥匙串，不拍摄，不上传，不使用 sudo。返回 2 表示存在差异或未能读取。
export LC_ALL=C PATH=/usr/bin:/bin:/usr/sbin:/sbin
set -uo pipefail
case "$#:${1-}" in
  0:|1:--entry-1) expected_kernel=FF39219F-706F-3794-9785-40F9EB3CB5E3; entry=1 ;;
  1:--entry-5) expected_kernel=79F0BF9D-6D08-3E45-86DA-D793F60613A7; entry=5 ;;
  *) echo 'Usage: second-runtime.sh [--entry-1|--entry-5]' >&2; exit 2 ;;
esac
issues=0
bad() { printf 'CHECK  %s\n' "$*"; issues=$((issues+1)); }
expect() { if [ "$2" = "$3" ]; then printf 'OK     %s %s\n' "$1" "$2"; else bad "$1 observed=$2 expected=$3"; fi; }
if [ "$(uname -s)" != Darwin ] || [ "$(id -u)" != "$(stat -f %u /dev/console)" ] || [ "$(id -u)" = 0 ];then echo 'Run in the logged-in macOS desktop account.'; exit 2; fi
echo "Second 83ED, expected menu entry $entry"
expect macOS "$(sw_vers -buildVersion)" 26C60
expect Darwin "$(uname -r)" 27.3.0
expect kernel "$(sysctl -n kern.uuid)" "$expected_kernel"
expect bootargs "$(sysctl -n kern.bootargs|shasum -a 256|cut -c1-64)" 990c52ca466a0a3a325d4a4702fb77b9fed693d475cb673f0291227f05c9fe2e
expect bytes "$(sysctl -n hw.memsize)" 34359738368
expect usable "$(sysctl -n hw.memsize_usable)" 31941722112
expect cores "$(sysctl -n hw.ncpu)" 12
expect physical-store "$(diskutil info /|awk '/APFS Physical Store:/{print $NF}')" disk0s5
expect capacity "$(diskutil apfs list|awk '/Size \(Capacity Ceiling\):/{for(i=1;i<NF;i++)if($i=="890208518144") print $i}')" 890208518144
l=$(kmutil showloaded --list-only 2>/dev/null)
expect KPIs "$(printf '%s\n' "$l" |grep -Ec 'com[.]apple[.]kpi[.].*27[.]3[.]0')" 7
expect board-kexts "$(printf '%s\n' "$l" |grep -c 'com[.]x1e[.]driver[.]')" 13
expect SMC "$(sysctl -n debug.x1e_smc)" 1
expect PowerLogCadence "$(defaults read /Library/Preferences/com.apple.powerlogd SMCMonitorCadence)" 0
printf 'INFO   charge setting %s\n' "$(sysctl -n debug.x1e_batt_limit)"
health=$(system_profiler SPPowerDataType |grep -Ei '(Condition:|Maximum Capacity:|Cycle Count:)'|head -4)
printf '%s\n' "$health"
printf '%s\n' "$health" |grep -Eq 'Condition: +Normal' || bad 'Battery health not verified as normal'
cnt=$(ioreg -p IODeviceTree -w0 -l |grep -c '"platform-name" =')
[ "$cnt" -gt 0 ] && echo 'INFO   platform-name visible' || bad 'platform-name absent in device tree'
printf 'INFO   IORTC records %s\n' "$(ioreg -w0 -r -c IORTC |grep -c 'class ')"
# The fallback publishes an IOResources property even without an IORTC class instance.
rtc=$(ioreg -r -n IOResources -l -w0 -d 1 |grep -c '"IORTC" =')
printf 'INFO   IOResources IORTC properties %s\n' "$rtc"
# Test the resource, not a driver class count, on this specific build.
if [ "$entry" = 5 ]; then
 expect IORTC-resource "$rtc" 1
 dt=$(ioreg -p IODeviceTree -d 2 -w0 -l | grep -Fc '"platform-name" = <"x1e80100">')
 expect platform-data "$dt" 1
 nv=$(ioreg -r -d 1 -n options | grep -c 'class IODTNVRAM,')
 expect options-driver "$nv" 1
fi
printf 'INFO   core service overrides\n'
launchctl print-disabled system | grep -E 'watchdogd|BlueTool|PerfPowerServices' || :
echo 'Display, gestures and live I2C properties'
for n in CAEnableFramebufferCompression CAEnableIOSurfaceCompression CAEnableDeepFramebuffer;do
 expect "$n" "$(defaults read /Library/Preferences/com.apple.windowserver "$n")" 0
done
expect globalDeep "$(defaults read /Library/Preferences/.GlobalPreferences CAEnableDeepFramebuffer)" 0
mode=$(/usr/bin/osascript -l JavaScript <<'JXA'
ObjC.import('AppKit')
ObjC.import('CoreGraphics')
var d=$.CGMainDisplayID(), s=$.NSScreen.mainScreen,m=$.CGDisplayCopyDisplayMode(d)
if(!$.CGDisplayIsBuiltin(d))throw Error("main display is not built in")
var top=s.frame.size.height-s.visibleFrame.origin.y-s.visibleFrame.size.height;
[$.CGDisplayModeGetWidth(m),$.CGDisplayModeGetHeight(m),$.CGDisplayModeGetPixelWidth(m),$.CGDisplayModeGetPixelHeight(m),Math.round($.CGDisplayModeGetRefreshRate(m)),s.backingScaleFactor,s.safeAreaInsets.top,top,ObjC.unwrap(s.colorSpace.localizedName)].join(" ")
JXA
)
expect screen "$mode" '1472 920 2944 1840 90 2 0 30 Display P3'
expect tapBehavior "$(defaults -currentHost read -g com.apple.mouse.tapBehavior)" 2
for dom in com.apple.AppleMultitouchTrackpad com.apple.driver.AppleBluetoothMultitouch.trackpad;do
 for k in Clicking Dragging DragLock TrackpadThreeFingerDrag TrackpadThreeFingerHorizSwipeGesture;do
 case "$k" in Clicking|Dragging) v=1;; TrackpadThreeFingerHorizSwipeGesture) v=2;; *) v=0;; esac
 expect "$dom.$k" "$(defaults read "$dom" "$k")" "$v"
 done
done
props=$(ioreg -w0 -r -l -c SnapI2CHIDMultitouch |awk '/"MultitouchPreferences" = /{sub(/^.*"MultitouchPreferences" = /, "");gsub(/[{}"[:space:]]/,"");n=split($0,p,",");for(i=1;i<=n;i++)print p[i]}')
for key in 'Clicking=(Yes|1)' 'Dragging=(Yes|1)' 'DragLock=(No|0)' 'TrackpadThreeFingerDrag=(No|0)' 'TrackpadThreeFingerHorizSwipeGesture=2'; do
 printf '%s\n' "$props"|grep -Ex "$key" || bad "I2C $key"
done
echo 'Wireless and audio'
ipconfig getifaddr en0 >/dev/null || bad 'no IPv4 on en0'
expect route "$(route -n get default 2>/dev/null|awk '/interface:/{print $NF}')" en0
aw=$(sysctl -b debug.x1e_wifi_awdl_stats 2>/dev/null |tr '\000' '\n' |head -1)
[[ " $aw " == *" started=1 "* && " $aw " == *" attached=1 "* ]] && echo 'OK     AWDL attached' || bad 'AWDL not confirmed'
for job in local.yoga83ed.audio-awdl com.x1e.smc-enable org.x1e.display-ready org.droidvm.user-home;do
 # A fresh session can be sampled before the one-shot job has finished.
 # Wait only for an actually running job. Never start or stop a service.
 tries=0
 while :; do
  info=$(launchctl print "system/$job" 2>/dev/null)
  state=$(printf '%s\n' "$info" | awk '/^[[:space:]]*state =/{print $3;exit}')
  code=$(printf '%s\n' "$info" | awk '/last exit code =/{print $NF;exit}')
  if [ "$job" != local.yoga83ed.audio-awdl ] || [ "$state" != running ]; then break; fi
  if [ "$tries" -ge 30 ]; then code=still-running; break; fi
  if [ "$tries" -eq 0 ]; then echo 'Waiting up to 60 seconds for audio and AWDL initialization'; fi
  sleep 2
  tries=$((tries+1))
 done
 expect "$job" "$code" 0
done
for n in org.x1e.wifi.supplicant org.x1e.bluetool org.x1e.dp0 com.x1e.vt-encoderd;do
 expect "$n" "$(launchctl print system/$n 2>/dev/null|awk '/^[[:space:]]*state =/{if(!seen++)print $3}')" running
done
for item in audio sns fastrpc vpu;do
 v=$(sysctl -n "debug.x1e_$item"'_status' 2>/dev/null)
 case "$item" in
 audio) req='st=70 err=0 periodErr=0 spk\(ok=1 mic\(ok=1';;
 sns) req='req=11 respOk=11 respErr=0';;
 fastrpc) req='roCopy=[1-9][0-9]* roFree=[0-9]+ roErr=0';;
 vpu) req='err=0 sysErr=0';;
 esac
 for k in $req;do printf '%s\n' "$v" |grep -Eq "(^| )$k([^0-9]|$)" || bad "$item $k";done
done
events(){ sysctl -n debug.x1e_als_status 2>/dev/null|grep -Eo 'reports=[0-9]+'|head -1|cut -d= -f2; }
before=$(events)
sleep 3
after=$(events)
echo "ALS reports $before -> $after"
[ "$after" -gt "$before" ] 2>/dev/null || bad 'no rise in ALS count'
echo 'Check file hashes, sizes, permissions, ownership'
count=0
while read -r want size mode file;do
 if [ ! -f "$file" ] || [ -L "$file" ] || [ ! -r "$file" ];then bad "unreadable $file";continue;fi
 meta=$(stat -f '%z %u %g %Lp' "$file")
 if [ "$meta" != "$size 0 0 $mode" ];then bad "metadata $file";continue;fi
 if [ "$(shasum -a 256 <"$file"|cut -c1-64)" != "$want" ];then bad "hash $file";continue;fi
 count=$((count+1))
done <<'FILES'
0094c48bbeca4692ed0fbe10eb57ab4a4928094c9666e0820c19c4e140a32d59 2096 644 /Applications/Yoga 显示缩放.app/Contents/Info.plist
9076f1572a1b0906b262cd884fc5f94a36a79da2def6219e41b4326466078953 66496 755 /Applications/Yoga 显示缩放.app/Contents/MacOS/applet
412d70757c4fdecdd73355ac4bb3ba80c6705110d15cfbc9fe925e7b4faf7962 8 644 /Applications/Yoga 显示缩放.app/Contents/PkgInfo
53c597b1d7acb3227b799ca26fe8904477cad6d9f3eecf09c400d8afe9b5cdd1 419096 644 /Applications/Yoga 显示缩放.app/Contents/Resources/Assets.car
9352bcc310860f8d3ccbfa8d6947cc9df2083619ffc9994d3a94384db425bf94 28964 644 /Applications/Yoga 显示缩放.app/Contents/Resources/Scripts/main.scpt
70ac0a349770fd0e0b069fe5f3f522b53ffd61dad89c2027fad25452828c5da6 56436 644 /Applications/Yoga 显示缩放.app/Contents/Resources/applet.icns
3fbc431c0d62d279533e7d85763abcbd1001ff51a97705176d58b290e9547da2 362 644 /Applications/Yoga 显示缩放.app/Contents/Resources/applet.rsrc
9fa262f14364462023a000f858d9b2ceb90fce368290ef8972c543582b2a9f4e 3426 644 /Applications/Yoga 显示缩放.app/Contents/_CodeSignature/CodeResources
25c94f8f3e78013edcaf17e395e55450f113d19a80f46e59979fa63b2e7447f2 1097 644 /Library/Audio/Plug-Ins/HAL/X1EAudio.driver/Contents/Info.plist
ce1063a1fc5d065fb4372c4fc057b3c4226fd71ff16155f9747c04046000a0b5 134992 755 /Library/Audio/Plug-Ins/HAL/X1EAudio.driver/Contents/MacOS/X1EAudio
6686de10a28a2fe11b36cbb86dcbacc827cfc4ea116b4dabf1845e5aee629e9b 2200 644 /Library/Audio/Plug-Ins/HAL/X1EAudio.driver/Contents/_CodeSignature/CodeResources
1fd9a0ee02f5856a4137787b389c73d0ead09dac6584f577c768515667aa1319 863 644 /Library/Displays/Contents/Resources/Overrides/DisplayVendorID-610/DisplayProductID-756e6b6e
1fd9a0ee02f5856a4137787b389c73d0ead09dac6584f577c768515667aa1319 863 644 /Library/Displays/Contents/Resources/Overrides/DisplayVendorID-610/DisplayProductID-756e6b6e.plist
eb087f20470478ee8340f6045874d366470d9572f2937c0349c4101ce51c974b 858 644 /Library/Displays/Contents/Resources/Overrides/DisplayVendorID-610/DisplayProductID-a068
eb087f20470478ee8340f6045874d366470d9572f2937c0349c4101ce51c974b 858 644 /Library/Displays/Contents/Resources/Overrides/DisplayVendorID-610/DisplayProductID-a068.plist
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 0 644 /Library/GPUBundles/NativeAdrenoMetal.publish
5b3c93a69f4221b6cb13890807c48a5cfa519f85a163665b508c9d1c77c6de42 618 644 /Library/GPUBundles/NativeAdrenoMetalV2.bundle/Contents/Info.plist
1cad93834f04b3efac41c3aee02e0e618c3ae473d2a428533bac6ea0fb14b854 14978128 755 /Library/GPUBundles/NativeAdrenoMetalV2.bundle/Contents/MacOS/NativeAdrenoMetalV2
6686de10a28a2fe11b36cbb86dcbacc827cfc4ea116b4dabf1845e5aee629e9b 2200 644 /Library/GPUBundles/NativeAdrenoMetalV2.bundle/Contents/_CodeSignature/CodeResources
24cf9ddd345eeefc08035137619c51e19e87fb5a6b1f38136bc539d9f80dea64 1532864 755 /Library/GPUBundles/XnuCpuMetal.bundle/Contents/Frameworks/libvulkan.1.dylib
dfb4b184e3c786823ebc8e4ac8a3a9dfd0180f320463dbee907e1d2c4aa45962 205032080 755 /Library/GPUBundles/XnuCpuMetal.bundle/Contents/Frameworks/libvulkan_lvp.dylib
fd15ebf643822ae7b8a123efaf315718037eb7c45bab9c9d261dabf311404fa2 3173680 755 /Library/GPUBundles/XnuCpuMetal.bundle/Contents/Frameworks/libvulkan_virtio.dylib
fe7c1e6a7d211341660242bf659310d779912883bf713f62220e0647236e6ac3 74974064 755 /Library/GPUBundles/XnuCpuMetal.bundle/Contents/Frameworks/libxnu_m2v.dylib
999361aa06f141e7c7142611b6c22817318bfab1b74e8a1d6d98f34ba7ef01b1 863 644 /Library/GPUBundles/XnuCpuMetal.bundle/Contents/Info.plist
16198224868eddba60efb0cee291c065b95d0c464cda687d499643716889fe9c 795376 755 /Library/GPUBundles/XnuCpuMetal.bundle/Contents/MacOS/XnuCpuMetal
5d448b5eaa4a90b9f5a42ce048a6a55b2154fff88b35e6b3f047285dc1806ae8 183 644 /Library/GPUBundles/XnuCpuMetal.bundle/Contents/Resources/lvp_icd.aarch64.json
402f0abb2c47df5d9142298b04e858b58a08b71ba03138e1b8156539ea4c1431 186 644 /Library/GPUBundles/XnuCpuMetal.bundle/Contents/Resources/virtio_icd.aarch64.json
ee87cd3e2549dbc3290c6e855592de7382436f50737a7e823a4c36c702d16dc3 189 644 /Library/GPUBundles/XnuCpuMetal.bundle/Contents/Resources/vulkan/icd.d/lvp_icd.aarch64.json
07552a0718f562d55f1bbd8e7b99188d8a944b0675395632511af387f307a503 192 644 /Library/GPUBundles/XnuCpuMetal.bundle/Contents/Resources/vulkan/icd.d/virtio_icd.aarch64.json
de09d9126eb60a053c4496772282d4abaef6a8633b84d5ecb44a6b5503850def 4414 644 /Library/GPUBundles/XnuCpuMetal.bundle/Contents/_CodeSignature/CodeResources
53be8c208810b7c7cee4329b947db082bcda98e9436270e26559dfb7a90d41b7 598 644 /Library/LaunchDaemons/com.x1e.smc-enable.plist
77f44412174c350eac096d544b5ba7b7694c9c008acc60483e7ca52dbb4e2c67 860 644 /Library/LaunchDaemons/com.x1e.vt-encoderd.plist
cfd4fb8982fb3af5f8476096bb25f148cf06e83198ef4012569a93af94d23ac1 447 644 /Library/LaunchDaemons/local.yoga83ed.audio-awdl.plist
38fa1e3de870d29da70809e0513e04845bac5443806c415783d7303fba4035a7 568 644 /Library/LaunchDaemons/org.x1e.bluetool.plist
355542781690d33026598fc8f3ff0246d5b4e25bd7638c1c7ca114b114630c2a 612 644 /Library/LaunchDaemons/org.x1e.display-ready.plist
3bda990e8418a9abdf209480538f17cc557f62875ac44f54e065ee0cb50aa932 621 644 /Library/LaunchDaemons/org.x1e.dp0.plist
b20b9ac50ce93a2a1fa08a5269962f459ea8ad5a20ecc786ce1742e6bdec3c51 744 644 /Library/LaunchDaemons/org.x1e.wifi.supplicant.plist
5556fa684f96b203c330ba0bc2daddedeb5c358ff423b3d190e74ddfcde8b9ad 40760 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/adsp_dtbs.elf
0497f837f1d3b1788cbdb1fad665eea1e42fd5ad3a41fabffd421e5df7b9a1fc 21592504 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/qcadsp8380.mbn
4a2092ad3c3b01699c101de8b20deecf7abc7aa793499f1a26b8cdf74becb822 4607848 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/qcav1e8380.mbn
98ed054924440559b56388235faa279ae9f419cae467ad137f1f4fb53f9f253c 2990504 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/qccdsp8380.mbn
31a3143b19b809b1eac200630ad9b50d0893a4820ba9e2cc5a03c0796f592da9 12088 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/qcdxkmsuc8380.mbn
3456a15e01528c2ba2957ef2b78daefd875841b262dc02f0c3bb03c33cba657f 2306664 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/qcvss8380.mbn
b63feccfce62bcd4899c4ab4d96c78aa0817e2bcc7001933d468299a5f5b1d72 5321 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/8380_crd_ak991x_display.json
828e545c98d05ea0466b50f6339bb87af66888ff9d12e5d2e8c88cb5b0e82490 5323 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/8380_crd_ak991x_keyboard.json
dcc6f3ff57628bcaf20e9df5a900b2e878baf533a4a0c5454e9c21d62f33e247 6232 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/8380_crd_lsm6dsv_display.json
21bd7ebf90413caf33da4937791bdba2a2fee572256480f6c1e3b43dd420aacb 6232 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/8380_crd_lsm6dsv_keyboard.json
0a2263fc01dff69969db8fffd37b69562d1a6dcb16222ea950fe37b1ab369ca7 5874 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/8380_crd_tcs3408_0.json
ceb87f0c91646c90cb2e29c809b05b3a0f9e54588aed2608c34d80f8c21bf581 11521 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/8380_crd_tcs3430_0.json
642ffda991ff5b916957e7f713702ba5699e51158a955e35117d50c91dc58a74 6548 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/8380_crd_tmd2755.json
0c2b72fac8fd2bd510646034ffabd459eba31c482b14b27109a60228ace66d8f 534 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/8380_dynamic_sensors.json
8d1f74bb33e17f3a7278c8fbc192a5d8b56c12b7374cfd30ef9ebca81b8dcd9f 5334 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/8380_idp_ak991x_0.json
4183960d96add41ca395f120752249ad39bfc6ef62d0d02e31d102e3cc8f6b87 5334 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/8380_idp_ak991x_1.json
4a22385bb11e675b77d2c4892f9a661a4be470b688531c61ef6c607af9e7ff0f 6232 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/8380_idp_lsm6dsv_0.json
356647d8cf3c90da0ef07fe7aad5809c259e5fe0f12d1e45abf0e3bf9402a7fd 6232 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/8380_idp_lsm6dsv_1.json
19ee67194181eecb687e97e68e7aae66bc1dbe37ad6e9e99f0443d064296b48d 5874 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/8380_idp_tcs3408_0.json
c6b8f46baad1fc97035e78ecbee172e7dcd672f1300e1188faebfae1ca501ae7 11384 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/8380_idp_tcs3430_0.json
2640908174437b5f85267c6a0b0032422c0f2659fb5f528b5b074460aa2d4c7e 6548 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/8380_idp_tmd2755.json
206c9acbeb50bbbe2e719845f02f8cc81303bde475c2e5bc5743c6d588abaec5 152 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/8380_irq.json
e230be00e97dfeec5a5a30bb52eefec8e657505d3033f93d7687b9be5cb12ad3 4405 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/8380_lps22df_0.json
c62170fda96492eb4a455427e5a5b08454390b9d1503b294fe83108a68b40df6 374 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/8380_power_0.json
7728e9a630ece9d43e1e1d0064480ca8a8fd1553c3f706b83e49a0cf1f03eaca 236 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/8380_qsh_ble_0.json
136bfec6431653e0eb3d332f80ecdcf9c222fd2028609224bd2ee3b58f00ed88 907 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/ak991x_dri_0.json
e7861b69cbbb3ccca7fe50e31705c9fa612a29712d329e38364c27d14003e9ca 906 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/ak991x_dri_1.json
458a86d1317d49ae27f226b56587612cfb065f9b051dd21baaa9c406605e076a 5673 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/default_sensors.json
b66d38b219450c928a7a3519241fc745db157324f7b2b9deb93b4e5786208142 149 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/disable_mdsp_clients_cm.json
3e55200f669cccc368581f32dbe1f88db11bdebcb66793eed97f0f4ae5b9291f 1224 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/json.lst
6246e7219771aaba42e5b5523b5522f0ae05d3b2c282726309e1b499f72720e1 1828 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/lsm6dsv_0.json
75fd1420aea02584b4bfc1b56e01649cbbe84ec3fd2e946c4e6e7dbb220cdbbe 348 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/lsm6dsv_0_16g.json
1021087b09b1350f92169ffec295fb5d488a6b3fa442b92a5780e5bf1e3e2011 1829 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/lsm6dsv_1.json
607af47ef1ef8e0369c3940adc4a1a723ddcac685bebaae2fe5b99651091662f 341 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/lsm6dsv_1_16g.json
fe796e4dac0a06c43d1bfdeb4442ca7ff175f8d1f0a50213a1ab24b8eca33031 956 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/qsh_ble.json
eb55def2d4f2cdf5af37112bada641bc2888b110b22b967e32d87410f7a3f847 3137 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/qsh_camera.json
4877a45bb8b55af91360ccabb786e0f7a6f1f99befc5c3441d774d7ba16733c6 9053 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/qsh_camera_imx688_2.json
5d27692445125766bc9473c113a69d0281af3ad30e96500afd7d0d83e505885e 8341 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/qsh_camera_ov02c10_2.json
a8d9f12851a3ec4d165b14e5af3bd6a3295d253350e0c86113e556eb13af6913 7382 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/qsh_camera_ov08x_2.json
62dc2693a2732b9a218fbabc2a8fe0df5b9b07ea630ddb0f763a4a5103d3cd11 7361 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/qsh_camera_ov08x_3.json
00f3c8aa78b558b46f88f515d7b46cc074f17eb1857bbaa946fb703e42c09377 349 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_amd.json
845377e83766fb18a8a069b33e382de2a4fd5c07c6d58599d5a5e02aa60ebae6 215 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_amd_sw_disabled.json
d12b2e5a282087b4f95da20979957f750f3efc68b882f0feb1fd8a30e499683d 194 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_amd_sw_enabled.json
82c8c719599fd7797a1f5ef3eceb96c6881f190bb4cf73cb9320cadf233aa531 150 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_aont.json
2e98c8d23f91e9027250d6b4d9b8535ce3c8eca51eff158fc80303547a040beb 6015 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_ccd.json
1f6c658a5f5b0d015eb5338b873946a16293d854eaef299982dbaa1eefa71c2e 411 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_cm.json
3c527563d0780f94c882cecd558570fbf6c7694bff8dafe07b89e1d273b570d9 861 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_dae.json
7ef756cf81d3098c47c7417cce0ae0c5bcf32b33d7288bf7495b0c94b6c17ccf 886 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_device_orient.json
1551e24d562d1230d1c0dfce6fdb1a56ccf198dfa8bb35ee9bfb0f7ff50c94fd 6979 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_diag_filter.json
25ee2097b2d0a1d344bf5e78a6308d61dd42536959782980e8ff99169509125b 175 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_direct_channel.json
1fe69690c360992eaed95649645f927de754c7da8bbad022681936cec81b3771 806 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_distance_bound.json
84fb7b6957fcbd4d529011de34a530977dc76fa1c7e9e46b72b1b34768429ffd 595 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_dpc.json
abff095ee303385d7a11d823dc69177246d659f8fcae380beadda916f363048b 1390 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_fmv.json
bbb2102679f36dab331096dd37ab6777bbc5d714970594e38b12b5d610ae8019 852 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_geomag_rv.json
b8e9d0beb7c4fae47f31605b25fc6bfe2aef430463f22b75a65c336607e58405 571 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_gyro_cal.json
40a9a71cfdf8200645eda8983dfcb82fde8bbf045c5fed69ec7e7a0beb16d295 332 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_mag_cal.json
51ee9dd2da64c8e42e02a1c70b41d2a85e66c21c87ae34adffa47f059c523f7b 418 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_reg_config
e27c8e8599011adf3b9aa8f57f728cbc3eb0f9a8ebd1fc89b9feb6dc30e44b5d 518 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_rmd.json
809ba2e87c8c9fd1d977a208082109ec9b379c3580cbb7efb8087b056a711f17 472 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_rotv.json
28468923ac12909b9d456a5e8e84f5241d7ce7bb3fbe00a7f2b20846aa5776f2 86 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_sim.json
2469c44352c18fa54482c4ddfc3a8787ba5c71e2f1285c2a02c43e2232671f3b 991 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_smd.json
8b6164e26aa0965b87658c04db7f82d028a31cb22b481f3c595ed43cd18b8b36 457 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_tilt.json
affeff88576973da9cb4e2cb0ea71702c64f77dcd37d7ce5eaee69e2f93638b5 217 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_tilt_sw_disabled.json
945ea43a9960a9a062c87e803d0890256b5d3051ca55db364326916597a7e0f5 197 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_tilt_sw_enabled.json
c5169bb60b708e31cad310644fab91b67a07c0408b8df90260d2eb666d51e149 1277 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_tilt_to_wake.json
8916eb3032ac5d1c36fa0074607cf814ad52ab3074ead6ab9194f5d0ee169f53 453 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/sns_transport_ppe.json
6bbab2e06e646a944751196f6d4f89e14821aa514e7c6307d855923724dc1b9c 907 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/stm_lid_angle.json
16898216a036690155c69533b52c436acfdfbd0c2863a357cd1b1bdd849bd344 1051 644 /private/var/firmware/qcom/x1e80100/LENOVO/83ED/sensors/tmd2755.json
ff8f165da4209aa6a851d59134e3df0f1eba7ec11ecedff96de94ce426538f98 35488 755 /usr/local/libexec/x1e-absentd
0943eb575a3a04be5cf76f88ccccda327ea5d1c7c74097f355cdf9cb88f26be9 35648 755 /usr/local/libexec/x1e-bluetool
062673b6aaa4e42b6c4d1e2c2e240d647fde1734d3720eb45ab9d3e24eb7797a 1350 755 /usr/local/libexec/x1e-display-ready.sh
ef73d4cb4b449b14e01ea0c21ae28c507cc36b937be72c05d7ef6c12b4a1511d 34112 755 /usr/local/libexec/x1e-dp0d
437c245fbddbc1efda637ecb1775fe03d9dc04389aab8d5ac3d7146cae670d95 562 755 /usr/local/libexec/x1e-smc-boot.sh
247c002fb14ad3c0b9f3fffa838faaa42d76a7ec0b7d36089cfe5df46430b155 554416 755 /usr/local/libexec/x1e-vt-encoderd
58f0143fa5444f467922cf4a65154b478ff09ce486f9a62f1108d1c14f49d6fe 818640 755 /usr/local/libexec/x1e-wpa_supplicant
c345a5bf24eb2e357ea3765e187e0537e916d3991b6fedb0e5a1bbec215c80c6 7394 755 /usr/local/libexec/yoga83ed-audio-awdl
FILES
expect fixed "$count" 113
echo 'Selected diagnostic reports from this boot (counts only)'
export ACTIVE_BOOT="$(sysctl -n kern.bootsessionuuid 2>/dev/null || :)"
if [ -n "$ACTIVE_BOOT" ]; then
  /usr/bin/perl -MJSON::PP -e '
    use strict;
    my (%n,$unread);
    for my $d (@ARGV) {
      opendir(my $dh,$d) or next;
      while(my $f=readdir($dh)) {
        next unless $f=~/^(sirittsd|axassetsd|SiriPreferenceExtension|WindowServer|watchdogd|locationd|Photos|Safari|Weather|Finder|Dock|loginwindow)-[0-9]{4}.*[.]ips$/;
        my $name=$1;
        my $p=$d."/".$f;
        next if -l $p;
        if((-s $p)>12500000) {$unread++; next}
        open(my $fh,"<",$p) or do {$unread++;next};
        my $skip=<$fh>; local $/; my $b=<$fh>; close($fh);
        my $j=eval{decode_json($b)};
        if(!$j || !$j->{bootSessionUUID}) {$unread++; next}
        $n{$name}++ if uc($j->{bootSessionUUID}) eq uc($ENV{ACTIVE_BOOT});
      }
    }
    for (sort keys %n){print "REPORT $_ $n{$_}\n";}
    if($unread){print "Unclassified reports $unread\n";}
    exit((keys %n || $unread) ? 1 : 0);
  ' /Library/Logs/DiagnosticReports "$HOME/Library/Logs/DiagnosticReports" /Library/Logs/DiagnosticReports/Retired "$HOME/Library/Logs/DiagnosticReports/Retired" || bad 'Review reports above'
else
  bad 'boot identity unavailable'
fi
echo "Check items with differences or missing data: $issues"
echo 'Second Yoga only. No power-off, peripherals, camera, user content or stress tests.'
[ "$issues" -eq 0 ] || exit 2
