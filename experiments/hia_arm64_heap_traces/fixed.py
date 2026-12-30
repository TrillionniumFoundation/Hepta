# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Five fixed in-memory records. No paths, commands or external services in the requests."""
import json
from struct import pack

LEDGER = "24f4e4842e4acafa180a5bdb3dc18c49760ee605de1f776683ba665afd212499"
VM = "db118314608168799a0d2c1210cec04ba38981a329e8da6cf4debcd07b267aa0"
PINS = {238:"484d51d061bed336ff50ce8777f1072e69ed5977ea36b8d27facefcbec3e74ee",
        564:"56dc8819541ebebdbb1c58c0e3375a1baec1fb4e3a383fa68684268220d04d95"}


def payloads(index):
    if index == 564:
        return {f"outcome-{m}":b"HSHOUT01"+pack("<Q",m)+bytes(96) for m in (1,2)}
    if index != 238:
        raise ValueError("corpus index")
    small = b'{"version":3,"sources":["in.ts"],"names":[],"mappings":"AAAA"}'
    def source_map(query):
        return b"HSRQ0001"+pack("<15Q",1,1,len(small),0,0,16,0,0,query,query,0,0,0,0,0)+small
    return {"previous-budget-case":source_map(0),"one-position":source_map(1),"cut":source_map(1)[:127]}


def subjects(root,runtime,ledger,events,semantic,c):
    from hepta.hia_agent_assembly import assemble_program
    c.pin(root/"hepta/hia_program_runtime.py",VM)
    records = list(map(json.loads,c.pin(ledger,LEDGER).splitlines()))
    for i,file in [(238,events),(564,semantic)]:
        row = records[i]
        prior, = [r for r in map(json.loads,c.pin(file,PINS[i]).splitlines()) if r.get("index") == i]
        c.need(prior["source"] == row["source"] and prior["path"] == row["path"],"identity")
        program = assemble_program(c.pin(runtime/row["path"],row["source"]))
        c.need(prior["core"] == row["core"] == c.digest(program.canonical_bytes),"checked inputs")
        requests = payloads(i)
        c.need(set(requests) == {r["case"] for r in prior["checks"]},"all cases")
        for check in prior["checks"]:
            c.need(check["capacity"] == [65536,65536] and check["budget"] == 3_000_000
                   and c.digest(requests[check["case"]]) == check["initial"]
                   and check["bytes_sent"] == len(requests[check["case"]]),"request")
        yield i,program,requests,prior
