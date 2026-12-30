# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Three Apple Silicon builds. Only fixed tools run. No application object is linked."""
from collections import Counter
from hashlib import sha256
import json
import lzma
import os
from pathlib import Path
import platform
from struct import unpack_from
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from batch import MATRIX, TOOLS, read, cases, route, check, digest

REFERENCE = "c1df9674a6e736099dce181772186def40afdc4c85798dafaa23eb29281e74ef"
TOOL_OBJECTS = {
    "builder": "141b2683cf96d955352163f874085f956e5e3108b13a79dc860b4ae731518e14",
    "frontend": "db2da3a62b3e81424530edea0c6790c9229629757a142ac5ec40621bf2d8a48b",
    "emit": "e4624f58be713e9710292050dd61f9de126d55580e87d274bca78595f8ef1881",
    "lower": "a19db0c47243313a5a17e52a07117f6b22db5d628615d9378a7fda1301c67d7d",
    "enum": "f0280d313dc51f9f903436f2d278e94a8139caf87df7c1fb2a55bb0bcd2c55dd",
}


class Frames:
    def __init__(self, path, record):
        dec = lzma.LZMADecompressor(memlimit=128 << 20)
        self.blob = dec.decompress(path.read_bytes(), max_length=record["bytes"]+1)
        check(dec.eof and not dec.unused_data and len(self.blob) == record["bytes"]
              and digest(self.blob) == record["sha256"], path.name)
        self.pos = 0

    def take(self):
        n, = unpack_from("<I", self.blob, self.pos)
        self.pos += 4
        check(0 < n <= len(self.blob)-self.pos, "frame")
        at = self.pos
        self.pos += n
        return self.blob[at:self.pos]

    def finish(self):
        check(self.pos == len(self.blob), "end of frames")


def fixed_hosts(mac, apple, prev, kit, guards, seed, folder, io):
    # The restricted host and single-object controller use the Darwin BRK emitter.
    # The old installed kit is never modified.
    objects = {}
    packets = {
        "host": b"HIARUN01" + (kit/"host.hepta.inc").read_bytes(),
        "single": b"HIARUN01" + (kit/"single.hepta.inc").read_bytes(),
        "modules": mac.call(["bash", kit/"frame.sh", "HIAMAC01", guards/"src"]),
    }
    for name, packet in packets.items():
        emitted = mac.invoke(seed, packet)
        check(emitted == read(guards/(name+".o"), prev.NATIVE[name]), name)
        objects[name] = emitted
        (folder/(name+".o")).write_bytes(emitted)
    reports = {}
    for role in ("host", "single"):
        tool = folder/role
        mac.call(mac.FLAGS + [io, folder/(role+".o"), folder/"modules.o", "-o", tool])
        reports[role] = apple.linked(tool.read_bytes(), "host", objects[role], objects["modules"])
    check(all(mac.invoke(folder/"host", packet) == objects[name] for name, packet in packets.items()),
          "native host regeneration")
    return reports


def products(mac, verify, kit, folder, io, sources, references):
    results = {}
    for name, src in sources.items():
        small, large = references[name]
        original = mac.invoke(kit/"hia", src)
        check(original == small, (name, "1 MiB Linux launcher"))
        code = original[8192:unpack_from("<Q", original, 96)[0]]
        blob = mac.invoke(folder/"single", src)
        check(digest(blob) == TOOL_OBJECTS[name], (name, "HIA Mach-O"))
        details = verify.emit(code, blob, "_hia_entry")
        path = folder/(name+".o")
        path.write_bytes(blob)
        mac.call(mac.FLAGS + [io["small" if name == "builder" else "large"], path, "-o", folder/name])
        verify.check_linked(folder/name, blob, "_hia_entry")
        check(mac.invoke(folder/"builder", src) == large, (name, "4 MiB Linux launcher"))
        results[name] = dict(details, linked=digest((folder/name).read_bytes()))
    return results


def replay(mac, folder, ref, baseline):
    batch = Frames(ref/"batch.xz", baseline["requests"])
    response = Frames(ref/"responses.xz", baseline["responses"])
    matrix = batch.take()
    check(digest(matrix) == MATRIX, "fixed selection")
    counts = Counter()
    ledger = []
    summary = sha256()
    for row in cases(matrix):
        name = row["path"]
        src = batch.take()
        check(digest(src) == row["source"], name)
        mode = route(row, src)
        counts[mode] += 1
        core = src
        if mode != "direct":
            core = mac.invoke(folder/mode, src)
            check(core == response.take(), ("Core bytes", name))
        obj = mac.invoke(folder/"emit", core)
        check(obj == response.take(), ("ELF bytes", name))
        check(obj[:6] == b"\x7fELF\x02\x01" and unpack_from("<HH", obj, 16) == (1, 183), name)
        summary.update(digest(obj).encode())
        ledger.append(dict(path=name, route=mode, input=digest(src), core=digest(core),
                           object=digest(obj), bytes=len(obj)))
    response.finish()
    batch.finish()
    log = "".join(json.dumps(row, sort_keys=True, separators=(",", ":"))+"\n" for row in ledger).encode()
    check(digest(log) == baseline["ledger"] and counts == baseline["routes"] and
          summary.hexdigest() == baseline["objects"], "Linux ledger")
    check(log == read(ref/"comparison.jsonl", baseline["ledger"]), "readback")
    return dict(routes=counts, compared_objects=len(ledger), object_bytes=sum(x["bytes"] for x in ledger),
                intermediates=len(ledger)-counts["direct"], objects=summary.hexdigest(),
                ledger=digest(log), linked_corpus_objects=0, executed_corpus_objects=0)


def main(kit, core, darwin, two, filters, dual, emit, ref, out):
    check(platform.system() == "Darwin" and platform.machine() == "arm64", "Apple Silicon")
    os.umask(0o077)
    out.mkdir()
    os.environ.update(PATH="/usr/bin:/bin:/usr/sbin:/sbin", LC_ALL="C", TMPDIR=str(out),
                      CLANG_MODULE_CACHE_PATH=str(out/"cache"))
    read(two/"replay.py", "1c11cf3a9f25de95add90de78f5a729ab8bb8b03de038694b598ae651a965b47")
    read(two/"verify.py", "a0de3fe934419688b8e277efd4bdcef898c787a3ebcef5571e2caee1fdce757d")
    read(two/"merge.py", "73c57b97cb74fbf2d929d5db60d35b03ad78c4952f27b625d9d7649dbd8bfb57")
    read(two/"adapter.c", "59ff7d5d823390b7531e51b7cc2d9b9150aef632f77de59a3929dc09ae7d1857")
    read(HERE/"stdio4.c", "a679e9911f609b8c47369d4387f9e4942e53f1092b40552ca79ce76e85edaf89")
    read(darwin/"mac_replay.py", "34d29ddad28e37b68aab31c1a97e3e272cfc5df1da796faf94544c3cafebc87b")
    sys.path[:0] = [str(two), str(core), str(darwin)]
    import replay as prev
    import verify
    import apple_replay as apple
    import mac_replay as mac
    for line in read(kit/"SHA256SUMS", prev.KIT).decode().splitlines():
        stamp, name = line.split("  ")
        read(kit/name, stamp)
    sources = dict(builder=filters/"json4.hepta", frontend=kit/"targets/frontend.hepta",
                   emit=emit, lower=dual/"src/lower.hepta", enum=dual/"src/enum.hepta")
    baseline = json.loads(read(HERE/"baseline.json", REFERENCE))
    images = Frames(ref/"images.xz", baseline["images"])
    inputs, references = {}, {}
    for name, (key, small, large) in TOOLS.items():
        inputs[name] = read(sources[name], key)
        pair = images.take(), images.take()
        check(tuple(map(digest, pair)) == (small, large), ("reference", name))
        references[name] = pair
    images.finish()
    guards = out/"seed"
    guards.mkdir()
    _, start = prev.bootstrap(mac, apple, kit, guards)
    io = dict(small=out/"io1.o", large=out/"io4.o")
    mac.call(mac.FLAGS + ["-DHIA_TOOL", "-c", two/"adapter.c", "-o", io["small"]])
    mac.call(mac.FLAGS + ["-c", HERE/"stdio4.c", "-o", io["large"]])
    current = guards/"host"
    for i in range(1, 4):
        folder = out/str(i)
        folder.mkdir()
        host = fixed_hosts(mac, apple, prev, kit, guards, current, folder, guards/"stdio.o")
        tools = products(mac, verify, kit, folder, io, inputs, references)
        rows = replay(mac, folder, ref, baseline)
        current = folder/"host"
        if i == 1:
            first = (host, tools, rows)
        else:
            check((host, tools, rows) == first, ("generation", i))
    report = dict(native=host, tools=tools, fixture_checks_per_generation=rows,
                  generations=3, fixed_point=start["fixed_point"], same_receipts=True,
                  matched_linux_tool_images_per_generation=len(TOOLS)*2,
                  platform=platform.mac_ver()[0], arch=platform.machine(),
                  clang=mac.call(["clang", "--version"]).splitlines()[0].decode(),
                  sdk=mac.call(["xcrun", "--sdk", "macosx", "--show-sdk-version"]).decode().strip())
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main(*(Path(p).resolve() for p in sys.argv[1:]))
