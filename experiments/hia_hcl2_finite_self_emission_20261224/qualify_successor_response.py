"""Actual full response targets emitted and linked by the native successor."""
from pathlib import Path
from contextlib import ExitStack
import argparse,ctypes,hashlib,json,sys,time
from self_emit import sha,require,read,native_target,payload_descriptor
DOMAIN=b"hepta.hia.experimental.ndu-one-owner-provider-binding.v1\0"
SELECTIONS={
 "final_response_owner_128k":"1cf5786d2dae0e3934d28970ff25d2c87193750a7046db92ccb58424c461a782",
 "final_response_owner_1m":"f572476b8e287e2327debea63ffc90ba7cd59a9c0377831b86b8498c0a146d9c"}
CORE="665c77e6f826bf527bac1f948f927e4b9662dc08ba24cd63acc7433bc1c38c1b"
SOURCE="fc446bd0c10bd7fdb261c35d534affe13007070a6ab788a4453927e18267e38a"
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
def expect_response(response,binding):
    identity={"authority":"DENY_ALL","profile":"hia-direct-q32-owned-advisory-v1","provider_binding_digest":sha(DOMAIN+binding),"safety_certificate":False,"schema":"hepta.hia.experimental.ndu-native-identity.v1"}
    return canonical({**response,"schema":"hepta.hia.experimental.ndu-response.v1","identity":identity})
def invoke(fn,wire,initial,binding,decode,budget):
    guard=b"\x9e"*32;inputs=(wire,initial,binding);buf=[ctypes.create_string_buffer(guard+x+guard,len(x)+64) for x in inputs]
    words=[v for b,x in zip(buf,inputs) for v in (ctypes.addressof(b)+32,len(x))]+[decode,0,budget,0]
    slots=(ctypes.c_uint64*10)(*words);ret=(ctypes.c_uint64*2)(0xdeadbeef,0xabcdef)
    status=fn(slots,ret);require(status==0 and ret[0]<=0xffffffff and ret[1]==0xabcdef and list(slots)==words,"actual internal target typed slot ABI")
    require(buf[0].raw==guard+wire+guard and buf[2].raw==guard+binding+guard and buf[1].raw[:32]==guard and buf[1].raw[-32:]==guard,"actual input/provider/output canaries")
    return int(ret[0]),buf[1].raw[32:-32]
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("actual","source-dir","cases","original","output"):ap.add_argument("--"+name,type=Path,required=True)
    a=ap.parse_args();out=a.output.resolve();out.mkdir(exist_ok=False,parents=True);start=time.monotonic_ns()
    der=json.loads(read(a.source_dir/"linker-derivation.json","cb481a11afae9e7042f2122b229b0a1f84b792ef2c91aa49f446ad8dde90d69f"))
    actual=json.loads((a.actual/"report.json").read_bytes());require(actual["all_successor_object_bytes_exact"] and actual["all_successor_linked_payload_bytes_exact"] and actual["all_successor_scratch_bytes_exact"],"exact native self-emission replay antecedent")
    rows=json.loads(read(a.cases,"236476254b0113e6450669e87dc4a34503485db471429cd8d5783b9eeecc3050"))
    original=json.loads(read(a.original,"e5b3e1f877d6481f9f20358cf20a1f9875eec2c203fe38d28ea71e7a85e0f513"))
    require(original["binary_sha256"]=="c497498d2e3743d0074a5cf0b3c31fe9b4e2823d87e88bbdf6c5061827925cf6","exact prior genuine corrected Rust oracle")
    selected={}
    for name,expected in SELECTIONS.items():
        raw=read(a.source_dir/(name+"-selection.json"),expected);m=json.loads(raw);require(canonical(m)==raw and m["core_sha256"]==CORE and m["source_sha256"]==SOURCE and m["authority"]=="DENY_ALL","exact selected original full HCL2 manifest")
        require(sha(canonical(m["objects"]))==m["ordered_object_set_sha256"] and m["packet_manifest_sha256"]==actual["exact_response_packet_manifest_sha256"],"exact ordered packet/object set selection")
        for item in m["objects"]:
            b=read(a.actual/(item["module"]+".P1.o"),item["sha256"]);require(len(b)==item["bytes"],"actual native successor module bytes exact")
        payload=read(a.actual/(name+".L1.payload"),m["linked_payload_sha256"])
        desc=payload_descriptor(payload,der,(6,7,6,1,1),3,15);image=payload[:desc["image_bytes"]]
        require(sha(image)==m["linked_image_sha256"],"exact native successor linked image identity")
        binding=bytes.fromhex(CORE)+bytes.fromhex(m["ordered_object_set_sha256"])+bytes.fromhex(m["linked_image_sha256"])
        selected[name]=(payload,desc,binding)
    obs=[];good=refused=outside=host_refused=native=0;sample=None
    with ExitStack() as stack:
        calls={name:(stack.enter_context(native_target(payload,desc)),binding) for name,(payload,desc,binding) in selected.items()}
        for c,z in zip(rows,original["rows"],strict=True):
            require(c["id"]==z["id"],"exact genuine original case order")
            wire=bytes.fromhex(c["wire_hex"]);profile=c["profile"];name="final_response_owner_128k" if profile=="owned_wire_128k" else "final_response_owner_1m";decode=720960 if profile=="owned_wire_128k" else 38797432
            fn,binding=calls[name];initial=b"\xa5"*440960;stage=c["expected"]
            if stage=="over-foreign-cap":
                require(len(wire)>1<<20 and z["status"]=="refused","explicit private host cap guard")
                host_refused+=1;obs.append({"id":c["id"],"actual_native_target_called":False,"private_host_refusal_only":True,"original_error":z["error"]});continue
            if stage=="outside-profile":
                require(z["status"]=="returned","bounded-only outside profile");want=4294966982;exp=initial;outside+=1
            elif z["status"]=="returned":
                require(stage=="accepted","unexpected original acceptance");r=z["response"];payload=expect_response(r,binding);want=len(payload);exp=payload+initial[want:];good+=1
            else:
                require(z["status"]=="refused","genuine original refusal")
                if c["id"].startswith("measured_usage_"):
                    require(not c["id"].startswith("measured_usage_bounded_model_"),"bounded model refusal")
                    want=4294967011 if "abstain must be" in z["error"] else 4294967010
                else:
                    require(stage!="accepted" and c["error"].lower() in z["error"].lower(),(c["id"],stage,z["error"]))
                    want=c.get("code")
                    if stage=="decoder" and want is None:want=0xffffffff
                    if stage=="numeric":want=4294966940+want
                    require(want is not None,"exact expected native refusal")
                exp=initial;refused+=1
            code,actual_bytes=invoke(fn,wire,initial,binding,decode,600000);native+=1
            require(code==want and actual_bytes==exp,(c["id"],code,want,sha(actual_bytes),sha(exp)))
            row={"id":c["id"],"actual_native_target_called":True,"original_status":z["status"],"actual_status":code,"exact":True}
            if z["status"]=="returned" and stage=="accepted":
                row.update(output_bytes=want,output_sha256=sha(actual_bytes[:want]),actual_original_evaluation_v2=z["response"]["evaluation_digest"],distinct_provider_binding=sha(DOMAIN+binding),disposition=z["response"]["disposition"],advisory_candidate_id=z["response"]["advisory_candidate_id"],pareto_candidate_ids=z["response"]["pareto_candidate_ids"])
                if c["id"]=="positive-tie":sample=(fn,wire,binding,decode,actual_bytes[:want])
                if c["id"].startswith("measured_usage_bounded_model_"):(out/(c["id"]+"-native.json")).write_bytes(actual_bytes[:want])
            else:row.update(no_write=True,original_error=z.get("error"))
            obs.append(row)
        require(sample is not None,"actual tie response")
        fn,wire,binding,decode,payload=sample
        for name,size,bud,b,want in (("short-output",len(payload)-1,600000,binding,4294966972),("wrong-budget",len(payload),599999,binding,4294966894),("short-binding",len(payload),600000,binding[:-1],4294966893),("zero-binding",len(payload),600000,bytes(96),4294966893)):
            init=b"\xa5"*size;code,actual_bytes=invoke(fn,wire,init,b,decode,bud);native+=1;require(code==want and actual_bytes==init,"actual successor refusal no write")
            obs.append({"id":name,"actual_native_target_called":True,"actual_status":code,"no_write":True})
    report={"schema":"hepta.hia.experimental.hcl2-native-successor-response-target.v1","authority":"DENY_ALL","selected_manifest_sha256":SELECTIONS,
            "genuine_original_semantic_response_exact":good,"genuine_original_refused_exact":refused,"bounded_only":outside,"private_host_refusal_only":host_refused,"actual_native_target_calls":native,
            "observations":obs,"wall_ns":time.monotonic_ns()-start,"scope":"actual target bytes emitted by native successor P1 and relinked by native successor L1, exact published #1456 source/object/link selection bytes and genuine actual original raw semantic oracle; private host foreign cap, no cold/production authority"}
    (out/"report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n");print(json.dumps({k:v for k,v in report.items() if k!="observations"},sort_keys=True))
if __name__=="__main__":main()
