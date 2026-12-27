"""Rebuild, bind and symbolically verify the public 147-word transaction. No target execution."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
COMPILER=("0785eef9cebb818efdf88cfb31617acaeb839466","cf26f75b1d3b3946e9583a62af6a685a739868b2")
RUNTIME=("d4c9c74533e8840648ea3178148823e082662ea6","ae37d9d1aa43b53b1e5d257a023382c7bc44c961")
REL="tools/wsp-quality/hia_parameter_transaction_v1"
SCRIPTS=("core.py","machine.py","logic.py","induction.py","replay.py")
LD="/usr/bin/ld"


def gitfile(folder,name):
    # Read only public blobs from the exact object database snapshot.
    return subprocess.check_output(["git","--no-replace-objects","--no-optional-locks","-C",folder,
                                    "cat-file","blob",RUNTIME[0]+":"+REL+"/"+name],timeout=30)


def gitcheck(folder,identity):
    def read(*args):
        return subprocess.check_output(["git","--no-replace-objects","--no-optional-locks","-C",folder,*args],
                                       timeout=30).decode().strip()
    rev=identity[0] if identity==RUNTIME else "HEAD"
    if (read("rev-parse",rev+"^{commit}"),read("rev-parse",rev+"^{tree}"))!=identity:
        raise ValueError("requires exact Git commit and tree")
    if identity==COMPILER and read("status","--porcelain"):
        raise ValueError("compiler checkout must be clean")


def inspect_boundaries(path,base,code,ops):
    data=subprocess.check_output(["/usr/bin/objdump","-d","-Mintel","--section=.text",
                                  "--insn-width=16",path],timeout=20).decode()
    cursor=0
    listing=[]
    for row in data.splitlines():
        cols=row.split("\t")
        if len(cols)<3 or not cols[0].endswith(":"):
            continue
        pc=int(cols[0].strip()[:-1],16)-base
        octets=bytes.fromhex(cols[1])
        inst=ops[pc]
        if pc!=cursor or len(octets)!=inst.size or code[pc:pc+inst.size]!=octets:
            raise ValueError("GNU instruction boundaries disagree with closed decoder")
        listing.append([pc,octets.hex(),inst.op,inst.args])
        cursor+=inst.size
    if cursor!=len(code) or len(listing)!=len(ops):
        raise ValueError("incomplete decoding")
    return listing


def main(args):
    for key in tuple(os.environ):
        if key.startswith(("HEPTA_","HIA_","GIT_")):
            del os.environ[key]
    os.environ.update(GIT_OPTIONAL_LOCKS="0",GIT_NO_LAZY_FETCH="1",GIT_ALLOW_PROTOCOL="",LC_ALL="C")
    inputs=[(args.compiler,COMPILER),(args.runtime,RUNTIME)]
    for item in inputs:
        gitcheck(*item)
    sys.path[:0]=[str(p) for p in (HERE,args.compiler,args.solver_dir,args.cvc5_dir)]
    import z3
    import cvc5
    import core,logic,machine,induction
    from logic import digest,require,EXPORT
    from hepta.hia_program import verify_program
    from hepta.hia_program_native import emit_program_machine,compile_program_machine
    from hepta.hia_safe_core_elf import bind_final_artifact,SafeCoreELFRejected
    from hepta.hia_safe_core_x64 import decode
    versions={"z3":z3.get_version_string(),"cvc5":cvc5.__version__}
    require(versions=={"z3":"4.15.4","cvc5":"1.3.1"},"solver versions")
    manifest=gitfile(args.runtime,"NATIVE_MANIFEST.json")
    contract=gitfile(args.runtime,"CONTRACT.json")
    require(digest(manifest)=="e798d4fd5c2a3894484a670408dd78f789a38dadda045783686888ac7796fc55"
            and digest(contract)=="ad7e99b4ba35483a98e1a1a57ab1c7d7ed05dae72e5154bc63d3e91668820e30",
            "public manifest and contract")
    data=json.loads(manifest)
    abi=json.loads(contract)
    require(abi==data["abi"] and abi["foreign_buffer_exports"]==[[EXPORT,1656]]
            and abi["required_lengths"]==list(logic.LENGTHS)
            and abi["artifact_payload_offset"]==logic.HEADER and abi["f64_words"]==induction.WORDS,
            "public ABI")
    recorded={}
    def check(name,raw):
        entry=data["artifacts"][name]
        require(digest(raw)==entry["sha256"] and len(raw)==entry["bytes"],"manifest mismatch "+name)
        recorded[name]=entry["sha256"]
    raw=gitfile(args.runtime,"PARAMETER_TRANSACTION.core.json")
    check("PARAMETER_TRANSACTION.core.json",raw)
    p=verify_program(raw)
    check("CANONICAL.core.json",p.canonical_bytes)
    image=emit_program_machine(p,foreign_buffer_exports=((EXPORT,1656),))
    check("PARAMETER_TRANSACTION.o",image.object_bytes)
    check("PARAMETER_TRANSACTION.text.bin",image.text_bytes)
    with TemporaryDirectory(dir=HERE) as temp:
        d=Path(temp)
        latest=d/"latest.so"
        compile_program_machine(image,program=p,output=latest,kind="shared",linker=LD,command_log=[],
                                timeout_seconds=30)
        latest.chmod(0o400)
        final=latest.read_bytes()
        require(digest(final)=="84fe2ec9f9b0bb6ff7cd4d65581cebfe2fea73a799b3f25dcba43d744618ee4a",
                "current fully bound ELF bytes")
        bound=bind_final_artifact(image.object_bytes,final,EXPORT)
        text=bound["text"]
        require(digest(text)=="c1db0df191e16ada2bdf514e5ad7c6896c385a612466df91d42737a6c9e955cc",
                "linked text")
        ops=decode(text)
        listing=inspect_boundaries(latest,bound["text_vaddr"],text,ops)
        # Reconstruct the historical GNU-only link, without running the historical build.
        obj=d/"program.o"
        obj.write_bytes(image.object_bytes)
        old=d/"gnu.so"
        subprocess.run([LD,"-m","elf_x86_64","-shared","-z","defs","-z","noexecstack","-z","relro",
                        "-z","now","--build-id=none","--hash-style=gnu",obj,"-lc","-o",old],
                        timeout=30,check=True)
        old.chmod(0o400)
        legacy=old.read_bytes()
        check("PARAMETER_TRANSACTION.so",legacy)
        require(inspect_boundaries(old,bound["text_vaddr"],text,ops)==listing,"legacy .text parity")
        try:
            bind_final_artifact(image.object_bytes,legacy,EXPORT)
        except SafeCoreELFRejected as e:
            refusal=str(e)
            require(refusal=="E_HIA_SAFE_CORE_ELF: missing section .hash","precise GNU-only limit")
        else:
            raise ValueError("unexpected GNU-only binding acceptance")
    proof=logic.Proof(args.query)
    x=logic.Inputs(proof)
    cfg=core.prove(proof,x,p)
    native=machine.prove(proof,x,bound,ops)
    lemmas=induction.prove(proof,x)
    for item in inputs:
        gitcheck(*item)
    if args.query is not None:
        require(proof.script is not None,"unknown SMT query")
        print(proof.script,end="")
        return
    doc=dict(schema="hia.wsp147.two-pass-cutpoints.v1",sources=dict(compiler=COMPILER,runtime=RUNTIME,
             component=REL,contract=digest(contract),manifest=digest(manifest),recorded=recorded),
             scripts={name:digest((HERE/name).read_bytes()) for name in SCRIPTS},
             tools=versions,inputs=dict(public_core=raw.decode(),object_hex=image.object_bytes.hex(),
             current_elf_hex=final.hex(),legacy_elf_hex=legacy.hex()),current_binding=bound["binding"],
             legacy_binding_refused=refusal,legacy_text_exact=True,listing=listing,gnu_boundaries=True,
             core=cfg,x64=native,induction=lemmas,checks=proof.queries,
             scope=dict(target_loaded=False,target_executed=False,private_inputs=False,
             whole_official_safe_core_proof=False,production_authority=False))
    print(json.dumps(doc,sort_keys=True,indent=2))


if __name__=="__main__":
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__):
        raise SystemExit("use python3 -I -S -B")
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("compiler","runtime","solver-dir","cvc5-dir"):
        parser.add_argument("--"+key,required=True,type=lambda s:Path(s).resolve(strict=True))
    parser.add_argument("--query",help="print one exact SMT-LIB query after replay")
    main(parser.parse_args())
