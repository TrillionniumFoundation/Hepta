"""Held-out workload profiling for explicit proof-gated HIA branch alternatives.

This study measures advisory net execution-cost, not the production native NDU
bridge. It selects against a fixed incumbent on training only, freezes all
choices before the held-out timing, and charges the actual profiling effort.
"""
from contextlib import ExitStack
import ctypes, _ctypes, hashlib, json, os, random, statistics, struct, sys, time
from pathlib import Path

ROOT=Path(sys.argv[1]).resolve(strict=True); D=Path(sys.argv[2]).resolve(strict=True)
OUT=Path(sys.argv[3]).resolve(); assert not OUT.exists()
LAB=Path(sys.argv[4]).resolve(strict=True);sys.path.insert(0,str(LAB))
sys.path.insert(0,str(ROOT))
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
from hepta.hia_x64_scalar_leaf_module_validation import bind_x64_leaf_module_object
from hepta.hia_agent_assembly import assemble_program
from branch_validation import validate as validate_x64_acyclic_branch_object

P=ctypes.c_void_p; U=ctypes.c_uint64; A=("branch","cmov")
PREP=json.loads((D/"preparation.json").read_bytes()); N=8192; LOOPS=64
ROUNDS=13; SAMPLE=256; MASK=(1<<64)-1; CALLS=N*LOOPS
# p=P(less), stick controls persistence: probability of retaining previous
# outcome before freshly sampling from Bernoulli(p). Alternating is separate.
TRAIN=[("constant-less",1.,0.),("constant-more",0.,0.),
       ("iid-10",.1,0.),("iid-50",.5,0.),("iid-90",.9,0.),
       ("persistent-10",.1,.95),("persistent-50",.5,.95),
       ("persistent-90",.9,.95),("alternating",.5,-1.)]
HELD=[("new-constant-less",1.,0.),("new-constant-more",0.,0.),
      ("iid-03",.03,0.),("iid-20",.2,0.),("iid-70",.7,0.),
      ("persistent-20",.2,.97),("persistent-60",.6,.88),
      ("new-alternating",.5,-1.)]
sha=lambda b:hashlib.sha256(b).hexdigest()
def expected(x,y):return ((x+y) if x<y else x-y)&MASK
def corpus(seed,p,stick,n):
    rng=random.Random(seed);prev=rng.random()<p;rows=[]
    for k in range(n):
        if stick==-1.: prev=(k%2==0)
        elif k==0 or rng.random()>=stick:prev=rng.random()<p
        x=rng.getrandbits(63)
        rows.append((x,x+1) if prev else (x+1,x))
    return rows
def feature(rows):
    flags=[int(x<y) for x,y in rows]
    return (sum(flags)/len(flags),sum(x!=y for x,y in zip(flags,flags[1:]))/(len(flags)-1))
def distance(a,b):return abs(a[0]-b[0])+abs(a[1]-b[1])
def arr(rows):
    return (U*len(rows))(*(x for x,y in rows)),(U*len(rows))(*(y for x,y in rows))
def quantile_floor(a,p):return sorted(a)[int((len(a)-1)*p)]

def linked_symbol(raw):
    shoff=struct.unpack_from("<Q",raw,40)[0];ss,num=struct.unpack_from("<HH",raw,58)
    secs=[struct.unpack_from("<II4QII2Q",raw,shoff+i*ss) for i in range(num)]
    for s in secs:
        if s[1]!=11:continue
        st=secs[s[6]];names=raw[st[4]:st[4]+st[5]]
        for at in range(s[4],s[4]+s[5],24):
            n,_,_,ix,v,sz=struct.unpack_from("<IBBHQQ",raw,at)
            if names[n:names.index(b"\0",n)]==b"branch_mix":
                section=secs[ix];off=section[4]+v-section[3]
                assert sz>0 and off>=section[4] and off+sz<=section[4]+section[5]
                return raw[off:off+sz]
    raise ValueError("missing exact symbol")

with ExitStack() as stack:
    obs=(D/"observer.so").read_bytes()
    old_report=json.loads((D/"report.json").read_bytes())
    h=ctypes.CDLL(str(D/"observer.so"))
    h.measure.argtypes=[P,ctypes.POINTER(U),ctypes.POINTER(U),ctypes.c_size_t,ctypes.c_size_t,ctypes.POINTER(U)];h.measure.restype=U
    fs={};loaded={};proof_ns={}
    program=assemble_program((LAB/"branch.hepta").read_bytes())
    for label in A:
        start=time.perf_counter_ns();o=(D/(label+".o")).read_bytes();so=(D/(label+".so")).read_bytes()
        assert sha(o)==PREP["alternatives"][label]["object_sha"] and sha(so)==PREP["alternatives"][label]["linked_sha"]
        proof=validate_x64_acyclic_branch_object(program.canonical_bytes,o);assert proof["ok"]
        proof_ns[label]=time.perf_counter_ns()-start
        text,binding=bind_x64_leaf_module_object(o,("branch_mix",));span=binding["exports"]["branch_mix"];want=text[span["offset"]:span["offset"]+span["size"]]
        assert want==linked_symbol(so) and sha(want)==old_report["loaded"][label]["sha256"]
        fd,_=_sealed_executable(so);stack.callback(os.close,fd);assert os.pread(fd,len(so)+1,0)==so
        lib=ctypes.CDLL("/proc/self/fd/"+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);stack.callback(_ctypes.dlclose,lib._handle)
        fn=lib.branch_mix;verify_loaded_symbols(fd,{"branch_mix":fn});addr=ctypes.cast(fn,P)
        assert ctypes.string_at(addr.value,len(want))==want
        fs[label]=addr;loaded[label]={"sha256":sha(want),"size":len(want),"object_sha256":sha(o),"linked_sha256":sha(so)}

    def measure(rows,seed):
        pair=arr(rows);check=sum(expected(x,y) for x,y in rows)*LOOPS&MASK
        out={};order=list(A);random.Random(seed).shuffle(order)
        for label in order:
            result=U();ns=h.measure(fs[label],*pair,len(rows),LOOPS,ctypes.byref(result))
            assert ns>0 and result.value==check;out[label]=ns
        return out

    begin=time.perf_counter_ns();training={}
    for i,(name,p,stick) in enumerate(TRAIN):
        rows=[]
        for j in range(ROUNDS):
            # Separate profile sample from the measured corpus.
            feat=feature(corpus(10_000_000+i*1000+j,p,stick,SAMPLE))
            raw=measure(corpus(20_000_000+i*1000+j,p,stick,N),30_000_000+i*1000+j)
            rows.append({"sample_feature":feat,"cpu_ns":raw})
        training[name]={"rows":rows,"prototype":[statistics.median(r["sample_feature"][k] for r in rows) for k in range(2)]}
    training_wall=time.perf_counter_ns()-begin
    # Fixed production candidate is CMOV in this study, declared in advance.
    # Robust paired margin: bottom 20% of training observations over baseline.
    for name,row in training.items():
        gains=[(r["cpu_ns"]["cmov"]-r["cpu_ns"]["branch"])/CALLS for r in row["rows"]]
        row["margin_ns_per_call_p20"]=quantile_floor(gains,.2)
        row["median_gain_ns_per_call"]=statistics.median(gains)
        row["candidate"]="branch" if row["margin_ns_per_call_p20"]>0.10 else "cmov"
    # Freeze every held-out choice using its profile only, before *any* timing.
    choices=[]
    for i,(name,p,stick) in enumerate(HELD):
        for j in range(ROUNDS):
            t0=time.perf_counter_ns()
            profile=feature(corpus(40_000_000+i*1000+j,p,stick,SAMPLE))
            nearest=min(training,key=lambda k:(distance(profile,training[k]["prototype"]),k))
            dist=distance(profile,training[nearest]["prototype"])
            chosen=training[nearest]["candidate"] if dist<=.20 else "cmov"
            elapsed=time.perf_counter_ns()-t0
            choices.append({"name":name,"i":i,"j":j,"feature":profile,"nearest_train":nearest,"distance":dist,"candidate":chosen,"profile_wall_ns":elapsed})
    freeze_sha=sha(json.dumps(choices,sort_keys=True,separators=(",",":")).encode())
    held=[]
    for choice in choices:
        i,j=choice["i"],choice["j"];name,p,stick=HELD[i]
        raw=measure(corpus(50_000_000+i*1000+j,p,stick,N),60_000_000+i*1000+j)
        held.append({**choice,"cpu_ns":raw,"selected_cpu_ns":raw[choice["candidate"]]})
    assert freeze_sha==sha(json.dumps(choices,sort_keys=True,separators=(",",":")).encode())
    for label,addr in fs.items():assert sha(ctypes.string_at(addr.value,loaded[label]["size"]))==loaded[label]["sha256"]

per={}
for name,_,_ in HELD:
    rows=[r for r in held if r["name"]==name]
    savings=[r["cpu_ns"]["cmov"]-r["selected_cpu_ns"] for r in rows]
    per[name]={"selected_branch":sum(r["candidate"]=="branch" for r in rows),
               "median_gross_saving_ns_per_call":statistics.median(savings)/CALLS,
               "median_baseline_cmov_ns_per_call":statistics.median(r["cpu_ns"]["cmov"] for r in rows)/CALLS,
               "median_selected_ns_per_call":statistics.median(r["selected_cpu_ns"] for r in rows)/CALLS}
gross=sum(r["cpu_ns"]["cmov"]-r["selected_cpu_ns"] for r in held)
profile=sum(r["profile_wall_ns"] for r in held)
overall={"heldout_gross_saving_ns":gross,"heldout_profile_wall_ns":profile,
         "training_wall_ns":training_wall,"additional_actual_branch_reproof_ns":proof_ns["branch"],
         "net_before_one_time_training_ns":gross-profile,
         "conservative_net_with_training_and_reproof_ns":gross-profile-training_wall-proof_ns["branch"],
         "n_calls_per_candidate_per_round":CALLS,"measured_heldout_calls_per_candidate":len(held)*CALLS,
         "oracle_gross_saving_ns":sum(r["cpu_ns"]["cmov"]-min(r["cpu_ns"].values()) for r in held)}
result={"schema":"hepta.audit.contextual-branch-advisory-holdout.v1","proofs_rechecked":True,"loaded":loaded,
        "observer_sha256":sha(obs),"train_seeds":[10000000,20000000,30000000],"heldout_seeds":[40000000,50000000,60000000],
        "frozen_choice_sha256":freeze_sha,"training":training,"heldout":held,"cases":per,"overall":overall,
        "native_ndu_bridge_used":False,"production_activated":False}
OUT.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
print(json.dumps({"cases":per,"overall":overall},sort_keys=True))
