"""Rebuild the ARM64 compiler, inspect every exported symbol and run complete u8 tables."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import export_source as author
from checked_export import PRODUCT, prepare
from checked_binding import PRODUCT as PRIOR
from read_export import OBJECT_TARGET, bind_arm64_scalar_object, compare, trial_binding
from qualify_arm import LINUX, ANDROID, checked, need, pin, record
from hepta.hia_arm64_object_validation import validate_arm64_scalar_object

SOURCE = "c6e67ac89bd50607d5c23f00519db65d0fe6373caa01d31a03e7968e098a1f72"
BRIDGE = "6826b9dc5e6c947a6014d2875a2ad1f3ba380ef8a7024930f37e5ecc42cbabec"
TRIAL = "b3c88aed61208b7b89e4beccbbf1cd179d2afb2512ef91a2982d8f427a0ef8f9"
INVENTORY = "869ddc6704795994e60217631d15d7d8458b3943846382fb9b7355ad8b55dbbb"


def samples():
    previous = json.loads(checked(HERE.parent/"hia_a64_binding/inventory.json",INVENTORY))
    files = {}
    for row in previous["previous_exclusions"]:
        if row["status"] != "unsupported":
            continue
        raw = checked(author.src.ROOT/row["path"],row["source"]["sha256"])
        if b"program.v8" in raw.splitlines()[0] and raw.splitlines()[1].startswith(b"exports("):
            files[Path(row["path"]).stem] = (row["path"],raw)
    need(set(files)=={"baseline","candidate","negative","adjust","sum"},"five pinned files")
    return files


def expected(key):
    if key == "sum":
        return bytes((x+y)&255 for x in range(256) for y in range(256))
    if key == "adjust":
        return bytes(((x^255)+3)&255 for x in range(256))
    need(key in ("baseline","candidate","negative"),"known trial")
    return bytes((3*x+(2 if key=="negative" else 1))&255 for x in range(256))


def synthetic(params,ops,result,kind="u64",symbol="probe"):
    return (f"hia-asm.v2 hepta.hia.program.v8 scalar_trial\nexports({symbol})\n"
            f"fn {symbol}({params}) -> ({kind}) effects() entry(begin)\nblock begin(*)\n"
            + "".join("  "+op+"\n" for op in ops)+f"  ret({result})\nend\n").encode()


def boundaries():
    params = ",".join(f"x{i}:u32" for i in range(6))
    many = ["v0:u32 = int.sub.wrap(x0,x5)"]+[f"v{i}:u32 = int.mul.wrap(v{i-1},x4)" for i in range(1,64)]
    return {
        "zero_parameters":synthetic("",["one:u64 = const 18446744073709551615"],"one"),
        "zero_operations":synthetic("x:u8",[],"x","u8"),
        "six_params_and_64_operations":synthetic(params,many,"v63","u32"),
        "bits":synthetic("x:u64,y:u64",["a:u64 = bit.and(x,y)","b:u64 = bit.or(x,y)",
                                      "c:u64 = bit.xor(a,b)"],"c"),
        "mixed":synthetic("x:u64,y:u8",["a:u8 = const 255","b:u8 = int.sub.wrap(a,y)"],"b","u8"),
    }


def controls(sample):
    a = sample.replace
    return {
        "multiple_exports":a(b"exports(combine)",b"exports(combine,more)"),
        "no_exports":a(b"exports(combine)\n",b""),
        "name_mismatch":a(b"exports(combine)",b"exports(mismatch)"),
        "reserved_start":a(b"combine",b"_start"),
        "private":a(b"combine",b"__combine"),
        "effect":a(b"effects()",b"effects(trap)"),
        "unbound":a(b"wrap(a,b)",b"wrap(a,z)"),
        "self_reference":a(b"wrap(a,b)",b"wrap(a,answer)"),
        "duplicate":a(b"answer:u8",b"a:u8"),
        "mismatched_width":a(b"answer:u8",b"answer:u32"),
        "result_width":a(b"-> (u8)",b"-> (u32)"),
        "bad_block":a(b"begin(*)",b"elsewhere(*)"),
        "reversed_block":a(b"begin(*)",b"begin(b:u8,a:u8)"),
        "trailing":a(b"end\n",b"end\nend\n"),
        "operand_count":a(b"wrap(a,b)",b"wrap(a,b,a)"),
        "different_operation":a(b"int.add.wrap",b"int.div.checked"),
        "u8_overflow":a(b"int.add.wrap(a,b)",b"const 256"),
        "u32_overflow":synthetic("",["x:u32 = const 4294967296"],"x","u32"),
        "u64_overflow":synthetic("",["x:u64 = const 18446744073709551616"],"x"),
        "bool":synthetic("",["x:bool = const true"],"x","bool"),
        "seven_params":synthetic(",".join(f"x{i}:u64" for i in range(7)),[],"x0"),
        "65_operations":synthetic("",[f"x{i}:u64 = const {i}" for i in range(65)],"x0"),
        "129_character_symbol":synthetic("x:u64",[],"x",symbol="a"*129)
    }


def public_validation(key, raw, obj):
    source = author.src.asm.assemble_program(raw).canonical_bytes
    result = validate_arm64_scalar_object(source,obj,target=OBJECT_TARGET)
    if key == "adjust":
        need(not result["ok"] and result["status"]=="unsupported", "original proof boundary")
    else:
        need(result["ok"] and len(result["obligations"])==5,"repository scalar object solver")
    rows = [{k:ob[k] for k in ("name","expected","result","smt2_sha256")} for ob in result["obligations"]]
    return dict(status=result["status"],obligations=rows)


def build_trial(out, key, obj, clang, linker):
    mode = {"sum":"SUM","adjust":"ADJUST"}.get(key,"AFFINE")
    caller, object_file, final = key+".caller.o",key+".o",key+".elf"
    (out/object_file).write_bytes(obj)
    commands = [
        [clang,"--target=aarch64-linux-gnu","-O2","-ffreestanding","-fno-stack-protector","-fno-builtin",
         "-fno-pic","-D"+mode,"-c","trial.c","-o",caller],
        [linker,"-static","-e","_start","--build-id=none","-z","noexecstack",caller,object_file,"-o",final]]
    for command in commands:
        p = subprocess.run(command,cwd=out,env={"PATH":""},capture_output=True,timeout=30)
        need(p.returncode==0 and not p.stdout and not p.stderr, "C trial " + str(p.stderr[:160]))
    need((out/object_file).read_bytes()==obj, "object file changed while linking")
    return (out/final).read_bytes(),record((out/caller).read_bytes())


def replay(args):
    root = author.src.ROOT
    out = args.out.resolve()
    need(not out.is_relative_to(root) and not out.is_relative_to(HERE), "new external output")
    out.mkdir(mode=0o700, parents=True)
    qemu = args.qemu.resolve(strict=True)
    qpin = pin(qemu.read_bytes())

    clang, linker = args.clang.absolute(),args.linker.absolute()
    external = {"clang":pin(clang.read_bytes()), "linker":pin(linker.read_bytes()), "qemu":qpin}
    data = checked(HERE/"export.hepta",SOURCE)
    (out/"trial.c").write_bytes(checked(HERE/"trial.c",TRIAL))
    need(data == author.assembly(), "HIA source")
    machine = prepare(data,executable=True)
    need(machine == author.src.oracle(data) and pin(machine) == PRODUCT, "predecessor encoding")
    cases = samples()
    tools, calls, records = {}, [], []

    def install(name, image, digest, *, arm=True):
        need(pin(image) == digest, "tool " + name)
        path = out/name
        with path.open("xb") as file:
            file.write(image)
        path.chmod(0o500)
        tools[name] = (path, digest, arm)
        return name

    def launch(name, raw, expected=None, *, digest=None, status=0, label=None):
        file, image, arm = tools[name]
        checked(file,image)
        need(expected is not None or digest, "output expectation")
        command = [qemu,file] if arm else [file]
        p = subprocess.run(command, input=raw, capture_output=True, env={"PATH":""}, timeout=60, cwd=out)
        need(p.returncode == status and not p.stderr, "status " + str((name,label,p.returncode)))
        need(expected is None or p.stdout == expected, "output " + str((name,label)))
        need(digest is None or pin(p.stdout) == digest, "output digest " + str((name,label)))
        calls.append(dict(tool=name, input=record(raw), output=record(p.stdout), status=status, label=label))
        return p.stdout

    prior = install("previous",args.seed.read_bytes(),PRIOR)
    tool = prior
    for i in range(4):
        tool = install("stage"+str(i), launch(tool,data,machine), PRODUCT)
    bridges = []
    if args.linux_assembler:
        need(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux bridge")
        bridges.append(install("linux",args.linux_assembler.read_bytes(),LINUX,arm=False))
    if args.android_assembler:
        bridges.append(install("android",args.android_assembler.read_bytes(),ANDROID))
    for name in bridges:
        bridge = launch(name,data,digest=BRIDGE)
        if name == "linux":
            install("x86-to-arm",bridge,BRIDGE,arm=False)
            launch("x86-to-arm",data,machine)
    tables, texts = {}, {}
    for key, (path,raw) in cases.items():
        launch(prior,raw,b"",status=2,label=path)
        obj = launch(tool,raw,prepare(raw),label=path)
        if "x86-to-arm" in tools:
            launch("x86-to-arm",raw,obj,label=path)
        program = author.src.asm.assemble_program(raw)
        symbol, = program.as_dict()["exports"]
        bound = bind_arm64_scalar_object(obj,symbol,OBJECT_TARGET)
        texts[key] = bound.text
        official = public_validation(key,raw,obj)
        image,caller = build_trial(out,key,obj,clang,linker)
        linked = trial_binding(raw,obj,image)
        install(key,image,pin(image))
        tables[key] = launch(key,b"",expected(key))
        records.append(dict(key=key,path=path,source=record(raw),symbol=symbol,object=record(obj),text=record(bound.text),
                            caller=caller,linked_function=linked,public_object_check=official,table=record(tables[key])))
    need(tables["baseline"]==tables["candidate"] and
         all(a!=b for a,b in zip(tables["baseline"],tables["negative"],strict=True)),"all affine results")
    refuted = compare(cases["candidate"][1],texts["negative"])
    need(refuted["result"]=="sat" and refuted["counterexample"]["actual"]!=refuted["counterexample"]["expected"],
         "negative linked function refutation")
    extra = {}
    for key,raw in boundaries().items():
        obj = launch(tool,raw,prepare(raw),label=key)
        text = bind_arm64_scalar_object(obj,"probe",OBJECT_TARGET).text
        extra[key] = compare(raw,text)
        need(extra[key]["result"]=="unsat", "boundary semantics " + key)
    invalid = controls(cases["sum"][1])
    for key,bad in invalid.items():
        try:
            prepare(bad)
        except ValueError:
            pass
        else:
            raise ValueError("admitted invalid object " + key)
        launch(tool,bad,b"",status=2,label=key)
    for file,digest,_ in tools.values():
        checked(file,digest)
    checked(qemu,qpin)
    checked(out/"trial.c",TRIAL)
    need(external["clang"]==pin(clang.read_bytes()) and external["linker"]==pin(linker.read_bytes()),"stable C tools")
    return dict(schema="hia.experimental.arm64-export.v1",status="PASS",execution="Linux and QEMU AArch64",
                device_execution=False,physical_device_qualified=False,external_assembler_for_hia_objects=False,
                linker_for_c_trial_only=True,default_abi_changed=False,external_tools=external,
                source=record(data),native_generations=3,object_layout_profile=OBJECT_TARGET,
                full_compiler_proved=False,full_executable_proved=False,negative_controls=len(invalid),
                records=records,refuted=refuted,additional_semantic_checks=extra,
                enumerated_inputs=sum(map(len,tables.values())),negative_affine_differences=256,
                calls=calls,tools={k:v[1] for k,v in tools.items()},
                sources={k:pin((HERE/k).read_bytes()) for k in
                         ("export_source.py","checked_export.py","read_export.py","qualify_export.py","trial.c")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seed",type=Path)
    parser.add_argument("qemu",type=Path)
    parser.add_argument("clang",type=Path)
    parser.add_argument("linker",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--linux-assembler",type=Path)
    parser.add_argument("--android-assembler",type=Path)
    args = parser.parse_args()
    report = replay(args)
    raw = json.dumps(report,sort_keys=True,indent=2).encode()+b"\n"
    (args.out/"observation.json").write_bytes(raw)
    print(pin(raw),len(report["calls"]))
