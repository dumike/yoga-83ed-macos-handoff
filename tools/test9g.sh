set -eu
export LC_ALL=C
[ "$(sysctl -n hw.memsize_usable)" -gt 30064771072 ]
[ "$(sysctl -n hw.pagesize)" -eq 4096 ]
sysctl vm.swapusage
/usr/bin/perl -MDigest::SHA=sha256 -e '
use warnings;use strict; $|=1;
my $chunks=9*1024; my @a;
sub freepages{
 my $s=qx{/usr/bin/vm_stat};
 die "free unknown" unless $s=~/Pages free:\s+(\d+)/;
 return $1*4096;
}
die "not enough free RAM" unless freepages()>15*1024**3;
sub chunk {
 my $k=shift;
 my $block=sha256(pack("Q<",$k)."Y83ED") x 128;
 my $s=$block x 256;
 for(my $i=0;$i<256;$i++){substr($s,4096*$i,8,pack("Q<",256*$k+$i));}
 return $s;
}
for(my $i=0;$i<$chunks;$i++){
 if($i%512==0){die "memory low" if freepages() < 5*1024**3;}
 push @a,chunk($i);
}
print "allocated ",scalar(@a)," MiB in one process, ",scalar(@a)*256," page tags\n";
my $rss=qx{/bin/ps -p $$ -o rss=};$rss=~s/\s+//g; print "rss_kib $rss\n";
for(my $i=$chunks-1;$i>=0;$i--){die "check failed at $i" if $a[$i] ne chunk($i);}
print "verified ",scalar(@a)*1048576," bytes against regenerated blocks\n";'
sysctl vm.swapusage
vm_stat |grep -E 'Pages (free|wired)|Swapins|Swapouts'