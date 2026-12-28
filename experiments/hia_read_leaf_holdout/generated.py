"""Verified Core documents and pinned, existing HIA fixture constructors."""
from pathlib import Path
import json
import sys
from corpus import T, run, require, listing, blobs

TOOLS = ("cases","bulk","owned_elf_cases","owned_flow_cases","exports_cases")


def install(hepta,snap):
    files = listing(hepta,run.REV)
    paths = [f"tools/hia_selfhost_{x}.py" for x in TOOLS]
    (snap/"tools").mkdir(exist_ok=True)
    (snap/"tools/__init__.py").write_text("")
    for path,_,data in blobs(hepta,[(p,files[p]) for p in paths]):
        (snap/path).write_bytes(data)


def builders(hepta):
    from tools import hia_selfhost_cases as calls, hia_selfhost_bulk as bulk
    from tools import hia_selfhost_owned_elf_cases as elf, hia_selfhost_owned_flow_cases as flow
    from tools import hia_selfhost_exports_cases as exports
    files = listing(hepta,run.REV)
    where = {}
    for mod in (calls,bulk,elf,flow,exports):
        loc = Path(mod.__file__)
        name = "tools/"+loc.name
        require(loc.read_bytes()==run.command("git","show",run.REV+":"+name,cwd=hepta),"unmatched builder")
        where[mod] = {"group":"builders","repo":"Hepta","revision":run.REV,"path":name,
                      "git_blob":files[name],"origin":"builder"}
    yield dict(where[calls],literal="backward_chain_source"),calls.backward_chain_source()
    for d in bulk.bulk_cases():
        for fn in (bulk.fixture_source,bulk.reference_source):
            yield dict(where[bulk],literal=fn.__name__+"/"+d["id"]),fn(d)
    for mod in (elf,flow):
        for d in mod.cases():
            yield dict(where[mod],literal="cases/"+d["id"]),d["source"].encode()
    for fn in (exports.document,exports.allocated_document,exports.dense_document):
        yield dict(where[exports],literal=fn.__name__),exports.assembly(fn())


def programs(node):
    if type(node) is dict:
        if str(node.get("schema","")).startswith("hepta.hia.program.v") and "functions" in node:
            yield node
        else:
            for value in node.values():
                yield from programs(value)
    elif type(node) is list:
        for value in node:
            yield from programs(value)


def render(runtime):
    from hepta.hia_agent_assembly import render_assembly
    from hepta.hia_program import HIAProgramRejected
    files = listing(runtime,T.RUNTIME)
    paths = run.command("git","grep","-z","-l","-I","-F","hepta.hia.program.v",T.RUNTIME,"--","*.json",cwd=runtime)
    names = sorted(p.split(b":",1)[1].decode() for p in paths.split(b"\0") if p)
    for path,oid,data in blobs(runtime,[(n,files[n]) for n in names]):
        for i,doc in enumerate(programs(json.loads(data))):
            row = {"group":"rendered","repo":"hepta-runtime","revision":T.RUNTIME,"path":path,
                   "git_blob":oid,"origin":"core_json","literal":i}
            try:
                source = render_assembly(doc).encode()
            except HIAProgramRejected as e:
                row.update(decision="unrenderable_core",reason=e.code)
                source = None
            yield row,source
