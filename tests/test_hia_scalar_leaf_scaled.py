"""Scoped scaled-address leaf controls: independent final bytes and full RAX."""
from contextlib import contextmanager
from copy import deepcopy
import ctypes
import _ctypes
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import tempfile
import unittest
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import patch

from hepta.clang_capture import run_bounded
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_native_differential import _pin_native_artifact
from hepta.hia_program import verify_program
from hepta.hia_safe_core import (LEAF_IMMEDIATE_POLICY, LEAF_SCALED_POLICY,
    LEAF_SCALED_ARTIFACT_PROFILE, SafeCoreRejected, _leaf_machine_profile,
    validate_safe_core_artifact)
from hepta.hia_safe_core_leaf_elf import LEAF_LAYOUT
from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact
from hepta.hia_safe_core_selfhost_elf import SELFHOST_SCALAR_LAYOUT
from hepta.hia_safe_core_x64 import SafeCoreMachineRejected, decode
from hepta.hia_scalar_leaf import (PLAN_SCHEMA, PLAN_SCHEMA_V2, PLAN_SCHEMA_V3,
    PROFILE, PROFILE_V2, PROFILE_V3, ScalarLeafRejected,
    build_verified_scalar_leaf, emit_scalar_leaf)
from tests.test_hia_scalar_leaf import affine_core, plan_for

AVAILABLE = (platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"}
             and shutil.which("ld") is not None and importlib.util.find_spec("z3") is not None)


def core_for(scale=2, displacement=1):
    core, _ = affine_core()
    ops = core["functions"][0]["blocks"][0]["ops"]
    ops[0]["attrs"]["value"] = scale + 1
    ops[2]["attrs"]["value"] = displacement & 255
    return core


def scaled_plan(core, scale=2, displacement=1):
    block = core["functions"][0]["blocks"][0]
    return {"schema": PLAN_SCHEMA_V3, "profile": PROFILE_V3,
        "core_sha256": verify_program(core).sha256,
        "entry": {"value": block["params"][0]["name"], "register": "rdi", "word_bits": 64},
        "lea": {"width": 64, "destination": "rax", "base": "rdi", "index": "rdi",
                "scale": scale, "displacement": displacement, "displacement_bits": 8},
        "return": {"value": block["term"]["values"][0], "register": "rax",
                   "normalization": "movzx_eax_al", "result_bits": 8}}


class ScaledLeafAdmissionTests(unittest.TestCase):
    def test_explicit_plan_emits_nine_bytes_without_using_the_ordinary_encoder(self):
        core = core_for(); plan = scaled_plan(core); original = deepcopy(plan)
        with patch("hepta.hia_scalar_leaf.Code", side_effect=AssertionError("ordinary encoder used")):
            image = emit_scalar_leaf(core, machine_plan=plan)
        self.assertEqual(plan, original)
        self.assertEqual(image.text_bytes, bytes.fromhex("48 8d 44 7f 01 0f b6 c0 c3"))
        self.assertEqual((image.profile, image.scalar_instruction_profile),
                         (PROFILE_V3, LEAF_SCALED_POLICY))

    def test_complete_closed_plan_and_exact_integer_types(self):
        core = core_for(); plan = scaled_plan(core); variants = []
        for key in plan:
            p = deepcopy(plan); del p[key]; variants.append(p)
        for key in ("entry", "lea", "return"):
            for bad in ([], None, True):
                p = deepcopy(plan); p[key] = bad; variants.append(p)
            for field in plan[key]:
                p = deepcopy(plan); del p[key][field]; variants.append(p)
            p = deepcopy(plan); p[key]["unreviewed"] = 1; variants.append(p)
        for key, field, values in (
            ("entry", "word_bits", (True, 64.0, 32, 128)),
            ("lea", "width", (True, 64.0, 32)),
            ("lea", "scale", (True, 2.0, 0, 3, 16, -1)),
            ("lea", "displacement", (True, 1.0, -129, 128, 255)),
            ("lea", "displacement_bits", (True, 8.0, 32)),
            ("return", "result_bits", (True, 8.0, 32, 64)),
            ("entry", "register", ("rax", "rbx", "rsi")),
            ("lea", "destination", ("rdi", "rbx", "r12")),
            ("lea", "base", ("rax", "rsp", "r8", None)),
            ("lea", "index", ("rax", "rsp", "r8", None)),
            ("return", "register", ("rdi", "rbx")),
            ("return", "normalization", ("none", "mov_eax_eax", "movsx_rax_al")),
            ("entry", "value", ("absent", "answer")),
            ("return", "value", ("absent", "x")),
        ):
            for value in values:
                p = deepcopy(plan); p[key][field] = value; variants.append(p)
        for key, value in (("schema", PLAN_SCHEMA), ("schema", PLAN_SCHEMA_V2),
                           ("profile", PROFILE), ("profile", PROFILE_V2),
                           ("core_sha256", "0" * 64), ("value_registers", {})):
            p = deepcopy(plan); p[key] = value; variants.append(p)
        for index, candidate in enumerate(variants):
            with self.subTest(index=index), self.assertRaises(ScalarLeafRejected):
                emit_scalar_leaf(core, machine_plan=candidate)

    def test_all_scales_and_signed_displacement_boundaries_decode_from_bytes(self):
        for scale in (1, 2, 4, 8):
            for displacement in (-128, -1, 0, 127):
                with self.subTest(scale=scale, displacement=displacement):
                    core = core_for(scale, displacement)
                    image = emit_scalar_leaf(core, machine_plan=scaled_plan(core, scale, displacement))
                    decoded = decode(image.text_bytes, scalar_leaf_scaled_forms=True)
                    self.assertEqual(list(decoded), [0, 5, 8])
                    self.assertEqual(decoded[0].args, (0, 7, 7, scale, displacement))
                    self.assertEqual([i.op for i in decoded.values()],
                                     ["lea_scaled", "normalize_rax_u8", "ret"])

    def test_old_profiles_retain_their_exact_affine_bytes(self):
        core, mapping = affine_core()
        v1 = plan_for(core, mapping)
        v2 = {**v1, "schema": PLAN_SCHEMA_V2, "profile": PROFILE_V2,
              "constant_forms": {"factor": "materialize64", "one": "embedded_only"},
              "operation_forms": {"product": "register", "answer": "rhs_simm8"}}
        expected_v1 = bytes.fromhex(
            "49 89 f8 49 b9 03 00 00 00 00 00 00 00 4c 89 c2 49 0f af d1 "
            "49 b8 01 00 00 00 00 00 00 00 49 89 d1 4d 01 c1 4c 89 c8 "
            "48 81 e0 ff 00 00 00 c3")
        expected_v2 = bytes.fromhex(
            "49 89 f8 49 b9 03 00 00 00 00 00 00 00 4c 89 c2 49 0f af d1 "
            "49 89 d1 49 83 c1 01 4c 89 c8 48 81 e0 ff 00 00 00 c3")
        self.assertEqual(emit_scalar_leaf(core, machine_plan=v1).text_bytes, expected_v1)
        self.assertEqual(emit_scalar_leaf(core, machine_plan=v2).text_bytes, expected_v2)
        self.assertEqual((len(expected_v1), len(expected_v2)), (47, 38))

    def test_default_decoder_and_other_profiles_do_not_gain_scaled_forms(self):
        text = bytes.fromhex("48 8d 44 7f 01 0f b6 c0 c3")
        for kw in ({}, {"selfhost_scalar_forms": True}, {"word_memory_forms": True},
                   {"selfhost_scalar_forms": True, "selfhost_u32_forms": True}):
            with self.subTest(kw=kw), self.assertRaises(SafeCoreMachineRejected):
                decode(text, **kw)
        for bad in (1, "yes", None, []):
            with self.subTest(flag=bad), self.assertRaises(SafeCoreMachineRejected):
                decode(text, scalar_leaf_scaled_forms=bad)
        for flag in ("selfhost_scalar_forms", "word_memory_forms"):
            with self.subTest(mixed=flag), self.assertRaises(SafeCoreMachineRejected):
                decode(text, scalar_leaf_scaled_forms=True, **{flag: True})

    def test_malformed_rex_sib_width_register_return_and_boundaries_fail_closed(self):
        original = bytes.fromhex("48 8d 44 7f 01 0f b6 c0 c3")
        candidates = [original[:n] for n in range(len(original))] + [original + b"\x90"]
        edits = {0: (0x40, 0x47, 0x49, 0x4a, 0x4c), 1: (0x8b, 0x89),
                 2: (0x04, 0x84, 0xc4, 0x4c, 0x45),
                 3: (0x67, 0x7c, 0x78, 0x77), 5: (0x48, 0x90),
                 6: (0xbe, 0xb7), 7: (0xc1, 0xc8), 8: (0xc2, 0x90)}
        for index, values in edits.items():
            for value in values:
                changed = bytearray(original); changed[index] = value; candidates.append(bytes(changed))
        for number, candidate in enumerate(candidates):
            with self.subTest(case=number), self.assertRaises(SafeCoreMachineRejected):
                decode(candidate, scalar_leaf_scaled_forms=True)

    def test_internal_decoded_policy_shapes_cannot_hide_boolean_or_wrong_registers(self):
        text = bytes.fromhex("48 8d 44 7f 01 0f b6 c0 c3")
        decoded = decode(text, scalar_leaf_scaled_forms=True)
        for args in ((True, 7, 7, 2, 1), (0, True, 7, 2, 1), (0, 7, 7, True, 1),
                     (0, 7, 7, 2, True), (0, 7, 7, 3, 1), (0, 7, 7, 2, 128),
                     (0, 7, 7, 2, -129), (3, 7, 7, 2, 1), (0, 4, 7, 2, 1),
                     (0, 7, 7, 2), (0, 7, 7, 2, 1, 0)):
            altered = dict(decoded); altered[0] = replace(decoded[0], args=args)
            with self.subTest(args=args), self.assertRaises(SafeCoreRejected):
                _leaf_machine_profile(SimpleNamespace(code=altered), {"text": text},
                                      scalar_instruction_profile=LEAF_SCALED_POLICY)

    def test_policy_is_bound_to_its_leaf_layout_and_original_core_scope(self):
        core = core_for()
        for layout in (None, SELFHOST_SCALAR_LAYOUT):
            with self.subTest(layout=layout), self.assertRaises(SafeCoreRejected):
                validate_safe_core_artifact(core, b"", b"", artifact_layout=layout,
                                           scalar_instruction_profile=LEAF_SCALED_POLICY)
        wide = deepcopy(core); fn = wide["functions"][0]
        fn["params"][0]["type"] = fn["returns"][0] = fn["blocks"][0]["params"][0]["type"] = "u32"
        for operation in fn["blocks"][0]["ops"]:
            operation["out"][0]["type"] = "u32"
        with self.assertRaises(ScalarLeafRejected):
            emit_scalar_leaf(wide, machine_plan=scaled_plan(wide))
        with patch.dict(os.environ, {"HEPTA_HIA_CORE_EMITTER_MANIFEST": "unsupported-selected-owner"}):
            with self.assertRaises(ScalarLeafRejected):
                emit_scalar_leaf(core, machine_plan=scaled_plan(core))


@unittest.skipUnless(AVAILABLE, "Linux x86-64, GNU ld and pinned Z3 are required")
class ScaledLeafActualTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        retained = os.environ.get("HEPTA_TEST_SCALED_LEAF_ARTIFACT_ROOT")
        if retained:
            cls.root = Path(retained).absolute()
            cls.root.mkdir(parents=False, mode=0o700, exist_ok=False)
        else:
            cls.temporary = tempfile.TemporaryDirectory(prefix="hia-scaled-leaf-")
            cls.addClassCleanup(cls.temporary.cleanup)
            cls.root = Path(cls.temporary.name)
        cls.core = core_for(); cls.plan = scaled_plan(cls.core)
        cls.image = emit_scalar_leaf(cls.core, machine_plan=cls.plan)
        cls.path = cls.root / "affine.so"; cls.queries = cls.root / "affine-queries"
        cls.commands = []
        cls.build = build_verified_scalar_leaf(cls.core, cls.path, machine_plan=cls.plan,
            query_directory=cls.queries, command_log=cls.commands)
        (cls.root / "affine.build.json").write_text(json.dumps(cls.build, indent=2) + "\n")
        (cls.root / "affine.commands.json").write_text(json.dumps(cls.commands, indent=2) + "\n")
        (cls.root / "affine.core.json").write_text(json.dumps(cls.core, indent=2) + "\n")
        (cls.root / "affine.plan.json").write_text(json.dumps(cls.plan, indent=2) + "\n")
        (cls.root / "affine.o").write_bytes(cls.image.object_bytes)

    def checked(self, validation, queries):
        from hashlib import sha256
        self.assertTrue(validation["ok"] and validation["complete"])
        self.assertEqual(validation["profile"], LEAF_SCALED_ARTIFACT_PROFILE)
        self.assertEqual(validation["subject"]["scalar_instruction_profile"], LEAF_SCALED_POLICY)
        self.assertEqual([row["result"] for row in validation["obligations"]],
                         ["sat", "unsat", "unsat", "unsat", "unsat"])
        self.assertEqual(validation["model_counts"]["maximum_observed_stack_bytes"], 0)
        self.assertEqual(validation["model_counts"]["decoded_instructions"], 3)
        self.assertEqual(validation["image_binding"]["relocations"], [])
        self.assertEqual(validation["image_binding"]["dynamic_imports"], [])
        self.assertTrue(validation["claims"]["no_explicit_stack_or_caller_memory_access"])
        self.assertFalse(validation["checker"]["producer_reemission_used"])
        self.assertFalse(validation["claims"]["machine_checked_isa_refinement_proved"])
        files = sorted(queries.glob("*.smt2"))
        self.assertEqual(len(files), 5)
        for path, row in zip(files, validation["obligations"]):
            self.assertEqual(path.name, row["query_file"])
            self.assertEqual(sha256(path.read_bytes()).hexdigest(), row["query_sha256"])

    @contextmanager
    def loaded(self, path, image, validation):
        data = path.read_bytes()
        original, _, fd = _pin_native_artifact(path)
        self.assertEqual(original, data)
        library = function = None
        try:
            library = ctypes.CDLL("/proc/self/fd/" + str(fd), mode=os.RTLD_LOCAL | os.RTLD_NOW)
            function = getattr(library, image.export)
            function.argtypes, function.restype = [ctypes.c_uint64], ctypes.c_uint64
            before = bind_loaded_safe_core_artifact(image.object_bytes, data, image.export, fd,
                                                   function, artifact_layout=LEAF_LAYOUT)
            self.assertEqual(before["image_binding"], validation["image_binding"])
            self.assertTrue(before["exact_sealed_file_bytes_observed"])
            self.assertTrue(before["exact_live_executable_bytes_observed"])
            yield function
            after = bind_loaded_safe_core_artifact(image.object_bytes, data, image.export, fd,
                                                  function, artifact_layout=LEAF_LAYOUT)
            self.assertEqual(after["image_binding"], before["image_binding"])
            self.assertEqual(after["loaded_executable_sha256"], before["loaded_executable_sha256"])
            self.assertEqual(after["loaded_mapping"], before["loaded_mapping"])
            path.with_suffix(".loaded.json").write_text(json.dumps(
                {"before": before, "after": after, "full_u64_arg_and_result_cases": 1024}, indent=2) + "\n")
        finally:
            function = None
            if library is not None:
                if image.export in vars(library):
                    delattr(library, image.export)
                _ctypes.dlclose(library._handle)
            os.close(fd)

    def test_primary_affine_proof_and_sealed_full_register_execution(self):
        self.checked(self.build["validation"], self.queries)
        self.assertEqual(self.build["schema"], "hepta.hia.scalar-leaf-build.v3")
        self.assertEqual(self.build["machine_text_bytes"], 9)
        self.assertFalse(self.build["claims"]["implicit_profitability_optimizer_used"])
        self.assertFalse(self.build["claims"]["explicit_complete_register_plan"])
        self.assertTrue(self.build["claims"]["explicit_complete_entry_instruction_and_return_plan"])
        self.assertFalse(self.build["claims"]["self_hosted"])
        self.assertEqual(len(self.commands), 2)
        with self.loaded(self.path, self.image, self.build["validation"]) as function:
            for high in (0, 0xffffffffffffff00, 0x8000000000000000, 0x123456789abcde00):
                for low in range(256):
                    self.assertEqual(function(high | low), (3 * low + 1) & 255)

    def test_all_scales_and_signed_displacements_have_fresh_proofs_and_loaded_controls(self):
        for scale in (1, 2, 4, 8):
            for displacement in (-128, -1, 0, 127):
                with self.subTest(scale=scale, displacement=displacement):
                    core = core_for(scale, displacement)
                    plan = scaled_plan(core, scale, displacement)
                    image = emit_scalar_leaf(core, machine_plan=plan)
                    stem = "scale%d-disp%d" % (scale, displacement)
                    path, queries = self.root / (stem + ".so"), self.root / (stem + "-queries")
                    build = build_verified_scalar_leaf(core, path, machine_plan=plan, query_directory=queries)
                    (self.root / (stem + ".build.json")).write_text(json.dumps(build, indent=2) + "\n")
                    (self.root / (stem + ".o")).write_bytes(image.object_bytes)
                    self.checked(build["validation"], queries)
                    with self.loaded(path, image, build["validation"]) as function:
                        for high in (0, 0xffffffffffffff00, 0x8000000000000000, 0x123456789abcde00):
                            for low in range(256):
                                self.assertEqual(function(high | low), ((1 + scale) * low + displacement) & 255)

    def supplied(self, text, name):
        obj = write_elf_object(text, [{"name": "calculate", "offset": 0,
                                     "size": len(text), "global": True}], [])
        object_path, final_path = self.root / (name + ".o"), self.root / (name + ".so")
        object_path.write_bytes(obj)
        result = run_bounded([shutil.which("ld"), "-m", "elf_x86_64", "-shared", "-z", "defs",
            "-z", "noexecstack", "-z", "relro", "-z", "now", "--build-id=none", "--hash-style=both",
            str(object_path), "-o", str(final_path)], timeout=15, stdout_limit=65536, stderr_limit=65536)
        self.assertEqual(result.returncode, 0, result.stderr)
        return obj, final_path.read_bytes()

    def test_supplied_final_bytes_validate_even_when_producer_would_raise(self):
        # Literal final-machine choices are not obtained from the machine plan.
        obj, data = self.supplied(bytes.fromhex("48 8d 44 7f 01 0f b6 c0 c3"), "independent")
        queries = self.root / "independent-queries"
        with patch("hepta.hia_scalar_leaf.emit_scalar_leaf", side_effect=AssertionError("producer called")), \
             patch("hepta.hia_scalar_leaf._emit_scaled_address_leaf", side_effect=AssertionError("lowering called")):
            validation = validate_safe_core_artifact(self.core, obj, data,
                artifact_layout=LEAF_LAYOUT, scalar_instruction_profile=LEAF_SCALED_POLICY,
                query_directory=queries)
        self.checked(validation, queries)
        (self.root / "independent.validation.json").write_text(json.dumps(validation, indent=2) + "\n")

    def test_valid_scale_or_displacement_byte_mutations_are_refuted_by_core_semantics(self):
        for name, text in (
            ("wrong-valid-scale", bytes.fromhex("48 8d 44 bf 01 0f b6 c0 c3")),
            ("wrong-valid-displacement", bytes.fromhex("48 8d 44 7f ff 0f b6 c0 c3")),
        ):
            obj, data = self.supplied(text, name)
            with self.subTest(name=name), self.assertRaises(SafeCoreRejected) as caught:
                validate_safe_core_artifact(self.core, obj, data,
                    artifact_layout=LEAF_LAYOUT, scalar_instruction_profile=LEAF_SCALED_POLICY,
                    query_directory=self.root / (name + "-queries"))
            self.assertEqual(caught.exception.validation["status"], "refuted")
            self.assertEqual(caught.exception.counterexample["obligation"],
                             "core_to_final_image_return_abort_and_caller_bytes")
            (self.root / (name + ".counterexample.json")).write_text(json.dumps(
                {"validation": caught.exception.validation, "counterexample": caught.exception.counterexample},
                indent=2) + "\n")

    def test_mismatched_explicit_plan_is_not_published_without_equivalence(self):
        core = core_for(4, 1)
        # Emission alone is not a claim that the proposed 3*x+1 matches Core 5*x+1.
        plan = scaled_plan(core, 2, 1)
        image = emit_scalar_leaf(core, machine_plan=plan)
        self.assertEqual(image.text_bytes, self.image.text_bytes)
        path = self.root / "unproved-plan.so"
        with self.assertRaises(SafeCoreRejected) as caught:
            build_verified_scalar_leaf(core, path, machine_plan=plan,
                                       query_directory=self.root / "unproved-plan-queries")
        self.assertFalse(path.exists())
        self.assertEqual(caught.exception.validation["status"], "refuted")
        (self.root / "unproved-plan.counterexample.json").write_text(json.dumps(
            {"validation": caught.exception.validation, "counterexample": caught.exception.counterexample},
            indent=2) + "\n")

    def test_same_machine_plan_does_not_require_a_producer_core_pattern_match(self):
        core = core_for()
        core["functions"][0]["blocks"][0]["ops"] = [
            {"op": "const", "args": [], "out": [{"name": "one", "type": "u8"}], "attrs": {"value": 1}},
            {"op": "int.add.wrap", "args": ["x", "x"], "out": [{"name": "twice", "type": "u8"}], "attrs": {}},
            {"op": "int.add.wrap", "args": ["twice", "x"], "out": [{"name": "triple", "type": "u8"}], "attrs": {}},
            {"op": "int.add.wrap", "args": ["triple", "one"], "out": [{"name": "answer", "type": "u8"}], "attrs": {}},
        ]
        plan = scaled_plan(core)
        image = emit_scalar_leaf(core, machine_plan=plan)
        self.assertEqual(image.text_bytes, self.image.text_bytes)
        queries = self.root / "addition-only-queries"
        build = build_verified_scalar_leaf(core, self.root / "addition-only.so", machine_plan=plan,
                                           query_directory=queries)
        self.checked(build["validation"], queries)
        (self.root / "addition-only.build.json").write_text(json.dumps(build, indent=2) + "\n")

    def test_new_machine_bytes_are_rejected_without_the_exact_leaf_policy(self):
        obj, data = self.image.object_bytes, self.path.read_bytes()
        variants = ({}, {"artifact_layout": LEAF_LAYOUT},
                    {"artifact_layout": LEAF_LAYOUT, "scalar_instruction_profile": LEAF_IMMEDIATE_POLICY},
                    {"artifact_layout": SELFHOST_SCALAR_LAYOUT, "scalar_instruction_profile": LEAF_SCALED_POLICY},
                    {"artifact_layout": LEAF_LAYOUT, "scalar_instruction_profile": True},
                    {"artifact_layout": LEAF_LAYOUT, "scalar_instruction_profile": "unreviewed"})
        for i, options in enumerate(variants):
            with self.subTest(options=options), self.assertRaises(ValueError):
                validate_safe_core_artifact(self.core, obj, data, **options)


if __name__ == "__main__":
    unittest.main()
