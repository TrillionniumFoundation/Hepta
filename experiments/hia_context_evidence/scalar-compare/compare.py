"""Static all-input comparison of 47 fixed x86-64 SysV functions. No linking or target execution."""
import argparse
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import arithmetic
import machine
from references import CAPTURE, CPP, RUST, check, command, compile_both, digest, generate, original

# The built-in replay is strictly for these two captured objects, independently of the stored report.
ARTIFACTS = {"cpp":"302c9aa7c8d5b15597f155fb81eb6346f40a84aeb5d8bcfb261d6ea724341dbc",
             "rust":"33bd99fb97cbbd92f7158b5f1d489c9bc106fb80bca5120e5ef7c5f42420bfe4"}


def wire(value):
    return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def pin(path):
    with Path(path).open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def tool_ids(rustc,gxx):
    rust = command(rustc,["-Vv"],HERE)
    cpp = command(gxx,["--version"],HERE).splitlines()[0]
    check("host: x86_64-unknown-linux-gnu" in rust and "release: 1.95.0" in rust and
          command(gxx,["-dumpmachine"],HERE)=="x86_64-linux-gnu" and
          command(gxx,["-dumpfullversion"],HERE)=="14.2.0","expected Rust 1.95 / GCC 14.2 x86-64 Linux")
    root = Path(command(rustc,["--print","sysroot"],HERE))
    driver, = (root/"lib").glob("librustc_driver-*.so")
    llvm, = (root/"lib").glob("libLLVM.so.*")
    cc1 = Path(command(gxx,["-print-prog-name=cc1plus"],HERE))
    assembler = shutil.which(command(gxx,["-print-prog-name=as"],HERE),path="/usr/bin:/bin")
    check(assembler is not None,"GNU as not resolved")
    return {"rust":{"version":rust.splitlines(),"rustc_sha256":pin(rustc),
                    "driver_sha256":pin(driver),"llvm_sha256":pin(llvm)},
            "cpp":{"version":cpp,"gxx_sha256":pin(gxx),"cc1plus_sha256":pin(cc1),"as_sha256":pin(assembler)}}


def controls(bodies, programs):
    word,expected = programs["weighted"]
    controls = []
    for lang,code in (("hia","4829c8"),("cpp","4829ca"),("rust","4829c8")):
        original = bodies[lang]["weighted"]
        sub = bytes.fromhex(code)
        check(original.count(sub)==1,"weighted control opcode changed")
        bad = original.replace(sub,bytes.fromhex("4801"+code[-2:]))
        actual,_,_ = arithmetic.model(bad,word)
        example = [7,6,9,2]
        check(expected.evaluate(example)==49 and actual.evaluate(example)==53,"control values differ")
        try:
            arithmetic.prove(bad,word,expected)
        except machine.Unsupported as error:
            check(str(error)=="polynomial identity not established","wrong control refusal")
            controls.append(dict(language=lang,case="weighted",change="sub_to_add",witness=example,
                                 expected=49,changed=53,reason=str(error)))
        else:
            raise ValueError("arithmetic error accepted")
    dag = bodies["rust"]["dag06"]
    check(dag.count(bytes.fromhex("48c1e020"))==1,"Rust low-word fixture changed")
    altered = dag.replace(bytes.fromhex("48c1e020"),bytes.fromhex("48c1e01f"))
    try:
        arithmetic.prove(altered,*programs["dag06"])
    except machine.Unsupported as error:
        check(str(error)=="insufficient proven precision for RAX","narrow result was overclaimed")
        controls.append(dict(language="rust",case="dag06",change="shl_32_to_31",reason=str(error)))
    else:
        raise ValueError("insufficient precision accepted")
    for label,body,why in (("early_return",b"\xc3\xc3","early RET"),
                           ("uninitialized",bytes.fromhex("4c89d8c3"),"uninitialized register")):
        try:
            arithmetic.model(body,1)
        except machine.Unsupported as error:
            check(str(error)==why,"bad model control")
            controls.append(dict(case=label,reason=why))
        else:
            raise ValueError("bad instruction stream accepted")
    return controls


def assess(cases, objects):
    check({k:digest(v) for k,v in objects.items()}==ARTIFACTS,"compiler output differs from frozen comparison")
    names = {r["case"] for r in cases}
    bodies = {"hia":{r["case"]:bytes.fromhex(r["assessment"]["text_hex"]) for r in cases}}
    for compiler in ("cpp","rust"):
        bodies[compiler] = machine.extract(objects[compiler],names)
    programs = {}
    results = []
    stats = {}
    for lang,functions in bodies.items():
        stats[lang] = dict(functions=len(functions),body_bytes=sum(map(len,functions.values())),
                           instructions=Counter(),narrow_value_cases=[])
    for case in cases:
        name = case["case"]
        arity,expected = programs[name] = arithmetic.source(case)
        check(arity==case["assessment"]["proof"]["arguments"],"arity mismatch")
        row = dict(name=name,source_sha256=case["source_sha256"],arguments=arity,
                   canonical_core_sha256=case["assessment"]["proof"]["core_sha256"],
                   source_polynomial=expected.record(),functions={})
        for lang,functions in bodies.items():
            body = functions[name]
            result = arithmetic.prove(body,arity,expected)
            if lang=="hia":
                check(result["instructions"]==case["assessment"]["proof"]["instructions"],
                      "HIA decoder disagrees with retained proof")
            if result["low_precision_steps"]:
                stats[lang]["narrow_value_cases"].append(name)
            stats[lang]["instructions"].update(x.split()[0] for x in result["instructions"])
            row["functions"][lang] = dict(body_hex=body.hex(),body_bytes=len(body),body_sha256=digest(body),
                                         **result)
        results.append(row)
    matches = {}
    for left,right in (("hia","cpp"),("hia","rust"),("cpp","rust")):
        def length(name,language):
            return len(bodies[language][name])
        exact = sorted(n for n in names if bodies[left][n]==bodies[right][n])
        shorter = sum(length(n,left)<length(n,right) for n in names)
        longer = sum(length(n,left)>length(n,right) for n in names)
        matches[f"{left}_vs_{right}"] = dict(identical=exact,equal_bytes=len(exact),
            different_bytes_equivalent=len(names)-len(exact),left_shorter=shorter,
            same_length=len(names)-shorter-longer,left_longer=longer)
    return {"schema":"hia.external.u64-static-compare.v1","executed":False,"timed":False,
            "abi":"x86_64-linux-gnu SysV, 1..6 u64 register arguments, one u64 return",
            "campaign_sha256":CAPTURE,
            "inputs":{p:pin(HERE/p) for p in ("reference.rs","reference.cpp","references.py",
                                             "machine.py","arithmetic.py","compare.py")},
            "compiler_flags":{"rust":list(RUST),"cpp":list(CPP)},
            "objects":{name:dict(sha256=digest(raw),bytes=len(raw),hex=raw.hex()) for name,raw in objects.items()},
            "summary":{"functions_proved":sum(len(r["functions"]) for r in results),
                       "cases":len(results),"unsupported_instructions":[],"totals":stats,"comparison":matches},
            "proofs":results,"negative_controls":controls(bodies,programs)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--campaign",type=Path,default=HERE.parent/"scalar-general/campaign.json")
    sub = parser.add_subparsers(dest="action",required=True)
    build = sub.add_parser("capture")
    build.add_argument("--rustc",required=True,type=Path)
    build.add_argument("--gxx",type=Path,default=Path("/usr/bin/g++"))
    replay = sub.add_parser("replay")
    replay.add_argument("report",type=Path)
    args = parser.parse_args()
    check(sys.flags.isolated and sys.dont_write_bytecode and __debug__,"run with -I -B")
    cases = original(args.campaign)
    files = generate(cases)
    check(all((HERE/k).read_bytes()==v for k,v in files.items()),"reference source mismatch")
    objdump = Path("/usr/bin/objdump")
    if args.action=="capture":
        rustc,gxx = args.rustc.absolute(),args.gxx.absolute()
        ids = tool_ids(rustc,gxx)
        objects = compile_both(cases,rustc,gxx)
        check(objects==compile_both(cases,rustc,gxx) and ids==tool_ids(rustc,gxx),"repeat build differs")
        report = assess(cases,objects)
        report.update(compilers=ids,repeat_build_equal=True,objdump_sha256=pin(objdump),
                      objdump_version=command(objdump,["--version"],HERE).splitlines()[0])
        sys.stdout.buffer.write(wire(report))
    else:
        raw = args.report.read_bytes()
        check(len(raw)<2**20,"capture too large")
        report = json.loads(raw)
        check(wire(report)==raw,"report must have canonical encoding")
        objects = {k:bytes.fromhex(row["hex"]) for k,row in report["objects"].items()}
        fresh = assess(cases,objects)
        meta = {"compilers","repeat_build_equal","objdump_sha256","objdump_version"}
        check(set(report)==set(fresh)|meta and wire({k:report[k] for k in fresh})==wire(fresh),
              "recomputed assessment differs")
        sys.stdout.buffer.write(wire(dict(schema="hia.external.u64-static-replay.v1",
            report_sha256=digest(raw),objdump_sha256=pin(objdump),compiled=False,executed=False,
            compiler_provenance_rechecked=False,summary=fresh["summary"],negative_controls=len(fresh["negative_controls"]))))


if __name__=="__main__":
    main()
