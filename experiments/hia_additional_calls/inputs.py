"""Verify the frozen 61 artifacts and independently evaluate their source programs."""
from collections import Counter
from hashlib import sha256
import json

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_agent_buffers import reference_observation
from hepta.hia_program import verify_program
from hepta.hia_program_runtime import execute_program, HIAProgramTrap
from cases import M, borrowed, scalars

PIN = "f0829d5cbc20382ce5e8597b04e1d25438cfc44092940a5ce4fd6210713f38f1"


def need(condition, why):
    if not condition:
        raise ValueError(why)


def digest(value):
    return sha256(value).hexdigest()


def manifest(root, receipt, objects):
    raw = receipt.read_bytes()
    need(digest(raw) == PIN, "receipt identity")
    record = json.loads(raw)
    products = record["products"]
    need(record["schema"] == "hia.additional-native-inputs.v1" and len(products) == 61 and
         len({r["path"] for r in products}) == 61 and
         sum(len(r["exports"]) for r in products) == record["export_count"] == 93 and
         sum(r["bytes"] for r in products) == record["size"] == 253344 and
         Counter(r["profile"] for r in products) == record["counts"], "manifest shape")
    names = {digest(r["path"].encode())+".o" for r in products}
    need({p.name for p in objects.glob("*.o")} == names, "object set")
    corpus = []
    for r in products:
        path = root/r["path"]
        obj = objects/(digest(r["path"].encode())+".o")
        need(not path.is_symlink() and not obj.is_symlink(), "symlink")
        source, binary = path.read_bytes(),obj.read_bytes()
        need(digest(source) == r["source_sha256"], ("source identity",r["path"]))
        need(digest(binary) == r["sha256"] and len(binary) == r["bytes"] and
             binary.startswith(b"\x7fELF\x02\x01\x01") and binary[16:20]==b"\x01\0\x3e\0",
             ("object identity",r["path"]))
        need(r["exports"] and len(set(r["exports"])) == len(r["exports"])
             and set(r["imports"]) <= {"calloc","free"}, "fixed ABI")
        corpus.append((r,source,binary))
    return corpus


def programs(row,raw):
    if row["profile"] == "assembly_v2":
        need(raw.startswith(b"hia-asm.v2 "), "v2 source")
        original = target = assemble_program(raw)
        payload = raw
    else:
        source = json.loads(raw)
        need(source["schema"] == row["profile"], "profile")
        original = verify_program(source)
        payload = original.canonical_bytes if original.structured_bytes is not None else raw
        document = original.as_dict()
        latest = ("hepta.hia.program.v9" if document["schema"] == "hepta.hia.program.v9"
                  else "hepta.hia.program.v8")
        target = verify_program(dict(document,schema=latest))
    need(digest(payload) == row["payload_sha256"] and target.sha256 == row["core_sha256"],
         ("payload or Core identity",row["path"]))
    funcs = {fn["name"]:fn for fn in original.as_dict()["functions"]}
    need(set(row["exports"]) <= funcs.keys(), "exports")
    return original,target,funcs


def scalar(p,name,args):
    try:
        report = execute_program(p,name,args,max_steps=500000,max_heap_bytes=4*M)
    except HIAProgramTrap as trap:
        need(trap.report["status"]=="trapped", "trap report")
        return dict(trap=trap.code)
    need(report["status"] == "returned" and len(report["values"]) == 1, "scalar observation")
    return dict(result=report["result"])


def snapshot(p,name,data,args):
    case = dict(function=name,arguments=[dict(bytes_hex=data.hex()),*args])
    observation = reference_observation(p,case,((name,M),),steps=500000,heap=4*M)
    need(observation["status"] in ("returned","trapped"), "borrow budget")
    # A separate direct byte model supplies the complete expected contents,
    # including the unchanged prefix and suffix of a mutable external root.
    after = bytearray(data)
    i = args[0]
    if name == "read_byte":
        expected = dict(result=after[i]) if i < len(after) else dict(trap="bounds")
    else:
        expected = dict(result=0)
        if args[2] and i < len(after):
            after[i] = (after[i]+args[1]) & 255
            expected = dict(result=after[i])
    vm = (dict(result=observation["values"][0]) if observation["status"]=="returned" else
          dict(trap=observation["trap_code"]))
    need(vm == expected and observation["buffers"][0]["sha256"] == digest(after),
         "borrowed VM and byte model disagree")
    return vm,bytes(after)


def plan(row,raw):
    original,target,funcs = programs(row,raw)
    work = []
    for name in row["exports"]:
        fn = funcs[name]
        kinds = tuple(p["type"] for p in fn["params"])
        need(len(fn["returns"]) == 1,"single result ABI")
        cases = []
        if name in ("read_byte","update_byte"):
            signature = ("readbuf","usize") if name=="read_byte" else ("mutbuf","usize","u8","bool")
            need(kinds == signature and fn["returns"] == ["u32"] and original.sha256 == target.sha256,
                 "borrowed signature")
            for data,args in borrowed(name):
                ref,after = snapshot(original,name,data,args)
                cases.append((args,data,after,ref))
        else:
            need(name in original.scalar_entrypoints and name in target.scalar_entrypoints,
                 ("not scalar",name))
            for args in scalars(name,kinds):
                ref = scalar(original,name,args)
                if original.sha256 != target.sha256:
                    need(scalar(target,name,args) == ref, ("schema behavior",row["path"],name,args))
                cases.append((args,None,None,ref))
        need(cases,("empty cases",name))
        work.append((name,kinds,fn["returns"][0],cases))
    return dict(source_core=original.sha256, upgraded=original.sha256!=target.sha256),work
