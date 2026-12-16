"""Validate handoff files offline. An optional path checks a rebuilt out/ directory."""
import hashlib
import json
import plistlib
from pathlib import Path
import sys
import tomllib

if not __debug__ or len(sys.argv) > 2:
    raise SystemExit("Usage: python3 tools/verify.py [EFI_OUTPUT_ROOT] (without -O)")

repo = Path(__file__).resolve().parents[1]

def read_json(name):
    return json.loads((repo / name).read_text(encoding="utf-8"))

def sha(data):
    return hashlib.sha256(data).hexdigest()

def verify_file(file, expected):
    if sha(file.read_bytes()) != expected:
        raise SystemExit(f"File differs from recorded version: {file.name}")

baseline = read_json("baseline.json")
observations = read_json(baseline["evidence"])
service = baseline["local_service"]
boot = baseline["boot"]
with (repo / boot["menu_config"]).open("rb") as f:
    menu = tomllib.load(f)
assert menu["boot"]["default"] == boot["default_in_unixnu"]
assert menu["boot"]["timeout"] == boot["timeout_seconds"]
assert menu["driver"][0]["path"] == "Drivers/Y83RAM.efi"
systems = [e for e in menu["entry"] if e["type"] == "xnu"]
assert len(systems) == len(boot["entries"]) == 4
for item, ref in zip(systems, boot["entries"]):
    assert item["id"] == ref["id"] and item["path"] == ref["payload"]
    assert "x1e-apfs-grow" not in item["args"]
    if "args_sha256" in ref:
        assert sha((item["args"] + "\n").encode("utf8")) == ref["args_sha256"]
        assert len(item["args"].split()) == ref["arguments"]
verify_file(repo / boot["menu_config"],boot["tested_files_sha256"]["EFI/UniXNU/y83ram.toml"])
for name, expected in service["files_sha256"].items():
    verify_file(repo / name, expected)
script = (repo / "macos/yoga83ed-audio-awdl").read_text(encoding="utf-8")
assert service["sensors_manifest_sha256"] in script
assert boot["entries"][0]["args_sha256"] in script
daemon = plistlib.loads((repo / "macos/local.yoga83ed.audio-awdl.plist").read_bytes())
assert daemon["Label"] == service["label"] and daemon["RunAtLoad"]
assert daemon["ProgramArguments"] == ["/bin/sh","/usr/local/libexec/yoga83ed-audio-awdl"]
assert [row["startup"] for row in observations["boots"]] == ["one-time","persistent"]
for row in observations["boots"]:
    assert row["adopted_pages"] == boot["adopted_pages"] and row["refused_pages"] == 0
    assert row["adopted_pages"] * row["page_bytes"] + row["boot_window_bytes"] == row["hw_memsize_usable_bytes"]
    assert row["hw_memsize_usable_bytes"] == baseline["os"]["usable_memory_bytes"]
    assert row["verified_write_read_bytes"] == 9 * 2**30 and row["swapouts"] == 0
    assert all(row["checks"].values())
kernel = observations["kernel"]
evidence = read_json("evidence/" + kernel["evidence"])
assert kernel["uuid"].lower() == evidence["kernel_uuid"]
assert kernel["patches_checked"] == len(evidence["items"]) == 11
assert sum(len(t["code_samples"]) for t in evidence["items"].values()) == kernel["samples_checked"] == 35
check = read_json(baseline["current_checks"])
assert check["menus_verified_on_disk"] == boot["common_awdl_kernel_for_internal_and_dp"]
assert boot["entries"][1]["args_sha256"] in script
assert "wifi_awdl_stats" in script and "attached=1" in script
assert "debug.x1e_boot_wdog=" not in script
assert check["display_helper"]["sha256"] == service["files_sha256"]["macos/yoga83ed-audio-awdl"]
assert systems[0]["path"] == "Payloads/kc-b38.macho"
assert systems[2]["path"] == systems[3]["path"] == "Payloads/kc-wifi.macho"
assert systems[3]["args"] == systems[0]["args"]
assert systems[0]["args"].split().count("droidvm-display-hz=90") == 1
assert "x1e-ext=2" in systems[1]["args"].split()
assert "x1e-boot-wdog=300" in systems[1]["args"].split()
second = boot["recovery_menu"]
verify_file(repo / second["path"], second["sha256"])
recovery = tomllib.loads((repo/second["path"]).read_text(encoding="utf8"))
assert recovery["driver"][0]["path"] == "Drivers/DarwinBoot.efi"
assert recovery["entry"][0]["path"] == "Payloads/kc-wifi.macho"
assert recovery["boot"]["default"] == recovery["entry"][0]["id"]
assert recovery["entry"][1]["args"] == systems[1]["args"]
assert recovery["entry"][1]["path"] == systems[1]["path"]
if boot["common_awdl_kernel_for_internal_and_dp"]:
    assert systems[0]["path"] == systems[1]["path"]
    assert recovery["entry"][3]["args"] == systems[0]["args"]
assert set(boot["payload_sha256"]) == {row["path"] for row in systems}
assert evidence["sha256"] == boot["payload_sha256"]["Payloads/kc-wifi.macho"]
assert all(x in (repo/"tools/verify-kernel.py").read_text(encoding="utf8") for x in boot["payload_sha256"].values())
assert check["first_fixed_boot"]["awdl_started"] == check["first_fixed_boot"]["awdl_attached"] == 1
for line in (repo/"evidence/SHA256SUMS").read_text(encoding="utf-8").splitlines():
    checksum, name = line.split("  ",1)
    verify_file(repo/name,checksum)
print("OK: handoff hashes, 2 menus, 2 kernel profiles, launchd, 2 boot records, 11 kernel records / 35 samples")
if len(sys.argv) == 2:
    for path, expected in boot["tested_files_sha256"].items():
        verify_file(Path(sys.argv[1])/path, expected)
    print("OK: all 3 rebuilt files match the tested machine")
