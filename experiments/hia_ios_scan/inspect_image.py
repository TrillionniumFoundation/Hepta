"""Read-only arm64 Mach-O symbol and instruction checks after linking for iOS."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from


HERE = Path(__file__).resolve().parent


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pin(data):
    return sha256(data).hexdigest()


def inspect(image):
    objects = json.loads((HERE / "objects.json").read_bytes())
    expected = {"_" + fn["name"]: fn for x in objects.values() for fn in x["functions"]}
    require(len(expected) == 18, "function domain")
    header = unpack_from("<8I", image)
    require(header[:4] == (0xfeedfacf, 0x0100000c, 0, 2) and header[4] <= 128
            and 32 + header[5] <= len(image), "arm64 executable")
    at = 32
    sections = []
    symbols = version = None
    for _ in range(header[4]):
        kind, size = unpack_from("<II", image, at)
        require(size >= 8 and size % 8 == 0 and at + size <= 32 + header[5], "load command")
        if kind == 0x32:
            require(version is None and size >= 24, "build version command")
            version = unpack_from("<3I", image, at+8)
        if kind == 2:
            require(symbols is None and size == 24, "symbol table")
            symbols = unpack_from("<4I", image, at+8)
        if kind == 0x19:
            require(size >= 72, "segment size")
            nsects, = unpack_from("<I", image, at+64)
            require(72+80*nsects == size, "section count")
            for j in range(nsects):
                sections.append(unpack_from("<16s16sQQI", image, at+72+j*80))
        at += size
    require(at == 32+header[5] and version is not None and version[0:2] == (2, 16 << 16)
            and symbols is not None, "iOS device profile")
    table, count, strings, extent = symbols
    require(table + 16*count <= len(image) and strings + extent <= len(image), "symbol bounds")
    by_name = {}
    for j in range(count):
        idx, kind, section, _, address = unpack_from("<IBBHQ", image, table+16*j)
        require(idx < extent, "string index")
        key = image[strings+idx:image.index(b"\0", strings+idx, strings+extent)].decode("utf-8")
        if not key.startswith("_count_"):
            continue
        require(key in expected and key not in by_name and kind == 15 and 1 <= section <= len(sections),
                "unexpected export")
        name, segment, start, length, offset = sections[section-1]
        require(name.rstrip(b"\0") == b"__text" and segment.rstrip(b"\0") == b"__TEXT", "code section")
        fn = expected[key]
        require(start <= address and address + fn["bytes"] <= start+length and offset + length <= len(image),
                "function extent")
        pos = offset + address-start
        digest = pin(image[pos:pos+fn["bytes"]])
        require(fn["sha256"] == digest, "different linked text " + key)
        by_name[key] = {"offset": pos, "bytes": fn["bytes"], "sha256": digest}
    require(set(by_name) == set(expected), "missing symbol")
    return {"probe_sha256": pin(image), "probe_bytes": len(image), "objects_sha256": pin(
                (HERE / "objects.json").read_bytes()), "target": "arm64-apple-ios16.0",
            "sdk": list((version[2] >> 16, (version[2] >> 8) & 255, version[2] & 255)),
            "functions": by_name, "device_execution": False, "simulator_execution": False,
            "application_installed": False, "status": "LINKED_TEXT_VERIFIED"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("probe", type=Path)
    a = p.parse_args()
    print(json.dumps(inspect(a.probe.read_bytes()), indent=2, sort_keys=True))
