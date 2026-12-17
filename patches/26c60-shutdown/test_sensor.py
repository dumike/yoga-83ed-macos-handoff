"""Compile the actual pre/post-change handle ops with a counted VFS and fault injection."""
from pathlib import Path
import subprocess,os
import tempfile
tmp=tempfile.TemporaryDirectory()
root=Path.cwd()
old=Path(tmp.name)
f=Path('tools/stage1-kc/native-display/X1EFastRpcStd.h')
(old/f).parent.mkdir(parents=True)
(old/f).write_bytes((root/f).read_bytes())
subprocess.run(['git','apply','--reverse',str(Path(__file__).with_name('sensor.patch').resolve())],cwd=old,check=True)
import hashlib
if hashlib.sha256((old/f).read_bytes()).hexdigest()!='a3852775725f65d3bfd240739166c24fa2764f90a6774427cef994216b4490b9':raise ValueError("Base sensor header must match b7eb8dd")
for prev,b in enumerate([root,old]):
 s=(b/f).read_text()
 def span(a,z):
  x=s.index(a)
  return s[x:s.index(z,x)]
 cpp=r'''
#include <cstdlib>
#include <cassert>
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <unordered_map>
static int held = 0;
static bool failRead = false, failAlloc = false;
static uint8_t input[65536];
static size_t sz = 11521;
static std::unordered_map<void *, size_t> bytes;
static void* IOMallocZero(size_t n) {
    if (failAlloc) return nullptr;
    auto p=calloc(1,n); assert(p && n && !bytes.count(p)); bytes[p]=n; return p;
}
static void IOFree(void* p, size_t n) {
    assert(p && n && bytes.count(p) && bytes[p]==n); bytes.erase(p); free(p);
}
static int x1e_adsp_fw_open(const char*, void** h, uint64_t* len) {
    ++held; *h=input; *len=sz; return 0;
}
static void x1e_adsp_fw_close(void* h) { assert(h==input && held>0); --held; }
static int x1e_adsp_fw_read(void* h, uint64_t off, void* dst,size_t n) {
    assert(held>0 && h==input && off+n<=sz);
    if (failRead) return -1;
    memcpy(dst,input+off,n); return 0;
}
'''
 cpp+=span('static constexpr uint32_t kMaxFds','struct State {')
 cpp+='struct State {\n'+span('    OpenFd *fds','static inline void cleanCache')
 cpp+=span('static bool startsWith','static int opsReadDir')
 if not prev:cpp+=span('static void closeSessionFiles()', 'static void listenerThreadEntry(')
 cpp+=r'''
static OpenFd files[kMaxFds];
static OpenDir dirs[kMaxDirs];
static RamFile rams[kMaxRamFiles];
static int ro() {return opsOpenFile(nullptr, "/vendor/etc/sensors/config/fixture.json", "rb");}
int main() {
    for (size_t i=0;i<sizeof(input);i++) input[i]=uint8_t(i%241);
    gFrpc.fds=files; gFrpc.dirs=dirs; gFrpc.ramFiles=rams;
    int fd=ro(); assert(fd==1);
    printf("before remote fclose, outstanding vnode count %d\n",held);
#if OLD
    assert(held==1);
    assert(!opsCloseFile(nullptr,fd) && held==0); return 0;
#else
    assert(held==0);
    uint8_t dst[34000]; uint32_t n; int eof;
    input[0]=255;
    assert(!opsReadFile(nullptr,fd,dst,42,&n,&eof) && n==42 && !eof && dst[0]==0);
    assert(!opsSeekFile(nullptr,fd,-3,2));
    assert(!opsReadFile(nullptr,fd,dst,sizeof(dst),&n,&eof) && n==3 && eof && !memcmp(dst,input+sz-3,3));
    assert(!opsReadFile(nullptr,fd,dst,sizeof(dst),&n,&eof) && n==0 && eof);
    assert(opsWriteFile(nullptr,fd,input,1,&n)<0);
    assert(!opsCloseFile(nullptr,fd) && opsCloseFile(nullptr,fd)<0);
    for(size_t size:{1,128,1051,11521,32768}) {
        sz=size;
        for(int iter=0;iter<100;iter++) {
            for (unsigned i=1;i<kMaxFds;i++) {
                assert(ro()==int(i) && held==0);
                assert(!opsReadFile(nullptr,i,dst,sizeof(dst),&n,&eof) && n==sz && eof && !memcmp(dst,input,n));
            }
            assert(ro()==-1 && held==0);
            closeSessionFiles();
            assert(bytes.empty() && gFrpc.roOpened==gFrpc.roFreed);
        }
    }
    sz=32769; assert(ro()<0 && held==0);
    int dd=opsOpenDir(nullptr,"/vendor/etc/sensors/config"); assert(dd==1 && !held);
    assert(!opsCloseDir(nullptr,dd));
    sz=64;
    failAlloc=true;assert(ro()<0 && held==0);failAlloc=false;
    failRead=true;assert(ro()<0 && held==0);failRead=false;
    sz=5; memcpy(input,"a\nb\nc",5);
    dd=opsOpenDir(nullptr,"/vendor/etc/sensors/config");assert(dd==1 && !held && dirs[dd].count==3);
    fd=opsOpenFile(nullptr,"/persist/sensors/test","w");
    assert(fd==1 && !opsWriteFile(nullptr,fd,input,5,&n) && n==5);
    assert(!opsSeekFile(nullptr,fd,0,0) && !opsReadFile(nullptr,fd,dst,5,&n,&eof) && n==5 && !memcmp(dst,input,n));
    closeSessionFiles(); assert(!dirs[dd].used);
    for(auto& r:rams) if(r.data) IOFree(r.data,r.cap);
    assert(bytes.empty() && held==0);
    printf("snapshots=%u released=%u injected failures=%u. No open handles or allocations.\n",gFrpc.roOpened,gFrpc.roFreed,gFrpc.roFailed);
#endif
}
'''
 name=tmp.name+'/test-'+str(prev)
 Path(name+'.cpp').write_text(cpp)
 subprocess.run(['g++','-std=c++17','-O1','-g','-Wall','-Wno-unused-function','-DOLD='+str(prev),'-no-pie','-fsanitize=address,undefined',name+'.cpp','-o',name],check=True)
 subprocess.run([name],check=True,env={**os.environ,'UBSAN_OPTIONS':'halt_on_error=1'})
