"""Explicit v2 AArch64 allocation qualification with original Core ABI consumers.

Retains all original main encoding/resource/borrowed consumers and command
limits. Adds saved-register encodings and independent register/SP observers.
QEMU is emulation; native mode requires actual Linux AArch64. Neither mode is
an Android/Mac, installed-release, self-hosting or backend-refinement proof.
"""
from __future__ import annotations
from hashlib import sha256
import argparse,json,sys,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if __package__ in {None,""}:sys.path.insert(0,str(ROOT))
from tools.qualify_hia_aarch64_main import Gate,elf_text_relocations

EMIT_CHILD = 'import builtins,json,pathlib,subprocess,sys\nfrom hashlib import sha256\noriginal=builtins.__import__\ndef limited(name,*args,**kwargs):\n    if any(part in name for part in ("llvm","hia_program_native","hia_machine_x64")):\n        raise AssertionError("unselected producer import: "+name)\n    return original(name,*args,**kwargs)\nbuiltins.__import__=limited\ndef no_process(*args,**kwargs): raise AssertionError("external object producer launched")\nsubprocess.Popen=no_process\nfrom hepta.hia_program import verify_program\nfrom hepta.hia_program_aarch64_direct import emit_program_aarch64_direct\nfrom tools.hia_aarch64_register_plan_fixtures import corpus_plan,boundary_plan,scalar_identity_plan\nfolder=pathlib.Path(sys.argv[1]);raw=(folder/"core.json").read_bytes()\nforeign=tuple(tuple(x) for x in json.loads(sys.argv[2]));checked=verify_program(raw)\ndocument=checked.as_dict()\nselect=(boundary_plan if document["module"]=="explicit_aarch64_register_boundaries" else\n        scalar_identity_plan if document["module"]=="aarch64_scalar_register_types" else corpus_plan)\nplan=select(document,checked.sha256)\nimage=emit_program_aarch64_direct(checked,foreign_buffer_exports=foreign,machine_plan=plan)\nassert not any("llvm" in name for name in sys.modules)\n(folder/"core.o").write_bytes(image.object_bytes)\nrecord={"profile":image.profile,"target":image.target,"core_sha256":image.core_sha256,\n "input_sha256":image.input_sha256,"supplied_core_sha256":sha256(raw).hexdigest(),\n "object_sha256":image.sha256,"object_bytes":len(image.object_bytes),\n "text_sha256":sha256(image.text_bytes).hexdigest(),"text_bytes":len(image.text_bytes),\n "implementation_sha256":image.implementation_sha256,"source_identity":dict(image.source_identity),\n "source_identity_scope":image.source_identity_scope,"exports":image.exports,\n "foreign_buffer_exports":foreign,"external_object_compiler_or_assembler":False,\n "machine_plan":json.loads(image.machine_plan_bytes),"machine_plan_sha256":image.machine_plan_sha256,\n "machine_layout":json.loads(image.machine_layout_bytes),\n "machine_register_allocation":json.loads(image.machine_register_allocation_bytes)}\n(folder/"object.json").write_text(json.dumps(record,sort_keys=True,indent=2)+"\\n")\n'

PROBE_ASSEMBLY = '.text\n.globl hia_register_probe\n.type hia_register_probe,%function\nhia_register_probe:\n    sub sp,sp,#160\n    stp x29,x30,[sp,#0]\n    stp x19,x20,[sp,#16]\n    stp x21,x22,[sp,#32]\n    stp x23,x24,[sp,#48]\n    stp x25,x26,[sp,#64]\n    stp x27,x28,[sp,#80]\n    str x18,[sp,#96]\n    str x2,[sp,#104]\n    str x0,[sp,#112]\n    str x1,[sp,#120]\n    mov x16,sp\n    str x16,[sp,#128]\n    mov x18,#0x7112\n    mov x19,#0x7113\n    mov x20,#0x7114\n    mov x21,#0x7115\n    mov x22,#0x7116\n    mov x23,#0x7117\n    mov x24,#0x7118\n    mov x25,#0x7119\n    mov x26,#0x711a\n    mov x27,#0x711b\n    mov x28,#0x711c\n    mov x29,#0x711d\n    ldr x16,[sp,#112]\n    ldr x17,[sp,#120]\n    ldp x0,x1,[x17,#0]\n    ldp x2,x3,[x17,#16]\n    ldp x4,x5,[x17,#32]\n    ldp x6,x7,[x17,#48]\n    blr x16\n    ldr x16,[sp,#104]\n    str x0,[x16,#0]\n    ldr x17,[sp,#128]\n    str x17,[x16,#8]\n    mov x17,sp\n    str x17,[x16,#16]\n    stp x18,x19,[x16,#24]\n    stp x20,x21,[x16,#40]\n    stp x22,x23,[x16,#56]\n    stp x24,x25,[x16,#72]\n    stp x26,x27,[x16,#88]\n    stp x28,x29,[x16,#104]\n    ldr x18,[sp,#96]\n    ldp x19,x20,[sp,#16]\n    ldp x21,x22,[sp,#32]\n    ldp x23,x24,[sp,#48]\n    ldp x25,x26,[sp,#64]\n    ldp x27,x28,[sp,#80]\n    ldp x29,x30,[sp,#0]\n    add sp,sp,#160\n    ret\n.size hia_register_probe,.-hia_register_probe\n'

class RegisterGate(Gate):
    def __init__(self, output, clang, linker, qemu, execution="qemu"):
        super().__init__(output, clang, linker, qemu, execution=execution)
        self.report.update(schema="hepta.hia.aarch64-register-plan-finite.v1",
            machine_register_plan="hepta.hia.agent.aarch64-machine-plan.v2",
            original_corpus_preserved=True, abi_probe_results=[])
        self.save()

    def encodings(self):
        super().encodings()
        from hepta.hia_machine_aarch64_direct import A64Code
        for index in range(19,24):
            reg="x"+str(index);folder=self.output/"encodings"
            source=folder/(reg+".s");obj=folder/(reg+".o")
            source.write_text(".text\n.globl sample\n.type sample,%function\nsample:\n"
                +"mov "+reg+",x9\nmov x9,"+reg+"\nsub x16,x29,#64\nstr "+reg+",[x16]\n"
                +"sub x16,x29,#64\nldr "+reg+",[x16]\nret\n.size sample,.-sample\n")
            self.run("encoding-"+reg,[self.clang,"--target=aarch64-unknown-linux-gnu",
                "-c","-x","assembler",str(source),"-o",str(obj)])
            expected,relocations=elf_text_relocations(obj.read_bytes())
            code=A64Code(value_registers=(reg,));code.mov_rr(reg,"x9");code.mov_rr("x9",reg)
            code.store("x29",-64,reg);code.load(reg,"x29",-64);code.ret()
            actual,actual_relocations=code.finalize()
            if actual!=expected or actual_relocations!=relocations:
                raise ValueError("independent saved-register encoding differs: "+reg)
            self.report["encoding_cases"].append({"name":reg,"equal":True,
                "reference_text_hex":expected.hex(),"reference_relocations":relocations,
                "reference_object_sha256":sha256(obj.read_bytes()).hexdigest()})
        self.save()

    def scenarios(self):
        super().scenarios()
        from tools.hia_aarch64_register_plan_fixtures import boundary_program,scalar_identity_program,SCALARS,REGISTERS
        boundaries=[("all_five",[1,2,3,4,5],15),
                    ("all_five",[(1<<64)-1,1,0,0,0],0),
                    ("across_call",[7,11],31),
                    ("across_call",[(1<<64)-1,2],6),
                    ("sequential_reuse",[5],7),
                    ("sequential_reuse",[(1<<64)-1],1),
                    ("large_frame",[(1<<64)-1],(1<<64)-1)]
        boundaries.extend(("permuting_loop",[7,11,n],11007 if n%2 else 7011) for n in (0,1,2,3,17))
        self.abi_probe("register-boundaries",boundary_program(),boundaries)
        for reg in REGISTERS:
            document=scalar_identity_program()
            document["functions"]=[fn for fn in document["functions"] if fn["name"].endswith("_"+reg)]
            rows=[]
            for typ in SCALARS:
                bits=1 if typ=="bool" else 64 if typ in {"isize","usize"} else int(typ[1:])
                for raw in (0,1,(1<<64)-1,1<<(63 if typ=="bool" else bits-1)):
                    low=raw&((1<<bits)-1)
                    expected=low-(1<<bits) if typ.startswith("i") and low&(1<<(bits-1)) else low
                    rows.append(("identity_"+typ+"_"+reg,[raw],expected&((1<<64)-1)))
            self.abi_probe("register-types-"+reg,document,rows)

    def abi_probe(self,name,document,rows):
        from tools.hia_aarch64_main_fixtures import runtime_prefix,ADAPTER,OBSERVER
        names=sorted({row[0] for row in rows})
        lines=["extern void hia_register_probe(void *,const hepta_u64 *,hepta_u64 *);"]
        lines.extend("extern void "+name+"(void);" for name in names)
        lines.append("__asm__("+json.dumps(PROBE_ASSEMBLY)+");")
        lines.append("static int smoke(void) {")
        lines.append("  if (!memory_primitives_ok()) return 39;")
        expected=[];observation=0
        for call_index,(function,arguments,answer) in enumerate(rows):
            values=list(arguments)+[0]*(8-len(arguments))
            lines.append("  { const hepta_u64 args[8]={"+",".join(str(v)+"ULL" for v in values)+"}; hepta_u64 out[15];")
            lines.append("    hia_register_probe((void *)&"+function+",args,out);")
            words=[("out[0]",answer),("out[2]-out[1]",0)]
            words.extend(("out["+str(i+3)+"]",0x7112+i) for i in range(12))
            for expression,value in words:
                lines.append("    trace_case("+str(observation)+","+expression+");")
                lines.append("    if (("+expression+") != "+str(value)+"ULL) return 55;")
                expected.append("HIA_DIRECT_AARCH64 case "+str(observation)+" "+str(value));observation+=1
            lines.append("  }")
        lines.extend(["  write_counters(); return 0; }",
                      "__attribute__((noreturn)) void _start(void) { hepta_exit((hepta_u32)smoke()); }"])
        expected.append("HIA_AARCH64 resources 0 0 0 0")
        caller=runtime_prefix("multi")+ADAPTER+OBSERVER+"\n".join(lines)+"\n"
        self.compile_execute(name,document,caller,expected)
        self.report["abi_probe_results"].append({"name":name,"original_core_calls":len(rows),
            "checked_words":observation,"preserved_registers":["x"+str(i) for i in range(18,30)],
            "stack_delta_zero":True,"rows":[{"function":fn,"raw_arguments":args,"expected_x0":value}
                                           for fn,args,value in rows],
            "assembly_sha256":sha256(PROBE_ASSEMBLY.encode()).hexdigest()})
        self.save()

    def compile_execute(self,name,document,caller,expected_lines,foreign=()):
        from tools.hia_aarch64_main_fixtures import LINKER_SCRIPT
        folder=self.output/name;folder.mkdir()
        (folder/"core.json").write_text(json.dumps(document,sort_keys=True,separators=(",",":"))+"\n")
        (folder/"caller.c").write_text(caller)
        (folder/"link.ld").write_text(LINKER_SCRIPT)
        emit_command=[sys.executable,"-B","-c",EMIT_CHILD,str(folder),json.dumps(foreign)]
        self.run("emit-"+name,emit_command)
        metadata=json.loads((folder/"object.json").read_text())
        if sha256((folder/"core.o").read_bytes()).hexdigest()!=metadata["object_sha256"]:
            raise ValueError("emitted object identity changed")
        from tools.hia_aarch64_register_plan_fixtures import corpus_plan,boundary_plan,scalar_identity_plan
        from hepta.hia_machine_plan_aarch64 import canonical
        select=(boundary_plan if document["module"]=="explicit_aarch64_register_boundaries" else
                scalar_identity_plan if document["module"]=="aarch64_scalar_register_types" else corpus_plan)
        expected=select(document,metadata["core_sha256"])
        if metadata["machine_plan"]!=expected or sha256(canonical(expected)).hexdigest()!=metadata["machine_plan_sha256"]:
            raise ValueError("register corpus selected another plan or canonical Core")
        layout=metadata["machine_layout"];allocation=metadata["machine_register_allocation"]
        if (not allocation["allocation_checked"] or allocation["backend_refinement_proved"]
                or allocation["native_execution_qualified"]):
            raise ValueError("checked allocation evidence overstates its authority")
        for key in ("object_sha256","text_sha256","core_sha256","machine_plan_sha256"):
            if allocation[key]!=metadata[key] or layout[key]!=metadata[key]:
                raise ValueError("register evidence or layout differs from the actual emitted bytes")
        if {name:item["assignments"] for name,item in allocation["functions"].items()}!=expected["value_registers"]:
            raise ValueError("the native consumer did not receive every chosen register assignment")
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


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",required=True)
    parser.add_argument("--clang",default="clang-20")
    parser.add_argument("--linker",default="ld.lld")
    parser.add_argument("--qemu",default="qemu-aarch64")
    parser.add_argument("--execution",choices=("qemu","native"),default="qemu")
    args=parser.parse_args()
    gate=RegisterGate(args.output,args.clang,args.linker,args.qemu,execution=args.execution)
    try:report=gate.execute()
    except BaseException:
        gate.report["error"]=traceback.format_exc();gate.save();raise
    print(json.dumps({"passed":report["passed"],"encodings":len(report["encoding_cases"]),
        "scenarios":len(report["scenarios"]),"observations":report["case_count"],
        "abi_original_core_calls":sum(row["original_core_calls"] for row in report["abi_probe_results"]),
        "execution_mode":report["execution_mode"],"backend_refinement_proved":False,
        "output":str(gate.output)}),flush=True)
if __name__=="__main__":main()
