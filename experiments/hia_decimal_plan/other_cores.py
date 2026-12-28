"""Apply the unchanged plan to two independently verified bootstrap entries."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths import HERE,env,body,digest,require


def audit(tmp,repo):
    env.snapshot(tmp)
    sys.path.insert(0,str(env.LEX))
    import verify as lexer
    from register_core import Plan
    from emulate import Machine
    import pack
    p,src=env.lex.program(repo)
    require(p.sha256==env.lex.CORE and digest(src)==env.lex.SOURCE,"changed bootstrap")
    data={}
    for name in ("lex_assembly","count_tokens"):
        obj,info=Plan(p,name).build("trial")
        text=body(obj,"trial")
        data[name]=dict(info,bytes=len(text),object_sha256=digest(obj),text_sha256=digest(text))
        if name=="count_tokens":
            peer=Machine(text)
            data[name]["guards"]=peer.guards()
            records,_=pack.materialize(HERE.parents[1],verify=False)
            for i,(source,n) in enumerate(records):
                require(peer.call(source,i%2)==n,"count mismatch")
                peer.preserved()
            data[name]["files"]=len(records)
            data[name]["tokens"]=sum(n for _,n in records)
        else:
            guards,edge,check=lexer.validate({"trial":lexer.Arm(text)})
            results=lexer.corpus(check)
            original=json.loads((env.LEX/"results/verified.json").read_bytes())["results"]
            require(results==original,"different output")
            data[name].update(guards=guards["trial"],edge=edge,results=results)
    return data


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--hepta",type=Path,default=HERE.parents[1])
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(audit(Path(tmp),p.parse_args().hepta),indent=2,sort_keys=True))
