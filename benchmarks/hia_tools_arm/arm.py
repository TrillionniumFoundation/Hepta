"""Validate the actual MCP-supplied ARM64 bytes. Only the fixed ELF test set runs under QEMU."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from tools.qualify_hia_android_arm64_scalar import elf_function, validate_android_observer
from tools.qualify_hia_macos_arm64_scalar import fixtures, canonical, _fixture_include, file_hash
from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
from hepta.hia_arm64_scalar import emit_macos_arm64_scalar_object
from hepta.hia_arm64_object_format import bind_arm64_scalar_object
from hepta.hia_program import verify_program, execute_program

COMMIT = "dce7ca4e3309c7f05ba58c1129c1f67e88605928"
IMAGE = "d994f7fb65424a24f23b793a4acc8315396d7b7145ffb80530356129c1a08591"
TARGETS = {"aarch64-linux-android": emit_android_arm64_scalar_object,
           "arm64-apple-macos13": emit_macos_arm64_scalar_object}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(raw):
    return sha256(raw).hexdigest()


def session(exe, work, workload):
    require(file_hash(exe) == IMAGE, "native image")
    wire, spec = [], []

    def frame(method, params, notify=False):
        msg = dict(jsonrpc="2.0", method=method, params=params)
        if not notify:
            msg.update(id=len(wire))
        wire.append(canonical(msg))

    frame("initialize", dict(protocolVersion="2025-11-25", capabilities={},
                             clientInfo=dict(name="arm64-corpus", version="1")))
    frame("notifications/initialized", {}, notify=True)
    frame("tools/list", {})
    for f in workload:
        name, doc = f["name"], f["document"]
        src = render_assembly(doc)
        named = render_assembly(dict(doc, exports=[name]))
        checked = verify_program(canonical(doc))
        for case in f["cases"]:
            ref = execute_program(checked, name, case["arguments"], max_steps=128)
            require(ref["status"] == "returned" and ref["values"] == [case["expected"]], name)
        for target, emit in TARGETS.items():
            spec.append((name, target, src, named, emit(assemble_program(src)).object_bytes))
            for tool, source in (("hia_check_assembly",src), ("hia_assemble",src), ("hia_assemble",named)):
                frame("tools/call", dict(name=tool,arguments=dict(target=target,source=source)))
    frame("ping", {})
    request = b"".join(wire)
    p = subprocess.run([exe,"mcp"], input=request, capture_output=True, env={"PATH":"","LANG":"C"},
                       cwd=work, timeout=90)
    require(p.returncode == 0 and not p.stderr and p.stdout.endswith(b"\n") and not list(work.iterdir())
            and file_hash(exe) == IMAGE, "transport")
    replies = list(map(json.loads,p.stdout.splitlines()))
    require(all(x["jsonrpc"] == "2.0" for x in replies) and
            [x["id"] for x in replies] == [0]+list(range(2,70)), "ids")
    require(replies[0]["result"]["protocolVersion"]=="2025-11-25" and replies[-1]["result"]=={}, "session")
    names = [x["name"] for x in replies[1]["result"]["tools"]]
    require(names[1:3] == ["hia_check_assembly","hia_assemble"], "discovery")
    supplied, records = {}, []
    for i, (name, target, src, named, reference) in enumerate(spec):
        check, a, b = [x["result"] for x in replies[2+3*i:5+3*i]]
        require(all(r["isError"] is False for r in (check,a,b)) and a==b, name)
        obj = bytes.fromhex(a["content"][0]["text"])
        require(obj == reference, name)
        bound = bind_arm64_scalar_object(obj,name,target)
        supplied[name,target] = (obj,bound.text)
        records.append(dict(name=name, target=target, source=sha(src.encode()), explicit=sha(named.encode()),
                            object=sha(obj), size=len(obj), text=sha(bound.text), text_bytes=len(bound.text)))
    require(len(supplied)==len(records)==22, "count")
    for f in workload:
        require(len({supplied[f["name"],t][1] for t in TARGETS}) == 1, f["name"])
    return supplied,dict(native=IMAGE, request=sha(request), response=sha(p.stdout), calls=66, records=records)


def prove(work, workload, supplied):
    from hepta.hia_arm64_object_validation import validate_arm64_scalar_object
    from copy import deepcopy
    certificates, wrong = [], []
    for f in workload:
        name = f["name"]
        for target in TARGETS:
            obj, text = supplied[name,target]
            raw = canonical(f["document"])
            query = work/("queries-"+str(len(certificates)))
            proof = validate_arm64_scalar_object(raw, obj, target=target, query_directory=query)
            require(proof["ok"] and proof["status"]=="smt_validated_not_executed", (name,proof.get("error")))
            require(proof["checker_before"]==proof["checker_after"] and
                    proof["solver_before"]==proof["solver_after"] and proof["solver_before"]["version"]=="4.15.4"
                    and proof["input_sha256"]==sha(raw) and proof["object_sha256"]==sha(obj) and
                    proof["object_binding"]["text_sha256"]==sha(text), "binding")
            require(not any(proof["scope"][x] for x in (
                "re_emission_used","native_execution_observed","whole_isa_proved","whole_abi_proved",
                "fp_simd_proved","lean_kernel_proved","adopted","mcp_arm_proof_enabled")), "scope")
            rows = proof["obligations"]
            require([r["result"] for r in rows] == ["sat"]+4*["unsat"], "obligations")
            for r in rows:
                require(sha(r["smt2"].encode())==r["smt2_sha256"]==file_hash(query/r["query_file"]), name)
            machine = proof["machine"]
            certificates.append(dict(name=name,target=target,object=sha(obj),text=sha(text),core=sha(raw),
                checker=proof["checker_before"]["sha256"],z3=proof["solver_before"]["library"]["sha256"],
                instructions=machine["instructions_executed"],stack=machine["stack_bytes"],
                queries=[{k:r[k] for k in ("name","result","smt2_sha256")} for r in rows]))
            other = next(t for t in TARGETS if t!=target)
            cross = validate_arm64_scalar_object(raw,obj,target=other)
            require(not cross["ok"] and not cross["obligations"], "format control")
            if name.endswith("_added"):
                different = deepcopy(f["document"])
                different["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"]=0
                alt = canonical(different)
                negative = validate_arm64_scalar_object(alt,obj,target=target)
                q = negative["obligations"]
                require(negative["status"]=="refuted" and not negative["ok"] and [r["result"] for r in q]==["sat"]+3*["unsat"]+["sat"]
                        and q[-1]["name"]=="full_x0_equals_zero_extended_core_result", "changed spec")
                w = q[-1]["witness"]
                mask = (1 << int(f["type"][1:]))-1
                require(w["expected_x0"] == (w["x0"] & mask) and w["actual_x0"] == ((w["x0"]-1) & mask),name)
                wrong.append(dict(name=name,target=target,core=sha(alt),object=sha(obj),
                                  witness={k:w[k] for k in ("x0","expected_x0","actual_x0")},query=q[-1]["smt2_sha256"],result=q[-1]["result"]))
    require(len(certificates)==22 and len(wrong)==6,"control count")
    print("SMT",len(certificates),len(wrong),flush=True)
    return dict(certificates=certificates,negative=wrong,other_format_refused=22)


def observe(work, workload, supplied):
    def run(*args):
        p = subprocess.run(args,cwd=work,capture_output=True,timeout=40,stdin=subprocess.DEVNULL,
                           env={"LANG":"C","PATH":"/usr/bin:/bin"})
        require(p.returncode==0 and not p.stderr, (args[0],p.returncode,p.stderr[:240]))
        return p.stdout
    versions = {a:run(a,"--version").decode().splitlines()[0] for a in ("clang","ld.lld","qemu-aarch64")}
    for filename in ("android_arm64_scalar_observer.c","android_arm64_scalar_observer.S",
                     "android_arm64_scalar_link.ld","hia_linux_proc_maps.h","hia_linux_proc_maps_controls.c"):
        (work/filename).write_bytes((ROOT/"tools"/filename).read_bytes())
    run("clang","-std=c11","-O2","-Wall","-Wextra","-Werror","hia_linux_proc_maps_controls.c","-o","controls")
    require(run("./controls")==b"HIA_PROC_MAPS_CONTROLS_PASS 24\n", "mapping parser controls")
    texts, objects = [], []
    for f in workload:
        name = f["name"]
        obj,text = supplied[name,"aarch64-linux-android"]
        require(elf_function(obj,name,len(text))==text,name)
        path = work/(name+".o")
        path.write_bytes(obj)
        require(path.read_bytes()==obj,name)
        texts.append(text)
        objects.append(path.name)
    (work/"fixture.inc").write_text(_fixture_include(workload,texts))
    run("clang","--target=aarch64-linux-gnu","-ffixed-x18","-mgeneral-regs-only","-ffreestanding",
        "-nostdinc","-fno-builtin","-fno-stack-protector","-fno-pie","-fno-asynchronous-unwind-tables",
        "-fno-unwind-tables","-O2","-Wall","-Wextra","-Werror","-std=c11","-c",
        "android_arm64_scalar_observer.c","-o","observer-c.o")
    run("clang","--target=aarch64-linux-gnu","-c","android_arm64_scalar_observer.S","-o","observer-s.o")
    run("ld.lld","-m","aarch64linux","-static","-z","noexecstack","-z","max-page-size=65536",
        "-T","android_arm64_scalar_link.ld","observer-c.o","observer-s.o",*objects,"-o","observer.elf")
    final = (work/"observer.elf").read_bytes()
    for f,text in zip(workload,texts,strict=True):
        require(elf_function(final,f["name"],len(text),executable=True)==text,f["name"])
    output = run("prlimit","--cpu=10:10","--stack=8388608:8388608","--core=0:0","--",
                 "qemu-aarch64","-s","8388608","./observer.elf")
    require((work/"observer.elf").read_bytes()==final,"image drift")
    check = validate_android_observer(output.decode("ascii"), workload, texts)
    require(check.pop("android_integer_abi_observed") and check["cases"]==868 and check["programs"]==11,
            "observations")
    values = [int(line.split()[2],16) for line in output.splitlines() if line.startswith(b"case ")]
    return dict(**check, versions=versions, mapping_controls=24, mode="qemu-user-static-elf",
                emulated_integer_abi=True, physical_android=False, physical_apple=False,
                apple_execution=False, final=sha(final), result_values=sha(canonical(values)),
                observer_log=sha(output), final_instructions_match=True)


def main(exe, dest):
    def verify():
        require(subprocess.check_output(["git","rev-parse","HEAD"]).decode().strip()==COMMIT
                and not subprocess.check_output(["git","status","--porcelain"])
                and file_hash(exe)==IMAGE,"subject identity")
    verify()
    workload = fixtures()
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        supplied, mcp = session(exe,work,workload)
        print("wire",mcp["request"],mcp["response"],flush=True)
        smt = prove(work,workload,supplied)
        execution = observe(work,workload,supplied)
    verify()
    result = dict(schema="hepta.audit.hia.arm64-mcp.v1",driver=file_hash(__file__),commit=COMMIT,
                  mcp=mcp,proof=smt,emulation=execution)
    with dest.open("x") as out:
        json.dump(result,out,indent=2,sort_keys=True)
        out.write("\n")
    print(execution["cases"],execution["final"],file_hash(dest))


if __name__=="__main__":
    os.umask(0o077)
    main(*(Path(x).resolve() for x in sys.argv[1:]))
