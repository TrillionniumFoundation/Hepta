"""Explicit experiment source admission boundary and supplied machine tests."""
import struct, unittest
from hashlib import sha256
from unittest.mock import patch
from .emit import emit_object
from .verify import validate_object
from .oracle import cases,modes,oracle,literal_oracle_controls,SIGN,INF,MASK
from hepta.hia_agent_assembly import assemble_program

TARGETS=("arm64-apple-macos13","aarch64-linux-android")


class Arm64Binary64ExperimentTests(unittest.TestCase):
    def test_complete_actual_supplied_objects_and_model(self):
        hashes=[]
        for target in TARGETS:
            obj,b=emit_object(target=target)
            with patch("experiments.hia_arm64_binary64_leaf_20261224.emit.emit_object",side_effect=AssertionError("must not reemit")):
                p=validate_object(obj,target=target)
            self.assertTrue(p["ok"],p.get("error"));self.assertEqual(p["object_binding"],b["object_binding"])
            self.assertEqual([x["result"] for x in p["obligations"]],["unsat"]*7)
            self.assertEqual(p["decoded_words"],25)
            self.assertEqual([(x["fadd"],x["fp_touches"]) for x in p["paths"]],[(1,9),(0,0),(0,0)])
            self.assertEqual(p["checker_before"],p["checker_after"]);self.assertEqual(p["solver_before"],p["solver_after"])
            for x in p["obligations"]:self.assertEqual(x["smt2_sha256"],sha256(x["smt2"].encode()).hexdigest())
            self.assertEqual(p["authority"],"DENY_ALL");self.assertFalse(p["ordinary_typed_Core"])
            self.assertFalse(p["standard_f64_ABI"]);self.assertFalse(p["scope"]["native_execution_observed"])
            self.assertTrue(p["claims"]["exact_incoming_FPCR_FPSR_architectural_readback_restored"])
            self.assertTrue(p["claims"]["FPCR_untouched_bits_preserved"])
            hashes.append(b["text_sha256"])
        self.assertEqual(hashes[0],hashes[1])

    def test_semantic_valid_mutations_refuted(self):
        for target in TARGETS:
            obj,b=emit_object(target=target);at=b["object_binding"]["text_file_offset"]
            for word,new in ((1,0xf11ff97f),(4,0xf11ff97f),(14,0x9e670001),
                             (15,0x1e602800),(16,0x9e660021),
                             (17,0xd51b4429),(18,0xd51b440a),
                             (9,0xf2a0780b),(20,0xd2800020),(23,0xd2800021)):
                bad=bytearray(obj);struct.pack_into("<I",bad,at+word*4,new)
                p=validate_object(bytes(bad),target=target)
                self.assertFalse(p["ok"],(word,new));self.assertEqual(p["status"],"refuted",(word,p.get("error")))
                if word==9:
                    self.assertEqual(p["error"]["obligation"],"all_other_incoming_FPCR_bits_unchanged_on_every_write")

    def test_wrong_mask_sync_stack_unknown_system_and_FP_ops_refused(self):
        for target in TARGETS:
            obj,b=emit_object(target=target);at=b["object_binding"]["text_file_offset"]
            for word,new in ((8,0xd283e06b),(12,0xd280000b),(19,0xd280000b),(6,0xd5381009),
                             (13,0x9e670008),(15,0x1e610800),(20,0x910003e0),(21,0xd65f03a0)):
                bad=bytearray(obj);struct.pack_into("<I",bad,at+word*4,new)
                self.assertFalse(validate_object(bytes(bad),target=target)["ok"])
            self.assertFalse(validate_object(obj[:-1],target=target)["ok"])

    def test_ordinary_types_not_promoted(self):
        for typ in ("u64","f32","f64","vec4f32"):
            source=f"hia-asm.v2 hepta.hia.program.v9 fp_probe\nexports(entry)\nfn entry(x:{typ}) -> ({typ}) effects() entry(start)\nblock start(*)\n  ret(x)\nend\n"
            if typ=="u64":self.assertTrue(assemble_program(source).sha256)
            else:
                with self.assertRaises(ValueError):assemble_program(source)

    def test_exact_integer_oracle_cases_and_modes(self):
        self.assertEqual(len(literal_oracle_controls()),13)
        pairs=cases();self.assertEqual(len(pairs),len(set(pairs)));self.assertGreaterEqual(len(pairs),1152)
        self.assertEqual(len(modes()),8)
        self.assertTrue(any(oracle(a,b)==(0,SIGN) for a,b in pairs))
        self.assertTrue(any(oracle(a,b)==(0,INF) for a,b in pairs))
        self.assertTrue(any(oracle(a,b)==(1,0) for a,b in pairs))
        self.assertTrue(any(0<oracle(a,b)[1]&~SIGN<1<<52 for a,b in pairs))
