# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Verify Android objects with an installed NDK and a fixed Apple Silicon HIA toolchain."""
from collections import Counter
import json
import os
from pathlib import Path
import platform
from struct import unpack_from
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hashlib import sha256


def read(path, key):
    value = path.read_bytes()
    if path.is_symlink() or sha256(value).hexdigest() != key:
        raise ValueError(path.name)
    return value


def main(ndk, kit, core, darwin, two, final, build, typed, previous, old_typed,
         private, old_private, records, bulk, reference, out):
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        raise ValueError("Apple Silicon")
    os.umask(0o077)
    out.mkdir()
    os.environ.update(PATH="/usr/bin:/bin:/usr/sbin:/sbin", LC_ALL="C", TMPDIR=str(out),
                      CLANG_MODULE_CACHE_PATH=str(out/"cache"))
    bins = ndk/"toolchains/llvm/prebuilt/darwin-x86_64/bin"
    g3 = build/"3"
    for path, pin in (
        (ndk/"source.properties", "84bef2c605bb263571c299f1eef3307ff58f741710f8cce514cb525b28567f41"),
        (kit/"hia", "65236586cf0e937598d8bed0484c1f0e067e6b7428cccfdddf257bf4a35da5ec"),
        (core/"check_entries.py", "11e65406b0d3cdfc4d531ce72f9b7f48c92a77a808b357069733ac86edfc4131"),
        (core/"apple_replay.py", "db4f7e4ecadaf93f7d984dbbfb63c29d865c4c43848ee05b9a5eb52963986f2b"),
        (core/"identities.py", "fb3cb014b9adb39419c48a0f98d7a1d0b17362d6756dfae807834ccd29edcadb"),
        (darwin/"mac_replay.py", "34d29ddad28e37b68aab31c1a97e3e272cfc5df1da796faf94544c3cafebc87b"),
        (two/"merge.py", "73c57b97cb74fbf2d929d5db60d35b03ad78c4952f27b625d9d7649dbd8bfb57"),
        (two/"verify.py", "a0de3fe934419688b8e277efd4bdcef898c787a3ebcef5571e2caee1fdce757d"),
        (build/"seed/stdio.o", "ca71e75275e0d97a5a321b8750ad51e552b031bc18fed46de13cfd29c0878d0e"),
        (build/"io4.o", "51773ffc76e915fa614d3b0d63c55e86e6780bb7a74b0f3c0f5d38f554b0a1ba"),
        (g3/"modules.o", "c3faf8334460816fdf47bbdaf952be3c82afa7bd14c016090b32bd2327c130a4"),
        (final/"batch.py", "9ac94c400a3033049ee0deae3548d12523a95aa4c542481f12c8ab68d5682acf"),
        (final/"rebuild.py", "d872e45ba96c989a37393df036325de7de3087f0b48b2fef2c8031250a3b1436"),
        (typed/"a64.py", "5476f84a37897c28b2cfb468bfb0fbae0a88caab5184058563c30652ba4e9bee"),
        (typed/"arithmetic.py", "833a75405e1e69f505859b499a6f8ff0c8ba73a5f85d1b07f20262cb9f8a83f8"),
        (previous/"model.py", "3e209af54113df216bf70ed128d25ec6e92dece37b38a0a400bb39228e87fea0"),
        (previous/"sdk.py", "11604644d08d01871db153869b0224cf1294d7dc1f056e23ed6af383456f40c8"),
        (previous/"proofs.py", "e0f1bf1f6cf3f5f2865545b67060a56744b407b98f61e8aca7cd549892afa1d4"),
        (private/"replay.py", "faad73adc70d7b4810851bea235e975d07086484bf7fe01b5917e502c5c53db1"),
        (private/"inspect_three.py", "401639969003f4775415b395be195a2f10106d4dfe18c2c4bc07cd6084ba500c"),
    ):
        read(path, pin)
    pins = json.loads(read(final/"result.json", "abd3bf01c092c0eedbdab074c56dcf92a42b69d7a4b899874ece74b174625cbe"))
    for key in ("host", "single"):
        read(g3/key, pins["native"][key]["sha256"])
    for key in ("enum", "lower", "frontend"):
        read(g3/key, pins["tools"][key]["linked"])
    sys.path[:0] = list(map(str, (private, core, darwin, two, previous, typed, final)))
    from inspect_three import need, digest
    import replay as three
    import apple_replay as apple
    import check_entries as checks
    import mac_replay as mac
    import verify
    import a64
    import model
    import sdk
    import proofs
    import arithmetic
    import batch
    import rebuild
    import numeric
    import pipeline

    a64.zip = model.zip_checked
    tools, audit = {}, {}
    private_source = read(HERE/"three.hepta.inc", "6b53b3ace4e4ed92309796b34a58f39d9f15f94cc31b16b4b75e5e72f44fdc88")
    source = out/"typed.hepta.inc"
    source.write_bytes(read(typed/"emit.hepta.inc", "e93cb6809b5dd1d753b2f2fa49a9d84bd7fa433556852d3cd10b83004b621866"))
    mac.call(["patch", "-s", "-F", "0", source],
             read(HERE/"typed.patch", "ef9ab6551c7b5109800dc16d528d7eb7c6b84617ce3000529fe51213cd993020"))
    typed_source = read(source, "8a7aaf2407a94bd5b977cd5a2e03d66648ac9a55dca934b99acb26d18562420e")
    for role, raw in [("three", private_source), ("typed", typed_source)]:
        elf = mac.invoke(kit/"hia", raw)
        body = elf[8192:unpack_from("<Q", elf, 96)[0]]
        path = out/(role+".o")
        linked = out/("hia-"+role)
        if role == "three":
            need(digest(elf) == "495036e5ff5bd529837a31d4f7c26e14059f97c30bb382e8cd2a7d1f94827455", "writer ELF")
            actual = mac.invoke(g3/"host", b"HIARUN01"+raw)
            target = mac.invoke(g3/"host", raw)[8192:8192+len(body)]
            guards = verify.guards(body, target)
            need(digest(actual) == "da37696297e092091ad2cc0a045b3c9a531bedd2d0c7885bf30db03792ca62f4"
                 and actual == checks.envelope("host", target), "private controller")
            path.write_bytes(actual)
            mac.call(mac.FLAGS+[build/"seed/stdio.o", path, g3/"modules.o", "-o", linked])
            apple.linked(linked.read_bytes(), "host", actual, (g3/"modules.o").read_bytes())
        else:
            need(digest(elf) == "58240c70039844807547d36e8a47a0384e630a2d72cb9ce11542d8d96ed3c3a5", "typed ELF")
            actual = mac.invoke(g3/"single", raw)
            need(digest(actual) == "f7293b9c04fc88d2d18ff9bd4566ac3be8aac6a927e04cd5b136f10b31b6df62", "typed object")
            guards = verify.emit(body, actual, "_hia_entry")["guards"]
            path.write_bytes(actual)
            mac.call(mac.FLAGS+[build/"io4.o", path, "-o", linked])
            verify.check_linked(linked, actual, "_hia_entry")
        tools[role] = linked
        audit[role] = dict(source=digest(raw), image=digest(elf), guards=guards,
                           object=digest(actual), linked=digest(linked.read_bytes()))
    data = list(pipeline.inputs(three, rebuild, final, batch, records, bulk, reference,
                                g3, mac, old_private, old_typed))
    rows, totals, loads = pipeline.check_cases(data, mac, model, sdk, a64, kit, bins, tools, out)
    need(len({r["path"] for r in rows}) == len(rows) == 570, "complete coverage")
    fixed = numeric.run(mac, a64, arithmetic, model, proofs, bins, g3, tools["typed"], out)
    need(fixed["image"] == "a5504b08f1bdab70b9bc1aa63a28a591a8bae6d40fee0b1935652fb27de41d8a", "QEMU pin")
    ledger = b"".join((json.dumps(row, sort_keys=True, separators=(",", ":"))+"\n").encode() for row in rows)
    (out/"comparison.jsonl").write_bytes(ledger)
    keys = {k: digest("".join(r[k] for r in rows).encode()) for k in ("object", "code", "library")}
    result = dict(host=platform.machine(), platform=platform.mac_ver()[0], tools=audit, cases=len(rows),
                  abi="arm64-v8a", api=24, ndk="r28b", loads=loads, page_alignment=16384, ledger=digest(ledger),
                  clang=mac.call([bins/"aarch64-linux-android24-clang", "--version"]).decode().split(" (https")[0],
                  checks=totals, object_bytes=sum(r["object_bytes"] for r in rows),
                  library_bytes=sum(r["library_bytes"] for r in rows), totals=keys, witness=fixed,
                  routes=Counter(r["route"] for r in rows), corpus_executions=0)
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:]))
