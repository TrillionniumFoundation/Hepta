"""Three Apple targets, two linked entry points, no loading or execution."""
import argparse
from hashlib import sha256
from io import BytesIO
from itertools import permutations
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import cvc5
import z3 as z

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "six-qual"
QUALIFIER = "a88e72cee1c6e0a32947544a75ea8ff1913f5e101e0dc9415c0101e3c1a2db86"
RECEIPT = "e58c21f868e8eb0c5d6955b649ce45f51bb80fb67cd0cdbc95ff918f96b6c0c8"
OPTIONS = ("-Z","-no_adhoc_codesign","-fatal_warnings","-undefined","error",
           "-exported_symbol","_hia_probe","-exported_symbol","_weighted",
           "probe.o","weighted.o","-o","check.dylib")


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
    parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6,smt,"apple")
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


def link(lld,platform,inputs, *, mismatch=False):
    """Only the fixed, already-checked objects are passed to the linker."""
    with TemporaryDirectory(dir=HERE) as directory:
        work = Path(directory)
        def run(*params):
            return subprocess.run((lld,"-flavor","darwin",*params),cwd=directory,
                capture_output=True,timeout=30,env={"PATH":"/usr/bin:/bin","LC_ALL":"C","TMPDIR":directory})
        for name,data in inputs.items():
            (work/name).write_bytes(data)
        need(run("--version").stdout.startswith(b"LLD 20.1.8 "),"LLD 20.1.8 required")
        r = run("-arch","arm64","-dylib","-platform_version",platform,str(TARGETS[platform][2])+".0",
                "0.0",*OPTIONS)
        output = work/"check.dylib"
        if r.returncode:
            need(mismatch and b"has platform" in r.stderr and b"different from target platform" in r.stderr
                 and not output.exists(),"unexpected linker error")
            return None
        need(not r.stderr and not r.stdout and all((work/k).read_bytes()==v for k,v in inputs.items())
             and {f.name for f in work.iterdir()}==set(inputs)|{"check.dylib"}, "link products")
        return output.read_bytes()


def controls(pairs, originals, lld):
    from macho import object_text,linked
    outcomes = []
    for current,other in permutations(TARGETS,2):
        for side in ("weighted.o","probe.o"):
            crossed = dict(pairs[current])
            crossed[side] = pairs[other][side]
            try:
                object_text(crossed[side],current,side=="probe.o")
            except ValueError as exc:
                need(str(exc)=="Apple platform or deployment target","wrong cross refusal")
            else:
                raise ValueError("platform crossover accepted")
            output = link(lld,current,crossed,mismatch=True)
            if "macos" in (current,other):
                need(output is None,"expected LLD mismatch refusal")
                marker = "refused"
            else:
                need(output == originals[current],"expected LLD iOS device/simulator equivalence")
                marker = "accepted_identical_output"
            outcomes.append(dict(requested=current,substitute=other,file=side,
                                 checker="refused",darwin_lld=marker))

    # One concrete image mutation for each check. None is linked or executed.
    ref = pairs["ios"]
    linked_bytes = originals["ios"]
    body = object_text(ref["weighted.o"],"ios",False)
    caller = object_text(ref["probe.o"],"ios",True)

    def reject(data, pos, test, why):
        bad = bytearray(data)
        bad[pos] ^= 1
        try:
            test(bytes(bad))
        except ValueError as exc:
            need(why==str(exc), "wrong rejection for "+why)
            return why
        raise ValueError("missed "+why)

    def image(raw):
        linked(raw,"ios",body,caller)

    mutations = {
        "probe_relocation": reject(ref["probe.o"],340,
                 lambda data:object_text(data,"ios",True),"ARM64_RELOC_BRANCH26"),
        "unexpected_body_relocation": reject(ref["weighted.o"],164,
                 lambda data:object_text(data,"ios",False),"object text or relocation extent"),
        "incorrect_minimum": reject(linked_bytes,494,image,"Apple platform or deployment target"),
        "segment_permissions": reject(linked_bytes,92,image,"segment permissions"),
        "dynamic_fixup": reject(linked_bytes,0x8000+16,image,"nonempty dynamic fixups"),
        "trie_address": reject(linked_bytes,0x8030+30,image,"entry disagreement"),
        "function_start": reject(linked_bytes,0x8058,image,"function starts"),
        "branch": reject(linked_bytes,0x4008,image,"linked branch, padding or HIA text"),
        "body": reject(linked_bytes,0x4000+164,image,"linked branch, padding or HIA text"),
        "padding": reject(linked_bytes,0x4000+24,image,"linked branch, padding or HIA text"),
    }
    return dict(crossed_inputs=outcomes,structural=mutations)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkout",type=Path,required=True)
    ap.add_argument("--lld",type=Path,required=True,help="trusted LLD 20.1.8 universal driver")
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
    global TARGETS,need,sha
    from probe import TARGETS,IR,compile_probe
    from macho import object_text,linked,need,sha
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
        need(sha(raw) == q["ARCHIVES"][count],"ZIP identity")
        with ZipFile(BytesIO(raw)) as f:
            need(len(set(f.namelist())) == len(f.namelist()) == count+3, "ZIP inventory")
            keys = [t+".o" for _,_,_,t in TARGETS.values() if count==7 or t!=q["SIM"]]
            if count==6:
                need(q["SIM"]+".o" not in f.namelist(),"unexpected simulator")
            for key in ["source.hepta","program.core.hepta",*keys]:
                data = f.read(key)
                need(selected.setdefault(key,data)==data,"inconsistent ZIP material")
    source,core = selected["source.hepta"],selected["program.core.hepta"]
    need(sha(source)==q["SOURCE"] and sha(core)==q["CORE"]
         and (root/"examples/hia_program/portable_weighted.hepta").read_bytes()==source
         and assemble_program(source).canonical_bytes==core,"source and Core")
    lld = args.lld.absolute()
    records,inputs,outputs = {},{},{}
    texts = set()
    for name,(triple,p,minimum,target) in TARGETS.items():
        raw = selected[target+".o"]
        row = matrix[target]
        need(sha(raw)==row["sha256"] and len(raw)==row["bytes"]==515,"HIA identity")
        body = object_text(raw,name,False)
        need(bind(raw,"weighted",target).text == body and sha(body)==row["text_sha256"],"project text identity")
        official = q["result_check"](validate(core,raw,target=target),core,raw)
        need(official==row["smt"],"project proof identity")
        version,probe = compile_probe(name)
        caller = object_text(probe,name,True)
        inputs[name] = {"probe.o":probe,"weighted.o":raw}
        data = link(lld,name,inputs[name])
        again = compile_probe(name)
        need(again==(version,probe) and link(lld,name,{"probe.o":again[1],"weighted.o":raw})==data,
             "repeat link")
        text,details = linked(data,name,body,caller)
        outputs[name] = data
        texts.add(text)
        records[name] = dict(target=target,platform=p,minimum_os=minimum,sdk_field=0,object_sha256=sha(raw),
            object_text_sha256=sha(body),object_export="_weighted",object_relocations=0,object_proof=official,
            caller_ir_sha256=sha(IR%triple.encode()),caller_obj_sha256=sha(probe),llvm=version,
            probe_relocation=dict(type="ARM64_RELOC_BRANCH26",offset=8,symbol="_weighted"),**details)
    need(len(texts)==1,"distinct linked instructions")
    controls_result = controls(inputs,outputs,lld)
    fn, = json.loads(core)["functions"]
    proof = prove(fn,texts.pop(),lambda expr,want,key:query(expr,want,key,args.smt_dir))
    result = dict(schema="weighted-apple-linked-pair.v1",hepta=q["HEAD"],tree=q["TREE"],files=len(files),
        prior_sha256=RECEIPT,archives=q["ARCHIVES"],source_sha256=sha(source),core_sha256=sha(core),
        checker_sha256={k:sha((HERE/k).read_bytes()) for k in ("probe.py","macho.py","model.py","verify.py")},
        targets=records,controls=controls_result,linked_layouts=1,linked_proof=proof,
        linker="LLD 20.1.8",link_options=OPTIONS,builds_per_target=2,solvers=dict(z3=z.get_version_string(),
        cvc5=cvc5.__version__),native_execution=False,simulator_execution=False,emulation=False,
        apple_sdk=False,signing=False)
    need(verify()==files,"checkout changed")
    print(json.dumps(result,indent=2,sort_keys=True))


if __name__=="__main__":
    main()
