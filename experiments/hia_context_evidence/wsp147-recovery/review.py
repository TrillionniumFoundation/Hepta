"""Independent check of the finite table and recorded traces. No transaction or Git access."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent
PIN="cfffd27f3d3de555b96bd3b45f37b8f795d8c1deafef9a102596a7003901f09d"
A="none/P/0"
B="none/P/1"
C="none/P/2"
D="prepared/P/2"
E="prepared/C/2"
F="published/C/2"
G="recovering/C/2"
H="recovering/P/2"
I="rolled_back/P/2"
TABLE={A:[A],B:[B],C:[C],D:[D,I,I],E:[E,G,H,I,I],F:[F,G,H,I,I],
       G:[G,G,H,I,I],H:[H,I,I],I:[I,I,I]}
HEIGHT={A:0,B:0,C:0,D:1,E:3,F:3,G:2,H:1,I:0}
STAGES=["temp_open","file_sync","stage_directory_sync","stage_readback","replace",
        "commit_directory_sync","commit_readback"]


def check_trace(rows,states,names):
    cursor=0
    for k,name in enumerate(names):
        snap=name.startswith("S.")
        for i in (range(1,4) if snap else range(7)):
            row=rows[cursor]
            cursor+=1
            state=states[k+int(snap or i>=4)]
            temp="absent" if snap or i>=4 else "empty" if i==0 else "complete"
            outcome="no_journal" if state in (A,B,C) else "host_snapshot" if state in (E,F,G) else "already_parent"
            assert row==[name,STAGES[i],state,temp,outcome]
    assert len(rows)==cursor


def main():
    data=(HERE/"evidence.json").read_bytes()
    assert sha256(data).hexdigest()==PIN
    doc=json.loads(data)
    for script in ("fixtures.py","model.py","observations.py","replay.py"):
        assert sha256((HERE/script).read_bytes()).hexdigest()==doc["scripts"][script]
    assert not any(doc["limits"].values())
    assert doc["upstream"]["module_sha256"]=="22933aded875c129c404896233b7b33042e9a5aa66d0fd83fd0c4ecc9a001d8e"
    assert doc["abstract"]["retry_paths"]==TABLE
    d=doc["local"]
    assert d["complete_recovery_identity"]==d["parent"]
    assert d["parent"]==dict(bytes=1656,sha256="913ca5dd60daa75b3e89677ec833c168c06d91b320ced102fb6d02436107e48c")
    names=["S.P","S.C","J.prepared","E.prepared","A.C","J.published","E.published",
           "J.recovering","A.P","J.rolled_back.provided_exact_parent",
           "E.parent_restored.provided_exact_parent","J.rolled_back.already_parent",
           "E.parent_restored.already_parent"]
    assert names==d["normal_order"]
    primary=d["primary_interruptions"]
    check_trace(primary,[A,B,C,D,D,E,F,F,G,H,I,I,I,I],names)
    retry=[]
    for s,path in TABLE.items():
        assert path[0]==s and path[-1] in (A,B,C,I)
        for old,new in zip(path,path[1:]):
            assert new in TABLE and (new==old or HEIGHT[new]<HEIGHT[old])
        acts=[] if len(path)==1 else names[7:9]+["J.rolled_back.host_snapshot",
                                                 "E.parent_restored.host_snapshot"] if len(path)==5 else names[-2:]
        rows=d["interrupted_restarts"][s]
        check_trace(rows,path,acts)
        retry.extend(rows)
    assert len(primary)==83 and len(retry)==126
    counts=d["counts"]
    assert counts["total"]==counts["second_recovery_checks"]==len(primary+retry)==209
    for index,label in [(2,"before_restart"),(3,"temporary"),(4,"restored_by")]:
        assert Counter(x[index] for x in primary+retry)==counts[label]
    chain=d["same_directory_chain"]
    assert [r[2] for r in chain]==[E,G,G,H,H,I,I] and [r[3] for r in chain]==[1,1,2,2,3,3,4]
    for old,row in zip([E]+[x[2] for x in chain[:-1]],chain,strict=True):
        assert row[:3] in [t[:3] for t in d["interrupted_restarts"][old]]
    print(json.dumps(dict(receipt="matched",states=len(TABLE),independent_cuts=209,
                          consecutive_cuts=len(chain),filesystem_transactions_rerun=False),sort_keys=True))


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("disable optimization")
    main()
