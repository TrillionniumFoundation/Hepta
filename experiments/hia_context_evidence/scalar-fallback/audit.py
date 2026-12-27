"""Standalone arithmetic/identity audit for the proposed 47-way selection."""
import argparse
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import zlib

HERE = Path(__file__).resolve().parent
SIB = HERE.parent
INITIAL = "scalar-general/campaign.json"
PREVIOUS = "scalar-simplify/summary.json"
HELD = "scalar-simplify/held.json"
COMPARE = "scalar-compare/comparison.json"
PINS = {
    INITIAL:"03e60ac1a8361910850557dbbcacb89f98438e2769e1b5fb7e9d2dac91b901be",
    PREVIOUS:"ff31c848a4775cf017f801eb91cec634315687b8f3a71ab4bfa98c17d6715e64",
    HELD:"30e73558861a9302b0504ccac0c177cb1e2393bbe091b02e958924042a26ea20",
    COMPARE:"bb545accdc9c5d525319a3eb15b7fed1fc9d32bf1374ed79849f68d0f8ed42ce"
}
SCHEMA = "hia.external.u64-secondary-solver.v1"


def check(ok,msg):
    if not ok:
        raise ValueError(msg)


def digest(data):
    return sha256(data).hexdigest()


def wire(doc):
    return (json.dumps(doc,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def unique(entries):
    d = dict(entries)
    check(len(d)==len(entries),"duplicate key")
    return d


def load():
    """Read fixed inputs, then check retained tool identities before importing them."""
    def read(path,pin):
        p = SIB/path
        check(p.is_file() and not p.is_symlink() and p.stat().st_size<2**21,"bad retained file")
        raw = p.read_bytes()
        check(digest(raw)==pin,"frozen input changed")
        return raw
    frozen = {p:json.loads(read(p,h),object_pairs_hook=unique) for p,h in PINS.items()}
    first,prev,held = frozen[INITIAL],frozen[PREVIOUS],frozen[HELD]
    tools = prev["toolchain"]
    for path,pin in tools["frozen_dependencies"].items():
        read(path,pin)
    for folder,group in (("scalar-general",tools["primary"]["sources"]),("scalar-simplify",tools["sources"])):
        for name,pin in group.items():
            read(folder+"/"+name,pin)
    initial = {x["case"]:x for x in first["cases"] if x["mode"]=="automatic"}
    selected = {x["name"]:x for x in prev["cases"]}
    comp = {x["name"]:x["functions"] for x in frozen[COMPARE]["proofs"]}
    prior = {x["name"]:x for x in held}
    check(len(initial)==47 and list(initial)==list(selected)==list(comp) and len(prior)==8
          and held==prev["held_drafts"] and all(not h["accepted"] and h["outcome"]=="inconclusive" for h in held)
          and all((v["selection"]=="retain_original_inconclusive_draft")== (k in prior)
                  for k,v in selected.items()),"wrong fixed corpus")
    return initial,selected,comp,prior,tools


def initialize(args):
    check(sys.flags.isolated and sys.dont_write_bytecode and __debug__ and not any(
          k.startswith(("HIA_","HEPTA_")) for k in os.environ),"require -I -B without selectors")
    os.environ.update({"PATH":"/usr/bin:/bin","LC_ALL":"C","GIT_NO_LAZY_FETCH":"1",
                       "GIT_OPTIONAL_LOCKS":"0","GIT_NO_REPLACE_OBJECTS":"1"})
    inputs = load()
    sys.path[:0] = [str(p.resolve(strict=True)) for p in
                    (HERE,SIB/"scalar-general",SIB/"scalar-compare",args.solver_dir,args.cvc5_dir) if p]
    import cvc5,z3
    tools = inputs[-1]
    check(cvc5.__version__==tools["cvc5"]=="1.3.1" and
          digest(Path(cvc5.__file__).read_bytes())==tools["cvc5_binding_sha256"] and
          z3.get_version_string()==tools["primary"]["solver"]["version"]=="4.15.4" and
          digest(Path("/usr/bin/objdump").read_bytes())==tools["primary"]["objdump"]["sha256"],
          "pinned solver and disassembler builds required")
    return inputs


def image_bytes(row):
    decoder = zlib.decompressobj()
    raw = decoder.decompress(base64.b64decode(row["image_zlib_base64"],validate=True),65537)
    check(decoder.eof and not decoder.unused_data and 0<len(raw)<=65536,"bad final ELF")
    return raw


def signature(doc):
    fn, = doc["functions"]
    return (doc["schema"],doc["module"],fn["name"],fn["params"],fn["returns"],fn["effects"],fn["entry"])


def verify_pair(first,previous,reference,held,row):
    import bv,crosscheck,arithmetic
    name = first["case"]
    source,target = first["source"],row["source"]
    original,candidate = map(crosscheck.read_source,(source,target))
    core = lambda doc:json.dumps(doc,sort_keys=True,separators=(",",":")).encode()
    check(signature(original)==signature(candidate),"function signature changed")
    check(first["canonical_core"].encode()==core(original) and
          first["source_sha256"]==previous["source_sha256"]==digest(source.encode()) and
          name==row["name"]==original["module"]==previous["name"],"original binding")
    old = row["original_core_proof"]
    assessment = row["candidate_assessment"]
    new = assessment["proof"]
    binding = new["image_binding"]
    obj = bytes.fromhex(row["object_hex"])
    image = image_bytes(row)
    body,offset,addr = crosscheck.section(image,3,name)
    check(crosscheck.section(obj,1,name)[0]==body and assessment["text_hex"]==body.hex()
          and assessment["plan_sha256"]==digest(wire(row["plan"]))
          and assessment["image_bytes"]==len(image) and assessment["object_bytes"]==len(obj)
          and old["image_binding"]==binding and binding["entry_symbol"]==name and binding["entry_offset"]==0
          and binding["object_sha256"]==digest(obj) and binding["final_image_sha256"]==digest(image)
          and binding["linked_text_sha256"]==digest(body) and offset==binding["linked_text_file_offset"]
          and addr==binding["linked_text_vaddr"],"image binding")
    lines = crosscheck.disassemble(body)
    for proof,doc in ((old,original),(new,candidate)):
        check(proof["core_sha256"]==digest(core(doc)) and proof["entry"]==name and proof["instructions"]==lines
              and proof["text_bytes"]==len(body) and not proof["executed"] and not proof["runtime_authority"]
              and not proof["release_qualified"] and [c["result"] for c in proof["checks"]]==["sat"]+["unsat"]*4,
              "proof subject or outcomes differ")
    original_size = len(bytes.fromhex(reference["hia"]["body_hex"]))
    check(reference["hia"]["body_hex"]==first["assessment"]["text_hex"] and
          original_size==previous["input_bytes"] and
          ((source!=target and len(body)<original_size) or
           (source==target and reference["hia"]["body_hex"]==body.hex())),"strict reduction or original")
    if held:
        check(held["source_sha256"]==first["source_sha256"] and held["draft_sha256"]==digest(target.encode())
              and held["draft_text_sha256"]==digest(body) and held["draft_bytes"]==len(body)
              and previous["source"]==source and previous["selected_bytes"]==original_size,"held draft binding")
    else:
        check(all(previous[k]==row[k] for k in ("candidate_assessment","original_core_proof","object_hex",
                  "image_zlib_base64","source","plan")),"unrelated frozen selection changed")
    arity,expected = arithmetic.source({"case":name,"source":source})
    count,actual = arithmetic.source({"case":name,"source":target})
    check(arity==count and expected.bits==actual.bits==64 and expected.terms==actual.terms,
          "different source polynomial")
    poly = arithmetic.prove(body,arity,expected)
    check(poly["instructions"]==lines and not poly["low_precision_steps"],"polynomial model")
    queries = {"original":bv.audit(original,body,lines)}
    if target!=source:
        queries["candidate"] = bv.audit(candidate,body,lines)
    ref = {lang:{"bytes":reference[lang]["body_bytes"],"identical":reference[lang]["body_hex"]==body.hex()}
           for lang in ("rust","cpp")}
    return {"original_source_sha256":digest(source.encode()),"selected_source_sha256":digest(target.encode()),
            "initial_bytes":original_size,"previous_bytes":previous["selected_bytes"],"selected_bytes":len(body),
            "original_held_record":held,"changed":target!=source,"reference":ref,
            "polynomial":poly["polynomial"],"direct_return_differences":queries}


def summarize(rows):
    studied = [r for r in rows if r["original_held_record"]]
    pairs = sum(len(r["direct_return_differences"]) for r in rows)
    check(len(rows)==47 and len(studied)==8 and pairs==83,"incomplete selection")
    result = {"functions":len(rows),"strictly_smaller":sum(r["changed"] for r in rows),
              "originals_retained":sum(not r["changed"] for r in rows),
              "earlier_inconclusive_records_unchanged":len(studied),"inconclusive_in_new_profile":0,
              "prior_held_body_bytes":sum(r["previous_bytes"] for r in studied),
              "resolved_held_body_bytes":sum(r["selected_bytes"] for r in studied),
              "source_image_pairs":pairs,"z3_core_to_elf_obligations":5*pairs,"exact_polynomials":len(rows),
              "direct_cvc5_unsat":pairs,"text_cvc5_unsat":pairs,"text_z3_unsat":pairs}
    for metric in ("initial_bytes","previous_bytes","selected_bytes"):
        result[metric] = sum(r[metric] for r in rows)
    for lang in ("rust","cpp"):
        result["vs_"+lang] = {
            "bytes":sum(r["reference"][lang]["bytes"] for r in rows),
            "identical":sorted(r["name"] for r in rows if r["reference"][lang]["identical"]),
            "shorter":sum(r["selected_bytes"]<r["reference"][lang]["bytes"] for r in rows),
            "equal_length":sum(r["selected_bytes"]==r["reference"][lang]["bytes"] for r in rows),
            "longer":sum(r["selected_bytes"]>r["reference"][lang]["bytes"] for r in rows)}
    return result


def native_libraries():
    # Linux wheels expose their actual mapped .so files here. Retain only basenames and hashes.
    loaded = set()
    for line in Path("/proc/self/maps").read_text().splitlines():
        fields = line.split(maxsplit=5)
        if len(fields)==6 and fields[-1].startswith("/"):
            file = Path(fields[-1])
            if file.parent.name=="cvc5.libs" or file.name.startswith(("libz3.so","libcvc5","cvc5_python_base.")):
                loaded.add(file)
    hashes = {p.name:digest(p.read_bytes()) for p in loaded}
    check(len(loaded)==len(hashes) and all(any(k.startswith(prefix) for k in hashes)
          for prefix in ("libcvc5","libcvc5parser","libz3.so","cvc5_python_base.")),"solver libraries")
    return hashes


def identities():
    return {p:digest((HERE/p).read_bytes()) for p in ("fallback.py","audit.py","bv.py","controls.py")}


def replay(args):
    inputs = initialize(args)
    original,prior,reference,held,tools = inputs
    import bv
    path = args.report.resolve(strict=True)
    check(path.is_file() and path.stat().st_size<3<<20,"expected bounded report")
    data = path.read_bytes()
    report = json.loads(data,object_pairs_hook=unique)
    pins = identities()
    libs = native_libraries()
    expected_checkout = json.loads((SIB/PREVIOUS).read_bytes())["checkout"]
    check(report["checkout"]==expected_checkout and report["logic"]=="QF_BV"
          and report["default_enabled"] is False and report["old_profile_reclassified"] is False,
          "unexpected configuration")
    check(report["schema"]==SCHEMA and report["tools"]==tools and report["inputs"]==PINS
          and report["native_libraries"]==libs and report["sources"]==pins and report["options"]==bv.OPTIONS and not report["executed"]
          and not report["release_qualified"] and not report["runtime_authority"],"report identity")
    rows = report["cases"]
    for name,row in zip(original,rows,strict=True):
        derived = verify_pair(original[name],prior[name],reference[name],held.get(name),row)
        check(all(row[k]==v for k,v in derived.items()),"recomputed evidence differs")
    summary = summarize(rows)
    check(summary==report["summary"] and path.read_bytes()==data and inputs==load() and pins==identities() and native_libraries()==libs,
          "summary or input changed")
    return {"schema":SCHEMA+".arithmetic-replay","report_sha256":digest(data),"functions":len(rows),
            "source_image_pairs":summary["source_image_pairs"],"all_direct_queries_reproduced":True,
            "repeated_core_to_elf_checks":False,"repeated_controls":False,"relinked":False,"executed":False}


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--solver-dir",type=Path)
    cli.add_argument("--cvc5-dir",type=Path)
    cli.add_argument("report",type=Path)
    sys.stdout.buffer.write(wire(replay(cli.parse_args())))
