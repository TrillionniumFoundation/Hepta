# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Replay the HIA scalar command on Apple Silicon. Compare before linking."""
from hashlib import sha256
import json
import lzma
from struct import unpack_from


def digest(data):
    return sha256(data).hexdigest()


def need(value, label):
    if not value:
        raise ValueError(label)


def body(obj, tag):
    """Read text for these pinned tiny one-section objects only."""
    if tag in ("linux64\n", "android\n"):
        need(obj[:6] == b"\x7fELF\x02\x01" and unpack_from("<HH", obj, 16) == (1, 183), "ELF")
        table, = unpack_from("<Q", obj, 40)
        offset, size = unpack_from("<QQ", obj, table + 64 + 24)
        need(offset == 64, "ELF text offset")
    else:
        platform, version = {"macos13\n": (1, 13), "ios16.0\n": (2, 16)}[tag]
        need(unpack_from("<4I", obj) == (0xfeedfacf, 0x100000c, 0, 1), "Mach-O")
        need(unpack_from("<4I", obj, 184) == (50, 24, platform, version << 16), "SDK target")
        size, offset = unpack_from("<QI", obj, 144)
        need(offset == 320, "Mach-O text offset")
    need(0 < size <= len(obj) - offset and size % 4 == 0, "text size")
    return obj[offset:offset+size]


def compare(mac, command, corpus, out):
    dec = lzma.LZMADecompressor(memlimit=128 << 20)
    data = dec.decompress(corpus.read_bytes(), max_length=2 << 20)
    need(dec.eof and not dec.unused_data and digest(data) ==
         "1d1c9f3c0a9e1feaaa95ef2c911cac9241fed0393f1aa13a0c3a4769b599dc57", "vectors")
    batch = json.loads(data)
    need(digest(batch["reference"].encode()) ==
         "efdeb6ce72a255078d42aafbeb0df033ff1ad9fbf12e2e6cb0a0bf2dac29ba40", "scalar ledger")
    ref = json.loads(batch["reference"])
    tags = ref["wire_tags"]
    records, native = [], []
    for doc in batch["documents"]:
        source = doc.encode()
        fn = json.loads(doc)["functions"][0]
        objects = {t: mac.invoke(command, tag.encode() + source) for t, tag in tags.items()}
        texts = {body(obj, tags[t]) for t, obj in objects.items()}
        need(len(texts) == 1 and len(set(objects.values())) == 3 and
             objects["aarch64-linux-android"] == objects["aarch64-unknown-linux-gnu"], fn["name"])
        records.append(dict(source_sha256=digest(source), name=fn["name"],
                            text_sha256=digest(texts.pop()),
                            objects={t: digest(obj) for t, obj in objects.items()}))
        if len(native) < len(batch["cases"]):
            native.append((fn, objects["arm64-apple-macos13"]))
    grid = (json.dumps(records[14:], sort_keys=True, separators=(",", ":")) + "\n").encode()
    need(len(records) == 77 and records[:14] == ref["objects"], "14 reference sets")
    need(digest(grid) == ref["grid_records_sha256"], "63 additional sets")
    source = batch["documents"][0].encode()
    bad = [b"", source, b"ios16.0\n", b"ios16.0" + source, b"unknown\n" + source,
           b"android " + source, b"macos14\n" + source, b"ios17.0\n" + source,
           b"iOS16.0\n" + source, b"simulator\n" + source, b"linux32\n" + source]
    bad.extend(tag.encode() + x.encode() for x in batch["bad"] for tag in tags.values())
    need(len(bad) == ref["process_rejections_without_output"] == 87, "negative controls")
    for raw in bad:
        mac.invoke(command, raw, 2)
    # Compile and run only the eleven fixed and already matched macOS ABI witnesses.
    declarations, checks, objects = ["#include <stdint.h>", "#include <stdio.h>"], [], []
    for i, (fn, obj) in enumerate(native):
        typ, cases = batch["cases"][i]
        name = fn["name"]
        ctype = {"u8": "uint8_t", "u32": "uint32_t", "u64": "uint64_t"}[typ]
        need(fn["returns"] == [typ] and all(p["type"] == typ for p in fn["params"]), "ABI")
        params = ", ".join([ctype] * len(fn["params"])) or "void"
        declarations.append(f"extern {ctype} {name}({params});")
        path = out / f"scalar{i}.o"
        path.write_bytes(obj)
        objects.append(path)
        for row in cases:
            args = ",".join("UINT64_C(%d)" % x for x in row["arguments"])
            expected = row["expected"]
            checks.append(f"if ((uint64_t){name}({args}) != UINT64_C({expected})) return 1;")
    need(len(native) == 11 and len(checks) == 868, "portable ABI")
    caller = "\n".join(declarations + ["int main(void) {"] + checks +
                       ['puts("868");', "return 0;", "}", ""])
    path = out / "scalar.c"
    path.write_text(caller)
    mac.call(mac.FLAGS + ["-fno-lto", path, *objects, "-o", out/"scalar"])
    need(mac.call([out/"scalar"]) == b"868\n", "linked native ABI")
    return dict(corpus=digest(data), caller=digest(caller.encode()),
                matched_per_target=len(records), targets=tags, refusals=len(bad),
                matched_objects=len(records)*len(tags), grid=digest(grid),
                macos_functions=len(native), macos_calls=len(checks),
                android_ios_linux_execution=False)
