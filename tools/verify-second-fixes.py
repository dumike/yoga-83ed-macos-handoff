#!/usr/bin/env python3
"""Read-only checks for the second 83ED. No arguments checks repository records only."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import tempfile
import tomllib
import uuid

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / 'patches/26c60-fixes'
M = 'EFI/UniXNU/y83top.toml'
OLD = 'EFI/UniXNU/Payloads/kc-26.macho'
NEW = 'EFI/UniXNU/Payloads/kc-fix.macho'
PLATFORM = 'build/xnu-x1e/platform'
BA = 'patches/drivers/Ath12kWifi-83ED-BA.patch'
BRIDGE = 'build/ath12k/src/src/nw_awdl_bridge.c'
def require(ok, why):
    if not ok:
        raise SystemExit('CHECK ' + why)
def sha(b):
    return hashlib.sha256(b).hexdigest()
def source(p):
    require(p.is_file(), 'missing source ' + p.name)
    return p.read_bytes().replace(b'\r\n', b'\n')
def data(name):
    return json.loads((ROOT / 'evidence' / (name + '.json')).read_bytes())
def inspect_menu(e, original):
    base = original['internal_efi_sha256']
    current = e['internal_efi_sha256']
    menu = (ROOT / 'config/second-fixes/y83top.toml').read_bytes()
    first = (ROOT / 'config/second-26c60/y83top.toml').read_bytes()
    require(len(base) == 13 and len(current) == 18, 'manifest sizes')
    require(set(current) == set(base) | {NEW + s for s in ('', '.adt', '.zro', '.gpuaddon', '.trustcache')}, 'new paths')
    require(all(current[k] == v for k, v in base.items() if k != M), 'original payloads changed')
    require(all(current[NEW + s] == base[OLD + s] for s in ('.adt', '.zro', '.gpuaddon', '.trustcache')), 'companions')
    require(current[NEW] == e['kernel_sha256'] != base[OLD], 'kernel profile')
    require(current[M] == sha(menu) and base[M] == sha(first), 'menu file digest')
    cfg = tomllib.loads(menu.decode())
    require(cfg['boot']['default'] == 'fix48', 'expected entry 5 as default')
    cfg['boot']['default'] = 'macos'
    fifth = cfg['entry'].pop(4)
    require(cfg == tomllib.loads(first.decode()), 'old entries, driver or timeout changed')
    want = dict(cfg['entry'][0], id='fix48', path='Payloads/kc-fix.macho',
                title='5  27.3 26C60 - system fixes')
    require(fifth == want and len(fifth['args'].encode()) == 1010, 'entry 5')
    require('x1e-shutdown-timeout=90' in fifth['args'].split() and fifth['args'].endswith(' y83-panel=2'), 'shutdown or panel')
    runtime = (ROOT / 'tools/second-runtime.sh').read_text(encoding='utf-8')
    for flag, record in (('--entry-1', original), ('--entry-5', e)):
        key = str(uuid.UUID(record['kernel_build_uuid'])).upper()
        require(flag + ') expected_kernel=' + key in runtime, 'runtime selector ' + flag)
    boot, ins = e['runtime'], e['installation']
    require(boot['entry'] == 5 and boot['bootargs_sha256_with_lf'] == original['bootargs_with_lf'],
            'entry 5 runtime profile')
    require(ins['readback_files'] == len(current) and ins['preserved_original_files'] == len(base) - 1
            and ins['fat_copies_match'] and ins['gpt_unchanged'] and ins['firmware_order_unchanged'],
            'recorded readback')
    require(boot['loaded'] == {'kpi': 7, 'apple': 67, 'board': 13} and boot['fixed_files'] == 113
            and not boot['runtime_check_exit_after_startup'], 'runtime summary')
    require(boot['display']['refresh_hz'] == 90 and boot['display']['scale'] == 2, 'display')
    events = boot['boot_event_seconds']
    order = ('xart_mount', 'next_launch_task', 'data_mount', 'first_auto_attempt',
             'join_request', 'connected', 'first_ipv4_event')
    stamps = [events[k] for k in order]
    require(stamps == sorted(stamps) and stamps[0] > 0, 'boot timeline')
    print('OK records: original entry 1, default 5, unchanged options, 4 companions and 18 expected files')

def inspect_board(tree, patches, delta):
    """Replay only in a scratch directory. Input tree can include generated sources."""
    history = data('second-sources')['files']
    base = {k: v for group in history.values() for k, v in group.items()}
    require(len(base) == 44, 'source baseline count')
    want = dict(base)
    for k, rec in delta.items():
        if k in base:
            require(base[k] == rec['base'], 'source baseline ' + k)
        want[k] = rec.get('patched', rec['base'])
    require(len(want) == 48, 'expanded source coverage')
    for f, expected in want.items():
        require(sha(source(tree / f)) == expected, 'prepared file ' + f)
    with tempfile.TemporaryDirectory() as wd:
        tmp = Path(wd)
        for f in delta:
            p = tmp / f
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(source(tree / f))
        for series, flags in ((reversed(patches), ['-R']), (patches, [])):
            for patch in series:
                prefix = ['--directory=' + PLATFORM] if patch.parent.name == 'platform' else []
                subprocess.run(['git', 'apply', '--whitespace=nowarn', *prefix, *flags, str(patch)],
                               cwd=tmp, check=True)
            for f, rec in delta.items():
                expected = rec['base'] if flags else want[f]
                p = tmp / f
                require((sha(source(p)) == expected) if expected else not p.exists(), 'replay ' + f)
        subprocess.run(['patch', '--batch', '--forward', '--fuzz=0', str(tmp / BRIDGE)],
                       cwd=tmp, input=(tmp / BA).read_bytes(), check=True)
        require(sha((tmp / BRIDGE).read_bytes()) == delta[BRIDGE]['compiled_copy'], 'effective AWDL source')
    print('OK board: 44 historical paths, 2 additional paths, AWDL overlay and source, 5 reverse/forward patches')

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--board', type=Path, help='prepared source tree with the five patches applied')
    ap.add_argument('--internal', type=Path, help='read-only EFI volume copy containing EFI/UniXNU')
    ap.add_argument('--kc', type=Path, help='exact second-machine entry 5 build')
    args = ap.parse_args()
    e = data('second-fixes')
    inspect_menu(e, data('second-26c60'))
    patches = sorted((P / 'board').glob('*.patch')) + sorted((P / 'platform').glob('*.patch'))
    require(len(patches) == 5 and len(e['new_source_hashes_lf']) == 6, 'patch inventory')
    if args.board:
        inspect_board(args.board, patches, e['new_source_hashes_lf'])
    if args.internal:
        for path, h in e['internal_efi_sha256'].items():
            f = args.internal / path
            require(f.resolve().is_relative_to(args.internal.resolve()) and f.is_file() and
                    sha(f.read_bytes()) == h, 'EFI file ' + path)
        print('OK internal copy: all 18 expected files match')
    if args.kc:
        b = args.kc.read_bytes()
        require(sha(b) == e['kernel_sha256'], 'different KC build')
        for s in (b'preempt-switch-timeout', b'ArmDTPlatform: platform-name unavailable',
                  b'vfs=%s wait=%s', b'roCopy=%u roFree=%u roErr=%u'):
            require(s in b, 'KC marker ' + s.decode())
        print('OK entry 5 build identity and markers, no runtime test')

if __name__ == '__main__':
    main()
