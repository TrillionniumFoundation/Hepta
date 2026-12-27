"""Public receipts and a pure six-argument relational adapter. No executable loading."""
from hashlib import sha256
import json
from struct import pack
import subprocess
import types
import os

PIN="d4c9c74533e8840648ea3178148823e082662ea6"
TREE="ae37d9d1aa43b53b1e5d257a023382c7bc44c961"
PREFIX="tools/wsp-quality/hia_durable_transaction_v1"
RECOVERY="22933aded875c129c404896233b7b33042e9a5aa66d0fd83fd0c4ecc9a001d8e"
PARAM_PROOF="a9c654edf2efbaf1a527291c11ad72d4c53755bcf1e32663110c317869fd21df"
PUBLIC_PROTOCOL="8108a5cec4768804e3e1a386b25e7d9fe593a33669bc92e5853d9fd4e1651c96"
PUBLIC_RESULT="c9bf27f2a65f114977711591bb0da1d1a04ad259bf4b31e4241af4d1a1077011"
LEGACY="3507d518815d36aaab6ef3b9665a90a726b9d5ed0d41040dac27bcab1b1081fb"
CURRENT="84fe2ec9f9b0bb6ff7cd4d65581cebfe2fea73a799b3f25dcba43d744618ee4a"
PAYLOAD=1176
EXPORT="wsp_f64_147_transaction"


def sha(data):
    return sha256(data).hexdigest()


def identity(data):
    return dict(bytes=len(data),sha256=sha(data))


def pin_public(repo,proof):
    env={k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1",GIT_ALLOW_PROTOCOL="",GIT_OPTIONAL_LOCKS="0")
    def git(*args):
        return subprocess.check_output(["git","--no-replace-objects","--no-optional-locks",
                                        "-C",repo,*args],env=env,timeout=20)
    def blob(path):
        return git("cat-file","blob",PIN+":"+PREFIX+"/"+path)
    assert git("rev-parse",PIN+"^{tree}").decode().strip()==TREE
    proto=blob("observed/PROTOCOL.public.json")
    result=blob("observed/RESULT.public.json")
    assert sha(proto)==PUBLIC_PROTOCOL and sha(result)==PUBLIC_RESULT
    p,r=json.loads(proto),json.loads(result)
    assert identity(proto)==r["protocol"] and p["source_pins"]==r["source_pins"]
    assert p["inputs"]==r["inputs"]
    assert r["inputs"]["PARAMETER_TRANSACTION.so"]["sha256"]==LEGACY
    assert r["status"]=="passed" and r["all_leaf_cases_passed"]
    assert (r["groups"],r["leaf_cases"],r["published_candidates"])==(4,5,3)
    assert not r["whole_file_transaction_is_HIA"] and not r["deployment_authorized"]
    assert not r["external_statistical_validity_verified"]
    assert r["native_calls"]=={"parameter":6,"quality":1}
    files={k:blob(k) for k in p["source_pins"]}
    assert {k:identity(v) for k,v in files.items()}==p["source_pins"] and len(files)==6
    source=files["transaction_recovery.py"]
    assert sha(source)==RECOVERY
    P,C=(p["inputs"][s+".safetensors"] for s in ("PARENT","CANDIDATE"))
    expected_events=[
        ["prepared","hia_backend_bound","published","parent_restored","parent_restored"],
        ["prepared","hia_backend_bound","published","parent_restored"],
        ["prepared","hia_backend_bound","parent_restored"],[],[]]
    cases=[]
    for row,events,status in zip(r["results"],expected_events,[0,0,0,2,3],strict=True):
        assert row["passed"] and row["final_active"]==P
        assert row["all_1656_parent_bytes_equal"] and row["all_147_F64_parent_words_equal"]
        assert row.get("events",[])==events
        calls=row["calls"]
        for n,call in enumerate(calls,1):
            assert call["sequence"]==n
            if call["operation"]=="quality":
                assert call["native_mask"]==30 and not call["deployment_authorized"]
                continue
            assert call["native_sha256"]==LEGACY and call["native_symbol"]==EXPORT
            assert call["packed_status"]==call["core_status"]==status and call["abi_status"]==0
            forward=call["operation"]=="forward"
            assert call["input_artifact"]==(P if forward else C)
            assert call["output_artifact"]==(C if forward and not status else P)
        if not status:
            assert row["journal_ownership_verified"] and row["journal_phase"]=="rolled_back"
            assert row["candidate_was_published"] and row["parent_snapshot_mode"]=="0400"
        else:
            assert row["prepared_snapshot_count"]==0 and not row["transaction_started"]
            assert row["active_inode_mtime_size_unchanged"] and row["journal_phase"] is None
        cases.append(dict(name=row["case"],status=status,events=events))
    normal,error,death,*_=r["results"]
    assert [v["backend"] for v in normal["recoveries"]]==["provided_exact_parent","already_parent"]
    assert error["recoveries"][0]["backend"]==death["restart_recovery"]["backend"]=="host_snapshot"
    assert death["phase_after_crash"]=="prepared" and death["owned_child_signal_exit"]==-9
    prev=(proof/"evidence.json").read_bytes()
    assert sha(prev)==PARAM_PROOF
    e=json.loads(prev)
    for name,pin in e["scripts"].items():
        assert sha((proof/name).read_bytes())==pin
    assert e["current_binding"]["entry_symbol"]==EXPORT
    assert e["current_binding"]["final_image_sha256"]==CURRENT
    assert e["legacy_text_exact"] and e["legacy_binding_refused"].endswith("missing section .hash")
    assert e["sources"]["recorded"]["PARAMETER_TRANSACTION.so"]==LEGACY
    required={"inverse_restores_every_caller_byte","inverse_validation_accepts_each_byte",
              "write_preserves_header","write_every_binary64_bit","first_rejection_step"}
    assert required<={q["name"] for q in e["checks"] if q["z3"]==q["cvc5"]=="unsat"}
    module=types.ModuleType("transaction_recovery")
    exec(compile(source,"transaction_recovery.py","exec"),module.__dict__)
    assert not hasattr(module.RecoveryStore,"commit") and not hasattr(module.RecoveryStore,"adopt")
    return module,dict(runtime=PIN,tree=TREE,module_sha256=RECOVERY,public_result=PUBLIC_RESULT,
                       public_protocol=PUBLIC_PROTOCOL,cases=cases,old_parameter=LEGACY,
                       upstream_reexecuted=False,proof_reference=PARAM_PROOF,
                       proof_current_elf=CURRENT,proof_rerun_here=False)


def artifacts():
    header=json.dumps({"head147":{"dtype":"F64","shape":[147],"data_offsets":[0,PAYLOAD]}},
                      separators=(",",":")).encode().ljust(472,b" ")
    initial=[0x3ff0000000000000+i for i in range(144)]+[0x8000000000000000,1,0x7fefffffffffffff]
    updates=[v^(0x01010101010101 if i<84 else 0x010101010101 if i<87 else 0)
             for i,v in enumerate(initial)]
    A,B=[pack("<Q",472)+header+pack("<147Q",*values) for values in (initial,updates)]
    assert len(A)==len(B)==1656 and A[:480]==B[:480]
    assert sum(x!=y for x,y in zip(initial,updates,strict=True))==87
    assert sum(x!=y for x,y in zip(A,B,strict=True))==606
    return A,B


P,C=artifacts()


def interface(A,alen,E,elen,R,rlen):
    """Each buffer argument is (logical_u64_pointer, immutable_bytes). No actual pointers."""
    views=[(A,alen),(E,elen),(R,rlen)]
    for (p,data),n in views:
        assert type(data) is bytes and 0<=p<2**64 and 0<=n<2**64
    for (p,_),n in views:
        if n>1656:
            return 1<<32,A[1]
        if n and p==0:
            return 2<<32,A[1]
        if p+n>=2**64:
            return 3<<32,A[1]
    for (p,_),n in views[1:]:
        if alen and n and A[0]<p+n and p<A[0]+alen:
            return 4<<32,A[1]
    if (alen,elen,rlen)!=(1656,1176,1176):
        return 1,A[1]
    assert all(len(data)==n for (_,data),n in views)
    # The two readonly arguments must agree where they denote the same storage.
    lo,hi=max(E[0],R[0]),min(E[0]+elen,R[0]+rlen)
    if lo<hi:
        assert E[1][lo-E[0]:hi-E[0]]==R[1][lo-R[0]:hi-R[0]]
    for i in range(1176):
        if i%8==0 and any((int.from_bytes(buf[i:i+8],"little")>>52)&2047==2047 for buf in (E[1],R[1])):
            return 3,A[1]
        if A[1][480+i]!=E[1][i]:
            return 2,A[1]
    return 0,A[1][:480]+R[1]


def transition(src,dst):
    args=((4096,src),1656,(8192,src[480:]),1176,(12288,dst[480:]),1176)
    code,output=interface(*args)
    assert code==0 and output==dst
    return output


def negatives():
    a,e,r=(4096,P),(8192,P[480:]),(12288,C[480:])
    bad_old=e[1][:-1]+bytes([e[1][-1]^1])
    nan=r[1][:-8]+pack("<Q",0x7ff8000000000001)
    yield "extent",1<<32,(a,1657,e,1176,r,1176)
    yield "null",2<<32,(a,1656,(0,e[1]),1176,r,1176)
    yield "overflow",3<<32,(a,1656,e,1176,(2**64-1176,r[1]),1176)
    yield "mutable_overlap",4<<32,(a,1656,(4576,e[1]),1176,r,1176)
    yield "short",1,(a,1656,e,1176,r,1175)
    yield "last_mismatch",2,(a,1656,(8192,bad_old),1176,r,1176)
    yield "last_nan",3,(a,1656,e,1176,(12288,nan),1176)
    yield "nan_before_mismatch",3,(a,1656,(8192,bad_old),1176,(12288,nan),1176)
