"""Prepare text only for a *new* 32 GiB 83ED. No disk discovery, EFI files, device IDs or credentials."""
import argparse
import difflib
import json
from pathlib import Path
import runpy
import tomllib

VERIFY = runpy.run_path(str(Path(__file__).with_name("verify-26c60.py")))
ROOT, check, sha = (VERIFY[k] for k in ("ROOT", "check", "sha"))
REC = VERIFY["read_json"]("26c60-internal.json")
LATEST = VERIFY["read_json"]("26c60-shutdown.json")


def once(text, before, after):
    check(text.count(before) == 1, "expected a unique build anchor: " + before)
    return text.replace(before, after)


def builder(board):
    """Derive a local build script from the pinned upstream file, never edit the source checkout."""
    script = (board / "tools/build-unixnu-efi.sh").read_text(encoding="utf-8")
    script = once(script, 'ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"', r'''KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${Y83_BOARD:?set Y83_BOARD to the pinned board checkout}" && pwd)"
test "$(git -C "$ROOT_DIR" rev-parse HEAD)" = "''' + REC["board"] + r'''"
test -f "$KIT/yoga-panel-choice.patch"
test ! -e "$ROOT_DIR/build/y83-efi" || { echo "Use a fresh, isolated build directory" >&2; exit 1; }''')
    script = once(script, '/build/edk2-env"', '/build/y83-efi/edk2-env"')
    script = once(script, '/build/efi"', '/build/y83-efi/out"')
    script = once(script, 'rm -rf "$SRC_STAGE/package" "$SRC_STAGE/DarwinBoot"',
                  'test ! -e "$SRC_STAGE/package" && test ! -e "$SRC_STAGE/DarwinBoot" || exit 1')
    script = once(script, 'patch -p1 -d', 'patch --batch --forward --fuzz=0 -p1 -d')
    script = once(script, 'export WORKSPACE=', r'''patch --batch --forward --fuzz=0 -p1 -d "$SRC_STAGE/DarwinBoot" -i "$KIT/yoga-panel-choice.patch"
python3 - "$SRC_STAGE/package/UniXNUPkg/UniXNUPkg.dec" <<'PY'
from pathlib import Path
import sys
dec = Path(sys.argv[1])
raw = dec.read_bytes()
if raw.count(b"unixnu.toml") != 1 or b"PcdUniXNUConfigPath" not in raw:
    raise SystemExit("Unexpected UniXNU config path")
dec.write_bytes(raw.replace(b"unixnu.toml", b"y83top.toml"))
PY
export WORKSPACE=''')
    script = once(script, '"$OUT_EFI/UniXNU.efi"', '"$OUT_EFI/Y83TOP.efi"')
    script = once(script, '"$OUT_EFI/DarwinBoot.efi"', '"$OUT_EFI/Y83B7.efi"')
    return script.encode()


def menus(shutdown_90=False):
    main = VERIFY["entries"](VERIFY["MENU"])
    ram = VERIFY["entries"](VERIFY["RAM"])
    if shutdown_90:
        current = VERIFY["entries"](ROOT / "config/26c60-shutdown/y83top.toml")["macos"]["args"]
        check(current == once(main["macos"]["args"], " x1e-gpu-slumber=0 ", " x1e-shutdown-timeout=90 "),
              "unexpected 90s profile")
        main["macos"]["args"] = current
    specs = [
        ("macos", "1  27.3 26C60 - full height", "kc-26", main["macos"]),
        ("legacy", "2  Legacy 90 Hz - full height", "kc-b7", main["working"]),
        ("safe", "3  Legacy CPU 60 Hz - original panel", "kc-b7", ram["macos-wifi"]),
        ("dp", "4  Legacy USB-C DP - external test", "kc-b7", ram["macos-dp"]),
    ]
    lines = ['version = 1', '', '[boot]', 'timeout = 20', 'fallback_timeout = 20',
             'connect_all = true', 'default = "safe"', '', '[ui]', 'title = "Yoga 83ED - second 32 GiB"',
             'theme = "oc-like"', 'console = "auto"', '', '[[driver]]', 'path = "Drivers/Y83B7.efi"',
             'connect = false', 'enabled = true']
    for key, title, base, example in specs:
        lines.extend(['', '[[entry]]', f'id = "{key}"', f'title = "{title}"', 'type = "xnu"',
                      f'path = "Payloads/{base}.macho"', 'args = ' + json.dumps(example["args"]), 'enabled = true'])
    for action in ("exit", "reset"):
        lines.extend(['', '[[entry]]', f'id = "{action}"', f'title = "{action.title()}"',
                      'type = "action"', f'action = "{action}"', 'enabled = true'])
    first = "\n".join(lines) + "\n"
    final = once(first, 'default = "safe"', 'default = "macos"')
    for txt, default in [(first, "safe"), (final, "macos")]:
        cfg = tomllib.loads(txt)
        check(cfg["boot"]["default"] == default and len(cfg["entry"]) == 6, "menu")
        for entry, (key, _, base, example) in zip(cfg["entry"], specs):
            check(entry["id"] == key and entry["args"] == example["args"], key + " flags")
            check(entry["path"] == "Payloads/" + base + ".macho", key + " path")
            check(len(entry["args"].encode("ascii")) <= 1023, key + " args exceed boot limit")
    return first.encode(), final.encode()


def migration_audio():
    script = (ROOT / "macos/yoga83ed-audio-awdl").read_bytes()
    patch = (ROOT / "patches/b7eb8dd-audio-allowlist.patch").read_bytes()
    insert = [line[1:] for line in patch.splitlines(True) if line.startswith(b"+ ")]
    anchor = b'case "$(sysctl -n kern.bootargs | shasum -a 256 | cut -d\' \' -f1)" in\n'
    check(len(insert) == script.count(anchor) == 1, "audio anchor")
    active = script.replace(anchor, anchor + insert[0])
    check(sha(active) == REC["profile"]["audio_sha256"], "audio script")
    return active


def audio():
    """Reproduce the installed wrapper from the two pinned, ordered changes."""
    previous = migration_audio()
    guard = LATEST["audio_guard"]
    check(sha(previous) == guard["prior_script_sha256"], "prior audio script")
    profile = LATEST["profile"]
    old = "    " + profile["old_bootargs_sha256_with_lf"] + ") display=panel ;;\n"
    new = "    " + profile["bootargs_sha256_with_lf"] + ") display=panel ;;\n"
    active = once(previous.decode(), old, new + old).encode()
    name = "macos/yoga83ed-audio-awdl"
    diff = difflib.unified_diff(previous.decode().splitlines(True), active.decode().splitlines(True),
                                "a/" + name, "b/" + name)
    check("".join(diff).encode() == (ROOT / "patches/26c60-shutdown-audio.patch").read_bytes(),
          "expected one additional panel digest")
    check(sha(active) == guard["installed_script_sha256"], "installed audio script")
    return active


def check_audio_menu(raw, script):
    entries = [e for e in tomllib.loads(raw.decode())["entry"] if e["type"] == "xnu"]
    check([e["id"] for e in entries] == ["macos", "legacy", "safe", "dp"], "audio menu profiles")
    for entry in entries:
        # Y83B7 consumes the final selector. sysctl -n contributes one trailing LF.
        digest = sha((entry["args"].removesuffix(" y83-panel=2") + "\n").encode("ascii"))
        if entry["id"] == "safe":
            check(digest.encode() not in script, "CPU recovery must remain excluded")
        else:
            kind = "dp" if entry["id"] == "dp" else "panel"
            check(script.count(f"    {digest}) display={kind} ;;\n".encode()) == 1,
                  "audio allowlist for " + entry["id"])


def shutdown_files():
    """Pin the local source deltas and their paired tests, independent of the menu."""
    sums = (ROOT / "evidence/SHA256SUMS").read_text(encoding="utf-8").splitlines()
    result = {}
    for name in ("sensor.patch", "shutdown.patch", "test_sensor.py", "test_sd.py"):
        path = "patches/26c60-shutdown/" + name
        data = (ROOT / path).read_bytes()
        check(sha(data) + "  " + path in sums, "shutdown kit " + name)
        result["shutdown/" + name] = data
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--board", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="new directory outside both repositories")
    parser.add_argument("--shutdown-90", action="store_true",
                        help="use the verified 90s main profile only with compatible 0020 and GPU defaults")
    args = parser.parse_args()
    out, board = args.out.resolve(), args.board.resolve()
    check(not out.exists() and not out.is_relative_to(ROOT) and not out.is_relative_to(board), "output path")
    VERIFY["audit_record"](REC)
    VERIFY["audit_board"](board, REC)
    first, final = menus(args.shutdown_90)
    script = audio()
    for raw in (first, final):
        check_audio_menu(raw, script)
    selector = "yoga-panel-choice.patch"
    patch = (ROOT / "patches" / selector).read_bytes()
    sums = (ROOT / "evidence/SHA256SUMS").read_text(encoding="utf-8").splitlines()
    check(sha(patch) + "  patches/" + selector in sums, "panel patch")
    kit = {"y83top.toml": first, "after-acceptance.toml": final, "yoga83ed-audio-awdl": script,
           "build-y83-efi.sh": builder(board), selector: patch}
    kit.update(shutdown_files())
    out.mkdir(mode=0o700, exist_ok=False)
    (out / "shutdown").mkdir(mode=0o700)
    for name, raw in kit.items():
        path = out / name
        with path.open("xb") as fp:
            fp.write(raw)
        check(path.read_bytes() == raw, name)
    print(f"OK {len(kit)} text files including 2 shutdown patches and 2 tests. "
          "Initial default is CPU 60 Hz. No disk, build or installation actions taken.")
    print("Main profile:", "90s" if args.shutdown_90 else "migration", "audio SHA-256:", sha(script))


if __name__ == "__main__":
    main()
