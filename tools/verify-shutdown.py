"""Check the 17 Dec shutdown handoff offline. Never run the target service."""
import argparse
import copy
import difflib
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


def audio_check(record, fallback_args):
    active = KIT["audio"]()
    info = record["audio_guard"]
    old = record["profile"]["old_bootargs_sha256_with_lf"]
    new = record["profile"]["bootargs_sha256_with_lf"]
    fallback = sha((fallback_args.removesuffix(" y83-panel=2") + "\n").encode("ascii"))
    line = f"    {old}) display=panel ;;\n".encode()
    check(sha(active) == info["last_verified_sha256"] and active.count(line) == 1 and
          new.encode() not in active and fallback.encode() in active, "previous allowlist")
    candidate = active.replace(line, line.replace(old.encode(), new.encode()) + line)
    name = "macos/yoga83ed-audio-awdl"
    diff = difflib.unified_diff(active.decode().splitlines(True), candidate.decode().splitlines(True),
                                "a/" + name, "b/" + name)
    check("".join(diff).encode() == (ROOT / "patches/26c60-shutdown-audio.patch").read_bytes(),
          "candidate must add only the new panel digest")
    check(sha(candidate) == info["candidate_sha256"] and info["candidate_installed"] is False,
          "candidate status")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--internal", type=Path, help="private directory containing EFI/ after the shutdown update")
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
    audio_check(record, fallback_args)
    print("OK offline: 10s menu, 90s shutdown, 1010 B, bootargs digest, fallback, uninstalled audio candidate")
    if args.internal:
        files.update(delta)
        files.update(record["shutdown_update"])
        V["audit_copy"](args.internal, {"internal_sha256_before_reboot": files})


if __name__ == "__main__":
    main()
