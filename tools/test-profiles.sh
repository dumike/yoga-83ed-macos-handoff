#!/bin/bash
# Read the wrapper as data. Exercise only the profile and health predicates with fake I/O.
set -eu
export PATH=/usr/bin:/bin:/usr/sbin:/sbin LC_ALL=C
cd "$(dirname "$0")/.."
file=macos/yoga83ed-audio-awdl
[ "$(if command -v shasum >/dev/null;then shasum -a 256 "$file";else sha256sum "$file";fi | cut -d' ' -f1)" = 8e12eb64802d752931f438347f1307090e8351684a29484f12fda3060ed9e5b3 ]
profile=$(sed -n '/^case "\$(sysctl -n kern.bootargs/,/^esac/p' "$file")
wd=$(sed -n '/^guards_clear()/,/^fi$/p' "$file")
awdl=$(sed -n '/^awdl_up()/,/^awdl_result=0/p' "$file")
[ -n "$wd" ] && [ -n "$profile" ] && [ -n "$awdl" ] || exit 90
fail(){ exit "$1"; }
shasum(){ cat >/dev/null;echo "$digest  -"; }
sleep(){ delay=$((delay+1)); }
sysctl(){
  case "$*" in
   '-n kern.bootargs') echo mock ;;
   '-b debug.x1e_wifi_awdl_stats') printf 'started=%s attached=%s power=1\n\000' "$started" "$attached";;
   '-w debug.x1e_wifi_awdl_dp_mode=4') mode=4 ;;
   *) exit 91 ;;
  esac
}
ifconfig(){ echo 'status: inactive'; }
readval(){
 case "$1" in
  boot_wdog) if [ "$delay" -lt "$release" ];then echo 1;else echo 0;fi ;;
  hb_wdog) echo "$hb" ;;
  hw_wdog) echo 0 ;;
  wifi_awdl_dp_mode) echo "$mode";;
  wifi_awdl_mtu) echo "$mtu";;
  fastrpc_start) echo 0 ;;
  *) exit 92;;
 esac
}
panel=f5ebbdfe6efe17c86cd4df1286964ccca30ce250a619c45f55cac7c28869d65d
dp=3c32edf03ce032b7bfff671c06b27dad36a39f74f07f8f35eb73a71707718902
testwd(){
 local digest=$1 release=$2 hb=$3 delay=0 rc=0
 (eval "$profile";eval "$wd"; [ "$delay" = "$4" ] && [ "$display" = "$5" ] || exit 93) || rc=$?
 [ "$rc" = "$6" ] || exit 94
}
testwd "$panel" 0 0 0 panel 0
testwd "$dp" 0 0 0 dp 0
testwd "$dp" 15 0 15 dp 0
testwd "$dp" 105 0 105 dp 0
testwd "$dp" 106 0 0 dp 11
testwd "$dp" 0 1 0 dp 11
testwd xx 0 0 0 none 4
eval "$awdl"
testaw(){
 local started=$1 attached=$2 mode=$3 mtu=$4 rc=0
 check_awdl || rc=$?
 [ "$rc" = "$5" ] || exit 95
}
testaw 1 1 4 1500 0
testaw 0 0 4 1500 47
testaw 0 1 4 1500 47
testaw 1 0 4 1500 47
testaw 1 10 4 1500 47
testaw 1 1 1 1500 0
testaw 1 1 4 1400 45
testaw 1 1 3 1500 44
echo 'PASS 7 display/guard cases + 8 AWDL cases'
