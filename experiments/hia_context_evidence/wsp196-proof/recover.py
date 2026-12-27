"""Replay the prior finite host matrix on new public code and synthetic head196 inputs."""
import argparse
from collections import Counter
import importlib.util
from itertools import product
import json
import os
from pathlib import Path
import resource
import shutil
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from fixtures import P,C,pin_public,sha,transition,interface,negatives,identity

REFERENCE="cfffd27f3d3de555b96bd3b45f37b8f795d8c1deafef9a102596a7003901f09d"


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def cross(old):
    rows=[]
    for a,e,r in product((147,196),repeat=3):
        args=[]
        for pointer,variant,pos in ((4096,a,0),(8192,e,1),(12288,r,2)):
            buf=(old.P,old.P[480:],old.C[480:]) if variant==147 else (P,P[640:],C[640:])
            args.extend([(pointer,buf[pos]),len(buf[pos])])
        before=args[0][1]
        c147,out=old.interface(*args)
        c196,now=interface(*args)
        assert c147==(0 if a==e==r==147 else 1<<32 if a==196 else 1)
        assert c196==(0 if a==e==r==196 else 1)
        assert out==(before if c147 else old.C)
        assert now==(before if c196 else C)
        rows.append([a,e,r,c147,c196])
    return rows


def controls(m,work,h,old):
    root=work/"pre"
    root.mkdir(mode=0o700)
    with m.RecoveryStore(root) as s:
        s.initialize(P)
        original={p.name:h.file_stamp(p) for p in root.iterdir()}
        rejections={}
        for label,want,args in negatives():
            code,after=interface(*args)
            assert code==want and after==P
            rejections[label]=code
        assert interface((4096,P),2208,(8192,P[640:]),1568,(8192,P[640:]),1568)==(0,P)
        variants=cross(old)
        assert {p.name:h.file_stamp(p) for p in root.iterdir()}==original
    class Rejected(Exception):
        pass
    fallback=[]
    for label in ("inverse_mismatch","inverse_computed_but_not_published"):
        store=work/label
        shutil.copytree(root,store)
        with m.RecoveryStore(store) as s:
            try:
                with s.candidate_trial(P,transition(P,C)):
                    assert s.active()==C and s.journal()["phase"]=="published"
                    expected=C[640:]
                    if label=="inverse_mismatch":
                        expected=expected[:-1]+bytes([expected[-1]^1])
                    code,out=interface((4096,s.active()),2208,(8192,expected),1568,(12288,P[640:]),1568)
                    assert (code,out)==((2,C) if label=="inverse_mismatch" else (0,P))
                    assert s.active()==C
                    raise Rejected
            except Rejected:
                pass
            assert s.active()==P and s.journal()["phase"]=="rolled_back"
            assert s.recoveries[-1]["backend"]=="host_snapshot"
            assert s.recover()["backend"]=="already_parent"
            fallback.append([label,code,"host_snapshot"])
    return dict(legacy_mix=variants,preparation_refused=rejections,inverse_fallbacks=fallback)


def main(args):
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    os.umask(0o077)
    data=(args.recovery/"evidence.json").read_bytes()
    assert sha(data)==REFERENCE
    prior=json.loads(data)
    for name,pin in prior["scripts"].items():
        assert sha((args.recovery/name).read_bytes())==pin
    old=load("old_fixture",args.recovery/"fixtures.py")
    # The frozen host harness imports the locally selected fixtures module.
    # Its helper functions all receive the new scratch root explicitly.
    h=load("host_harness",args.recovery/"replay.py")
    assert h.P==P and h.C==C
    m,published=pin_public(args.runtime,HERE/"evidence.json")
    assert published["source"]==prior["upstream"]["module_sha256"]
    good,paths=h.closure()
    assert len(good)==9 and {h.key(k):list(map(h.key,v)) for k,v in paths.items()}==prior["abstract"]["retry_paths"]
    with TemporaryDirectory(dir=HERE) as td:
        work=Path(td)
        first=work/"start"
        first.mkdir(mode=0o700)
        with m.RecoveryStore(first) as s:
            s.initialize(P)
        templates={h.START:first}
        normal=work/"normal"
        shutil.copytree(first,normal)
        h.run_path(m,normal,h.NORMAL,True)
        final,owner,method,events,temp=h.observe(normal)
        assert final==h.END and not temp and method=="already_parent" and owner is not None
        assert events==prior["local"]["normal_events"]
        primary=h.all_stops(m,work,templates,h.START,True)
        assert set(templates)==good and primary==prior["local"]["primary_interruptions"]
        retries={}
        for start in sorted(good):
            full=work/("restart-"+str(len(retries)))
            shutil.copytree(templates[start],full)
            h.run_path(m,full,h.recovery_actions(start),False)
            assert h.observe(full)[0]==paths[start][-1]
            retries[h.key(start)]=h.all_stops(m,work,templates,start,False)
        assert retries==prior["local"]["interrupted_restarts"]
        chain=h.chain(m,work,templates)
        assert chain==prior["local"]["same_directory_chain"]
        extra=controls(m,work,h,old)
    rows=primary+[point for values in retries.values() for point in values]
    assert len(rows)==209 and len(chain)==7
    return dict(schema="hia.wsp196.recovery-differential.v1",public=published,prior=REFERENCE,
                scripts={f:sha((HERE/f).read_bytes()) for f in ("recover.py","fixtures.py")},
                synthetic=dict(parent=identity(P),candidate=identity(C),all_restored=identity(P),
                               changed_words=164,changed_bytes=1152),
                authority_states=len(good),primary=len(primary),interrupted_restarts=len(rows)-len(primary),
                exact_trace_matches=len(rows),same_directory_chain=chain,legacy_mix_fields=[
                    "artifact_shape","expected_shape","replacement_shape","status147","status196"],
                restored_by=Counter(r[4] for r in rows),temporary=Counter(r[3] for r in rows),controls=extra,
                local_native_execution=False,quality_gate_executed=False,production_use=False)


if __name__=="__main__":
    if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise SystemExit("use python3 -I -S -B")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime",type=Path,required=True)
    parser.add_argument("--recovery",type=Path,default=HERE.parent/"wsp147-recovery")
    print(json.dumps(main(parser.parse_args()),sort_keys=True,indent=2))
