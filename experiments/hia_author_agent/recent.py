# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare native recent-result suggestions and all source offsets with hosted Core."""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from commute import argument_spans, obligations
from rename import LIMIT, digest, invoke, pinned, require, wire
from size_batches import details, recent_results

IMAGE = "788b09c14768adc3572eea1298f3d926c9a9359e8e248a2cedadbab1da85fe75"
SOURCE = "8bb1a2950bf7dc0eca8528893814f4df405382a4163b01c78feaf4681cd9c537"
MAGIC = b"HIARHS1\n"


def inspect(tool,raw,pin):
    from hepta.hia_agent_assembly import assemble_program_with_map
    require(0 < len(raw) <= LIMIT and digest(raw)==pin,"source_identity")
    pinned(tool,IMAGE)
    program, locations = assemble_program_with_map(raw)
    table = invoke(tool,raw)
    pinned(tool,IMAGE)
    require(table.startswith(MAGIC) and (len(table)-8)%56 == 0,"native proposal table")
    doc = program.as_dict()
    nodes = {r["path"]:r for r in locations["nodes"] if r["kind"]=="value_definition"}
    by_offset, starts = {}, {}
    for fi,fn in enumerate(doc["functions"]):
        name = fn["name"]
        for bi,block in enumerate(fn["blocks"]):
            label = block["id"]
            for oi,op in enumerate(block["ops"]):
                for slot,value in enumerate(op["out"]):
                    path = f"/functions/{fi}/blocks/{bi}/ops/{oi}/out/{slot}"
                    node = nodes[path]
                    a,b = node["byte_start"],node["byte_end"]
                    result = value["name"]
                    require(raw[a:b] == result.encode() and a not in by_offset,"definition spelling")
                    by_offset[a] = dict(function=name,block=label,output=result)
                    starts[name,label,result] = a

    observed = list(struct.iter_unpack("<7Q",table[8:]))
    require(all(row[0] in by_offset for row in observed),"native result offset")
    sites = [by_offset[row[0]] for row in observed]
    expected = recent_results(doc)
    require(sites == expected,"candidate list")
    labels = details(doc,sites,obligations()) if sites else []
    ranges = argument_spans(raw,locations,labels) if labels else []
    origins = []
    for actual,site,label,span in zip(observed,sites,labels,ranges,strict=True):
        key = site["function"], site["block"]
        source = starts[*key,label["before"][1]]
        require(actual == (starts[*key,site["output"]],source,*span),"native position disagreement")
        origins.append(dict(result=actual[0],prior_result=source,opcode=span[0],
                            left=list(span[1:3]),right=list(span[3:5]),law=label["rule"]))
    return dict(schema="hepta.experimental.hia.recent.v1",source_sha256=pin,core_sha256=program.sha256,
                native_reader=IMAGE,native_bytes=len(table),native_sha256=digest(table),count=len(sites),
                names=len(by_offset),sites=sites,positions=origins,operations=Counter(r["opcode"] for r in labels),
                source_positions_checked=True,host_agreement=True,inputs_executed=False,writes_sources=False,
                selects_winner=False,measures_products=False)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("reader",type=Path)
    parser.add_argument("--source-sha256")
    parser.add_argument("--sites-only",action="store_true")
    arg = parser.parse_args()
    sys.path.insert(0,str(arg.root.resolve(strict=True)))
    raw = sys.stdin.buffer.read(LIMIT+1)
    try:
        result = inspect(arg.reader.resolve(strict=True),raw,
                         digest(raw) if arg.source_sha256 is None else arg.source_sha256)
        print(json.dumps(result["sites"] if arg.sites_only else result,indent=2,sort_keys=True,ensure_ascii=False))
    except ValueError as exc:
        raise SystemExit(str(exc))
