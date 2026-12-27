"""Linux x86-64 and AArch64 shared libraries with independent ABI probes, no loading or execution."""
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
FLAGS = ("-shared","-Bsymbolic-functions","-z","noexecstack","-z","now","-z","relro",
         "--hash-style=both","-soname","libweighted.so","-o","libweighted.so","weighted.o","probe.o")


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
    parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6,smt,"linux")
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


def build(lld, x86, data, caller, other):
    with TemporaryDirectory(dir=HERE) as tmp:
        work = Path(tmp)
        emulation = "elf_x86_64" if x86 else "aarch64elf"
        def run(*args):
            return subprocess.run((lld,"-flavor","gnu",*args),cwd=tmp,capture_output=True,
                                  timeout=20,env={"PATH":"/usr/bin:/bin","LC_ALL":"C","TMPDIR":tmp})
        need(run("--version").stdout.startswith(b"LLD 20.1.8 "), "LLD version")
        (work/"weighted.o").write_bytes(data)
        (work/"probe.o").write_bytes(other)
        p = run("-m",emulation,*FLAGS)
        path = work/"libweighted.so"
        need(p.returncode and b"incompatible with" in p.stderr and not path.exists(), "foreign CPU control")
        (work/"probe.o").write_bytes(caller)
        p = run("-m",emulation,"--no-undefined",*FLAGS)
        need(p.returncode and b"undefined symbol: abort" in p.stderr and not path.exists(),"abort control")
        p = run("-m",emulation,*FLAGS)
        need(not p.returncode and not p.stdout and not p.stderr and
             {k.name for k in work.iterdir()}=={"weighted.o","probe.o","libweighted.so"} and
             (work/"weighted.o").read_bytes()==data and (work/"probe.o").read_bytes()==caller,
             "unexpected link outcome")
        return path.read_bytes()


def controls(raw,x86,obj,probe):
    from layout import inspect
    results = dict(wrong_probe_architecture="link refused",no_undefined="abort unresolved")
    for name,at,why in (
        ("machine",18,"ELF identity"),
        ("no_execute",64+56*2+4,"load permissions"),
        ("relro_extent",64+56*5+40,"RELRO coverage"),
        ("slot_symbol",0x2ac,"JUMP_SLOT"),
        ("slot_destination",0x2a0,"JUMP_SLOT"),
        ("slot_addend",0x2b0,"JUMP_SLOT"),
        ("slot_decode",0x402 if x86 else 0x454,
         "RIP-relative abort slot" if x86 else "A64 abort slot"),
        ("abort_branch",0x2c0+(184 if x86 else 216),"resolved text"),
        ("wrapper_branch",0x2c0+(264 if x86 else 308),"resolved text"),
        ("caller_branch",0x2c0+(293 if x86 else 344),"resolved text")):
        bad = bytearray(raw)
        bad[at] ^= 1
        try:
            inspect(bytes(bad),x86,obj,probe)
        except ValueError as exc:
            need(str(exc)==why,"unexpected control outcome: "+name)
            results[name]=why
        else:
            raise ValueError("accepted "+name)
    return results


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--checkout",type=Path,required=True)
    ap.add_argument("--lld",type=Path,required=True)
    ap.add_argument("--smt-dir",type=Path)
    args = ap.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        raise RuntimeError("use -I -B, no -O")
    if (sha256((PRIOR/"qualify.py").read_bytes()).hexdigest()!=QUALIFIER
            or sha256((PRIOR/"observed.json").read_bytes()).hexdigest()!=RECEIPT):
        raise ValueError("six-qual identity")
    q=runpy.run_path(str(PRIOR/"qualify.py"))
    root=args.checkout.resolve()
    files,verify=q["guard"](root)
    sys.path.insert(0,str(HERE))
    global need,sha
    from probe import TARGETS,IR,compile_probe,disassemble
    from layout import inspect,need,sha,CLIENT
    from machine import prove,merged
    from hepta.hia_safe_core import _Theory
    from hepta.hia_agent_assembly import assemble_program
    from tools.hia_portable_scalar_emulation import _linux_image
    if args.smt_dir:
        args.smt_dir.mkdir(exist_ok=False)
    matrix=json.loads((PRIOR/"observed.json").read_bytes())["matrix"]
    selected={}
    for count,label in ((6,"six"),(7,"seven")):
        raw=(PRIOR/("weighted-"+label+".zip")).read_bytes()
        need(sha(raw)==q["ARCHIVES"][count],"ZIP identity")
        with ZipFile(BytesIO(raw)) as f:
            need(len(set(f.namelist()))==len(f.namelist())==count+3,"bundle files")
            for key in ["source.hepta","program.core.hepta",*[s+".o" for s in TARGETS]]:
                data=f.read(key)
                need(selected.setdefault(key,data)==data,"bundle mismatch")
    source,core=selected["source.hepta"],selected["program.core.hepta"]
    need(sha(source)==q["SOURCE"] and sha(core)==q["CORE"]
         and (root/"examples/hia_program/portable_weighted.hepta").read_bytes()==source
         and assemble_program(source).canonical_bytes==core,"source and Core")
    fn,=json.loads(core)["functions"]
    clients={}
    for target in TARGETS:
        llvm,probe=compile_probe(target)
        x86=target==TARGETS[0]
        need(sha(probe)==CLIENT[x86] and (llvm,probe)==compile_probe(target),"client object identity")
        clients[x86]=probe
    results={}
    for target in TARGETS:
        x86=target==TARGETS[0]
        probe,other=clients[x86],clients[not x86]
        obj=selected[target+".o"]
        row=matrix[target]
        need(sha(obj)==row["sha256"] and len(obj)==row["bytes"],"HIA object identity")
        lld=args.lld.absolute()
        raw=build(lld,x86,obj,probe,other)
        need(build(lld,x86,obj,probe,other)==raw,"independent links")
        details,body,client=inspect(raw,x86,obj,probe)
        old,entry=_linux_image(obj,"weighted",x86)
        at=184 if x86 else 216
        origin=details["hidden_body"]
        need(sha(old)==row["resolved_sha256"] and entry==details["exports"]["weighted"]-origin
             and body[:at]+body[at+4:]==old[:at]+old[at+4:] and old!=body,
             "comparison against original resolved bytes")
        text=body+b"\xcc"*details["padding_bytes"]+client
        lines=disassemble(text,x86)
        gap=set(range(len(body),len(body)+details["padding_bytes"]))
        code=merged(body,client,x86,details)
        need(set(lines)==set(code)|gap and all(lines[k]=="int3" for k in gap),"LLVM boundaries")
        for site in details["input_relocations"]:
            delta=site["target"]-site["site"]-(5 if x86 else 0)
            need(lines[site["site"]-origin]==("callq " if x86 else "bl #")+str(delta),
                 "LLVM call target")
        prefix=("x86_" if x86 else "a64_")
        t=_Theory(z,180000)
        t.arguments(fn)
        proof=prove(t,fn,x86,details,body,client,
                    lambda term,want,key:query(term,want,prefix+key,args.smt_dir))
        results[target]=dict(abi="SysV AMD64" if x86 else "AAPCS64", object_sha256=sha(obj),
            object_text_sha256=row["text_sha256"],prior_resolved_sha256=sha(old),abort_patch_at=at,
            probe_ir_sha256=sha(IR%target.encode()),linked=details,proof=proof,disassembly=lines,
            controls=controls(raw,x86,obj,probe))
    report=dict(schema="weighted-linux-linked.v1",hepta=q["HEAD"],tree=q["TREE"],files=len(files),
        prior_sha256=RECEIPT,archives=q["ARCHIVES"],source_sha256=sha(source),core_sha256=sha(core),
        checker_sha256={k:sha((HERE/k).read_bytes()) for k in ("probe.py","layout.py","machine.py","verify.py")},
        targets=results,llvm=llvm,pyelftools=elftools.__version__,linker="LLD 20.1.8",link_flags=FLAGS,
        builds_per_target=2,solvers=dict(z3=z.get_version_string(),cvc5=cvc5.__version__),
        object_execution=False,emulation=False,linux_loader=False)
    need(verify()==files,"checkout changed")
    print(json.dumps(report,sort_keys=True,indent=2))


if __name__=="__main__":
    main()
