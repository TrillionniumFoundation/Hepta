"""Execute explicit AArch64 saved-register plans against independent tools.

The HIA producer emits the object directly. Clang assembles the independent
register encodings and ABI observer, and compiles the finite caller/runtime.
Results distinguish Linux user emulation from an actual Linux AArch64 runner.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import traceback

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.qualify_hia_aarch64_main import Gate, elf_text_relocations

ROOT = Path(__file__).resolve().parents[1]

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
folder=pathlib.Path(sys.argv[1])
raw=(folder/"core.json").read_bytes()
plan=json.loads((folder/"plan.json").read_bytes())
checked=verify_program(raw)
image=emit_program_aarch64_direct(checked,machine_plan=plan)
assert not any("llvm" in name for name in sys.modules)
with (folder/"core.o").open("xb") as output: output.write(image.object_bytes)
record={"profile":image.profile,"target":image.target,"core_sha256":image.core_sha256,
 "input_sha256":image.input_sha256,"supplied_core_sha256":sha256(raw).hexdigest(),
 "object_sha256":image.sha256,"object_bytes":len(image.object_bytes),
 "text_sha256":sha256(image.text_bytes).hexdigest(),"text_bytes":len(image.text_bytes),
 "implementation_sha256":image.implementation_sha256,"source_identity":dict(image.source_identity),
 "source_identity_scope":image.source_identity_scope,"exports":image.exports,
 "external_object_compiler_or_assembler":False,
 "machine_plan":json.loads(image.machine_plan_bytes),
 "machine_plan_sha256":image.machine_plan_sha256,
 "machine_layout":json.loads(image.machine_layout_bytes),
 "function_frames":dict(image.function_frames)}
with (folder/"object.json").open("x") as output:
    output.write(json.dumps(record,sort_keys=True,indent=2)+"\n")
"""


def fixture():
    from hepta.hia_machine_plan_aarch64 import REGISTER_SCHEMA, TARGET
    from hepta.hia_program import verify_program
    from tools.qualify_hia_program import function, block, operation, constant, ret

    document = deepcopy(json.loads((ROOT / "tests/fixtures/hia_aarch64_plan_baseline.json")
                                   .read_bytes())["rows"][-1]["document"])
    invoke = document["functions"][1]
    invoke["blocks"][0]["ops"].append(operation(
        "int.add.wrap", ["argument", "result"], [("with_argument", "u32")]))
    invoke["blocks"][0]["term"] = ret("with_argument")
    params = [("arg" + str(i), "u64") for i in range(10)]
    total = "arg0"
    ops = []
    for index in range(1, 10):
        answer = "total" + str(index)
        ops.append(operation("int.add.wrap", [total, "arg" + str(index)], [(answer, "u64")]))
        total = answer
    document["functions"].append(function("ten_total", params, ["u64"], [],
        [block("entry", params, ops, ret(total))]))
    params = [("a", "usize")]
    ops = [constant("size", "usize", 8),
           operation("buffer.new", ["size"], [("owner", "buffer")]),
           operation("buffer.len", ["owner"], [("length", "usize")]),
           operation("owner.drop", ["owner"]),
           operation("int.add.wrap", ["a", "length"], [("answer", "usize")])]
    document["functions"].append(function("allocate_keep", params, ["usize"],
        ["alloc", "read", "trap"], [block("entry", params, ops, ret("answer"))]))
    checked = verify_program(document)
    functions = checked.as_dict()["functions"]
    plan = {"schema": REGISTER_SCHEMA, "target": TARGET, "core_sha256": checked.sha256,
        "function_order": [fn["name"] for fn in reversed(functions)],
        "block_order": {fn["name"]: [b["id"] for b in reversed(fn["blocks"])]
                        for fn in functions}, "function_alignment": 64,
        "value_registers": {
            "sum": {"n": "x19", "zero": "x20", "remaining": "x20",
                "accumulator": "x19", "loop_zero": "x21", "done": "x22",
                "left": "x19", "total": "x20", "one": "x21",
                "next_total": "x22", "next_left": "x20", "answer": "x28"},
            "invoke": {"argument": "x19", "result": "x20", "with_argument": "x28"},
            "ten_total": {"arg" + str(i): "x" + str(19 + i) for i in range(10)},
            "allocate_keep": {"a": "x19", "size": "x20", "length": "x28", "answer": "x21"}}}
    expected = [0, 2, 5, 170, 5150, 32895, 299, 55, 55, 53, 8, 17, 0]
    return document, plan, expected


def observer_assembly():
    """Independent caller observes every callee-saved register and SP."""
    lines = [".text"]
    for name, callee, ten_args in (("probe_invoke", "invoke", False),
                                  ("probe_ten_total", "ten_total", True)):
        frame, base = (112, 16) if ten_args else (96, 0)
        lines += [".p2align 2", ".globl " + name, ".type " + name + ",%function",
                  name + ":", "stp x29,x30,[sp,#-16]!", "mov x29,sp",
                  "sub sp,sp,#" + str(frame)]
        for index in range(10):
            register = "x" + str(19 + index)
            lines += ["str " + register + ",[sp,#" + str(base + 8 * index) + "]",
                      "mov " + register + ",#" + str(0x5100 + index)]
        if ten_args:
            lines += ["mov x" + str(i) + ",#" + str(i + 1) for i in range(8)]
            lines += ["mov x9,#9", "str x9,[sp]", "mov x9,#10", "str x9,[sp,#8]"]
        lines.append("bl " + callee)
        for index in range(10):
            lines += ["mov x9,#" + str(0x5100 + index),
                      "cmp x" + str(19 + index) + ",x9", "b.ne .L" + name + "_fail"]
        lines += ["mov x9,sp", "add x9,x9,#" + str(frame), "cmp x9,x29",
                  "b.ne .L" + name + "_fail", "b .L" + name + "_restore",
                  ".L" + name + "_fail:", "mov x0,#-1", ".L" + name + "_restore:"]
        for index in range(10):
            lines.append("ldr x" + str(19 + index) + ",[sp,#" + str(base + 8 * index) + "]")
        lines += ["add sp,sp,#" + str(frame), "ldp x29,x30,[sp],#16", "ret",
                  ".size " + name + ",.-" + name]
    lines.append('.section .note.GNU-stack,"",%progbits')
    return "\n".join(lines) + "\n"


def caller_source():
    from tools.hia_aarch64_main_fixtures import runtime_prefix, ADAPTER, OBSERVER
    return runtime_prefix("multi") + ADAPTER + OBSERVER + r"""
extern hepta_u32 invoke(hepta_u32);
extern hepta_u64 probe_invoke(hepta_u32);
extern hepta_u64 probe_ten_total(void);
extern hepta_u64 ten_total(hepta_u64,hepta_u64,hepta_u64,hepta_u64,hepta_u64,
                          hepta_u64,hepta_u64,hepta_u64,hepta_u64,hepta_u64);
extern hepta_size allocate_keep(hepta_size);
static int smoke(void) {
    if (!memory_primitives_ok()) return 39;
    hepta_u32 inputs[6]={0,1,2,17,100,255};
    hepta_u64 answers[13];
    for (hepta_size i=0;i<6;++i) answers[i]=invoke(inputs[i]);
    answers[6]=probe_invoke(23);
    answers[7]=probe_ten_total();
    answers[8]=ten_total(1,2,3,4,5,6,7,8,9,10);
    answers[9]=ten_total((hepta_u64)-1,2,3,4,5,6,7,8,9,10);
    answers[10]=allocate_keep(0);
    answers[11]=allocate_keep(9);
    answers[12]=allocate_keep((hepta_size)-8);
    for (hepta_size i=0;i<13;++i) trace_case((hepta_u32)i,answers[i]);
    write_counters();
    return 0;
}
__attribute__((noreturn)) void _start(void) { hepta_exit((hepta_u32)smoke()); }
"""


class RegisterGate(Gate):
    def register_encodings(self):
        from hepta.hia_machine_aarch64_direct import A64Code
        from hepta.hia_machine_plan_aarch64 import VALUE_REGISTERS
        folder = self.output / "register-encodings"
        folder.mkdir()
        for register in VALUE_REGISTERS:
            assembly = (".text\n.globl sample\n.type sample,%function\nsample:\nmov "
                        + register + ",x0\nstr " + register + ",[sp]\nldr x9,[sp]\nmov x0,"
                        + register + "\nret\n.size sample,.-sample\n")
            src, obj = folder / (register + ".s"), folder / (register + ".o")
            src.write_text(assembly)
            self.run("encoding-" + register, [self.clang, "--target=aarch64-unknown-linux-gnu",
                "-c", "-x", "assembler", str(src), "-o", str(obj)])
            expected, relocations = elf_text_relocations(obj.read_bytes())
            code = A64Code()
            code.mov_rr(register, "x0"); code.store("sp", 0, register)
            code.load("x9", "sp"); code.mov_rr("x0", register); code.ret()
            actual, actual_relocations = code.finalize()
            if actual != expected or actual_relocations != relocations:
                raise ValueError("independent saved-register encoding differs: " + register)
            self.report["encoding_cases"].append({"register": register, "equal": True,
                "reference_text_hex": expected.hex(), "reference_relocations": relocations,
                "reference_object_sha256": sha256(obj.read_bytes()).hexdigest()})
        self.save()

    def execute(self):
        from hepta.hia_machine_plan_aarch64 import canonical
        from hepta.hia_program import verify_program
        from tools.hia_aarch64_main_fixtures import LINKER_SCRIPT
        self.report["schema"] = "hepta.hia.aarch64-register-plan-finite.v1"
        self.report["tools"] = {}
        for label, path in (("clang", self.clang), ("linker", self.linker), ("qemu", self.qemu)):
            if path is None:
                continue
            version = self.run("version-" + label, [path, "--version"])
            self.report["tools"][label] = {"path": path,
                "sha256": sha256(Path(path).read_bytes()).hexdigest(),
                "version": version.stdout.splitlines()[0]}
        self.register_encodings()
        document, plan, expected = fixture()
        folder = self.output / "saved-registers"
        folder.mkdir()
        (folder / "core.json").write_text(json.dumps(document, sort_keys=True, separators=(",", ":")) + "\n")
        (folder / "plan.json").write_bytes(canonical(plan))
        caller, observer = caller_source(), observer_assembly()
        (folder / "caller.c").write_text(caller)
        (folder / "observer.s").write_text(observer)
        (folder / "link.ld").write_text(LINKER_SCRIPT)
        self.run("emit-register-plan", [sys.executable, "-B", "-c", EMIT_CHILD, str(folder)])
        metadata = json.loads((folder / "object.json").read_bytes())
        actual_object = (folder / "core.o").read_bytes()
        layout = metadata["machine_layout"]
        if (metadata["object_sha256"] != sha256(actual_object).hexdigest()
                or metadata["core_sha256"] != verify_program(document).sha256
                or metadata["machine_plan"] != plan
                or metadata["machine_plan_sha256"] != sha256(canonical(plan)).hexdigest()
                or layout["object_sha256"] != metadata["object_sha256"]
                or layout["text_sha256"] != metadata["text_sha256"]
                or layout["machine_plan_sha256"] != metadata["machine_plan_sha256"]):
            raise ValueError("actual object, Core, register plan and layout identities differ")
        self.run("caller-register-plan", [self.clang, "--target=aarch64-unknown-linux-gnu",
            "-x", "c", "-std=c11", "-ffreestanding", "-nostdinc", "-fno-builtin",
            "-fno-stack-protector", "-fno-pie", "-fno-asynchronous-unwind-tables",
            "-fno-unwind-tables", "-O2", "-Wall", "-Wextra", "-Werror", "-c",
            str(folder / "caller.c"), "-o", str(folder / "caller.o")])
        self.run("observer-register-plan", [self.clang, "--target=aarch64-unknown-linux-gnu",
            "-c", "-x", "assembler", str(folder / "observer.s"), "-o", str(folder / "observer.o")])
        final_elf = folder / "program.elf"
        self.run("link-register-plan", [self.linker, "-m", "aarch64linux", "-static", "-z",
            "noexecstack", "-T", str(folder / "link.ld"), str(folder / "core.o"),
            str(folder / "caller.o"), str(folder / "observer.o"), "-o", str(final_elf)])
        final_sha256 = sha256(final_elf.read_bytes()).hexdigest()
        result = self.run(self.execution + "-register-plan", self.target_command(final_elf), timeout=30)
        expected_lines = ["HIA_DIRECT_AARCH64 case " + str(i) + " " + str(value)
                          for i, value in enumerate(expected)]
        expected_lines.append("HIA_AARCH64 resources 3 3 0 0")
        if result.stderr or result.stdout.splitlines() != expected_lines:
            raise ValueError("actual register, ABI, loop, call, or resource observation differs")
        if sha256(final_elf.read_bytes()).hexdigest() != final_sha256:
            raise ValueError("executed AArch64 ELF changed")
        self.report["scenarios"].append({"name": "saved-registers", "passed": True,
            "case_count": len(expected), "object": metadata,
            "caller_sha256": sha256(caller.encode()).hexdigest(),
            "abi_observer_sha256": sha256(observer.encode()).hexdigest(),
            "final_elf_sha256": final_sha256, "final_elf_stable_before_after": True,
            "observed_lines": result.stdout.splitlines(),
            "checks": ["ten callee-saved registers", "stack pointer restoration",
                "ten scalar arguments", "loop edge transfers", "caller value across HIA call",
                "live scalar across allocator/free", "explicit owner drop", "integer wrap"]})
        self.report.update(passed=True, emulated_execution=self.execution == "qemu",
            native_runner_execution=self.execution == "native", case_count=len(expected))
        self.save()
        return self.report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    parser.add_argument("--clang", default="clang-20")
    parser.add_argument("--linker", default="ld.lld")
    parser.add_argument("--qemu", default="qemu-aarch64")
    parser.add_argument("--execution", choices=("qemu", "native"), required=True)
    args = parser.parse_args()
    gate = RegisterGate(args.output, args.clang, args.linker, args.qemu, execution=args.execution)
    try:
        report = gate.execute()
    except BaseException:
        gate.report["error"] = traceback.format_exc(); gate.save(); raise
    print(json.dumps({"passed": report["passed"], "encodings": len(report["encoding_cases"]),
        "cases": report["case_count"], "execution_mode": report["execution_mode"],
        "native_runner_execution": report["native_runner_execution"], "output": str(gate.output)}))


if __name__ == "__main__":
    main()
