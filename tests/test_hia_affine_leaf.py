"""Functional conformance of the separate affine instruction profile."""
from pathlib import Path
import importlib.util
import platform
from shutil import which
import subprocess
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_safe_core import (
    LEAF_AFFINE_ARTIFACT_PROFILE, LEAF_AFFINE_POLICY, LEAF_IMMEDIATE_POLICY,
    SafeCoreRejected, validate_safe_core_artifact,
)
from hepta.hia_safe_core_leaf_elf import LEAF_LAYOUT
from hepta.hia_safe_core_x64 import SafeCoreMachineRejected, decode

AVAILABLE = (platform.system() == "Linux" and platform.machine() in {"x86_64", "amd64"}
             and which("ld") and importlib.util.find_spec("z3") is not None)


def core(factor, bias):
    return assemble_program(f"""hia-asm.v1 hepta.hia.program.v8 affine_module
exports(calc)
fn calc(x:u8) -> (u8) effects() entry(entry)
block entry(x:u8)
  a:u8 = const() {{"value":{factor}}}
  b:u8 = const() {{"value":{bias}}}
  t:u8 = int.mul.wrap(a,x)
  v:u8 = int.add.wrap(b,t)
  ret(v)
end
""").as_dict()


class AffineInstructions(unittest.TestCase):
    def test_closed_forms_and_signed_displacement(self):
        for index in range(4):
            for byte in range(256):
                text = bytes((141,68,63+index*64,byte,15,182,192,195))
                code = decode(text, affine_leaf=True)
                self.assertEqual(list(code), [0,4,7])
                self.assertEqual(code[0].args, (1 << index, byte if byte < 128 else byte - 256))
                self.assertEqual(code[4].op, "movzx_eax_al")
                self.assertEqual(code[7].op, "ret")

    def test_no_implicit_opt_in(self):
        text = bytes.fromhex("8d447f010fb6c0c3")
        for kwargs in [{}, {"affine_leaf":1}, {"word_memory_forms":True,"affine_leaf":True},
                       {"selfhost_scalar_forms":True,"affine_leaf":True}]:
            with self.assertRaises(SafeCoreMachineRejected):
                decode(text, **kwargs)
        for other in (text[:-1],text+b"\x90",bytes.fromhex("4883c0014881e0ff000000c3")):
            with self.assertRaises(SafeCoreMachineRejected):
                decode(other, affine_leaf=True)
        with self.assertRaisesRegex(SafeCoreRejected, "explicit leaf layout"):
            validate_safe_core_artifact(core(3,1),b"",b"",scalar_instruction_profile=LEAF_AFFINE_POLICY)

    @unittest.skipUnless(AVAILABLE, "Linux x86-64, GNU ld and Z3 are required")
    def test_complete_supplied_image_and_different_specification(self):
        with tempfile.TemporaryDirectory() as temp:
            d = Path(temp)
            for factor,sib,bias in ((2,63,0),(3,127,127),(5,191,128),(9,255,255)):
                with self.subTest(factor=factor,bias=bias):
                    data = bytes([141,68,sib,bias,15,182,192,195])
                    obj = write_elf_object(data, [
                        {"name":"calc","offset":0,"size":len(data),"global":True}], [])
                    path, final = d / "value.o", d / "value.so"
                    path.write_bytes(obj)
                    subprocess.run([which("ld"),"-m","elf_x86_64","-shared",
                                    "-z","defs","-z","noexecstack","-z","relro","-z","now",
                                    "--build-id=none","--hash-style=both",path,"-o",final],
                                   check=True,capture_output=True,timeout=15)
                    so = final.read_bytes()
                    for profile in (None,LEAF_IMMEDIATE_POLICY):
                        with self.assertRaises((SafeCoreRejected, SafeCoreMachineRejected)):
                            validate_safe_core_artifact(core(factor,bias),obj,so,
                                artifact_layout=LEAF_LAYOUT,scalar_instruction_profile=profile)
                    result = validate_safe_core_artifact(core(factor,bias),obj,so,
                        artifact_layout=LEAF_LAYOUT,scalar_instruction_profile=LEAF_AFFINE_POLICY)
                    self.assertTrue(result["ok"] and result["complete"])
                    self.assertEqual(result["profile"], LEAF_AFFINE_ARTIFACT_PROFILE)
                    self.assertEqual([r["result"] for r in result["obligations"]], ["sat"]+4*["unsat"])
                    self.assertEqual(result["model_counts"]["maximum_observed_stack_bytes"],0)
                    self.assertFalse(result["checker"]["producer_reemission_used"])
                    with self.assertRaises(SafeCoreRejected) as negative:
                        validate_safe_core_artifact(core(factor,(bias+1)%256),obj,so,
                            artifact_layout=LEAF_LAYOUT,scalar_instruction_profile=LEAF_AFFINE_POLICY)
                    self.assertEqual(negative.exception.validation["status"],"refuted")
                    self.assertEqual(negative.exception.counterexample["obligation"],
                                     "core_to_final_image_return_abort_and_caller_bytes")


if __name__ == "__main__":
    unittest.main()
