# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Fixed read-only slices and scalar control flow. No output execution."""
import json
from types import SimpleNamespace
from unittest.mock import patch

from controlled import M,call

WIN = "x86_64-pc-windows-msvc"
REFERENCES = (
    ("hia_win64_buffer","3c4aa0d4bdb46905c1b0f11ed1931f177344f3a538e47e8427c98d055e51fbeb"),
    ("hia_win64_source","f0432f1b2019f9faa12bf89412b7e6b2fd98a51ce526ec856097e5e9d9567964"),
)


def collect(t):
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    import native
    c = t.c
    root = t.root/"experiments"
    sources = list(map(json.loads,c.pin(root/"hia_arm64_runtime_targets/hepta.jsonl",native.TREE).splitlines()))
    refs = []
    for path,digest in REFERENCES:
        rows = json.loads(c.pin(root/path/"results.json",digest))["items"]
        refs.append({item["name"]:item for item in rows})
    items = {}
    for i in range(75,88):
        row = sources[i]
        raw = c.pin(t.root/row["path"],row["source"])
        program = assemble_program(raw)
        doc = program.as_dict()
        name = doc["functions"][0]["name"]
        flow = i >= 84
        ref = refs[flow][name]
        v1 = render_assembly(doc).encode()
        c.need(c.digest(raw) == ref["v2_sha256" if flow else "v2"] and
               c.digest(v1) == ref["v1_sha256" if flow else "v1"],(i,"source"))
        outputs = []
        for version,data in (("v2",raw),("v1",v1)):
            n,o,_ = call(t,201,name+"-"+version,data,bytes(M),bytes(M))
            c.need(0 < n <= 65528 and json.loads(o[:n]) == doc,(i,"model"))
            outputs.append(o[:n])
        payload = outputs[0]
        c.need(payload == outputs[1] and c.digest(payload) == ref["core_sha256" if flow else "core"],(i,"Core"))
        items[i] = (payload,name,ref)
    return items


def run(t):
    import cross_entries
    c = t.c
    items = collect(t)
    products = {}
    for stage,indices,profile,other in ((558,range(75,84),"buffer",(86,)),(561,range(84,88),"flow",(75,80))):
        for i in indices:
            payload,name,ref = items[i]
            n,o,_ = call(t,stage,name,payload,bytes(M),bytes(M),24_000_000)
            c.need(0 < n < 16384,(i,"Win64 size"))
            obj = o[:n]
            flow = stage == 561
            expected = ref["targets" if flow else "objects"][WIN]
            c.need(c.digest(obj) == expected,(i,"full object"))
            # The existing independent COFF reader needs only a digest helper.
            with patch.object(cross_entries,"e",SimpleNamespace(digest=c.digest),create=True):
                fields = cross_entries.coff(obj,name,profile)
            c.need(fields["text_bytes"] == ref["win_text_bytes" if flow else "win_bytes"],(i,"text"))
            products[i] = dict(**fields,core=c.digest(payload),coff=c.digest(obj),length=n)
        for i in other:
            payload,name,_ = items[i]
            n,_,_ = call(t,stage,"other-"+name,payload,bytes(M),bytes(M),4_000_000,denied=True)
            c.need(n == 0xffffffff,(i,"wrong profile"))
        for label,data,size in (("missing-schema",b"{}",M),("output-size",items[indices[0]][0],M-1)):
            n,_,_ = call(t,stage,label,data,bytes(size),bytes(M),denied=True)
            c.need(n == 0xffffffff,(label,"refusal"))
    c.need(set(products) == set(range(75,88)),"all fixed sources")
    return products
