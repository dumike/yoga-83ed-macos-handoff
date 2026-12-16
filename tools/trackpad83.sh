#!/bin/bash
# Read-only check for a logged-in user on Yoga 83ED. Does not generate input events.
export LC_ALL=C PATH=/usr/bin:/bin:/usr/sbin:/sbin
set -u
if [ "$(id -u)" != "$(stat -f %u /dev/console)" ]; then
    echo 'Run as the desktop user without sudo.' >&2
    exit 1
fi

printf 'tapBehavior (host) %s\n' "$(defaults -currentHost read -g com.apple.mouse.tapBehavior 2>/dev/null || echo unknown)"
for domain in com.apple.AppleMultitouchTrackpad com.apple.driver.AppleBluetoothMultitouch.trackpad; do
    echo "$domain"
    defaults read "$domain" 2>/dev/null |
        grep -E '^[[:space:]]+(Clicking|Dragging|DragLock|TrackpadThreeFingerDrag|Trackpad(Three|Four)Finger(Horiz|Vert)SwipeGesture) = [0-9]+;$' ||
        echo '    unavailable'
done

# Ignore capabilities and factory defaults. Select preferences of the live I2C device.
echo 'I2C MultitouchPreferences'
ioreg -l -r -w0 -c SnapI2CHIDMultitouch 2>/dev/null | awk '
    /"MultitouchPreferences" = / {
        sub(/^.*"MultitouchPreferences" = /, "")
        gsub(/[{}"[:space:]]/, "")
        n=split($0, parts, ",")
        for (i=1; i<=n; i++) {
            if (parts[i] ~ /^(Clicking|Dragging|DragLock|TrackpadThreeFingerDrag|Trackpad(Three|Four)Finger(Horiz|Vert)SwipeGesture)=(Yes|No|[0-9]+)$/) {
                print "    " parts[i]
                seen++
            }
        }
    }
    END { if (!seen) print "    unavailable" }
'

# The saved Spaces layout is OS-specific. Report counts only, with no identifiers or titles.
/usr/bin/osascript -l JavaScript <<'JS'
ObjC.import('Foundation')
function counts() {
    var prefs = $.NSUserDefaults.alloc.initWithSuiteName('com.apple.spaces')
    var config = prefs.objectForKey('SpacesDisplayConfiguration')
    if (!config || config.isNil()) return 'unknown'
    var data = ObjC.deepUnwrap(config)
    var monitors = (data['Management Data'] || {}).Monitors || data.Monitors
    if (!Array.isArray(monitors) || !monitors.length) return 'unknown'
    return monitors.map(function(m) {
        return Array.isArray(m.Spaces) && m.Spaces.length ? m.Spaces.length : 'unknown'
    }).join(', ')
}
try { console.log('Saved Spaces per display', counts()) }
catch (e) { console.log('Saved Spaces per display unknown') }
JS
