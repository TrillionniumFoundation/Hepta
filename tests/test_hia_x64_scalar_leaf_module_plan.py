"""Direct scalar-leaf plan proof, fail-closed negatives and real SysV calls."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_x64_scalar_leaf_module_plan import (
    PLAN_SCHEMA, PROFILE, X64LeafPlanRejected, _encode,
    build_verified_x64_leaf_module_object, emit_unverified_x64_leaf_module,
)
from hepta.hia_x64_scalar_leaf_module_validation import (
    LeafModuleUnsupported, bind_x64_leaf_module_object, decode_leaf, validate_x64_leaf_module_object,
)

SOURCE = Path(__file__).parent / "fixtures/hia_host_region/scalars.hepta"
NAMES = ("hia_region_fold", "hia_region_byte")
OBJECT_SHA = "ed3f100935a1bf8327c65cb24e47cea66e032a93883511855116ee1e29477326"
DEFAULT_SHA = "0ae3f9a3a28df8d6e2ad82eb1851cc8ae29d9e04c72e76f6cf5b9d9c91a6a6ed"
V5_SHA = "383065dd80b4314e3076a53f51897e36761a617c5f56b8793ab8529f5614e9c0"

# Same previous plan tested against the frozen scalar fixture, not a new
# optimizer or redefinition of the old default.
def old_plan(program):
    return {"schema": "hepta.hia.agent.machine-plan.v5", "core_sha256": program.sha256, "block_order": {},
            "function_order": list(NAMES), "function_alignment": 1,
            "instruction_selection": {"alu_immediate": "imm8_if_exact", "move_immediate": "mov32_if_exact",
                                      "scalar_select": "cmov_scalar"},
            "scratch_registers": {"r10": "r10", "r11": "r11"},
            "value_registers": {"hia_region_fold": {"acc":"r8","value":"r9","sum":"r12"},
                "hia_region_byte": {"seed":"r8","index":"r9","at":"r12","sum":"r9","result":"r12"}}}


def leaf_plan(program):
    return {"schema": PLAN_SCHEMA, "profile": PROFILE, "core_sha256": program.sha256,
            "functions": {"hia_region_fold": [{"op":"lea64","dst":"rax","base":"rdi","index":"rsi"},{"op":"ret"}],
                "hia_region_byte": [{"op":"lea32","dst":"rax","base":"rdi","index":"rsi"},
                    {"op":"zext8","dst":"rax","src":"rax"},{"op":"ret"}]}}


# An independent SysV caller checks complete RAX and the 6 integer
# callee-saved registers. Feed dirty high argument bits deliberately.
ABI_ASSEMBLY = """
.text
.globl check_entry
.type check_entry,@function
check_entry:
    push %rbp
    push %rbx
    push %r12
    push %r13
    push %r14
    push %r15
    sub $24,%rsp
    mov %rcx,0(%rsp)
    mov %rsp,8(%rsp)
    mov %rdi,%r11
    mov %rsi,%rdi
    mov %rdx,%rsi
    movabs $0x123456789abcdef0,%rbp
    movabs $0x9876543210fedcba,%rbx
    movabs $0x8000000000000001,%r12
    movabs $0xfedcba9876543210,%r13
    movabs $0xaabbccddaabbccdd,%r14
    movabs $0x1111222233334444,%r15
    movabs $0xdeadbeef01234567,%rdx
    movabs $0xdecafbad89abcdef,%rcx
    movabs $0x8877665544332211,%r8
    movabs $0xfeedfacecafebabe,%r9
    movabs $0x1122334455667788,%r10
    call *%r11
    cmp %rsp,8(%rsp)
    jne .Lbad
    mov 0(%rsp),%rcx
    mov %rax,(%rcx)
    movabs $0x123456789abcdef0,%rcx
    cmp %rcx,%rbp
    jne .Lbad
    movabs $0x9876543210fedcba,%rcx
    cmp %rcx,%rbx
    jne .Lbad
    movabs $0x8000000000000001,%rcx
    cmp %rcx,%r12
    jne .Lbad
    movabs $0xfedcba9876543210,%rcx
    cmp %rcx,%r13
    jne .Lbad
    movabs $0xaabbccddaabbccdd,%rcx
    cmp %rcx,%r14
    jne .Lbad
    movabs $0x1111222233334444,%rcx
    cmp %rcx,%r15
    jne .Lbad
    mov $1,%eax
    jmp .Ldone
.Lbad:
    xor %eax,%eax
.Ldone:
    add $24,%rsp
    pop %r15
    pop %r14
    pop %r13
    pop %r12
    pop %rbx
    pop %rbp
    ret
.size check_entry,.-check_entry
.section .note.GNU-stack,"",@progbits
"""
ABI_C = """
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <inttypes.h>
extern uint64_t hia_region_fold(uint64_t,uint64_t);
extern uint8_t hia_region_byte(uint32_t,size_t);
extern int check_entry(void *,uint64_t,uint64_t,uint64_t *);
static unsigned long checked;
static int check(uint64_t a,uint64_t b) {
    uint64_t x=0, y=0;
    if(!check_entry((void *)hia_region_fold,a,b,&x) || x!=a+b) return 1;
    if(!check_entry((void *)hia_region_byte,a,b,&y) || y!=(uint8_t)((uint32_t)a+(uint32_t)b)) return 2;
    checked+=2; return 0;
}
int main(void) {
    const uint64_t v[]={0,1,UINT64_MAX,UINT64_MAX-1,0x100000000ULL,0x8000000000000000ULL,0x123456789abcdef0ULL};
    for(size_t i=0;i<sizeof(v)/sizeof(v[0]);i++)for(size_t j=0;j<sizeof(v)/sizeof(v[0]);j++)
        if(check(v[i],v[j])) return 1;
    uint64_t s=0x93d765c1842a9b0fULL;
    for(unsigned i=0;i<4096;i++){s=s*6364136223846793005ULL+1;uint64_t q=s^(s>>13);if(check(s,q))return 2;}
    printf("PASS: %lu full-RAX, callee-save and stack observations\\n",checked);
    return 0;
}
"""


class X64LeafModulePlanTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {k:v for k,v in os.environ.items() if not k.startswith("HEPTA_HIA_")}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.program = assemble_program(SOURCE.read_bytes())
        self.plan = leaf_plan(self.program)

    def build(self):
        path = self.root / "module.o"
        result = build_verified_x64_leaf_module_object(self.program, path, machine_plan=self.plan)
        return path, result

    def test_exact_object_independent_all_input_proof_and_old_bytes_unchanged(self):
        self.assertEqual(sha256(emit_program_machine(self.program).object_bytes).hexdigest(), DEFAULT_SHA)
        self.assertEqual(sha256(emit_program_machine(self.program,machine_plan=old_plan(self.program)).object_bytes).hexdigest(), V5_SHA)
        path, built = self.build()
        self.assertEqual(sha256(path.read_bytes()).hexdigest(), OBJECT_SHA)
        self.assertEqual(built["text_bytes"], 12)
        self.assertFalse(built["native_execution_observed"])
        proof = built["supplied_object_validation"]
        self.assertEqual(proof["status"], "smt_validated_not_executed")
        self.assertEqual(proof["checker_before"], proof["checker_after"])
        self.assertEqual(proof["solver_before"], proof["solver_after"])
        for entry in proof["entries"].values():
            self.assertEqual([r["result"] for r in entry["obligations"]], ["sat", "unsat", "unsat"])
        # Actual object checker must not call the plan encoder or the ELF writer.
        with patch("hepta.hia_x64_scalar_leaf_module_plan._encode", side_effect=AssertionError("re-emission")), \
             patch("hepta.hia_machine_elf.write_elf_object", side_effect=AssertionError("object regeneration")):
            supplied = validate_x64_leaf_module_object(self.program.canonical_bytes, path.read_bytes())
        self.assertTrue(supplied["ok"])
        self.assertEqual(supplied["object_binding"], proof["object_binding"])

    def test_full_rax_dirty_high_byte_and_wrong_fold_are_refuted_before_publication(self):
        for name, bad in (("hia_region_byte", [{"op":"lea32","dst":"rax","base":"rdi","index":"rsi"},{"op":"ret"}]),
                          ("hia_region_fold", [{"op":"lea32","dst":"rax","base":"rdi","index":"rsi"},{"op":"ret"}])):
            with self.subTest(name=name):
                plan = deepcopy(self.plan)
                plan["functions"][name] = bad
                obj = emit_unverified_x64_leaf_module(self.program,machine_plan=plan).object_bytes
                result = validate_x64_leaf_module_object(self.program.canonical_bytes,obj)
                self.assertEqual(result["status"], "refuted")
                self.assertEqual(result["error"], {"entry":name,"obligation":"full_rax_equals_zero_extended_core_result"})
                with self.assertRaises(X64LeafPlanRejected) as refused:
                    build_verified_x64_leaf_module_object(self.program,self.root/"bad.o",machine_plan=plan)
                self.assertEqual(refused.exception.validation["status"], "refuted")
                self.assertFalse((self.root/"bad.o").exists())

    def test_exact_byte_and_metadata_negatives(self):
        machine = emit_unverified_x64_leaf_module(self.program,machine_plan=self.plan)
        text,binding = bind_x64_leaf_module_object(machine.object_bytes,NAMES)
        self.assertEqual(text,bytes.fromhex("488d0437c38d04370fb6c0c3"))
        at=binding["text_file_offset"]
        # Modify actual first function bytes, not a generated plan or receipt.
        for replacement, status in ((bytes.fromhex("488d1c37c3"),"unsupported"), # write RBX
                                    (bytes.fromhex("488d043fc3"),"refuted"), # a+a
                                    (bytes.fromhex("e800000000"),"unsupported")): # direct call
            altered=bytearray(machine.object_bytes)
            altered[at:at+5]=replacement
            report=validate_x64_leaf_module_object(self.program.canonical_bytes,bytes(altered))
            self.assertEqual(report["status"],status,report.get("error"))
            self.assertFalse(report["ok"])
        foreign=bytearray(machine.object_bytes)
        struct.pack_into("<H",foreign,18,183)  # wrong ELF machine
        self.assertFalse(validate_x64_leaf_module_object(self.program.canonical_bytes,bytes(foreign))["ok"])
        self.assertFalse(validate_x64_leaf_module_object(self.program.canonical_bytes,machine.object_bytes+b"\0")["ok"])
        # Overlap the extents of both defined external exports in the actual table.
        overlap=bytearray(machine.object_bytes)
        shoff=struct.unpack_from("<Q",overlap,40)[0]
        symoff=struct.unpack_from("<Q",overlap,shoff+3*64+24)[0]
        struct.pack_into("<Q",overlap,symoff+2*24+8,0)
        self.assertFalse(validate_x64_leaf_module_object(self.program.canonical_bytes,bytes(overlap))["ok"])

    def test_plan_rejects_opaque_operations_native_owner_and_unsupported_core(self):
        for bad in (
                {**self.plan,"schema":"hepta.hia.agent.machine-plan.v5"},
                {**self.plan,"core_sha256":"0"*64},
                {**self.plan,"functions":{}},
                {**self.plan,"functions":{**self.plan["functions"],"hia_region_fold":[{"op":"ret"},{"op":"ret"}]}},
                {**self.plan,"functions":{**self.plan["functions"],"hia_region_fold":[{"op":"lea64","dst":"rbx","base":"rdi","index":"rsi"},{"op":"ret"}]}},
                {**self.plan,"functions":{**self.plan["functions"],"hia_region_fold":[{"op":"load64","dst":"rax","src":"rdi"},{"op":"ret"}]}},
                {**self.plan,"functions":{**self.plan["functions"],"hia_region_fold":[{"op":"imm64","dst":"rax","value":True},{"op":"ret"}]}},
            ):
            with self.assertRaises(ValueError):
                emit_unverified_x64_leaf_module(self.program,machine_plan=bad)
        with patch.dict(os.environ,{"HEPTA_HIA_MACHINE_PLAN_MANIFEST":""}):
            with self.assertRaises(ValueError):
                emit_unverified_x64_leaf_module(self.program,machine_plan=self.plan)
        signed = assemble_program(SOURCE.read_bytes().replace(b"acc:u64",b"acc:i64").replace(b"value:u64",b"value:i64")
                                     .replace(b"-> (u64)",b"-> (i64)").replace(b"sum:u64",b"sum:i64"))
        with self.assertRaises(ValueError):
            emit_unverified_x64_leaf_module(signed,machine_plan=leaf_plan(signed))

    def test_create_only_and_proof_failure_cannot_publish(self):
        p, built = self.build()
        before=p.read_bytes()
        with self.assertRaises(ValueError):
            build_verified_x64_leaf_module_object(self.program,p,machine_plan=self.plan)
        self.assertEqual(p.read_bytes(),before)
        with patch("hepta.hia_x64_scalar_leaf_module_plan.validate_x64_leaf_module_object",return_value={"ok":False,"status":"unknown"}):
            with self.assertRaises(X64LeafPlanRejected):
                build_verified_x64_leaf_module_object(self.program,self.root/"unknown.o",machine_plan=self.plan)
        self.assertFalse((self.root/"unknown.o").exists())

    def test_exact_register_encoding_and_decoder_form_matrix(self):
        # Include low-byte REX naming and extended register combinations.
        registers={"rax":0,"rcx":1,"rdx":2,"rsi":6,"rdi":7,"r8":8,"r9":9,"r10":10,"r11":11}
        for d,did in registers.items():
            for s,sid in registers.items():
                for kind in ("mov","add","sub","mul"):
                    for width in (32,64):
                        raw=_encode({"op":kind+str(width),"dst":d,"src":s})+b"\xc3"
                        self.assertEqual(decode_leaf(raw),((kind,width,did,sid),("ret",)))
                self.assertEqual(decode_leaf(_encode({"op":"zext8","dst":d,"src":s})+b"\xc3"),
                                 (("zext8",32,did,sid),("ret",)))
                self.assertEqual(decode_leaf(_encode({"op":"lea64","dst":d,"base":"r8","index":s})+b"\xc3"),
                                 (("lea",64,did,8,sid),("ret",)))
            for width,value in ((32,0xffffffff),(64,0xffffffffffffffff)):
                self.assertEqual(decode_leaf(_encode({"op":"imm"+str(width),"dst":d,"value":value})+b"\xc3"),
                                 (("imm",width,did,value),("ret",)))
        for bad in (b"\xc3\x90",b"\x90\xc3",b"\x0f\xb6\xc6\xc3",b"\x40\x0f\xb6\xc0\xc3",b"\x50\xc3"):
            with self.assertRaises(LeafModuleUnsupported): decode_leaf(bad)

    def test_actual_supplied_alternative_register_arithmetic_proof(self):
        raw=SOURCE.read_bytes().replace(b"int.add.wrap",b"int.mul.wrap")
        program=assemble_program(raw)
        plan=leaf_plan(program)
        plan["functions"]["hia_region_fold"]=[{"op":"mov64","dst":"r10","src":"rdi"},
            {"op":"mul64","dst":"r10","src":"rsi"},{"op":"mov64","dst":"rax","src":"r10"},{"op":"ret"}]
        plan["functions"]["hia_region_byte"]=[{"op":"mov32","dst":"r11","src":"rdi"},
            {"op":"mul32","dst":"r11","src":"rsi"},{"op":"zext8","dst":"rax","src":"r11"},{"op":"ret"}]
        object_bytes=emit_unverified_x64_leaf_module(program,machine_plan=plan).object_bytes
        self.assertTrue(validate_x64_leaf_module_object(program.canonical_bytes,object_bytes)["ok"])

    @unittest.skipUnless(platform.system()=="Linux" and platform.machine()=="x86_64" and shutil.which("cc"),
                         "independent x64 SysV execution requires Linux x86_64 and C linker")
    def test_real_full_rax_and_callee_state_original_8290_calls(self):
        p,_=self.build()
        (self.root/"abi.c").write_text(ABI_C)
        (self.root/"abi.S").write_text(ABI_ASSEMBLY)
        executable=self.root/"check"
        subprocess.run(["cc","-O2",str(self.root/"abi.c"),str(self.root/"abi.S"),str(p),"-o",str(executable)],
                       capture_output=True,timeout=30,check=True)
        actual=subprocess.run([str(executable)],capture_output=True,timeout=15,check=True)
        self.assertEqual(actual.stdout,b"PASS: 8290 full-RAX, callee-save and stack observations\n")


if __name__ == "__main__":
    unittest.main()
