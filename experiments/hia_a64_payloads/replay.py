"""Rebuild both Android CLI streams, including every role reply and linked scalar."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import device_trial as trial
from workload_cli import Work,cold,flow,canonical,pin,need,CLI
from struct import pack
import verify_cli as prior
import cross_cli as cross


def replay(root,compiler,objects,source):
    sys.path.insert(0,str(root))
    from plan import r
    before=r.inputs(root)
    basic=json.loads((source/"phone/results.json").read_bytes())
    linux=json.loads((source/"linux/cross.json").read_bytes())
    doc=json.loads((source/"full/results.json").read_bytes())
    data=(source/"full/inventory.json").read_bytes()
    s=cross.load(root)
    need(canonical(s.rows)==(CLI/"tasks.json").read_bytes() and
         canonical(s.docs)==(CLI/"subjects.json").read_bytes(),"same trial data")
    prior.verify(basic,s.rows,prior.table(s.rows,s.docs),s.docs)
    prior.verify_cross(linux,basic)
    need(len(doc["samples"])==len(basic["samples"])+1==235,"one additional linker build")
    prior.fresh(basic,dict(doc,samples=doc["samples"][:-1]))
    need(doc["sources"]==trial.sources() and pin(data)==trial.INVENTORY,"source pins")
    raw=compiler.read_bytes()
    need(pin(raw)==cross.M3,"independent compiler")
    with tempfile.TemporaryDirectory() as folder:
        original,external=cross.combined(s,Path(folder),raw,None)
        need(prior.same_cross(original)==prior.same_cross(linux),"reproduce cross identities")
        products=cross.replay(s,basic,external)
    w=Work(root,objects)
    need(canonical(w.inventory)==data and doc["inventory"]==pin(data),"new inventory")
    files,outputs=w.recipe()
    need(pin(files["driver"])==trial.DRIVER,"test commands")
    with tempfile.TemporaryDirectory() as folder:
        built,external=cross.combined(w.s,Path(folder),raw,products)
        need(built["calls"]==dict(linux["calls"],**{"x86-cross":80}),"same builds plus linker")
    image,text=w.s.images["stage3"]
    stream=cold.HEADER+b"".join(text+pack("<3Q",len(image),item["elapsed_ns"],0)+text+image
                                for item in doc["generations"])+image
    need(cold.parse(stream)==(image,doc["generations"]) and pin(stream)==doc["device"]["stdout_sha256"]
         and len(stream)==doc["device"]["stdout_bytes"],"bootstrap")
    body=w.rebuild(doc,external)
    need(len(body)==doc["suite"]["stream_bytes"] and pin(body)==doc["suite"]["stream_sha256"],"whole stream")
    events,actual=w.verify(body)
    need(actual==products and all(doc[k]==v for k,v in w.report(files,events,actual).items()),"all responses")
    need(doc["device"]["pin_rechecked"] and doc["device"]["cleanup_confirmed"] and
         not Path(folder).exists() and compiler.read_bytes()==raw and r.inputs(root)==before,"output custody")
    print("verified bootstrap and both native suites",len(stream),basic["suite"]["stream_bytes"],len(body))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ("root","compiler","objects","source"):
        parser.add_argument("--"+k,type=Path,required=True)
    replay(*(v.resolve() for v in vars(parser.parse_args()).values()))
