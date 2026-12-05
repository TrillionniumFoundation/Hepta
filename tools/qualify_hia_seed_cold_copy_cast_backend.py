"""Complete unchanged 691/compiler and 27043/SHA gates plus live cast controls."""
from pathlib import Path
from hashlib import sha256
import argparse,collections,json,os,random,struct,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[1]
def pin(raw):return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args();out=args.output.resolve()
    if out.is_relative_to(ROOT):raise ValueError("qualification output must be outside source")
    out.mkdir(mode=0o700);sys.dont_write_bytecode=True;sys.path.insert(0,str(ROOT))
    qualifier=ROOT/"tools/qualify_hia_seed_cold_direct_backend.py";raw=qualifier.read_bytes()
    if pin(raw)!={"bytes":6346,"sha256":"693d6924a3f3ee77e03b89085c6c5cdb5be00725da4b259501cd975c37fba197"}:
        raise ValueError("complete original qualifier differs")
    argv=[sys.executable,"-I","-B",str(qualifier),"--bootstrap",str(args.bootstrap),
          "--output",str(out/"complete-original")]
    started=time.monotonic_ns()
    with (out/"original.stdout").open("xb")as stdout,(out/"original.stderr").open("xb")as stderr:
        child=subprocess.run(argv,cwd=ROOT,stdout=stdout,stderr=stderr)
    if child.returncode or qualifier.read_bytes()!=raw:raise ValueError("complete original native qualification failed")
    original_report=json.loads((out/"complete-original/qualification.json").read_bytes())
    sha_report=json.loads((out/"complete-original/complete-original-sha/qualification.json").read_bytes())
    if not(original_report["passed"]and original_report["cases"]==691
        and original_report["original_rejection_controls"]==13
        and original_report["original_trap_controls"]==5
        and original_report["additional_select_type_refusals"]==120
        and sha_report["passed"]and sum(sha_report["groups"].values())==27043):
        raise ValueError("complete original native domain differs")
    from tools.qualify_hia_seed_cold_backend import Wire,call,MASK
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    modules={};images={}
    for label in ("parent","B1","B2"):
        data=(out/"complete-original"/(label+".flat")).read_bytes()
        images[label]=pin(data);modules[label]=NativeHiaJsonImage(data,sha256(data).hexdigest())
    groups=collections.Counter();records=[];count=0;last_packet=None
    def compile_flat(native,packet):
        result=call(native,packet,b"\xa5"*(1<<20),b"\x6d"*(1<<20))
        if not(0<result[0]<=1<<20 and result[1]==packet
            and result[2][result[0]:]==b"\xa5"*((1<<20)-result[0])):
            raise AssertionError("actual cast packet compilation or complete guards differ")
        return result[2][:result[0]]
    for width in (1,8,16,32,64):
      for destination in (6,7,10):
       for pressure in (0,8,16,24):
        for mode in ("same-block","edge","branch","call"):
         for seed in range(4):
            rng=random.Random(0xCA571000+width*1009+destination*37+pressure*11+seed)
            a,b,c=[rng.getrandbits(64)for _ in range(3)]
            packet=Wire(64);packet.label("entry",function=True)
            for slot,value in ((3,a),(4,b),(5,c)):packet.constant(slot,value)
            packet.op(14,6,3,4,0,64,0,9)
            packet.op(1,7,3,5,0,64,0,9)
            packet.op(14,10,4,5,0,64,0,9)
            values={6:a^b,7:(a+c)&MASK,10:b^c}
            for index in range(pressure):
                slot=12+index;value=rng.getrandbits(64)
                packet.constant(slot,value);packet.op(14,slot,slot,6,0,64,0,9)
                values[slot]=value^(a^b)
            packet.op(25,destination,6,0,0,width,0,{1:0,8:6,16:7,32:8,64:9}[width])
            values[destination]=(a^b)&((1<<width)-1)
            if mode=="edge":packet.jump("after",[]);packet.label("after")
            elif mode=="branch":
                packet.constant(50,seed&1);packet.branch(50,"left","right",[],[])
                packet.label("left");packet.jump("after",[])
                packet.label("right");packet.jump("after",[]);packet.label("after")
            elif mode=="call":
                packet.call(1,list(range(40)),61);packet.returned(61);packet.label("callee",function=True)
            slots=sorted(values);packet.snapshot(slots,60)
            packet.constant(61,0xC0FFEE);packet.returned(61)
            packet=packet.pack();last_packet=packet
            expected=struct.pack("<"+"Q"*len(slots),*(values[slot]for slot in slots))
            flats={name:compile_flat(image,packet)for name,image in modules.items()}
            if flats["B1"]!=flats["B2"]:raise AssertionError("B1 and B2 cast emission differ")
            wanted=(0xC0FFEE,b"input-preserved",expected+b"\xa5"*(520-len(expected)),
                    b"workspace-preserved"*32)
            for name,flat in flats.items():
                exe=NativeHiaJsonImage(flat,sha256(flat).hexdigest())
                try:
                    actual=call(exe,wanted[1],b"\xa5"*520,wanted[3])
                    if actual!=wanted:raise AssertionError((width,destination,pressure,mode,seed,name,actual[0]))
                finally:exe._mapping.close()
            row={"width":width,"destination":destination,"pressure":pressure,"mode":mode,"seed":seed,
                 "input":pin(packet),"expected":pin(expected),"whole_buffers_equal":True}
            records.append(row);groups[str(width)+"/"+mode]+=1;count+=1
    if count!=960:raise AssertionError(("complete cast matrix differs",count))
    # Invalid cast widths are rejected before generation, including full unchanged buffers.
    start=struct.unpack_from("<Q",last_packet,64)[0]
    at=next(p for p in range(start,len(last_packet)-63,64)if struct.unpack_from("<Q",last_packet,p)[0]==25)
    refused=[]
    for width in (0,2,7,33,65):
        packet=bytearray(last_packet);struct.pack_into("<Q",packet,at+40,width);packet=bytes(packet)
        values=[call(native,packet,b"\xa5"*(1<<20),b"\x6d"*(1<<20))for native in modules.values()]
        if not(values[0]==values[1]==values[2]and values[0][0]in(4294967293,4294967295)
            and values[0][2]==b"\xa5"*(1<<20)):raise AssertionError(("invalid cast width",width))
        refused.append({"width":width,"input":pin(packet),"whole_buffers_equal":True})
    raw_records=("\n".join(json.dumps(row,sort_keys=True)for row in records)+"\n").encode()
    (out/"cast-observations.jsonl").write_bytes(raw_records)
    report={"schema":"hepta.hia.cold-copy-cast-complete-native.v1","passed":True,
        "complete_original_argv":argv,"original_numeric_cases":691,"original_sha_controls":27043,
        "original_refusals":13,"original_partial_write_traps":5,"original_select_refusals":120,
        "additional_cast_cases":count,"additional_cast_refusals":refused,"groups":dict(groups),
        "images":images,"complete_cast_observations":pin(raw_records),"elapsed_ns":time.monotonic_ns()-started,
        "source_qualifier_unchanged":qualifier.read_bytes()==raw,
        "whole_cold_qualified":False,"cloud_deadline_qualified":False}
    (out/"qualification.json").write_text(json.dumps(report,indent=2)+"\n")
    print("COPY_CAST_COMPLETE_NATIVE_PASS",json.dumps(report),flush=True)
if __name__=="__main__":main()
