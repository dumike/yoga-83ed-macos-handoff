from pathlib import Path
from subprocess import run
import os,re,tempfile
_tmp=tempfile.TemporaryDirectory()
exe=str(Path(_tmp.name)/'check')
os.chdir('tools/stage1-kc/native-gpu')
def build(p):
 run(['g++','-std=c++17','-I.','-I../native-display','-I../native-metal','-O1','-fsanitize=address,undefined',p,'-o',exe],check=True)
 run([exe],check=True)
s=Path('X1EAdrenoCp.cpp').read_text()
def branch(marker):
 i=s.index(marker)
 start=s.index('{',i)
 n=0
 for j in range(start,len(s)):
  if s[j]=='{':n+=1
  if s[j]=='}':
   n-=1
   if n==0:return s[start:j+1]
 raise AssertionError(marker)
src='''#include "X1EAdrenoPreempt.h"
#include <cassert>
#include <cstdio>
#include <cstring>
using x1e_gpu::PreemptScheduler;
using x1e_gpu::PreemptAction;
struct State {
  PreemptScheduler preempt;
  bool recoverEnabled=true, currentRing[2]={false,true}, restoreWptr[2]={true,true};
  uint64_t faults=0, resets=0, failures=0, updates=0;
} gCp;
bool ok;
void markPreemptDeadLocked(const char*){gCp.preempt.dead=true;gCp.preempt.armed=false;}
bool recoverHungGpuLocked(const char*){if(!ok){gCp.failures++;return false;}gCp.resets++;gCp.preempt.reset(0,true);return true;}
void updateSharedStatus(){gCp.updates++;}
void timeout()'''+branch('else if (act == x1e_gpu::PreemptAction::TimeoutDead)')+'\n'
for kind in ['irq','poll']:
 pattern=re.search('if \\(!recoverHungGpuLocked\\("fence-timeout-'+kind+'"\\)\\) {[^}]+}',s)
 assert pattern
 src+='void '+kind+'(){'+pattern[0]+'}\n'
src+='''int main(){
for(unsigned loaded=0;loaded<=1;loaded++)for(int en=0;en<2;en++)for(int outcome=0;outcome<2;outcome++){
 gCp=State{};gCp.recoverEnabled=en;ok=outcome;
 auto &p=gCp.preempt;p.reset(loaded);p.armed=true;p.nextRing=loaded^1;p.triggerUs=100;
 assert(p.checkInFlight(101,false,false)==PreemptAction::None);
 assert(p.checkInFlight(100+x1e_gpu::kPreemptSwitchTimeoutUs-1,false,false)==PreemptAction::None);
 assert(p.checkInFlight(100+x1e_gpu::kPreemptSwitchTimeoutUs,false,false)==PreemptAction::TimeoutDead);
 timeout();
 assert(p.dead&&!p.armed&&p.timeouts==1);
 assert(gCp.resets==(en&&ok));assert(gCp.failures==(en&&!ok));assert(gCp.faults==gCp.failures);
 if(en&&ok)assert(!p.loadedRing&&gCp.currentRing[0]&&!gCp.currentRing[1]&&!gCp.restoreWptr[0]&&!gCp.restoreWptr[1]);
 assert(p.checkInFlight(10000002,false,true)==PreemptAction::None);
 p.reset(loaded);p.armed=true;p.nextRing=loaded^1;p.triggerUs=100;
 assert(p.checkInFlight(100+x1e_gpu::kPreemptSwitchTimeoutUs,true,true)==PreemptAction::Completed);
 assert(p.loadedRing==(loaded^1)&&!p.dead);
}
for(int result=0;result<2;result++) for(int mode=0;mode<2;mode++){
 gCp=State{};ok=result; if(mode)irq();else poll();
 assert(gCp.resets==result&&gCp.faults==!result&&gCp.failures==!result&&gCp.updates==!result);
}
puts("GPU timeout handling and recovery accounting: passed (mock hardware)");
}'''
f=Path(_tmp.name+'/recovery42.cpp'); f.write_text(src);build(f)
for p in sorted(Path('.').glob('test_*.cpp')):
 print('upstream',p,flush=True)
 build(p)
