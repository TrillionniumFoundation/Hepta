"""Two Android ELF link modes, two exported entry points, no loading or execution."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import cvc5
import elftools
import z3 as z

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "six-qual"
QUALIFIER = "a88e72cee1c6e0a32947544a75ea8ff1913f5e101e0dc9415c0101e3c1a2db86"
RECEIPT = "e58c21f868e8eb0c5d6955b649ce45f51bb80fb67cd0cdbc95ff918f96b6c0c8"
TARGET = "aarch64-linux-android"
FLAGS = ("-m","aarch64elf","-shared","--no-undefined","-z","max-page-size=16384",
         "-z","common-page-size=16384","-z","noexecstack","-z","now","-z","relro",
         "--hash-style=both","-soname","libcheck.so")


def query(term, expected, name, folder):
    """Cross-check the same locally generated QF_BV obligation twice."""
    q = z.SolverFor("QF_BV",ctx=term.ctx)
    q.add(term)
    smt = "(set-logic QF_BV)\n" + q.sexpr() + "\n(check-sat)\n"
    q.set(timeout=30000)
    need(str(q.check()) == expected, "Z3 "+name)
    c = cvc5.Solver()
    c.setOption("tlimit-per","30000")
    parser = cvc5.InputParser(c)
    parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6,smt,"android")
    commands = []
    while True:
        command = parser.nextCommand()
        if command.isNull():
            break
        op = command.getCommandName()
        need(op in ("declare-fun","set-logic","assert","check-sat") and "check-sat" not in commands,
             "unexpected SMT command")
        commands.append(op)
        if op != "check-sat":
            need(not command.invoke(c,parser.getSymbolManager()), "solver parser")
    need(commands[0] == "set-logic" and commands[-2:] == ["assert","check-sat"]
         and commands.count("assert") == 1 and str(c.checkSat()) == expected, "cvc5 "+name)
    if folder:
        (folder / (name+".smt2")).write_bytes(smt.encode())
    return dict(z3=expected,cvc5=expected,smt2_sha256=sha(smt.encode()))


def build(lld, weighted):
    from probe import compile_probe
    from layout import object_text
    llvm,probe = compile_probe()
    body = object_text(weighted,False)
    caller = object_text(probe,True)
    with TemporaryDirectory(dir=HERE) as tmp:
        work = Path(tmp)
        def run(*args):
            return subprocess.run((lld,"-flavor","gnu",*args),cwd=tmp,timeout=25,capture_output=True,
                     env={"PATH":"/usr/bin:/bin","LC_ALL":"C","TMPDIR":tmp})
        need(run("--version").stdout.startswith(b"LLD 20.1.8 "),"LLD 20.1.8 required")
        (work/"probe.o").write_bytes(probe)
        (work/"weighted.o").write_bytes(weighted)
        bad = run(*FLAGS,"-o","bad.so","probe.o")
        need(bad.returncode and b"undefined symbol: weighted" in bad.stderr
             and not (work/"bad.so").exists(),"missing definition refusal")
        products = {}
        for name,opts in (("local",("-Bsymbolic-functions",)),("plt",())):
            r = run(*FLAGS,*opts,"-o",name+".so","probe.o","weighted.o")
            need(r.returncode==0 and not r.stderr and not r.stdout,"LLD link")
            products[name]=(work/(name+".so")).read_bytes()
        need({p.name for p in work.iterdir()}=={"probe.o","weighted.o","local.so","plt.so"}
             and (work/"probe.o").read_bytes()==probe and (work/"weighted.o").read_bytes()==weighted,
             "unexpected file or changed input")
    return llvm, probe, body, caller, products


def negative(probe, body, caller, products, linux, core):
    from hepta.hia_arm64_object_validation import validate_arm64_scalar_object
    from layout import object_text,inspect
    wrong = validate_arm64_scalar_object(core,linux,target=TARGET)
    need(not wrong["ok"] and wrong["status"]=="unsupported","foreign ELF rejected")
    result = {"linux_arm64_as_android":"unsupported","missing_weighted":"link refused"}

    def reject(raw,at,test,why):
        data = bytearray(raw)
        if at == 0x390+24:
            data[at] ^= 8      # DT_FLAGS, clear DF_BIND_NOW
            data[at+16] ^= 1   # DT_FLAGS_1, clear DF_1_NOW
        else:
            data[at] ^= 1
        try:
            test(bytes(data))
        except ValueError as exc:
            need(str(exc)==why,"unexpected rejection at "+str(at))
            return why
        raise ValueError("missed "+why)

    result["probe_addend"] = reject(probe,0xd0+16,lambda data:object_text(data,True),"CALL26")
    for name,mode,at,why in (
        ("wrong_architecture","local",18,"ELF header"),
        ("page_alignment","local",64+56+48,"PT_LOAD layout"),
        ("executable_missing","plt",64+56*2+4,"permissions"),
        ("executable_stack","plt",64+56*6+4,"program headers"),
        ("short_relro","plt",64+56*5+40,"RELRO coverage"),
        ("wrong_linked_bl","local",0x288,"CALL26 destination"),
        ("changed_body","plt",0x290+164,"linked text"),
        ("lazy_binding","plt",0x390+24,"dynamic tags or binding"),
        ("slot_address","plt",0x278,"JUMP_SLOT"),
        ("slot_type","plt",0x280,"JUMP_SLOT"),
        ("slot_symbol","plt",0x284,"JUMP_SLOT"),
        ("slot_addend","plt",0x288,"JUMP_SLOT"),
        ("initial_slot","plt",0x488,"initial GOT")):
        result[name]=reject(products[mode],at,lambda data:inspect(data,mode,body,caller),why)
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkout",type=Path,required=True)
    ap.add_argument("--lld",type=Path,required=True)
    ap.add_argument("--smt-dir",type=Path,help="new folder for independent SMT-LIB queries")
    args = ap.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        raise RuntimeError("use -I -B, without -O")
    if (sha256((PRIOR/"qualify.py").read_bytes()).hexdigest()!=QUALIFIER
            or sha256((PRIOR/"observed.json").read_bytes()).hexdigest()!=RECEIPT):
        raise ValueError("six-qual identity")
    q = runpy.run_path(str(PRIOR/"qualify.py"))
    root = args.checkout.resolve()
    files,verify = q["guard"](root)
    sys.path.insert(0,str(HERE))
    global sha,need
    from probe import TRIPLE,IR
    from layout import inspect,sha,need
    from model import prove
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_arm64_object_validation import validate_arm64_scalar_object as validate
    from hepta.hia_arm64_object_format import bind_supplied_arm64_scalar_object as bind
    if args.smt_dir:
        args.smt_dir.mkdir(exist_ok=False)
    matrix = json.loads((PRIOR/"observed.json").read_bytes())["matrix"]
    selected = {}
    for count,label in ((6,"six"),(7,"seven")):
        raw = (PRIOR/("weighted-"+label+".zip")).read_bytes()
        need(sha(raw)==q["ARCHIVES"][count],"ZIP identity")
        with ZipFile(BytesIO(raw)) as f:
            need(len(set(f.namelist()))==len(f.namelist())==count+3,"ZIP inventory")
            for key in ("source.hepta","program.core.hepta",TARGET+".o",q["ARM"]+".o"):
                data = f.read(key)
                need(selected.setdefault(key,data)==data,"inconsistent ZIP material")
    source,core = selected["source.hepta"],selected["program.core.hepta"]
    need(sha(source)==q["SOURCE"] and sha(core)==q["CORE"]
         and (root/"examples/hia_program/portable_weighted.hepta").read_bytes()==source
         and assemble_program(source).canonical_bytes==core,"source and Core")
    obj,linux = selected[TARGET+".o"],selected[q["ARM"]+".o"]
    row = matrix[TARGET]
    need(sha(obj)==row["sha256"] and len(obj)==row["bytes"]==856
         and sha(linux)==matrix[q["ARM"]]["sha256"],"object identity")
    official = q["result_check"](validate(core,obj,target=TARGET),core,obj)
    need(official==row["smt"],"object proof")
    built = build(args.lld.absolute(),obj)
    need(built == build(args.lld.absolute(),obj),"reproducible links")
    version,probe,body,caller,products = built
    need(bind(obj,"weighted",TARGET).text==body and sha(body)==row["text_sha256"],"project decoder")
    layouts = {name:inspect(data,name,body,caller) for name,data in products.items()}
    controls = negative(probe,body,caller,products,linux,core)
    fn, = json.loads(core)["functions"]
    proof = prove(fn,layouts["local"],layouts["plt"],lambda expr,want,key:query(expr,want,key,args.smt_dir))
    report = dict(schema="weighted-android-linked-v1",hepta=q["HEAD"],tree=q["TREE"],files=len(files),
        prior_sha256=RECEIPT,archives=q["ARCHIVES"],source_sha256=sha(source),core_sha256=sha(core),
        checker_sha256={k:sha((HERE/k).read_bytes()) for k in ("probe.py","layout.py","model.py","verify.py")},
        target=TARGET,backend=row["backend"],object_sha256=sha(obj),object_text_sha256=sha(body),
        object_relocations=0,object_proof=official,probe_triple=TRIPLE.decode(),probe_ir_sha256=sha(IR%TRIPLE),
        probe_obj_sha256=sha(probe),probe_relocation=dict(type="R_AARCH64_CALL26",offset=8,
        symbol="weighted",addend=0),llvm=version,pyelftools=elftools.__version__,
        linker="LLD 20.1.8",link_flags=FLAGS,extra_local=["-Bsymbolic-functions"],builds_per_mode=2,
        layouts={name:r[2] for name,r in layouts.items()},controls=controls,linked_proof=proof,
        solvers=dict(z3=z.get_version_string(),cvc5=cvc5.__version__),object_execution=False,
        emulation=False,jni=False,ndk=False,android_loader=False)
    need(verify()==files,"checkout changed")
    print(json.dumps(report,sort_keys=True,indent=2))


if __name__=="__main__":
    main()
