"""Actual native controls for the complete private canonical frontend profile."""
from __future__ import annotations
import argparse,hashlib,json,os,resource,signal,struct,time,traceback
from pathlib import Path
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_program import verify_program
from tools import hia_front_bulk_strings as profile
from tools.build_hia_front_bulk_strings_native import harness,PARENT_IMAGE,save,ROOT
from tools.hia_native_seed_test_support import PINS
from tools.observe_hia_current_front_inline_work import Captures,pin
from tools.qualify_hia_front_inline_reads_native import memory_call,mapping,RETURN_CANARY
from tools.test_hia_front_bulk_strings import corpus,run as core_run
WORK,CLEANUP=240,3

def admit(construction,captures):
    captures.tree(construction)
    plan_raw=captures.read(construction/"FROZEN-PLAN.json")
    plan=json.loads(plan_raw);built=json.loads(captures.read(construction/"CONSTRUCTION.json"))
    assert built["passed"] is True and built["native_calls"]==built["native_entries"]==59
    assert built["echild"] is True and built["complete_source_and_products_rechecked"] is True
    assert built["plan"]==pin(plan_raw) and built["work_seconds"]==240 and built["cleanup_seconds"]==3
    assert plan["four_fixed_seed_roots"]==PINS and plan["expected_parent_image"]==PARENT_IMAGE
    assert plan["parent_head"]=="c5cf3cb5d372c5f28c0d1b64e6681a5d923d33a1"
    assert plan["call_seconds"]==20 and plan["whole_cold_qualified"] is False
    for name,wanted in plan["complete_source_files"].items():
        assert pin(captures.read(ROOT/name))==wanted,name
    for name,wanted in built["products"].items():
        assert pin(captures.read(construction/"products"/name))==wanted,name
    calls=json.loads(captures.read(construction/"construction/construction.json"))["calls"]
    assert len(calls)==59;pids=set()
    for index,row in enumerate(calls):
        assert row["call"]==index and row["returncode"]==0 and row["child_reaped"] is True
        assert row["sealed_image"] is True and row["call_work_seconds"]==20 and row["cleanup_seconds"]==3
        assert row["child_cpu_seconds"]==10 and row["child_address_space_bytes"]==256<<20 and row["child_stack_bytes"]==8<<20
        assert row["pid"] not in pids;pids.add(row["pid"])
        tool=Path(row["tool"]);assert tool.is_relative_to(construction)
        assert pin(captures.read(tool))==row["tool_image"]
        for suffix,key in (("input","input"),("stdout","stdout"),("stderr","stderr")):
            raw=captures.read(construction/"construction"/(row["prefix"]+"."+suffix))
            assert pin(raw)==row[key]
            if suffix=="stderr":assert raw==b""
    for name,digest in PINS.items():
        assert hashlib.sha256(captures.read(construction/"construction"/name)).hexdigest()==digest
    assert pin(captures.read(construction/"products/parent-assembly.elf"))==PARENT_IMAGE
    parent=profile.parent_document(ROOT);current=profile.compose(ROOT)
    assert pin(profile.render_assembly(current).encode())==plan["current_source"]
    assert profile.restore(current,ROOT)==parent
    for variant,doc in (("parent",parent),("current",current)):
        for role in ("byte","string"):
            name="harness-"+variant+"-"+role+".hepta"
            assert captures.read(construction/"products"/name)==harness(doc,role)
    captures.recheck()
    return built,plan,parent,current

def cases():
    rows=[]
    for extent in (0,55,56,63,64,65,80):
        for cap in (0,1,7,8,9,16):
            for cursor in (0,1,7,8,15,(1<<64)-1):
                arena=bytearray(b"_"*extent)
                if extent>=64:struct.pack_into("<Q",arena,56,cursor)
                rows.append(("byte",b"Z"*cap,bytes(arena),(233,)))
    rows += [("string",output,arena,args) for output,arena,args in corpus()]
    assert len(rows)==577
    return rows

def qualify(construction,output):
    construction=Path(construction).resolve(strict=True);output=Path(output).absolute()
    output.mkdir(mode=0o700,exist_ok=False)
    captures=Captures();began=time.monotonic_ns();records=allocations=None
    report={"schema":"hepta.hia.front-bulk-strings.native-controls.v1","passed":False,
            "native_calls":0,"cases":0,"whole_cold_qualified":False,"work_seconds":WORK,
            "cleanup_seconds":CLEANUP,"entry_scope":"distinct native o/w ranges of retained assembly adapter",
            "source_arena_cursor_overlap_included":True,"counts":{"returned":0,"bounds":0}}
    primary=None
    def deadline(signum,frame):raise TimeoutError("fixed native-control component budget/termination")
    previous_alarm=signal.signal(signal.SIGALRM,deadline);previous_term=signal.signal(signal.SIGTERM,deadline)
    signal.setitimer(signal.ITIMER_REAL,WORK)
    try:
        report["observer"]=pin(captures.read(Path(__file__)))
        built,plan,parent,current=admit(construction,captures)
        report["producer"]=pin(captures.read(construction/"CONSTRUCTION.json"))
        checked=verify_program(parent);images={};raws={}
        for variant in ("parent","current"):
            for role in ("byte","string"):
                name="harness-"+variant+"-"+role
                raw=captures.read(construction/"products"/(name+".flat"))
                raws[name]=raw;images[name]=NativeHiaJsonImage(raw,hashlib.sha256(raw).hexdigest())
        report["mapping_before"]={n:mapping(images[n],b) for n,b in raws.items()}
        rows=cases();seen_children=set()
        records=(output/"observations.jsonl").open("x",buffering=1)
        allocations=(output/"allocations.bin").open("xb")
        for index,(role,original_output,original_arena,args) in enumerate(rows):
            before=bytearray(b"\x93"*512)
            before[16:32]=struct.pack("<2Q",*(args if role=="string" else (args[0],0)))
            before[64:64+len(original_output)]=original_output
            before[256:256+len(original_arena)]=original_arena
            struct.pack_into("<Q",before,504,RETURN_CANARY)
            views=(16,64,256,16,len(original_output),len(original_arena))
            row={"before":bytes(before),"views":views}
            result,trap,expected_o,expected_w=core_run(checked,"f1" if role=="byte" else "f3",
                                                    original_output,original_arena,args)
            wanted=bytearray(before)
            wanted[64:64+len(expected_o)]=expected_o
            wanted[256:256+len(expected_w)]=expected_w
            if trap is None:
                assert result==[0];struct.pack_into("<Q",wanted,504,0)
            else:assert trap=="bounds"
            comparison=[]
            for variant in ("parent","current"):
                name="harness-"+variant+"-"+role
                status,after,pid=memory_call(images[name],raws[name],row)
                assert pid not in seen_children;seen_children.add(pid)
                assert after==bytes(wanted),(index,variant,role,"full allocation differs")
                if trap is None:assert status==0,(index,status)
                else:assert os.WIFSIGNALED(status) and os.WTERMSIG(status)==signal.SIGILL
                at=allocations.tell()
                record_raw=struct.pack("<10Q",index,0 if variant=="parent" else 1,*views,status,0)+bytes(before)+after
                allocations.write(record_raw)
                record={"case":index,"variant":variant,"role":role,"arguments":list(args),"views":list(views),
                        "pid":pid,"wait_status":status,"child_reaped":True,"whole_allocation":pin(after),
                        "expected_whole_allocation":pin(bytes(wanted)),"raw_offset":at,"raw_bytes":len(record_raw),
                        "trap":trap,"original_child_cpu_seconds":10,"original_child_alarm_seconds":5,
                        "original_address_space_bytes":256<<20,"original_stack_bytes":8<<20,"cleanup_seconds":3}
                records.write(json.dumps(record,sort_keys=True,separators=(",",":"))+"\n")
                comparison.append((status,after));report["native_calls"]+=1
            assert comparison[0]==comparison[1]
            report["cases"]+=1;report["counts"]["bounds" if trap else "returned"]+=1
            if (index+1)%100==0:
                save(output/"QUALIFICATION.json",report);print("FRONT_BULK_NATIVE_CASES",index+1,flush=True)
        assert report["native_calls"]==1154 and len(seen_children)==1154 and report["cases"]==577
        report["mapping_after"]={n:mapping(images[n],b) for n,b in raws.items()}
        assert report["mapping_before"]==report["mapping_after"]
        captures.recheck()
        try:os.waitpid(-1,os.WNOHANG)
        except ChildProcessError:report["echild"]=True
        else:raise AssertionError("unreaped native boundary child")
        report["passed"]=True
        return report
    except BaseException:
        primary=traceback.format_exc();report["error"]=primary;raise
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        try:
            captures.recheck();report["complete_actual_producer_and_source_rechecked"]=True
        except BaseException:
            report["passed"]=False;report["recheck_error"]=traceback.format_exc()
            if primary is None:raise
        finally:
            for stream in (records,allocations):
                if stream is not None:stream.close()
            for name in ("observations.jsonl","allocations.bin"):
                path=output/name
                if path.exists():report[name]=pin(path.read_bytes())
            report["elapsed_ns"]=time.monotonic_ns()-began
            save(output/"QUALIFICATION.json",report);captures.close()
            signal.signal(signal.SIGALRM,previous_alarm);signal.signal(signal.SIGTERM,previous_term)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--construction",type=Path,required=True);parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_AS,(1<<30,1<<30))
    result=qualify(args.construction,args.output);print(json.dumps(result,sort_keys=True),flush=True)

