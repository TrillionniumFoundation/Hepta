"""Prove the six-operation simplification in a separate scalar CFG implementation."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
PRIMARY="3f622aba742181d329ff87e59e1868bad097c658"
REVIEWER="b190976c89de8ff552c8b501d6d7f032986f2e23"
PROFILE="hia.optimization.scalar-cfg.v8-v9.v1"


def clean(p,expected):
    def git(*args):
        return subprocess.check_output(["git","--no-replace-objects","-C",p,*args],text=True).strip()
    if git("rev-parse","HEAD")!=expected or git("status","--porcelain"):
        raise ValueError("use a clean pinned checkout")


def test(primary,checker):
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        raise ValueError("use -I -B with assertions enabled")
    clean(primary,PRIMARY)
    clean(checker,REVIEWER)
    sys.path.insert(0,str(checker))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_core_api import verify_core_optimization
    before=(primary/"experiments/hia_plan_selection/choose.hepta").read_bytes()
    after=(HERE/"choose_short.hepta").read_bytes()
    assert sha256(before).hexdigest()=="6f7e1192c2768f2c97b8ab25167dc86bfc0189c21f6090d00180533e79f18478"
    assert sha256(after).hexdigest()=="365aa02edf042df0aa938bc95fd3d6f552c9cc7b3639169aa4cf706361713c61"
    old,new=map(assemble_program,(before,after))
    def count(p):
        return sum(len(b["ops"]) for f in p.as_dict()["functions"] for b in f["blocks"])
    assert count(old)-count(new)==6
    def verify(candidate):
        w=verify_core_optimization(old.canonical_bytes,candidate.canonical_bytes,profile=PROFILE)
        assert w["required_profile"]==PROFILE and w["base_sha256"]==old.sha256
        assert w["candidate_sha256"]==candidate.sha256 and not w["preconditions"]
        return w
    positive=verify(new)
    assert positive["status"]=="verified" and len(positive["obligations"])>0
    controls=[]
    for a,b in [(b"gt(p_total,",b"ge(p_total,"),(b"gt(l_total,",b"ge(l_total,"),
                (b"lt(remaining,",b"le(remaining,"),(b"lt(p_score,",b"le(p_score,")]:
        assert after.count(a)==1
        bad=assemble_program(after.replace(a,b))
        denial=verify(bad)
        assert denial["status"]=="rejected"
        controls.append(dict(before=a.decode(),after=b.decode(),core=bad.sha256,status=denial["status"]))
    clean(primary,PRIMARY)
    clean(checker,REVIEWER)
    return dict(status="verified",primary=PRIMARY,checker=REVIEWER,profile=PROFILE,
                checker_sha256=positive["checker_sha256"],policy_sha256=positive["policy_sha256"],
                old_core=old.sha256,new_core=new.sha256,ops=[count(old),count(new)],
                obligations=len(positive["obligations"]),negative_controls=controls)


if __name__=="__main__":
    print(json.dumps(test(*(Path(k).resolve() for k in sys.argv[1:])),sort_keys=True,indent=2))
