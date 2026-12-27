"""Private, static replay of borrow_pair on a frozen v5 checkout. Never load a target."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
PINS={
    "borrow_pair.hepta":"fb9878f003e13f9cb9971917331c875315fbeefd0283e201cb0a92c9952f5f9f",
    "profile_v5.py":"71abf21b1007881481c3c0cf7fc55f6b2f3cacb99f942ab6fa6b3a110f1ff488",
    "elf_bytes.py":"0f84f0c1d479388587637fcf680244f2bdaf4df0fefe5d8567be9dfc49b8c0fd",
    "artifacts.json":"9d6f7265249a2bc5c86366f4c9b014b7963b9112aaa9424d00139e0eb82fd0ff",
    "model.py":"ee1f42dde9a615d1576e348625ad20e98b0734fe04e51b1f0e387bc9000cd509",
    "pair_model.py":"52c48add0aa3189cfb0245979e5d3c8597dcb0c63b0f61ae6f2b3557de3da993",
    "proof.json":"e3a17e1b1eca5d6996001ad14ca7f405010b3d144d406aad1b193bf350683aa9"}
OBJ="f1921101b1571f75fb233ef68ce27f3bceec77838f1cea1ecd0e94b454922b54"
FINAL="87b796504d9ea39c20068fc615ba56660bebf1dd5e432a9e697b51ac88f49220"


def pinned(path):
    if not path.is_file() or path.is_symlink() or path.stat().st_size>2**20:
        raise ValueError("source")
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=PINS[path.name]:
        raise ValueError("identity: "+path.name)
    return raw


def capture(tool,folder):
    from profile_v5 import require,digest,edited,bundle
    from elf_bytes import compare,disassembly,code
    from hepta.hia_program_native import compile_program_machine
    from hepta.hia_safe_core import validate_safe_core_artifact,ARTIFACT_OBLIGATIONS
    from hepta.hia_safe_core_x64 import decode
    src=pinned(HERE/"borrow_pair.hepta")
    plan=edited(tool.template(src),None)
    obj,receipt=tool.build(src,plan)
    machine=receipt["machine_plan"]
    program=tool.assemble_program(src)
    image=tool.emit_program_machine(program,machine_plan=machine)
    require(machine["schema"]==tool.MACHINE_V5 and receipt["canonical_object_bytes_equal"] and
            not receipt["executed"] and not receipt["deployment_authorized"] and obj==image.object_bytes
            and digest(obj)==OBJ,"v5 replay")
    output=folder/"candidate.so"
    link=compile_program_machine(image,program=program,output=output,machine_plan=machine,linker="/usr/bin/ld")
    output.chmod(0o400)
    final=output.read_bytes()
    require(link["status"]=="native_emitted_not_executed" and not link["implicit_profitability_optimizer_used"]
            and link["artifact_sha256"]==digest(final)==FINAL,"GNU link")
    body,meta=compare("borrow_pair",obj,final)
    listing=disassembly(final,meta,body)
    ops=code(meta,body,listing)
    decoded=decode(body,word_memory_forms=True)
    require([(pc,op.size) for pc,op in decoded.items()]==[(pc,nxt-pc) for pc,(nxt,_,_) in ops.items()],
            "official/GNU byte partition")
    r=validate_safe_core_artifact(program,obj,final,profile_version=3)
    require(r["complete"] and r["status"]=="smt_validated" and r["validation_mode"]=="independent_supplied_bytes"
            and r["subject"]["object_sha256"]==OBJ and r["subject"]["final_image_sha256"]==FINAL and
            r["subject"]["core_sha256"]==program.sha256 and not r["checker"]["producer_reemission_used"] and
            not r["claims"]["serialized_receipt_authorizes_execution"] and
            tuple((q["name"],q["result"]) for q in r["obligations"])==ARTIFACT_OBLIGATIONS,"Safe Core")
    checks=[{k:q[k] for k in ("name","result","query_sha256")} for q in r["obligations"]]
    result=dict(meta=meta,object_hex=obj.hex(),linked_hex=final.hex(),listing=listing,source_plan=plan.decode(),
                core_sha256=program.sha256,core_operations=len(program.as_dict()["functions"][0]["blocks"][0]["ops"]),
                machine_plan_sha256=image.machine_plan_sha256,checks=checks,profile=r["profile"],
                official=r["status"],binding=r["image_binding"],model_counts=r["model_counts"],
                checker_sha256=digest(bundle(r["checker"]["source_identity"])),solver=r["solver"])
    return program,ops,result


def run(args,folder):
    for name in ("profile_v5.py","elf_bytes.py","model.py"):
        (folder/name).write_bytes(pinned(args.borrow/name))
    (folder/"pair_model.py").write_bytes(pinned(args.interference/"pair_model.py"))
    sys.path[:0]=[str(folder),str(HERE)]
    from profile_v5 import setup,HEAD,digest,require
    tool,guard=setup(args)
    cvcdir=args.cvc5_dir.resolve(strict=True)
    sys.path.append(str(cvcdir))
    import cvc5
    require(cvc5.__version__=="1.3.1","cvc5 version")
    import bridge,spec
    old=json.loads(pinned(args.borrow/"artifacts.json"))
    prior=json.loads(pinned(args.interference/"proof.json"))
    require(old["checkout"]["head"]==prior["checkout"]==HEAD and prior["prior"]["artifacts.json"]==PINS["artifacts.json"]
            and prior["scripts"]["pair_model.py"]==PINS["pair_model.py"],"previous closure")
    program,ops,product=capture(tool,folder)
    require(product["solver"]==prior["solver"],"same Z3 build")
    print("direct v5 and Safe Core",file=sys.stderr,flush=True)
    samples=spec.examples(program)
    print("VM",samples["cases"],file=sys.stderr,flush=True)
    trace,queries=spec.obligations(program,ops,product["meta"])
    require(trace["visited"]==product["model_counts"]["symbolic_machine_steps"] and
            trace["stack_bytes"]==product["model_counts"]["maximum_observed_stack_bytes"],"independent trace")
    queries.extend(bridge.relocation())
    print("Z3 and cvc5",len(queries),file=sys.stderr,flush=True)
    pairs=bridge.workers(old,prior)
    guard()
    cvc5_files=sorted(list((cvcdir/"cvc5").glob("*.so"))+list((cvcdir/"cvc5.libs").glob("*.so*")))
    require(cvc5_files and all(q["z3"]==q["cvc5"] for q in queries),"solver pair")
    return dict(schema="hia.external.borrow-pair.v1",loaded=False,invoked=False,production_authority=False,
                checkout=HEAD,pinned=PINS,direct=product,vm=samples,independent_trace=trace,
                cvc5=dict(version=cvc5.__version__,files={f.name:digest(f.read_bytes()) for f in cvc5_files}),
                prior_pairs=pairs,prior_queries_rechecked=sum(len(r["prefix"]) for r in pairs),
                dual_counts=dict(Counter(q["z3"] for q in queries)),queries=queries,
                tools={f:digest(Path("/usr/bin",f).read_bytes()) for f in ("ld","objdump")},
                scripts={f:digest((HERE/f).read_bytes()) for f in ("replay.py","spec.py","project.py","bridge.py")})


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",required=True,type=Path)
    cli.add_argument("--solver-dir",required=True,type=Path)
    cli.add_argument("--cvc5-dir",required=True,type=Path)
    cli.add_argument("--borrow",default=HERE.parent/"v5-borrow-proof",type=Path)
    cli.add_argument("--interference",default=HERE.parent/"v5-interference",type=Path)
    with TemporaryDirectory(dir=HERE) as td:
        data=run(cli.parse_args(),Path(td))
    print(json.dumps(data,sort_keys=True,indent=2,allow_nan=False))
