"""Actual borrowed-pointer ABI/full-backing controls for four fresh preflight roots.

This runs in one separately owned Python child after native image construction.
It is not an interpreter model or an installed/public Core loan qualification.
"""
from __future__ import annotations
import base64,ctypes,hashlib,json,os,struct,sys,time,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
import run_opcode_source as c
START_NS=time.monotonic_ns()
IMAGE_LOADER={"bytes":15185,"sha256":"32934d14925ef84c68d883cd0dcb72c866f7f3f14a2ec0de1c45185f67dd8959"}
CANARY=bytes(range(32))
def encoded(raw):return base64.b64encode(raw).decode("ascii")
def vectors():
    result=[]
    def add(label,groups,layout,expected):
        result.append((label,groups,layout,expected))
    def ordinary(label,wire=b"0",maximum=32,depth=4,output_size=16,state_size=288,expected=0):
        state=bytearray([0x6b])*state_size
        if state_size>=64:struct.pack_into("<QQ",state,48,maximum,depth)
        groups=(wire,bytes([0xa5])*output_size,bytes(state))
        layout=((0,0,len(wire),False),(1,0,output_size,True),(2,0,state_size,True))
        add(label,groups,layout,expected)
    for wire in (b"0",b"null",b"[]",b"{}"):
        # null/containers require at most 32 key bytes, independently of parsing.
        ordinary("valid-"+wire.hex(),wire=wire,output_size=32)
    for size in (0,32,127,128,287,288):
        ordinary("workspace-"+str(size),state_size=size,expected=3 if size<288 else 0)
    for size in (0,1,7,15,16,17,33):
        ordinary("output-"+str(size),output_size=size,expected=3 if size<16 else 0)
    for maximum,depth in ((0,4),(1048577,4),((1<<64)-1,4),(32,129),(32,(1<<64)-1)):
        ordinary("limits-"+str((maximum,depth)),maximum=maximum,depth=depth,expected=3)
    for shift in (0,1,8,15,32):
        shared=bytearray([0xa5])*128;shared[shift]=48
        state=bytearray(288);struct.pack_into("<QQ",state,48,32,4)
        add("source-output-"+str(shift),(bytes(shared),bytes(state)),
            ((0,shift,1,False),(0,0,16,True),(1,0,288,True)),1 if shift<16 else 0)
    for shift in (0,8,16,32,64):
        shared=bytearray([0x6b])*512;struct.pack_into("<QQ",shared,48,32,4)
        add("output-workspace-"+str(shift),(b"0",bytes(shared)),
            ((0,0,1,False),(1,shift,16,True),(1,0,288,True)),0)
    for shift in (0,8,64,128):
        shared=bytearray([0x6b])*512;shared[shift]=48;struct.pack_into("<QQ",shared,48,32,4)
        add("source-workspace-"+str(shift),(bytes(shared),bytes([0xa5])*16),
            ((0,shift,1,False),(1,0,16,True),(0,0,288,True)),1 if shift==0 else 0)
    return result
def actual(image,groups,layout):
    backing=[bytearray(CANARY+raw+CANARY) for raw in groups]
    addresses=[ctypes.addressof((ctypes.c_ubyte*len(raw)).from_buffer(raw)) for raw in backing]
    args=[]
    for group,offset,size,mutable in layout:
        c.need(0<=group<len(groups) and 0<=offset<=len(groups[group])
               and 0<=size<=len(groups[group])-offset,"actual native pointer within complete caller-owned storage")
        args.extend((addresses[group]+len(CANARY)+offset,size))
    result=int(image._entry(*args))
    return result,tuple(bytes(raw) for raw in backing)
def main():
    c.need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"Python-I-B")
    raw=sys.stdin.buffer.read(1<<20);request=json.loads(raw)
    c.DEADLINE=int(request["deadline_monotonic_ns"])/1e9
    c.need(0<int(request["deadline_monotonic_ns"])-START_NS<=20_000_000_000,"same original20/native180 deadline")
    source=Path(request["source"]).absolute();held={};mapped=[]
    report={"schema":"hepta.preflight-zero-table.native-borrowed-ABI.v1","passed":False,
            "public_Core_loan_qualification":False,"whole_cold_qualified":False,"calls":[]}
    def take(path,wanted):
        body,version=c.held(path)
        c.need(c.pin(body)==wanted,"actual native ABI input "+str(path));held[str(path)]=(body,version)
        return body
    try:
        take(Path(__file__).absolute(),request["self_pin"])
        take(Path(c.__file__).absolute(),{"bytes":12517,"sha256":"c2d66eac2308d68a80bf42d769047e39d581363231a67016bd69288f567d2fd4"})
        take(source/"hepta/hia_json_preflight_native.py",IMAGE_LOADER)
        sys.path.insert(0,str(source))
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        c.need(Path(sys.modules[NativeHiaJsonImage.__module__].__file__).absolute()
               ==source/"hepta/hia_json_preflight_native.py","actual original native loader")
        library=ctypes.CDLL(None,use_errno=True);library.prctl.argtypes=[ctypes.c_int,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_ulong];library.prctl.restype=ctypes.c_int
        c.need(library.prctl(4,0,0,0,0)==0 and library.prctl(3,0,0,0,0)==0,"owned diagnostic child nondumpable")
        c.need(set(request["images"])=={"core-baseline","core-candidate","canonical-baseline","canonical-candidate"},
               "exact four actual preflight root images")
        images={}
        for name,row in request["images"].items():
            body=take(Path(row["path"]).absolute(),row["pin"])
            image=NativeHiaJsonImage(body,row["pin"]["sha256"]);images[name]=image;mapped.append(image)
        fixtures=vectors()
        c.need(len(fixtures)==36 and len({v[0] for v in fixtures})==36,"exact36 complete native ABI vectors")
        for module in ("core","canonical"):
            for label,groups,layout,expected in fixtures:
                c.check()
                old=actual(images[module+"-baseline"],groups,layout)
                new=actual(images[module+"-candidate"],groups,layout)
                report["calls"].append({"module":module,"case":label,"layout":[list(x) for x in layout],
                    "initial_groups_base64":[encoded(x) for x in groups],"expected_status":expected,
                    "baseline":{"status":old[0],"all_backing_with_canaries_base64":[encoded(x) for x in old[1]]},
                    "candidate":{"status":new[0],"all_backing_with_canaries_base64":[encoded(x) for x in new[1]]},
                    "baseline_canaries_intact":all(v[:32]==CANARY and v[-32:]==CANARY for v in old[1]),
                    "candidate_canaries_intact":all(v[:32]==CANARY and v[-32:]==CANARY for v in new[1]),
                    "whole_backing_bytes_equal":old[1]==new[1]})
                # Retain this complete actual pair before either refusal.
                c.need(report["calls"][-1]["baseline_canaries_intact"] and
                       report["calls"][-1]["candidate_canaries_intact"],"native caller storage canaries")
                c.need(old==new and old[0]==expected,"actual whole native status/backing equality "+module+"/"+label)
        for path,value in held.items():c.need(c.held(Path(path))==value,"native ABI image/source before-after")
        report.update(passed=True,status="EXACT_PREFLIGHT_NATIVE_ABI_COMPONENT_PASS",
            fixture_cases=36,modules=2,actual_native_function_calls=144,
            image_pins={k:v["pin"] for k,v in request["images"].items()},
            source_loader=IMAGE_LOADER,elapsed_seconds=(time.monotonic_ns()-START_NS)/1e9)
        c.check();print(json.dumps(report,sort_keys=True),flush=True);c.check()
    except BaseException as error:
        report.update(passed=False,error_type=type(error).__name__,error=str(error),traceback=traceback.format_exc())
        print(json.dumps(report,sort_keys=True),flush=True);raise
    finally:
        for image in mapped:image._mapping.close()
if __name__=="__main__":main()
