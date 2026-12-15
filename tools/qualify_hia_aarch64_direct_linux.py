"""Run direct-emitted Core objects through actual Linux AArch64 C ABI calls.

This explicit gate owns finite development qualification. It is separate from
the x86 release budgets, installation/MCP qualification, physical devices,
loaded-machine-code proof and all-input backend refinement. --prepare-only is a
source/object construction control and can never report native execution PASS.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import stat
import struct
import sys
import time
import traceback

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hepta.clang_capture import run_bounded, CaptureRejected
from hepta.object_symbols import inspect_object_symbols
from hepta.hia_aarch64_elf import inspect_synthetic_aarch64_elf

ROOT = Path(__file__).resolve().parents[1]
PROFILE = "hepta.hia.direct-aarch64-native-finite-qualification.v1"
RUNTIME_EXPORTS = frozenset({"malloc","calloc","free","abort","memcpy","memmove","memset","_start"})
EMIT_CHILD = r"""
import builtins,json,pathlib,subprocess,sys
original=builtins.__import__
def admitted(name,*args,**kwargs):
    if any(part in name for part in ("llvm","hia_program_native","hia_machine_x64")):
        raise AssertionError("forbidden Core backend import: "+name)
    return original(name,*args,**kwargs)
builtins.__import__=admitted
def no_process(*args,**kwargs): raise AssertionError("object emitter launched an external process")
subprocess.Popen=no_process
from hepta.hia_program import verify_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct_with_native_inputs
from hashlib import sha256
source=pathlib.Path(sys.argv[1]);folder=pathlib.Path(sys.argv[2])
raw=source.read_bytes()
assert 0<len(raw)<=8*1024*1024
checked=verify_program(raw)
image=emit_program_aarch64_direct_with_native_inputs(checked)
assert not any("llvm" in name for name in sys.modules)
(folder/"core.o").write_bytes(image.object_bytes)
(folder/"input-execution.json").write_bytes(image.input_execution_bytes+b"\n")
record={"schema":image.profile,"target":image.target,"core_sha256":image.core_sha256,
        "input_sha256":image.input_sha256,"supplied_core_sha256":sha256(raw).hexdigest(),
        "object_sha256":image.sha256,"object_bytes":len(image.object_bytes),
        "text_sha256":sha256(image.text_bytes).hexdigest(),"text_bytes":len(image.text_bytes),
        "implementation_sha256":image.implementation_sha256,
        "source_identity_scope":image.source_identity_scope,"exports":image.exports,
        "function_frames":image.function_frames,
        "input_execution_sha256":sha256(image.input_execution_bytes).hexdigest(),
        "llvm_imported":False,"external_object_compiler_or_assembler":False}
(folder/"object.json").write_text(json.dumps(record,sort_keys=True,indent=2)+"\n")
print(json.dumps({"object_sha256":image.sha256,"object_bytes":len(image.object_bytes),
                  "no_external_object_compiler_or_assembler":True}))
"""


def expect(condition, message):
    if not condition:
        raise ValueError(message)


def read_file(path, limit):
    path = Path(path)
    descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(descriptor)
        expect(stat.S_ISREG(before.st_mode) and 0 <= before.st_size <= limit,
               "input is not a bounded ordinary file: " + str(path))
        chunks=[]; remaining=before.st_size+1
        while remaining:
            piece=os.read(descriptor,min(65536,remaining))
            if not piece:break
            chunks.append(piece);remaining-=len(piece)
        raw=b"".join(chunks)
        after = os.fstat(descriptor)
        fields = ("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink",
                  "st_size","st_mtime_ns","st_ctime_ns")
        physical = {name:getattr(before,name) for name in fields}
        expect(all(physical[name]==getattr(after,name)==getattr(path.lstat(),name)
                   for name in fields) and len(raw)==before.st_size,
               "input changed during descriptor/path read: " + str(path))
        return raw, {"path":str(path),"bytes":len(raw),"sha256":sha256(raw).hexdigest(),
                     "physical":physical}
    finally:
        os.close(descriptor)


def source_inventory():
    paths=set()
    for prefix in ("hepta","tools","tests"):
        paths.update(path for path in (ROOT/prefix).rglob("*.py") if "__pycache__" not in path.parts)
    paths.update(ROOT/name for name in (
        "pyproject.toml","examples/hia_bootstrap/sha256.hepta",
        "examples/hia_recursive_chain/core_v7.hepta",
        "examples/hia_program/finite_aarch64_runtime.c",
        "examples/hia_program/finite_aarch64_multi_runtime.c"))
    expect(len(paths)<=10000,"source inventory exceeds declared bound")
    rows=[];total=0
    for path in sorted(paths):
        raw,record=read_file(path,8<<20); total+=len(raw)
        expect(total<=128<<20,"source inventory exceeds aggregate byte bound")
        record["path"]=str(path.relative_to(ROOT));rows.append(record)
    return rows


def host_identity():
    binary=Path(sys.executable).resolve(strict=True)
    raw,pin=read_file(binary,128<<20)
    machine=int.from_bytes(raw[18:20],"little") if raw[:6]==b"\x7fELF\x02\x01" else None
    boot=(Path("/proc/sys/kernel/random/boot_id").read_bytes()
          if Path("/proc/sys/kernel/random/boot_id").is_file() else b"")
    return {"system":platform.system(),"machine":platform.machine(),
            "uname":list(platform.uname()),"byteorder":sys.byteorder,
            "pointer_bytes":struct.calcsize("P"),"python":pin,
            "python_elf_machine":machine,"boot_id_sha256":sha256(boot).hexdigest(),
            "runner_environment":{key:os.environ.get(key) for key in
                ("GITHUB_SHA","GITHUB_RUN_ID","GITHUB_RUN_ATTEMPT","RUNNER_NAME",
                 "RUNNER_OS","RUNNER_ARCH","RUNNER_ENVIRONMENT")},
            "physical_device_claim":False,"hardware_attestation_claim":False}


class Gate:
    def __init__(self, output, *, prepare_only):
        self.output=Path(output).resolve()
        self.output.mkdir(parents=True,exist_ok=False)
        self.commands=self.output/"commands";self.commands.mkdir()
        self.report={"schema":PROFILE,"passed":False,"status":"started",
                     "native_linux_execution":False,"prepare_only":prepare_only,
                     "physical_device_execution":False,"installed_release_qualified":False,
                     "mcp_qualified":False,"loaded_machine_code_proved":False,
                     "whole_backend_refinement_proved":False,"results":[],"commands":[],
                     "budgets_seconds":{"object":30,"runtime_compile":35,"link":45,"execute":25},
                     "output_directory":str(self.output)}
        self.tools={}
        self.save()

    def save(self):
        raw=(json.dumps(self.report,sort_keys=True,indent=2)+"\n").encode()
        temporary=self.output/"REPORT.next"
        temporary.write_bytes(raw);os.replace(temporary,self.output/"REPORT.json")

    def tool(self, name):
        selected=shutil.which(name)
        expect(selected is not None,"required executable unavailable: "+name)
        path=Path(selected).resolve(strict=True)
        raw,pin=read_file(path,128<<20)
        expect(os.access(path,os.X_OK),"selected tool is not executable")
        expect(raw[:4]==b"\x7fELF","tool is not an actual ELF executable")
        self.tools[str(path)]=pin
        return str(path)

    def run(self, label, argv, *, timeout):
        number=len(self.report["commands"])
        folder=self.commands/(str(number).zfill(4)+"-"+label)
        folder.mkdir()
        intent={"argv":argv,"cwd":str(ROOT),"timeout_seconds":timeout,
                "stdout_limit":65536,"stderr_limit":1048576}
        (folder/"INTENT.json").write_text(json.dumps(intent,sort_keys=True,indent=2)+"\n")
        started=time.monotonic_ns();item={**intent,"label":label,"number":number}
        try:
            result=run_bounded(argv,cwd=ROOT,timeout=timeout,stdout_limit=65536,stderr_limit=1048576)
            item.update(returncode=result.returncode,elapsed_ns=time.monotonic_ns()-started,
                        complete=True,capture_error=None)
            out,err=result.raw_stdout,result.raw_stderr
        except CaptureRejected as error:
            capture=getattr(error,"capture",None)
            out=getattr(capture,"raw_stdout",b"") if capture else b""
            err=getattr(capture,"raw_stderr",b"") if capture else b""
            item.update(returncode=getattr(capture,"returncode",None),elapsed_ns=time.monotonic_ns()-started,
                        complete=False,capture_error=str(error),cleanup_error=getattr(error,"capture_error",None))
            (folder/"stdout").write_bytes(out);(folder/"stderr").write_bytes(err)
            item.update(stdout_bytes=len(out),stdout_sha256=sha256(out).hexdigest(),
                        stderr_bytes=len(err),stderr_sha256=sha256(err).hexdigest())
            self.report["commands"].append(item);self.save();raise
        (folder/"stdout").write_bytes(out);(folder/"stderr").write_bytes(err)
        try:
            child=os.waitpid(-1,os.WNOHANG)
        except ChildProcessError:
            item["terminal_echild"]=True
        else:
            item["terminal_echild"]=False
            item["remaining_child_observation"]=list(child)
        item.update(stdout_bytes=len(out),stdout_sha256=sha256(out).hexdigest(),
                    stderr_bytes=len(err),stderr_sha256=sha256(err).hexdigest())
        (folder/"RESULT.json").write_text(json.dumps(item,sort_keys=True,indent=2)+"\n")
        self.report["commands"].append(item);self.save()
        expect(item["terminal_echild"],"a command left a waitable child")
        return result

    def execute_scenario(self, spec, compiler, linker):
        from tools.hia_aarch64_direct_linux_fixtures import driver, LINKER_SCRIPT
        name=spec["name"];folder=self.output/name;folder.mkdir()
        core_wire=(json.dumps(spec["document"],sort_keys=True,separators=(",",":"))+"\n").encode()
        (folder/"core.json").write_bytes(core_wire)
        (folder/"SCENARIO.json").write_text(json.dumps(spec,sort_keys=True,indent=2)+"\n")
        caller,required=driver(spec["document"],spec["rows"],spec["counters"],
                               kind=spec["runtime"],leak=spec["leak_control"])
        (folder/"runtime.c").write_text(caller,encoding="ascii")
        (folder/"link.ld").write_text(LINKER_SCRIPT,encoding="ascii")
        inputs={name:read_file(folder/name,8<<20)[1] for name in ("core.json","SCENARIO.json","runtime.c","link.ld")}
        emitted=self.run("emit-"+name,[sys.executable,"-B","-c",EMIT_CHILD,
                         str(folder/"core.json"),str(folder)],timeout=30)
        expect(emitted.returncode==0,"direct object emission failed: "+name)
        obj,object_pin=read_file(folder/"core.o",64<<20)
        metadata=json.loads(read_file(folder/"object.json",1<<20)[0])
        expect(metadata["object_sha256"]==object_pin["sha256"] and
               metadata["supplied_core_sha256"]==sha256(core_wire).hexdigest(),
               "emitter output does not bind the supplied Core")
        inventory=inspect_object_symbols(obj,"ELF64",183)
        expect(inventory["defined"]==frozenset(metadata["exports"]),
               "direct object export inventory changed")
        row={"name":name,"prepared":True,"native_observed":False,
             "expected_returncode":spec["expected_returncode"],"rows":spec["rows"],
             "expected_counters":spec["counters"],"object":metadata,
             "runtime_source_sha256":sha256(caller.encode()).hexdigest(),
             "runtime_kind":spec["runtime"],"leak_control":spec["leak_control"]}
        self.report["results"].append(row);self.save()
        if self.report["prepare_only"]:
            expect(all(read_file(folder/path,8<<20)[1]==pin for path,pin in inputs.items()),
                   "prepared inputs changed")
            return
        runtime_object=folder/"runtime.o";binary=folder/"program.elf"
        compile_args=[compiler,"-x","c","-std=c11","-ffreestanding","-nostdinc","-fno-builtin",
                      "-fno-stack-protector","-fno-pie","-fno-asynchronous-unwind-tables",
                      "-fno-unwind-tables","-O2","-Wall","-Wextra","-Werror",
                      "-c",str(folder/"runtime.c"),"-o",str(runtime_object)]
        compiled=self.run("compile-"+name,compile_args,timeout=35)
        expect(compiled.returncode==0,"target finite caller compile failed: "+name)
        runtime_bytes,runtime_pin=read_file(runtime_object,1<<20)
        abi=inspect_object_symbols(runtime_bytes,"ELF64",183)
        expect(abi["defined"]==RUNTIME_EXPORTS and abi["undefined"]==frozenset(required),
               "finite C caller/runtime object ABI inventory differs: "+name)
        linked=self.run("link-"+name,[linker,"-m","aarch64linux","-static","-z","noexecstack",
            "-T",str(folder/"link.ld"),str(folder/"core.o"),str(runtime_object),"-o",str(binary)],timeout=45)
        expect(linked.returncode==0,"target final ELF link failed: "+name)
        payload,elf_pin=read_file(binary,16<<20)
        structure=inspect_synthetic_aarch64_elf(payload,tuple(metadata["exports"])+("calloc",))
        expect(os.access(binary,os.X_OK),"linked ELF is not directly executable")
        observed=self.run("execute-"+name,[str(binary)],timeout=25)
        expect(observed.returncode==spec["expected_returncode"],"target exit code differs: "+name)
        expect(not observed.raw_stderr,"finite target wrote unexpected stderr")
        lines=observed.stdout.splitlines()
        cases=[];counters=[]
        for line in lines:
            if line.startswith("HIA_DIRECT_AARCH64 case "):
                fields=line.split();expect(len(fields)==4,"bad observed case frame")
                cases.append((int(fields[2]),int(fields[3])))
            elif line.startswith("HIA_AARCH64 resources "):
                fields=line.split();expect(len(fields)==6,"bad observed counter frame")
                counters.append([int(x) for x in fields[2:]])
            else:
                raise ValueError("unrecognized finite target output")
        if spec["expected_returncode"]==0:
            expected=[(i,int(case["expected"])&((1<<64)-1)) for i,case in enumerate(spec["rows"])]
            expect(cases==expected,"finite ABI result row or denominator differs: "+name)
            expect(counters==[spec["counters"]],"allocator effect inventory differs: "+name)
        elif spec["leak_control"]:
            expected=[(i,int(case["expected"])&((1<<64)-1)) for i,case in enumerate(spec["rows"])]
            expect(cases==expected and counters==[[4,0,4,1]],
                   "leak control did not retain correct values and expose unreleased owners")
        elif name=="wrong-sum-rejected":
            expect(cases==[(0,113)] and counters==[],"wrong-sum control failed for another reason")
        else:
            expect(spec["expected_returncode"]==134 and not cases and not counters,
                   "trap process returned a value or failed for another reason")
        expect(read_file(binary,16<<20)[1]==elf_pin and
               read_file(folder/"core.o",64<<20)[1]==object_pin and
               read_file(runtime_object,1<<20)[1]==runtime_pin and
               all(read_file(folder/path,8<<20)[1]==pin for path,pin in inputs.items()),
               "source, input object or final executable changed")
        row.update(native_observed=True,returncode=observed.returncode,
                   observed_cases=cases,observed_counters=counters,
                   runtime_object=runtime_pin,final_elf=elf_pin,elf_inventory=structure)
        (folder/"RESULT.json").write_text(json.dumps(row,sort_keys=True,indent=2)+"\n")
        self.save()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",required=True)
    parser.add_argument("--cc",default="gcc")
    parser.add_argument("--ld",default="ld")
    parser.add_argument("--prepare-only",action="store_true")
    args=parser.parse_args()
    gate=Gate(args.output,prepare_only=args.prepare_only)
    started=time.monotonic_ns()
    try:
        sources=source_inventory();host=host_identity()
        (gate.output/"source-before.json").write_text(json.dumps(sources,sort_keys=True,indent=2)+"\n")
        gate.report.update(host_before=host,source_files=len(sources),
                           source_bytes=sum(row["bytes"] for row in sources))
        compiler=linker=None
        if not args.prepare_only:
            expect(host["system"]=="Linux" and host["machine"].lower() in ("aarch64","arm64")
                   and host["byteorder"]=="little" and host["pointer_bytes"]==8
                   and host["python_elf_machine"]==183,
                   "native gate requires an actual Linux AArch64 ELF interpreter/host")
            compiler=gate.tool(args.cc);linker=gate.tool(args.ld)
            target=gate.run("compiler-target",[compiler,"-dumpmachine"],timeout=10)
            expect(target.returncode==0 and target.stdout.strip().startswith("aarch64")
                   and "linux" in target.stdout,"compiler is not the native AArch64 Linux target")
            version=gate.run("linker-version",[linker,"--version"],timeout=10)
            expect(version.returncode==0 and "GNU ld" in version.stdout,"reviewed GNU linker required")
            for name in ("cc1","as"):
                selected=gate.run("compiler-"+name,[compiler,"-print-prog-name="+name],timeout=10)
                expect(selected.returncode==0,"compiler subtool identity unavailable")
                gate.tool(selected.stdout.strip())
        from tools.hia_aarch64_direct_linux_fixtures import scenarios
        specs=scenarios()
        expect(len(specs)==34,"native scenario denominator changed")
        gate.report["scenario_denominator"]=len(specs)
        gate.report["expected_positive_call_denominator"]=sum(len(s["rows"]) for s in specs if s["expected_returncode"]==0)
        (gate.output/"SCENARIOS.json").write_text(json.dumps(specs,sort_keys=True,indent=2)+"\n")
        for spec in specs:
            gate.execute_scenario(spec,compiler,linker)
        after=source_inventory();host_after=host_identity()
        (gate.output/"source-after.json").write_text(json.dumps(after,sort_keys=True,indent=2)+"\n")
        expect(sources==after,"qualification source bytes or physical identities changed")
        expect(host==host_after,"target host identity changed")
        expect(all(read_file(path,128<<20)[1]==pin for path,pin in gate.tools.items()),
               "compiler or linker executable changed")
        gate.report.update(source_inventory_equal=True,host_after=host_after,
                           tools=list(gate.tools.values()),elapsed_ns=time.monotonic_ns()-started,
                           native_linux_execution=not args.prepare_only,
                           passed=not args.prepare_only,
                           status="prepared-only" if args.prepare_only else "finite-native-aarch64-pass")
        if args.prepare_only:
            gate.report["preparation_controls_passed"]=True
        gate.save()
    except BaseException as error:
        gate.report.update(status="failed",passed=False,error=repr(error),
                           traceback=traceback.format_exc(),elapsed_ns=time.monotonic_ns()-started)
        gate.save()
        print(json.dumps({"status":"failed","error":repr(error),"report":str(gate.output/"REPORT.json")}))
        return 1
    print(json.dumps({"status":gate.report["status"],"passed":gate.report["passed"],
                     "scenario_denominator":gate.report["scenario_denominator"],
                     "native_linux_execution":gate.report["native_linux_execution"],
                     "report":str(gate.output/"REPORT.json")}))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
