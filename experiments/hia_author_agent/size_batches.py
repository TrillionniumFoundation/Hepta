# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compose disjoint groups of native operand exchanges and verify both whole Core documents once."""
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from commute import IMAGE, RULE_FILE, RULES, argument_spans, flip, obligations, select_sites, swap
from rename import LIMIT, digest, pinned, require, wire


def recent_results(doc):
    """The right-hand-result proposal in source order, before imposing any batch limit."""
    sites = []
    for fn in doc["functions"]:
        for block in fn["blocks"]:
            prior = None
            for op in block["ops"]:
                if op["op"] == "const":
                    continue
                if op["op"] in RULES and op["args"][1] == prior and op["args"][0] != prior:
                    sites.append(dict(function=fn["name"],block=block["id"],output=op["out"][0]["name"]))
                prior = op["out"][0]["name"] if len(op["out"]) == 1 else None
    return sites


def details(doc,sites,checked):
    require(type(sites) is list and sites, "empty_selection")
    rows = []
    for start in range(0,len(sites),16):
        for row in select_sites(doc,sites[start:start+16]):
            row["site"] += start
            require(checked[row["rule"]] == "unsat", "missing_law")
            rows.append(row)
    rows.sort(key=lambda r:r["index"])
    keys = [tuple(r["index"]) for r in rows]
    require(len(keys) == len(set(keys)) == len(sites), "repeated_site")
    return rows


def batches(checker,raw,spans,cost):
    # The native checker sees disjoint windows in the original, not the
    # output of previous batches. Every exchange preserves total length.
    changed = bytearray(raw)
    stop = 0
    for first in range(0,len(spans),16):
        positions = spans[first:first+16]
        start = positions[0][0]
        last = positions[-1]
        close = raw.find(b")",last[4])
        require(stop <= start and close >= last[4],"window_order")
        stop = max(close+1,last[0]+16)
        require(stop <= len(raw),"window_bounds")
        relative = [tuple(i-start for i in row) for row in positions]
        window = raw[start:stop]
        proposal = swap(checker,window,relative)
        require(len(proposal) == len(window),"window_length")
        changed[start:stop] = proposal
        cost.update(native_swap_calls=1,native_input_bytes=len(window)+8+40*len(positions),
                    native_output_bytes=len(proposal))
    # Project the global spans independently, without window or batch offsets.
    wanted = bytearray(raw)
    for _,a,b,c,d in spans:
        wanted[a:d] = raw[c:d]+raw[b:c]+raw[a:b]
    require(changed == wanted and len(changed) == len(raw) and raw != changed, "window_projection")
    return bytes(changed)


def compose(checker,raw,pin,sites):
    from hepta.hia_agent_assembly import assemble_program_with_map
    require(0 < len(raw) <= LIMIT and digest(raw) == pin,"source_identity")
    pinned(checker,IMAGE)
    checked = obligations()
    program,locations = assemble_program_with_map(raw)
    rows = details(program.as_dict(),sites,checked)
    old = argument_spans(raw,locations,rows)
    cost = Counter(core_swap_checks=1,swap_sites=len(rows))
    candidate = batches(checker,raw,old,cost)
    after,now = assemble_program_with_map(candidate)
    require(flip(program,rows).canonical_bytes == after.canonical_bytes and
            flip(after,rows).canonical_bytes == program.canonical_bytes,"other_core_changes")
    inverse = details(after.as_dict(),sites,checked)
    revised = argument_spans(candidate,now,inverse)
    require(batches(checker,candidate,revised,cost) == raw,"exact_inverse")
    for a,b in zip(rows,inverse,strict=True):
        require(a["index"] == b["index"] and a["rule"] == b["rule"] and a["site"] == b["site"] and
                a["before"] == b["after"] and a["after"] == b["before"],"invalid_inverse")
    pinned(checker,IMAGE)
    proof = dict(schema="hepta.experimental.hia.composed-swaps.v1",source_sha256=pin,
                 candidate_sha256=digest(candidate),core_sha256=program.sha256,candidate_core_sha256=after.sha256,
                 checked_sites=len(rows),batches=(len(rows)+15)//16,cost=cost,checker=IMAGE,rules=RULE_FILE,
                 sites_sha256=digest(wire(sites)),details_sha256=digest(wire(rows)),
                 ranges_sha256=digest(wire([old,revised])),laws=Counter(r["rule"] for r in rows),
                 all_other_core_fields_unchanged=True,exact_source_inverse=True,inputs_executed=False,
                 backend_equivalence_proved=False)
    return candidate,proof
