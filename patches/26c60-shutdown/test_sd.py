"""Check the exact policy and actual watchdog body with a non-hardware mock."""
import subprocess,re
from pathlib import Path
import tempfile
tmp=tempfile.TemporaryDirectory()
root=Path('build/xnu-x1e/xnu')
orig=Path(tmp.name)
subprocess.run(['git','apply','--check','--reverse',str(Path(__file__).with_name('shutdown.patch').resolve())],check=True)
import shutil
for fp in ['vfs/vfs_subr.c','vfs/vfs_syscalls.c','kern/kern_shutdown.c','../osfmk/arm/arm_init.c']:
 src=(root/'bsd'/fp).resolve().relative_to(Path.cwd()); (orig/src).parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,orig/src)
subprocess.run(['git','apply','--reverse',str(Path(__file__).with_name('shutdown.patch').resolve())],cwd=orig,check=True)
arm=(root/'osfmk/arm/arm_init.c').read_text()
bsd=(root/'bsd/kern/kern_shutdown.c').read_text()
vfs=(root/'bsd/vfs/vfs_subr.c').read_text()
calls=(root/'bsd/vfs/vfs_syscalls.c').read_text()
def between(src,a,b):
 i=src.index(a)
 return src[i:src.index(b,i)]
assert bsd.index('x1e_drained = howto')>bsd.index('vfs_unmountall(FALSE)')>bsd.index('vfs_unmountall(TRUE)')>bsd.index('x1e_reboot_arm_watchdog();')
assert bsd.index('x1e_sd_set_clean_halt();')>bsd.index('if (!OSCompareAndSwap(0, 1, &final_shutdown_stage))')
for f in ('vfs/vfs_subr.c','vfs/vfs_syscalls.c','kern/kern_shutdown.c'):
 s=(root/'bsd'/f).read_text()
 old=(orig/root/'bsd'/f).read_text()
 for pattern in ['msleep(', 'lck_rw_lock_exclusive(', 'VFS_SYNC(', 'VFS_UNMOUNT(', 'mount_iterdrain(', 'vflush(', 'vnode_drain(', 'sync((', 'count_busy_buffers(', 'vfs_unmountall(', 'vnode_reclaim_internal(']:
  assert [x for x in s.splitlines() if pattern in x]==[x for x in old.splitlines() if pattern in x],(f,pattern)
c=r'''
#include <stdint.h>
#include <string.h>
#include <assert.h>
#define RB_HALT 8
#define HOST_REBOOT_HALT 1
#define __unused
typedef void *thread_call_param_t;
typedef void *thread_t;
typedef void *thread_call_t;
static void *self;
static void *current_thread(void){return self;}
static int vfs_unmountall_finished,x1e_sd_unmounted_ok,action;
static int mock(unsigned int type){action=type;return 0;}
static int (*PE_halt_restart)(unsigned int)=mock;
#define printf(...) ((void)0)
'''
c+=between(arm,'#define X1E_PE_RESTART_CPU','void\nx1e_reboot_arm_watchdog(void)')
c+=between(vfs,'int\nx1e_sd_all_unmounted(void)','\n#endif')
c+='''
int main(void) {
 int trials=0;
 int t=0,other=0;
 x1e_sd_thread=self=&t;
 x1e_sd_phase("vflush");x1e_sd_waiting("vnode-iocount");
 self=&other;
 x1e_sd_phase("other");x1e_sd_waiting("wrong");
 assert(!strcmp(x1e_sd_step,"vflush") && !strcmp(x1e_sd_wait,"vnode-iocount"));
 for(int howto=0;howto<256;howto++)for(int m=0;m<64;m++){
 int mounts=m&1, nbusy=m&2, hostboot_option=!!(m&4);
 vfs_unmountall_finished=!!(m&8);
 struct {int u_errs;} ui = {m&16};
 int final=m&32;
 x1e_sd_clean_halt=0;
 int x1e_drained=0;
 action=-1;
 '''+re.search('x1e_sd_unmounted_ok = .*?;',vfs)[0]+'\n'+re.search('x1e_drained = howto.*?;',bsd)[0]+'''
 if(final) {
 '''+between(bsd,'if (x1e_drained &&','x1e_reboot_mark("host_reboot");')+'''
 }
 x1e_shutdown_wd_cb(0,0);
 assert(action==((howto==8 && m==44)?0:1));
 trials++;
 }
 return trials!=16384;
}
'''
Path(tmp.name+'/check46.c').write_text(c)
subprocess.run(['gcc','-std=c11','-Wall','-O2','-o',tmp.name+'/check46',tmp.name+'/check46.c'], check=True)
subprocess.run([tmp.name+'/check46'],check=True)
print('16384 combinations OK, no halt in any incomplete shutdown or non-shutdown. No changes to existing waits, locks, sync, unmount calls.')
