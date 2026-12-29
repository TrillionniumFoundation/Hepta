"""Explicit common subexpression elimination on a total scalar HIA fragment.

Use --helper to request the private inline stage on an original pair.
Otherwise feed a single verified ordered or unordered v8 function.
Do not load any target in this command.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import inline
from inline import need, invoke, digest, order, verify_program, LIMIT, UPDATED, PURE, WORDS
from inline import assemble_program, encode
from certificate import trace

PLAN = "d31357288ee6cc69b758111144582230cc945761c830836107faa5bf4641854f"
CORE = "f7297c56dbfc815b010265cfafb8cf187ff7ecb906709ae2579522f17a8ff034"
EDITOR = "2a2088638d66c03a3875640df4bd62088154d13e267877f0c01eb459049118a9"


def build(compiler, path):
    raw = (HERE/"share.hepta").read_bytes()
    need(digest(raw)==PLAN and assemble_program(raw).sha256==CORE,"editor source")
    need(digest(compiler.read_bytes())==UPDATED,"compiler")
    status,body = invoke(compiler,raw)
    need(status==0 and digest(body)==EDITOR,"editor identity")
    with path.open("xb") as stream:
        stream.write(body)
    path.chmod(0o500)


def validate(obj):
    need(obj["schema"]=="hepta.hia.program.v8" and len(obj["functions"])==1,"single v8 function")
    f, = obj["functions"]
    need(1<=len(f["params"])<=6 and obj["exports"]==[f["name"]] and
         not f["effects"] and len(f["blocks"])==1,"single pure export")
    b, = f["blocks"]
    word = f["params"][0]["type"]
    need(word in WORDS and all(x["type"]==word for x in f["params"]) and
         b["params"]==f["params"] and f["returns"]==[word] and
         f["entry"]==b["id"] and b["term"]["op"]=="ret","word signature")
    need(1<=len(b["ops"])<=8192,"operation budget")
    for op in b["ops"]:
        need(op["op"] in PURE and not op["attrs"] and len(op["args"])==2 and
             len(op["out"])==1 and op["out"][0]["type"]==word,"total word operations")
    return word


def expected(obj):
    target = deepcopy(obj)
    f, = target["functions"]
    names = {a["name"]:a["name"] for a in f["params"]}
    seen = {}
    b, = f["blocks"]
    keep = []
    for row in b["ops"]:
        row["args"] = [names[x] for x in row["args"]]
        key = (row["op"],*row["args"])
        dst = row["out"][0]["name"]
        if key not in seen:
            keep.append(row)
            seen[key] = dst
        names[dst] = seen[key]
    b["ops"] = keep
    b["term"]["values"] = [names[b["term"]["values"][0]]]
    return target


def interned(obj):
    # No SSA spellings participate in expression equality. Leaf i is -1-i.
    signature,nodes,end = trace(obj)
    number = {}
    unique = []
    aliases = {}
    def target(i):
        return i if i<0 else aliases[i]
    for index,(op,word,a,b) in enumerate(nodes):
        key = (op,word,target(a),target(b))
        if key not in number:
            number[key] = len(unique)
            unique.append(key)
        aliases[index] = number[key]
    return len(nodes),(signature,unique,target(end))


def prove(original, candidate):
    before,left = interned(original)
    after,right = interned(candidate)
    need(left==right and before>=after==len(right[1]),"unequal expression graphs")
    return dict(before=before,after=after,eliminated=before-after,graph=digest(encode(left)))


def transform(compiler, editor, raw, helper=None, inliner=None, emit=True):
    need(0<len(raw)<=LIMIT and digest(compiler.read_bytes())==UPDATED,"source or compiler")
    staged = None
    if helper is not None:
        need(inliner is not None,"missing inliner")
        original,flat,wire,_,staged = inline.transform(compiler,inliner,raw,helper,False)
    else:
        original = flat = verify_program(raw)
        need(json.loads(raw)["schema"]=="hepta.hia.program.v8","v8 only")
        wire = order(flat.as_dict())
    obj = flat.as_dict()
    word = validate(obj)
    exact = expected(obj)
    required = order(exact)
    need(digest(editor.read_bytes())==EDITOR,"editor")
    status,body = invoke(editor,wire)
    need(status==0 and body==required,"different rewrite")
    candidate = verify_program(body)
    result = candidate.as_dict()
    need(result==exact and validate(result)==word,"candidate")
    proof = prove(original.as_dict(),result)
    image = None
    if emit:
        code,image = invoke(compiler,body)
        need(code==0 and image.startswith(b"\x7fELF"),"native emission refused")
    receipt = dict(schema="hepta.hia.share.v1",source=digest(raw),compiler=UPDATED,
                   editor=EDITOR,plan=PLAN,plan_core=CORE,inline=staged,word=word,
                   core=original.sha256,wire=digest(wire),proof=proof,
                   target=candidate.sha256,output=digest(body),
                   product=digest(image) if emit else None,executed=False)
    return original,candidate,body,image,receipt


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("compiler",type=Path)
    cli.add_argument("--helper")
    cli.add_argument("--format",choices=("core","object","receipt"),required=True)
    args = cli.parse_args()
    try:
        compiler = args.compiler.resolve(strict=True)
        raw = sys.stdin.buffer.read(LIMIT+1)
        with TemporaryDirectory() as tmp:
            editor = Path(tmp)/"share"
            inliner = Path(tmp)/"inline"
            build(compiler,editor)
            if args.helper is not None:
                inline.build(compiler,inliner)
            _,_,body,image,receipt = transform(compiler,editor,raw,args.helper,inliner,
                                                args.format!="core")
        sys.stdout.buffer.write({"core":body,"object":image,"receipt":encode(receipt)+b"\n"}[args.format])
    except (OSError,ValueError,KeyError,TypeError) as err:
        print("share refused",str(err)[:200],file=sys.stderr)
        raise SystemExit(2)


if __name__=="__main__":
    main()
