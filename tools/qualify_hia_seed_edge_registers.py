"""Independent finite native controls for cached bulk-word edge register lowering."""
import pathlib,sys,os,json,hashlib,struct,random,ctypes,mmap,resource,signal,time,argparse
from itertools import product
from collections import Counter
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from tools import qualify_hia_seed_cold_backend as oracle
from hepta.hia_json_preflight_native import NativeHiaJsonImage
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--bootstrap",type=pathlib.Path,required=True)
parser.add_argument("--output",type=pathlib.Path,required=True)
args=parser.parse_args()
OUT=args.output.resolve()
OUT.mkdir(mode=0o700,parents=True,exist_ok=False)
MASK=(1<<64)-1
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def image(raw):return NativeHiaJsonImage(raw,hashlib.sha256(raw).hexdigest())
class WordWire(oracle.Wire):
    def snapshot(self,slots,temp):
        descriptor=self.words([26,4,3,0])
        empty=self.words([])
        for index,slot in enumerate(slots):
            self.constant(temp,index*8)
            self.op(38,descriptor,self.words([1,temp,slot]),3,empty,0)
def word_fixture(*args,**kwargs):
    with patch.object(oracle,"Wire",WordWire):
        return oracle.fixture(*args,**kwargs)
rng=random.Random(0x8ED6ECA11)
cases=[]
for count in range(5):
    values=[rng.getrandbits(64) for _ in range(count)]
    for mapping in product(range(count),repeat=count):
        cases.append(("exhaustive-"+str(count),word_fixture(values,mapping)))
for count in (1,2,3,7,8,9,16,31,61):
    values=[rng.getrandbits(64) for _ in range(count)]
    identity=list(range(count))
    for kind,mapping in (("identity",identity),("cycle",identity[1:]+identity[:1]),
                         ("fanout",[0]*count),("reverse",identity[::-1])):
        cases.append((kind+"-jump-"+str(count),word_fixture(values,mapping,registers=2048)))
        cases.append((kind+"-call-"+str(count),word_fixture(values,mapping,"call")))
        for truth in (0,1):
            cases.append((kind+"-branch"+str(truth)+"-"+str(count),word_fixture(values,mapping,"branch",condition=truth)))
    cases.append(("empty-"+str(count),word_fixture(values,[],"empty")))
    loopmap=[0]+(identity[2:]+identity[1:2] if count>1 else [])
    cases.append(("loop-"+str(count),word_fixture(values,loopmap,"loop",iterations=17)))
for _ in range(48):
    count=rng.randrange(1,62)
    values=[rng.getrandbits(64) for _ in range(count)]
    cases.append(("random-fanout",word_fixture(values,[rng.randrange(count) for _ in range(count)])))
values=[0,1,(1<<31)-1,1<<31,(1<<32)-1,1<<32,(1<<63)-1,1<<63,MASK-1,MASK]
identity=list(range(len(values)))
for mapping in (identity,identity[::-1],identity[1:]+identity[:1]):
    for mode in ("jump","call"):
        cases.append(("constant-width-"+mode,word_fixture(values,mapping,mode)))
    for truth in (0,1):
        cases.append(("constant-width-branch",word_fixture(values,mapping,"branch",condition=truth)))
# Two descriptor slots alias the same original output view after a nontrivial edge.
alias=WordWire(13)
alias.label("entry",function=True)
alias.constant(3,0xFEDCBA9876543210);alias.constant(4,0x0123456789ABCDEF)
alias.constant(5,0);alias.constant(6,8)
alias.jump("after",[0,1,2,1,1,3,4,5,6])
alias.label("after")
desc=alias.words([26,4,3,0]);empty=alias.words([])
alias.op(38,desc,alias.words([3,7,5]),3,empty,0)
alias.op(38,desc,alias.words([4,8,6]),3,empty,0)
alias.constant(10,0xED6E);alias.returned(10)
cases.append(("aliased-output-descriptor",(alias.pack(),struct.pack("<2Q",0xFEDCBA9876543210,0x0123456789ABCDEF),0xED6E)))
from tools.hia_native_seed_test_support import NativeSeeds,PINS
from tools.generate_hia_seed_cold_bulk_word_backend import word_read_program,program,document,render_assembly
seeds=NativeSeeds(ROOT,args.bootstrap,OUT/"native-roots")
baseline_source=render_assembly(document(word_read_program(),"seed_cold_bulk_word_backend")).encode()
candidate_source=render_assembly(document(program(),"seed_cold_bulk_word_backend")).encode()
assert candidate_source==(ROOT/"examples/hia_bootstrap/seed_cold_bulk_word_backend.hepta").read_bytes()
flats=[]
for name,source_bytes in (("baseline",baseline_source),("candidate",candidate_source)):
    (OUT/(name+".hepta")).write_bytes(source_bytes)
    raw=seeds.compile(source_bytes,"v1")
    (OUT/(name+".flat")).write_bytes(raw)
    flats.append(raw)
    seeds.save()
assert pin(flats[0])["sha256"]=="ca75d6b31279e5f4f5876ed2839fc38bb16814b12a8bce7b7c6f6358d0b1dd75"
assert pin(flats[1])["sha256"]=="dd2c330603f13077dda90ec5be0c911aa63618a96ee40834869e924421b130c0"
compilers=[image(raw) for raw in flats]
captured={str(p):p.read_bytes() for p in [
 ROOT/"tools/generate_hia_seed_cold_bulk_word_backend.py",
 ROOT/"examples/hia_bootstrap/seed_cold_bulk_word_backend.hepta",
 ROOT/"tools/hia_seed_edge_registers.py",
 pathlib.Path(__file__),
 OUT/"baseline.hepta",OUT/"candidate.hepta",
 OUT/"baseline.flat",OUT/"candidate.flat"]}
report={"schema":"hepta.hia.cached-bulk-word-edge-register-native-controls.v1",
        "parent_source_head":"93f1ad5bf6562147d1731af0567cad47cd9a2484",
        "native_root_pins":PINS,
        "scope":"Finite native component controls; no new cold qualification or release admission",
        "whole_cold_qualified":False,"passed":False,"compiler_images":[pin(x) for x in flats],
        "source_inputs":{k:pin(v) for k,v in captured.items()},
        "cases":0,"fallback_exact_image_controls":0,"rejection_controls":0,
        "trap_controls":0,"changed_emissions":0,"groups":{}}
records=(OUT/"observations.jsonl").open("x")
start=time.monotonic_ns()
def save():
    (OUT/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
def compile_flat(native,wire):
    got=oracle.call(native,wire,b"\xa5"*(1<<20),b"\x6d"*(1<<20))
    assert 0<got[0]<=1<<20,(got[0],pin(wire))
    assert got[2][got[0]:]==b"\xa5"*((1<<20)-got[0])
    return got[2][:got[0]]
try:
    groups=Counter()
    for index,(group,(wire,expected,status)) in enumerate(cases):
        emitted=[compile_flat(native,wire) for native in compilers]
        observations=[]
        for flat in emitted:
            native=image(flat)
            got=oracle.call(native,b"input-preserved",b"\xa5"*520,b"workspace-preserved"*32)
            native._mapping.close()
            want=(status,b"input-preserved",expected+b"\xa5"*(520-len(expected)),b"workspace-preserved"*32)
            assert got==want,(index,group,[x.hex() if isinstance(x,bytes) else x for x in got[:3]],pin(wire))
            observations.append(got)
        assert observations[0]==observations[1]
        if (group.startswith("identity-") and ("-jump-" in group or "-call-" in group)) or group.startswith("empty-"):
            assert emitted[0]==emitted[1],(group,"identity image changed")
        report["changed_emissions"]+=emitted[0]!=emitted[1]
        report["cases"]+=1
        groups[group]+=1
        records.write(json.dumps({"group":group,"index":index,"wire":pin(wire),"expected":pin(expected),
                                  "emitted":[pin(x) for x in emitted],"whole_buffers_and_canaries":True},sort_keys=True)+"\n")
        if (index+1)%100==0:print(json.dumps({"cases_passed":index+1}),flush=True)
    for count in (1,2,8,9,16,61):
        values=[rng.getrandbits(64) for _ in range(count)]
        identity=list(range(count))
        for mapping in (identity,identity[::-1],identity[1:]+identity[:1]):
            wire,expected,status=oracle.fixture(values,mapping)
            emitted=[compile_flat(native,wire) for native in compilers]
            assert emitted[0]==emitted[1],("uncached fallback image",count,mapping)
            for flat in emitted:
                native=image(flat)
                got=oracle.call(native,b"unchanged",b"\xa5"*520,b"workspace"*31)
                native._mapping.close()
                assert got==(status,b"unchanged",expected+b"\xa5"*(520-len(expected)),b"workspace"*31)
            report["fallback_exact_image_controls"]+=1
    valid,_,_=word_fixture([11,22,33],[1,2,0])
    start_code=struct.unpack_from("<Q",valid,64)[0]
    edge_instruction=next(at for at in range(start_code,len(valid)-64,64) if struct.unpack_from("<Q",valid,at)[0]==36)
    edge_record=struct.unpack_from("<Q",valid,edge_instruction+8)[0]
    slots=struct.unpack_from("<Q",valid,edge_record+8)[0]
    changes=[(0,0),(8,2),(8,2049),(16,0),(16,65),(edge_instruction+8,1),
             (edge_record,start_code+1),(edge_record+8,1),(edge_record+16,65),
             (slots,struct.unpack_from("<Q",valid,8)[0])]
    refused=[valid[:79],valid[:-1],valid+b"\0"]
    for offset,value in changes:
        bad=bytearray(valid);struct.pack_into("<Q",bad,offset,value);refused.append(bytes(bad))
    for wire in refused:
        observed=[oracle.call(native,wire,b"\xa5"*(1<<20),b"\x6d"*(1<<20)) for native in compilers]
        assert observed[0]==observed[1],("refusal mismatch",pin(wire))
        assert observed[0][0] in (4294967293,4294967295)
        assert observed[0][2]==b"\xa5"*(1<<20)
        report["rejection_controls"]+=1
    wire,expected,status=word_fixture([11,MASK,0x123456789ABCDEF0],[2,1,0])
    emitted=[compile_flat(native,wire) for native in compilers]
    for extent in (0,1,7,8,15,16,23):
        initial=rng.randbytes(4096)
        observations=[]
        for flat in emitted:
            native=image(flat)
            shared=mmap.mmap(-1,4096,flags=mmap.MAP_SHARED,prot=mmap.PROT_READ|mmap.PROT_WRITE)
            shared[:]=initial
            buf=(ctypes.c_char*4096).from_buffer(shared)
            pid=os.fork()
            if pid==0:
                resource.setrlimit(resource.RLIMIT_CORE,(0,0));signal.alarm(5)
                native._entry(None,0,ctypes.byref(buf,64),extent,None,0)
                os._exit(111)
            _,wait_status=os.waitpid(pid,0)
            assert os.WIFSIGNALED(wait_status) and os.WTERMSIG(wait_status)==signal.SIGILL,(extent,wait_status)
            actual=shared[:]
            committed=(extent//8)*8
            assert actual==initial[:64]+expected[:committed]+initial[64+committed:],("word-store trap prefix",extent)
            observations.append(actual)
            del buf
            shared.close();native._mapping.close()
        assert observations[0]==observations[1]
        report["trap_controls"]+=1
    assert report["changed_emissions"]>0
    assert all(pathlib.Path(p).read_bytes()==raw for p,raw in captured.items())
    report["groups"]=dict(groups)
    report["source_unchanged"]=True
    report["elapsed_ns"]=time.monotonic_ns()-start
    report["passed"]=True
    records.close()
    report["observations"]=pin((OUT/"observations.jsonl").read_bytes())
    seeds.save()
    save()
    print(json.dumps({"status":"CACHED_BULK_WORD_EDGE_NATIVE_CONTROLS_PASS",
                      **{k:report[k] for k in ("cases","fallback_exact_image_controls","rejection_controls","trap_controls","changed_emissions","elapsed_ns")},
                      "report":str(OUT/"report.json")}),flush=True)
finally:
    if not records.closed:records.close()
    for compiler in compilers:compiler._mapping.close()
    save()

