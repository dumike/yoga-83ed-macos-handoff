"""Offline verifier for the second 83ED native CMIO camera handoff."""
import hashlib
import json
import sys
import tomllib
from pathlib import Path

if not __debug__ or len(sys.argv) != 1:
    raise SystemExit("Usage: python3 tools/verify-second-camera.py (without -O)")

repo = Path(__file__).resolve().parents[1]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


ev = json.loads((repo / "evidence/second-camera-cmio.json").read_text(encoding="utf-8"))
prev_path = repo / ev["menu"]["previous_path"]
new_path = repo / ev["menu"]["updated_path"]

assert sha256_file(prev_path) == ev["menu"]["previous_sha256"], "previous menu sha256 mismatch"
assert sha256_file(new_path) == ev["menu"]["updated_sha256"], "updated menu sha256 mismatch"

prev_menu = tomllib.loads(prev_path.read_text(encoding="utf-8"))
new_menu = tomllib.loads(new_path.read_text(encoding="utf-8"))

assert new_menu["boot"]["default"] == prev_menu["boot"]["default"] == "fix48"
assert new_menu["boot"]["timeout"] == prev_menu["boot"]["timeout"] == 20
assert new_menu["driver"] == prev_menu["driver"]

prev_entries = prev_menu["entry"]
new_entries = new_menu["entry"]
assert len(new_entries) == len(prev_entries) + 1

# Entries 1..5 and trailing exit/reset must be identical
assert new_entries[:5] == prev_entries[:5], "entries 1..5 changed unexpectedly"
assert new_entries[6:] == prev_entries[5:], "trailing action entries changed unexpectedly"

fix48 = new_entries[4]
cam2051 = new_entries[5]
assert fix48["id"] == "fix48" and cam2051["id"] == "cam2051"
assert cam2051["type"] == "xnu" and cam2051["path"] == fix48["path"] == "Payloads/kc-fix.macho"
assert cam2051["enabled"] is True

# Args must differ ONLY in lp-sip0=2050 -> lp-sip0=2051
assert fix48["args"].replace("lp-sip0=2050", "lp-sip0=2051", 1) == cam2051["args"]
assert "lp-sip0=2051" in cam2051["args"].split()
assert "lp-sip0=2050" not in cam2051["args"].split()

# Verify default entry 5 bootargs hash matches audio/ALS allowlist expectation
stripped_args = " ".join(t for t in fix48["args"].split() if not t.startswith("y83-panel="))
args_sha = hashlib.sha256((stripped_args + "\n").encode("utf-8")).hexdigest()
assert args_sha == ev["observations"]["entry_5_default_lp_sip0_2050_after_reboot"]["bootargs_sha256_with_lf"]

assert ev["cmio_bundles"]["apple_developer_account_required"] is False
assert ev["observations"]["entry_5_default_lp_sip0_2050_after_reboot"]["second_runtime_entry_5_exit_code"] == 0
assert ev["observations"]["entry_5_default_lp_sip0_2050_after_reboot"]["second_runtime_fixed_files_ok"] == 113

print("OK: second-camera menu (entry 6 cam2051 only, default fix48 preserved), hashes, and evidence verified")
