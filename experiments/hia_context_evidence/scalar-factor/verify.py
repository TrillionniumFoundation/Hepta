"""Build hand-proposed equivalent source variants and require proof against both Cores."""
import argparse, json, sys, base64, zlib, runpy
from pathlib import Path
from hashlib import sha256
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
PIN="102ac8db48045565d0b8512f4b9600ae3a743f296c4cbe9c72762dfcd27b699f"
def campaign(args):
    sys.path.insert(0,str(BASE/"scalar-fallback"))
    import audit
    first,_,reference,_,tools=audit.initialize(args)
    root=args.checkout.resolve(strict=True)
    sys.path[:0]=[str(BASE/"scalar-simplify"),str(root)]
    import allocate,scalar,simplify,prove,bv,crosscheck,arithmetic
    scalar.clean(root)
    scalar.check_inventory()
    assert scalar.tools()==tools["primary"]
    previous=(BASE/"scalar-fallback/fallback.json").read_bytes()
    assert audit.digest(previous)==PIN
    old={r["name"]:r for r in json.loads(previous)["cases"]}
    results=[]
    for path in sorted((HERE/"source").glob("*.hepta")):
        name=path.stem
        print("checking",name,file=sys.stderr,flush=True)
        initial=first[name]
        target=path.read_bytes()
        original,a=simplify.read_program(initial["source"].encode())
        assert original.canonical_bytes==initial["canonical_core"].encode()
        candidate,b=simplify.read_program(target)
        assert audit.signature(a)==audit.signature(b)
        arity,p=arithmetic.source(initial)
        n,q=arithmetic.source(dict(case=name,source=target.decode()))
        assert arity==n and p.bits==q.bits==64 and p.terms==q.terms
        plan=allocate.propose(candidate,source_order=True)
        data,obj,image,_=scalar.build(candidate,plan)
        body=bytes.fromhex(data["text_hex"])
        assert scalar.pack(candidate,body)==obj and scalar.link(obj)==image
        assert crosscheck.section(obj,1,name)[0]==crosscheck.section(image,3,name)[0]==body
        proof=prove.prove(original,obj,image)[0]
        assert proof["image_binding"]==data["proof"]["image_binding"]
        poly=arithmetic.prove(body,n,p)
        lines=crosscheck.disassemble(body)
        assert poly["instructions"]==proof["instructions"]==lines and not poly["low_precision_steps"]
        original_check=bv.audit(a,body,lines)
        new_check=bv.audit(b,body,lines)
        for evidence in (proof,data["proof"]):
            assert [c["result"] for c in evidence["checks"]]==["sat"]+["unsat"]*4
        refs={k:reference[name][k]["body_bytes"] for k in ["rust","cpp"]}
        print(name,old[name]["selected_bytes"],len(body),refs,file=sys.stderr,flush=True)
        results.append(dict(name=name,source=target.decode(),initial_core=original.sha256,
                  candidate_core=candidate.sha256,plan=plan,assessment=data,prior_bytes=old[name]["selected_bytes"],
                  text_bytes=len(body),reference_bytes=refs,original_proof=proof,object_hex=obj.hex(),
                  image_zlib_base64=base64.b64encode(zlib.compress(image,9)).decode(),
                  original_check=original_check,candidate_check=new_check))
    assert len(results)==9
    scalar.check_inventory()
    scalar.clean(root)
    return dict(schema="hia.scalar-factor.v1",prior=PIN,baseline=audit.PINS,tools=tools,
                checkout=scalar.FROZEN,cases=results,executed=False,runtime_authority=False)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkout",required=True,type=Path)
    p.add_argument("--solver-dir",type=Path)
    p.add_argument("--cvc5-dir",type=Path)
    print(json.dumps(campaign(p.parse_args()),sort_keys=True,indent=2))
