"""Exercise the complete explicit HIA frontend in the reference VM."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from experiments.hia_compiler_modules_v5_workspace import compile_workspace as observer
from experiments.hia_compiler_modules_v5_workspace import owner_selection as selection
from experiments.hia_compiler_owners_modular import boolean_selection as owners
from experiments.hia_compiler_owners_modular import generate_word64_frontend as generator
from experiments.hia_compiler_owners_modular.bool_pipeline import expected_packet
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_json_decode_native import arena_sizes
from hepta.hia_json_preflight_native import MAX_NODES, MAX_DEPTH
from hepta.hia_program import verify_program
from hepta.hia_program_runtime import _Machine, _Owner, _View


def declaration(params, effects, result="u64"):
    return {"alias": "helper", "module": "provider", "symbol": "helper",
            "params": params, "returns": [result], "effects": effects}


def module(version, signature):
    # The frontend frames typed declarations. Linking and whole-program
    # admission have separate checks. A simple local function isolates framing.
    fn = {"name": "identity", "params": [{"name": "v", "type": "u64"}],
          "returns": ["u64"], "effects": ["read", "write", "trap"], "entry": "entry",
          "blocks": [{"id": "entry", "params": [{"name": "v", "type": "u64"}], "ops": [],
                      "term": {"op": "ret", "values": ["v"]}}]}
    data = {"schema": "hepta.hia.comp-json.v5",
            "core": {"schema": "hepta.hia.program.v" + str(version), "module": "client", "functions": [fn]},
            "imports": [signature], "exports": [{"local": "identity", "symbol": "identity"}]}
    return json.dumps(data, separators=(",", ":"), sort_keys=True).encode()


class FrontendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (HERE / (generator.STEM + ".hepta")).read_bytes()
        cls.checked = verify_program(assemble_program(cls.source).as_dict())

    def frame(self, raw):
        size, key_bytes = arena_sizes(len(raw), MAX_NODES, MAX_DEPTH)
        s = _Owner(0, bytearray(raw))
        o = _Owner(1, bytearray(max(1 << 20, key_bytes)))
        w = _Owner(2, bytearray(size))
        struct.pack_into("<3Q", w.data, 40, 0, MAX_NODES, MAX_DEPTH)
        machine = _Machine(self.checked, 10000000, 16 << 20, None, 128)
        result, = machine.invoke(machine.functions["f0"], [_View(s, False), _View(o, True), _View(w, True)])
        self.assertEqual(bytes(s.data), raw)
        if result == 0xfffffffb:
            return None
        self.assertTrue(64 <= result <= 1 << 20)
        return bytes(o.data[:result])

    def test_exact_v9_imports_and_unchanged_v8_bool(self):
        for params, effects in ((["readbuf", "usize"], ["read", "trap"]),
                               (["mutbuf", "u64"], ["write", "trap"])):
            sig = declaration(params, effects)
            raw = module(9, sig)
            self.assertEqual(self.frame(raw), expected_packet(raw, 3837999600220850504))
            self.assertIsNone(self.frame(module(8, sig)))
        for version in (8, 9):
            raw = module(version, declaration(["bool"], ["read", "write", "trap"], "bool"))
            self.assertEqual(self.frame(raw), expected_packet(raw, 3837999600220850504))

    def test_refuse_narrow_effect_and_argument_substitutions(self):
        for sig in (
            declaration(["readbuf", "usize"], ["write", "trap"]),
            declaration(["mutbuf", "u64"], ["read", "trap"]),
            declaration(["readbuf", "u64"], ["read", "trap"]),
            declaration(["mutbuf", "usize"], ["write", "trap"]),
            declaration(["mutbuf", "u64"], ["write"]),
            declaration(["readbuf", "usize"], ["read", "read", "trap"]),
            declaration(["readbuf", "usize"], ["read", "trap"], "u32"),
            declaration(["readbuf", "usize"], ["read", "trap"], "bool"),
            declaration(["readbuf"], ["read", "trap"]),
            declaration(["readbuf", "usize", "u8"], ["read", "trap"]),
            declaration(["readbuf", "readbuf"], ["read", "write", "trap"]),
        ):
            with self.subTest(sig=sig):
                self.assertIsNone(self.frame(module(9, sig)))

    def test_generated_frontend_reproduces_and_preserves_original(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {
                "HIA_COMPILER_MODULE_V4_OUTPUT": folder, "HIA_COMPILER_MODULE_V5_OUTPUT": folder}):
            raw, core, meta = generator.document()
        self.assertEqual(raw, self.source)
        self.assertEqual(core, self.checked.as_dict())
        self.assertEqual(meta, json.loads((HERE / (generator.STEM + ".json")).read_bytes()))
        old = (HERE / "frontend_bool_ops.hepta").read_bytes()
        self.assertEqual(sha256(old).hexdigest(), generator.ORIGINAL)
        older = assemble_program(old).as_dict()
        self.assertEqual([f["name"] for f, g in zip(older["functions"], core["functions"], strict=True)
                          if f != g], ["f1"])

    def test_child_selection_rejects_changed_metadata(self):
        selected, _ = owners.current_sources(observer, selection, regenerate=False)
        self.assertEqual(selected["frontend"][0].raw, self.source)
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            for role, (stem, _profile) in owners.REPLACEMENTS.items():
                source, facts, _ = selected[role]
                (folder / (stem + ".hepta")).write_bytes(source.raw)
                (folder / (stem + ".json")).write_bytes(facts.raw)
            changed = deepcopy(selected["frontend"][2])
            changed["v9_additional_imports"][0]["effects"] = ["write", "trap"]
            (folder / (generator.STEM + ".json")).write_text(json.dumps(changed))
            with patch.object(owners, "HERE", folder), self.assertRaises(ValueError):
                owners.current_sources(observer, selection, regenerate=False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
