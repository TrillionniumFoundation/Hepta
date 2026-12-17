"""Materialize the exact capacity-9243 fixture as data; execute no HIA/native code."""
from __future__ import annotations
import argparse
from hashlib import sha1, sha256
import json
from pathlib import Path
import struct

BASE = "288d69cc9b49379eaf22ac15d6f748ce190556d2"
EXPECTED = {
    "capacity_lib.hepta": (160309, "4a033c6ddc0dfbe11a67e73e48b3632186307528783be2227498d34cd8daf721"),
    "capacity_entry.hepta": (161566, "af9184c4e419fe7fffb39c26de3f731d68a89fb054faceef222dc62713c9b050"),
    "capacity_ref.hepta": (709, "541d9bb55bc08917428d6d43e4da8149b7f1219b8a05dff4454d8a03a606b438"),
    "capacity_monolith.hepta": (321833, "c4034e49b5aad52a64ced321c25031860a8cd3ea3b24091b46f079ed0287264c"),
    "capacity_lib.hiacpr": (160545, "7f989c279d76d838f61a174ed04dcb234b2de1f85c43d3160693375998775e6d"),
    "capacity_entry.hiacpr": (163200, "bcdc96b5551bcfee5240341bfd35bbb3720f23a0c298211164ff1ccd33479d3c"),
}


def helper(index):
    source = ('fn f%d(v0:u64) -> (u64) effects(read,write,trap) entry(b0)\n'
              'block b0(v0:u64)\n  v1:u64 = const() {"value":%d}\n') % (index, index)
    for step in range(1, 576):
        source += "  v%d:u64 = int.add.wrap(v%d,v1)\n" % (step+1, 0 if step == 1 else step)
    return source + "  ret(v576)\nend\n"


def entry(small):
    source = (
        'fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)\n'
        'block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)\n'
        '  v3:usize = buffer.len(v0)\n'
        '  v4:usize = buffer.len(v1)\n'
        '  v5:usize = const() {"value":8}\n'
        '  v6:bool = compare.lt(v3,v5)\n'
        '  v7:bool = compare.lt(v4,v5)\n'
        '  v8:bool = bool.or(v6,v7)\n'
        '  branch v8 b1() b2(v0,v1,v2)\n'
        'block b1()\n'
        '  v9:u32 = const() {"value":4294967295}\n'
        '  ret(v9)\n'
        'block b2(v10:readbuf,v11:mutbuf,v12:mutbuf)\n'
        '  v13:usize = const() {"value":0}\n'
        '  v14:u64 = buffer.load.u64.le(v10,v13)\n'
    )
    if small:
        return source + (
            '  v15:u64 = const() {"value":78200}\n'
            '  v16:u64 = int.add.wrap(v14,v15)\n'
            '  _ = buffer.store.u64.le(v11,v13,v16)\n'
            '  v17:u32 = const() {"value":8}\n'
            '  ret(v17)\nend\n'
        )
    for index in range(1, 17):
        source += '  v%d:u64 = call(v%d) {"function":"f%d"}\n' % (14+index, 13+index, index)
    return source + ('  _ = buffer.store.u64.le(v11,v13,v30)\n'
                     '  v31:u32 = const() {"value":8}\n  ret(v31)\nend\n')


def packet(module, source, imported, exported):
    source = source.encode("ascii")
    output = bytearray(struct.pack("<8s7Q", b"HIACPR01", 1, len(module), len(imported), len(exported), len(source), 0, 0))
    output.extend(module.encode("ascii"))
    for alias, provider, symbol in imported:
        output.extend(struct.pack("<22Q", len(alias), len(provider), len(symbol), 1, 1, 14, 1, *((0,)*15)))
        output.extend((alias + provider + symbol).encode("ascii"))
    for name in exported:
        output.extend(struct.pack("<2Q", len(name), len(name)))
        output.extend((name + name).encode("ascii"))
    output.extend(source)
    return bytes(output)


def files():
    library = "hia-asm.v1 hepta.hia.program.v9 capacity_lib\n" + "".join(helper(i) for i in range(1, 9))
    main = "hia-asm.v1 hepta.hia.program.v9 capacity_entry\n" + entry(False) + "".join(helper(i) for i in range(9, 17))
    reference = "hia-asm.v1 hepta.hia.program.v9 capacity_ref\n" + entry(True)
    monolith = "hia-asm.v1 hepta.hia.program.v9 capacity_monolith\n" + entry(False) + "".join(helper(i) for i in range(1, 17))
    return {
        "capacity_lib.hepta": library.encode("ascii"),
        "capacity_entry.hepta": main.encode("ascii"),
        "capacity_ref.hepta": reference.encode("ascii"),
        "capacity_monolith.hepta": monolith.encode("ascii"),
        "capacity_lib.hiacpr": packet("capacity_lib", library, (), tuple("f%d" % i for i in range(1, 9))),
        "capacity_entry.hiacpr": packet("capacity_entry", main,
            tuple(("f%d" % i, "capacity_lib", "f%d" % i) for i in range(1, 9)), ("f0",)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    bodies = files()
    records = {}
    for name, raw in bodies.items():
        assert (len(raw), sha256(raw).hexdigest()) == EXPECTED[name], name
        row = {"bytes": len(raw), "sha256": sha256(raw).hexdigest(),
               "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
        if name.endswith(".hepta"):
            lines = raw.decode("ascii").splitlines()
            row.update(functions=sum(line.startswith("fn ") for line in lines),
                       blocks=sum(line.startswith("block ") for line in lines),
                       operations=sum(line.startswith("  ") and " = " in line for line in lines))
        records[name] = row
    assert (records["capacity_lib.hepta"]["operations"], records["capacity_entry.hepta"]["operations"]) == (4608, 4635)
    assert records["capacity_monolith.hepta"]["operations"] == 9243
    assert records["capacity_ref.hepta"]["operations"] == 13
    vectors = []
    for value in (0, (1 << 64)-1, 1 << 63, 0x0123456789ABCDEF):
        expected = (value + 78200) & ((1 << 64)-1)
        vectors.append({"input_u64": str(value), "input_le_hex": struct.pack("<Q", value).hex(),
                        "expected_u64": str(expected), "expected_le_hex": struct.pack("<Q", expected).hex()})
    report = {"schema": "hepta.private-capacity-9243.source.v1", "source_base": BASE,
              "status": "SOURCE_AND_PACKET_BYTES_ONLY", "files": records, "vectors": vectors,
              "modules": 2, "definitions": 17, "blocks": 19, "operations": 9243,
              "native_calls": 0, "original_packet_reader_executed": False,
              "native_outputs": None, "execution_authorized": False}
    output = args.output.absolute()
    assert not output.exists() and not output.is_symlink()
    assert output.parent.is_dir() and not any(p.is_symlink() for p in output.parents)
    output.mkdir(mode=0o700)
    for name, raw in bodies.items():
        with (output / name).open("xb") as stream:
            stream.write(raw)
        (output / name).chmod(0o400)
        assert (output / name).read_bytes() == raw
    raw = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
    with (output / "SOURCE_MANIFEST.json").open("xb") as stream:
        stream.write(raw)
    assert (output / "SOURCE_MANIFEST.json").read_bytes() == raw
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
