"""Current manifest controls; shape negatives never grant native execution."""
from __future__ import annotations

import ast
import copy
from hashlib import sha256
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest import mock

from tools.generate_hia_current_worker_capsule_recipes import Capture, json_bytes
from tools import hia_current_worker_manifest as author
from tools import hia_current_worker_continuation_frontend as frontend

CONTEXT = None


def configure(path):
    global CONTEXT
    CONTEXT = Path(path)


class CurrentNativeManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if CONTEXT is None:
            raise ValueError("explicit actual current Core context required")
        cls.capture = Capture()
        cls.context = json_bytes(cls.capture.read(CONTEXT))
        cls.source, cls.table, cls.spec, cls.stats, cls.generated = author.render(cls.capture, cls.context)
        cls.model = cls.spec["sources"]
        cls.records = {(r["mode"], r["role"]): r for r in cls.spec["records"]}

    @classmethod
    def tearDownClass(cls):
        cls.capture.close()

    def _model(self):
        return copy.deepcopy(self.model)

    def _context(self):
        return copy.deepcopy(self.context)

    def _reject_model(self, value):
        with self.assertRaises(ValueError):
            author.encode_table(value)

    def _request(self, **kwargs):
        return author.request_frame(self.spec, self.table,
            kwargs.get("mode", 1), kwargs.get("role", 1),
            kwargs.get("pieces", [b"source", b"image", b"compiler"]))

    def _authority_context(self, changes):
        temporary = tempfile.TemporaryDirectory(prefix="manifest-source-")
        self.addCleanup(temporary.cleanup)
        target = Path(temporary.name) / "source-inputs.json"
        value = json_bytes(Path(self.context["native_sources"]["path"]).read_bytes())
        changes(value)
        raw = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
        target.write_bytes(raw)
        context = self._context()
        context["native_sources"] = {"path": str(target), "bytes": len(raw), "sha256": sha256(raw).hexdigest()}
        return context

    def test_current_helper_declaration_is_complete(self):
        core = Path(self.context["core"]["root"])
        tree = ast.parse((core / "hepta/hia_native_helpers.py").read_bytes())
        declared = author._literal(tree, "HELPERS")
        self.assertEqual([h["selector"] for h in self.model["helpers"]], list(declared))
        self.assertEqual(len(declared), 28)
        self.assertEqual([h["role"] for h in self.model["helpers"]], list(range(1, 29)))

    def test_actual_current_abi_files_and_unit_order(self):
        core = Path(self.context["core"]["root"])
        self.assertEqual(tuple(f["name"] for f in self.model["families"]), author.FAMILY_NAMES)
        self.assertEqual([len(f["units"]) - 1 for f in self.model["families"]], [7, 32, 8, 8, 12])
        for family in self.model["families"]:
            raw = (core / family["abi_source"]).read_bytes()
            self.assertEqual(family["abi_sha256"], sha256(raw).hexdigest())
            self.assertEqual([u["name"] for u in family["units"]][1:], json_bytes(raw)["units"])
            self.assertTrue(family["schema"].endswith(".v1"))

    def test_all_actual_table_records_retained(self):
        self.assertEqual(len(self.records), 121)
        self.assertEqual(struct.unpack_from("<8s3Q", self.table),
            (author.TABLE_MAGIC, 1, 121, len(self.table)))
        self.assertEqual(self.stats["recipes"], 121)
        self.assertEqual(self.stats["current_unit_count"], 72)
        self.assertEqual([key for key in self.records if key[0] == 10],
            [(10, n) for n in range(1, 6)])

    def test_current_selector_is_not_inferred_from_source_filename(self):
        helper = next(h for h in self.model["helpers"] if h["name"] == "slot-result")
        self.assertEqual(helper["selector"], "HEPTA_HIA_SLOT_RESULT_MANIFEST")
        self.assertEqual(helper["source"], "examples/hia_bootstrap/slot_status_result.hepta")
        self.assertIn(helper["selector"].encode(), self.table)

    def test_generated_frontend_uses_actual_packer(self):
        raw = self.generated[frontend.SOURCE_PATH]
        self.assertTrue(raw.startswith(b"hia-asm.v1 "))
        record = self.model["generated_continuation"]
        current = Path(self.context["core"]["root"]) / frontend.PACKER
        self.assertEqual(record["packer_sha256"], sha256(current.read_bytes()).hexdigest())
        self.assertEqual(record["source_sha256"], sha256(raw).hexdigest())
        self.assertEqual(self.model["native_source_authority"]["source_pins"][frontend.SOURCE_PATH],
            {"bytes": len(raw), "sha256": sha256(raw).hexdigest()})

    def test_frontend_is_reproducible_from_selected_source(self):
        root, rows, _ = author.core_inputs(self.capture, self.context)
        raw, record = frontend.render(self.capture, root, rows)
        self.assertEqual(raw, self.generated[frontend.SOURCE_PATH])
        self.assertEqual(record, self.model["generated_continuation"])

    def test_generated_model_never_grants_worker_qualification(self):
        for field in ("complete_worker_authority", "worker_release_qualified",
                      "installed_execution_qualified", "request_recovery_qualified"):
            self.assertIs(self.model[field], False)
        for field in ("native_execution", "worker_release_qualified",
                      "installed_execution_qualified", "request_recovery_qualified"):
            self.assertIs(self.spec[field], False)

    def test_request_uses_new_explicit_protocol_and_full_table(self):
        raw = self._request()
        self.assertEqual(struct.unpack_from("<8s3Q", raw), (b"HIAWMF04", 1, 1, 4))
        self.assertTrue(raw.endswith(self.table))
        self.assertNotEqual(raw[:8], b"HIAWMF03")
        self.assertEqual(len(raw), 32 + 4 * 8 + len(b"sourceimagecompiler") + len(self.table))

    def test_unknown_mode_is_rejected(self):
        with self.assertRaises(ValueError):
            self._request(mode=11)

    def test_unknown_role_is_rejected(self):
        with self.assertRaises(ValueError):
            self._request(role=29)

    def test_boolean_role_is_rejected(self):
        with self.assertRaises(ValueError):
            self._request(role=True)

    def test_missing_piece_is_rejected(self):
        with self.assertRaises(ValueError):
            self._request(pieces=[b"source", b"image"])

    def test_extra_piece_is_rejected(self):
        with self.assertRaises(ValueError):
            self._request(pieces=[b"source", b"image", b"compiler", b"extra"])

    def test_empty_piece_is_rejected(self):
        with self.assertRaises(ValueError):
            self._request(pieces=[b"", b"image", b"compiler"])

    def test_mutable_piece_is_rejected(self):
        with self.assertRaises(ValueError):
            self._request(pieces=[bytearray(b"source"), b"image", b"compiler"])

    def test_changed_pinned_table_is_rejected(self):
        table = self.table[:-1] + bytes([self.table[-1] ^ 1])
        with self.assertRaises(ValueError):
            author.request_frame(self.spec, table, 1, 1, [b"s", b"i", b"c"])

    def test_historical_request_protocol_is_rejected(self):
        spec = copy.deepcopy(self.spec)
        spec["request"] = "HIAWMF03"
        with self.assertRaises(ValueError):
            author.request_frame(spec, self.table, 1, 1, [b"s", b"i", b"c"])

    def test_historical_context_field_is_rejected(self):
        context = self._context()
        context["historical_recipe"] = self.context["native_sources"]
        with self.assertRaises(ValueError):
            author.core_inputs(Capture(), context)

    def test_wrong_current_commit_is_rejected(self):
        context = self._context()
        context["core"]["head"] = "0" * 40
        with self.assertRaises(ValueError):
            author.core_inputs(Capture(), context)

    def test_duplicate_selector_is_rejected(self):
        value = self._model()
        value["helpers"][1]["selector"] = value["helpers"][0]["selector"]
        self._reject_model(value)

    def test_duplicate_helper_name_is_rejected(self):
        value = self._model()
        value["helpers"][1]["name"] = value["helpers"][0]["name"]
        self._reject_model(value)

    def test_noncontiguous_helper_role_is_rejected(self):
        value = self._model()
        value["helpers"][2]["role"] = 80
        self._reject_model(value)

    def test_noncontiguous_unit_role_is_rejected(self):
        value = self._model()
        value["families"][1]["units"][0]["role"] = 1
        self._reject_model(value)

    def test_missing_family_is_rejected(self):
        value = self._model()
        value["families"].pop()
        self._reject_model(value)

    def test_extra_family_is_rejected(self):
        value = self._model()
        value["families"].append(copy.deepcopy(value["families"][0]))
        self._reject_model(value)

    def test_missing_required_source_is_rejected(self):
        value = self._model()
        name = value["helpers"][0]["source"]
        value["native_source_authority"]["paths"].remove(name)
        del value["native_source_authority"]["source_pins"][name]
        value["runtime_files"].remove(name)
        self._reject_model(value)

    def test_python_is_not_native_source_authority(self):
        with self.assertRaises(ValueError):
            author.checked_paths(["hepta/hia_agent_worker.py"])

    def test_source_inventory_is_exact_and_sorted(self):
        raw = author.source_inventory(self.model)
        paths = self.model["native_source_authority"]["paths"]
        self.assertEqual(struct.unpack_from("<8sQ", raw), (b"HIASPI01", len(paths)))
        cursor = 16
        actual = []
        for name in paths:
            size, = struct.unpack_from("<Q", raw, cursor)
            pin = raw[cursor + 8:cursor + 40].hex()
            actual_name = raw[cursor + 40:cursor + 40 + size].decode("ascii")
            actual.append(actual_name)
            self.assertEqual(name, actual_name)
            self.assertEqual(pin, self.model["native_source_authority"]["source_pins"][name]["sha256"])
            cursor += 40 + size
        self.assertEqual(cursor, len(raw))
        self.assertEqual(actual, sorted(set(actual)))

    def test_source_paths_cannot_traverse_or_alias(self):
        for name in ("../a.hepta", "a//b.hepta", "/a.hepta", "a/./b.hepta",
                     "a/.git/b.hepta", "a\\b.hepta", "a/é.hepta"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                author.checked_paths([name])

    def test_unsorted_source_authority_is_rejected(self):
        with self.assertRaises(ValueError):
            author.checked_paths(["z.hepta", "a.hepta"])

    def test_duplicate_source_authority_is_rejected(self):
        with self.assertRaises(ValueError):
            author.checked_paths(["a.hepta", "a.hepta"])

    def test_output_path_cannot_escape(self):
        value = self._model()
        value["helpers"][0]["name"] = "../escape"
        self._reject_model(value)

    def test_false_qualification_claim_is_rejected(self):
        for field in ("complete_worker_authority", "worker_release_qualified",
                      "installed_execution_qualified", "request_recovery_qualified"):
            value = self._model()
            value[field] = True
            with self.subTest(field=field), self.assertRaises(ValueError):
                author.encode_table(value)

    def test_existing_current_source_cannot_be_shadowed(self):
        native = json_bytes(Path(self.context["native_sources"]["path"]).read_bytes())
        name = next(iter(native["source_inputs"]))
        original = native["source_inputs"][name]
        temporary = tempfile.TemporaryDirectory(prefix="manifest-alias-")
        self.addCleanup(temporary.cleanup)
        alias = Path(temporary.name) / "same-bytes"
        alias.write_bytes(Path(original["path"]).read_bytes())
        context = self._authority_context(lambda value: value["source_inputs"][name].update(path=str(alias)))
        with self.assertRaisesRegex(ValueError, "may not be shadowed"):
            author.core_inputs(Capture(), context)

    def test_wrong_source_bytes_are_rejected(self):
        native = json_bytes(Path(self.context["native_sources"]["path"]).read_bytes())
        name = next(iter(native["source_inputs"]))
        context = self._authority_context(lambda value: value["source_inputs"][name].update(sha256="0" * 64))
        with self.assertRaises(ValueError):
            author.core_inputs(Capture(), context)

    def test_missing_current_material_fails_model(self):
        name = self.model["helpers"][0]["source"]
        context = self._authority_context(lambda value: value["source_inputs"].pop(name))
        capture = Capture()
        try:
            with self.assertRaisesRegex(ValueError, "omits required"):
                author.current_model(capture, context)
        finally:
            capture.close()

    def test_unknown_authority_schema_is_rejected(self):
        context = self._authority_context(lambda value: value.update(schema="historical-native-source-v1"))
        with self.assertRaises(ValueError):
            author.core_inputs(Capture(), context)

    def test_original_native_budgets_are_retained(self):
        self.assertIn("count < 2 or count > 64", author.POLICY_SOURCE)
        self.assertIn("count == 0 or count > 256", author.POLICY_SOURCE)
        self.assertIn("slots_n > 512 or ops_n == 0 or ops_n > 4096", author.POLICY_SOURCE)
        self.assertIn("length(s) > 67108864", author.POLICY_SOURCE)
        self.assertLess(len(self.table), 1 << 20)
        self.assertEqual(author.REQUEST_MAGIC, b"HIAWMF04")
        self.assertEqual(author.TABLE_MAGIC, b"HIAWMT04")

    def test_generated_source_has_real_control_flow(self):
        self.assertGreater(self.stats["functions"], 20)
        self.assertGreater(self.stats["instructions"], 1000)
        self.assertGreater(self.stats["source_bytes"], 50000)
        self.assertEqual(self.spec["source_sha256"], sha256(self.source.encode()).hexdigest())

    def test_capture_detects_same_length_replacement(self):
        temporary = tempfile.TemporaryDirectory(prefix="manifest-capture-")
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "input"
        path.write_bytes(b"before")
        capture = Capture()
        self.assertEqual(capture.read(path), b"before")
        path.write_bytes(b"after!")
        with self.assertRaises(ValueError):
            capture.close()

    def test_current_word_load_reads_all_aligned_and_unaligned_values(self):
        namespace = {"mutbuf": bytes, "u64": int, "byte": lambda data, at: data[at]}
        exec(compile(frontend.WORD_LOAD_SOURCE, "<current-word-load-reference>", "exec"), namespace)
        data = bytes(range(32))
        for at in range(25):
            self.assertEqual(namespace["word_load"](data, at), int.from_bytes(data[at:at + 8], "little"))

    def test_current_word_load_retains_each_byte_boundary(self):
        namespace = {"mutbuf": bytes, "u64": int, "byte": lambda data, at: data[at]}
        exec(compile(frontend.WORD_LOAD_SOURCE, "<current-word-load-reference>", "exec"), namespace)
        for data, at in ((b"", 0), (bytes(7), 0), (bytes(8), 1)):
            with self.subTest(length=len(data), at=at), self.assertRaises(IndexError):
                namespace["word_load"](data, at)

    def test_continuation_adapter_and_document_author_are_captured(self):
        root, rows, _ = author.core_inputs(self.capture, self.context)
        pins = self.model["generated_continuation"]["current_authoring_source_pins"]
        for name in (frontend.INPROCESS_ADAPTER, "tools/generate_hia_artifact_publication.py"):
            raw = (root / name).read_bytes()
            self.assertEqual(pins[name], {"bytes": rows[name]["bytes"], "sha256": rows[name]["sha256"]})
            self.assertEqual(pins[name]["sha256"], sha256(raw).hexdigest())
        self.assertIs(self.model["generated_continuation"]["current_packer_reconstructed"], True)

    def test_continuation_stale_packer_bytes_are_rejected(self):
        raw = (Path(self.context["core"]["root"]) / frontend.PACKER).read_bytes()
        changed = raw[:-1] + (b" " if raw[-1:] == b"\n" else b"\n")
        self.assertEqual(len(raw), len(changed))
        with self.assertRaisesRegex(ValueError, "captured packer differs from the selected current author"):
            frontend.policy_source(changed)

    def test_continuation_changed_adapter_row_is_rejected(self):
        root, rows, _ = author.core_inputs(self.capture, self.context)
        changed = copy.deepcopy(rows)
        changed[frontend.INPROCESS_ADAPTER]["sha256"] = "0" * 64
        capture = Capture()
        try:
            with self.assertRaisesRegex(ValueError, "current source declaration differs"):
                frontend.render(capture, root, changed)
        finally:
            capture.close()

    def test_continuation_one_packer_generation_is_compared_and_embedded(self):
        raw = (Path(self.context["core"]["root"]) / frontend.PACKER).read_bytes()
        with mock.patch.object(frontend, "packer_source", wraps=frontend.packer_source) as generate:
            source = frontend.policy_source(raw)
        generate.assert_called_once_with(in_process=True)
        self.assertIn("def original_pack(", source)
        self.assertIn("source_size != " + str(len(raw)), source)
