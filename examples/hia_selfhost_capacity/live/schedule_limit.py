"""Topological scheduling at the 8192 operation boundary on one fixed reduction."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from schedule_runs import case, build, need, digest, refusal, packet, invoke, registers, UPDATED
from pressure_limit import make


def run(compiler):
    raw = make(8192,"u64",True)
    over = make(8193,"u64",True)
    _,_,wire = registers.prepare(raw)
    ids = [0]
    for i in range(1,4096):
        ids.extend([i,4095+i])
    ids.append(8191)
    need(len(ids)==8192,"order length")
    refusal(lambda: registers.prepare(over),"operation budget")
    with TemporaryDirectory() as td:
        tools = Path(td)
        build(compiler,tools)
        # A late duplicate, a dependency violation at the last reduction,
        # an out-of-bounds final ordinal and an excessive count.
        invalid = [ids[:-1]+[0],ids[:-2]+ids[-2:][::-1],ids[:-1]+[8192],ids+[8192]]
        for bad in invalid:
            rc,out = invoke(tools/"schedule",packet(bad,wire))
            need(rc==2 and not out,"decline")
        trial = case(compiler,tools,raw,ids,"interleaved")
        need(trial["before"][:2]==(4097,32720) and trial["after"][:2]==(4,0),"pressure")
    return dict(schema="hepta.hia.schedule.limit.v1",driver=digest(Path(__file__).read_bytes()),
                compiler=UPDATED,word="u64",summary=trial,packet_bytes=len(packet(ids,wire)),
                native_refusals=len(invalid),oversize=digest(over),machine_calls=16,model_calls=16)


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve(strict=True)),indent=2,sort_keys=True))
