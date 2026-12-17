"""Check the first Yoga's internal migration record. Reads only local files (Python 3.11+)."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import tomllib

ROOT = Path(__file__).resolve().parents[1]
BASE = "EFI/UniXNU/"
PIN = "b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6"
EXTS = ("", ".adt", ".gpuaddon", ".trustcache", ".zro")
MENU = ROOT / "config/26c60/y83top.toml"
RAM = ROOT / "config/panel34/y83ram.toml"
PRIMARY = "Payloads/kc-26.macho"
FALLBACK = "Payloads/kc-b38.macho"


def check(ok, what):
    if not ok:
        raise SystemExit("FAIL " + what)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_json(name):
    return json.loads((ROOT / "evidence" / name).read_bytes())


def read_menu(path):
    with path.open("rb") as fp:
        return tomllib.load(fp)


def entries(path):
    return {item["id"]: item for item in read_menu(path)["entry"] if item["type"] == "xnu"}


def audit_board(board, rec):
    refs = rec["upstream_lf_sha256"]
    services = rec["installed_upstream_services_sha256"]
    check(len(services) == 7 and len(refs) == 5, "reference file counts")
    for rel, digest in (refs | services).items():
        check(sha((board / rel).read_bytes().replace(b"\r\n", b"\n")) == digest, rel)
    series = (board / "patches/xnu-x1e/series").read_text().splitlines()
    check(len(series) == 42 and not any(s.startswith("0034") for s in series), "series")
    check(all((board / "patches/xnu-x1e" / name).is_file() for name in series), "series files")
    source = entries(board / "config/unixnu.toml")
    normal = source["macos"]["args"]
    top = entries(MENU)
    check(len(normal.split()) == 57, "stock argument count")
    check(top["macos"]["args"] == normal + " x1e-camera=3 y83-panel=2", "main arguments")
    check(top["working"]["args"] == normal + " y83-panel=2", "fallback arguments")
    for path in (RAM, RAM.with_name("unixnu.toml")):
        other = entries(path)
        for key in ("macos", "macos-dp"):
            check(source[key]["args"] == other[key]["args"], key)
        safe = source["macos-safe"]["args"].split()
        extras = ["x1e-awdl-dp=4", "x1e-fb-bgra=1", "x1e-awdl=1", "x1e-wifi-aj=0", "x1e-wifi-irq=1"]
        check(sorted(safe + extras) == sorted(other["macos-wifi"]["args"].split()), "CPU mode")
    print("OK b7eb8dd reference files, 42 series entries, 7 service files, 3 menu comparisons")


def audit_record(rec):
    old = read_json("b7eb8dd.json")
    trial = read_json("26c60-trial.json")
    profile = rec["profile"]
    check(rec["board"] == old["source"]["board"] == trial["board"] == PIN, "board")
    check(profile["system"] == trial["system_build"] == "26C60", "system")
    check(profile["path"] == trial["external"]["path"] == PRIMARY, "selected payload")
    check(profile["fallback"] == FALLBACK, "fallback")
    manifest = rec["internal_sha256_before_reboot"]
    change = rec["transaction"]
    check(len(manifest) == 34 and change["unchanged_files"] == 28, "FAT counts")
    before = change["pre_change_only_or_modified"]
    header = BASE + "y83top.toml"
    check(set(before) == {header} | {BASE + "Payloads/kc-b7.macho" + x for x in EXTS}, "old files")
    bundle = {BASE + PRIMARY + ext for ext in EXTS}
    check(not (set(before) - {header}) & set(manifest), "old KC still present")
    unchanged = {p: h for p, h in manifest.items() if p not in bundle | {header}}
    check(len(unchanged) == 28 and before[header] != manifest[header], "delta")
    for path, digest in old["internal"].items():
        check((unchanged | before).get(path) == digest, "old internal " + path)
    for path in bundle | {BASE + profile["driver"]}:
        check(old["external"][path] == manifest[path], "external " + path)
    check(change["bundle_bytes"] == trial["external"]["bundle_bytes"] == 100565832, "bundle size")
    for path in (MENU, RAM, RAM.with_name("unixnu.toml")):
        check(sha(path.read_bytes()) == manifest[BASE + path.name], path.name)
        cfg = read_menu(path)
        for driver in cfg["driver"]:
            check(BASE + driver["path"] in manifest, "driver path")
        for row in entries(path).values():
            prefix = BASE + row["path"]
            panel = [t for t in row["args"].split() if t.startswith("y83-panel=")]
            tree = {(): ".adt", ("y83-panel=0",): ".adt", ("y83-panel=1",): ".top",
                    ("y83-panel=2",): ".zro"}[tuple(panel)]
            for ext in ("", ".adt", ".gpuaddon", ".trustcache", tree):
                check(prefix + ext in manifest, prefix + ext)
    top = entries(MENU)
    check(list(top) == ["macos", "working", "original", "noshape"], "internal order")
    check(read_menu(MENU)["boot"]["default"] == profile["default"] == "macos", "default")
    check(profile["loader"] in manifest and read_menu(MENU)["driver"][0]["path"] == profile["driver"], "EFI")
    check([e["path"] for e in top.values()] == [PRIMARY, FALLBACK, FALLBACK, FALLBACK], "KC order")
    args = top["macos"]["args"].split()
    check(args[-2:] == ["x1e-camera=3", "y83-panel=2"] and len(args) == 59, "menu flags")
    effective = sha((" ".join(args[:-1]) + "\n").encode())
    check(effective == profile["effective_args_lf_sha256"] == old["audio"]["active_args_sha256_with_lf"], "args")
    check(profile["audio_sha256"] == old["audio"]["active_script"], "audio")
    check(profile["metal_sha256"] == old["graphics"]["installed_executable"], "graphics")
    base, extra = rec["loaded_without_usb"], rec["added_with_usb_same_session"]
    check(len(base) == 87 and not base.keys() & extra.keys(), "base records")
    kpi = [v for k, v in base.items() if k.startswith("com.apple.kpi.")]
    check(profile["darwin"] == "27.3.0" and kpi == ["27.3.0"] * 7, "KPI")
    check({k for k in base if k.startswith("com.x1e.")} == set(trial["loaded"]["board"]), "board drivers")
    check(len([k for k in base if k.startswith("com.apple.")]) == 74, "Apple plus KPI")
    check(set(extra) == {"com.apple." + s for s in (
        "driver.AppleUSBMassStorageInterfaceNub", "driver.usb.AppleUSBHostCompositeDevice",
        "driver.usb.cdc", "driver.usb.networking", "iokit.IOSCSIBlockCommandsDevice")}, "USB delta")
    print("OK records: 28 unchanged + menu + 5 payload files, 87 loaded + 5 USB-related entries")


def audit_copy(folder, rec):
    folder = folder.resolve()
    for rel, digest in rec["internal_sha256_before_reboot"].items():
        path = folder / rel
        check(path.resolve().is_relative_to(folder) and path.is_file(), rel)
        with path.open("rb") as fp:
            check(hashlib.file_digest(fp, "sha256").hexdigest() == digest, rel)
    profiles = runpy.run_path(str(ROOT / "tools/prepare-panel.py"))["profiles"]
    for kc in (PRIMARY, FALLBACK):
        prefix = folder / BASE / kc
        control, zero = profiles(Path(str(prefix) + ".adt").read_bytes())
        check(Path(str(prefix) + ".zro").read_bytes() == zero, kc + " full height")
        if kc == FALLBACK:
            check(Path(str(prefix) + ".top").read_bytes() == control, "control tree")
    print("OK first machine's 34 recorded files and both panel profiles (other files ignored)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--board", type=Path, help="pinned Snapdragon-Hackintosh source directory")
    parser.add_argument("--internal", type=Path, help="FIRST machine's private post-migration copy containing EFI/")
    args = parser.parse_args()
    record = read_json("26c60-internal.json")
    audit_record(record)
    if args.board:
        audit_board(args.board, record)
    if args.internal:
        audit_copy(args.internal, record)
    print("Offline checks only. No live boot, hardware tests or writes.")
