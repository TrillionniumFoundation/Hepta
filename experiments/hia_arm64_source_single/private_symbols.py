# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Closed corpus comparison. Read ET_REL bytes only, never execute objects."""
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import json
import re

IMAGE = "5ce7df1ee6fa3586d3857f80e777c75cb3aa5e6c47a3738d886338c08f037bcf"


def check_private(raw, obj, item, reference, c):
    names = re.findall(rb"^fn ([A-Za-z_][A-Za-z0-9_]*)\(",raw,re.M)
    c.need(names and len(names) == len(set(names)) and b"\nexports(" not in raw, "private symbols")
    n = item["text_bytes"]
    body = obj[64:64+n]
    c.need(c.digest(body) == item["text"], "historical code")
    # The historical assembler uses STP FP/LR, MOV FP/SP, SUB SP/SP/page count.
    # Count the entire three-word prologue at instruction boundaries.
    head = bytes.fromhex("fd7bbfa9fd030091")
    offsets = []
    for match in re.finditer(re.escape(head),body):
        start = match.start()
        adjust = int.from_bytes(body[start+8:start+12], "little")
        if start % 4 == 0 and adjust & 0xffc003ff == 0xd14003ff and (adjust >> 10 & 4095):
            offsets.append(start)
    c.need(len(offsets) == len(names) and offsets[0] == 0, "function boundaries")
    symbols = [(key.decode(),False,p,q-p) for key,p,q in zip(names,offsets,offsets[1:]+[n],strict=True)]
    c.need(reference.expected(body,symbols) == obj,"complete ELF")
    return len(names)


def regions(root, region, exe, c):
    c.pin(exe,IMAGE)
    ledger = c.pin(region/"result.jsonl",c.layout4.PINS["result.jsonl"])
    records = [json.loads(line) for line in ledger.splitlines()]
    items = [r for r in records if r["group"] == "tree" and r["new"] == 0]
    c.need(len(items) == 457, "three-buffer population")

    with ProcessPoolExecutor(max_workers=3,mp_context=get_context("spawn")) as pool:
        return dict(pool.map(one, ((root,exe,item) for item in items)))


def one(params):
    import compile_filters as c
    import owned_reference
    root, exe, item = params
    path = item["path"]
    raw = c.pin(root/path,item["source"])
    try:
        obj = c.arm(exe,raw)
        n = check_private(raw,obj,item,owned_reference,c)
    except Exception as exc:
        raise ValueError((path,str(exc))) from exc
    return path, dict(object=c.digest(obj), size=len(obj), functions=n)
