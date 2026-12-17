"""Check the 17 Dec shutdown handoff offline. Never run the target service."""
import argparse
import copy
from pathlib import Path
import runpy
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


def audio_check(record, fallback_args, folder):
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
    if folder:
        pair = tuple((folder / name).read_bytes() for name in ("y83top.toml", "after-acceptance.toml"))
        check(pair in variants, "second kit menus changed or mixed")
        check((folder / "yoga83ed-audio-awdl").read_bytes() == active, "second kit audio script is stale or changed")
        print("OK second kit menu pair and audio script:", "90s" if pair == variants[1] else "migration")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--internal", type=Path, help="private directory containing EFI/ after the shutdown update")
    parser.add_argument("--kit", type=Path, help="check a generated second-machine menu pair and audio script")
    args = parser.parse_args()
    record = V["read_json"]("26c60-shutdown.json")
    check(record["base"] == "26c60-internal.json", "prior record")
    base = V["read_json"](record["base"])
    files = copy.copy(base["internal_sha256_before_reboot"])
    kernel = "EFI/UniXNU/Payloads/kc-26.macho"
    delta = record["earlier_kernel_update"]
    check(len(files) == record["base_count"] == 34 and list(delta) == [kernel] and
          delta[kernel] != files[kernel], "separate earlier kernel update")
    fallback_args = menu_check(record, files)
    audio_check(record, fallback_args, args.kit)
    print("OK offline: 10s menu, 90s shutdown, 1010 B, bootargs digest, fallback, installed audio record and both kit profiles")
    if args.internal:
        files.update(delta)
        files.update(record["shutdown_update"])
        V["audit_copy"](args.internal, {"internal_sha256_before_reboot": files})


if __name__ == "__main__":
    main()
