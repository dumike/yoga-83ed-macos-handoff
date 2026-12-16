#!/bin/bash
set -eo pipefail
export PATH=/usr/bin:/bin:/usr/sbin:/sbin LC_ALL=C
[ "$(sysctl -n hw.tbfrequency)" = 24000000 ] || exit 1
/usr/bin/log show --last boot --style ndjson --info --predicate '( (process == "wifip2pd" AND (eventMessage CONTAINS[c] "awdl" OR eventMessage CONTAINS[c] "BindToInterface")) OR (process == "airportd" AND (eventMessage CONTAINS[c] "join" OR eventMessage CONTAINS[c] "Found matching network" OR eventMessage CONTAINS[c] "private mac" OR eventMessage CONTAINS[c] "suspend AWDL" OR eventMessage CONTAINS[c] "disassoc" OR eventMessage CONTAINS[c] "link active")) OR (process == "configd" AND (eventMessage CONTAINS[c] "en0" OR eventMessage CONTAINS[c] "link active")) OR (process == "x1e-wpa_supplicant" AND (eventMessage CONTAINS[c] "Trying to" OR eventMessage CONTAINS[c] "CTRL-EVENT-" OR eventMessage CONTAINS[c] "Associated with")) OR ((processImagePath ENDSWITH "kernel.development" OR process == "kernel") AND (eventMessage CONTAINS "wifi-awdl:" OR eventMessage CONTAINS "awdl0:" OR eventMessage CONTAINS "awdl0 (" OR eventMessage CONTAINS "NW_CONTROL_JOIN_REQUEST" OR eventMessage CONTAINS "a80211: join request" OR eventMessage CONTAINS "attach to en0" OR eventMessage CONTAINS "attached to en0" OR eventMessage CONTAINS "adopted, 0 refused")) )' | /usr/bin/perl -MJSON::PP -ne '
my $o=eval{decode_json($_)};next unless $o&&$o->{eventMessage}&&$o->{machTimestamp};my $t=$o->{machTimestamp}/24000000;my $s=$o->{eventMessage};my $p=$o->{processImagePath};$p=~s!.*/!!;my $f=$o->{formatString}//"";my $cat=$o->{category}//"";my $id=$o->{threadID}//0;
my $kind = "";
if ($p eq "x1e-wpa_supplicant") {
 $kind= $s=~/Trying to authenticate/i ? "auth.begin" : $s=~/Trying to associate/i ? "assoc.begin" : $s=~/CTRL-EVENT-CONNECTED/i ? "connected" : $s=~/CTRL-EVENT-DISCONNECTED/i ? "disconnected" : $s=~/Associated with/i ? "assoc.ok" : "";
 if($kind eq "disconnected" && $s=~/\breason=(\d+)\b/){$kind.=".reason".$1;}
}elsif($p eq "wifip2pd"){
 $kind=$s=~/Timed out while waiting for interface AWDL/i?"awdl.timeout":$s=~/there is no AWDL interface/i?"awdl.missing":$s=~/BindToInterface.*(?:configured|fail|error)/i?"awdl.bind.fail":$s=~/(found|add|register|start).*interface.*awdl/i?"awdl.discovery":"";
}elsif($p eq "airportd"){
 $kind=$s=~/Found matching network/i?"match":$s=~/Joining network/i?"join.begin":$s=~/PRIVATE MAC:.*returned error/i?"addr.error":$s=~/SUSPEND AWDL.*Assoc/i?"awdl.suspend":$s=~/auto-join STARTED/i?"auto.begin":$s=~/auto-join COMPLETED/i?"auto.end":$s=~/link active/i?"link.active":"";
}elsif($p eq "configd"){
 $kind=$s=~/en0.*link active/i?"link.active":$s=~/en0.*IPv4/i?"ipv4.event":"";
}else{
 $kind=$s=~/awdl0: no ctl|controller not ready|attach to awdl0 failed/i?"awdl.driver.fail":$s=~/wifi-awdl:.*(?:started|attached|starting)/i?"awdl.driver.up":$s=~/awdl0 \(.*published/i?"awdl.published":$s=~/attach(?:ed)? to en0/i?"main.attached":$s=~/a80211: join request/i?"join.driver":$s=~/NW_CONTROL_JOIN_REQUEST/i?"join.sent":$s=~/adopted, 0 refused/i?"memory.ok":"";
}
if($kind && ($count{$kind}++ < 12 || $kind=~/^(?:connected|disconnected|awdl\.timeout|auth\.begin|join\.begin)/)){
printf "%.5f %s %s\n",$t,$p,$kind;
} $records++;
END {if (!$records) {die "No usable logs\n";} print "Count AWDL timeout ", 0+($count{"awdl.timeout"}//0),"\n";}

' | sort -n
