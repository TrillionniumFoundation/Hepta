"""Follow-up trial on a disclosed, selected sample. Uses the same fixed runner and all 47 functions."""
import argparse, json, sys, importlib.util, base64, zlib
from hashlib import sha256
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
BENCH=BASE/"scalar-feedback/bench.py"
PIN="1ec3b4c4c0b30a3615d74f28ba4349d8bcd12054a44d426d8f86a5c481aa65c5"
assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
assert sha256(BENCH.read_bytes()).hexdigest()=="8969633e06758a12365cacff3622cba16171e3ab66acccaee798079126192739"
spec=importlib.util.spec_from_file_location("bench",BENCH)
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
prior=m.prepare

def install(mode):
    assert mode in ("prior","compilers")
    data=(HERE/"proofs.json").read_bytes()
    assert m.digest(data)==PIN
    changes={r["name"]:r for r in json.loads(data)["cases"]}
    assert len(changes)==9
    def prepare(lanes):
        pre,proof,totals=prior(lanes)
        import arithmetic
        initial={x["case"]:x for x in json.loads(m.core.SOURCE.read_bytes())["cases"] if x["mode"]=="automatic"}
        assert set(changes)<=set(initial)
        for p in proof:
            name=p["name"]
            prev=p["functions"]["hia"]
            if name in changes:
                change=changes[name]
                assert (HERE/"source"/(name+".hepta")).read_text()==change["source"]
                a=change["assessment"]
                body=bytes.fromhex(a["text_hex"])
                assert change["text_bytes"]==len(body) and change["prior_bytes"]==len(bytes.fromhex(prev["body_hex"]))
                old=change["original_proof"]
                assert old["core_sha256"]==change["initial_core"]==p["canonical_core_sha256"]
                assert a["proof"]["core_sha256"]==change["candidate_core"]
                assert a["proof"]["image_binding"]==old["image_binding"]
                bind=old["image_binding"]
                img=zlib.decompress(base64.b64decode(change["image_zlib_base64"],validate=True))
                i=bind["linked_text_file_offset"]
                assert img[i:i+len(body)]==body and bind["final_image_sha256"]==m.digest(img)
                assert bind["linked_text_sha256"]==m.digest(body) and bind["entry_symbol"]==name
                assert not bind["relocations"] and not bind["dynamic_imports"]
                assert bind["object_sha256"]==m.digest(bytes.fromhex(change["object_hex"]))
                for r in (a["proof"],old):
                    assert [q["result"] for q in r["checks"]]==["sat"]+["unsat"]*4
                for r in (change["original_check"],change["candidate_check"]):
                    assert r["cvc5_direct"]==r["cvc5_text"]==r["z3_text"]=="unsat"
                    assert r["smt2_sha256"]==m.digest(r["smt2"].encode()) and r["source_and_machine_ast_equal_to_query"]
                arity,poly=arithmetic.source(initial[name])
                assert arity==p["arguments"] and arithmetic.prove(body,arity,poly)["instructions"]==old["instructions"]
                p["functions"]["hia"]=dict(body_hex=body.hex())
            if mode=="prior":
                p["functions"]["prior"]=prev
        m.core.LANG=["hia","prior","rust"] if mode=="prior" else ["hia","rust","cpp"]
        return pre,proof,totals
    m.prepare=prepare

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("prior","compilers"))
    p.add_argument("lanes",type=int,choices=(1,8))
    p.add_argument("cpus",type=int,nargs=2)
    a=p.parse_args()
    install(a.mode)
    r=m.run(a.cpus,a.lanes)
    r.update(schema="hia.u64.factor-feedback.v1",mode=a.mode,columns=m.core.LANG,
             alternative=PIN,wrapper=m.digest(Path(__file__).read_bytes()))
    print(json.dumps(r,sort_keys=True,separators=(",",":")))
