"""Inline an explicit private scalar helper, verify the exact edit, then emit.

The hosted checks define the admitted subset. No requested object is loaded.
The inliner consumes ordered Core, not a supplied substitution or span table.
"""
import argparse
from copy import deepcopy
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"frames"), str(Path.cwd())]
from fields import need, encode, verify_program, digest, invoke, FIRST, UPDATED
from certificate import certificate
from hepta.hia_agent_assembly import assemble_program

PLAN = "88df27ddea412f3c0edb4565af678d8213cfd373850a8110d15a1c974221df5e"
PLAN_CORE = "b3fffadeb544121ca38d6a6455ea17117a1b6299371682ab8c53fd2cec112441"
EDITOR = "aa3711b81803b8c38f960ad646e561bc9e67eb12d59e1b10b3bb21e9f410a529"
WORDS = {"u8":8, "u32":32, "u64":64, "usize":64}
PURE = {"int.add.wrap", "int.sub.wrap", "int.mul.wrap", "bit.xor", "bit.and", "bit.or"}
LIMIT = 1048576


def build(compiler, editor):
    src = (HERE/"inline.hepta").read_bytes()
    need(digest(src)==PLAN and assemble_program(src).sha256==PLAN_CORE, "editor Core")
    need(digest(compiler.read_bytes())==UPDATED, "compiler identity")
    rc, binary = invoke(compiler, src)
    need(not rc and digest(binary)==EDITOR, "editor image")
    with editor.open("xb") as file:
        file.write(binary)
    editor.chmod(0o500)


def order(obj):
    # Match the object member order produced by the HIA composite elaborator.
    def rows(xs):
        return [dict(name=x["name"], type=x["type"]) for x in xs]
    def fun(f):
        b = f["blocks"][0]
        ops = [dict(op=o["op"], args=o["args"], out=rows(o["out"]), attrs=o["attrs"])
               for o in b["ops"]]
        term = dict(op="ret", values=b["term"]["values"])
        block = dict(id=b["id"],params=rows(b["params"]),ops=ops,term=term)
        return dict(name=f["name"], params=rows(f["params"]), returns=f["returns"],
                    effects=f["effects"], entry=f["entry"], blocks=[block])
    result = dict(schema=obj["schema"], module=obj["module"], exports=obj["exports"],
                  functions=[fun(f) for f in obj["functions"]])
    need(result==obj,"unexpected Core fields")
    wire = encode(result)
    need(len(wire)<=LIMIT and b"\\" not in wire, "wire budget or escapes")
    return wire


def shape(obj, helper):
    need(obj["schema"]=="hepta.hia.program.v8" and len(obj["functions"])==2,
         "two v8 functions")
    f, g = obj["functions"]
    need(f["name"]==helper and g["name"]!=helper and obj["exports"]==[g["name"]],
         "named private helper first, single exported caller second")
    need(2<=len(f["params"])<=512 and 1<=len(g["params"])<=6, "argument counts")
    word = f["params"][0]["type"]
    need(word in WORDS, "unsigned word")
    calls = 0
    for fn in (f,g):
        need(not fn["effects"] and fn["returns"]==[word] and len(fn["blocks"])==1,
             "pure single-block scalar")
        block = fn["blocks"][0]
        need(block["params"]==fn["params"] and block["id"]==fn["entry"]
             and all(x["type"]==word for x in fn["params"]), "parameter agreement")
        need(block["term"]["op"]=="ret" and 1<=len(block["ops"])<=1024, "body")
        for op in block["ops"]:
            need(len(op["out"])==1 and op["out"][0]["type"]==word, "one word result")
            if op["op"]=="call":
                need(fn is g and op["attrs"]=={"function":helper}
                     and len(op["args"])==len(f["params"]), "direct calls only")
                calls += 1
            else:
                need(op["op"] in PURE and not op["attrs"] and len(op["args"])==2,
                     "total binary arithmetic only")
    need(1<=calls<=26, "site count")
    body = f["blocks"][0]
    last = body["ops"][-1]["out"][0]["name"]
    need(body["term"]["values"]==[last], "helper must return final result")
    return word, calls


def independent(obj):
    # Simultaneous substitution with fresh SSA names for each callsite.
    result = deepcopy(obj)
    helper, caller = result["functions"]
    old = helper["blocks"][0]
    final = old["term"]["values"][0]
    free = {arg["name"] for arg in caller["params"]}
    block = caller["blocks"][0]
    free.update(op["out"][0]["name"] for op in block["ops"])
    ops = []
    site = 0
    for use in block["ops"]:
        if use["op"]!="call":
            ops.append(use)
            continue
        prefix = "i"+chr(97+site)+"_"
        names = {a["name"]:v for a,v in zip(helper["params"],use["args"],strict=True)}
        for expr in old["ops"]:
            new = deepcopy(expr)
            new["args"] = [names[key] for key in expr["args"]]
            name = expr["out"][0]["name"]
            newname = use["out"][0]["name"] if name==final else prefix+name
            if name!=final:
                need(newname not in free, "name collision")
                free.add(newname)
            names[name] = newname
            new["out"][0]["name"] = newname
            ops.append(new)
        site += 1
    block["ops"] = ops
    result["functions"] = [caller]
    return result


def transform(compiler, editor, raw, helper, emit=True):
    need(0<len(raw)<=LIMIT and digest(compiler.read_bytes())==UPDATED, "source or compiler")
    original = verify_program(raw)
    obj = original.as_dict()
    schema = json.loads(raw)["schema"]
    need(schema in {"hepta.hia.composite.v4","hepta.hia.program.v8"}, "v4 or v8")
    typ, sites = shape(obj, helper)
    wire = order(obj)
    if schema.endswith(".v4"):
        status, observed = invoke(compiler, FIRST+raw)
        need(not status and observed==wire, "v4 native elaboration required")
        wire = observed
    expected = independent(obj)
    exact = order(expected)
    need(digest(editor.read_bytes())==EDITOR, "known editor")
    code, body = invoke(editor, wire)
    need(not code and body==exact, "HIA substitution differs")
    target = verify_program(body)
    need(target.as_dict()==expected and original.as_dict()["exports"]==expected["exports"],
         "verified candidate")
    proof = certificate(obj, target.as_dict())
    image = None
    if emit:
        status, image = invoke(compiler, body)
        need(not status and image.startswith(b"\x7fELF"), "native emission refused")
    row = dict(schema="hepta.hia.private-inline.v1", source=digest(raw), kind=schema,
               core=original.sha256, wire=digest(wire), helper=helper,
               exports=obj["exports"], arity=len(obj["functions"][0]["params"]),
               sites=sites, word=typ, editor=EDITOR, compiler=UPDATED,
               plan=PLAN, plan_core=PLAN_CORE, proof=proof, output=digest(body), target=target.sha256,
               product=digest(image) if image else None, executed=False)
    return original, target, body, image, row


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("compiler",type=Path)
    ap.add_argument("--helper",required=True)
    ap.add_argument("--format",choices=["core","object","receipt"],required=True)
    args = ap.parse_args()
    try:
        compiler = args.compiler.resolve(strict=True)
        raw = sys.stdin.buffer.read(LIMIT+1)
        with TemporaryDirectory() as folder:
            editor = Path(folder)/"editor"
            build(compiler,editor)
            _, _, body, image, receipt = transform(compiler,editor,raw,args.helper,args.format!="core")
        sys.stdout.buffer.write({"core":body,"object":image,"receipt":encode(receipt)+b"\n"}[args.format])
    except (OSError, ValueError, TypeError, KeyError) as error:
        print("inline refused",str(error)[:200],file=sys.stderr)
        raise SystemExit(2)


if __name__=="__main__":
    main()
