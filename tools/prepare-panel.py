"""Make private 83ED panel profiles from this computer's own unpacked Apple device tree."""
import argparse
from pathlib import Path
import struct

U32 = struct.Struct("<I")
NODE = struct.Struct("<II")
FIELD = struct.Struct("<32sI")
PRODUCT = ("device-tree", "product")
SHAPE = {
    "front-cam-offset-from-center": struct.pack("<5I", 0, 10977, 226, 100, 0),
    "has-round-cornered-mac-display": U32.pack(1),
    "partially-occluded-display": U32.pack(1),
}
SUBTYPE = "artwork-device-subtype"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def decode(data):
    """Return node offsets and full field ranges, preserving padding byte-for-byte."""
    nodes = {}
    pos = 0

    def take(n):
        nonlocal pos
        require(0 <= n <= len(data) - pos, "Truncated ADT")
        pos += n
        return data[pos - n:pos]

    def node(parent):
        start = pos
        n, children = NODE.unpack(take(NODE.size))
        require(len(parent) < 32 and 0 < n <= 2048 and children <= 2048, "Unexpected ADT layout")
        props = {}
        for i in range(n):
            begin = pos
            key, size = FIELD.unpack(take(FIELD.size))
            key = key.split(b"\0", 1)[0].decode("ascii")
            require(key and key not in props and (i or key == "name"), "Invalid property list")
            value = take((size + 3) & ~3)[:size]
            props[key] = (value, begin, pos)
        path = parent + (props["name"][0].rstrip(b"\0").decode("ascii"),)
        require(path not in nodes, "Duplicate node")
        nodes[path] = (start, props)
        for _ in range(children):
            node(path)

    node(())
    require(pos == len(data) and PRODUCT in nodes, "Expected a raw Apple device tree")
    return nodes


def values(nodes):
    return {p: {k: v[0] for k, v in props.items()} for p, (_, props) in nodes.items()}


def profiles(data):
    src = decode(data)
    expected = values(src)
    pos, props = src[PRODUCT]
    for key, val in {
        "unique-model": b"K114cAP\0",
        "fdr-product-type": b"Mac17,11\0",
        "artwork-scale-factor": U32.pack(2),
        SUBTYPE: U32.pack(1986),
        **SHAPE,
    }.items():
        require(expected[PRODUCT].get(key) == val, "Panel profile differs at " + key)
    top = bytearray(data)
    for _, start, end in sorted((props[k] for k in SHAPE), key=lambda row: -row[1]):
        del top[start:end]
    U32.pack_into(top, pos, len(props) - len(SHAPE))
    for key in SHAPE:
        del expected[PRODUCT][key]
    control = decode(top)
    require(values(control) == expected, "Unexpected control tree changes")
    offset = control[PRODUCT][1][SUBTYPE][1] + FIELD.size
    zero = bytearray(top)
    U32.pack_into(zero, offset, 0)
    expected[PRODUCT][SUBTYPE] = U32.pack(0)
    require(values(decode(zero)) == expected, "Unexpected neutral tree changes")
    require(zero[:offset] + U32.pack(1986) + zero[offset + 4:] == top, "Reversal failed")
    return bytes(top), bytes(zero)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("adt", type=Path, help="private kc-26, kc-b7, kc-b38 or kc-m34 .macho.adt")
    parser.add_argument("--dest", type=Path, help="new private directory outside this checkout")
    args = parser.parse_args()
    f = args.adt
    require(f.name in ("kc-26.macho.adt", "kc-b7.macho.adt", "kc-b38.macho.adt", "kc-m34.macho.adt"), "Unexpected KC filename")
    require(f.is_file() and f.stat().st_size <= 2**20, "Expected a small regular ADT file")
    raw = f.read_bytes()
    top, zero = profiles(raw)
    print("Verified .adt / .top / .zro lengths", len(raw), len(top), len(zero))
    if args.dest is None:
        return
    dest = args.dest.resolve()
    require(not dest.is_relative_to(Path(__file__).resolve().parents[1]), "Use private storage outside Git")
    dest.mkdir(mode=0o700, exist_ok=False)
    for ext, data in [(".top", top), (".zro", zero)]:
        if ext == ".top" and f.name == "kc-m34.macho.adt":
            continue
        path = dest / (f.stem + ext)
        with path.open("xb") as out:
            out.write(data)
        require(path.read_bytes() == data, "Readback failed")
    print("Private files created. No boot files or firmware settings were changed.")


if __name__ == "__main__":
    main()
