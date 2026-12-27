"""Explicit compact direct builds and refusal at each proof boundary."""
from contextlib import ExitStack
import ctypes
from dataclasses import replace
from hashlib import sha256
from importlib.util import find_spec
import os
from pathlib import Path
import platform
import shutil
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_pair8 as producer, hia_pair8_checked as checked
from hepta import hia_optimization as opt, hia_safe_core as safe
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_api import build_optimized_core_direct
from hepta.hia_native_differential import _pin_native_artifact
from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact
from hepta.hia_safe_core_leaf_elf import PAIR_LAYOUT, PAIR8_LAYOUT

SOURCE = (Path(__file__).resolve().parents[1] / "benchmarks/hia_checked_plan/minimum.hepta").read_text()
AVAILABLE = (platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"}
             and shutil.which("ld") and find_spec("z3"))


def source(op="lt", reverse=False):
    text = SOURCE.replace("compare.lt", "compare." + op)
    return text.replace("select(lt,x,y)", "select(lt,y,x)") if reverse else text


@unittest.skipUnless(AVAILABLE, "Linux x86-64, GNU ld and Z3 required")
class Pair8CheckedTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.output = Path(temp.name) / "minimum.so"
        self.base = assemble_program(SOURCE.replace("compare.lt(x,y)", "compare.gt(y,x)"))
        self.candidate = assemble_program(SOURCE)

    def build(self, **options):
        return build_optimized_core_direct(self.base, self.candidate, self.output, **{
            "instruction_profile": "u32-pair-select8.v1", "machine_validation": "safe-core",
            "kind": "shared", **options})

    def assert_clean(self):
        self.assertEqual(list(self.output.parent.iterdir()), [])

    def test_wrong_condition_refuted_and_equivalent_wrong_encoding_refused(self):
        right = producer.build_pair8(self.candidate)
        for condition, refusal in (("gt", "DIRECT_PROOF"), ("le", "DIRECT_BINDING")):
            wrong = producer.build_pair8(assemble_program(source(condition)))
            forged = replace(right, object_bytes=wrong.object_bytes, final_bytes=wrong.final_bytes,
                             text_bytes=wrong.text_bytes)
            with patch.object(producer, "build_pair8", return_value=forged), self.assertRaisesRegex(
                    opt.OptimizationRejected, refusal) as caught:
                self.build()
            if condition == "gt":
                self.assertIsNotNone(caught.exception.__cause__.counterexample)
            self.assert_clean()

    def test_incomplete_and_stale_proofs_refused(self):
        result = producer.build_pair8(self.candidate)
        valid = safe.validate_safe_core_artifact(self.candidate, result.object_bytes, result.final_bytes,
                                                 artifact_layout=PAIR8_LAYOUT, profile_version=3)
        for patch_data in ({"status": "unknown"}, {"complete": False}, {"subject": {}},
                           {"obligations": valid["obligations"][:-1]}, {"profile": safe.PAIR_ARTIFACT_PROFILE},
                           {"source_identity": {}}, {"image_binding": {}}):
            with self.subTest(fields=list(patch_data)), patch.object(
                    safe, "validate_safe_core_artifact", return_value={**valid, **patch_data}), self.assertRaises(
                    opt.OptimizationRejected):
                self.build()
            self.assert_clean()

    def test_swapped_object_request_and_final_image_refused(self):
        right = producer.build_pair8(self.candidate)
        other = producer.build_pair8(assemble_program(source("gt")))
        for item in (replace(right, request=other.request), replace(right, object_bytes=other.object_bytes),
                     replace(right, final_bytes=other.final_bytes), replace(right, text_bytes=other.text_bytes)):
            with patch.object(producer, "build_pair8", return_value=item), self.assertRaises(opt.OptimizationRejected):
                self.build()
            self.assert_clean()

    def test_post_publication_error_withdraws_own_artifact_and_preserves_existing(self):
        with patch.object(checked, "verify_published", side_effect=ValueError("post-check")), self.assertRaisesRegex(
                ValueError, "post-check"):
            self.build()
        self.assert_clean()
        self.output.write_bytes(b"keep")
        with self.assertRaisesRegex(opt.OptimizationRejected, "OPT_OUTPUT"):
            self.build()
        self.assertEqual(self.output.read_bytes(), b"keep")

    def test_no_implicit_selection_or_combined_profiles(self):
        for options in ({"machine_validation": "none"}, {"kind": "object"}, {"machine_plan": {}},
                        {"instruction_profile": "pair8"}, {"instruction_profile": True},
                        {"linker": "other"}):
            with self.subTest(options=options), self.assertRaises(opt.OptimizationRejected):
                self.build(**options)
            self.assert_clean()
        result = self.build(instruction_profile=None)
        self.assertNotIn("instruction_profile", result["binding"])
        self.assertNotEqual(result["machine_validation"]["profile"], safe.PAIR8_ARTIFACT_PROFILE)

    def test_inequivalent_core_never_runs_encoder(self):
        self.candidate = assemble_program(source("gt"))
        with patch.object(producer, "build_pair8") as build, self.assertRaisesRegex(
                opt.OptimizationRejected, "NOT_VERIFIED"):
            self.build()
        build.assert_not_called()
        self.assert_clean()

    def test_private_core_cannot_be_checked_as_a_public_symbol(self):
        actual = producer.build_pair8(self.candidate)
        private = {**self.candidate.as_dict(), "exports": []}
        with self.assertRaisesRegex(safe.SafeCoreRejected, "public Core entry"):
            safe.validate_safe_core_artifact(private, actual.object_bytes, actual.final_bytes,
                                             artifact_layout=PAIR8_LAYOUT, profile_version=3)

    def test_historical_profile_refuses_short_and_wrong_version(self):
        actual = producer.build_pair8(self.candidate)
        for layout, version in ((PAIR_LAYOUT, 3), (PAIR8_LAYOUT, 2), (None, 3)):
            with self.subTest(layout=layout, version=version), self.assertRaises(ValueError):
                safe.validate_safe_core_artifact(self.candidate, actual.object_bytes, actual.final_bytes,
                                                 artifact_layout=layout, profile_version=version)

    def test_rewrite_and_live_bytes_all_relations_both_directions(self):
        # Keep every descriptor until the final dlopen. Reusing one path
        # could cause the loader to return an earlier mapping.
        with ExitStack() as owned:
            for i, relation in enumerate(("eq", "ne", "lt", "le", "gt", "ge")):
                for direction in (0, 1):
                    with self.subTest(relation=relation, direction=direction):
                        self.output = self.output.with_name(relation + str(direction) + ".so")
                        text = source(relation, direction)
                        self.candidate = assemble_program(text)
                        inverse = ("eq", "ne", "gt", "ge", "lt", "le")[i]
                        self.base = assemble_program(text.replace("compare." + relation + "(x,y)",
                                                                  "compare." + inverse + "(y,x)"))
                        result = self.build()
                        binding = result["binding"]
                        self.assertNotEqual(binding["base_core_sha256"], binding["candidate_core_sha256"])
                        self.assertEqual(binding["request"], [i, direction])
                        self.assertEqual(result["binding_sha256"], opt._digest(binding))
                        self.assertFalse(result["claims"]["loaded_bytes_bound"])
                        self.assertFalse(result["claims"]["deployment_authority"])
                        self.assertFalse(result["claims"]["performance_qualified"])
                        self.assertEqual(result["native"]["text_bytes"], 8)
                        self.check_mapping(owned, result, i, direction)

    def check_mapping(self, owned, result, i, direction):
        proof, binding = result["machine_validation"], result["binding"]
        self.assertEqual(proof["profile"], safe.PAIR8_ARTIFACT_PROFILE)
        self.assertEqual(proof["subject"]["artifact_layout"], PAIR8_LAYOUT)
        self.assertEqual(proof["model_counts"]["decoded_instructions"], 4)
        self.assertEqual([(r["name"], r["result"]) for r in proof["obligations"]],
                         list(safe.ARTIFACT_OBLIGATIONS))
        built = producer.build_pair8(self.candidate)
        data, _, fd = _pin_native_artifact(self.output)
        owned.callback(os.close, fd)
        self.assertEqual(data, built.final_bytes)
        self.assertEqual(sha256(data).hexdigest(), binding["artifact_sha256"])
        self.assertEqual(sha256(built.object_bytes).hexdigest(), binding["object_sha256"])
        import _ctypes
        library = ctypes.CDLL("/proc/self/fd/" + str(fd), mode=os.RTLD_NOW | os.RTLD_LOCAL)
        owned.callback(_ctypes.dlclose, library._handle)
        fn = library.calculate
        fn.argtypes, fn.restype = [ctypes.c_uint64] * 2, ctypes.c_uint64

        def observe():
            live = bind_loaded_safe_core_artifact(built.object_bytes, data, "calculate",
                                                  fd, fn, artifact_layout=PAIR8_LAYOUT)
            self.assertEqual(live["image_binding"], proof["image_binding"])
            self.assertEqual(live["loaded_executable_bytes"], 8)
            self.assertEqual(live["loaded_executable_sha256"], binding["text_sha256"])
            self.assertTrue(live["exact_live_executable_bytes_observed"])
            self.assertFalse(live["serialized_evidence_is_authority"])

        observe()
        points = (0, 1, 2, 2**31-1, 2**31, 2**32-2, 2**32-1)
        for x in points:
            for y in points:
                cond = (x == y, x != y, x < y, x <= y, x > y, x >= y)[i]
                expected = x if cond != bool(direction) else y
                for hi, hj in ((0, 0), (0xffffffff, 0), (0x76543210, 0xfedcba98)):
                    self.assertEqual(fn(x | hi << 32, y | hj << 32), expected)
        observe()
