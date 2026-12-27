"""Actual HIA-generated pair leaves through the separate supplied-ELF model."""
import ctypes
import importlib.util
from pathlib import Path
import platform
import shutil
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_safe_core import (ARTIFACT_OBLIGATIONS, PAIR_ARTIFACT_PROFILE,
                                 SafeCoreRejected, validate_safe_core_artifact)
from hepta.hia_safe_core_leaf_elf import LEAF_LAYOUT, PAIR_LAYOUT
from tools.hia_pair_select import ENCODER_SHA256, build_encoder, encode
from tools.qualify_hia_pair_select import RELATIONS, _prove_and_publish, request_for

AVAILABLE = (platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"}
             and shutil.which("ld") and importlib.util.find_spec("z3"))
SOURCE = (Path(__file__).resolve().parents[1] / "benchmarks/hia_checked_plan/minimum.hepta").read_text()


@unittest.skipUnless(AVAILABLE, "Linux x86-64, ld and Z3 required")
class PairProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(prefix="hia-pair-proof-")
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.encoder = build_encoder(cls.root)

    def test_all_conditions_and_orders_even_with_unspecified_high_bits(self):
        for i, relation in enumerate(RELATIONS):
            for order in (0, 1):
                with self.subTest(relation=relation, order=order):
                    src = SOURCE.replace("compare.lt", "compare." + relation)
                    if order:
                        src = src.replace("select(lt,x,y)", "select(lt,y,x)")
                    program, name, request = request_for(assemble_program(src))
                    self.assertEqual(request, bytes([i, order]))
                    text = encode(self.encoder, request)
                    path = self.root / (relation + str(order) + ".so")
                    obj, receipt = _prove_and_publish(program, name, request, text, ENCODER_SHA256, path)
                    proof = receipt["validation"]
                    self.assertEqual(proof["profile"], PAIR_ARTIFACT_PROFILE)
                    self.assertEqual(proof["subject"]["artifact_layout"], PAIR_LAYOUT)
                    self.assertEqual([(r["name"], r["result"]) for r in proof["obligations"]],
                                     list(ARTIFACT_OBLIGATIONS))
                    self.assertTrue(proof["claims"]["no_explicit_stack_or_caller_memory_access"])
                    self.assertFalse(proof["claims"]["whole_language_soundness_proved"])
                    with self.assertRaises(SafeCoreRejected):
                        validate_safe_core_artifact(program, obj, path.read_bytes(),
                                                    artifact_layout=LEAF_LAYOUT, profile_version=3)
                    # Deliberately supply arbitrary upper bits at the ABI to check full RAX.
                    f = ctypes.CDLL(str(path)).calculate
                    f.argtypes, f.restype = [ctypes.c_uint64] * 2, ctypes.c_uint64
                    for x, y in [(0, 1), (0xffffffff, 0), (0xffffffff, 0xffffffff),
                                 (0x80000000, 0x7fffffff), (17, 29)]:
                        cond = (x == y, x != y, x < y, x <= y, x > y, x >= y)[i]
                        self.assertEqual(f(x | (0xfedcba98 << 32), y | (0x12345678 << 32)),
                                         x if cond != bool(order) else y)

    def test_valid_encoding_with_wrong_comparison_is_refuted_before_publication(self):
        program, name, request = request_for(assemble_program(SOURCE))
        wrong = encode(self.encoder, bytes((4, 0)))
        destination = self.root / "wrong.so"
        with self.assertRaises(SafeCoreRejected) as caught:
            _prove_and_publish(program, name, request, wrong, ENCODER_SHA256, destination)
        self.assertIsNotNone(caught.exception.counterexample)
        self.assertFalse(destination.exists())

    def test_non_pair_and_unsupported_machine_shape_are_rejected(self):
        for source in (SOURCE.replace("program.v9", "program.v8"),
                       SOURCE.replace("select(lt,x,y)", "select(lt,x,x)"),
                       SOURCE.replace("compare.lt(x,y)", "compare.gt(y,x)")):
            with self.assertRaises(ValueError):
                request_for(assemble_program(source))
        program, name, request = request_for(assemble_program(SOURCE))
        text = encode(self.encoder, request)
        path = self.root / "unsupported.so"
        with self.assertRaisesRegex(SafeCoreRejected, "32-byte leaf"):
            _prove_and_publish(program, name, request, b"\x90" + text, ENCODER_SHA256, path)
        self.assertFalse(path.exists())
