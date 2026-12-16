"""Exercise the first hunk's placement inside and outside the compile-time guard."""
from pathlib import Path
import hashlib, re, subprocess
import sys
if not __debug__: raise SystemExit("Run without -O")
if len(sys.argv)!=2: raise SystemExit("Usage: check36.py BOARD_SOURCE")
p=Path(sys.argv[1])/Path('patches/xnu-x1e/0036-x1e-kern-exec-release-compat-and-dedup.patch')
data=p.read_bytes()
assert hashlib.sha256(data).hexdigest() == '7d6b634d5da60d7bb41f22fbd2d4b7375910e54122d9c3ff20dcdb9ae4ec3014'
lines=data.decode().splitlines()
hunks=[i for i,x in enumerate(lines) if x.startswith('@@ ')]
h=lines[hunks[0]+1:hunks[1]]
def select(after):
    return '\n'.join(t[1:] for t in h if t[0] in (' +' if after else ' -'))
for after in (False,True):
    fragment=select(after)
    body=fragment[fragment.index('\n\n')+2:fragment.index('#if defined(XNU_OWNER_CACHE_MOUNT)')]
    assert body.count('user_addr_t init_envp = USER_ADDR_NULL;')==1 and body.count('#if DEVELOPMENT || DEBUG')==1
    # Reduced compile test of the first hunk only. No XNU linkage and no kernel execution.
    unit='typedef unsigned long user_addr_t;\n#define USER_ADDR_NULL 0UL\nuser_addr_t init_check(void) {\n'+body+'\n#endif\nreturn init_envp;\n}\n'
    for (dev,debug) in [(0,0),(1,0),(0,1)]:
        r=subprocess.run(['clang','--target=arm64-apple-darwin','-Wall','-Werror',f'-DDEVELOPMENT={dev}',f'-DDEBUG={debug}','-x','c','-std=c17','-fsyntax-only','-'],input=unit,text=True,capture_output=True)
        assert r.returncode==0 if (dev or debug or after) else r.returncode!=0 and 'undeclared identifier' in r.stderr and 'init_envp' in r.stderr
        print('after' if after else 'before','DEVELOPMENT='+str(dev),'DEBUG='+str(debug),('PASS' if r.returncode==0 else 'expected missing declaration'))
print('source hunk scope only, sha256',hashlib.sha256(data).hexdigest())
