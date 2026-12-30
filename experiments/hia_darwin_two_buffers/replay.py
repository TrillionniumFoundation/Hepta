# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Darwin replay for exactly two trusted offline numerical examples."""
from collections import Counter
from hashlib import sha256
import json
import lzma
import os
from pathlib import Path
import platform
from struct import pack, unpack_from
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import merge
from merge import check, digest, read
import verify

KIT = "8d9377b55a412e99159cf73646083bad8e93245adfdeab193a6b98b4a62664b1"
BATCH = "3cd18e5e3fb73b11085839e2bd6378c35a38c5e5cf14cf92013e4252316eb163"
TOOLS = {"linux": "145e5dcacb1abedecf05c2571989baf16fe9d90813682162826ac17e29da2e78",
         "macos": "96a5677f66813f8c6b34c6255fad5cf5265ad0f4853b2e521bd4702dcecc7028"}
APP = ["10f6f693daaad3cc03364131ad90eaef80989993b9693f104710c750dce1db72",
       "e45954d76f3ec812a0f9abc0186953f7409ddbc05ab43cb21a5c63e3e3678ce1"]
SEED = {"host": "c8a0a83c934e5b7f2b4fe1fa242d8af2ef8f869685128b8d7fbc41b1262b414c",
        "single": "0ef0d5d3f9037a7a2e80d86233c8b3d83a75c11eae27c469ecfa751e0ce6cd1c",
        "modules": "df59d83cdb13f539846827a8adee9c5cb8c5da2569f0968acd106f697c450fe3"}
NATIVE = {"host": "aa3b057cdefe8313b82dd01b515fe9473bf8aa66bd89c5d31b7c16ae136e93eb",
          "single": "6c939e4cab06776932823c3a1444b161bbd6ee56e884f7803411a1168d071021",
          "modules": "c3faf8334460816fdf47bbdaf952be3c82afa7bd14c016090b32bd2327c130a4"}


def bootstrap(mac, apple, kit, out):
    src = out/"src"
    src.mkdir()
    compiler = merge.guards(read(kit/"src/compiler.hepta", merge.COMPILER), 42)
    check(digest(compiler) == "6550e0046be559235307e95fa18bd811d797adb831a6a8558ca8cf02bb5e5098",
          "Darwin guard compiler")
    (src/"compiler.hepta").write_bytes(compiler)
    for name in ("darwin.hepta", "join.hepta"):
        (src/name).write_bytes((kit/"src"/name).read_bytes())
    packet = mac.call(["bash", kit/"frame.sh", "HIAMAC01", src])
    check(digest(packet) == "7e0a760c843aa472d2dba771ed240463f7b39d17ac2f9e174521b511448ec3e3", "frame")
    requests = {name: b"HIARUN01" + (kit/(name+".hepta.inc")).read_bytes() for name in ("host", "single")}
    requests["modules"] = packet
    io = out/"stdio.o"
    mac.call(mac.FLAGS + ["-c", kit/"stdio.c", "-o", io])

    def produce(hia, expected):
        result = {name: mac.invoke(hia, req) for name, req in requests.items()}
        check({k: digest(v) for k, v in result.items()} == expected, "object pins")
        return result

    def link(folder, blobs, name):
        for role in (name, "modules"):
            (folder/(role+".o")).write_bytes(blobs[role])
        target = folder/("host" if name == "host" else "darwin-object")
        mac.call(mac.FLAGS + [io, folder/(name+".o"), folder/"modules.o", "-o", target])
        receipt = apple.linked(target.read_bytes(), "host", blobs[name], blobs["modules"])
        return target, receipt

    # The old compiler still emits its own Linux-specific guards when compiling
    # these helpers. Use that intermediate only for the three fixed requests.
    with TemporaryDirectory(dir=out) as temp:
        seed = produce(kit/"hia", SEED)
        first, _ = link(Path(temp), seed, "host")
        objects = produce(first, NATIVE)
    stats = {}
    for name, data in objects.items():
        stats[name] = verify.guards(verify.payload(seed[name]), verify.payload(data))
    native, host = link(out, objects, "host")
    check(produce(native, NATIVE) == objects, "native regeneration")
    emitter, single = link(out, objects, "single")
    return emitter, dict(native=NATIVE, host=host, single=single, guards=stats, fixed_point=True)


def build(mac, kit, out, emitter, source, baseline):
    read(HERE/"adapter.c", "59ff7d5d823390b7531e51b7cc2d9b9150aef632f77de59a3929dc09ae7d1857")
    sources = {"linux": source, "macos": merge.mac_source(source, read(kit/"single.hepta.inc", merge.SINGLE))}
    details, programs = {}, {}
    for name, src in sources.items():
        ref = baseline["assemblers"][name]
        check(digest(src) == ref["source"], name)
        # Only read the Linux ELF as a code reference. It never runs here.
        linux = mac.invoke(kit/"hia", src)
        check(digest(linux) == ref["elf"], "Linux tool image")
        legacy = linux[8192:unpack_from("<Q", linux, 96)[0]]
        check(digest(legacy) == ref["body"], "Linux tool body")
        blob = mac.invoke(emitter, src)
        check(digest(blob) == TOOLS[name], "Darwin tool")
        details[name] = verify.emit(legacy, blob, "_hia_entry")
        obj = out/(name+".o")
        obj.write_bytes(blob)
        program = out/("emit-"+name)
        mac.call(mac.FLAGS + ["-DHIA_TOOL", HERE/"adapter.c", obj, "-o", program])
        verify.check_linked(program, blob, "_hia_entry")
        programs[name] = program
    return programs, details


def invoke(mac, out, tools, sample, index):
    raw = sample["source"].encode()
    elf = mac.invoke(tools["linux"], raw)
    check(digest(elf) == sample["object"], "actual Linux object")
    header = unpack_from("<Q", elf, 40)[0]
    start, length = unpack_from("<QQ", elf, header+64+24)
    check(start == 64, "ELF text")
    code = elf[start:start+length]
    blob = mac.invoke(tools["macos"], raw)
    check(digest(blob) == APP[index], "fixed Darwin object")
    report = verify.emit(code, blob, "_f0")
    path = out/f"app{index}.o"
    path.write_bytes(blob)
    exe = out/f"app{index}"
    report["abi"] = verify.inspect_app(mac.call(["xcrun", "otool", "-tvV", path]),
                                        verify.payload(blob), report["guards"]["count"])
    mac.call(mac.FLAGS + [HERE/"adapter.c", path, "-o", exe])
    verify.check_linked(exe, blob, "_f0")
    statuses, ledger = Counter(), sha256()
    for row in sample["cases"]:
        data = bytes.fromhex(row["data"])
        n = row["capacity"]
        observed = mac.invoke(exe, pack("<II", len(data), n) + data)
        check(observed.hex() == row["expect"] and observed[4+n:] == data, row["name"])
        status, = unpack_from("<I", observed)
        if status:
            check(observed[4:4+n] == b"\xa5"*n, "nonzero status preserves output")
        statuses[status] += 1
        ledger.update(sha256(observed).digest())
    return dict(report, source=digest(raw), linux=digest(elf), statuses=statuses,
                calls=sum(statuses.values()), receipts=ledger.hexdigest(), canary_bytes_per_side=64)


def main(kit, core, darwin, two, batch, out):
    check(platform.system() == "Darwin" and platform.machine() == "arm64", "Apple Silicon")
    os.umask(0o077)
    out.mkdir(mode=0o700)
    os.environ.update(PATH="/usr/bin:/bin:/usr/sbin:/sbin", LC_ALL="C", TMPDIR=str(out),
                      CLANG_MODULE_CACHE_PATH=str(out/"cache"))
    for line in read(kit/"SHA256SUMS", KIT).decode().splitlines():
        key, name = line.split("  ")
        read(kit/name, key)
    read(darwin/"mac_replay.py", "34d29ddad28e37b68aab31c1a97e3e272cfc5df1da796faf94544c3cafebc87b")
    sys.path[:0] = [str(core), str(darwin)]
    import apple_replay as apple
    import mac_replay as mac
    dec = lzma.LZMADecompressor(memlimit=128 << 20)
    raw = dec.decompress(batch.read_bytes(), max_length=3 << 20)
    check(dec.eof and not dec.unused_data and len(raw) == 2437894 and digest(raw) == BATCH, "frozen inputs")
    tests = json.loads(raw)["programs"]
    baseline = json.loads(read(HERE/"inputs.json", "3693118a22c2e15a3b3941e8b18e80d3a3c0d49d8b990df8d108856bcb955df0"))
    check(len(tests) == 2 and baseline["corpus"] == BATCH, "batch identity")
    emitter, host = bootstrap(mac, apple, kit, out)
    tools, records = build(mac, kit, out, emitter, read(two/"objects.hepta.inc", merge.SOURCE), baseline)
    cases = [invoke(mac, out, tools, sample, i) for i, sample in enumerate(tests)]
    print(json.dumps(dict(host=host, tools=records, fixtures=cases, trap_execution=False,
                          kit=KIT, arch=platform.machine(), platform=platform.mac_ver()[0],
                          clang=mac.call(["clang", "--version"]).splitlines()[0].decode(),
                          sdk=mac.call(["xcrun", "--sdk", "macosx", "--show-sdk-version"]).decode().strip()),
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    main(*(Path(p).resolve() for p in sys.argv[1:]))
