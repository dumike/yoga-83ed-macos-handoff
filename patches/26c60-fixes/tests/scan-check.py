"""Host tests of the cache branch compiled from the resulting board source."""
from pathlib import Path
import subprocess,re,tempfile
src=Path('tools/stage1-kc/native-wifi').resolve()
s=(src/'X1EApple80211.cpp').read_text()
branch=re.search(r'if \(scanType == kScanTypeCached\) \{\s*gScanCursor = 0;\s*gResultsShown = 24;\s*return 0;\s*\}',s)
assert branch and 'kScanTypeCached = 3' in s
test=r'''#include "WifiScanPolicy.h"
#include <cassert>
#include <cstdio>
static const int kScanTypeCached=3;
static int gScanCursor=5, gResultsShown=4;
static int decide(int scanType, bool held, sheng_wifi_link state, unsigned age, const sheng_wifi_air &air, const uint32_t *mhz, unsigned n, unsigned now){
 '''+branch[0]+r'''
 return sheng_wifi_scan_on_air(&air,state,age,held,mhz,n,now)?1:0;
}
int main(){
 uint32_t channels[42];for(unsigned n=0;n<42;n++)channels[n]=5170+5*n;
 sheng_wifi_air air{};
 unsigned count=0;
 for(unsigned i=0;i<2;i++){
  for(unsigned n: {0u,1u,42u}){
   for(int state=0;state<3;state++){
    gScanCursor=4;gResultsShown=1;
    assert(!decide(3,i,(sheng_wifi_link)state,50000,air,channels,n,50000));
    assert(gScanCursor==0 && gResultsShown==24);++count;
   }
   gScanCursor=4;
   assert(decide(1,i,ShengWifiLinkNone,0,air,channels,n,50000)==1);
   assert(gScanCursor==4); ++count;
  }
 }
 assert(!decide(1,true,ShengWifiLinkJoining,0,air,channels,1,50000));
 assert(!decide(1,true,ShengWifiLinkUp,14000,air,channels,1,50000));
 assert(decide(1,true,ShengWifiLinkUp,15000,air,channels,1,50000));
 sheng_wifi_air_mark(&air,channels,1,49000);
 assert(!decide(1,true,ShengWifiLinkUp,30000,air,channels,1,50000));
 assert(decide(1,true,ShengWifiLinkUp,30000,air,channels,42,50000));
 assert(decide(1,true,ShengWifiLinkUp,30000,air,channels,1,69000));
 printf("%u scan and cache cases passed in isolation\n",count+6);
}'''
with tempfile.TemporaryDirectory() as directory:
 out=Path(directory)/'scan'
 subprocess.run(['g++','-I'+str(src),'-std=c++17','-fsanitize=address,undefined','-Wall','-Werror','-x','c++','-','-o',str(out)],input='#include <initializer_list>\n'+test,text=True,check=True)
 subprocess.run([str(out)],check=True)
