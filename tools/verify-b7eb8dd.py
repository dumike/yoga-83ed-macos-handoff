"""Read-only checks for the 2026-12-17 83ED manifest. Python >= 3.11."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import tomllib

repo = Path(__file__).resolve().parents[1]
data = json.loads((repo / "evidence/b7eb8dd.json").read_text(encoding="utf-8"))
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--internal", type=Path, help="private internal copy containing EFI/")
parser.add_argument("--external", type=Path, help="private external copy containing EFI/")
args = parser.parse_args()


def check(ok, what):
    if not ok:
        raise SystemExit("FAIL " + what)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


check(data["source"]["board"].startswith("b7eb8dd"), "board")
check(data["internal_default_profile"] == data["tested_profile"] == "legacy", "internal profile")
trial = json.loads((repo / "evidence/26c60-trial.json").read_text(encoding="utf-8"))
ext = trial["external"]
check(trial["board"] == data["source"]["board"], "trial source")
check(data["external_boot_tested"] and ext["booted"] and not ext["control_booted"], "trial status")
check(not trial["internal"]["changed_during_trial"], "internal unchanged")
check(ext["darwin"] == ext["kpi"] == "27.3.0", "trial profile")
check(ext["offline_static_samples"] == data["static_samples"], "same sample set")
check(ext["kc"] == data["external"]["EFI/UniXNU/" + ext["path"]], "trial KC")
loaded = trial["loaded"]
check(loaded["KPI"] + loaded["Apple"] + len(loaded["board"]) == loaded["total"] == 92, "loaded count")
check("com.x1e.driver.CdspNpu" in loaded["board"], "CdspNpu loaded")
npu = trial["npu"]
check(npu["standalone"] and not npu["apple_service_replaced"], "standalone scope")
runs = npu["runs"]
check(len(runs) == 3 and all(x["exit_code"] == x["stress_failures"] == 0 for x in runs), "three runs")
check(sum(x["stress_calls"] for x in runs) == 1500, "HMX stress count")
check(not npu["numerical_checks_all_passed"] and not data["external_numeric_checks_all_passed"]
      and all(x["w8a8_max"] > 0.05 and x["pack_q4_max"] > 0 for x in runs), "known deviations recorded")
check(data["default_series_count"] == 42 and not data["extra_0034"], "series")
samples = data["static_samples"]
check(len(samples) == 11 and sum(samples.values()) == 35, "recorded sample counts")
for name in ("X1EWifi-83ED.patch", "X1EWifiAwdl-83ED.patch"):
    check(sha((repo / "patches" / name).read_bytes()) == data["wifi_patches"][name], name)
au = data["audio"]
patch = (repo / "patches/b7eb8dd-audio-allowlist.patch").read_bytes()
check(sha(patch) == au["allowlist_patch"], "allowlist patch")
old = (repo / "macos/yoga83ed-audio-awdl").read_bytes()
insert = [line[1:] for line in patch.splitlines(True) if line.startswith(b"+ ")]
anchor = b'case "$(sysctl -n kern.bootargs | shasum -a 256 | cut -d\' \' -f1)" in\n'
check(len(insert) == 1 and old.count(anchor) == 1, "allowlist anchor")
check(au["active_args_sha256_with_lf"].encode() in insert[0], "argument digest")
check(sha(old.replace(anchor, anchor + insert[0])) == au["active_script"], "recorded audio script")
base = "EFI/UniXNU/"
for group, prefixes, extra in (
    ("internal", ["b7"], ["EFI/UniXNU/Y83TOP.efi", base + "y83top.toml"]),
    ("external", ["26", "ctl"], ["EFI/BOOT/BOOTAA64.EFI", base + "y83ram.toml"]),
):
    record = data[group]
    required = {base + "Drivers/Y83B7.efi", *extra}
    for prefix in prefixes:
        key = base + "Payloads/kc-" + prefix + ".macho"
        required.update(key + ext for ext in ("", ".adt", ".zro", ".gpuaddon", ".trustcache"))
        for suffix in (".gpuaddon", ".trustcache"):
            check(record[key + suffix] == data["internal"][base + "Payloads/kc-b7.macho" + suffix], key + suffix)
        check(record[key + ".adt"] != record[key + ".zro"], key + " panel")
    check(record[base + "Drivers/Y83B7.efi"] == data["internal"][base + "Drivers/Y83B7.efi"], "driver")
    check(set(record) == required, group + " file list")
    check(all(re.fullmatch("[a-f0-9]{64}", digest) for digest in record.values()), group + " digests")
    directory = getattr(args, group)
    if directory is None:
        continue
    for rel, digest in record.items():
        file = directory / rel
        check(file.is_file() and file.resolve().is_relative_to(directory.resolve()), rel)
        with file.open("rb") as fp:
            check(hashlib.file_digest(fp, "sha256").hexdigest() == digest, rel)
    cfg = tomllib.loads((directory / extra[1]).read_text(encoding="utf-8"))
    check(cfg["driver"][0]["path"] == "Drivers/Y83B7.efi", group + " driver")
    profile = trial[group]
    check(cfg["boot"]["default"] == profile["menu_default_id"], group + " menu default")
    if group == "external":
        check(cfg["entry"][ext["entry_number"] - 1]["id"] == ext["entry_id"], "USB trial entry")
        files = [rel for rel in required if rel.startswith(base + ext["path"])]
        check(sum((directory / rel).stat().st_size for rel in files) == ext["bundle_bytes"], "bundle size")
    first = 0 if group == "internal" else 3
    for index, name in enumerate(prefixes, first):
        item = cfg["entry"][index]
        check(item["path"] == "Payloads/kc-" + name + ".macho", group + " path")
        cmd = item["args"]
        check(cmd.endswith(" y83-panel=2") and "x1e-camera=3" in cmd.split(), "opt-in flags")
        check(sha((cmd.removesuffix(" y83-panel=2") + "\n").encode()) == au["active_args_sha256_with_lf"], "args")
    print(f"OK {group}: {len(record)} selected files in private copy")
print("OK historical evidence and manifests. The external trial recorded W8A8 and Q4 conversion errors.")
print("Historical external trial only. For the current internal record run tools/verify-26c60.py.")
