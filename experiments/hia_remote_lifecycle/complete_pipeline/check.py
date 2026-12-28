"""Offline audit of the two complete-pipeline MCP runs. No artifact is executed."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys
import types

PINS = {
    "prepared_context": "f74ac202459812c8a93568cd02f9a1f5d69d8e3630b08e1e0a21e75e415d2b53",
    "mcp_integration": "4e20c227f105c5cfffa3d2c87e7fdd2c46afc8cdbc128f5a9dab482023a82d5a",
    "object_consumer": "2c7a1bc40664bedf61fb4c2e2c9d378f346e1ab27b863493475efb2d766d1dc8"}
SOURCES = {
    "hepta": {"commit": "93bea8ccc50e7114404e6299920811e754cd39bd",
              "tree": "16d7d812d1000c4071715aee2e932605b4d7d296"},
    "runtime": {"commit": "426811329e40b67d2c42b4bfa4bdc373059ae417",
                "tree": "cd11f4d7ebb34bb94cf5988dd7b7d09b3e12ea7e"}}
RUNTIME = "d3d4671813eb6bc9da45d1077089f1d80b931b1243984551d36781fc32eab325"
PREPARED = "3265c533f8168409d017557bbfa3759c71d137afb60816856067f13daf996125"
CONSUMED = "c708ae405ea9536088aadb51f3eccc68aa1809c55c0241673ce3a6542cdbdbdf"


def check(flag):
    if not flag:
        raise ValueError("record mismatch at line "+str(sys._getframe(1).f_lineno))


def digest(data):
    return sha256(data).hexdigest()


def tools(runtime,name):
    # Load only fixed review sources, never code supplied by the evidence.
    path = runtime/"tests"/("hia_complete_pipeline_"+name+".py")
    raw = path.read_bytes()
    check(digest(raw) == PINS[name])
    mod = types.ModuleType(name)
    mod.__file__ = str(path)
    exec(compile(raw,str(path),"exec"),mod.__dict__)
    return mod


def originals(root,prep):
    check(root.is_absolute() and root.resolve(strict=True) == root and root.is_dir())
    def read(rel):
        check(prep.relative_original_path(rel) and (root/rel).resolve(strict=True) == root/rel)
        return prep.read_original(root/rel)
    return read


def owners(report,api,prep,read):
    config = api.decode_json(read("runtime-config.json"))
    ids = {}
    records = report["original_workers"]
    calls = report["scene"]["original_calls"]
    check([c["tool"] for c in calls] == list(prep.TOOLS) and set(records) == set(prep.TOOLS))
    for c in calls:
        t = c["tool"]
        data = records[t]
        prefix = "worker-"+t+"/"
        def get(n):
            return api.decode_json(read(prefix+n))
        o = get("owner-record.json")
        check(o == data["owner"])
        ids[t] = o["id"]
        stream = data["capture"]["streams"]["stdout"]
        body = read(prefix+stream["path"])
        check(len(body) == stream["retained_bytes"] and digest(body) == stream["sha256"])
        check(data["capture"]["status"] == "COMPLETE" and
              read(prefix+data["capture"]["streams"]["stderr"]["path"]) == b"")
        request = read(prefix+"process-request.json")
        worker = prep.validate_worker(api,c,config,report["installation"],o,
                                      read(prefix+"request.stdin.bin"),request,body)
        check(worker == data["worker"] and data["status"] == get("terminal-observation.json"))
        for state in (data["status"],get("terminal-after-restart.json")):
            prep.validate_terminal(state,o["id"],api.decode_json(request)["launch_nonce"])
        replay = [r for r in report["calls"] if r["tool"] == t and r["arguments"] == c["arguments"]]
        check(len(replay) == 3 and all(r["response"] == c["response"] for r in replay))
    check(len(set(ids.values())) == 3)
    return ids


def audit(first, second, runtime, descriptor=PREPARED, completed=CONSUMED, binary=RUNTIME):
    api = tools(runtime, "mcp_integration")
    prep = tools(runtime, "prepared_context")
    models = tools(runtime, "object_consumer")
    decode = api.decode_json
    previous, current = originals(first, prep), originals(second, prep)
    inventories, summaries, identities = [], [], []
    check(digest(previous(prep.NAME)) == descriptor and digest(current("report.json")) == completed)
    reports = a,b = [decode(f("report.json")) for f in (previous,current)]
    check(all(a[k] == b[k] for k in list(prep.CURRENT_FIELDS)+["selection","installation"]))
    for index, (read, r) in enumerate(zip((previous,current), reports)):
        check(r["status"] == "PASS" and r["sources"] == r["sources_after"] == SOURCES)
        check(r["runtime_binary_sha256"] == binary and r["cleanup_errors"] == [])
        check(r["environment_profile"] == "private-local-ssh-v1")
        check(prep.CHECKS <= set(r["checks"]) and all(v is True for v in r["checks"].values()))
        check(len(r["checks"]) == (7,10)[index] and len(r["transport_sessions"]) == 2)
        scope = r["scope"]
        check(all(scope[k] is False for k in ("whole_worker_native", "machine_refinement_proved",
              "production_deployed", "fresh_model_learning_test", "net_optimization_benefit_proved")))
        clean = decode(read("private-local-ssh-cleanup.json"))
        check(clean["errors"] == [] and clean["original_daemon_returncode"] == 0
              and len(clean["removed_private_credentials"]) == 3)
        scene = r["scene"]
        check(scope["generated_object_executed"] is scene["generated_object_executed"] is bool(index))
        check(scene["inner_limitations_preserved"] is True)
        check([x["tool"] for x in scene["refusals"]] == ["hia_emit","hia_emit","hia_verify","hia_slot_status"])
        for x in scene["refusals"]:
            y = x["response"]
            check(y["status"] == "rejected" and y["error"]["code"] == "E_HIA_COMPLETE_PIPELINE_PROFILE"
                  and y["error"]["phase"] == "runtime_admission" and "result" not in y)
        ids = owners(r,api,prep,read)
        identities.append(ids)
        check(scene["readback"] == decode(read("readback.json")))
        inv = {}
        for i,row in enumerate(scene["readback"], 1):
            key = re.fullmatch("read-%03d-([a-z0-9_.-]+)\\.bin" % i, row["path"])[1]
            data = read(row["path"])
            check(key not in inv and digest(data) == row["sha256"] == row["artifact"]["sha256"]
                  and len(data) == row["bytes"])
            inv[key] = data,row
        check(set(inv) == prep.READBACK_LABELS)
        inventories.append(inv)
        def part(name):
            return inv[name][0]
        check(part("native-object") == part("output-core.o"))
        check(part("native-object").startswith(b"\x7fELF"))
        inner = decode(part("output-workspace.receipt.json"))
        check(inner == scene["inner_receipt"] and inner["output_sha256"] == digest(part("native-object")))
        check(inner["source_export"]["object_only"] is True and
              inner["source_export"]["generated_object_executed"] is False)
        core = digest(part("canonical-core"))
        proof = decode(part("core-verification"))
        check(proof["candidate_core_sha256"] == core and proof["installation"] == r["installation"])
        check(len(proof["checks"]) == 1 and proof["checks"][0]["checker"]["method"] == "core_admission")
        check(proof["subject"] == {"kind":"core"} and proof["base_program"] is None)
        journal = read("calls.jsonl")
        summaries.append(dict(report_sha256=digest(read("report.json")), checks=len(r["checks"]),
            journal_sha256=digest(journal), journal_lines=len(journal.splitlines()), elapsed_ns=r["elapsed_ns"],
            readbacks=len(inv), core_sha256=core, object_sha256=digest(part("native-object")),
            object_bytes=len(part("native-object")), refusal_count=len(scene["refusals"]),
            confirmed_owners=len(ids), original_calls_replayed_twice=True, sessions=2))
    check(set(identities[0].values()).isdisjoint(identities[1].values()))
    orig = inventories[0]
    sources = decode(orig["original-source-manifest.json"][0])
    cold = orig["original-cold-report.json"][0]
    prepared = prep.PreparedContext(api,first/prep.NAME,descriptor,
        current={k:b[k] for k in prep.CURRENT_FIELDS},sources=sources,
        cold_path=Path(a["selection"][api.FIELDS[4]]),cold_raw=cold)
    reused = []
    for k,(data,row) in inventories[1].items():
        retained = prepared.read(row["artifact"],k)
        if retained is not None:
            check(retained == (data,row["retained_origin"]))
            reused.append(k)
        else:
            check("retained_origin" not in row)
    check(prepared.summary() == b["prepared_context"] and set(reused) == prep.CACHE_LABELS)
    prepared.check_preserved()
    check(summaries[0]["core_sha256"] != summaries[1]["core_sha256"])
    check(summaries[0]["object_sha256"] != summaries[1]["object_sha256"])
    x = b["scene"]["external_object_consumer"]
    def get(path):
        return current("object-consumer/"+path)
    check(x == decode(get("report.json")) and x["status"] == "PASS" and x["cases_passed"] == 3)
    check(x["MCP_emit_remains_object_only"] is x["generated_object_executed"] is True)
    check(all(x[k] is False for k in ("machine_refinement_proved","production_deployed",
        "source_receipt_rewritten","external_host_assembler_used","external_host_linker_used",
        "arbitrary_program_execution_authorized")))
    for k in ("core.o","workspace.receipt.json"):
        check(part("output-"+k) == get("delivered-"+k))
    obj = part("output-core.o")
    check(digest(obj) == x["object_sha256"] and x["installation"] == b["installation"])
    check(digest(part("output-workspace.receipt.json")) == x["producer_receipt_sha256"])
    check(decode(part("canonical-core")) == models.fixture())
    ref = x["reference"]
    check(ref == decode(get("reference.json")) and ref["core_sha256"] == summaries[1]["core_sha256"])
    results = []
    checked = parse_object(obj)
    for (name,count,result),case,vm in zip(models.CASES,x["cases"],ref["cases"],strict=True):
        check(case["entry"] == vm["entry"] == name and case["execution_attempted"] is True)
        y = case["execution"]
        check(y == decode(get(name+".execute.json")) and y["status"] == "PASS")
        check(y["returncode"] == y["expected_exit"] == vm["expected_exit"] == result == 37+sum(range(count)))
        check(vm["Core_VM"]["values"] == [result] and vm["Core_VM"]["status"] == "returned")
        check(vm["loop_count"] == count and vm["Core_VM"]["program_sha256"] == ref["core_sha256"])
        check(all(y[k] is True for k in ("leader_reaped","executable_process_observed",
            "owned_process_group_cleanup_returned","exact_sealed_bytes_before_and_after")))
        final = get(name+".elf")
        check(y["final_sha256"] == digest(final))
        binding = models.bind_linked(final,checked,name)
        check(binding == case["binding"] == decode(get(name+".binding.json")))
        wire = b"HIALNK01"+struct.pack("<3Q",1,len(name),0)+name.encode()+struct.pack("<Q",len(obj))+obj
        check(wire == get(name+".link-input"))
        link = decode(get(name+".link.json"))
        check(link["linker_sha256"] == x["linker_sha256"] and get(name+".link.stderr") == b"")
        models.validate_link_capture(link["capture"],wire,final)
        for k in ("stdout","stderr"):
            check(get(name+".execute."+k) == b"" and y[k]["sha256"] == digest(b""))
        results.append(dict(entry=name,count=count,result=result,sha256=digest(final),bytes=len(final)))
    return dict(status="PASS",sources=SOURCES,runtime_sha256=binary,prepared_sha256=descriptor,
                retained_readbacks=sorted(reused),originals=len(prepared.inventory),runs=summaries,
                distinct_selected_workers=6,targets=results,linker_sha256=x["linker_sha256"],
                producer_executed_object=False,separate_consumer_executed=True,
                deployed=False,machine_refinement_proved=False)


def parse_object(data):
    # ELF64 little-endian relocatable, single .text and three public functions.
    check(data[:7] == b"\x7fELF\x02\x01\x01" and struct.unpack_from("<HH",data,16) == (1,62))
    at, = struct.unpack_from("<Q",data,40)
    size,n,idx = struct.unpack_from("<HHH",data,58)
    check(size == 64 and n == 7 and idx < n and at+size*n <= len(data))
    rows = [struct.unpack_from("<IIQQQQIIQQ",data,at+i*size) for i in range(n)]
    def body(i):
        off,size = rows[i][4:6]
        check(off+size <= len(data))
        return data[off:off+size]
    def string(pool,i):
        return pool[i:pool.index(b"\0",i)].decode("ascii")
    labels = {string(body(idx),row[0]):i for i,row in enumerate(rows)}
    check(set(labels) == {"",".text",".symtab",".strtab",".shstrtab",".rela.text",".note.GNU-stack"})
    check(not body(labels[".rela.text"]) and not body(labels[".note.GNU-stack"]))
    code = labels[".text"]
    text,syms,strings = (body(labels[k]) for k in (".text",".symtab",".strtab"))
    check(rows[code][1:3] == (1,6) and text and len(syms)%24 == 0)
    exports = {}
    for sym,info,other,section,start,width in struct.iter_unpack("<IBBHQQ",syms[48:]):
        check(section == code and info in (2,18) and width and start+width <= len(text))
        if info == 18:
            name = string(strings,sym)
            check(not other and name not in exports)
            exports[name] = start
    check(set(exports) == {"probe_zero","probe_five","probe_eight"})
    return dict(text=text,exports=exports,object_sha256=digest(data),text_sha256=digest(text))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("first","second","runtime"):
        p.add_argument(k,type=Path)
    p.add_argument("--descriptor",default=PREPARED)
    p.add_argument("--completed",default=CONSUMED)
    p.add_argument("--binary",default=RUNTIME)
    print(json.dumps(audit(**vars(p.parse_args())),sort_keys=True))
