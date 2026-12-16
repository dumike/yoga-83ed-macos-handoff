export LC_ALL=C
sysctl -b debug.x1e_wifi_awdl_stats 2>/dev/null | tr '\000' '\n' | awk '
    NR==1 {for (i=1;i<=NF;i++) {if ($i=="started=1") s=1; if ($i=="attached=1") a=1}}
    END {print (s && a) ? "AWDL started=1 attached=1" : "WARNING AWDL not confirmed"}
'
sysctl -n debug.x1e_wifi_awdl_dp_mode debug.x1e_wifi_awdl_mtu debug.x1e_fastrpc_start |paste -sd , -
sysctl -n debug.x1e_audio_status | grep -Eo '^mode=[0-9]+ st=[0-9]+ err=-?[0-9]+|spk\(ok=[0-9]|mic\(ok=[0-9]|periodErr=[0-9]+'
sysctl -n debug.x1e_sns_status |grep -oE '^act=[0-9]+ req=[0-9]+ respOk=[0-9]+ respErr=[0-9]+|color=[0-9]|alsEv=[0-9]+'
sysctl -n debug.x1e_als_status |grep -oE '^up=[0-9]+ src=[a-z0-9_]+ reports=[0-9]+'
sysctl -n debug.x1e_adsp_pas_status |grep -oE '^st=[0-9]+ run=[0-9]+ err=-?[0-9]+'
launchctl print system/local.yoga83ed.audio-awdl 2>/dev/null |grep -E 'state =|last exit code|runs ='|head || :
/sbin/dmesg 2>/dev/null |grep -Eio 'memory outside the span: [0-9]+ pages adopted, [0-9]+ refused' || :
sysctl -aN|grep -Ei 'x1e_.*klog|klog.*x1e' |head -5
/usr/bin/log show --last 12m --style compact --predicate 'process == "kernel" AND eventMessage CONTAINS "memory outside the span"' 2>/dev/null |grep -oE 'memory outside the span: [0-9]+ pages adopted, [0-9]+ refused'|tail -3
sysctl -n debug.x1e_als_status |grep -oE '^up=[0-9]+ src=[a-z0-9_]+ reports=[0-9]+'
