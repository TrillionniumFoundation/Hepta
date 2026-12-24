"""Whole-object internal-call tests, never device execution."""
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_arm64_call_module import emit_arm64_call_module_object
from hepta.hia_arm64_call_module_validation import validate_arm64_call_module_object, CallModuleRejected
from hepta.hia_arm64_scalar_module import emit_arm64_scalar_module_object, Arm64ScalarModuleRejected
from hepta.hia_core_api import build_arm64_call_module_object, build_profiles

TARGETS=("arm64-apple-macos13","aarch64-linux-android")
SOURCE=Path(__file__).parent/"fixtures/hia_arm64_call_module/calls.hepta"


class Arm64CallModuleTests(unittest.TestCase):
    def setUp(self):
        env=patch.dict(os.environ,{k:v for k,v in os.environ.items() if not k.startswith("HEPTA_HIA_")},clear=True)
        env.start();self.addCleanup(env.stop)
        self.checked=assemble_program(SOURCE.read_bytes());self.raw=self.checked.canonical_bytes

    def prove(self,obj,target):
        with patch("hepta.hia_arm64_call_module.emit_arm64_call_module_object",
                   side_effect=AssertionError("checker must not re-emit")):
            proof=validate_arm64_call_module_object(self.raw,obj,target=target)
        self.assertTrue(proof["ok"],proof.get("error"))
        self.assertEqual(proof["status"],"smt_validated_not_executed")
        self.assertEqual(proof["checker_before"],proof["checker_after"])
        self.assertEqual(proof["solver_before"],proof["solver_after"])
        self.assertEqual(set(proof["entries"]),{"alpha","beta","gamma","zeta"})
        for entry in proof["entries"].values():
            self.assertEqual([r["result"] for r in entry["obligations"]],["sat"]+["unsat"]*4)
            self.assertTrue(all(sha256(r["smt2"].encode()).hexdigest()==r["smt2_sha256"] for r in entry["obligations"]))
        self.assertEqual(len(proof["static_calls"]),4)
        self.assertEqual(len(proof["entries"]["zeta"]["dynamic_calls"]),4)
        self.assertTrue(proof["entries"]["zeta"]["peak_stack_bytes"]>proof["entries"]["alpha"]["peak_stack_bytes"])
        for key in ("re_emission_used","final_image_checked","loaded_image_checked","native_execution_observed",
                    "whole_abi_proved","whole_isa_proved","execution_authorized"):
            self.assertFalse(proof["scope"][key])
        return proof

    def test_complete_module_both_targets_and_nested_forward_backward_calls(self):
        texts=[]
        for target in TARGETS:
            obj,build=emit_arm64_call_module_object(self.raw,target=target)
            proof=self.prove(obj,target)
            self.assertEqual(proof["object_binding"],build["object_binding"])
            self.assertEqual(proof["static_calls"],build["emitted_calls"])
            calls=proof["static_calls"]
            self.assertTrue(any(c["site"]<c["target_offset"] for c in calls))
            self.assertTrue(any(c["site"]>c["target_offset"] for c in calls))
            self.assertEqual(build["object_binding"]["imports"],[])
            self.assertEqual(build["object_binding"]["relocations"],[])
            self.assertEqual(emit_arm64_call_module_object(self.raw,target=target)[0],obj)
            texts.append(build["text_sha256"])
        self.assertEqual(texts[0],texts[1])

    def test_wrong_bl_target_same_section_and_middle_and_self_refused(self):
        for target in TARGETS:
            obj,b=emit_arm64_call_module_object(self.raw,target=target)
            binding=b["object_binding"];at=binding["text_file_offset"]
            call=b["emitted_calls"][0];pc=call["site"]
            for dst in (binding["exports"]["beta"]["offset"],call["target_offset"]+4,
                        binding["exports"]["alpha"]["offset"],binding["text_bytes"]):
                bad=bytearray(obj);struct.pack_into("<I",bad,at+pc,0x94000000|(((dst-pc)//4)&0x03ffffff))
                proof=validate_arm64_call_module_object(self.raw,bytes(bad),target=target)
                self.assertFalse(proof["ok"])
            bad=bytearray(obj);struct.pack_into("<I",bad,at+pc,0xd503201f)
            self.assertFalse(validate_arm64_call_module_object(self.raw,bytes(bad),target=target)["ok"])

    def test_bad_frame_saved_lr_and_stack_write_refused(self):
        for target in TARGETS:
            obj,b=emit_arm64_call_module_object(self.raw,target=target)
            binding=b["object_binding"];at=binding["text_file_offset"]
            alpha=binding["exports"]["alpha"];begin=at+alpha["offset"];end=begin+alpha["size"]
            mutations=[(begin,0xa9bf73fd),(begin+8,0xd11003ff),(end-4,0xd65f03a0),
                       (end-8,0xa8c173fd)]
            # First local address: replace sub x16,x29,#8 with sub x16,x29,#0,
            # putting a real store into the saved frame pointer word.
            for pos in range(begin,end,4):
                if struct.unpack_from("<I",obj,pos)[0]==0xd10023b0:
                    mutations.append((pos,0xd10003b0));break
            self.assertEqual(len(mutations),5)
            for pos,word in mutations:
                bad=bytearray(obj);struct.pack_into("<I",bad,pos,word)
                self.assertFalse(validate_arm64_call_module_object(self.raw,bytes(bad),target=target)["ok"])

    def test_valid_machine_opcode_wrong_arithmetic_refuted(self):
        for target in TARGETS:
            obj,b=emit_arm64_call_module_object(self.raw,target=target)
            span=b["object_binding"]["exports"]["alpha"];at=b["object_binding"]["text_file_offset"]+span["offset"]
            bad=bytearray(obj);found=False
            for pc in range(at,at+span["size"],4):
                word=struct.unpack_from("<I",obj,pc)[0]
                if word==0xab0a0129:
                    struct.pack_into("<I",bad,pc,0xeb0a0129);found=True;break
            self.assertTrue(found)
            proof=validate_arm64_call_module_object(self.raw,bytes(bad),target=target)
            self.assertFalse(proof["ok"])
            self.assertEqual(proof["status"],"refuted",proof.get("error"))

    def test_explicit_api_proof_gated_and_leaf_profile_unchanged(self):
        self.assertNotIn("arm64-direct-internal-call-module-hosted",build_profiles())
        for target in TARGETS:
            with self.assertRaises(Arm64ScalarModuleRejected):
                emit_arm64_scalar_module_object(self.checked,target=target)
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/"module.o"
            receipt=build_arm64_call_module_object(self.raw,dest,target=TARGETS[0])
            self.assertTrue(receipt["ok"])
            self.assertEqual(sha256(dest.read_bytes()).hexdigest(),receipt["artifact_sha256"])
            self.assertTrue(receipt["validation"]["ok"])
            with self.assertRaises(CallModuleRejected):
                build_arm64_call_module_object(self.raw,dest,target=TARGETS[0])
            refused=Path(d)/"refused.o"
            with patch("hepta.hia_arm64_call_module.validate_arm64_call_module_object",return_value={"ok":False}):
                with self.assertRaises(CallModuleRejected):
                    build_arm64_call_module_object(self.raw,refused,target=TARGETS[0])
            self.assertFalse(refused.exists())
            self.assertEqual(list(Path(d).iterdir()),[dest])

    def test_recursive_graph_target_scope_and_native_selection_refuses(self):
        mutated=json.loads(self.raw)
        mutated["functions"][0]["blocks"][0]["ops"][0]["attrs"]["function"]="alpha"
        with self.assertRaises(ValueError):
            emit_arm64_call_module_object(json.dumps(mutated).encode(),target=TARGETS[0])
        with self.assertRaises(ValueError):
            emit_arm64_call_module_object(self.raw,target="aarch64-unknown-linux-gnu")
        with patch.dict(os.environ,{"HEPTA_HIA_UNKNOWN_MANIFEST":"/not/selected"}):
            with self.assertRaises(ValueError):
                emit_arm64_call_module_object(self.raw,target=TARGETS[0])
            self.assertFalse(validate_arm64_call_module_object(self.raw,b"bad",target=TARGETS[0])["ok"])
