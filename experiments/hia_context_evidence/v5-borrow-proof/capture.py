"""Build and statically check exact v5 ET_REL -> GNU ld ET_DYN bytes. Never load a target."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from profile_v5 import (CASES,HEAD,HERE,INVENTORY,SOURCES,TREE,bundle,digest,edited,require,scripts,setup,source)
from elf_bytes import compare,disassembly


def build(tool,name,src,plan):
    from hepta.hia_program_native import compile_program_machine
    obj,receipt = tool.build(src,plan)
    program = tool.assemble_program(src)
    exports = ((name,CASES[name][0]),)
    machine = receipt["machine_plan"]
    require(machine["schema"]==tool.MACHINE_V5 and receipt["canonical_object_bytes_equal"]
            and receipt["borrowed_exports"]==exports and receipt["caller_owns_allocation_validity"] is True
            and receipt["executed"] is receipt["deployment_authorized"] is False,"explicit v5 receipt")
    image = tool.emit_program_machine(program,machine_plan=machine,foreign_buffer_exports=exports)
    require(image.object_bytes==obj and image.core_sha256==program.sha256,"canonical direct object")
    with TemporaryDirectory(dir=HERE) as folder:
        path = Path(folder)/"artifact.so"
        link = compile_program_machine(image,program=program,output=path,linker="/usr/bin/ld",machine_plan=machine)
        path.chmod(0o400)
        final = path.read_bytes()
    require(link["object_sha256"]==digest(obj) and link["artifact_sha256"]==digest(final)
            and link["status"]=="native_emitted_not_executed" and not link["implicit_profitability_optimizer_used"]
            and link["machine_plan_sha256"]==image.machine_plan_sha256,"GNU linked input")
    return program,obj,final,dict(core_sha256=program.sha256,machine_plan_sha256=image.machine_plan_sha256,
                  sidecar_sha256=digest(plan),wrapper_extent=CASES[name][0],flags=link["flags"],
                  canonical_replay=True,caller_owns_allocation_validity=True)


def official(program,obj,final,name):
    from hepta.hia_safe_core import ARTIFACT_OBLIGATIONS,validate_safe_core_artifact
    extent,version,_ = CASES[name]
    r = validate_safe_core_artifact(program,obj,final,foreign_buffer_exports=((name,extent),),profile_version=version)
    require(r["status"]=="smt_validated" and r["complete"] is True and r["validation_mode"]=="independent_supplied_bytes"
            and not r["checker"]["producer_reemission_used"] and r["core_sha256"]==program.sha256
            and r["subject"]["object_sha256"]==digest(obj) and r["subject"]["final_image_sha256"]==digest(final)
            and r["foreign_buffer_exports"]==[[name,extent]] and
            tuple((x["name"],x["result"]) for x in r["obligations"])==ARTIFACT_OBLIGATIONS,"supplied-ELF obligations")
    items = [dict(name=q["name"],result=q["result"],query_sha256=q["query_sha256"]) for q in r["obligations"]]
    return dict(profile=r["profile"],status=r["status"],checks=items,counts=r["model_counts"],
                identity_sha256=digest(bundle(r["checker"]["source_identity"])),binding=r["image_binding"],
                solver=r["solver"],no_producer_reemission=True)


def controls(tool):
    from hepta.hia_safe_core_elf import SafeCoreELFRejected
    src = source("length")
    base = tool.template(src,borrowed=(("length",1024),))
    outcomes = []
    for label,plan in (("absent_export",tool.template(src)),("zero_extent",base.replace(b"1024",b"0")),
                       ("oversize_extent",base.replace(b"1024",b"1048577")),
                       ("wrong_core_identity",base.replace(b"core ",b"core 0"))):
        try:
            tool.build(src,plan)
        except ValueError:
            outcomes.append(label)
        else:
            raise ValueError("unexpected acceptance")
    # Preserve the exact 32-byte-alignment variant tested by v5-byte-map.
    plan = edited(base,None,32)
    p,obj,final,identity = build(tool,"length",src,plan)
    _,m = compare("length",obj,final,allow_padding=True)
    require(0<m["alignment_gap"]<32 and m["entry"]%32==0,"padded function control")
    try:
        official(p,obj,final,"length")
    except SafeCoreELFRejected as error:
        reason = str(error)
        require(reason.endswith("function ranges do not exactly partition text"),"expected ELF refusal")
    else:
        raise ValueError("padded variant has changed admission")
    return dict(refused_sidecars=outcomes,official_alignment_refusal=dict(name="length",identity=identity,meta=m,
                reason=reason,semantics_credited=False))


def run(args):
    tool,guard = setup(args)
    from tests.test_hia_plan_text import BORROW
    from tests.test_hia_safe_core import read_byte,guarded_update
    from tests.test_hia_safe_core_word_memory import word_document
    from hepta.hia_agent_assembly import render_assembly
    from hepta.hia_safe_core_elf import bind_final_artifact
    from hepta.hia_safe_core_x64 import decode
    originals = dict(length=BORROW,read_byte=render_assembly(read_byte()),
                     update_byte=render_assembly(guarded_update()),word_access=render_assembly(word_document("load")))
    require(all(source(k)==v.encode() for k,v in originals.items()),"source fixture identity")
    rows = []
    for name,(extent,profile,var) in CASES.items():
        src = source(name)
        default = tool.template(src,borrowed=((name,extent),))
        candidate = edited(default,var,16 if name=="update_byte" else 1)
        for variant,plan in (("base",default),("explicit",candidate)):
            p,obj,final,identity = build(tool,name,src,plan)
            data,m = compare(name,obj,final)
            listing = disassembly(final,m,data)
            binding = bind_final_artifact(obj,final,name)
            decoded = decode(data,word_memory_forms=profile==3)
            require(binding["text"]==data and binding["entry"]==m["entry"] and
                    {pc:("abort" if v==-16 else v) for pc,v in m["calls"]}==binding["calls"]
                    and [(pc,op.size) for pc,op in decoded.items()]==[(pc,len(h)//2) for pc,h,_ in listing],
                    "GNU, independent ELF and Hepta partitions")
            report = official(p,obj,final,name)
            require(m["linked_text_sha256"]==report["binding"]["linked_text_sha256"],"official text")
            rows.append(dict(name=name,variant=variant,plan=plan.decode(),obj_hex=obj.hex(),final_hex=final.hex(),
                             identity=identity,meta=m,listing=listing,official=report))
            if args.verbose:
                print(name,variant,len(data),m["entry"],report["status"],file=sys.stderr,flush=True)
    rejected = controls(tool)
    guard()
    return dict(schema="hia.external.v5.borrow.bytes.v1",checkout=dict(head=HEAD,tree=TREE,inventory=INVENTORY),
                sources=SOURCES,records=rows,controls=rejected,
                scripts=scripts("profile_v5.py","elf_bytes.py","capture.py"),
                tools={k:digest(Path("/usr/bin",k).read_bytes()) for k in ("ld","objdump")},
                loaded=False,invoked=False,production_authority=False)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",type=Path,required=True)
    cli.add_argument("--solver-dir",type=Path,required=True)
    cli.add_argument("--verbose",action="store_true")
    sys.stdout.buffer.write(bundle(run(cli.parse_args())))
