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
for line in (repo/"evidence/SHA256SUMS").read_text(encoding="utf-8").splitlines():
    checksum, name = line.split("  ",1)
    verify_file(repo/name,checksum)
print("OK: handoff hashes, 4 entries, launchd, 2 boot records, 11 kernel records / 35 samples")
if len(sys.argv) == 2:
    for path, expected in boot["tested_files_sha256"].items():
        verify_file(Path(sys.argv[1])/path, expected)
    print("OK: all 3 rebuilt files match the tested machine")
