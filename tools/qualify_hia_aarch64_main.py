"""Finite direct AArch64 qualification using Clang and an explicit execution mode.

The HIA object producer runs in a fresh process with LLVM, x64 backends and
external process creation forbidden. Clang compiles only the independent test
caller and assembly reference. QEMU remains the default. Explicit native mode
requires an actual Linux AArch64 host and directly executes the same ELF and
frozen resource/ABI workloads. Neither mode qualifies Android/Mac hardware,
an installed release, or backend refinement.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import shutil
import struct
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))
from hepta.clang_capture import run_bounded

EMIT_CHILD = r"""
import builtins,json,pathlib,subprocess,sys
from hashlib import sha256
original=builtins.__import__
def limited(name,*args,**kwargs):
    if any(part in name for part in ("llvm","hia_program_native","hia_machine_x64")):
        raise AssertionError("unselected producer import: "+name)
    return original(name,*args,**kwargs)
builtins.__import__=limited
def no_process(*args,**kwargs): raise AssertionError("external object producer launched")
subprocess.Popen=no_process
from hepta.hia_program import verify_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
folder=pathlib.Path(sys.argv[1]); raw=(folder/"core.json").read_bytes()
foreign=tuple(tuple(x) for x in json.loads(sys.argv[2]))
checked=verify_program(raw)
plan=None
if len(sys.argv)==4:
    if sys.argv[3]!="reverse-64": raise ValueError("unknown explicit AArch64 layout control")
    from hepta.hia_machine_plan_aarch64 import SCHEMA,TARGET
    functions=checked.as_dict()["functions"]
    plan={"schema":SCHEMA,"target":TARGET,"core_sha256":checked.sha256,
          "function_order":[fn["name"] for fn in reversed(functions)],
          "block_order":{fn["name"]:[block["id"] for block in reversed(fn["blocks"])]
                         for fn in functions},"function_alignment":64}
image=emit_program_aarch64_direct(checked,foreign_buffer_exports=foreign,machine_plan=plan)
assert not any("llvm" in name for name in sys.modules)
(folder/"core.o").write_bytes(image.object_bytes)
record={"profile":image.profile,"target":image.target,"core_sha256":image.core_sha256,
 "input_sha256":image.input_sha256,"supplied_core_sha256":sha256(raw).hexdigest(),
 "object_sha256":image.sha256,"object_bytes":len(image.object_bytes),
 "text_sha256":sha256(image.text_bytes).hexdigest(),"text_bytes":len(image.text_bytes),
 "implementation_sha256":image.implementation_sha256,"source_identity":dict(image.source_identity),
 "source_identity_scope":image.source_identity_scope,"exports":image.exports,
 "foreign_buffer_exports":foreign,"external_object_compiler_or_assembler":False}
if plan is not None:
    record.update(machine_plan=json.loads(image.machine_plan_bytes),
                  machine_plan_sha256=image.machine_plan_sha256,
                  machine_layout=json.loads(image.machine_layout_bytes))
(folder/"object.json").write_text(json.dumps(record,sort_keys=True,indent=2)+"\n")
"""

def elf_text_relocations(blob):
    """Independent ELF table reader for the LLVM assembler's bounded fixtures."""
    if blob[:7] != b"\x7fELF\x02\x01\x01" or struct.unpack_from("<H",blob,18)[0] != 183:
        raise ValueError("independent assembler did not produce ELF64 AArch64")
    offset=struct.unpack_from("<Q",blob,40)[0]
    entry,count,names=struct.unpack_from("<HHH",blob,58)
    if entry!=64: raise ValueError("unexpected ELF section entry width")
    rows=[struct.unpack_from("<IIQQQQIIQQ",blob,offset+i*entry) for i in range(count)]
    def data(row): return blob[row[4]:row[4]+row[5]]
    def string(table,index): return table[index:table.index(b"\0",index)].decode()
    table=data(rows[names]); named={string(table,row[0]):row for row in rows}
    relocations=[]
    if ".rela.text" in named:
        rel=named[".rela.text"]; syms=rows[rel[6]]; symbol_names=data(rows[syms[6]])
        for i in range(0,rel[5],rel[9]):
            site,info,addend=struct.unpack_from("<QQq",blob,rel[4]+i)
            name=struct.unpack_from("<I",blob,syms[4]+(info>>32)*syms[9])[0]
            relocations.append({"offset":site,"symbol":string(symbol_names,name),
                                "type":info&0xffffffff,"addend":addend})
    return data(named[".text"]),relocations

class Gate:
    def __init__(self, output, clang, linker, qemu, execution="qemu", machine_plan_layout=None):
        if execution not in {"qemu", "native"}:
            raise ValueError("explicit qemu or native execution mode required")
        if machine_plan_layout not in {None, "reverse-64"}:
            raise ValueError("unknown explicit AArch64 layout control")
        if execution == "native" and (platform.system() != "Linux"
                or platform.machine().lower() not in {"aarch64", "arm64"}):
            raise ValueError("native execution requires actual Linux AArch64")
        self.execution=execution
        self.machine_plan_layout=machine_plan_layout
        self.output=Path(output).resolve()
        self.output.mkdir(parents=True,exist_ok=False)
        self.clang=self.tool(clang); self.linker=self.tool(linker)
        self.qemu=self.tool(qemu) if execution == "qemu" else None
        self.report={"schema":("hepta.hia.aarch64-main-finite-emulated.v1" if execution == "qemu"
                               else "hepta.hia.aarch64-main-finite-native.v1"),
                     "passed":False,"emulated_execution":False,"physical_device_execution":False,
                     "execution_mode":execution,"native_runner_execution":False,
                     "self_hosted":False,"backend_refinement_proved":False,
                     "installed_release_qualified":False,"whole_language_soundness_proved":False,
                     "host":{"system":platform.system(),"machine":platform.machine(),
                             "python":sys.version,"byteorder":sys.byteorder},
                     "commands":[],"encoding_cases":[],"scenarios":[]}
        if machine_plan_layout is not None:
            self.report["machine_plan_layout"] = machine_plan_layout
        self.save()
    @staticmethod
    def tool(name):
        path=shutil.which(name)
        if not path: raise ValueError("required independent tool unavailable: "+name)
        return str(Path(path).absolute())  # retain lld driver selection through argv[0]
    def save(self):
        (self.output/"REPORT.json").write_text(json.dumps(self.report,sort_keys=True,indent=2)+"\n")
    def run(self,label,argv,timeout=45):
        number=len(self.report["commands"])
        stem=self.output/(str(number).zfill(3)+"-"+label)
        row={"label":label,"argv":argv,"timeout_seconds":timeout,"status":"STARTED"}
        self.report["commands"].append(row);self.save()
        started=time.monotonic();out=err=b""
        try:
            result=run_bounded(argv,cwd=ROOT,timeout=timeout,stdout_limit=65536,stderr_limit=262144)
            out=result.raw_stdout if result.raw_stdout is not None else result.stdout.encode()
            err=result.raw_stderr if result.raw_stderr is not None else result.stderr.encode()
            row.update(status="COMPLETED",returncode=result.returncode)
        except BaseException as error:
            failure=getattr(error,"capture",None)
            if failure is not None: out,err=failure.stdout,failure.stderr
            row.update(status="REJECTED",error=type(error).__name__+": "+str(error),
                       returncode=failure.returncode if failure is not None else None,
                       capture_error=getattr(error,"capture_error",None))
            raise
        finally:
            stem.with_suffix(".stdout").write_bytes(out)
            stem.with_suffix(".stderr").write_bytes(err)
            row.update(wall_seconds=time.monotonic()-started,
                       stdout_sha256=sha256(out).hexdigest(),stderr_sha256=sha256(err).hexdigest())
            self.save()
        if result.returncode: raise ValueError(label+" failed: "+result.stderr[-4000:])
        return result
    def target_command(self, image):
        return [str(image)] if self.execution == "native" else [self.qemu,str(image)]
    def encodings(self):
        from hepta.hia_machine_aarch64_direct import A64Code
        frozen=json.loads((ROOT/"tests/fixtures/hia_aarch64_main_encoding.json").read_text())
        folder=self.output/"encodings";folder.mkdir()
        for row in frozen["cases"]:
            assembly=".text\n.globl sample\n.type sample,%function\nsample:\n"+row["assembly"]+"\nret\n.size sample,.-sample\n"
            src=folder/(row["name"]+".s"); obj=folder/(row["name"]+".o")
            src.write_text(assembly)
            self.run("encoding-"+row["name"],[self.clang,"--target=aarch64-unknown-linux-gnu",
                     "-c","-x","assembler",str(src),"-o",str(obj)])
            expected,relocations=elf_text_relocations(obj.read_bytes())
            code=A64Code()
            for operation in row["ops"]: getattr(code,operation[0])(*operation[1:])
            code.ret();actual,actual_relocations=code.finalize()
            if (actual!=expected or actual_relocations!=relocations
                    or expected.hex()!=row["text_hex"] or relocations!=row["relocations"]):
                raise ValueError("independent encoding differs: "+row["name"])
            self.report["encoding_cases"].append({"name":row["name"],"equal":True,
                "reference_text_hex":expected.hex(),"reference_relocations":relocations,
                "reference_object_sha256":sha256(obj.read_bytes()).hexdigest()})
        self.save()
    def compile_execute(self,name,document,caller,expected_lines,foreign=()):
        from tools.hia_aarch64_main_fixtures import LINKER_SCRIPT
        folder=self.output/name;folder.mkdir()
        (folder/"core.json").write_text(json.dumps(document,sort_keys=True,separators=(",",":"))+"\n")
        (folder/"caller.c").write_text(caller)
        (folder/"link.ld").write_text(LINKER_SCRIPT)
        emit_command=[sys.executable,"-B","-c",EMIT_CHILD,str(folder),json.dumps(foreign)]
        if self.machine_plan_layout is not None:
            emit_command.append(self.machine_plan_layout)
        self.run("emit-"+name,emit_command)
        metadata=json.loads((folder/"object.json").read_text())
        if sha256((folder/"core.o").read_bytes()).hexdigest()!=metadata["object_sha256"]:
            raise ValueError("emitted object identity changed")
        if self.machine_plan_layout is not None:
            from hepta.hia_machine_plan_aarch64 import SCHEMA,TARGET,canonical
            plan=metadata["machine_plan"]
            expected={"schema":SCHEMA,"target":TARGET,"core_sha256":metadata["core_sha256"],
                "function_order":[fn["name"] for fn in reversed(document["functions"])],
                "block_order":{fn["name"]:[block["id"] for block in reversed(fn["blocks"])]
                               for fn in document["functions"]},"function_alignment":64}
            if plan!=expected or sha256(canonical(plan)).hexdigest()!=metadata["machine_plan_sha256"]:
                raise ValueError("planned native corpus used another layout or Core")
            layout=metadata["machine_layout"]
            if (layout["object_sha256"]!=metadata["object_sha256"]
                    or layout["text_sha256"]!=metadata["text_sha256"]
                    or layout["machine_plan_sha256"]!=metadata["machine_plan_sha256"]):
                raise ValueError("planned native corpus layout is not bound to its actual object")
        self.run("caller-"+name,[self.clang,"--target=aarch64-unknown-linux-gnu","-x","c","-std=c11",
            "-ffreestanding","-nostdinc","-fno-builtin","-fno-stack-protector","-fno-pie",
            "-fno-asynchronous-unwind-tables","-fno-unwind-tables","-O2","-Wall","-Wextra","-Werror",
            "-c",str(folder/"caller.c"),"-o",str(folder/"caller.o")])
        self.run("link-"+name,[self.linker,"-m","aarch64linux","-static","-z","noexecstack",
            "-T",str(folder/"link.ld"),str(folder/"core.o"),str(folder/"caller.o"),
            "-o",str(folder/"program.elf")])
        final_elf=folder/"program.elf"
        final_sha256=sha256(final_elf.read_bytes()).hexdigest()
        result=self.run(self.execution+"-"+name,self.target_command(final_elf),timeout=30)
        if result.stderr or result.stdout.splitlines()!=expected_lines:
            raise ValueError("actual AArch64 trace or resource counts differ: "+name)
        if sha256(final_elf.read_bytes()).hexdigest()!=final_sha256:
            raise ValueError("executed AArch64 ELF changed: "+name)
        row={"name":name,"passed":True,
             "execution":("qemu-aarch64 Linux user emulation" if self.execution == "qemu"
                          else "native Linux AArch64 runner; direct ELF invocation"),
             "case_count":len(expected_lines)-1,"object":metadata,
             "caller_sha256":sha256(caller.encode()).hexdigest(),
             "final_elf_sha256":final_sha256,"final_elf_stable_before_after":True,
             "observed_lines":result.stdout.splitlines()}
        self.report["scenarios"].append(row);self.save()
    def scenarios(self):
        from tools.hia_aarch64_main_fixtures import scenarios,driver
        for spec in scenarios():
            caller,_required=driver(spec["document"],spec["rows"],spec["counters"],kind=spec["runtime"])
            lines=["HIA_DIRECT_AARCH64 case "+str(i)+" "+str(int(row["expected"])&((1<<64)-1))
                   for i,row in enumerate(spec["rows"])]
            lines.append("HIA_AARCH64 resources "+" ".join(str(x) for x in spec["counters"]))
            self.compile_execute(spec["name"],spec["document"],caller,lines)
    def borrowed(self):
        from tools.hia_aarch64_main_fixtures import runtime_prefix,ADAPTER,OBSERVER
        from tools.qualify_hia_program import function,block,operation,constant,ret
        functions=[]
        for example in ("read_byte","guarded_update"):
            functions.extend(json.loads((ROOT/"examples/hia_safe_core"/(example+".core.hepta")).read_text())["functions"])
        params=[]
        for i in range(4): params.extend([("p"+str(i),"readbuf"),("a"+str(i),"u8")])
        ops=[constant("at","usize",0),constant("total0","u32",0)]
        for i in range(4):
            ops += [operation("buffer.load",["p"+str(i),"at"],[("byte"+str(i),"u8")]),
                    operation("int.cast",["byte"+str(i)],[("wide"+str(i),"u32")],mode="wrap"),
                    operation("int.cast",["a"+str(i)],[("arg"+str(i),"u32")],mode="wrap"),
                    operation("int.add.wrap",["total"+str(i),"wide"+str(i)],[("partial"+str(i),"u32")]),
                    operation("int.add.wrap",["partial"+str(i),"arg"+str(i)],[("total"+str(i+1),"u32")])]
        functions.append(function("borrowed_twelve_words",params,["u32"],["read","trap"],
                                  [block("entry",params,ops,ret("total4"))]))
        doc={"schema":"hepta.hia.program.v8","module":"aarch64_main_borrowed","functions":functions}
        caller=runtime_prefix("multi")+ADAPTER+OBSERVER+r"""
extern hepta_u64 read_byte(const hepta_u8 *, hepta_size, hepta_size);
extern hepta_u64 update_byte(hepta_u8 *, hepta_size, hepta_size, hepta_u8, _Bool);
extern hepta_u64 borrowed_twelve_words(
 const hepta_u8 *,hepta_size,hepta_u8,const hepta_u8 *,hepta_size,hepta_u8,
 const hepta_u8 *,hepta_size,hepta_u8,const hepta_u8 *,hepta_size,hepta_u8);
static int smoke(void) {
    if (!memory_primitives_ok()) return 39;
    hepta_u8 bytes[4]={0,127,255,3};
    hepta_u64 answers[11];
    for (hepta_size i=0;i<4;++i) answers[i]=read_byte(bytes,4,i);
    answers[4]=update_byte(bytes,4,0,255,1);
    answers[5]=update_byte(bytes,4,0,2,1);
    answers[6]=update_byte(bytes,4,1,9,0);
    answers[7]=update_byte(bytes,4,8,9,1);
    answers[8]=update_byte(bytes,0,0,9,1);
    answers[9]=borrowed_twelve_words(bytes,1,5,bytes+1,1,6,bytes+2,1,7,bytes+3,1,8);
    answers[10]=(hepta_u64)bytes[0]+bytes[1]+bytes[2]+bytes[3];
    for (hepta_size i=0;i<11;++i) trace_case((hepta_u32)i,answers[i]);
    write_counters();
    return 0;
}
__attribute__((noreturn)) void _start(void) { hepta_exit((hepta_u32)smoke()); }
"""
        expected=[0,127,255,3,255,1,0,0,0,412,386]
        lines=["HIA_DIRECT_AARCH64 case "+str(i)+" "+str(value) for i,value in enumerate(expected)]
        lines.append("HIA_AARCH64 resources 0 0 0 0")
        foreign=(("read_byte",64),("update_byte",64),("borrowed_twelve_words",64))
        self.compile_execute("live-borrowed-bytes",doc,caller,lines,foreign)
    def execute(self):
        self.report["tools"]={}
        for label,path in (("clang",self.clang),("linker",self.linker),("qemu",self.qemu)):
            if path is None: continue
            version=self.run("version-"+label,[path,"--version"])
            self.report["tools"][label]={"path":path,"sha256":sha256(Path(path).read_bytes()).hexdigest(),
                                        "version":version.stdout.splitlines()[0]}
        self.encodings();self.scenarios();self.borrowed()
        self.report.update(passed=True,emulated_execution=self.execution == "qemu",
                           native_runner_execution=self.execution == "native",
                           case_count=sum(row["case_count"] for row in self.report["scenarios"]))
        self.save();return self.report

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",required=True)
    parser.add_argument("--clang",default="clang-20")
    parser.add_argument("--linker",default="ld.lld")
    parser.add_argument("--qemu",default="qemu-aarch64")
    parser.add_argument("--execution",choices=("qemu","native"),default="qemu",
                        help="native requires Linux AArch64 and never launches QEMU")
    parser.add_argument("--machine-plan-layout",choices=("reverse-64",),
                        help="explicit complete reverse layout and 64-byte alignment; same full corpus and limits")
    args=parser.parse_args()
    gate=Gate(args.output,args.clang,args.linker,args.qemu,execution=args.execution,
              machine_plan_layout=args.machine_plan_layout)
    try: report=gate.execute()
    except BaseException:
        gate.report["error"]=traceback.format_exc();gate.save();raise
    print(json.dumps({"passed":report["passed"],"encodings":len(report["encoding_cases"]),
                      "scenarios":len(report["scenarios"]),"cases":report["case_count"],
                      "physical_device_execution":False,"execution_mode":report["execution_mode"],
                      "native_runner_execution":report["native_runner_execution"],
                      "output":str(gate.output)}))
if __name__=="__main__":
    main()
