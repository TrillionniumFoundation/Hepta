"""Reproduce the two inlining limits and run fixed products in a differential test."""
from copy import deepcopy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import json

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from share import build, transform, inline, prove, digest, encode, need, invoke, UPDATED, EDITOR
from inline import order, independent, verify_program, WORDS
from cases import example
from runs import link, samples, execute_program, oracle


def run(compiler):
    rows = []
    with TemporaryDirectory() as tmp:
        il = Path(tmp)/"inline"
        ed = Path(tmp)/"share"
        build(compiler,ed)
        inline.build(compiler,il)
        for word,bits in WORDS.items():
            for n,m in ((4,3),(17,26),(512,2),(512,8),(256,16)):
                for distinct in (False,True):
                    raw = example(n,word,False,m,distinct)
                    older,newer,body,product,row = transform(compiler,ed,raw,"combine",il)
                    plain = order(independent(older.as_dict()))
                    need(digest(plain)==row["wire"],"inliner")
                    old_code,old_product = invoke(compiler,plain)
                    if n*m==4096:
                        need(old_code==2 and not old_product,"previous limit")
                    if m==2:
                        need(old_code==0 and old_product==product and plain==body,
                             "distinct program shouldn't change")
                    before = (n-1)*m+(m-1)+(n-2 if distinct else 0)
                    need(before==row["proof"]["before"],"original count")
                    need(row["proof"]["eliminated"]==(m-2)*(n-1),"reuse count")
                    need(invoke(ed,body)==(0,body),"fixed point")
                    refs = []
                    with TemporaryDirectory() as folder:
                        fn = link(Path(folder),product,word)
                        for x,y in samples(bits):
                            a = execute_program(older,"reduce_inputs",[x,y])
                            b = execute_program(newer,"reduce_inputs",[x,y])
                            ref = oracle(n,bits,x,y,m,distinct)
                            need(a["status"]==b["status"]=="returned" and
                                 list(a["values"])==list(b["values"])==[fn(x,y)]==[ref],
                                 "execution")
                            refs.append(ref)
                    rows.append(dict(word=word,width=n,calls=m,distinct=distinct,
                                     source=row["source"],inline=row["wire"],output=row["output"],
                                     old_code=old_code,product=row["product"],bytes=len(product),
                                     results=digest(encode(refs)),**row["proof"]))
                    print("completed",len(rows),file=sys.stderr,flush=True)
    return dict(schema="hepta.hia.share.cases.v1",cases=len(rows),driver=digest(Path(__file__).read_bytes()),
                compiler=UPDATED,editor=EDITOR,products=len({r["product"] for r in rows}),
                native=len(rows)*8,interpreter=len(rows)*16,
                previously_refused=sum(r["old_code"]==2 for r in rows),
                before=sum(r["before"] for r in rows),after=sum(r["after"] for r in rows),rows=rows)


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
