#!/bin/bash
# Read-only session check for Yoga 83ED, macOS 27.3 (26C60).
# Run as the logged-in user. No sudo, uploads, network probes or settings changes.
# Matching boot arguments do not identify which kernel file was selected.
export LC_ALL=C PATH=/usr/bin:/bin:/usr/sbin:/sbin
set -u
val() { sysctl -n "$1" 2>/dev/null || printf 'unknown'; }
printf 'macOS build %s   CPU %s   memory bytes %s\n' "$(val kern.osversion)" "$(val hw.ncpu)" "$(val hw.memsize)"
check_only=0
helper=/usr/local/libexec/yoga83ed-audio-awdl
if [ "$#" -ne 0 ]; then
    if [ "$#" -ne 2 ] || [ "$1" != --check-audio-script ]; then
        echo 'Usage: bash tools/desktop83.sh [--check-audio-script PATH]' >&2
        exit 2
    fi
    check_only=1
    helper=$2
fi
# Read as data only. The running kernel supplies the exact line, including its LF.
set -o pipefail
digest=$(sysctl -n kern.bootargs | shasum -a 256 | cut -d' ' -f1) || exit 3
case "$digest" in
    990c52ca466a0a3a325d4a4702fb77b9fed693d475cb673f0291227f05c9fe2e) profile=26C60-shutdown-90 ;;
    f4260a6f234d586b95a9f2db05bcae6d0f457af0cfff597acaa95c438d7fbd14) profile=26C60-migration ;;
    f5ebbdfe6efe17c86cd4df1286964ccca30ce250a619c45f55cac7c28869d65d) profile=author-internal-90 ;;
    3c32edf03ce032b7bfff671c06b27dad36a39f74f07f8f35eb73a71707718902) profile=author-dp-90 ;;
    *) profile=other ;;
esac
printf 'Argument set %s (kernel file not inferred)\n' "$profile"
expected=c345a5bf24eb2e357ea3765e187e0537e916d3991b6fedb0e5a1bbec215c80c6
preflight=1
if [ "$(val kern.osversion)" != 26C60 ] || [ "$(val hw.model)" != Mac17,11 ]; then
    echo 'STOP unexpected system build or model'
elif [ ! -f "$helper" ] || [ -L "$helper" ] || [ ! -r "$helper" ]; then
    echo 'STOP missing or unreadable audio script or symlink'
elif [ "$(shasum -a 256 < "$helper" | cut -c1-64)" != "$expected" ]; then
    echo 'STOP previous or unknown script. Check the installed version and use the verified kit.'
elif [ "$profile" = other ] || ! grep -Fq -- "    $digest) display=" < "$helper"; then
    echo 'STOP profile excluded (expected on CPU recovery). Do not bypass the guard.'
else
    echo 'OK audio script and effective arguments match (hardware not tested)'
    preflight=0
fi
if [ "$check_only" = 1 ]; then exit "$preflight"; fi
set +o pipefail
launchctl print system/local.yoga83ed.audio-awdl 2>/dev/null |grep -E '^[[:space:]]*(state|last exit code|runs) =' || :
radio=$(sysctl -b debug.x1e_wifi_awdl_stats 2>/dev/null |tr '\000' '\n'|head -1)
if [[ " $radio " == *" started=1 "* && " $radio " == *" attached=1 "* ]]; then
    echo 'AWDL started=1 attached=1 (AirDrop transfer untested)'
else
    echo 'WARNING AWDL attachment not confirmed, check the kernel log'
fi
printf 'AWDL mode %s MTU %s\n' "$(val debug.x1e_wifi_awdl_dp_mode)" "$(val debug.x1e_wifi_awdl_mtu)"
if ipconfig getifaddr en0 >/dev/null 2>&1;then echo 'en0 IPv4 yes'; else echo 'en0 IPv4 not observed';fi
printf 'Kernel build UUID %s\n' "$(val kern.uuid)"
for item in audio sns als fastrpc vpu;do
    result=$(val "debug.x1e_${item}_status" | awk '{for(i=1;i<=NF;i++){split($i,v,"=");if(v[1] ~ /^(st|err|periodErr|req|respOk|respErr|act|reports|alsEv|roCopy|roFree|roErr|up|sysErr|rst|spk\(ok|mic\(ok)$/ && match(v[2],/^-?[0-9]+/) && !seen[v[1]]++){k=v[1];sub(/\(ok/,"_ok",k);printf " %s=%s",k,substr(v[2],1,RLENGTH)}}}')
    printf '%s%s\n' "$item" "${result:- unknown}"
done
verified=0
for prod in a068 756e6b6e; do
    case "$prod" in
        a068) expected=eb087f20470478ee8340f6045874d366470d9572f2937c0349c4101ce51c974b ;;
        756e6b6e) expected=1fd9a0ee02f5856a4137787b389c73d0ead09dac6584f577c768515667aa1319 ;;
    esac
    for ext in '' .plist; do
        f="/Library/Displays/Contents/Resources/Overrides/DisplayVendorID-610/DisplayProductID-$prod$ext"
        if [ -r "$f" ] && [ ! -L "$f" ] && [ "$(stat -f '%u:%g:%Lp' "$f")" = 0:0:644 ] &&
           [ "$(shasum -a 256 "$f" | cut -d' ' -f1)" = "$expected" ]; then
            verified=$((verified+1))
        fi
    done
done
printf 'Verified display override files %s/4\n' "$verified"
/usr/bin/osascript -l JavaScript <<'EOJS' 2>&1
ObjC.import('AppKit')
ObjC.import('CoreGraphics')
var d=$.CGMainDisplayID(), s=$.NSScreen.mainScreen, m=$.CGDisplayCopyDisplayMode(d);
function brief(m) { return [$.CGDisplayModeGetWidth(m),$.CGDisplayModeGetHeight(m),$.CGDisplayModeGetPixelWidth(m),$.CGDisplayModeGetPixelHeight(m),Math.round($.CGDisplayModeGetRefreshRate(m))].join(' '); }
if (!$.CGDisplayIsBuiltin(d)) throw new Error("Select the internal panel as the main display before checking presets.")
console.log("mode",brief(m),"scale",s.backingScaleFactor,"sRGB",/sRGB/.test(ObjC.unwrap(s.colorSpace.localizedName)))
EOJS
/usr/bin/osascript -l JavaScript <<'EOJS' 2>&1
ObjC.import('AppKit')
ObjC.import('CoreGraphics')
ObjC.bindFunction('CGDisplayCopyAllDisplayModes', ['id',['uint32_t','id']])
var keyname="",raw=$.kCGDisplayShowDuplicateLowResolutionModes;
for(var n=0;n<$.CFStringGetLength(raw);n++){keyname+=String.fromCharCode($.CFStringGetCharacterAtIndex(raw,n))}

var dict={};dict[keyname]=true;
if (!$.CGDisplayIsBuiltin($.CGMainDisplayID())) throw new Error("Main display is external.")
var d=$.CGMainDisplayID(), ar=$.CGDisplayCopyAllDisplayModes(d,$(dict)), n=ar.count, hi={},all={};
console.log('count',n)
for (var key of ['Width','Height','PixelWidth','PixelHeight'])ObjC.bindFunction('CGDisplayModeGet'+key,['size_t',['id']])
ObjC.bindFunction('CGDisplayModeGetRefreshRate',['double',['id']])
var modes90 = {}
for (var j = 0; j < n; j++) {
    var m = ar.objectAtIndex(j)
    var w = $.CGDisplayModeGetWidth(m), h = $.CGDisplayModeGetHeight(m)
    var pw = $.CGDisplayModeGetPixelWidth(m), ph = $.CGDisplayModeGetPixelHeight(m)
    if (w * 2 == pw && h * 2 == ph) {
        var hz = Math.round($.CGDisplayModeGetRefreshRate(m))
        hi[w + 'x' + h] = true
        if (hz == 90) modes90[w + 'x' + h] = true
    }
    all[w + 'x' + h] = true
}
console.log('unique',Object.keys(all).length,'HiDPI',Object.keys(hi).length,Object.keys(hi).join(' '))
var wanted='1920x1200 1680x1050 1472x920 1280x800 1152x720 1792x1120 1600x1000 1344x840 1024x640'.split(' ');
var missing=wanted.filter(function(mode){return !modes90[mode]});
console.log('Matched 2x 90Hz presets',(9-missing.length)+'/9', 'absent', missing.join(' ')||'none');
EOJS
