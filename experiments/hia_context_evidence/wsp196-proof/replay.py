"""Rebuild, bind and symbolically verify the public 196-word transaction. No target execution."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
COMPILER=("0785eef9cebb818efdf88cfb31617acaeb839466","cf26f75b1d3b3946e9583a62af6a685a739868b2")
RUNTIME=("97364c097d9169887d2c858842567942c050fe9a","83b2c3a37dfb69ecf4b9038333ed68cf8567a3c4")
REL="tools/wsp-quality/hia_head196_transaction_v1"
SCRIPTS=("logic.py","replay.py")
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
    previous=(args.proof/"evidence.json").read_bytes()
    prior_pin=sha256(previous).hexdigest()
    if prior_pin!="a9c654edf2efbaf1a527291c11ad72d4c53755bcf1e32663110c317869fd21df":
        raise ValueError("147 proof reference")
    prior=json.loads(previous)
    for name,checksum in prior["scripts"].items():
        if sha256((args.proof/name).read_bytes()).hexdigest()!=checksum:
            raise ValueError("frozen prior script mismatch")
    old_logic=(args.proof/"logic.py").read_bytes()
    for before,after in ((b"147",b"196"),(b"1656",b"2208"),(b"1176",b"1568"),(b"480",b"640")):
        old_logic=old_logic.replace(before,after)
    if (HERE/"logic.py").read_bytes()!=old_logic:
        raise ValueError("only fixed layout constants may differ in logic.py")
    sys.path[:0]=[str(p) for p in (HERE,args.proof,args.compiler,args.solver_dir,args.cvc5_dir)]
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
    manifest=gitfile(args.runtime,"NATIVE_MANIFEST.public.json")
    contract=gitfile(args.runtime,"CONTRACT.json")
    require(digest(manifest)=="b1e52e73baae03d614a22a928737e7b56b83a85b1900d113e2e53fe37a238750"
            and digest(contract)=="a5dfcba9688b6185e35068740693da541f7de3ad30dcde49eb184f91535d9a10",
            "public manifest and contract")
    data=json.loads(manifest)
    abi=json.loads(contract)
    require(abi["symbol"]==data["symbol"]==EXPORT and abi["foreign_buffer_exports"]==[[EXPORT,2208]]
            and abi["required_lengths"]==list(logic.LENGTHS)
            and abi["artifact_payload_offset"]==logic.HEADER and abi["f64_words"]==induction.WORDS,
            "public ABI")
    recorded={}
    def check(name,raw):
        entry=data["files"][name if name=="PARAMETER_TRANSACTION.core.json" else "native_build/"+name]
        require(digest(raw)==entry["sha256"] and len(raw)==entry["bytes"],"manifest mismatch "+name)
        recorded[name]=entry["sha256"]
    raw=gitfile(args.runtime,"PARAMETER_TRANSACTION.core.json")
    check("PARAMETER_TRANSACTION.core.json",raw)
    resized=prior["inputs"]["public_core"].encode()
    for before,after in ((b"wsp_f64_147_transaction",EXPORT.encode()),(b"1656",b"2208"),
                         (b"1176",b"1568"),(b"480",b"640")):
        resized=resized.replace(before,after)
    require(resized==raw,"verified source skeleton")
    p=verify_program(raw)
    require(p.canonical_bytes==gitfile(args.runtime,"CANONICAL.core.json"),"stored canonical Core")
    check("CANONICAL.core.json",p.canonical_bytes)
    image=emit_program_machine(p,foreign_buffer_exports=((EXPORT,2208),))
    check("PARAMETER_TRANSACTION.o",image.object_bytes)
    check("PARAMETER_TRANSACTION.text.bin",image.text_bytes)
    with TemporaryDirectory(dir=HERE) as temp:
        d=Path(temp)
        latest=d/"latest.so"
        compile_program_machine(image,program=p,output=latest,kind="shared",linker=LD,command_log=[],
                                timeout_seconds=30)
        latest.chmod(0o400)
        final=latest.read_bytes()
        require(digest(final)=="89368cd7304c6239ec0877ab8d82ad0258fa1c69e8f605f039d951fc69d0d3e3",
                "current fully bound ELF bytes")
        bound=bind_final_artifact(image.object_bytes,final,EXPORT)
        text=bound["text"]
        require(digest(text)=="8a689c735d4ca87169408f38ff267a34d1513bdd0ad5f80ebc3077a6844fc163",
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
    deltas=[]
    remap={1656:2208,1176:1568,480:640}
    for (pc,octets,op,operands),(addr,oldhex,prev,oldargs) in zip(listing,prior["listing"],strict=True):
        require(pc==addr and op==prev and len(octets)==len(oldhex),"instruction shape")
        if oldhex!=octets:
            require(op=="imm" and operands==(oldargs[0],remap[oldargs[1]]),"exact constant updates only")
            deltas.append([pc,oldargs[1],operands[1]])
        else:
            require(tuple(oldargs)==operands,"same instruction semantics")
    require(len(deltas)==9,"retargeted instruction count")
    proof=logic.Proof(args.query)
    x=logic.Inputs(proof)
    cfg=core.prove(proof,x,p)
    native=machine.prove(proof,x,bound,ops)
    lemmas=induction.prove(proof,x)
    allowed=logic.expected(x,"entry")[0][0]
    for i,n in enumerate((1656,1176,1176)):
        proof.prove("legacy_length_rejected_"+str(i),x.lens[i]==n,z3.Not(allowed))
    require(prior["core"]["cfg"]==cfg["cfg"] and prior["x64"]==json.loads(json.dumps(native)),
            "exact CFG and machine path shape")
    for item in inputs:
        gitcheck(*item)
    if args.query is not None:
        require(proof.script is not None,"unknown SMT query")
        print(proof.script,end="")
        return
    doc=dict(schema="hia.wsp196.two-pass-cutpoints.v1",sources=dict(compiler=COMPILER,runtime=RUNTIME,
             component=REL,contract=digest(contract),manifest=digest(manifest),recorded=recorded),
             scripts={name:digest((HERE/name).read_bytes()) for name in SCRIPTS},
             reference_147=prior_pin,changed_immediates=deltas,tools=versions,inputs=dict(public_core=raw.decode(),object_hex=image.object_bytes.hex(),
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
    parser.add_argument("--proof",type=Path,default=HERE.parent/"wsp147-proof")
    parser.add_argument("--query",help="print one exact SMT-LIB query after replay")
    main(parser.parse_args())
