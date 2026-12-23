"""Source/binding controls; real frontend calls belong to the native qualifier."""
from __future__ import annotations
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from experiments.hia_word64_consumers import generate_word64_frontend as generator
from experiments.hia_word64_consumers import word64_frontend_cases as cases
from experiments.hia_word64_consumers import word64_frontend_admission as frontend
from experiments.hia_word64_consumers import word64_admission as word64
from experiments.hia_compiler_modules_v5_workspace import owner_selection, compile_workspace

ROOT = Path(__file__).resolve().parents[2]


class FrontendSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="hia-word64-frontend-author-")
        cls.previous = {k: os.environ.get(k) for k in ("HIA_COMPILER_MODULE_V4_OUTPUT", "HIA_COMPILER_MODULE_V5_OUTPUT")}
        for key in cls.previous:
            os.environ[key] = cls.temp.name
        cls.raw, cls.core, cls.metadata = generator.document()

    @classmethod
    def tearDownClass(cls):
        for key, value in cls.previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        cls.temp.cleanup()

    def test_exact_current_source_and_only_original_metadata_function_changes(self):
        from hepta.hia_agent_assembly import assemble_program
        old_raw = (ROOT / "experiments/hia_compiler_owners_modular/frontend_bool_ops.hepta").read_bytes()
        old = assemble_program(old_raw).as_dict()
        before = {f["name"]: f for f in old["functions"]}
        after = {f["name"]: f for f in self.core["functions"]}
        self.assertEqual(set(before), set(after))
        self.assertEqual({name for name in before if before[name] != after[name]},
            set(self.metadata["changed_functions"].values()))
        self.assertEqual(self.raw, (generator.HERE / generator.SOURCE_NAME).read_bytes())
        self.assertEqual(self.metadata, json.loads((generator.HERE / generator.METADATA_NAME).read_bytes()))
        self.assertEqual(sha256(old_raw).hexdigest(), self.metadata["original_bool_source_sha256"])
        self.assertFalse(self.metadata["original_effect_decoder_changed"])
        self.assertFalse(self.metadata["original_signature_parameter_and_return_admission_changed"])
        self.assertEqual(self.metadata["accepted_import_effect_masks"], list(generator.EFFECT_MASKS))
        for key, limit in self.metadata["limits"].items():
            self.assertLessEqual(self.metadata["counts"][key], limit)

    def test_original_8157_byte_third_module_is_reproduced_from_full_fixture(self):
        raw = cases.actual_module()
        self.assertEqual((len(raw), sha256(raw).hexdigest()), (8157, cases.REAL_SHA256))
        imports = json.loads(raw)["imports"]
        self.assertEqual([v["effects"] for v in imports], [["read", "trap"], ["write", "trap"]])
        self.assertEqual([v["params"] for v in imports], [["readbuf", "usize"], ["mutbuf", "u64"]])

    def test_complete_representation_matrix_and_independent_packet_masks(self):
        from experiments.hia_word64_consumers.word64_pipeline import expected_packet
        import struct
        rows = cases.cases()
        self.assertEqual(len(rows), 23)
        self.assertEqual(sum(row["accepted"] for row in rows), 9)
        magic = int.from_bytes(b"HIACMPC5", "little")
        for row in rows[:9]:
            document = json.loads(row["wire"])
            packet = expected_packet(row["wire"], magic)
            at = 64 + len(document["core"]["module"].encode())
            for item in document["imports"]:
                self.assertEqual(struct.unpack_from("<Q", packet, at + 168)[0],
                    sum(dict(cases.EFFECTS)[effect] for effect in item["effects"]))
                at += 176 + sum(len(item[key].encode()) for key in ("alias", "module", "symbol"))


class FrontendBindingTests(unittest.TestCase):
    def request(self, extended):
        value = {"schema": word64.request_schema("1" * 64 if extended else None),
            "source_root": str(ROOT), "driver_root": str(word64.HERE),
            "current_driver_root": str(word64.current().HERE), "entry": "f0",
            "namespace": "complete_source", "parts": 4, "budgets": dict(word64.current().BUDGETS)}
        value.update({key: "1" * 64 for key in word64.binding_fields(value)})
        return value

    def test_explicit_profile_and_every_new_digest_are_required(self):
        value = self.request(True)
        word64.validate_request(value, ROOT)
        for key in frontend.BINDINGS:
            for replacement in (None, True, 1, "A" * 64, "f" * 63):
                bad = {**value, key: replacement}
                with self.subTest(key=key, value=replacement), self.assertRaises(ValueError):
                    word64.validate_request(bad, ROOT)
            bad = dict(value)
            del bad[key]
            with self.assertRaises(ValueError):
                word64.validate_request(bad, ROOT)
        for schema in (word64.REQUEST_SCHEMA, "unknown", frontend.SELECTION_SCHEMA):
            with self.subTest(schema=schema), self.assertRaises(ValueError):
                word64.validate_request({**value, "schema": schema}, ROOT)

    def test_legacy_request_cannot_select_frontend_without_new_profile(self):
        value = self.request(False)
        word64.validate_request(value, ROOT)
        for key in frontend.BINDINGS:
            with self.assertRaises(ValueError):
                word64.validate_request({**value, key: "1" * 64}, ROOT)
        with self.assertRaises(ValueError):
            word64.validate_request({**value, "schema": frontend.REQUEST_SCHEMA}, ROOT)

    def test_new_child_cannot_relabel_legacy_or_omit_native_calls(self):
        request = self.request(True)
        raw = compile_workspace.canonical(request)
        child = {"schema": word64.child_schema(request), "status": word64.STATUS,
            "error": None, "request_sha256": word64.current().digest(raw),
            **{key: request[key] for key in word64.binding_fields(request)},
            "retained_inputs_unchanged": True, "target_image_loaded": False, "target_image_executed": False,
            "completed_native_calls": 10, "observations": [{}] * 10}
        word64.validate_child(child, request, raw)
        for key, replacement in (("schema", word64.CHILD_SCHEMA), ("frontend_report_sha256", "2" * 64),
                ("frontend_source_metadata_sha256", "2" * 64), ("completed_native_calls", True),
                ("completed_native_calls", 9), ("target_image_executed", True)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                word64.validate_child({**child, key: replacement}, request, raw)

    def test_arbitrary_origin_cannot_authorize_selection(self):
        with self.assertRaises(ValueError):
            frontend.prepare(object(), Path("/unused"), "1" * 64, b"{}")
        with self.assertRaises(ValueError):
            frontend.selection_bytes(b"{}", {}, "1" * 64, "2" * 64, "3" * 64, compile_workspace)

    def test_actual_metadata_source_custody_refuses_wrong_effect_domain(self):
        source, facts = frontend.current_source(owner_selection)
        source.recheck()
        facts.recheck()
        original = json.loads(facts.raw)
        for replacement in ([14], [0, 2, 4, 6, 8, 10, 12, 14, 16], [False, 2, 4, 6, 8, 10, 12, 14]):
            value = deepcopy(original)
            value["accepted_import_effect_masks"] = replacement
            class Capture:
                raw = json.dumps(value).encode()
                def recheck(self):
                    pass
            actual_capture = owner_selection.capture_file
            def captured(path, limit):
                return Capture() if str(path).endswith(frontend.METADATA_NAME) else actual_capture(path, limit)
            with self.subTest(value=replacement), patch.object(owner_selection, "capture_file", side_effect=captured):
                with self.assertRaises(ValueError):
                    frontend.current_source(owner_selection)


if __name__ == "__main__":
    unittest.main()
