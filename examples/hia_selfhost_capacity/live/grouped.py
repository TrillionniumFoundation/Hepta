"""An explicit v4 record specialization for the live scalar fragment.

Admit the complete source, require one-to-one pack and unpack chains,
then check an HIA edit against both the expanded AST and the evaluation
trace. No candidate object is loaded by this command.
"""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from inline import (LIMIT, UPDATED, PURE, digest, need, invoke, encode, verify_program,
                    shape, order, independent, assemble_program, certificate)

PLAN = "020840c75ebfa6c1ec665db1e0597d9cf4a49073ec49130c094a55165aa7e5f8"
PLAN_CORE = "a6daf7154cf06fa41a24fdf24e4a2b3b28261e9558bdf80737ca2f9b451110b6"
EDITOR = "90eab1e11d641871e0648eb808df563f9adaa2f6cfd83be7f83abfc50cf556d6"


def source():
    parent = (HERE/"inline.hepta").read_bytes()
    read = parent[parent.index(b"fn find("):parent.index(b"# Record only")]
    substitute = parent[parent.index(b"fn equal("):]
    return (HERE/"grouped.hia.inc").read_bytes()+read+substitute


def build(compiler, editor):
    raw = source()
    need(digest(raw)==PLAN and assemble_program(raw).sha256==PLAN_CORE,"record editor source")
    need(digest(compiler.read_bytes())==UPDATED,"compiler")
    rc,data = invoke(compiler,raw)
    need(not rc and digest(data)==EDITOR,"record editor identity")
    with editor.open("xb") as handle:
        handle.write(data)
    editor.chmod(0o500)


def packed(doc):
    # Reorder object members only. Preserve names, instructions, operand
    # order, declarations, source types and original call sites.
    def rows(a):
        return [dict(name=r["name"],type=r["type"]) for r in a]
    def function(f):
        b, = f["blocks"]
        ops = [dict(op=o["op"],args=o["args"],out=rows(o["out"]),attrs=o["attrs"])
               for o in b["ops"]]
        block = dict(id=b["id"],params=rows(b["params"]),ops=ops,
                     term=dict(op=b["term"]["op"],values=b["term"]["values"]))
        return dict(name=f["name"],params=rows(f["params"]),returns=f["returns"],
                    effects=f["effects"],entry=f["entry"],blocks=[block])
    wire = encode(dict(schema=doc["schema"],module=doc["module"],types=doc["types"],
                       functions=[function(f) for f in doc["functions"]]))
    need(json.loads(wire)==doc and len(wire)<=1048576 and b"\\" not in wire,"ordered v4 only")
    return wire


def groups(doc, helper, width, word):
    need(doc["schema"]=="hepta.hia.composite.v4" and len(doc["functions"])==2,"v4 pair")
    f,g = doc["functions"]
    need(f["name"]==helper and len(f["blocks"])==len(g["blocks"])==1,"private first")
    records = {t["name"]:t for t in doc["types"]}
    need(len(records)==len(doc["types"]) and all(t["kind"]=="record" and not t["params"]
                                                for t in records.values()),"flat records")
    slots = len(f["params"])
    need(1<=slots<=8,"record count")
    inner = f["blocks"][0]["ops"]
    caller = g["blocks"][0]["ops"]
    calls = [i for i,v in enumerate(caller) if v["op"]=="call"]
    need(len(calls)==1 and calls[0]>=slots and len(inner)>slots,"one record call")
    pos, = calls
    call = caller[pos]
    need(call["attrs"]=={"function":helper} and len(call["args"])==slots,"direct call")
    count = 0
    for param,unpack,make,actual in zip(f["params"],inner[:slots],caller[pos-slots:pos],
                                        call["args"],strict=True):
        typ = param["type"]
        need(typ in records,"nominal formal")
        fields = records[typ]["fields"]
        need(1<=len(fields)<=64 and all(x["type"]==word for x in fields),"flat word fields")
        need(unpack["op"]=="record.unpack" and unpack["args"]==[param["name"]]
             and not unpack["attrs"] and len(unpack["out"])==len(fields)
             and all(x["type"]==word for x in unpack["out"]),"unpack in formal order")
        need(make["op"]=="record.make" and len(make["args"])==len(fields)
             and not make["attrs"] and make["out"]==[{"name":actual,"type":typ}],
             "make in call order")
        count += len(fields)
    need(count==width,"flattening arity")
    for op in inner[slots:]+caller[:pos-slots]+caller[pos+1:]:
        need(op["op"] in PURE and not op["attrs"] and len(op["args"])==2 and
             len(op["out"])==1 and op["out"][0]["type"]==word,"plain word operation")
    return slots


def transform(compiler, editor, raw, helper, emit=True):
    need(0<len(raw)<=LIMIT and digest(compiler.read_bytes())==UPDATED, "source or compiler")
    original = verify_program(raw)
    obj = original.as_dict()
    word, sites = shape(obj,helper)
    doc = json.loads(raw)
    width = len(obj["functions"][0]["params"])
    slots = groups(doc,helper,width,word)
    wire = packed(doc)
    expected = independent(obj)
    exact = order(expected)
    need(digest(editor.read_bytes())==EDITOR,"editor")
    status,body = invoke(editor,wire)
    need(not status and body==exact,"record rewrite")
    target = verify_program(body)
    need(target.as_dict()==expected,"candidate admission")
    trace = certificate(obj,target.as_dict())
    image = None
    if emit:
        code,image = invoke(compiler,body)
        need(code==0 and image.startswith(b"\x7fELF"),"object refused")
    receipt = dict(schema="hepta.hia.grouped-inline.v1",source=digest(raw),wire=digest(wire),
                   compiler=UPDATED,editor=EDITOR,plan=PLAN,plan_core=PLAN_CORE,helper=helper,
                   groups=slots,width=width,word=word,sites=sites,exports=obj["exports"],
                   core=original.sha256,proof=trace,target=target.sha256,output=digest(body),
                   product=digest(image) if image else None,executed=False)
    return original,target,body,image,receipt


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
        print("record inline refused",str(error)[:200],file=sys.stderr)
        raise SystemExit(2)


if __name__=="__main__":
    main()
