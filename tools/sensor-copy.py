"""Reproduce the three 83ED edits in a new local folder from a 62-file snapshot.
No system install. No network access. No Windows partition access is needed.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import re

EXPECTED = "61bd3feb042e81add1a749c11ef622f7f140b20b182e0f8cd67b4dab4fa935c6"
TMD = "16898216a036690155c69533b52c436acfdfbd0c2863a357cd1b1bdd849bd344"

def load_copy(src):
    if src.is_symlink() or not src.is_dir():
        raise ValueError("expected a local directory")
    data = {}
    for path in src.iterdir():
        if (not re.fullmatch(r"[A-Za-z0-9_-]+(?:\.json|\.lst)?", path.name)
                or path.is_symlink() or not path.is_file() or path.stat().st_size > 11521):
            raise ValueError("unexpected input")
        data[path.name] = path.read_bytes()
    if len(data) != 62 or sum(n.endswith(".json") for n in data) != 60:
        raise ValueError("expected exactly 60 JSONs plus two registry files")
    return data

def repair(data):
    result = dict(data)
    for name, count in (("sns_reg_config",10), ("json.lst",69)):
        if result[name].count(b"\r\n") != count:
            raise ValueError("unexpected CRLF count or already converted")
        result[name] = result[name].replace(b"\r\n",b"\n")
    name = "tmd2755.json"
    if len(result[name]) != 1050:
        raise ValueError("unexpected tmd2755.json input length")
    result[name] += b"}"
    if sha256(result[name]).hexdigest() != TMD:
        raise ValueError("different tmd2755.json revision")
    for name, raw in result.items():
        if name.endswith(".json"):
            json.loads(raw)
    manifest = "".join(f"{sha256(result[n]).hexdigest()}  {n}\n" for n in sorted(result))
    if sha256(manifest.encode("ascii")).hexdigest() != EXPECTED:
        raise ValueError("output would differ from the verified set")
    return result

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    if args.destination.resolve().is_relative_to(args.source.resolve()):
        raise SystemExit("destination must be outside the input directory")
    checked = repair(load_copy(args.source))
    args.destination.mkdir(mode=0o700, exist_ok=False)
    for name, raw in checked.items():
        with (args.destination/name).open("xb") as stream:
            stream.write(raw)
    if load_copy(args.destination) != checked:
        raise SystemExit("readback failed")
    print("Verified local copy", EXPECTED)
