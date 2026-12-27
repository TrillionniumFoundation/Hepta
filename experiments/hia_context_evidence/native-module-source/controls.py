"""Offline negative controls; each mutation touches only a temporary copy."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent


def check(args):
    outcomes={}
    with tempfile.TemporaryDirectory(dir=HERE) as work:
        dest=Path(work)
        for name in ("reconcile_source.py","graph_check.py","run_source.py","samples.py","source.hepta",
                     "inputs.json","graph.json","vm.json","controlled.json"):
            shutil.copyfile(HERE/name,dest/name)
        shutil.copytree(HERE/"fixtures",dest/"fixtures")
        def run():
            return subprocess.run([sys.executable,"-I","-S","-B",str(dest/"reconcile_source.py"),
                                  "--pair-dir",str(args.pair_dir.resolve()),"--frame-dir",str(args.frame_dir.resolve())],
                                  capture_output=True,timeout=10)
        clean=run()
        if clean.returncode or clean.stderr or clean.stdout!=(HERE/"reconciled.json").read_bytes():
            raise RuntimeError("baseline")
        def bad(label,filename,observed,reason):
            path=dest/filename
            raw=path.read_bytes()
            path.write_bytes(observed)
            result=run()
            path.write_bytes(raw)
            if result.returncode!=1 or result.stdout or result.stderr.splitlines()[-1]!=b"ValueError: "+reason.encode():
                raise RuntimeError(label)
            outcomes[label]=reason
        def edit(label,filename,index,keys,change,reason):
            doc=json.loads((HERE/filename).read_bytes())
            row=doc["records"][index]
            for key in keys[:-1]:
                row=row[key]
            key=keys[-1]
            row[key]=change(row[key])
            if "status_counts" in doc:
                doc["status_counts"]={int(k):n for k,n in doc["status_counts"].items()}
            bad(label,filename,(json.dumps(doc,indent=2,sort_keys=True)+"\n").encode(),reason)
        def flip(text):
            return ("a" if text[0]!="a" else "b")+text[1:]
        file="fixtures/launch.app.hepta"
        bad("changed_source",file,(HERE/file).read_bytes().replace(b"const 30",b"const 31"),"source identity")
        edit("bad_graph_wire","graph.json",0,["graph_input_sha256"],flip,"graph input")
        edit("bad_graph_target","graph.json",0,["graph_output_sha256"],flip,"graph target indexes")
        edit("graph_only_accept","graph.json",-1,["admitted"],lambda x:True,"wrong admission")
        edit("semantic_drift","graph.json",7,["linked_core_sha256"],flip,"distinct complete programs")
        edit("leaked_owner","vm.json",0,["resources","live_owners"],lambda x:1,"VM ownership")
        edit("damaged_frame","controlled.json",0,["frames_hex"],lambda s:s[:32]+flip(s[32:]),"header")
        edit("stale_child","controlled.json",3,["child","stdout_sha256"],flip,"child reconstruction")
        edit("written_on_refusal","controlled.json",-1,["output_sha256",1],flip,"child reconstruction")
        edit("unterminated","controlled.json",1,["child","termination_confirmed"],lambda x:False,"child reconstruction")
    return dict(clean=True,rejections=outcomes,generated_target_invoked=False)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pair-dir",type=Path,default=HERE.parent/"native-link-pair")
    p.add_argument("--frame-dir",type=Path,default=HERE.parent/"native-module-frame")
    print(json.dumps(check(p.parse_args()),indent=2,sort_keys=True))
