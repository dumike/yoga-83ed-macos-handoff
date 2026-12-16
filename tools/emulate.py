"""Check eight ARM64 paths at offsets specific to the tested driver hash."""
import hashlib,struct,sys
from pathlib import Path
if not __debug__: raise SystemExit("Run without -O")
if len(sys.argv)!=2: raise SystemExit("Usage: emulate.py PATH_TO_DRIVERS_Y83RAM_EFI")
def digest(data): return hashlib.sha256(data).hexdigest()
def pe(data):
    assert data[:2]==b'MZ'
    n=struct.unpack_from('<I',data,0x3c)[0]
    assert data[n:n+4]==b'PE\0\0'
    mach,nsect,stamp,sp,c,osz,flags=struct.unpack_from('<HHIIIHH',data,n+4)
    assert mach==0xaa64 and struct.unpack_from('<H',data,n+24)[0]==523
    entry=struct.unpack_from('<I',data,n+24+16)[0];subsystem=struct.unpack_from('<H',data,n+24+68)[0]
    size=struct.unpack_from('<I',data,n+24+56)[0]
    assert 0<entry<size<=1024*1024 and subsystem in [10,11]
    sections={}
    for i in range(nsect):
        a=n+24+osz+i*40
        key,vsz,off,rsz,ptr=struct.unpack_from('<8sIIII',data,a)
        key=key.strip(b'\0').decode()
        assert off+vsz<=size and ptr+rsz<=len(data) and key not in sections
        sections[key]=data[ptr:ptr+rsz]
    return dict(entry=entry,stamp=stamp,subsystem=subsystem,sections=sections)
from unicorn import Uc,UC_ARCH_ARM64,UC_MODE_ARM,UC_HOOK_CODE
from unicorn.arm64_const import *
image=Path(sys.argv[1]).read_bytes()
assert digest(image)=='ad0e423e63be8728f55573e9ed901df52fac402341db66c670912095bd45181f'
code=pe(image)['sections']['.text']
def test(name,maps,want,*,sz=8<<30,align=0x4000,fail=False):
 u=Uc(UC_ARCH_ARM64,UC_MODE_ARM)
 u.mem_map(0x1000,0xb000)
 u.mem_map(0x100000,0x10000)
 u.mem_write(0x1000,code)
 sp=0x102000;fp=0x104000;data=0x106000;mock_bs=0x108000
 def get(addr):return struct.unpack('<Q',u.mem_read(addr,8))[0]
 def put(addr,n):u.mem_write(addr,struct.pack('<Q',n))
 u.reg_write(UC_ARM64_REG_SP,sp);u.reg_write(UC_ARM64_REG_X29,fp)
 u.reg_write(UC_ARM64_REG_X26,sz);u.reg_write(UC_ARM64_REG_X0,0)
 put(sp+0x1058,0xfffffff007000000+align)
 put(sp+0x138,data);put(fp-0x70,48);put(fp-0x60,len(maps)*48)
 put(0x80b0,mock_bs);put(mock_bs+0x28,0xb000)
 for j,(typ,lo,hi) in enumerate(maps):
    assert lo<hi and (hi-lo)%4096==0
    u.mem_write(data+48*j,struct.pack('<QQQQQQ',typ,lo,0,(hi-lo)//4096,0,0))
 end=[];alloc=[]
 def step(u,pc,size,user):
    if pc==0xb000:
        params=[u.reg_read(v) for v in [UC_ARM64_REG_X0,UC_ARM64_REG_X1,UC_ARM64_REG_X2,UC_ARM64_REG_X3]]
        assert params[:3]==[2,1,2097152] and get(params[3])==0xdffe04000
        alloc.append(get(params[3]))
        u.reg_write(UC_ARM64_REG_X0,0x8000000000000009 if fail else 0)
        u.reg_write(UC_ARM64_REG_PC,u.reg_read(UC_ARM64_REG_X30))
    elif pc in (0x25b4,0x25bc,0x2520):
        end.append('selected' if pc==0x2520 else 'fallback')
        u.emu_stop()
 u.hook_add(UC_HOOK_CODE,step)
 u.emu_start(0x2488,0xbb00,timeout=2000000,count=200000)
 assert end==[want] and len(alloc)==int(want=='selected' or fail),(name,end,alloc)
 if want=='selected':assert get(sp+0x120)==0xdffe04000
 print(name,want,'OK')
a=0x880000000;b=0x1000000000
one=[(7,a,b)]
test('free-bank',one,'selected')
test('unordered-adjacent',[(7,a+0x200000000,b),(7,a,a+0x200000000)],'selected')
test('reserved',[(7,a,b-4096),(0,b-4096,b)],'fallback')
test('allocation-failure',one,'fallback',fail=True)
test('gap',[(7,a,a+4096),(7,a+8192,b)],'fallback')
test('wrong-window',one,'fallback',sz=16<<30)
test('other-offset',one,'fallback',align=0x8000)
test('no-dram',[],'fallback')
