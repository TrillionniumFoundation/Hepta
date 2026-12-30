# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Replay only the fixed 113 cases, plus independent local arithmetic witnesses."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from struct import unpack_from
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import model
import proofs
import sdk
from model import check


def digest(raw):
    return sha256(raw).hexdigest()


def read(path, stamp):
    raw = path.read_bytes()
    check(not path.is_symlink() and digest(raw) == stamp, path.name)
    return raw


def build(mac, verify, typed, kit, build_dir, out):
    original = out/"emit.hepta.inc"
    original.write_bytes(read(typed/"emit.hepta.inc",
                              "e93cb6809b5dd1d753b2f2fa49a9d84bd7fa433556852d3cd10b83004b621866"))
    details = {}
    tools = {}
    for pin in json.loads((HERE/"identity.json").read_bytes()):
        key = pin["name"]
        check(key not in tools and pin["target"] == sdk.TARGETS[key][0], "target")
        mac.call(["patch", "-s", "-F", "0", original], read(HERE/(key+".patch"), pin["patch"]))
        src = read(original, pin["source"])
        (out/(key+".hepta.inc")).write_bytes(src)
        elf = mac.invoke(kit/"hia", src)
        wide = mac.invoke(build_dir/"3"/"builder", src)
        check(digest(elf) == pin["elf"] and digest(wide) == pin["wide"], "tool images")
        blob = mac.invoke(build_dir/"3"/"single", src)
        check(digest(blob) == pin["mach"], "compiler object")
        code = elf[8192:unpack_from("<Q", elf, 96)[0]]
        details[key] = verify.emit(code, blob, "_hia_entry")
        target = out/(key+".o")
        target.write_bytes(blob)
        program = out/key
        mac.call(mac.FLAGS+[build_dir/"io4.o", target, "-o", program])
        verify.check_linked(program, blob, "_hia_entry")
        details[key]["linked"] = digest(program.read_bytes())
        tools[key] = program
    check(list(tools) == list(sdk.TARGETS), "tool set")
    return tools, details


def corpus(mac, a64, rebuild, batch, prev, g3, reference, tools, out):
    base = json.loads(read(prev/"baseline.json", rebuild.REFERENCE))
    raw = rebuild.Frames(reference/"batch.xz", base["requests"])
    response = rebuild.Frames(reference/"responses.xz", base["responses"])
    matrix = raw.take()
    check(digest(matrix) == batch.MATRIX, "matrix")
    cases = []
    counts = Counter()
    for case in batch.cases(matrix):
        source = raw.take()
        check(digest(source) == case["source"], case["path"])
        route = batch.route(case, source)
        counts[route] += 1
        core = source
        if route != "direct":
            core = mac.invoke(g3/route, source)
            check(core == response.take(), ("core", case["path"]))
        elf = mac.invoke(g3/"emit", core)
        check(elf == response.take(), ("Linux reference", case["path"]))
        doc = json.loads(core)
        ledger = dict(path=case["path"], source=digest(source), core=digest(core), route=route,
                      linux=digest(elf), exports=doc.get("exports", []))
        cases.append((ledger, core, doc, model.listing(a64, doc)))
    raw.finish()
    response.finish()
    check(counts == base["routes"], "input routes")
    text = model.native_body(mac, [row for _, _, _, row in cases], out)
    jobs = []
    total = Counter()
    start = 0
    for i, (record, core, doc, row) in enumerate(cases):
        code = text[start:start + 4*len(row[0])]
        start += len(code)
        record["text"] = digest(code)
        for key, tool in tools.items():
            actual = mac.invoke(tool, core)
            check(actual == model.object_file(code, row[2], key), ("object", key, i))
            record[key] = digest(actual)
            total[key] += len(actual)
            path = out/f"{key}-{i}.o"
            path.write_bytes(actual)
            jobs.append((key, path, code, doc, row))
    check(start == len(text), "coverage")
    report = sdk.examine(mac, out, jobs)
    log = b"".join((json.dumps(item[0], sort_keys=True, separators=(",", ":"))+"\n").encode()
                   for item in cases)
    (out/"comparison.jsonl").write_bytes(log)
    hashes = {k: digest("".join(item[0][k] for item in cases).encode()) for k in ("linux", *tools.keys())}
    check(hashes["linux"] == base["objects"], "Linux objects")
    return dict(compared_per_target=report, text=digest(text), routes=counts, objects=hashes,
                bytes_per_target=total, ledger=digest(log), unloaded_dylib_checks=len(jobs),
                corpus_objects_executed=0, objects_without_exports=sum(not item[0]["exports"] for item in cases))


def main(kit, darwin, two, prev, typed, build_dir, reference, out):
    check(platform.system() == "Darwin" and platform.machine() == "arm64", "Apple Silicon")
    os.umask(0o077)
    out.mkdir()
    os.environ.update(PATH="/usr/bin:/bin:/usr/sbin:/sbin", LC_ALL="C", TMPDIR=str(out),
                      CLANG_MODULE_CACHE_PATH=str(out/"cache"))
    read(typed/"a64.py", "5476f84a37897c28b2cfb468bfb0fbae0a88caab5184058563c30652ba4e9bee")
    read(typed/"arithmetic.py", "833a75405e1e69f505859b499a6f8ff0c8ba73a5f85d1b07f20262cb9f8a83f8")
    read(prev/"batch.py", "9ac94c400a3033049ee0deae3548d12523a95aa4c542481f12c8ab68d5682acf")
    read(prev/"rebuild.py", "d872e45ba96c989a37393df036325de7de3087f0b48b2fef2c8031250a3b1436")
    read(two/"verify.py", "a0de3fe934419688b8e277efd4bdcef898c787a3ebcef5571e2caee1fdce757d")
    read(darwin/"mac_replay.py", "34d29ddad28e37b68aab31c1a97e3e272cfc5df1da796faf94544c3cafebc87b")
    read(kit/"hia", "65236586cf0e937598d8bed0484c1f0e067e6b7428cccfdddf257bf4a35da5ec")
    read(build_dir/"io4.o", "51773ffc76e915fa614d3b0d63c55e86e6780bb7a74b0f3c0f5d38f554b0a1ba")
    prior = json.loads(read(prev/"result.json", "abd3bf01c092c0eedbdab074c56dcf92a42b69d7a4b899874ece74b174625cbe"))
    g3 = build_dir/"3"
    read(g3/"single", prior["native"]["single"]["sha256"])
    for name, row in prior["tools"].items():
        read(g3/name, row["linked"])
    sys.path[:0] = [str(two), str(darwin), str(prev), str(typed)]
    import verify
    import mac_replay as mac
    import rebuild
    import batch
    import a64
    import arithmetic

    # /usr/bin/python3 on this Mac is 3.9, predating zip(strict=True).
    a64.zip = model.zip_checked
    tools, builds = build(mac, verify, typed, kit, build_dir, out)
    result = corpus(mac, a64, rebuild, batch, prev, g3, reference, tools, out)
    samples = proofs.run(mac, a64, arithmetic, g3, out, tools)
    versions = {k: mac.call(["xcrun", "--sdk", v[1], "--show-sdk-version"]).decode().strip()
                for k, v in sdk.TARGETS.items()}
    print(json.dumps(dict(sdk=versions, platform=platform.mac_ver()[0], arch=platform.machine(),
                          clang=mac.call(["clang", "--version"]).splitlines()[0].decode(),
                          tools=builds, corpus=result, witnesses=samples), indent=2, sort_keys=True))


if __name__ == "__main__":
    main(*(Path(p).resolve() for p in sys.argv[1:]))
