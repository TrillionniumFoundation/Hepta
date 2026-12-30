# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check fixed emitted and linked ARM64 application objects without loading them."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import re
from pathlib import Path

from inspect_three import digest, need, read, indexed, replacement, decode
from android_elf import link


def inputs(three, complete, final, common, records, bulk, reference, g3, mac, previous, earlier):
    manifest = read(records, "bccb4b96002c5418bd3cb95cc5cb07977761613a3c58830b80f4661b5987db12")
    current = read(previous/"comparison.jsonl", "7408458398c75cc486b07d5a1fb965a4ac8d16c0453fa84fa26ef640fc770004")
    typed = read(earlier/"comparison.jsonl", "74e51b3261ceeafc4ad4ca377d4c3025cdad7a431caf10f3693cf0aea3b80595")
    rows = [json.loads(s) for s in current.splitlines()]
    raw = list(three.inputs(manifest, bulk))
    need(len(raw) == len(rows) == 457, "private count")
    for expected, (row, src) in zip(rows, raw):
        need(row["path"] == expected["path"] and digest(src) == expected["source"], "private source")
        yield "three", expected, src, row

    base = json.loads(read(final/"baseline.json", complete.REFERENCE))
    request = complete.Frames(reference/"batch.xz", base["requests"])
    response = complete.Frames(reference/"responses.xz", base["responses"])
    matrix = request.take()
    need(digest(matrix) == common.MATRIX, "typed selection")
    other = [json.loads(s) for s in typed.splitlines()]
    cases = common.cases(matrix)
    need(len(other) == len(cases) == 113, "typed count")
    for expected, row in zip(other, cases):
        src = request.take()
        need(row["path"] == expected["path"] and digest(src) == expected["source"], "typed source")
        method = common.route(row, src)
        need(method == expected["route"], "route")
        core = src
        if method != "direct":
            core = mac.invoke(g3/method, src)
            need(core == response.take(), "typed Core")
        need(digest(core) == expected["core"] and digest(response.take()) == expected["linux"], "typed baseline")
        yield "typed", expected, core, json.loads(core)
    response.finish()
    request.finish()


def check_cases(cases, mac, model, sdk, a64, kit, bins, tools, out):
    def one(case):
        key, expected, source, info = case
        path = expected["path"]
        obj = mac.invoke(tools[key], source)
        if key == "three":
            legacy = mac.invoke(kit/"hia", source)
            old = legacy[8192:8192+info["text_bytes"]]
            need(digest(legacy) == info["image"] and digest(old) == expected["old"], "old code")
            code, guards = replacement(old)
            need(len(guards) == expected["guards"], "Darwin guard count")
            names = indexed(source, old)
        else:
            listing = model.listing(a64, info)
            code = obj[64:64+4*len(listing[0])]
            names = listing[2]
            need([n for n, b, _ in names if b] == expected["exports"] or
                 sorted(n for n, b, _ in names if b) == sorted(expected["exports"]), "explicit exports")
        need(digest(code) == expected["text"], ("cross-platform code", path))
        ends = [s[2] for s in names[1:]]+[len(code)]
        syms = [(n, b, p, end-p) for (n, b, p), end in zip(names, ends)]
        need(a64.expected(code, syms) == obj, ("complete ELF", path))
        listing_data, meta, library, size = link(mac, bins, out, obj, code, syms)
        if key == "three":
            result, _ = decode(listing_data, code, names, guards)
            result["objects"] = 1
        else:
            lines = re.sub(rb"^[0-9a-f]{16} <[^>]+>:$", b"", listing_data, flags=re.M)
            result = sdk.inspect(lines.decode(), code, info, listing)
        entry = dict(path=path, input=expected["source"], code=digest(code), object=digest(obj),
                     library=library, object_bytes=len(obj), library_bytes=size,
                     public=sum(b for _, b, _ in names), route=expected.get("route", "three"))
        return key, entry, result, meta

    rows, totals, loads = [], {"three": Counter(), "typed": Counter()}, Counter()
    with ThreadPoolExecutor(max_workers=4) as pool:
        for key, entry, report, meta in pool.map(one, cases):
            rows.append(entry)
            totals[key].update(report)
            need(meta["api"] == 24 and meta["alignment"] == 16384 and meta["ndk"] == "r28b", "NDK")
            loads[str(meta["loads"])] += 1
    return rows, totals, loads
