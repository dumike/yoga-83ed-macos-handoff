"""Check the public profile and optionally a private, unmounted staging directory. Read-only."""
from pathlib import Path
import hashlib
import json
import runpy
import struct
import sys
import tomllib

repo = Path(__file__).resolve().parents[1]
facts = json.loads((repo / "evidence/panel34.json").read_text("utf8"))
boot = facts["boot"]
prefix = repo / boot["menu_dir"]
menus = {}
b38 = "Payloads/kc-b38.macho"
m34 = "Payloads/kc-m34.macho"
drivers = {"y83top.toml": "Y83LAB.efi", "y83ram.toml": "Y83RAM.efi", "unixnu.toml": "DarwinBoot.efi"}
apps = {"y83top.toml": "Y83TOP.efi", "y83ram.toml": "Y83RAM.efi", "unixnu.toml": "UniXNU.efi"}


def check(cond, msg):
    if not cond:
        raise SystemExit("FAIL " + msg)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def check_menus():
    check(set(boot["menu_sha256"]) == set(drivers), "menu list")
    for name, loader in drivers.items():
        raw = (prefix / name).read_bytes()
        check(digest(raw) == boot["menu_sha256"][name], name + " differs from readback")
        doc = tomllib.loads(raw.decode("ascii"))
        driver, = doc["driver"]
        check(driver["path"] == "Drivers/" + loader and driver["enabled"], name + " driver")
        items = [e for e in doc["entry"] if e["type"] == "xnu"]
        check(len(items) == (4 if name == "y83top.toml" else 3), name + " count")
        check(doc["boot"]["default"] == items[0]["id"] == "macos", name + " default")
        check(len(set(e["id"] for e in doc["entry"])) == len(doc["entry"]), name + " duplicate ids")
        for e in items:
            check(e["enabled"] and len(e["args"]) <= 1023, name + " args/enable")
            check("x1e-apfs-grow" not in e["args"] and e["path"] in (b38, m34), name + " payload")
        menus[name] = items
        if name == "y83top.toml":
            check(doc["boot"]["timeout"] == boot["timeout_s"], "timer")
    primary = menus["y83ram.toml"]
    effective = primary[0]["args"]
    check(digest((effective + "\n").encode()) == boot["active_argv_lf_sha256"], "effective args")
    check(len(effective.split()) == boot["active_argv_items"] and "y83-panel" not in effective, "arguments")
    for e, kernel, choice in zip(menus["y83top.toml"], [m34, b38, b38, b38], [2, 2, 0, 1], strict=True):
        check(e["path"] == kernel and e["args"] == effective + " y83-panel=" + str(choice), "profile")
    for name in ("y83ram.toml", "unixnu.toml"):
        for e, ref in zip(menus[name], primary, strict=True):
            check(e["path"] == b38 and e["args"] == ref["args"], name + " rollback")
    check("x1e-ext=2" in primary[1]["args"].split() and "droidvm-display-hz=60" in primary[2]["args"].split(), "DP or CPU")
    print("OK 3 public menus, 4 panel choices, 2 fallback menus and effective argv")


def verify_stage(root):
    check(root.is_dir() and not root.is_mount(), "use a staging directory, not a mounted volume root")
    target = root / "EFI/UniXNU"

    def file(name):
        path = target / name
        check(path.resolve().is_relative_to(root) and path.is_file() and not path.is_symlink(), name)
        check(path.stat().st_size > 0, name + " empty")
        return path

    def efi(name, subsystem, markers):
        path = file(name)
        check(64 <= path.stat().st_size <= 16 * 1024**2, name + " size")
        buf = path.read_bytes()
        offset, = struct.unpack_from("<I", buf, 60)
        check(buf[:2] == b"MZ" and buf[offset:offset + 6] == b"PE\0\0\x64\xaa", name + " ARM64 PE")
        check(offset + 94 <= len(buf) and struct.unpack_from("<H", buf, offset + 92)[0] == subsystem,
              name + " wrong application/driver type")
        for s in markers:
            check((s + "\0").encode("utf-16le") in buf, name + " missing " + s)
        return digest(buf)

    driver_hashes = set()
    for name, driver in drivers.items():
        check(file(name).read_bytes() == (prefix / name).read_bytes(), name + " mismatch")
        efi(apps[name], 10, ["\\EFI\\UniXNU\\" + name])
        suffixes = [".adt", ".top", ".zro"] if driver == "Y83LAB.efi" else [".adt"]
        driver_hashes.add(efi("Drivers/" + driver, 11, suffixes))
    check(len(driver_hashes) == 3, "duplicate EFI drivers")
    profiles = runpy.run_path(str(repo / "tools/prepare-panel.py"))["profiles"]
    kernels = set()
    for kc in (b38, m34):
        with file(kc).open("rb") as fp:
            hdr = fp.read(16)
            check(len(hdr) == 16, kc + " header")
            magic, cpu, subtype, kind = struct.unpack("<4I", hdr)
            check((magic, cpu, subtype & 0xffffff, kind) == (0xfeedfacf, 0x100000c, 2, 12), kc + " format")
            fp.seek(0)
            kernels.add(hashlib.file_digest(fp, "sha256").hexdigest())
        for suffix in [".gpuaddon", ".trustcache"]:
            file(kc + suffix)
        stock = file(kc + ".adt")
        check(stock.stat().st_size <= 2**20, "ADT size")
        control, neutral = profiles(stock.read_bytes())
        check(file(kc + ".zro").read_bytes() == neutral, kc + " neutral ADT")
        if kc == b38:
            check(file(kc + ".top").read_bytes() == control, kc + " control ADT")
    check(len(kernels) == 2, "kernel files are identical")
    print("OK stage layout, EFI types and paths, KC headers and panel variants")
    print("Still verify driver identity, KC contents, hardware, trust, firmware and an actual test boot.")


if __name__ == "__main__":
    if len(sys.argv) > 2:
        raise SystemExit("Usage: python3 tools/verify-panel.py [PRIVATE_STAGE_DIRECTORY]")
    check_menus()
    if len(sys.argv) == 2:
        verify_stage(Path(sys.argv[1]).resolve())
