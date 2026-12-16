"""Reproduce the two pairs of display files from the pinned board source, offline."""
import hashlib
import plistlib
import struct
import subprocess
import sys
from pathlib import Path

if len(sys.argv) != 3:
    raise SystemExit("Usage: python3 tools/prepare-hidpi.py BOARD_CHECKOUT NEW_OUTPUT_DIRECTORY")
revision = "3563c007c6de461a9c6899f8e0ffe091dbd8e971"
script = subprocess.check_output(["git", "-C", sys.argv[1], "show",
                                  revision + ":tools/perf-suite/hidpi-override.sh"])
snippet = script.split(b"<<'PY'\n", 1)[1].split(b"\nPY\n", 1)[0]
# Require the exact reviewed generator before running the upstream Python block.
if hashlib.sha256(snippet).hexdigest() != "f6949f383bb78ebdf9b854cfb277f23f0ff55db1d684d92e86ac85c2ff835078":
    raise SystemExit("Unexpected HiDPI generator")
expected = {"a068": "eb087f20470478ee8340f6045874d366470d9572f2937c0349c4101ce51c974b",
            "756e6b6e": "1fd9a0ee02f5856a4137787b389c73d0ead09dac6584f577c768515667aa1319"}
result = {}
for product_id, checksum in expected.items():
    data = subprocess.check_output([sys.executable, "-I", "-c", snippet.decode(), "0x"+product_id])
    if hashlib.sha256(data).hexdigest() != checksum:
        raise SystemExit("Unexpected plist bytes. Check the Python/plistlib version.")
    parsed = plistlib.loads(data)
    sizes = [struct.unpack(">II", v[:8]) for v in parsed["scale-resolutions"]]
    if (parsed["DisplayVendorID"] != 0x610 or parsed["DisplayProductID"] != int(product_id, 16)
            or len(set(sizes)) != 9 or (2944, 1840) not in sizes):
        raise SystemExit("Unexpected panel or display modes")
    for suffix in ("", ".plist"):
        result["DisplayProductID-" + product_id + suffix] = data
out = Path(sys.argv[2])
out.mkdir(exist_ok=False)
for name, data in result.items():
    with (out / name).open("xb") as f:
        f.write(data)
    if (out / name).read_bytes() != data:
        raise SystemExit("Output mismatch")
print("OK: 4 offline files, 9 presets each. Nothing installed.")
