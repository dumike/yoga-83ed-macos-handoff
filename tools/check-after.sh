set -eu
export LC_ALL=C
sysctl hw.memsize hw.memsize_usable hw.pagesize hw.ncpu
sysctl -n kern.boottime|cut -d, -f1
sysctl -n kern.bootargs | shasum -a 256|cut -c1-64
sysctl -n kern.bootargs | perl -ne 'my @s=grep { /^(?:memory-outside|mem|memsize|maxmem|dram-size|physBase|ram-size)(?:=|$)/ } split; print "memory-args ",scalar @s,"\n";'
sysctl -aN|grep -Ei 'outside_memory|memory_outside|memsize|dram_base|phys_base' || :
ioreg -p IODeviceTree -n chosen -r -d1 -lw0 | /usr/bin/perl -ne 'if(/"(dram-base|dram-size|darwinboot-memory-size|darwinboot-memory-base|phys-base)" = <([0-9a-f]{16})>/){printf "%s 0x%x\n",$1,unpack("Q<",pack("H*",$2));}
elsif(/"(darwinboot-memory-outside|darwinboot-memory-outside-kept|darwinboot-memory-excluded)" = <([0-9a-f]+)>/){my ($k,$d)=($1,$2);my @t=unpack("Q<*",pack("H*",$d));my $ix=0;die if @t%2;while(@t){my ($a,$n)=splice(@t,0,2);printf "%s %d 0x%x 0x%x\n",$k,$ix++,$a,$n;}}
elsif(/"([a-z0-9-]*(?:darwinboot|phys-base|memory-base|dram-base)[a-z0-9-]*)" = /){print "field $1\n"}'
ioreg -p IODeviceTree -n memory-map -r -d1 -lw0|perl -ne 'if (/"(BootArgs|BootKC|Kernel-|KernelCache|Kernel|BootLoaderTrustCache|TrustCache|GPUAddon|GpuAddon|DeviceTree|Driver-)[A-Za-z0-9_.-]*" = <([0-9a-f]{32})>/){my $f=$1;my ($a,$b)=unpack("Q<Q<",pack("H*",$2));printf "%s 0x%x 0x%x\n",$f,$a,$b}'

sysctl -n kern.uuid |grep -iE '^[a-f0-9-]{36}$' || :
sysctl hw.l1icachesize hw.l1dcachesize hw.l2cachesize
sysctl vm.swapusage kern.memorystatus_vm_pressure_level 2>/dev/null || :
vm_stat |grep -E 'Pages (free|active|wired)|Pageouts|Swapins|Swapouts'
df -h /System/Volumes/Data|tail -1|awk '{print "APFS-data",$2,$4}'
pmset -g batt|sed -E 's/\(id=[^)]*\)//'|head -2
ifconfig awdl0 2>/dev/null |grep -E -o 'mtu [0-9]+|status: [a-z]+' || :
/usr/bin/osascript -l JavaScript -e "ObjC.import('AppKit');console.log('display '+ObjC.unwrap($.NSScreen.mainScreen.colorSpace.localizedName))" || :
defaults read com.apple.photos.shareddefaults IPXDefaultViewFullHDR || :
launchctl print system/local.yoga83ed.audio-awdl 2>/dev/null |grep -E 'state =|last exit code|runs ='|head || :
find "$HOME/Library/Logs/DiagnosticReports" -maxdepth 1 -name 'Photos*.ips' |wc -l