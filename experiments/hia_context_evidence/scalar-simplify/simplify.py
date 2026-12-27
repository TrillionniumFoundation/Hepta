"""Independent, opt-in HIA source proposal and static translation validation."""
import argparse
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import zlib

HERE = Path(__file__).resolve().parent
GEN = HERE.parent/"scalar-general"
CMP = HERE.parent/"scalar-compare"
PINS = {
    "scalar-general/campaign.json":"03e60ac1a8361910850557dbbcacb89f98438e2769e1b5fb7e9d2dac91b901be",
    "scalar-general/scalar.py":"34a67cf5a4e8eef2bde1f1d8a5a24242c523b39f239c68a954b1b89f26a1896a",
    "scalar-general/allocate.py":"c0478d5cd23b5d74a4d2efa3f10e6568fc2432bb4d80929a4166b563d94b15d0",
    "scalar-general/prove.py":"1ac94abefa7f1c3cd38ce1df4ac5db65e71bf229ee89971ee2946c3b10d46a72",
    "scalar-general/crosscheck.py":"b0b335a456f45cccb3becba6b4374600061ae68af7dd6a7c5f5931d5da953a8e",
    "scalar-compare/comparison.json":"bb545accdc9c5d525319a3eb15b7fed1fc9d32bf1374ed79849f68d0f8ed42ce",
    "scalar-compare/machine.py":"985d120aca6f5101c0978220fd3fc6b3439cbbd1ffa62a4c3932a93d2341e754",
    "scalar-compare/arithmetic.py":"6cb2a4532f6a02a25cbeddfdae56bfe9c6f47718bb86d5ce31200c599c3559be",
    "scalar-compare/references.py":"b739e230e8d11bf30c6b24d4e437aef1f54efbfc40376ff8e7c562e808c088f5",
}


def check(ok,msg):
    if not ok:
        raise ValueError(msg)


def digest(data):
    return sha256(data).hexdigest()


def frozen():
    for path,pin in PINS.items():
        check(digest((HERE.parent/path).read_bytes())==pin,"frozen dependency differs: "+path)


def read_program(raw):
    """Require the intersection of both retained source parsers."""
    from hepta.hia_agent_assembly import assemble_program
    import allocate,crosscheck
    p = assemble_program(raw)
    allocate.graph(p)
    doc = crosscheck.read_source(raw.decode("ascii"))
    check(json.dumps(doc,sort_keys=True,separators=(",",":")).encode()==p.canonical_bytes,"parser disagreement")
    return p,doc


def draft(raw):
    import rewrite
    p,doc = read_program(raw)
    candidate,plan,search = rewrite.propose(raw)
    return {"schema":"hia.external.simplify-proposal.v1","original_source_sha256":digest(raw),
            "original_core_sha256":p.sha256,"function":doc["module"],"candidate":candidate.decode(),
            "plan":plan,"search":search,"approved":False}


def validate(raw, proposal):
    """Every chosen pair must pass the original ELF checks with BOTH source programs."""
    import allocate,arithmetic,scalar,prove,crosscheck,cvc5
    p,old = read_program(raw)
    name = old["module"]
    check(proposal["schema"]=="hia.external.simplify-proposal.v1" and proposal["function"]==name
          and digest(raw)==proposal["original_source_sha256"] and p.sha256==proposal["original_core_sha256"]
          and proposal["approved"] is False,"proposal binding")
    candidate = proposal["candidate"].encode("ascii")
    q,new = read_program(candidate)
    a,b = old["functions"][0],new["functions"][0]
    check(new["module"]==name and old["schema"]==new["schema"] and a["params"]==b["params"]
          and a["returns"]==b["returns"] and a["effects"]==b["effects"],"function ABI changed")
    baseline,_ = allocate.emit(p,allocate.propose(p))
    text,peak = allocate.emit(q,proposal["plan"])
    check(len(text)<len(baseline) or (raw==candidate and baseline==text),"no strict static reduction")
    arity,expected = arithmetic.source({"case":name,"source":raw.decode()})
    n,altered = arithmetic.source({"case":name,"source":candidate.decode()})
    check(n==arity and expected.terms==altered.terms,"different source polynomial")
    polynomial = arithmetic.prove(text,arity,expected)
    row,obj,image,_ = scalar.build(q,proposal["plan"])
    check(peak==row["peak_live_registers"] and row["text_hex"]==text.hex(),"non-repeatable encoding")
    check(scalar.pack(q,text)==obj and scalar.link(obj)==image,"non-repeatable object or final ELF")
    candidate_proof = row["proof"]
    original_proof = prove.prove(p,obj,image)[0] if raw!=candidate else candidate_proof
    check(candidate_proof["image_binding"]==original_proof["image_binding"],"ELF bindings differ")
    linked,_,_ = crosscheck.section(image,3,name)
    check(crosscheck.section(obj,1,name)[0]==text==linked,"independent ELF extraction")
    lines = crosscheck.disassemble(linked)
    check(lines==polynomial["instructions"]==original_proof["instructions"]==candidate_proof["instructions"],
          "decoder disagreement")
    # No exception here is treated as success. Unknown, timeout or SAT rejects the supplied proposal.
    check(crosscheck.compare(cvc5,old,lines)=="unsat","different original source return")
    if candidate!=raw:
        check(crosscheck.compare(cvc5,new,lines)=="unsat","different proposed source return")
    return {"name":name,"changed":raw!=candidate,"input_bytes":len(baseline),"selected_bytes":len(text),
            "source_sha256":digest(raw),"selected_source_sha256":digest(candidate),
            "source":candidate.decode(),"plan":proposal["plan"],"source_polynomial":expected.record(),
            "candidate_assessment":row,"original_core_proof":original_proof,
            "cvc5_original_vs_final":"unsat","cvc5_selected_vs_final":"unsat",
            "object_hex":obj.hex(),"image_zlib_base64":base64.b64encode(zlib.compress(image,9)).decode()}


def held_case(raw, proposal):
    """Identify a specific earlier, inconclusive extra arithmetic query."""
    import allocate
    text = proposal["candidate"].encode()
    q,_ = read_program(text)
    code,_ = allocate.emit(q,proposal["plan"])
    return {"name":proposal["function"],"source_sha256":digest(raw),"draft_sha256":digest(text),
            "draft_text_sha256":digest(code),"draft_bytes":len(code),
            "obligation":"cvc5_original_vs_draft_text","outcome":"inconclusive","accepted":False}


def prior(raw):
    import allocate
    p,doc = read_program(raw)
    return {"schema":"hia.external.simplify-proposal.v1","original_source_sha256":digest(raw),
            "original_core_sha256":p.sha256,"function":doc["module"],"candidate":raw.decode(),
            "plan":allocate.propose(p),"approved":False}


def negative_controls(cases):
    import allocate,crosscheck,cvc5,prove,scalar
    from copy import deepcopy
    records = []
    def reject(name,fn,reason):
        try:
            fn()
        except ValueError as failure:
            check(str(failure)==reason,"unexpected negative control reason")
            records.append(dict(name=name,refused=reason))
        else:
            raise ValueError("control accepted: "+name)
    raw = next(row["source"].encode() for row in cases if row["case"]=="dag10")
    honest = draft(raw)
    bad = deepcopy(honest)
    bad["original_core_sha256"] = "0"*64
    reject("wrong_subject",lambda:validate(raw,bad),"proposal binding")
    bad = deepcopy(honest)
    bad["plan"]["steps"][0]["target"] = "rbx"
    reject("reserved_register",lambda:validate(raw,bad),"only SysV caller-clobbered general registers")
    bad = deepcopy(honest)
    bad["candidate"] = bad["candidate"].replace(",x4:u64","")
    reject("drop_unused_argument",lambda:validate(raw,bad),"function ABI changed")
    bad = deepcopy(honest)
    bad["candidate"] = bad["candidate"].replace("const 0","const 1")
    q,_ = read_program(bad["candidate"].encode())
    bad["plan"] = allocate.propose(q)
    reject("wrong_fold",lambda:validate(raw,bad),"different source polynomial")
    p,doc = read_program(raw)
    code,_ = allocate.emit(q,bad["plan"])
    obj = scalar.pack(q,code)
    try:
        prove.prove(p,obj,scalar.link(obj))
    except prove.Refuted as failure:
        check(failure.witness["core"]==0 and failure.witness["elf"]==1,"Z3 counterexample")
        records.append(dict(name="wrong_fold_z3",result="sat",core=0,elf=1))
    else:
        raise ValueError("Z3 accepted wrong constant")
    check(crosscheck.compare(cvc5,doc,crosscheck.disassemble(code))=="sat","cvc5 accepted wrong constant")
    records.append(dict(name="wrong_fold_cvc5",result="sat"))
    return records


def campaign():
    import references,scalar
    original_cases = references.original(GEN/"campaign.json")
    comparisons = {r["name"]:r["functions"] for r in json.loads((CMP/"comparison.json").read_bytes())["proofs"]}
    records = (HERE/"held.json").read_bytes()
    check(digest(records)=="30e73558861a9302b0504ccac0c177cb1e2393bbe091b02e958924042a26ea20",
          "held draft list differs")
    held = {i["name"]:i for i in json.loads(records)}
    rows = []
    for case in original_cases:
        name = case["case"]
        raw = case["source"].encode()
        proposal = draft(raw)
        stats = proposal["search"]
        if name in held:
            check(held_case(raw,proposal)==held.pop(name),"inconclusive draft identity changed")
            # Explicitly keep the original. Never approve a different plan in place of a refusal.
            proposal = prior(raw)
            selection = "retain_original_inconclusive_draft"
        else:
            selection = ("retain_original_no_screened_reduction" if stats["mode"]=="unchanged"
                         else "proposed_rewrite")
        row = validate(raw,proposal)
        check(row["input_bytes"]==case["assessment"]["proof"]["text_bytes"] and
              row["original_core_proof"]["core_sha256"]==case["assessment"]["proof"]["core_sha256"] and
              row["changed"]==(selection=="proposed_rewrite"),"original program mismatch")
        body = row["candidate_assessment"]["text_hex"]
        originals = comparisons[name]
        check(originals["hia"]["body_hex"]==case["assessment"]["text_hex"],"old baseline changed")
        if not row["changed"]:
            check(body==originals["hia"]["body_hex"] and
                  row["candidate_assessment"]==case["assessment"],"retained original differs")
        row.update(selection=selection,proposal_search=stats)
        row["reference"] = {lang:{"bytes":originals[lang]["body_bytes"],
                                  "identical":body==originals[lang]["body_hex"]} for lang in ("cpp","rust")}
        rows.append(row)
    check(not held and len(rows)==47,"wrong fixture count")
    controls = negative_controls(original_cases)
    changed = sum(r["changed"] for r in rows)
    count = len(rows)+changed
    summary = {"original_programs":len(rows),"smaller":changed,"retained":len(rows)-changed,
               "held_inconclusive_drafts":len(json.loads(records)),"negative_controls":len(controls),
               "original_body_bytes":sum(r["input_bytes"] for r in rows),
               "selected_body_bytes":sum(r["selected_bytes"] for r in rows),
               "distinct_source_image_pairs":count,"z3_obligations":5*count,
               "cvc5_different_return_unsat":count,"exact_polynomial_matches":len(rows)}
    for lang in ("cpp","rust"):
        summary["selected_vs_"+lang] = {
            "reference_body_bytes":sum(r["reference"][lang]["bytes"] for r in rows),
            "identical":sorted(r["name"] for r in rows if r["reference"][lang]["identical"]),
            "shorter":sum(r["selected_bytes"]<r["reference"][lang]["bytes"] for r in rows),
            "equal_length":sum(r["selected_bytes"]==r["reference"][lang]["bytes"] for r in rows),
            "longer":sum(r["selected_bytes"]>r["reference"][lang]["bytes"] for r in rows)}
    return {"schema":"hia.external.simplification-campaign.v1","summary":summary,
            "cases":rows,"held_drafts":json.loads(records),"negative_controls":controls}


def review_inconclusive():
    """Fresh diagnostics only. Do not alter the frozen choices or silently promote a draft."""
    import allocate,references,crosscheck,cvc5
    cases = {r["case"]:r for r in references.original(GEN/"campaign.json")}
    results = []
    for r in json.loads((HERE/"held.json").read_bytes()):
        raw = cases[r["name"]]["source"].encode()
        proposal = draft(raw)
        check(held_case(raw,proposal)==r,"draft input changed")
        _,original = read_program(raw)
        candidate,_ = read_program(proposal["candidate"].encode())
        text,_ = allocate.emit(candidate,proposal["plan"])
        try:
            fresh = crosscheck.compare(cvc5,original,crosscheck.disassemble(text))
        except ValueError as error:
            if str(error)!="inconclusive cvc5 result":
                raise
            fresh = "inconclusive"
        results.append({"name":r["name"],"fresh_observation":fresh,"accepted":False})
    return {"schema":"hia.external.simplification-review.v1","diagnostics_only":True,"observations":results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout",type=Path,required=True)
    parser.add_argument("--solver-dir",type=Path)
    parser.add_argument("--cvc5-dir",type=Path)
    subs = parser.add_subparsers(dest="action",required=True)
    for name in ("propose","verify","campaign","review-held"):
        cmd = subs.add_parser(name)
        if name in ("propose","verify"):
            cmd.add_argument("source",type=Path)
        if name=="verify":
            cmd.add_argument("proposal",type=Path)
    args = parser.parse_args()
    check(sys.flags.isolated and sys.dont_write_bytecode and __debug__ and
          not any(key.startswith(("HIA_","HEPTA_")) for key in os.environ),"use -I -B without selectors")
    frozen()
    root = args.checkout.resolve(strict=True)
    sys.path[:0] = [str(p.resolve(strict=True)) for p in (HERE,GEN,CMP,root,args.solver_dir,args.cvc5_dir) if p]
    import scalar
    os.environ.update(scalar.ENV)
    scalar.clean(root)
    scalar.check_inventory()
    import cvc5
    check(cvc5.__version__=="1.3.1","pinned cvc5 required")
    def tools():
        return {"frozen_dependencies":PINS,"primary":scalar.tools(),
                "sources":{p:digest((HERE/p).read_bytes()) for p in ("simplify.py","rewrite.py","held.json")},
                "cvc5":cvc5.__version__,"cvc5_binding_sha256":digest(Path(cvc5.__file__).read_bytes())}
    pins = tools()
    if args.action=="campaign":
        result = campaign()
    elif args.action=="review-held":
        result = review_inconclusive()
    else:
        raw = scalar.read(args.source)
        if args.action=="propose":
            result = draft(raw)
        else:
            packet = scalar.read(args.proposal)
            proposal = json.loads(packet,object_pairs_hook=scalar.unique)
            result = validate(raw,proposal)
            check(scalar.read(args.proposal)==packet,"proposal changed")
        check(scalar.read(args.source)==raw,"source changed")
    if args.action!="propose":
        result.update(checkout=scalar.FROZEN,toolchain=pins,executed=False,default_enabled=False,
                      runtime_authority=False,release_qualified=False)
    frozen()
    check(pins==tools(),"tool identity changed")
    scalar.check_inventory()
    scalar.clean(root)
    sys.stdout.buffer.write(scalar.wire(result))


if __name__=="__main__":
    main()
