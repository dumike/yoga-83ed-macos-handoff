"""Check the 17 Dec shutdown handoff offline. Never run the target service."""
import argparse
import copy
from pathlib import Path
import runpy
import struct
import uuid
import tomllib

ROOT = Path(__file__).resolve().parents[1]
KIT = runpy.run_path(str(ROOT / "tools/prepare-second.py"))
V = KIT["VERIFY"]
check, sha = V["check"], V["sha"]


def menu_check(record, files):
    rel = "EFI/UniXNU/y83top.toml"
    previous = V["MENU"].read_bytes()
    current = (ROOT / "config/26c60-shutdown/y83top.toml").read_bytes()
    check(sha(previous) == files[rel], "migration menu")
    check(record["shutdown_update"] == {rel: sha(current)}, "only the menu changed at shutdown maintenance")
    expected = tomllib.loads(previous.decode("ascii"))
    menu = tomllib.loads(current.decode("ascii"))
    entries = expected["entry"]
    check([e["id"] for e in entries] == ["macos", "working", "original", "noshape", "exit", "reset"],
          "initial menu order")
    del entries[2:4]
    expected["ui"]["title"] = "Yoga 83ED - macOS"
    entries[0]["title"] = "1  macOS 27.3  (32 GB, 90 Hz)"
    entries[1]["title"] = "2  macOS  (previous kernel, 90 Hz)"
    old = entries[0]["args"]
    new = old.replace(" x1e-gpu-slumber=0 ", " x1e-shutdown-timeout=90 ")
    entries[0]["args"] = new
    check(menu == expected, "unexpected change to main, fallback, action or loader")
    check(menu["boot"]["default"] == "macos" and menu["boot"]["timeout"] == record["profile"]["menu_timeout_s"] == 10,
          "menu default and countdown")
    check(record["profile"]["shutdown_timeout_s"] == 90 and
          [a for a in new.split() if a.startswith("x1e-shutdown-timeout=")] == ["x1e-shutdown-timeout=90"],
          "shutdown timer")
    check(len(old) == record["profile"]["arg_bytes_before"] == 1004 and
          len(new) == record["profile"]["arg_bytes_after"] == 1010 <= 1023, "ASCII boot arguments")
    for args, field in [(old, "old_bootargs_sha256_with_lf"), (new, "bootargs_sha256_with_lf")]:
        suffix = " y83-panel=2"
        check(args.endswith(suffix), "panel selector")
        check(sha((args.removesuffix(suffix) + "\n").encode("ascii")) == record["profile"][field],
              "effective bootargs " + field)
    return entries[1]["args"]


def audio_check(record, fallback_args, folder, require_90):
    active = KIT["audio"]()
    guard = record["audio_guard"]
    check(sha((ROOT / "macos/local.yoga83ed.audio-awdl.plist").read_bytes()) == guard["plist_sha256"],
          "unchanged audio job")
    before, after = guard["before"], guard["after"]
    check(before["launch_exit"] == 4 and after["launch_exit"] == 0 and after["audio_stage"] == 70
          and after["audio_err"] == after["period_err"] == 0 and after["speaker_ready"] and after["mic_ready"],
          "audio record")
    check(after["sns_ok"] == after["sns_requests"] == 11 and after["sns_errors"] == 0
          and after["als_reports"][1] > after["als_reports"][0], "sensor record")
    variants = [KIT["menus"](flag) for flag in (False, True)]
    for first, final in variants:
        for raw in (first, final):
            KIT["check_audio_menu"](raw, active)
            check(tomllib.loads(raw.decode())["entry"][1]["args"] == fallback_args, "legacy profile")
    expected = KIT["shutdown_files"]()
    if folder:
        for name, data in expected.items():
            path = folder / name
            check(path.is_file() and not path.is_symlink() and path.read_bytes() == data,
                  "missing or changed kit file " + name)
        pair = tuple((folder / name).read_bytes() for name in ("y83top.toml", "after-acceptance.toml"))
        check(pair in variants, "second kit menus changed or mixed")
        check((folder / "yoga83ed-audio-awdl").read_bytes() == active, "second kit audio script is stale or changed")
        check(not require_90 or pair == variants[1], "expected a 90s kit, found migration menus")
        print("OK second kit: menu pair, audio script, shutdown patches and tests:",
              "90s" if pair == variants[1] else "migration")


def check_fix(fix, base, kernel, previous):
    check(fix["upstream"] == base["board"] and fix["os"] == "26C60" and fix["darwin"] == "27.3.0"
          and fix["previous_kernel_sha256"] == previous != fix["kernel_sha256"], "kernel lineage")
    before, disk, live, off = (fix[k] for k in ("before", "readback", "runtime", "poweroff"))
    check(before["timeout_seconds"] == fix["vfs"]["timeout_seconds"] == 90 and
          before["last_vfs"] == "vfs_unmountall_2" and before["last_action"] == "PSCI SYSTEM_RESET",
          "90s recurrence")
    check(disk["files"] == 34 and disk["changed_files"] == [kernel] and disk["fallback"] == 2
          and all(disk[k] for k in ("both_fats_equal", "firmware_and_gpt_unchanged",
                                     "rollback_rehearsal", "boot_args_unchanged")), "readback scope")
    check(live["loaded_uuid_matches"] == live["kpi"] + live["apple_kexts"] + live["board_kexts"] == 87
          and live["launchd_runs"] == 1 and live["launchd_exit"] == live["audio_error"] == 0
          and live["audio_stage"] == 70 and live["sensor_requests"] == live["sensor_responses"] == 11
          and live["sensor_errors"] == live["sensor_ro_errors"] == 0
          and live["sensor_ro_copy"] >= live["sensor_ro_free"] > 0, "first boot sample")
    check(off["observed_passes"] == 1 and off["quick_power_light_off"] and
          off["observation_seconds_reported"] == 60 and not off["unexpected_restart_observed"]
          and not off["clean_unmount_checked_on_following_boot"] and not off["consecutive_series_verified"],
          "reported power-off sample and limits")


def kc_check(path):
    """Locate mandatory markers in the expected fileset members. Not a signature check."""
    data = path.read_bytes()

    def commands(start, kind):
        check(0 <= start <= len(data) - 32, "KC header bounds")
        magic, cpu, _, filetype, count, length = struct.unpack_from("<6I", data, start)
        check((magic, cpu, filetype) == (0xFEEDFACF, 0x0100000C, kind), "ARM64 Mach-O type")
        pos, end = start + 32, start + 32 + length
        check(end <= len(data) and count <= length // 8, "KC load command table")
        for _ in range(count):
            check(pos + 8 <= end, "KC load command header")
            cmd, size = struct.unpack_from("<II", data, pos)
            check(8 <= size <= end - pos, "KC load command size")
            yield cmd, pos, size
            pos += size
        check(pos == end, "KC load command end")

    kernel = b"com.apple.kernel"
    display = b"com.x1e.driver.GopDisplay"
    needed = {
        (kernel, b"__TEXT"): (b"Darwin Kernel Version 27.3.0:",),
        (kernel, b"__TEXT_EXEC"): (b"x1e-shutdown-timeout", b"vfs=%s wait=%s", b"vnode-iocount\0",
                                    b"fs-unmount\0", b"mount-iterdrain\0"),
        (display, b"__TEXT"): (b"roCopy=%u roFree=%u roErr=%u",),
    }
    found = set()
    build_id = None
    for cmd, pos, size in commands(0, 12):  # MH_FILESET
        if cmd != 0x80000035:  # LC_FILESET_ENTRY
            continue
        check(size >= 32, "fileset entry")
        offset, name_at = struct.unpack_from("<QI", data, pos + 16)
        check(32 <= name_at < size, "fileset name")
        name = data[pos + name_at:pos + size].split(b"\0", 1)[0]
        if name not in (kernel, display):
            continue
        for op, at, width in commands(offset, 2 if name == kernel else 11):
            if op == 0x1B and name == kernel:  # LC_UUID
                check(width == 24 and build_id is None, "kernel build UUID")
                build_id = str(uuid.UUID(bytes=data[at + 8:at + 24])).upper()
            if op != 0x19:  # LC_SEGMENT_64
                continue
            check(width >= 72, "fileset segment")
            key = (name, data[at + 8:at + 24].rstrip(b"\0"))
            if key not in needed:
                continue
            start, length = struct.unpack_from("<QQ", data, at + 40)
            check(key not in found and start + length <= len(data), "fileset segment bounds")
            for marker in needed[key]:
                check(data.find(marker, start, start + length) >= 0,
                      "missing KC marker in " + name.decode() + ": " + marker.rstrip(b"\0").decode())
            found.add(key)
    check(found == set(needed) and build_id, "missing kernel or GopDisplay segment/UUID")
    print("OK KC markers only: 27.3.0, watchdog/VFS and sensor snapshot counters")
    print("Kernel build UUID", build_id, "KC SHA-256", sha(data))
    return build_id


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--internal", type=Path, help="private directory containing EFI/ after the shutdown update")
    parser.add_argument("--menu-snapshot", action="store_true", help="audit the older 90s pre-fix copy")
    parser.add_argument("--kit", type=Path, help="check generated menus, audio wrapper, patches and tests")
    parser.add_argument("--require-90", action="store_true", help="reject a migration-profile kit")
    parser.add_argument("--kc", type=Path, help="check a 26C60 main KC for both local patch markers")
    args = parser.parse_args()
    if args.menu_snapshot and (not args.internal or args.kc):
        parser.error("--menu-snapshot needs --internal and cannot check a post-fix --kc")
    if args.require_90 and not args.kit:
        parser.error("--require-90 needs --kit")
    fix = V["read_json"]("26c60-shutdown-fix.json")
    check(fix["base"] == "26c60-shutdown.json", "menu record")
    record = V["read_json"](fix["base"])
    check(record["base"] == "26c60-internal.json", "prior record")
    base = V["read_json"](record["base"])
    files = copy.copy(base["internal_sha256_before_reboot"])
    kernel = "EFI/UniXNU/Payloads/kc-26.macho"
    delta = record["earlier_kernel_update"]
    check(len(files) == record["base_count"] == 34 and list(delta) == [kernel] and
          delta[kernel] != files[kernel], "separate earlier kernel update")
    fallback_args = menu_check(record, files)
    audio_check(record, fallback_args, args.kit, args.require_90)
    check_fix(fix, base, kernel, delta[kernel])
    print("OK records: 10s menu, 90s timer, 1010 B, fallback, audio, main KC delta and one reported power-off")
    if args.kc:
        kc_check(args.kc)
    if args.internal:
        files.update(delta)
        files.update(record["shutdown_update"])
        if not args.menu_snapshot:
            files[kernel] = fix["kernel_sha256"]
        V["audit_copy"](args.internal, {"internal_sha256_before_reboot": files})
        if not args.menu_snapshot:
            check(kc_check(args.internal / kernel) == fix["main_kernel_uuid"], "first kernel UUID")
        else:
            print("Historical 90s menu snapshot only, before the kernel fix")


if __name__ == "__main__":
    main()
