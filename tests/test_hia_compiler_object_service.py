"""Source/file/protocol controls only; these tests never invoke target code.

ELF and owner/result records below are explicit fixtures, not installation or
native receipts. Actual compiler-object service qualification is separate.
"""
from __future__ import annotations

from contextlib import ExitStack
from copy import deepcopy
import importlib.util
import json
import os
from pathlib import Path
import stat
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import hia_compiler_object_service as service
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_agent_contract import ROOT
from hepta.hia_machine_elf import _reference_write_elf_object
from hepta.hia_program import HIAProgramRejected, VerifiedProgram, verify_program
from hepta.hia_program_selfhost import _read, SelfhostBuildRejected
from hepta.hia_safe_core_elf import _ELF, SafeCoreELFRejected


spec = importlib.util.spec_from_file_location("compiler_object_child_test_subject", service.CHILD)
child = importlib.util.module_from_spec(spec)
spec.loader.exec_module(child)


def object_fixture():
    # Not executable and never mapped: real ELF writer/parser boundaries only.
    text = bytes.fromhex("554889e54881ec") + b"\xcc" * 185
    symbols = [{"name": name, "offset": 32 + index * 16, "size": 8, "global": True}
               for index, name in enumerate(service.EXPORTS)]
    return _reference_write_elf_object(text, symbols, [])


def request_fixture(mode="compiler-object-slots", role="compiler"):
    image = object_fixture() if mode == "compiler-object-slots" else b"\xcc" * 32
    source = b"explicit nonexecuted input fixture"
    capacity = service.CAPACITY if role == "compiler" else 1
    physical = lambda size: [1, 2, stat.S_IFREG | 0o600, os.getuid(), 1, size, 3, 4]
    request = {"schema": service.REQUEST_SCHEMA, "profile": service.PROFILE, "challenge": "a" * 32,
        "mode": mode, "role": role, "image_sha256": service.digest(image),
        "source_sha256": service.digest(source), "image_bytes": len(image), "source_bytes": len(source),
        "image_identity": physical(len(image)), "source_identity": physical(len(source) + 8),
        "source_frame_sha256": service.digest(struct.pack("<Q", len(source)) + source),
        "child_sha256": "b" * 64, "output_capacity": capacity, "workspace_bytes": capacity,
        "object_binding": service._bind_object(image) if mode == "compiler-object-slots" else None,
        "limits": deepcopy(child.LIMITS)}
    return request, image, source


def result_fixture(request, image, source):
    raw = service.wire(request) + b"\n"
    output, workspace = b"\xa5" * request["output_capacity"], bytes(request["workspace_bytes"])
    result = {"schema": service.CALL_SCHEMA, "status": "RETURNED", "request_sha256": service.digest(raw),
        "challenge": request["challenge"], "mode": request["mode"], "role": request["role"],
        "image_sha256": service.digest(image), "source_sha256": service.digest(source),
        "object_binding": deepcopy(request["object_binding"]), "source_unchanged": True,
        "input_slots_unchanged": True, "guards_unchanged": True, "mapped_text_unchanged": True,
        "physical_inputs_unchanged": True, "forbidden_compiler_modules_loaded": [],
        "limits": deepcopy(request["limits"]), "result_u32": 7,
        "output_sha256": service.digest(output), "workspace_sha256": service.digest(workspace),
        "native_entry_completed": True, "native_elapsed_ns": 0}
    return result, raw, output, workspace


class NoNativeTest(unittest.TestCase):
    def setUp(self):
        self.effects = ExitStack()
        self.addCleanup(self.effects.close)
        for target in ("tools.hia_selfhost_process_owner.run_owned", "subprocess.Popen",
                       "ctypes.CFUNCTYPE", "mmap.mmap"):
            self.effects.enter_context(patch(target, side_effect=AssertionError("native/process effect is forbidden")))


class CompleteCoreControls(NoNativeTest):
    @classmethod
    def setUpClass(cls):
        cls.source = (ROOT / service.SOURCE).read_bytes()
        cls.program = assemble_program(cls.source)

    def test_complete_original_core_retains_all_functions_and_implicit_exports(self):
        before = self.program.canonical_bytes
        bound = service._admit_core(self.program, self.source)
        self.assertEqual((bound["functions"], bound["blocks"], bound["operations"]), (126, 1520, 8057))
        self.assertEqual(bound["public_exports"], list(service.EXPORTS))
        self.assertEqual(self.program.canonical_bytes, before)
        self.assertNotIn("f0", self.program.scalar_entrypoints)

    def test_original_borrowed_f0_export_remains_rejected_by_real_core_verifier(self):
        document = self.program.as_dict()
        document["exports"] = ["f0"]
        with self.assertRaises(HIAProgramRejected) as caught:
            verify_program(document)
        self.assertEqual(caught.exception.code, "E_HIA_TYPE")
        self.assertIn("public exports cannot carry resource descriptors", str(caught.exception))

    def test_wrong_source_is_rejected_before_core_assembly(self):
        with patch("hepta.hia_agent_assembly.assemble_program", side_effect=AssertionError("source must fail first")):
            with self.assertRaisesRegex(service.CompilerObjectServiceRejected, "complete compiler source differs"):
                service._admit_core(self.program, self.source + b"\n")

    def test_nominal_verified_wrapper_cannot_authorize_altered_complete_core(self):
        original = self.program.as_dict()
        mutations = []
        value = deepcopy(original); value["functions"] = value["functions"][1:]; mutations.append(value)
        value = deepcopy(original); value["exports"] = list(service.EXPORTS); mutations.append(value)
        value = deepcopy(original); value["functions"][0]["params"][0]["type"] = "mutbuf"; mutations.append(value)
        for document in mutations:
            with self.subTest(change=service.digest(service.wire(document))):
                forged = VerifiedProgram(service.wire(document))
                with self.assertRaises(service.CompilerObjectServiceRejected):
                    service._admit_core(forged, self.source)

    def test_complete_consumer_source_and_independent_fixed_oracle_are_pinned(self):
        raw = (ROOT / service.CONSUMER).read_bytes()
        self.assertEqual(service.digest(raw), service.CONSUMER_SHA256)
        # A separately expressed per-bit u32 recurrence, not a call to the
        # compiler/VM/helper under test, fixes the finite mathematical oracle.
        expected = []
        for data in service._CASES:
            value = 5381
            for byte in data:
                value = (((value << 5) + value) ^ byte) % (2 ** 32)
            expected.append(value)
        self.assertEqual([service._reference(data) for data in service._CASES], expected)
        self.assertEqual(expected[0], 5381)


class ObjectBindingControls(NoNativeTest):
    def test_real_writer_and_parser_retain_original_nonexecuted_object_text(self):
        raw = object_fixture()
        before = bytes(raw)
        bound = service._bind_object(raw)
        self.assertEqual(raw, before)
        self.assertEqual(bound["object_sha256"], service.digest(raw))
        self.assertEqual(bound["text_sha256"], service.digest(_ELF(raw, 1).section(".text")["data"]))
        self.assertFalse(bound["object_bytes_rewritten"])
        self.assertFalse(bound["legacy_wrapper_present"])
        self.assertEqual(bound["private_entry_text_offset"], 0)

    def test_object_header_and_private_entry_changes_are_rejected(self):
        original = object_fixture()
        mutations = []
        for offset, fmt, value in ((16, "<H", 3), (18, "<H", 183), (32, "<Q", 64), (56, "<H", 1)):
            raw = bytearray(original); struct.pack_into(fmt, raw, offset, value); mutations.append(bytes(raw))
        raw = bytearray(original); raw[64:71] = bytes.fromhex("554889e54883ec"); mutations.append(bytes(raw))
        mutations.append(original + b"extra")
        for raw in mutations:
            with self.subTest(sha256=service.digest(raw)):
                with self.assertRaises((service.CompilerObjectServiceRejected, SafeCoreELFRejected)):
                    service._bind_object(raw)

    def test_symbol_import_visibility_entry_override_and_overlap_are_rejected(self):
        original = object_fixture()
        elf = _ELF(original, 1)
        offset = elf.section(".symtab")["offset"] + 2 * 24
        mutations = []
        for relative, fmt, value in ((4, "<B", 16), (5, "<B", 2), (6, "<H", 0),
                                     (8, "<Q", 0), (16, "<Q", 100)):
            raw = bytearray(original); struct.pack_into(fmt, raw, offset + relative, value); mutations.append(bytes(raw))
        raw = bytearray(original)
        name_start = elf.section(".strtab")["offset"]
        raw[name_start + 1:name_start + 5] = b"f0\0\0"
        mutations.append(bytes(raw))
        for raw in mutations:
            with self.subTest(sha256=service.digest(raw)):
                with self.assertRaises((service.CompilerObjectServiceRejected, SafeCoreELFRejected)):
                    service._bind_object(raw)

    def test_sections_cannot_add_relocations_or_alias_text(self):
        original = object_fixture()
        elf = _ELF(original, 1)
        table = struct.unpack_from("<Q", original, 40)[0]
        mutations = []
        for section, relative, value in ((".rela.text", 32, 24), (".text", 24, 65),
                                          (".strtab", 24, 64), (".text", 48, 32)):
            raw = bytearray(original)
            struct.pack_into("<Q", raw, table + 64 * elf.section(section)["index"] + relative, value)
            mutations.append(bytes(raw))
        for raw in mutations:
            with self.subTest(sha256=service.digest(raw)):
                with self.assertRaises((service.CompilerObjectServiceRejected, SafeCoreELFRejected)):
                    service._bind_object(raw)


class RequestAndResultControls(NoNativeTest):
    def test_call_authority_is_a_finite_sequence_not_an_arbitrary_image_executor(self):
        selected = object.__new__(service._CompilerService)
        selected._running, selected.used, selected._next_step = False, True, 0
        selected.object_bytes, selected.source = b"fixed original object", b"fixed compiler source"
        selected.consumer_source, selected._generated_consumer = b"fixed consumer source", None
        flat = b"fixed source-bound cold image fixture"
        selected.cold_image_sha256 = service.digest(flat)
        with self.assertRaisesRegex(service.CompilerObjectServiceRejected, "only the next fixed"):
            selected._admit_call("G1", selected.object_bytes, selected.source,
                                 mode="compiler-object-slots", role="compiler")
        selected._running = True
        for label, image, source, mode, role in (
                ("G2", flat, selected.source, "flat-three-buffer", "compiler"),
                ("G1", b"different", selected.source, "compiler-object-slots", "compiler"),
                ("G1", selected.object_bytes, b"different", "compiler-object-slots", "compiler"),
                ("G1", selected.object_bytes, selected.source, "flat-three-buffer", "compiler")):
            with self.assertRaises(service.CompilerObjectServiceRejected):
                selected._admit_call(label, image, source, mode=mode, role=role)
            self.assertEqual(selected._next_step, 0)
        selected._admit_call("G1", selected.object_bytes, selected.source,
                             mode="compiler-object-slots", role="compiler")
        with self.assertRaises(service.CompilerObjectServiceRejected):
            selected._admit_call("G1", selected.object_bytes, selected.source,
                                 mode="compiler-object-slots", role="compiler")
        for label, source in (("G2", selected.source), ("consumer-build", selected.consumer_source)):
            selected._admit_call(label, flat, source, mode="flat-three-buffer", role="compiler")
        with self.assertRaises(service.CompilerObjectServiceRejected):
            selected._admit_call("consumer-0", b"unissued", b"", mode="flat-three-buffer", role="consumer")
        selected._generated_consumer = b"actual generated consumer fixture"
        for index, source in enumerate(service._CASES):
            selected._admit_call("consumer-" + str(index), selected._generated_consumer, source,
                                 mode="flat-three-buffer", role="consumer")
        self.assertEqual(selected._next_step, 6)
        with self.assertRaises(service.CompilerObjectServiceRejected):
            selected._admit_call("consumer-0", selected._generated_consumer, b"",
                                 mode="flat-three-buffer", role="consumer")

    def test_original_build_validator_rejects_mismatched_issued_references_before_native_reads(self):
        from hepta.hia_agent_service import HIAAgentService
        from hepta.hia_agent_store import AgentRejected
        original = {"context": "context", "native_artifact": "native", "installation": {"fixed": "identity"},
                    "target_profile": "fixed-target", "backend_profile": "fixed-backend"}
        actual = object.__new__(HIAAgentService)
        actual.module_selfhost = actual.complete_pipeline_source = actual.typed_workspace = None
        actual.identities = original["installation"]
        actual.profiles = {"target": "fixed-target", "backend": "fixed-backend"}
        actual._native = lambda *args, **kwargs: self.fail("invalid receipt reached native subject read")
        selected = object.__new__(service._CompilerService)
        selected.service = actual
        selected.references = {"context": "context", "native_artifact": "native", "build_receipt": "original-build"}
        for key in original:
            seen = []
            changed = deepcopy(original); changed[key] = {"other": "identity"} if key == "installation" else "other"
            def get_json(reference, *, kind):
                seen.append((reference, kind))
                return changed, {}
            actual.store = SimpleNamespace(get_json=get_json)
            with self.subTest(field=key), self.assertRaises(AgentRejected) as caught:
                selected._issued()
            self.assertEqual(caught.exception.code, "E_HIA_RECEIPT_BINDING")
            self.assertEqual(seen, [("original-build", "build-receipt")])

    def test_valid_closed_nonexecuted_requests_and_unknown_fields(self):
        for mode, role in (("compiler-object-slots", "compiler"), ("flat-three-buffer", "compiler"),
                            ("flat-three-buffer", "consumer")):
            request, _, _ = request_fixture(mode, role)
            before = deepcopy(request)
            child.validate_request(request)
            self.assertEqual(request, before)
            request["entry_offset"] = 0
            with self.assertRaisesRegex(ValueError, "closed compiler-service request"):
                child.validate_request(request)

    def test_requests_reject_abi_mixing_limits_and_wrong_exact_types(self):
        original, _, _ = request_fixture()
        changes = [("role", "consumer"), ("mode", "flat-three-buffer"), ("image_bytes", True),
                   ("source_bytes", -1), ("output_capacity", 1), ("workspace_bytes", service.CAPACITY + 1),
                   ("challenge", "c" * 31), ("image_sha256", "D" * 64),
                   ("limits", {**child.LIMITS, "cpu_seconds": 20}),
                   ("limits", {**child.LIMITS, "wall_seconds": 20.0}),
                   ("object_binding", {**original["object_binding"], "private_entry_text_offset": 8}),
                   ("object_binding", {**original["object_binding"], "public_exports": ["f0"]}),
                   ("image_identity", [1, 2, 3, 4, True, original["image_bytes"], 5, 6])]
        for name, value in changes:
            with self.subTest(field=name, value=value):
                request = deepcopy(original); request[name] = value
                with self.assertRaises(ValueError):
                    child.validate_request(request)
        with self.assertRaisesRegex(ValueError, "duplicate request field"):
            json.loads('{"mode":"a","mode":"b"}', object_pairs_hook=child._pairs)

    def test_owner_requires_original_terminal_and_complete_cleanup(self):
        owner = {"status": "OWNED_PROCESS_COMPLETED", "returncode": 0,
            "exit_observed_before_deadline": True, "timed_out": False,
            "qualification_seconds": 20, "cleanup_seconds": 3, "cleanup": {"complete": True}}
        service._completed_owner(owner)
        for name, value in (("status", "UNKNOWN"), ("returncode", True), ("returncode", 1),
                            ("exit_observed_before_deadline", False), ("timed_out", True),
                            ("qualification_seconds", 180), ("qualification_seconds", 20.0),
                            ("cleanup_seconds", 4), ("cleanup", {"complete": False})):
            with self.subTest(field=name, value=value):
                changed = deepcopy(owner); changed[name] = value
                with self.assertRaises(service.CompilerObjectServiceRejected):
                    service._completed_owner(changed)

    def test_result_requires_every_observation_and_original_binding(self):
        request, image, source = request_fixture("flat-three-buffer", "consumer")
        result, raw, output, workspace = result_fixture(request, image, source)
        self.assertEqual(service._check_call(result, request, raw, image, source, output, workspace), 7)
        changes = [(key, False) for key in ("source_unchanged", "input_slots_unchanged", "guards_unchanged",
                                          "mapped_text_unchanged", "physical_inputs_unchanged", "native_entry_completed")]
        changes += [("request_sha256", "0" * 64), ("challenge", "0" * 32), ("image_sha256", "0" * 64),
                    ("source_sha256", "0" * 64), ("output_sha256", "0" * 64), ("workspace_sha256", "0" * 64),
                    ("mode", "compiler-object-slots"), ("role", "compiler"), ("object_binding", {}),
                    ("result_u32", True), ("result_u32", 1 << 32), ("native_elapsed_ns", True),
                    ("native_elapsed_ns", -1), ("forbidden_compiler_modules_loaded", ["hepta"]),
                    ("status", "ABOUT_TO_CALL"), ("limits", {}),
                    ("limits", {**child.LIMITS, "cpu_seconds": 10.0})]
        for key, value in changes:
            with self.subTest(field=key):
                changed = deepcopy(result); changed[key] = value
                with self.assertRaises(service.CompilerObjectServiceRejected):
                    service._check_call(changed, request, raw, image, source, output, workspace)
        for changed_output, changed_workspace in ((b"", workspace), (b"\0", workspace), (output, b"")):
            with self.assertRaises(service.CompilerObjectServiceRejected):
                service._check_call(result, request, raw, image, source, changed_output, changed_workspace)

    def test_explicit_operator_selection_rejects_before_any_service_action(self):
        class NeverService:
            def __getattr__(self, name):
                raise AssertionError("service should not be accessed: " + name)
        for profile in (None, "default", 1, b"operator"):
            with self.subTest(profile=profile):
                with self.assertRaisesRegex(service.CompilerObjectServiceRejected, "explicit operator"):
                    with service.compiler_object_service_scope(NeverService(), operator_profile=profile,
                            context={}, candidate={}, native_artifact={}, build_receipt={}):
                        self.fail("selection must reject")
        with self.assertRaisesRegex(service.CompilerObjectServiceRejected, "original explicitly selected"):
            with service.compiler_object_service_scope(NeverService(), operator_profile=service.PROFILE,
                    context={}, candidate={}, native_artifact={}, build_receipt={}):
                self.fail("fake service must reject")


class PhysicalAndMetadataControls(NoNativeTest):
    def setUp(self):
        super().setUp()
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-compiler-object-controls-")
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name)

    def file(self, name, raw=b"original immutable fixture"):
        path = self.folder / name
        path.write_bytes(raw)
        path.chmod(0o600)
        return path

    def test_child_physical_after_observation_preserves_refusal_and_original_first_error(self):
        path = self.file("input")
        raw, captured = child._read(path, 1024)
        inputs = ((path, 1024, raw, captured),)
        self.assertEqual(child._physical_observation(inputs), (True, None))
        replacement = self.file("replacement", raw)
        replacement.replace(path)
        observed, error = child._physical_observation(inputs)
        self.assertFalse(observed)
        self.assertEqual(error["type"], "ValueError")
        self.assertIn("physical input changed after entry", error["message"])
        path.unlink()
        observed, error = child._physical_observation(inputs)
        self.assertFalse(observed)
        self.assertEqual(error["type"], "FileNotFoundError")

    def test_child_read_rejects_symlink_hardlink_and_group_writable_files(self):
        path = self.file("input")
        link = self.folder / "link"
        link.symlink_to(path)
        with self.assertRaises(OSError):
            child._read(link, 1024)
        link.unlink()
        os.link(path, link)
        with self.assertRaisesRegex(ValueError, "owned bounded regular"):
            child._read(path, 1024)
        link.unlink()
        path.chmod(0o620)
        with self.assertRaisesRegex(ValueError, "owned bounded regular"):
            child._read(path, 1024)

    def selection_fixture(self):
        """Only test _check custody; original receipt validation is a fixture."""
        selected = object.__new__(service._CompilerService)
        selected.live = True
        selected.owner = (os.getpid(), service.threading.get_ident())
        selected.producer = selected.original_producer = object()
        selected.service = selected.original_service = SimpleNamespace(
            producer=selected.producer, identities={"worker": "fixed fixture"},
            complete_pipeline_source=None, typed_workspace=None, hosted_scalar=None,
            _checked_execution=lambda: False)
        selected.references = {"context": "fixture-context", "build_receipt": "fixture-build",
            "native_artifact": "fixture-native", "candidate": "fixture-core"}
        selected.reference_wire = service.wire(selected.references)
        selected.installation = service.wire(selected.service.identities)
        paths = [self.file("input-" + str(index), bytes([index + 1]) * 8) for index in range(4)]
        selected.snapshots = tuple((_read(path, 1024), 1024) for path in paths)
        selected.source, selected.consumer_source = (row[0].raw for row in selected.snapshots[:2])
        selected.core, selected.object_binding = {"fixture": "core"}, {"fixture": "binding"}
        selected.cold_image_sha256 = "d" * 64
        selected.metadata_preimage = selected._metadata()
        selected.record, selected.object_bytes, selected.core_bytes = b"{}", b"fixture-object", b"fixture-core"
        self.issued = []
        def issued():
            self.issued.append(True)
            return {}, b"fixture-object", b"fixture-object", SimpleNamespace(canonical_bytes=b"fixture-core")
        selected._issued = issued
        self.effects.enter_context(patch.object(service, "CHILD", paths[3]))
        self.effects.enter_context(patch("hepta.hia_compiler_producer.selected_compiler_producer",
                                        return_value=selected.producer))
        token = service._ACTIVE.set(selected)
        self.addCleanup(service._ACTIVE.reset, token)
        return selected

    def test_selection_rechecks_every_original_file_and_original_receipt(self):
        selected = self.selection_fixture()
        selected._check(); selected._check()
        self.assertEqual(len(self.issued), 2)
        path = selected.snapshots[0][0].path
        self.file("replacement", path.read_bytes()).replace(path)
        with self.assertRaisesRegex(service.CompilerObjectServiceRejected, "custody changed"):
            selected._check()
        self.assertEqual(len(self.issued), 2)

    def test_sealed_metadata_refuses_rewritten_bytes_binding_and_snapshot(self):
        selected = self.selection_fixture()
        selected._check()
        changes = (("source", b"different"), ("consumer_source", b"different"),
                   ("object_binding", {"fixture": "changed"}), ("core", {}),
                   ("cold_image_sha256", "0" * 64),
                   ("snapshots", tuple((row, limit + 1) for row, limit in selected.snapshots)))
        for name, value in changes:
            with self.subTest(field=name):
                previous = getattr(selected, name)
                setattr(selected, name, value)
                try:
                    with self.assertRaisesRegex(service.CompilerObjectServiceRejected, "sealed binding fields"):
                        selected._check()
                finally:
                    setattr(selected, name, previous)
        self.assertEqual(len(self.issued), 1)

    def test_selection_original_reference_owner_and_lifetime_rejections(self):
        selected = self.selection_fixture()
        changes = (("references", {**selected.references, "candidate": "other"}),
                   ("owner", (os.getpid() + 1, service.threading.get_ident())),
                   ("live", False), ("service", SimpleNamespace(producer=selected.producer,
                                                                identities=selected.service.identities)))
        for name, value in changes:
            with self.subTest(field=name):
                previous = getattr(selected, name)
                setattr(selected, name, value)
                try:
                    with self.assertRaisesRegex(service.CompilerObjectServiceRejected, "authority, owner, lifetime"):
                        selected._check()
                finally:
                    setattr(selected, name, previous)
        self.assertEqual(self.issued, [])

    def test_selection_cannot_add_an_execution_or_other_producer_profile(self):
        selected = self.selection_fixture()
        for name, value in (("complete_pipeline_source", object()), ("typed_workspace", object()),
                            ("hosted_scalar", object()), ("_checked_execution", lambda: True)):
            with self.subTest(field=name):
                original = getattr(selected.service, name)
                setattr(selected.service, name, value)
                try:
                    with self.assertRaisesRegex(service.CompilerObjectServiceRejected, "authority, owner, lifetime"):
                        selected._check()
                finally:
                    setattr(selected.service, name, original)
        self.assertEqual(self.issued, [])

    def test_service_refuses_output_inside_source_before_creating_any_file(self):
        selected = self.selection_fixture()
        selected.used = False
        path = ROOT / "compiler-object-controls-must-never-create"
        self.assertFalse(path.exists())
        with self.assertRaisesRegex(service.CompilerObjectServiceRejected, "fresh absolute private output"):
            selected.run_fixed_chain(path)
        self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
