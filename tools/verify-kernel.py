"""Read-only cross-check of the recorded DEVELOPMENT kernel collection and 11 patches."""
import hashlib,struct,json,sys,uuid,subprocess
from pathlib import Path
if not __debug__: raise SystemExit("Run without -O")
if len(sys.argv)!=3: raise SystemExit("Usage: verify-kernel.py BOARD_GIT_CHECKOUT PATH_TO_KC_WIFI_MACHO")
import capstone as cs
source=Path(sys.argv[1]).resolve()
kc=Path(sys.argv[2])
buf=kc.read_bytes()
known={'4308e1d3be9d9e48fcb31187ada268f74f946e24db1ebbb5e2fe8b511339a19a':'previous','c7ccc1a70a5918b9de06af98230bf952ad9b8dba39d00d879b1483ce5cc93ecf':'awdl'}
file_hash=hashlib.sha256(buf).hexdigest()
if file_hash not in known:
    raise SystemExit('Unknown kernel SHA-256. Neither recorded input matches.')
print('Recorded kernel:',known[file_hash])
def un(fmt,off):return struct.unpack_from('<'+fmt,buf,off)
def z(b):return b.split(b'\0',1)[0].decode('ascii','replace')
def cmds(offset):
    magic,cpu,sub,kind,n,size,flags,res=un('8I',offset)
    assert magic==0xfeedfacf
    cur=offset+32
    for _ in range(n):
        op,num=un('II',cur);yield op,cur,num
        cur+=num
    assert cur==offset+32+size
def fs(off):
    for op,i,n in cmds(off):
        if op==0x80000035:
            va,fo,no,res=un('QQII',i+8)
            yield z(buf[i+no:i+n]),fo
files=dict(fs(0))
segments=[]; syms={};sect={}
def readone(off):
    for op,i,n in cmds(off):
        if op==25:
            name,va,sz,fo,fsz,mx,pr,nsec,flag=un('16sQQQQIIII',i+8)
            segments.append((z(name),va,sz,fo,fsz))
            for idx in range(nsec):
                a,b,addr,size,ff=un('16s16sQQI',i+72+idx*80)
                sect[(z(b),z(a))]=(addr,size,ff)
        if op==2:
            sym,nsy,st,size=un('IIII',i+8)
            print('symtab',hex(off),hex(sym),nsy,hex(st),size)
            for k in range(nsy):
                s,ty,se,desc,v=un('IBBHQ',sym+k*16)
                if s>=size or not v or (ty&0xe)!=0xe:continue
                nm=z(buf[st+s:buf.find(b'\0',st+s)])
                if nm:syms[nm]=v
print('fileset',len(files),list(files.items())[:3])
readone(files.get('com.apple.kernel',0))
if not syms and files:readone(0)
def fileoff(va):
    for name,v,n,f,sz in segments:
        if v<=va<v+sz:return f+va-v
    raise ValueError(hex(va))
rev={v:n for n,v in syms.items()}
addrlist=sorted(rev)
dis=cs.Cs(cs.CS_ARCH_ARM64,cs.CS_MODE_LITTLE_ENDIAN)
def listing(n,limit=50000):
    import bisect
    va=syms[n] if isinstance(n,str) else n
    ix=bisect.bisect_right(addrlist,va)
    end=min(va+limit,addrlist[ix] if ix<len(addrlist) else va+limit)
    off=fileoff(va)
    for a,s,m,o in dis.disasm_lite(buf[off:off+end-va],va):
        if m in ['b','bl'] and o.startswith('#0x') and int(o[1:],16) in rev:o=rev[int(o[1:],16)]
        yield f'{a-va:04x} {m} {o}'
def got(name,*keys):
    z='\n'.join(listing(name))
    for test in keys:assert test in z,(name,test)
def match_at(name,seq):
    ins={int(l[:4],16):l[5:] for l in listing(name)}
    for item,value in seq.items():assert ins[item].startswith(value),(name,item,value)
tests={}
def tag(n,names,detail):
    files=list((source/'patches/xnu-x1e').glob(n+'-*.patch'))
    assert len(files)==1
    name=files[0].name
    pin='3563c007c6de461a9c6899f8e0ffe091dbd8e971'
    orig=subprocess.check_output(['git','-C',str(source),'show',pin+':patches/xnu-x1e/'+name])
    assert orig.replace(b'\r\n',b'\n')==files[0].read_bytes().replace(b'\r\n',b'\n')
    spans={}
    for key in names:
        a=fileoff(syms[key]);size=len(list(listing(key)))*4
        assert size>0
        spans[key.lstrip('_')]={'bytes':size,'sha256':hashlib.sha256(buf[a:a+size]).hexdigest()}
    tests[n]={'patch':name,'patch_sha256':hashlib.sha256(orig).hexdigest(),'code_samples':spans,'observation':detail}
    print(n,len(spans),'signature checks passed',flush=True)
k_uuid=next(str(uuid.UUID(bytes=buf[i+8:i+24])) for cmd,i,n in cmds(files['com.apple.kernel']) if cmd==27)
assert k_uuid=='03cced73-f76f-3c42-802c-d65f31765f9e'
got('_zone_set_map_sizes','mov x8, #0x200000000','015c mov x10, #0x400000000')
assert syms['_max_mem']==0xfffffff00ab2aad0
got('_vm_compressor_set_size','0078 adrp x23, #0xfffffff00ab2a000','add x23, x23, #0xad0','008c csel x10, x10, x9, lo','00e4 str x10, [x25, #0xb20]')
tag('0005',['_zone_set_map_sizes','_vm_compressor_set_size'],'16 GiB zone VA and 8 GiB limit. Compressor sizing references max_mem and selects minimum.')
assert buf.find(b'58314538-3031-5030-8000-594F47413758')>0
u='__ZN22IOPlatformExpertDevice20generatePlatformUUIDEv'
got(u,'01b0 cbz x8','bl _SHA1Final')
for n in ['_consdebug_putc','_consdebug_putc_unbuffered']:got(n,'0020 bl _console_is_serial','0024 cbnz w0')
got('_random_cpu_init','0010 cbz w8, #'+hex(syms['_random_cpu_init']+0x34),'0034 ret')
tag('0006',[u,'_consdebug_putc','_consdebug_putc_unbuffered','_random_cpu_init'],'UUID fallback literal plus a conditional path, two console guards and an early random_cpu_init return.')
sha=['_SHA1'+s for s in ['Init','Update','Final']]+['_SHA'+str(n)+'_'+s for n in [256,384,512] for s in ['Init','Update','Final']]
rng=['_cc_rand_generate','_crypto_random_generate','_crypto_random_uniform','_crypto_random_kmem_init']
assert syms['_g_crypto_funcs']==0xfffffff0078a8cd0
for n in rng+sha+['_crypto_random_kmem_ctx_size']:got(n,'#0xcd0','cbz ')
for n in rng:got(n,'_read_frandom')
tag('0007',sha+rng+['_crypto_random_kmem_ctx_size'],'Random and SHA dispatch guards, including read_frandom. No intentional crypto outage.')
got('_mockfs_mountroot','01e8 mov w9, #0x530','01ec movk w9, #0x112, lsl #16','01f0 add w8, w8, w9','01f4 cmn w8, #2','01f8 b.hs','01fc mov w21, #0x16')
assert [x for x in range(0xfeedfacc,0xfeedfad2) if ((x+0x1120530)&0xffffffff)>=0xfffffffe]==[0xfeedface,0xfeedfacf]
tag('0009',['_mockfs_mountroot'],'Both required Mach-O magic values reach the accepted branch, adjacent inputs do not.')
assert syms['_panic_info']==0xfffffff00ab79400
got('_SavePanicInfo','0034 adrp x26, #0xfffffff00ab79000','0038 add x26, x26, #0x400','0040 cbz x8, #'+hex(syms['_SavePanicInfo']+0x1114),'0044 ldr w9, [x8, #0x14]','1148 retab')
tag('0014',['_SavePanicInfo'],'Null panic info jumps to the epilogue before offset access. No panic was induced.')
got('_wimg_to_pte','00c8 mov x8, #-0x10000','00cc movk x8, #0x1b80, lsl #16','00d0 add x8, x1, x8','00d8 lsr x8, x8, #0x16','00dc cmp x8, #9','00e0 b.lo')
assert (1<<32)-(0x1b80<<16)==0xe4800000 and 0xe4800000+(9<<22)==0xe6c00000
tag('0021',['_wimg_to_pte'],'Compiled write-combine test includes the 36 MiB GOP aperture.')
v=syms['return_to_user'];o=fileoff(v)
env=list(dis.disasm_lite(buf[o:o+0x1e00],v))
blocks=[env[i-5:i-1] for i,(a,l,m,t) in enumerate(env) if m=='msr' and 'sctlr_el1' in t and env[i-1][2]=='bic']
assert len(blocks)==1 and len(blocks[0])==4 and sum(int(x[3].split('#')[1].split(',')[0],0).bit_count() for x in blocks[0] if x[2]=='movk' and '#' in x[3])==4
tag('0026',['return_to_user'],'Existing user compatibility path matched. No runtime protection changes were made. Conditional build flags not independently recovered.')
got('_load_machfile','01d0 mov w8, #0xe','01dc lsr x22, x22, x23','01e0 lsr x21, x21, x23','01e4 mov w23, #0xe')
got('_parse_machfile','03ac orr x8, x8, #0x3fff')
got('_vm_map_locate_space_anywhere','0160 orr x8, x22, #0x3fff')
got('_vm_map_store_find_space_random','0024 adds x8, x1, x4','0030 bic x25, x8, x4','_early_random')
tag('0027',['_load_machfile','_parse_machfile','_vm_map_locate_space_anywhere','_vm_map_store_find_space_random'],'14-bit slide adjustment, mask 0x3fff in image and VM paths and separate random alignment mask.')
l='\n'.join(listing('_do_cacheid'))
for token in ['id_aa64mmfr2_el1','ccsidr_el1','#3, #0x15','#0x20, #0x18']: assert l.count(token)>=2,token
tag('0031',['_do_cacheid'],'Both cache levels contain CCIDX reads and extended fields.')
got('_load_init_program','_load_init_program_at_path')
q='\n'.join(listing('_process_signature'))
assert q.count('bl _os_reason_free')==1 and q.count('bl _x1e_amfi_off')==1
tag('0036',['_load_init_program','_process_signature'],'One copy of the applicable branch in DEVELOPMENT. RELEASE-only declaration cannot be determined from this image.')
n='_necp_socket_find_policy_match_with_info_locked'
match_at(n,{0x678:'ldr x8, [x21, #0x20]',0x67c:'tbnz w8, #0, #'+hex(syms[n]+0x6bc),0x6bc:'tbnz w8, #9',0x6c0:'ldr x8, [x21, #0x28]',0x6c8:'tbnz w8, #0x1c',0x6cc:'ldrb w9, [x21, #0x23]',0x6d0:'tbz w9, #4',0x6e4:'bl _cs_identity_get',0x8d8:'ldr x1, [x21, #0x148]',0x8dc:'cbz x1',0x8e4:'bl _strcmp'})
tag('0039',[n],'Static control flow for the author-specified signing-only condition includes an independent identity lookup and a guard before comparison. No live policy modification.')
got('_ml_adopt_outside_memory','0068 bl _pmap_adopt_outside_page','0084 bl _vm_page_create_canonical','0148 mov x10, #-0x700000001','0158 mov x10, #0x800000000')
assert len(tests)==11

current={'kernel_uuid':k_uuid,'sha256':hashlib.sha256(buf).hexdigest(),'version':'DEVELOPMENT','items':tests}
ref=json.loads((Path(__file__).resolve().parents[1]/'evidence'/'Yoga-83ED-kernel-evidence.json').read_text(encoding='utf8'))
assert ref['sha256']=='4308e1d3be9d9e48fcb31187ada268f74f946e24db1ebbb5e2fe8b511339a19a'
# Only the original hash belongs to the historical measurement. Code samples must match both.
assert current.pop('sha256')==file_hash
for field,measured in current.items(): assert ref[field]==measured, field
print("Kernel matches recorded samples. No claim about unexecuted branches.")
