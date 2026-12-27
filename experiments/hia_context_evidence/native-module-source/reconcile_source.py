"""Read back the two-source experiment without assembling, executing or loading any target."""
import argparse
from base64 import b64encode
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import runpy
from struct import pack
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
GRAPH_CHECK="67ef022c1bddf4f3cea18fde2cd24e37efb018d3edc6885d5e1f0c7b5be70d53"
FRAME_CHECK="1880355f85515b530b08b06f6a9b6ea255e574b46d446f0a6fa89dcab47938d6"


def need(ok,label):
    if not ok:
        raise ValueError(label)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canon(v):
    return (json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def load(path,digest):
    need(path.resolve()==path and sha(path.read_bytes())==digest,"checker")
    return SimpleNamespace(**{k:v for k,v in runpy.run_path(str(path)).items() if not k.startswith("_")})


def graph_wire(case,calls):
    # Reconstruct only the two-module/one-symbol profile directly from the
    # v2 text. Neither the upstream workspace encoder nor a parser is loaded.
    a,b=case["args"][:2]
    m=re.fullmatch(rb"#module app\.entry (\w+)=lib\.(\w+)\(u64(?:,u64){0,5}\)->u64",a.splitlines()[0])
    need(m is not None,"graph interface")
    alias,symbol=m.groups()
    need(re.findall(rb"\bcall (\w+)\(",a)==[alias]*calls and
         re.findall(rb"\nfn (\w+)\(",b)==[symbol],"graph names")
    names=bytearray()
    def add(name):
        at=len(names)
        names.extend(name)
        return (at,len(name))
    entry=add(b"app")
    left=add(b"app")
    fn=add(b"entry")
    sites=[v for _ in range(calls) for v in (0,*add(alias))]
    imp=[0,*add(alias),*add(b"lib"),*add(symbol)]
    public=add(b"entry")
    right=add(b"lib")
    target=add(symbol)
    export=add(symbol)
    fields=[2,2,1,calls,2,len(names),*entry,0,
            *left,0,1,*right,1,1,0,*fn,0,1,*target,0,*imp,*sites,0,*public,1,*export]
    return b"HIAMOD01"+pack("<"+str(len(fields))+"Q",*fields)+names


def check_graph(row,case):
    calls=2 if row["name"]=="spread" else 1
    need(sha(graph_wire(case,calls))==row["graph_input_sha256"],"graph input")
    fields=[int.from_bytes(b"HIAMOR01","little"),2,2,1,calls,2,0,0,1,0,1]+[1]*calls+[0,2**64-1]
    raw=pack("<"+str(len(fields))+"Q",*fields)
    need(row["input_sha256"]==list(map(sha,case["args"][:2])) and row["name"]==case["name"] and
         0<row["graph_vm_steps"]<=3_000_000 and row["output_bytes"]==len(raw) and
         row["graph_output_sha256"]==sha(raw),"graph target indexes")
    need(row["admitted"] is (case["status"]==0),"wrong admission")
    if row["admitted"]:
        inv=row["inventory"]
        need(inv["functions"]==inv["blocks"]==inv["terminators"]==2 and inv["nodes"]==6+inv["operations"]
             and inv["call_sites"]==calls,"graph origins")
    else:
        need(row["reason"]=="HIAProgramRejected" and "linked_core_sha256" not in row,"actual refusal")


def reconcile(args):
    g=load(HERE/"graph_check.py",GRAPH_CHECK)
    s=g.driver()
    f=load(args.frame_dir.resolve()/"reconcile_frames.py",FRAME_CHECK)
    engine,fp,pp,local,cases,parent,_,old=s.bind(args)
    inherited=old.capture()
    previous={x["name"]:x for x in json.loads(pp["controlled.json"])["records"] if not x["core_status"]}
    graph=json.loads((HERE/"graph.json").read_bytes())
    need(canon(graph)==(HERE/"graph.json").read_bytes() and graph["schema"]=="hia.two-source-graph-audit.v1","graph encoding")
    rows=cases.samples(local)
    need(graph["graph_core_sha256"]==g.GRAPH_CORE and graph["graph_source_sha256"]==g.GRAPH_SRC and
         graph["native"]==g.GRAPH_NATIVE and graph["runner_sha256"]==parent.RUNNER and
         graph["checkout"]==parent.CHECKOUT and graph["host_parser_and_core_materialization"] is True and
         not any(graph[k] for k in ("inside_main_controller","generated_target_invoked","release_qualified")),
         "graph identity")
    required=[r for r in rows if r["status"] in (0,3,4,7)]
    for outcome,case in zip(graph["records"],required,strict=True):
        check_graph(outcome,case)
    byname={v["name"]:v for v in graph["records"]}
    need(len(byname)==11 and len({r["linked_core_sha256"] for r in byname.values() if r["admitted"]})==6,
         "distinct complete programs")
    for key in ("comments","alias"):
        need(byname[key]["linked_core_sha256"]==byname["launch"]["linked_core_sha256"],"semantic baseline")
    for key in ("wrong_call_arity","invalid_provider","signature_mismatch"):
        need(all(byname[key][k]==byname["launch"][k] for k in
                ("graph_input_sha256","graph_output_sha256","graph_stdout_sha256")),"graph-only comparison")
    vm=f.json_report(HERE/"vm.json")
    nt=f.json_report(HERE/"controlled.json")
    status={str(k):n for k,n in Counter(c["status"] for c in rows).items()}
    need(status=={"0":8,"3":1,"4":1,"7":1,"11":1,"12":2,"20":3,"21":4,"22":2,"23":2},"corpus")
    for report,controlled in ((vm,False),(nt,True)):
        need(report["schema"]=="hia.two-source-controller.v1" and report["entry"]==s.ENTRY and
             report["driver_sha256"]==g.DRIVER and report["inputs_sha256"]==s.PINS and
             report["checkout"]==parent.CHECKOUT and report["core_sha256"]==s.CORE and
             report["composed_source_sha256"]==s.COMPOSED and report["frame_core_sha256"]==engine.CORE and
             report["frontend_source_sha256"]==s.FRONT_SOURCE and report["frontend_core_sha256"]==s.FRONT_CORE
             and report["functions"]==dict(total=134,unchanged_frame=108,renamed_frontend=21,controller=5)
             and report["controlled"] is controlled and report["status_counts"]==status and
             all(report[k] is False for k in ("generated_target_invoked","whole_loop_proved","release_qualified",
                 "runtime_authority","default_enabled")),"controller identity")
    need(vm["budgets"]==dict(heap=parent.HEAP,steps=parent.STEPS) and nt["budgets"]==
         dict(timeout_ms=5000,memory_bytes=256<<20,runner_sha256=parent.RUNNER,**s.NATIVE),"budgets")
    peak=steps=0
    chain=hashlib.sha256()
    successes=[]
    for row,v,n in zip(rows,vm["records"],nt["records"],strict=True):
        code=row["status"]
        a,b,out,proof=row["args"]
        extra=details={}
        if code==0:
            reference=cases.unframed_reference(row,inherited,fp["declarations.txt"])
            need(a.split(b"\n",1)[0]+b"\n"==b"#module "+reference[2],"declaration binding")
            packets=bytes.fromhex(n["frames_hex"])
            details=f.verify_frames(packets,reference)
            details.update(expanded_sha256=list(map(sha,reference[:2])),decl_sha256=sha(reference[2]))
            oracle=previous[row["base"]]
            packet,image=map(bytes.fromhex,(oracle["packet_hex"],oracle["image_hex"]))
            raw=pack("<2Q",len(packet),len(image))+packet+image
            out=raw+out[len(raw):]
            proof=packets+proof[len(packets):]
            need(sha(out)==oracle["output_sha256"] and len(image)==4096 and
                 packet.startswith(b"HIALNK01") and image.startswith(b"\x7fELF"),"old evidence")
            details.update(link_packet_bytes=len(packet),image_bytes=len(image))
            del details["app_frame_sha256"],details["lib_frame_sha256"]
            extra={"frames_hex":packets.hex()}
            successes.append(row["name"])
        item=dict(name=row["name"],status=code,input_bytes=list(map(len,row["args"])),
                  input_sha256=list(map(sha,row["args"])),output_sha256=[sha(out),sha(proof)],**details)
        msg=dict(schema="hepta.hia.byte-observation.v1",complete=True,artifact_sha256=s.NATIVE["artifact_sha256"],
                 core_sha256=s.CORE,runner_sha256=parent.RUNNER,function=s.ENTRY,abi_status=0,core_status=code,
                 arguments=[b64encode(x).decode() for x in (a,b,out,proof)])
        raw=(json.dumps(msg,sort_keys=True,separators=(",",":"))+"\n").encode()
        child=dict(status="returned",execution_started=True,returncode=0,termination_confirmed=True,
                   leader_termination_confirmed=True,runner_sha256=parent.RUNNER,runner_source_unchanged=True,
                   core_sha256=s.CORE,artifact_sha256=s.NATIVE["artifact_sha256"],abi_status=0,core_status=code,
                   stdout_sha256=sha(raw),stderr_sha256=sha(b""))
        need(canon(n)==canon(dict(**item,child=child,**extra)),"child reconstruction")
        chain.update(bytes.fromhex(sha(raw)))
        r=v["resources"]
        need(canon(v)==canon(dict(**item,steps=v["steps"],resources=r)) and 0<v["steps"]<=parent.STEPS
             and 0<=r["peak_bytes"]<=parent.HEAP and r["allocations"]==r["frees"]==r["owners_created"]==r["owners_dropped"]
             and r["loans_started"]==r["loans_ended"] and not any(r[k] for k in
             ("live_bytes","live_owners","live_local_loans","live_chains","live_chain_nodes")),"VM ownership")
        peak=max(peak,r["peak_bytes"])
        steps=max(steps,v["steps"])
    return dict(schema="hia.two-source-reconciliation.v1",observations=len(rows),successes=successes,
                refusal_outputs_unchanged=len(rows)-len(successes),statuses=status,
                expanded_sources_verified=2*len(successes),exact_prior_link_outputs=len(successes),
                distinct_prior_links=len(previous),graph_input_replays=len(required),graph_index_replays=len(required),whole_core_accepted=len(successes),
                same_graph_but_rejected_by_core=3,vm_peak_bytes=peak,vm_peak_steps=steps,
                stdout_digests_reconstructed=len(rows),chain_sha256=chain.hexdigest(),controller_sha256=s.CORE,
                files={x:sha((HERE/x).read_bytes()) for x in ("vm.json","controlled.json","graph.json")},
                raw_target_loaded=False,receipts_authenticated=False)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pair-dir",type=Path,default=HERE.parent/"native-link-pair")
    p.add_argument("--frame-dir",type=Path,default=HERE.parent/"native-module-frame")
    sys.stdout.buffer.write(canon(reconcile(p.parse_args())))
