"""Verified public blob identities, separate synthetic values for host tests."""
from hashlib import sha256
import json
import os
from struct import pack
import subprocess
import types

PIN="97364c097d9169887d2c858842567942c050fe9a"
TREE="83b2c3a37dfb69ecf4b9038333ed68cf8567a3c4"
PREFIX="tools/wsp-quality/hia_head196_"
RECOVERY="22933aded875c129c404896233b7b33042e9a5aa66d0fd83fd0c4ecc9a001d8e"
PARAM_PROOF="3a61475947a2144b75479cfd755a7c838a6d2bd940b9718c444f2264983f4713"
PAYLOAD=1568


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
    assert git("rev-parse",PIN+"^{tree}").decode().strip()==TREE
    def inspect(component):
        root=PREFIX+component+"_v1/"
        names=git("ls-tree","-r","--name-only",PIN,"--",root).decode().splitlines()
        assert names and all(n.startswith(root) and ".private." not in n for n in names)
        objects={name[len(root):]:git("cat-file","blob",PIN+":"+name) for name in names}
        expect=json.loads(objects.pop("COMPONENT_FILES.json"))["files"]
        assert expect=={name:identity(content) for name,content in objects.items()}
        return objects
    t=inspect("transaction")
    d=inspect("durable")
    for k in ("QUALIFICATION","PROJECTION","NATIVE_MANIFEST"):
        assert t[k+".public.json"]==d["origins/HEAD196_"+k+".public.json"]
    assert t["PARAMETER_TRANSACTION.core.json"]==d["origins/PARAMETER_TRANSACTION.core.json"]
    source=d["transaction_recovery.py"]
    assert sha(source)==RECOVERY
    prev=proof.read_bytes()
    assert sha(prev)==PARAM_PROOF
    e=json.loads(prev)
    assert e["inputs"]["public_core"].encode()==t["PARAMETER_TRANSACTION.core.json"]
    legacy=identity(bytes.fromhex(e["inputs"]["legacy_elf_hex"]))
    q=json.loads(t["QUALIFICATION.public.json"])
    p=json.loads(d["observed/PROTOCOL.public.json"])
    r=json.loads(d["observed/RESULT.public.json"])
    assert q["status"]=="passed" and q["native"]["sha256"]==legacy["sha256"]
    assert q["successes"]==87 and q["rejected_calls"]==621
    assert q["native_calls"]==708==sum(q["case_counts"].values())
    assert q["all_readonly_inputs_unchanged"] and q["all_rejections_left_artifact_unchanged"]
    assert all(sha(t[n])==v for n,v in q["source_pins"].items())
    assert p["source_pins"]==r["source_pins"] and p["inputs"]==r["inputs"]
    assert all(identity(d[n])==v for n,v in p["source_pins"].items())
    assert p["inputs"]["PARAMETER_TRANSACTION.so"]==legacy
    assert r["protocol"]==identity(d["observed/PROTOCOL.public.json"])
    assert r["status"]=="passed" and r["all_leaf_cases_passed"]
    assert (r["groups"],r["leaf_cases"],r["published_candidates"])==(6,10,5)
    assert r["native_calls"]==dict(parameter=13,quality=6)
    assert not r["deployment_authorized"] and not r["whole_file_transaction_is_HIA"]
    assert not r["external_statistical_validity_verified"]
    P0,C0,L0=(p["inputs"][k+".safetensors"] for k in ("PARENT","CANDIDATE","LEGACY147_PARENT"))
    assert P0!=identity(P) and C0!=identity(C)
    reports=[]
    outcomes=[[0,30,30,0],[0],[0,30,30,2],[0,30,30,0],[0],[2],[3],[1],[1],[1]]
    for i,(row,values) in enumerate(zip(r["results"],outcomes,strict=True)):
        assert row["passed"] and row["final_active"]==P0
        assert row["all_196_F64_parent_words_equal"] and row["all_2208_parent_bytes_equal"]
        for call,code in zip(row["calls"],values,strict=True):
            if call["operation"]=="quality":
                assert code==call["native_mask"]==30
                assert not call["deployment_authorized"] and not call["external_statistical_validity_verified"]
                continue
            assert call["native_sha256"]==legacy["sha256"] and call["native_symbol"]=="wsp_f64_196_transaction"
            assert call["core_status"]==code==call["packed_status"] and call["abi_status"]==0
            forward=call["operation"]=="forward"
            src=(L0 if i==7 else P0) if forward else C0
            dst=src if code else C0 if forward else P0
            assert call["input_artifact"]==src and call["output_artifact"]==dst
        if i<5:
            assert row["candidate_was_published"] and row["journal_phase"]=="rolled_back"
            assert row["journal_ownership_verified"]
            restored=row["restart_recovery"] if i==4 else row["recoveries"][0]
            assert restored["backend"]==("provided_exact_parent" if i==0 else "host_snapshot")
            assert restored["active"]==P0 and restored["complete_parent_bytes_equal"]
        else:
            assert row["prepared_snapshot_count"]==0 and not row["transaction_started"]
            assert row["active_inode_mtime_size_unchanged"] and row["journal_phase"] is None
        reports.append([row["case"],values])
    module=types.ModuleType("transaction_recovery")
    exec(compile(source,"transaction_recovery.py","exec"),module.__dict__)
    return module,dict(runtime=PIN,tree=TREE,source=RECOVERY,proof=PARAM_PROOF,
           component_files_including_index=[len(t)+1,len(d)+1],historical_native_calls=708,
           historical_durable=reports,replayed_upstream=False,
           qualification=sha(t["QUALIFICATION.public.json"]),cycle=sha(d["observed/RESULT.public.json"]))


def artifacts():
    header=json.dumps({"head196":{"dtype":"F64","shape":[196],"data_offsets":[0,PAYLOAD]}},
                      separators=(",",":")).encode().ljust(632,b" ")
    initial=[0x3ff0000000000000+i for i in range(193)]+[0x8000000000000000,1,0x7fefffffffffffff]
    updates=[v^(0x0101010101010101 if i<4 else 0x01010101010101 if i<164 else 0)
             for i,v in enumerate(initial)]
    A,B=[pack("<Q",632)+header+pack("<196Q",*values) for values in (initial,updates)]
    assert len(A)==len(B)==2208 and A[:640]==B[:640]
    assert sum(x!=y for x,y in zip(initial,updates,strict=True))==164
    assert sum(x!=y for x,y in zip(A,B,strict=True))==1152
    return A,B


P,C=artifacts()


def interface(A,alen,E,elen,R,rlen):
    """Each buffer argument is (logical_u64_pointer, immutable_bytes). No actual pointers."""
    views=[(A,alen),(E,elen),(R,rlen)]
    for (p,data),n in views:
        assert type(data) is bytes and 0<=p<2**64 and 0<=n<2**64
    for (p,_),n in views:
        if n>2208:
            return 1<<32,A[1]
        if n and p==0:
            return 2<<32,A[1]
        if p+n>=2**64:
            return 3<<32,A[1]
    for (p,_),n in views[1:]:
        if alen and n and A[0]<p+n and p<A[0]+alen:
            return 4<<32,A[1]
    if (alen,elen,rlen)!=(2208,1568,1568):
        return 1,A[1]
    assert all(len(data)==n for (_,data),n in views)
    # The two readonly arguments must agree where they denote the same storage.
    lo,hi=max(E[0],R[0]),min(E[0]+elen,R[0]+rlen)
    if lo<hi:
        assert E[1][lo-E[0]:hi-E[0]]==R[1][lo-R[0]:hi-R[0]]
    for i in range(1568):
        if i%8==0 and any((int.from_bytes(buf[i:i+8],"little")>>52)&2047==2047 for buf in (E[1],R[1])):
            return 3,A[1]
        if A[1][640+i]!=E[1][i]:
            return 2,A[1]
    return 0,A[1][:640]+R[1]


def transition(src,dst):
    args=((4096,src),2208,(8192,src[640:]),1568,(12288,dst[640:]),1568)
    code,output=interface(*args)
    assert code==0 and output==dst
    return output


def negatives():
    a,e,r=(4096,P),(8192,P[640:]),(12288,C[640:])
    bad_old=e[1][:-1]+bytes([e[1][-1]^1])
    nan=r[1][:-8]+pack("<Q",0x7ff8000000000001)
    yield "extent",1<<32,(a,2209,e,1568,r,1568)
    yield "null",2<<32,(a,2208,(0,e[1]),1568,r,1568)
    yield "overflow",3<<32,(a,2208,e,1568,(2**64-1568,r[1]),1568)
    yield "mutable_overlap",4<<32,(a,2208,(4736,e[1]),1568,r,1568)
    yield "short",1,(a,2208,e,1568,r,1567)
    yield "last_mismatch",2,(a,2208,(8192,bad_old),1568,r,1568)
    yield "last_nan",3,(a,2208,e,1568,(12288,nan),1568)
    yield "nan_before_mismatch",3,(a,2208,(8192,bad_old),1568,(12288,nan),1568)
