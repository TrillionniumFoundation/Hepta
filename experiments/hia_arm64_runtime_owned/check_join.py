# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reassemble the source-map wrappers, project helpers and Runtime components."""
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import assemble_components

PIN = "24f4e4842e4acafa180a5bdb3dc18c49760ee605de1f776683ba665afd212499"
IMAGE = "c8c8f5eb3def409014dc6efef27197edbcb49a79613101066304f57e9025b5b9"
JOIN = "12831929484423551fa16eea66bfd7030d332c9cde545fefc4088ce8d9f0698a"
GROUPS = (
    (237,238,20,[234,233,235,236,232],"12f8bdc3b435281c946c4014c33b417ba51a35268ab982d86bd6fc9afe7bb598"),
    (241,242,9,[240,239],"e464cd9082bbe55fe2fa7579fca3046d6d27e5589562e5ac28e00496cf514978"),
)


def reference(prefix,parts):
    out = prefix
    offset = prefix.count(b"\nfn ")
    for whole in parts:
        src = whole.split(b"\n",1)[1]
        def shift(match):
            return match[1]+str(int(match[2])+offset).encode()
        out += re.sub(rb'(?m)(^fn f|"function":"f)([0-9]+)',shift,src)
        offset += whole.count(b"\nfn ")
    return out


def run(root,runtime,ledger,region,core,compiler,tmp):
    sys.path[:0] = [str(core),str(root)]
    import compile_filters as c
    _,model,_ = c.layout4.setup(root,region)
    records = list(map(json.loads,c.pin(ledger,PIN).splitlines()))
    c.pin(compiler,IMAGE)
    source = c.pin(HERE/"join.hepta.inc","e37fbeab0b2b03d486094d9387e491f630a8a9d600ce32d7c9e2adcc6044b226")
    c.need(source == assemble_components.source(root),"HIA authoring")
    tool = c.arm(region/"g3",source)
    c.need(c.digest(tool) == JOIN and tool == model(source)[0],"joiner model")
    exe = tmp/"join"
    c.save(exe,tool)
    results = {}

    def data(i):
        r = records[i]
        return c.pin(runtime/r["path"],r["source"])

    for fragment,whole,count,components,helper_sha in GROUPS:
        prefix = data(fragment)
        complete = data(whole)
        target = records[whole]
        # Project-specific helpers are only present within the complete
        # source. No remaining bytes of that file are supplied to the joiner.
        boundary = prefix.count(b"\nfn ")+count
        end = complete.index(f"\nfn f{boundary}(".encode())+1
        helpers = complete[len(prefix):end]
        c.need(helpers.count(b"\nend\n") == count and c.digest(helpers) == helper_sha,"helpers")
        first = prefix+helpers
        parts = [data(i) for i in components]
        payload = first+b"".join(parts)
        joined = c.arm(exe,payload)
        c.need(joined == reference(first,parts) == complete,"original source")
        c.arm(compiler,prefix,75)
        output = c.arm(compiler,joined)
        c.need(c.digest(output) == target["object"] and len(output) == target["bytes"],"assembled group")
        entry = joined.splitlines()[1]
        c.need(entry.startswith(b"fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32)") and
               b"\nexports(" not in joined,"private ABI")
        controls = [first,first+parts[0].replace(b"fn f0(",b"fn f1(",1),payload[:-1],
                    re.sub(rb'"function":"f[0-9]+"',b'"function":"f900"',payload,count=1)]
        for invalid in controls:
            c.arm(exe,invalid,75)
        # One extra copy receives a different function base. Check text only.
        variant = c.arm(exe,payload+parts[0])
        c.need(variant == reference(first,parts+[parts[0]]) and variant != complete,"additional module")
        results[target["path"]] = dict(fragment=fragment,components=components,helpers=count,
                                       helper_sha=helper_sha,input=c.digest(payload),output=c.digest(joined),
                                       entry=entry.decode(),functions=target["functions"],object=c.digest(output),
                                       bytes=len(output),negative=len(controls),extra_group=c.digest(variant))
    return dict(tool=JOIN,groups=results,executed_runtime_objects=False)


if __name__ == "__main__":
    paths = [Path(x).resolve(strict=True) for x in sys.argv[1:]]
    with TemporaryDirectory() as folder:
        print(json.dumps(run(*paths,Path(folder)),indent=2,sort_keys=True))
