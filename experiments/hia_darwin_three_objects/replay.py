# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Offline Apple Silicon replay. Dylibs are transient and never loaded."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import lzma
import os
from pathlib import Path
import platform
from struct import unpack_from
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from inspect_three import decode, digest, indexed, need, read, replacement

LABELS = {"macos": b"macos13\n", "ios": b"ios16.0\n"}


def inputs(records, bundle):
    rows = [json.loads(s) for s in records.splitlines()]
    need(len(rows) == 604, "reference")
    dec = lzma.LZMADecompressor(memlimit=128 << 20)
    data = dec.decompress(bundle.read_bytes(), max_length=80 << 20)
    need(dec.eof and not dec.unused_data and
         digest(data) == "5c094bca85653be4ef145ee560764c7fc2a9d894ac224770fe4c817f911c0055", "sources")
    pos = 0
    for item in rows:
        n, = unpack_from("<I", data, pos)
        pos += 4
        raw = data[pos:pos+n]
        pos += n
        need(digest(raw) == item["source"], "source")
        if item["group"] == "tree" and item["new"] == 0:
            yield item, raw
    need(pos == len(data), "complete bundle")


def corpus(mac, a64, sdk, model, cases, kit, g3, command, out):
    clang, nm, otool = (mac.call(["xcrun", "--find", name]).decode().strip()
                        for name in ("clang", "llvm-nm", "otool"))
    roots = {key: mac.call(["xcrun", "--sdk", t[1], "--show-sdk-path"]).decode().strip()
             for key, t in sdk.TARGETS.items()}

    def single(item):
        row, src = item
        name = row["path"]
        legacy = mac.invoke(kit/"hia", src)
        end = 8192+row["text_bytes"]
        prior = legacy[8192:end]
        need(digest(legacy) == row["image"] and digest(prior) == row["text"], name)
        body, guards = replacement(prior)
        direct = mac.invoke(g3/"host", src)
        need(direct == legacy[:8192]+body+legacy[end:], ("guard replacement", name))
        labels = indexed(src, prior)
        sizes = [off for _, _, off in labels[1:]] + [len(body)]
        linux = a64.expected(prior, [(n, b, p, q-p) for (n, b, p), q in zip(labels, sizes)])
        entry = dict(path=name, source=digest(src), old=digest(prior), text=digest(body),
                     linux=digest(linux), functions=len(labels), guards=len(guards))
        with TemporaryDirectory(dir=out) as work:
            for key, (target, _, _, _) in sdk.TARGETS.items():
                blob = mac.invoke(command, LABELS[key]+src)
                need(blob == model.object_file(body, labels, key), (name, key))
                entry[key] = digest(blob)
                entry[key+"_bytes"] = len(blob)
                source = Path(work)/(key+".o")
                source.write_bytes(blob)
                sdk.names(mac, nm, source, labels, 0)
                if key == "macos":
                    # Both Mach-O sections have matched all the same instruction bytes.
                    stats, pages = decode(mac.call([otool, "-tvV", source]), body, labels, guards)
                dest = Path(work)/(key+".dylib")
                mac.call([clang, "-target", target, "-isysroot", roots[key], "-dynamiclib", source, "-o", dest])
                sdk.names(mac, nm, dest, labels, sdk.image(dest.read_bytes(), body, sdk.TARGETS[key]))
        return entry, stats, pages

    items = list(cases)
    need(len(items) == 457, "fixture count")
    counts = Counter()
    frames = Counter()
    rows = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for row, facts, frame in pool.map(single, items):
            counts.update(facts)
            frames.update(frame)
            rows.append(row)
    return rows, counts, frames


def build(kit, g3, mac, checks, apple, verify, out):
    source = read(HERE/"writer.hepta.inc", "1a76bd256724e5dbaf1ef968ec1255282ae7a295598161b7204acd48e4d471b0")
    legacy = mac.invoke(kit/"hia", source)
    need(digest(legacy) == "bd6e4d1fed41e9bf1cbd899eae356451cab29dcc20cda7831b9e2cb2cb763174", "writer ELF")
    direct = mac.invoke(g3/"host", source)
    end, = unpack_from("<Q", legacy, 96)
    guards = verify.guards(legacy[8192:end], direct[8192:end])
    controller = mac.invoke(g3/"host", b"HIARUN01"+source)
    need(digest(controller) == "cc204e9e3799a72823b93bcf763a7844360b56d6da8d871aa69724b23eab5a50"
         and controller == checks.envelope("host", direct[8192:end]), "controller and five ABI adapters")
    entry = out/"writer.o"
    entry.write_bytes(controller)
    command = out/"hia-three"
    mac.call(mac.FLAGS+[g3.parent/"seed/stdio.o", entry, g3/"modules.o", "-o", command])
    linked = apple.linked(command.read_bytes(), "host", controller, (g3/"modules.o").read_bytes())
    return command, dict(source=digest(source), controller=digest(controller), guards=guards, linked=linked)


def aggregate(records, prior, baseline):
    from hashlib import sha256

    results = {}
    for key, cases in (("three", records), ("typed", prior), ("all", records+prior)):
        need(len(cases) == len({r["path"] for r in cases}) == baseline[key]["count"], key)
        digests = {}
        for field in ("linux", "macos", "ios"):
            h = sha256()
            for row in sorted(cases, key=lambda item: item["path"]):
                h.update(row["path"].encode()+b"\0"+bytes.fromhex(row["source"])+bytes.fromhex(row[field]))
            digests[field] = h.hexdigest()
        need(digests["linux"] == baseline[key]["linux_reference"], ("Linux object ledger", key))
        results[key] = digests
    return results


def main(kit, core, darwin, two, three, typed, previous, earlier_out, manifest, bulk, out):
    need(platform.system() == "Darwin" and platform.machine() == "arm64", "Apple Silicon")
    os.umask(0o077)
    out.mkdir()
    os.environ.update(PATH="/usr/bin:/bin:/usr/sbin:/sbin", LC_ALL="C", TMPDIR=str(out),
                      CLANG_MODULE_CACHE_PATH=str(out/"cache"))
    g3 = three/"3"
    for path, pin in (
        (kit/"hia", "65236586cf0e937598d8bed0484c1f0e067e6b7428cccfdddf257bf4a35da5ec"),
        (core/"check_entries.py", "11e65406b0d3cdfc4d531ce72f9b7f48c92a77a808b357069733ac86edfc4131"),
        (core/"apple_replay.py", "db4f7e4ecadaf93f7d984dbbfb63c29d865c4c43848ee05b9a5eb52963986f2b"),
        (core/"identities.py", "fb3cb014b9adb39419c48a0f98d7a1d0b17362d6756dfae807834ccd29edcadb"),
        (darwin/"mac_replay.py", "34d29ddad28e37b68aab31c1a97e3e272cfc5df1da796faf94544c3cafebc87b"),
        (two/"merge.py", "73c57b97cb74fbf2d929d5db60d35b03ad78c4952f27b625d9d7649dbd8bfb57"),
        (two/"verify.py", "a0de3fe934419688b8e277efd4bdcef898c787a3ebcef5571e2caee1fdce757d"),
        (three/"seed/stdio.o", "ca71e75275e0d97a5a321b8750ad51e552b031bc18fed46de13cfd29c0878d0e"),
        (g3/"host", "b6635fd7ed1993d03d402ecd08f1ff1db44edc1dc49f819ea24ff23bd63a1d2e"),
        (g3/"modules.o", "c3faf8334460816fdf47bbdaf952be3c82afa7bd14c016090b32bd2327c130a4"),
        (typed/"a64.py", "5476f84a37897c28b2cfb468bfb0fbae0a88caab5184058563c30652ba4e9bee"),
        (previous/"model.py", "3e209af54113df216bf70ed128d25ec6e92dece37b38a0a400bb39228e87fea0"),
        (previous/"sdk.py", "11604644d08d01871db153869b0224cf1294d7dc1f056e23ed6af383456f40c8"),
    ):
        read(path, pin)
    sys.path[:0] = [str(core), str(darwin), str(two), str(previous), str(typed)]
    import apple_replay as apple
    import check_entries as checks
    import mac_replay as mac
    import verify
    import a64
    import model
    import sdk

    baseline = json.loads(read(HERE/"baseline.json", "46f37a913029c5dd51e2ae4f635934ffeb9ef2edeaddb6e054842668a5d91a6a"))
    prior = read(earlier_out/"comparison.jsonl", "74e51b3261ceeafc4ad4ca377d4c3025cdad7a431caf10f3693cf0aea3b80595")
    earlier = [json.loads(s) for s in prior.splitlines()]
    metadata = read(manifest, "bccb4b96002c5418bd3cb95cc5cb07977761613a3c58830b80f4661b5987db12")
    command, audit = build(kit, g3, mac, checks, apple, verify, out)
    samples = list(inputs(metadata, bulk))
    cases = [b"", LABELS["ios"], LABELS["macos"]+b"not-hia\n", b"other00\n"+samples[0][1]]
    for sample in cases:
        mac.invoke(command, sample, status=2)
    records, stats, pages = corpus(mac, a64, sdk, model, samples, kit, g3, command, out)
    need(stats["functions"] == baseline["three"]["functions"], "functions")
    ids = aggregate(records, earlier, baseline)
    data = b"".join((json.dumps(row, sort_keys=True, separators=(",", ":"))+"\n").encode()
                    for row in records)
    (out/"comparison.jsonl").write_bytes(data)
    versions = {k: mac.call(["xcrun", "--sdk", v[1], "--show-sdk-version"]).decode().strip()
                for k, v in sdk.TARGETS.items()}
    sizes = {key: sum(row[key+"_bytes"] for row in records) for key in LABELS}
    report = dict(platform=platform.mac_ver()[0], arch=platform.machine(), sdk=versions, tool=audit,
                  clang=mac.call(["clang", "--version"]).splitlines()[0].decode(),
                  materials=dict(previous_113=digest(prior), current_457=digest(data)),
                  object_digests=ids, three_buffer_cases=len(records), negative_controls=len(cases),
                  linked_unloaded_dylibs=len(records)*2, bytes_per_target=sizes,
                  frame_4096_units=pages, shared_code_checks=stats, application_executions=0)
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))
