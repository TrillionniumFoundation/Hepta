"""Replay generated range-disagreement formulas through a separate Z3 process."""
from argparse import ArgumentParser
from pathlib import Path
import json
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from location import HERE,env,require,digest
from verify_words import programs
import cursor


def audit(tmp,repo,z3,export):
    env.snapshot(tmp)
    from ranges import Certificate
    from register_core import Plan
    ref=json.loads((HERE/"results/verified.json").read_bytes())["certificates"]
    result={}
    for key,core in (("hia_bound",programs(repo)["hia_stream"]),("hia_cursor",cursor.program(repo))):
        cert=Certificate(Plan(core,"decimal_batch"))
        proof=cert.check()
        require(proof==ref[key],"different verification queries")
        files={}
        for i,(query,item) in enumerate(zip(cert.smt2,proof["queries"],strict=True)):
            name=f"{key}-{i:02}.smt2"
            require(digest(query)==item["sha256"],"formula drift")
            replay=subprocess.run([z3,"-in","-smt2"],input=query,capture_output=True,timeout=20)
            require(replay.returncode==0 and replay.stdout.strip()==b"unsat" and not replay.stderr, f"failed {name} {replay.stdout} {replay.stderr}")
            if export:
                with (export/name).open("xb") as f:
                    f.write(query)
            files[name]=item["sha256"]
        result[key]=dict(unsat=len(files),manifest=digest(json.dumps(files,sort_keys=True).encode()))
    result["solver"]=subprocess.check_output([z3,"-version"],text=True).strip()
    return result


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--hepta",type=Path,default=HERE.parents[1])
    p.add_argument("--z3",default="z3")
    p.add_argument("--export",type=Path)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(audit(Path(tmp),args.hepta,args.z3,args.export),sort_keys=True,indent=2))
