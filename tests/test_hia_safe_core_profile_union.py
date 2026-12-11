"""Keep independently selected proof and decoder profiles disjoint after merging."""
from types import SimpleNamespace
import unittest
from unittest.mock import DEFAULT, patch

from hepta import hia_safe_core as checker
from hepta import hia_safe_core_loaded as loaded
from hepta.hia_safe_core_leaf_elf import LEAF_LAYOUT
from hepta.hia_safe_core_selfhost_elf import ELF_PROFILE
from hepta.hia_safe_core_selfhost_leaf_elf import SELFHOST_SCALAR_LAYOUT
from hepta.hia_safe_core_x64 import (
    DEFAULT_DECODER_PROFILE, SELFHOST_SCALAR_DECODER_PROFILE,
    Executor, SafeCoreMachineRejected, decode,
)


class SafeCoreProfileUnionTests(unittest.TestCase):
    def test_default_narrow_and_broad_decoder_sets_remain_distinct(self):
        forms = [(bytes.fromhex("488b0424"), "load", (0, 4, 0)),
                 (bytes.fromhex("4825ff000000"), "immediate_alu", ("and", 0, 255))]
        for raw, op, args in forms:
            with self.subTest(raw=raw.hex()):
                with self.assertRaises(SafeCoreMachineRejected):
                    decode(raw)
                for fields in ({"selfhost_scalar_forms": True},
                               {"profile": SELFHOST_SCALAR_DECODER_PROFILE}):
                    instruction = decode(raw, **fields)[0]
                    self.assertEqual((instruction.op, instruction.args), (op, args))
        raw = bytes.fromhex("89c0")
        self.assertEqual(decode(raw, profile=SELFHOST_SCALAR_DECODER_PROFILE)[0].op,
                         "zero_extend_eax")
        for fields in ({}, {"selfhost_scalar_forms": True}):
            with self.subTest(fields=fields), self.assertRaises(SafeCoreMachineRejected):
                decode(raw, **fields)

    def test_narrow_boolean_cannot_reselect_the_broad_executor(self):
        for value in (None, 0, 1, "true", [], {}):
            with self.subTest(value=value), self.assertRaises(SafeCoreMachineRejected):
                decode(b"\xc3", selfhost_scalar_forms=value)
        with self.assertRaises(SafeCoreMachineRejected):
            decode(b"\xc3", profile=SELFHOST_SCALAR_DECODER_PROFILE,
                   selfhost_scalar_forms=True)
        theory = SimpleNamespace(z=None, ctx=None)
        binding = {"text": b"\xc3", "decoder_profile": SELFHOST_SCALAR_DECODER_PROFILE}
        with self.assertRaises(SafeCoreMachineRejected):
            Executor(theory, binding, (), None, selfhost_scalar_forms=True)
        self.assertEqual(decode(b"\xc3", profile=DEFAULT_DECODER_PROFILE,
                                selfhost_scalar_forms=False)[0].op, "ret")

    def test_artifact_and_instruction_profiles_refuse_cross_selection_before_core(self):
        self.assertNotEqual(checker.SELFHOST_SCALAR_ARTIFACT_PROFILE,
                            checker.SELFHOST_LEAF_ARTIFACT_PROFILE)
        with patch.object(checker, "verify_program",
                          side_effect=AssertionError("invalid combination reached Core admission")):
            for fields in (
                {"artifact_layout": SELFHOST_SCALAR_LAYOUT,
                 "scalar_instruction_profile": checker.LEAF_IMMEDIATE_POLICY},
                {"scalar_instruction_profile": checker.LEAF_IMMEDIATE_POLICY},
                {"artifact_layout": LEAF_LAYOUT, "scalar_instruction_profile": True},
                {"artifact_layout": ELF_PROFILE},
            ):
                with self.subTest(fields=fields), self.assertRaises(checker.SafeCoreRejected):
                    checker.validate_safe_core_artifact({}, b"object", b"final", **fields)
            for layout in (LEAF_LAYOUT, SELFHOST_SCALAR_LAYOUT):
                with self.subTest(layout=layout), self.assertRaises(checker.SafeCoreRejected):
                    checker._validate_artifact({}, b"object", b"final",
                        foreign_buffer_exports=(), timeout_ms=100, query_directory=None,
                        profile_version=2, selfhost_scalar=True, overall_started=None,
                        artifact_layout=layout, scalar_instruction_profile=None)
            with self.assertRaises(TypeError):
                checker.validate_selfhost_scalar_artifact({}, b"object", b"final",
                                                          artifact_layout=SELFHOST_SCALAR_LAYOUT)

    def test_loaded_profiles_select_only_their_fixed_binders_before_descriptor_use(self):
        class Selected(Exception):
            pass
        names = ("bind_final_artifact", "bind_scalar_leaf_artifact",
                 "bind_selfhost_scalar_artifact", "bind_selfhost_leaf_artifact")
        cases = [(loaded.bind_loaded_safe_core_artifact, {}, names[0]),
                 (loaded.bind_loaded_safe_core_artifact, {"artifact_layout": LEAF_LAYOUT}, names[1]),
                 (loaded.bind_loaded_selfhost_scalar_artifact, {}, names[2]),
                 (loaded.bind_loaded_safe_core_artifact,
                  {"artifact_layout": SELFHOST_SCALAR_LAYOUT}, names[3])]
        for function, fields, selected in cases:
            with self.subTest(selected=selected), patch.object(loaded.sys, "platform", "linux"):
                with patch.multiple(loaded, **{name: DEFAULT for name in names}) as mocks:
                    for mock in mocks.values():
                        mock.side_effect = Selected
                    with self.assertRaises(Selected):
                        function(b"object", b"final", "entry", 0, 1, **fields)
                    for name, mock in mocks.items():
                        if name == selected:
                            mock.assert_called_once_with(b"object", b"final", "entry")
                        else:
                            mock.assert_not_called()
        with patch.object(loaded.sys, "platform", "linux"):
            with self.assertRaises(loaded.SafeCoreLoadedRejected):
                loaded._bind_loaded_artifact(b"object", b"final", "entry", 0, 1,
                    artifact_layout=SELFHOST_SCALAR_LAYOUT, selfhost_scalar=True)


if __name__ == "__main__":
    unittest.main()
