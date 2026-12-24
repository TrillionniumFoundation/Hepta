"""Development-only full HCL2 successor replay from historical B3-produced P0/L0.
The historical local whole cold gate failed. Current matching cold not admitted.
"""
from pathlib import Path
from contextlib import contextmanager,ExitStack
import argparse,ctypes,_ctypes,hashlib,json,os,struct,sys,time
HERE=Path(__file__).resolve().parent
from hepta.hia_agent_runner import _sealed_native_functions
from hepta.hia_native_byte_abi import PROFILE
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tests.test_hia_core_loan_module_object_native import object_rows
from tools.qualify_hia_hcl2_experimental import cold_target
LIMIT=1<<20;LINK_LIMIT=8<<20;LINK_WORK=16<<20;INVALID=0xffffffff;SHORT=0xfffffffe
PRED_P_SHA="55ab7629af9594c68327140bed520d81c7abbd6936ecb51472a22efa346bb0ed"
PRED_L_SHA="ba81e0ff6589da13e06014f75e2e3c357a7c5d5dc402ffb6f8f4d0f4b2064d59"
def sha(x):return hashlib.sha256(x).hexdigest()
def require(x,msg):
    if not x:raise RuntimeError(msg)
def read(path,expected):
    raw=path.read_bytes();require(sha(raw)==expected,("actual selected bytes mismatch",path.name));return raw
@contextmanager
def pred_linker(data):
    fd,seals=_sealed_executable(data)
    try:
        require(os.pread(fd,len(data)+1,0)==data,"predecessor sealed linked bytes")
        dll=ctypes.CDLL("/proc/self/fd/"+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW)
        try:
            fn=getattr(dll,"__hia_native_fn_0");fn.argtypes=[ctypes.c_void_p,ctypes.c_void_p];fn.restype=None
            verify_loaded_symbols(fd,{"__hia_native_fn_0":fn})
            yield fn
        finally:_ctypes.dlclose(dll._handle)
    finally:os.close(fd)
def payload_descriptor(payload,der,params=(6,7,7),result=3,effects=14):
    d=struct.unpack("<32Q",payload[-256:])
    require(d[0]==der["new_callable_descriptor"] and d[1]==2 and d[2]==len(payload)-256 and d[3]==232 and d[5]==13 and d[6]==256 and d[6]<=d[4]<=d[7]-13 and d[7]<=d[2],"actual exact native callable descriptor")
    require(d[8]==len(params) and d[9]==16 and d[10]==result and d[11]==effects and tuple(d[12:12+len(params)])==tuple(params) and not any(d[12+len(params):28]) and d[28]==der["new_elf_flags"],"exact callable typed slot signature")
    require(d[29]<64 and d[30]==256 and d[31]<32768 and struct.unpack_from("<I",payload,48)[0]==der["new_elf_flags"] and payload[232:234]==b"\x0f\x0b","actual native flat image metadata")
    return {"entry":d[4],"image_bytes":d[2],"rx_start":d[6],"rx_end":d[7],"parameters":list(params),"result":result,"effects":effects}
@contextmanager
def native_target(payload,desc):
    image=payload[:desc["image_bytes"]];owner=NativeHiaJsonImage(image,sha(image))
    try:
        require(ctypes.string_at(owner._image_address,len(image))==image,"exact native linked RX bytes")
        fn=ctypes.CFUNCTYPE(ctypes.c_uint64,ctypes.c_void_p,ctypes.c_void_p)(owner._image_address+desc["entry"])
        yield fn
        require(ctypes.string_at(owner._image_address,len(image))==image,"actual native linked RX bytes unchanged")
    finally:owner._mapping.close()
def invoke(fn,raw,cap,work,*,c_abi=False,flat=False):
    guard=b"\x9d"*32;initial=b"\xa5"*cap;args=[raw,initial,bytes(work)]
    buf=[ctypes.create_string_buffer(guard+x+guard,len(x)+64) for x in args]
    words=[v for b,x in zip(buf,args) for v in (ctypes.addressof(b)+32,len(x))]
    if c_abi:
        packed=int(fn(*words));require(packed>>32==0,("predecessor foreign ABI",packed));status=packed&0xffffffff
    else:
        slots=(ctypes.c_uint64*6)(*words);ret=(ctypes.c_uint64*2)(0xdeadbeef,0xabcdef)
        abi=fn(slots,ret)
        require((not flat or abi==0) and list(slots)==words and ret[1]==0xabcdef,"actual internal slot ABI")
        status=int(ret[0]);require(status<=0xffffffff,"full-width native status")
    require(all(b.raw[:32]==guard and b.raw[-32:]==guard for b in buf) and buf[0].raw[32:-32]==raw,"actual input and buffer canaries")
    output=buf[1].raw[32:-32];scratch=buf[2].raw[32:-32]
    row={"status":status,"input_sha256":sha(raw),"input_unchanged":True,"scratch_sha256":sha(scratch),"scratch_cursor":struct.unpack_from("<Q",scratch,0)[0] if len(scratch)>=8 else None,"scratch_word40":struct.unpack_from("<Q",scratch,40)[0] if len(scratch)>=48 else None}
    if status in (INVALID,SHORT):
        require(output==initial,"refused output changed");row["output_unchanged"]=True;return row,None
    require(64<=status<=cap and output[status:]==initial[status:],"exact native output tail")
    row["output_tail_unchanged"]=True;out=output[:status];row["output_sha256"]=sha(out);return row,out
def link_packet(objects,entry,der,magic=None,version=2):
    if type(entry) is str:entry=entry.encode("ascii")
    return struct.pack("<4Q",der["new_callable_magic"] if magic is None else magic,len(objects),len(entry),version)+entry+b"".join(struct.pack("<Q",len(x))+x for x in objects)
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--output",type=Path,required=True);ap.add_argument("--response-packets",type=Path,required=True);ap.add_argument("--prepared",type=Path,required=True)
    ap.add_argument("--source-dir",type=Path,required=True);ap.add_argument("--producer",type=Path,required=True);ap.add_argument("--linker",type=Path,required=True)
    ap.add_argument("--old-link-magic-control",action="store_true");ap.add_argument("--historical-compatibility-report",type=Path,required=True);a=ap.parse_args()
    historical_raw=a.historical_compatibility_report.read_bytes()
    historical=json.loads(historical_raw)
    require(historical["status"]=="ACTUAL_HISTORICAL_BYTE_COMPATIBILITY_PASS" and historical["current_matching_cold_admitted"] is False and historical["local_original_overall_cold_status"]=="FAIL" and historical["local_original_overall_exit"]==-9 and historical["actual_native_compile_receipts"]["producer"]["produced_sha256"]==PRED_P_SHA and historical["actual_native_compile_receipts"]["linker"]["produced_sha256"]==PRED_L_SHA,"exact historical compatibility predecessor receipt")
    out=a.output.resolve();out.mkdir(exist_ok=False,parents=True)
    start=time.monotonic_ns()
    manifest=json.loads(read(a.prepared/"manifest.json","09d937a5d5bb6fd185867dd45ddd18e125a88476b18cfaa775f4790d3c6f217f"));roles={r["role"]:r for r in manifest["roles"]};lab=a.source_dir
    require(sha((lab/"core_loan_module_v9_object_layout_fixed.hepta").read_bytes())==roles["producer"]["original_source_sha256"] and sha((lab/"core_loan_module_v9_linker.hepta").read_bytes())==roles["linker"]["original_source_sha256"],"exact predecessor source still retained")
    der=json.loads(read(lab/"linker-derivation.json","cb481a11afae9e7042f2122b229b0a1f84b792ef2c91aa49f446ad8dde90d69f"));producer=read(a.producer,PRED_P_SHA);linker=read(a.linker,PRED_L_SHA)
    sig={"f0":{"params":["readbuf","mutbuf","mutbuf"],"returns":["u32"],"abi":PROFILE,"max_buffer_bytes":LIMIT}}
    packets={name:read(a.prepared/(name+".hcl2.packet"),r["packet_sha256"]) for name,r in roles.items()}
    rm=json.loads(read(a.response_packets/"manifest.json","8ac78a3868bce0f9bbaeb1a736a239c4c129bfbf9642f4cf4ead616c130d1a78"));require(rm["core_sha256"]=="665c77e6f826bf527bac1f948f927e4b9662dc08ba24cd63acc7433bc1c38c1b","root verified response packet split")
    for row in rm["modules"]:packets[row["module"]]=read(a.response_packets/(row["module"]+".hcl2.packet"),row["packet_sha256"])
    observations=[];pred_objects={};pred_payloads={};succ_objects={};succ_payloads={}
    def record(phase,name,row):
        observations.append({"phase":phase,"case":name,**row})
        (out/"progress.json").write_text(json.dumps(observations,sort_keys=True,indent=2)+"\n")
        print(json.dumps(observations[-1],sort_keys=True),flush=True)
    with cold_target(producer,PRED_P_SHA) as p0,cold_target(linker,PRED_L_SHA) as l0:
        for name,packet in packets.items():
            row,obj=invoke(p0,packet,LIMIT,LIMIT,c_abi=True);record("P0_actual_native_emit",name,row)
            require(obj is not None,("actual predecessor refused exact owner/case packet",name,row))
            require(struct.unpack_from("<I",obj,48)[0]==der["new_elf_flags"],"actual HCL2 object flags")
            if name in roles:
                _,syms,relocs=object_rows(obj)
                require([s["name"].decode() for s in syms if s["section"]==1 and s["info"]==18]==[roles[name]["typed_entry"]] and not [s for s in syms if s["section"]==0 and s["info"]==18],"actual self-owner typed entry/closed object")
            pred_objects[name]=obj;(out/(name+".P0.o")).write_bytes(obj)
        link_cases={name:([pred_objects[name]],roles[name]["typed_entry"],(6,7,7),3,14) for name in roles}
        full=[pred_objects[row["module"]] for row in rm["modules"]]
        for n,entry in rm["public_link_entries"].items():link_cases[n]=(full,entry,(6,7,6,1,1),3,15)
        for name,(objs,entry,params,result,effects) in link_cases.items():
            raw=link_packet(objs,entry,der);row,payload=invoke(l0,raw,LINK_LIMIT,LINK_WORK,c_abi=True);record("L0_actual_native_link",name,row)
            require(payload is not None,("actual predecessor native linker refusal",name,row))
            desc=payload_descriptor(payload,der,params,result,effects);pred_payloads[name]=(payload,desc);(out/(name+".L0.payload")).write_bytes(payload)
        with native_target(*pred_payloads["producer"]) as p1,native_target(*pred_payloads["linker"]) as l1:
            for name,packet in packets.items():
                row,obj=invoke(p1,packet,LIMIT,LIMIT,flat=True);record("P1_self_emitted_actual_native_emit",name,row)
                require(obj==pred_objects[name],("successor producer differs from exact predecessor object",name,row,sha(pred_objects[name])))
                require(row["scratch_sha256"]==next(x["scratch_sha256"] for x in observations if x["phase"]=="P0_actual_native_emit" and x["case"]==name),"actual P0/P1 entire scratch exact")
                succ_objects[name]=obj;(out/(name+".P1.o")).write_bytes(obj)
            for name,(objs,entry,params,result,effects) in link_cases.items():
                chosen=[succ_objects[name]] if name in roles else [succ_objects[r["module"]] for r in rm["modules"]]
                raw=link_packet(chosen,entry,der);row,payload=invoke(l1,raw,LINK_LIMIT,LINK_WORK,flat=True);record("L1_self_emitted_actual_native_link",name,row)
                require(payload==pred_payloads[name][0],("successor linker differs from exact predecessor payload",name,row))
                require(row["scratch_sha256"]==next(x["scratch_sha256"] for x in observations if x["phase"]=="L0_actual_native_link" and x["case"]==name),"actual L0/L1 entire scratch exact")
                desc=payload_descriptor(payload,der,params,result,effects);succ_payloads[name]=(payload,desc);(out/(name+".L1.payload")).write_bytes(payload)
            # Exact prior refusal cases, unchanged output/status under both real generations.
            old=struct.pack("<QQ",int.from_bytes(b"HIACOLN1","little"),1)+packets["producer"][16:]
            wrong_version=packets["producer"][:8]+struct.pack("<Q",3)+packets["producer"][16:]
            from hepta.hia_core_loan_module_object_native import module_packet
            old_source=(lab/"core_loan_module_v9_object_layout_fixed.hepta").read_bytes()
            old_schema=struct.pack("<QQ",int.from_bytes(b"HIACOLN2","little"),2)+module_packet("core_loan_module_object",old_source,(),(("f0","f0"),))[16:]
            for name,raw,cap in (("old-v1-object-packet",old,LIMIT),("wrong-version",wrong_version,LIMIT),("old-v8-source",old_schema,LIMIT),("short-output",packets["producer"],64)):
                r0,b0=invoke(p0,raw,cap,LIMIT,c_abi=True);r1,b1=invoke(p1,raw,cap,LIMIT,flat=True);record("P0_refusal",name,r0);record("P1_refusal",name,r1)
                require(b0 is None and b1 is None and r0["status"]==r1["status"] and r0["status"] in (INVALID,SHORT),"exact refused predecessor/successor producer")
            old_magic=der.get("old_magic") if a.old_link_magic_control else None
            link_good=link_packet([pred_objects["producer"]],roles["producer"]["typed_entry"],der)
            wrong_entry=link_packet([pred_objects["producer"]],roles["linker"]["typed_entry"],der)
            link_bad=[("wrong-native-link-version",link_good[:24]+struct.pack("<Q",1)+link_good[32:],LINK_LIMIT),("wrong-entry",wrong_entry,LINK_LIMIT),("short-native-link-output",link_good,64)]
            if old_magic is not None:link_bad.append(("old-native-link-magic",link_packet([pred_objects["producer"]],roles["producer"]["typed_entry"],der,magic=old_magic,version=1),LINK_LIMIT))
            for name,raw,cap in link_bad:
                r0,b0=invoke(l0,raw,cap,LINK_WORK,c_abi=True);r1,b1=invoke(l1,raw,cap,LINK_WORK,flat=True);record("L0_refusal",name,r0);record("L1_refusal",name,r1)
                require(b0 is None and b1 is None and r0["status"]==r1["status"] and r0["status"] in (INVALID,SHORT),"exact refused predecessor/successor linker")
        # Actual additional generation maps the independently returned exact successor payloads again.
        with native_target(*succ_payloads["producer"]) as p2,native_target(*succ_payloads["linker"]) as l2:
            row,obj=invoke(p2,packets["producer"],LIMIT,LIMIT,flat=True);record("P2_reloaded_actual_native_emit","producer",row);require(obj==pred_objects["producer"],"actual reloaded successor producer object fixed point")
            raw=link_packet([obj],roles["producer"]["typed_entry"],der)
            row,payload=invoke(l2,raw,LINK_LIMIT,LINK_WORK,flat=True);record("L2_reloaded_actual_native_link","producer",row);require(payload==pred_payloads["producer"][0],"actual reloaded successor linker payload fixed point")
    report={"schema":"hepta.hia.experimental.hcl2-historical-b3-full-self-emission.v1","historical_compatibility_report_sha256":sha(historical_raw),"current_matching_cold_admitted":False,"authority":"DENY_ALL","status":"completed","predecessor_producer_linked_sha256":PRED_P_SHA,"predecessor_linker_linked_sha256":PRED_L_SHA,
            "source_version_preflight":manifest,"exact_response_packet_manifest_sha256":sha((a.response_packets/"manifest.json").read_bytes()),"actual_observations":observations,
            "self_emitted_producer_object_sha256":sha(pred_objects["producer"]),"self_emitted_linker_object_sha256":sha(pred_objects["linker"]),
            "self_emitted_producer_payload_sha256":sha(pred_payloads["producer"][0]),"self_emitted_linker_payload_sha256":sha(pred_payloads["linker"][0]),
            "all_successor_object_bytes_exact":True,"all_successor_linked_payload_bytes_exact":True,"all_successor_scratch_bytes_exact":True,"third_reload_fixed_point":True,"wall_ns":time.monotonic_ns()-start,
            "scope":"historical actual B3-compiled P0/L0 finite native HCL2 self-emission and complete four-module response link; current matching cold not admitted; original local cold failed, independently historical binary matched ROG; no installation, production, adoption or all-input proof"}
    (out/"report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n");print(json.dumps({k:v for k,v in report.items() if k not in ("actual_observations","source_version_preflight")},sort_keys=True))
if __name__=="__main__":main()
