# Local diagnostics only. Emit labels and counters, never raw unified log messages.
export LC_ALL=C
[ "$(sysctl -n hw.tbfrequency)" = 24000000 ] || { echo "Expected 24 MHz timebase" >&2; exit 1; }
/usr/bin/log show --last boot --style ndjson --info --predicate '(process == "airportd" OR process == "configd" OR process == "x1e-wpa_supplicant" OR process == "loginwindow" OR process == "WiFiAgent" OR process == "timed") AND (eventMessage CONTAINS[c] "CTRL-EVENT-" OR eventMessage CONTAINS[c] "join" OR eventMessage CONTAINS[c] "assoc" OR eventMessage CONTAINS[c] "authenticat" OR eventMessage CONTAINS[c] "private mac" OR eventMessage CONTAINS[c] "timeout=" OR eventMessage CONTAINS[c] "en0" OR eventMessage CONTAINS[c] "link active" OR eventMessage CONTAINS[c] "setting system time")' 2>/dev/null|perl -MJSON::PP -ne '
my $o=eval{decode_json($_)};next unless $o&&$o->{eventMessage};
my $t=$o->{machTimestamp}/24000000;my $s=$o->{eventMessage};my $p=$o->{processImagePath};$p=~s!.*/!!;
if($p eq "x1e-wpa_supplicant"){
 my ($k)=$s=~/(Trying to authenticate|Trying to associate|Associated with|CTRL-EVENT-CONNECTED|CTRL-EVENT-DISCONNECTED|Failed to|Could not associate)/i;
 if($k){my ($why)=$s=~/\breason=(\d{1,5})\b/;
 printf "%.2f supplicant %s%s\n",$t,$k,defined($why)?" reason=$why":"";}next;
}
if($p eq "airportd" || $p eq "configd" || $p eq "timed"){
 for my $k ("Auto-join STARTED","Auto-join COMPLETED","Found matching network","timeout=10","PRIVATE MAC:.*returned error","link active","set networkID","link status","en0.*IPv4","setting system time","Auto-join cancelled","user logged in","Joining network","user selected","manual join","Retrying join","Trying to associate","Timed out","private mac address being used","Auto-join request","auto-join retry"){
 next unless $s=~/$k/i; my @x=$s=~/((?:err(?:or)?|status|code|wait|timeout|duration|reason)[ =:]+-?\d{1,6}|\b\d{1,6}ms\b)/gi;next if $counts{$k}++>3;
 printf "%.2f %s %s %s\n",$t,$p,$k,join(" ",@x);
 }}
'