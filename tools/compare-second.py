"""Read-only comparison of a local 83ED source tree with the second machine's build."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "evidence"

def require(value, message):
    if not value:
        raise SystemExit(message)

def read(name):
    return json.loads((DATA / name).read_bytes())

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def check():
    a = read("second-26c60.json")
    final = read("second-autoboot.json")
    f = read("26c60-internal.json")
    old = read("26c60-shutdown.json")
    last = read("26c60-shutdown-fix.json")
    raw = (ROOT / "config/second-26c60/y83top.toml").read_bytes()
    menu = tomllib.loads(raw.decode())
    entries = menu["entry"]
    prior = tomllib.loads((ROOT / "config/26c60-shutdown/y83top.toml").read_text(encoding="utf-8"))
    m = a["internal_efi_sha256"]
    main = "EFI/UniXNU/Payloads/kc-26.macho"
    require(len(m) == 13 and m[main] == a["kernel_sha256"], "Wrong main manifest")
    require(m["EFI/UniXNU/y83top.toml"] == hashlib.sha256(raw).hexdigest(), "Menu hash")
    require(menu["boot"]["default"] == entries[0]["id"] == "macos" and entries[0]["enabled"], "Default entry")
    require(entries[0]["path"] == "Payloads/kc-26.macho", "Main path")
    require([e["args"] for e in entries[:2]] == [e["args"] for e in prior["entry"][:2]], "Main/legacy args")
    require(all("x1e-apfs-grow" not in e.get("args", "") for e in entries), "Temporary grow flag")
    require(len(entries) == 6 and all(e["path"] == "Payloads/kc-b7.macho" for e in entries[1:4]), "Legacy entries")
    s = entries[0]["args"]
    require(s.endswith(" y83-panel=2") and len(s.encode()) == 1010, "Panel selector or length")
    h = hashlib.sha256((s.removesuffix(" y83-panel=2") + "\n").encode()).hexdigest()
    require(h == a["bootargs_with_lf"] == old["profile"]["bootargs_sha256_with_lf"], "Boot profile")
    require(sum(a["loaded"][i] for i in ("kpi_27_3_0", "apple_kexts", "board_kexts")) ==
            len(f["loaded_without_usb"]) == a["loaded"]["uuid_matches_own_kc"] == 87, "Loaded references")
    require(len(a["pending_first_machine_delta"]) == 6, "Missing delta records")
    fw = final["firmware"]
    boot = final["boot"]
    require(fw["new_priority"][:2] == ["internal macOS", "Windows Boot Manager"]
            and fw["boot_next_present"] is False and fw["second_efi_sha256_matches"] == len(m),
            "Firmware record")
    require(fw["default"] == menu["boot"]["default"]
            and fw["timeout_seconds"] == menu["boot"]["timeout"], "Menu record")
    require(boot["automatic_confirmed_by_owner"] and not boot["external_physical_drives"]
            and boot["build"] == a["os"] and boot["kernel_build_uuid"] == a["kernel_build_uuid"]
            and boot["bootargs_with_lf"] == h, "Automatic boot record")
    require(boot["loaded_kpi_apple_board"] == [7, 67, 13] and boot["verified_loaded_uuids"] == 87
            and boot["installed_files"] == a["desktop"]["verified_files"], "Boot verification counts")
    d = read("second-sources.json")
    require(d["upstream"] == a["upstream"], "Upstream")
    paths = [p for group in d["files"].values() for p in group]
    require(len(paths) == len(set(paths)) == 44, "Source list")
    for p in paths:
        require(re.fullmatch(r"(?:tools|build|patches)/[a-zA-Z0-9_./-]+[.](?:cpp|h|c|py|sh|patch)", p)
                and ".." not in p, "Source path")
    shell = (ROOT / "tools/second-runtime.sh").read_text(encoding="utf-8")
    block = shell.split("<<'FILES'\n", 1)[1].split("\nFILES\n", 1)[0].splitlines()
    require(len(block) == a["desktop"]["verified_files"] == 113, "Installed file list")
    require(h in shell and a["kernel_build_uuid"] in shell, "Run check mismatch")
    require(all(v in shell for v in f["installed_upstream_services_sha256"].values()), "Service files")
    require(sum("/sensors/" in line for line in block) == 62, "Sensor files")
    first = f["internal_sha256_before_reboot"][main]
    require(old["earlier_kernel_update"][main] == last["previous_kernel_sha256"], "Afternoon kernel")
    known = {first: "first-internal", last["previous_kernel_sha256"]: "first-afternoon",
             last["kernel_sha256"]: "first-shutdown", a["kernel_sha256"]: "second-main",
             m["EFI/UniXNU/Payloads/kc-b7.macho"]: "second-legacy"}
    require(len(known) == 5, "Unexpected KC collision")
    print("OK records only: second 26C60, 13 EFI files, 113 installed files, 44 source hashes")
    return d["files"], known, m

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--board", type=Path, help="actual built board tree, including build/xnu-x1e/")
    ap.add_argument("--kc", type=Path, action="append", default=[], help="identify an existing kernel by SHA-256")
    ap.add_argument("--internal", type=Path, help="copy of the second ESP, directory containing EFI/")
    args = ap.parse_args()
    areas, known, esp = check()
    changed = False
    for i, k in enumerate(args.kc, 1):
        h = digest(k)
        print(f"KC {i} {known.get(h, 'unknown')} {h}")
        changed |= h not in known
    if args.board:
        require(args.board.is_dir(), "Board directory missing")
        for group, files in areas.items():
            same = 0
            for rel, expect in files.items():
                file = args.board / rel
                if file.is_file():
                    observed = hashlib.sha256(file.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                    if observed == expect:
                        same += 1
                        continue
                    print("DIFF", group, rel)
                else:
                    print("MISSING", group, rel)
                changed = True
            print(group, "same", same, "/", len(files))
    if args.internal:
        good = 0
        for rel, expect in esp.items():
            require(re.fullmatch(r"EFI/UniXNU/[A-Za-z0-9_./-]+", rel) and ".." not in rel, "EFI path")
            file = args.internal / rel
            if not file.is_file() or digest(file) != expect:
                print("CHECK", rel)
                changed = True
            else:
                good += 1
        print("Second ESP matches", good, "/", len(esp))
    return 2 if changed else 0

if __name__ == "__main__":
    sys.exit(main())
