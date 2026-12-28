"""Exercise the same generic plan on count_tokens and lex_assembly."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from shared import env,digest,require,body


def audit(tmp,repo):
    env.snapshot(tmp)
    from wide import WordPlan
    from emulate import Machine
    import pack
    sys.path.insert(0,str(env.LEX))
    import verify as lexer
    p,src=env.lex.program(repo)
    require(p.sha256==env.lex.CORE and digest(src)==env.lex.SOURCE,"unexpected bootstrap")
    output={}
    for key in ("lex_assembly","count_tokens"):
        obj,meta=WordPlan(p,key).build("subject")
        text=body(obj,"subject")
        output[key]=dict(meta,bytes=len(text),object_sha256=digest(obj),text_sha256=digest(text))
        if key=="lex_assembly":
            guards,edge,check=lexer.validate({"plan":lexer.Arm(text)})
            result=lexer.corpus(check)
            original=json.loads((env.LEX/"results/verified.json").read_bytes())["results"]
            require(result==original,"different lexical rows")
            output[key].update(guards=guards["plan"],edge=edge,results=result)
        else:
            peer=Machine(text)
            output[key]["guards"]=peer.guards()
            records,_=pack.materialize(env.HERE.parents[1],verify=False)
            for i,(data,n) in enumerate(records):
                require(peer.call(data,i%2)==n,"count mismatch")
                peer.preserved()
            output[key].update(files=len(records),tokens=sum(n for _,n in records))
    return output


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--hepta",type=Path,default=env.HERE.parents[1])
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(audit(Path(tmp),p.parse_args().hepta),indent=2,sort_keys=True))
