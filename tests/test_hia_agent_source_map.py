"""Real HIA tool calls retaining original sources and the emitted object."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import time
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_agent_store import AgentRejected
from hepta.hia_core_upgrade import upgrade_core_to_v6
from hepta.hia_program import verify_program
from hepta import hia_program_native as backend
from tests.test_hia_agent_native_tools import AgentToolCase
from tools.hia_agent_native_qualification import add_program, branch_program, exhaustive_u8_workload


class AgentObjectSourceMapTests(AgentToolCase):
    def test_zero_code_operations_and_terminators_do_not_gain_v1_locations(self):
        from tests.test_hia_machine_source_map import LOANS
        self.session.freeze({"schema": "hepta.hia.agent.workload.v1", "cases": [
            {"function": "calculate", "arguments": [3],
             "expected": {"status": "returned", "values": [3]}}],
            "warmup_iterations": 0, "repetitions": 1})
        imported = self.client.result("hia_candidate", self.session.arguments(change={
            "kind": "import", "format": "hia-asm.v2", "source": self.session.artifact(LOANS)}))
        build = self.session.emit(imported["candidate"], kind="object")
        record, _, document = self.map_for(build)
        mapping = document["mapping"]
        ended = next(n for n in mapping["nodes"] if n["path"].endswith("/ops/3"))
        self.assertEqual(ended["status"], "no_code")
        self.assertEqual(ended["locations"], [])
        self.assertFalse(any(n["path"].endswith("/term") for n in mapping["nodes"]))
        self.assertEqual(mapping["schema"], "hepta.hia.assembly-object-source-map.v1")
        self.assert_ranges(record, document)

    def test_actual_foreign_buffer_exports_reach_the_same_observed_emitter(self):
        from tests.test_hia_agent_buffer_lifecycle import workload
        from tests.test_hia_native_byte_abi import byte_program
        self.session.freeze(workload())
        imported, _source = self.import_assembly(byte_program())
        calls = []
        original = backend._emit_admitted_program_with_source_map
        def observed(program, normalization, **kwargs):
            calls.append(kwargs["foreign_buffer_exports"])
            return original(program, normalization, **kwargs)
        with patch.object(backend, "_emit_admitted_program_with_source_map", side_effect=observed):
            built = self.session.emit(imported["candidate"], kind="object")
        self.assertEqual(calls, [(('copy_bytes', 4096),)])
        record, _, document = self.map_for(built)
        self.assertEqual(record["native_build"]["foreign_buffer_exports"], [["copy_bytes", 4096]])
        self.assertIn("ABI wrappers", document["mapping"]["unmapped"])
        self.assert_ranges(record, document)

    @unittest.skipUnless(platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"}
                         and shutil.which("ld"), "actual Linux x86-64 GNU ld shared output is required")
    def test_shared_output_map_remains_bound_to_its_real_et_rel_input(self):
        self.session.freeze(exhaustive_u8_workload())
        imported, _source = self.import_assembly()
        built = self.session.emit(imported["candidate"], kind="shared")
        record, _, document = self.map_for(built)
        self.assertTrue(built["linker_used"])
        self.assertNotEqual(record["object_sha256"], built["native_artifact"]["sha256"])
        self.assertEqual(document["mapping"]["object_kind"], "ELF64 ET_REL")
        self.assertIn("shared-library offsets", document["mapping"]["unsupported"])
        self.assert_ranges(record, document)

    def test_caller_uploaded_map_json_is_not_a_service_issued_object_map(self):
        self.session.freeze(exhaustive_u8_workload())
        imported, _source = self.import_assembly()
        built = self.session.emit(imported["candidate"], kind="object")
        record, _, document = self.map_for(built)
        fake_map = self.session.artifact(document)
        record["source_mapping"]["object_map"] = fake_map
        receipt = self.service.store.json(record, "build-receipt")
        with self.assertRaises(AgentRejected):
            self.service._build_receipt(receipt, self.session.context, built["native_artifact"])

    def test_new_emit_does_not_receive_a_new_budget_after_context_expiry(self):
        self.session.freeze(exhaustive_u8_workload())
        imported, _source = self.import_assembly()
        future = time.time_ns() + 3_600_000_000_000
        with patch("hepta.hia_agent_service.time.time_ns", return_value=future), \
                patch.object(backend, "_emit_program_machine_scoped", side_effect=AssertionError("expired emit")):
            response = self.reject("hia_emit", self.session.arguments(candidate=imported["candidate"],
                backend_profile=self.session.backend, output_kind="object",
                codegen={"kind": "canonical", "lowering_profile": self.session.profiles["lowering"]},
                verification_receipts=[]))
            self.assertEqual(response["error"]["code"], "E_HIA_BUDGET")

    def test_input_artifact_cannot_impersonate_issued_origin_or_another_core(self):
        self.session.freeze(exhaustive_u8_workload())
        imported, _source = self.import_assembly()
        diagnostics = self.session.read_json(imported["diagnostics"])
        origin = self.session.read_json(diagnostics["assembly_origin"])
        forged_input = self.session.artifact(origin)
        core = self.session.read(imported["candidate"])
        changed = add_program(optimized=True)
        controls = [(core, forged_input),
                    (verify_program(changed).canonical_bytes, diagnostics["assembly_origin"])]
        for raw, origin_ref in controls:
            # Test-only privileged fixture corruption. The public artifact tool
            # cannot create these server-reserved kinds or metadata.
            candidate = self.service.store.put(raw, "core", {"context": self.session.context,
                                                              "assembly_origin": origin_ref})
            self.reject("hia_emit", self.session.arguments(candidate=candidate,
                backend_profile=self.session.backend, output_kind="object",
                codegen={"kind": "canonical", "lowering_profile": self.session.profiles["lowering"]},
                verification_receipts=[]))

    def test_stale_optional_origin_does_not_change_admitted_core_execution_choice(self):
        self.session.freeze(exhaustive_u8_workload())
        imported, _source = self.import_assembly()
        diagnostics = self.session.read_json(imported["diagnostics"])
        document = self.session.read_json(diagnostics["assembly_origin"])
        document["installation"] = {**document["installation"], "worker_sha256": "0" * 64}
        stale = self.service.store.json(document, "assembly-origin", {
            "schema": document["schema"], "installation": document["installation"]})
        candidate = self.service.store.put(self.session.read(imported["candidate"]), "core",
            {"context": self.session.context, "assembly_origin": stale})
        with patch.object(backend, "_emit_admitted_program_with_source_map",
                          side_effect=AssertionError("stale origin became a new capture")):
            built = self.session.emit(candidate, kind="object")
        record = self.session.read_json(built["build_receipt"])
        self.assertEqual(record["source_mapping"]["reason"], "origin_installation_changed")
        self.assertEqual(record["source_mapping"]["status"], "unavailable")
        self.assertEqual(record["candidate"], candidate)

    def test_swapping_legal_path_ranges_cannot_replace_the_retained_emission_association(self):
        self.session.freeze(exhaustive_u8_workload())
        imported, _source = self.import_assembly()
        built = self.session.emit(imported["candidate"], kind="object")
        record, binding, document = self.map_for(built)
        _raw, custody = self.service.store.get_json(binding["object_map"], kind="object-source-map")
        for remove_declared_fingerprint in (False, True):
            downgraded = deepcopy(record)
            del downgraded["source_mapping"]
            if remove_declared_fingerprint:
                del downgraded["native_build"]["object_source_map_sha256"]
            receipt = self.service.store.json(downgraded, "build-receipt")
            with self.subTest(remove_digest=remove_declared_fingerprint), self.assertRaises(AgentRejected):
                self.service._build_receipt(receipt, self.session.context, built["native_artifact"])
        for change_order_and_declared_digest in (False, True):
            damaged = deepcopy(document)
            nodes = [n for n in damaged["mapping"]["nodes"] if n["status"] == "mapped"]
            self.assertGreaterEqual(len(nodes), 2)
            nodes[0]["locations"], nodes[1]["locations"] = nodes[1]["locations"], nodes[0]["locations"]
            altered = deepcopy(record)
            if change_order_and_declared_digest:
                order = damaged["mapping"]["emission_order"]
                left, right = order.index(nodes[0]["path"]), order.index(nodes[1]["path"])
                order[left], order[right] = order[right], order[left]
                wire = json.dumps(damaged["mapping"], ensure_ascii=False, sort_keys=True,
                                  separators=(",", ":"), allow_nan=False).encode()
                altered["native_build"]["object_source_map_sha256"] = sha256(wire).hexdigest()
            # All copied ranges remain in bounds and retain valid actual byte
            # hashes. Custody must still reject changing which path owns them.
            map_ref = self.service.store.json(damaged, "object-source-map", custody)
            altered["source_mapping"]["object_map"] = map_ref
            receipt = self.service.store.json(altered, "build-receipt")
            with self.subTest(change_order=change_order_and_declared_digest), self.assertRaises(AgentRejected):
                self.service._build_receipt(receipt, self.session.context, built["native_artifact"])

    def test_core_and_patch_report_unavailable_without_inheriting_origin(self):
        self.session.freeze(exhaustive_u8_workload())
        core = self.session.import_program(add_program())
        imported, _source = self.import_assembly()
        operation = deepcopy(add_program()["functions"][0]["blocks"][0]["ops"][0])
        operation["attrs"]["value"] = 7
        edit = {"schema": "hepta.hia.patch.v1", "expected_sha256": imported["candidate"]["sha256"],
            "edits": [{"action": "replace_operation", "function": "transform", "block": "entry",
                       "index": 0, "operation": operation}]}
        patched = self.client.result("hia_candidate", self.session.arguments(change={
            "kind": "patch", "base_program": imported["candidate"], "patch_schema": edit["schema"],
            "patch": self.session.artifact(edit)}))["candidate"]
        for candidate in (core, patched):
            with self.subTest(candidate=candidate):
                built = self.session.emit(candidate, kind="object")
                record = self.session.read_json(built["build_receipt"])
                self.assertEqual(record["source_mapping"]["status"], "unavailable")
                self.assertEqual(record["source_mapping"]["reason"], "candidate_has_no_issued_assembly_origin")
                self.assertIsNone(record["source_mapping"]["assembly_origin"])
                old_shape = {k: v for k, v in record.items() if k != "source_mapping"}
                old_ref = self.service.store.json(old_shape, "build-receipt")
                self.service._build_receipt(old_ref, self.session.context, built["native_artifact"])

    def test_retained_mapping_read_and_validation_do_not_restart_an_expired_context_budget(self):
        self.session.freeze(exhaustive_u8_workload())
        imported, _source = self.import_assembly()
        built = self.session.emit(imported["candidate"], kind="object")
        expected = self.session.read_json(built["build_receipt"])
        future = time.time_ns() + 3_600_000_000_000
        with patch("hepta.hia_agent_service.time.time_ns", return_value=future), \
                patch.object(backend, "_emit_program_machine_scoped", side_effect=AssertionError("retained reemit")):
            self.assertEqual(self.service._remaining_ms(self.service._context(self.session.context)), 0)
            observed = self.service._build_receipt(built["build_receipt"], self.session.context,
                                                   built["native_artifact"])
            self.assertEqual(observed, expected)
            _record, _binding, document = self.map_for(built)
            self.assertEqual(document["mapping"]["object_sha256"], expected["object_sha256"])
        self.assert_closed_execution_retained_consumption()

    def assert_closed_execution_retained_consumption(self):
        from hepta.hia_agent_service import HIAAgentService
        from hepta.hia_agent_scalar_call_service import discovery_examples
        from hepta.hia_scalar_call_execution_scope import PROFILE, scalar_call_execution_scope
        from tools.hia_agent_native_qualification import Session, ToolClient
        if getattr(self, "native_owner_selected", False):
            # The original profile forbids any selected manifest. Keep the
            # native owner selected and verify the original refusal instead.
            with self.assertRaises(ValueError):
                with scalar_call_execution_scope(PROFILE):
                    self.fail("mixed native/scalar execution selection entered")
            return
        with scalar_call_execution_scope(PROFILE):
            service = HIAAgentService(self.root / "closed-execution-subject")
            try:
                session = Session(ToolClient(service.call), prefix="retained-scalar-subject")
                sample = discovery_examples()
                session.freeze(sample["workload"], objective=sample["objective"])
                source = session.artifact(render_assembly(verify_program(sample["core"])))
                candidate = session.client.result("hia_candidate", session.arguments(change={
                    "kind": "import", "format": "hia-asm.v1", "source": source}))["candidate"]
                built = session.emit(candidate, kind="shared")
                receipt = session.read_json(built["build_receipt"])
                self.assertEqual(receipt["source_mapping"]["status"], "mapped")
                retained = service._execution_inputs(built["native_artifact"], session.context)
                self.assertNotIn("source_mapping", retained["subject"])
                self.assertIn("object_source_map_sha256", retained["subject"]["native_build"])
                future = time.time_ns() + 3_600_000_000_000
                with patch("hepta.hia_agent_service.time.time_ns", return_value=future), \
                        patch.object(backend, "_emit_program_machine_scoped", side_effect=AssertionError("subject reemit")):
                    self.assertEqual(service._remaining_ms(service._context(session.context)), 0)
                    self.assertEqual(service._execution_inputs(built["native_artifact"], session.context), retained)
            finally:
                service.close()

    def test_verified_explicit_layout_keeps_actual_plan_and_object_binding(self):
        work = {"schema": "hepta.hia.agent.workload.v1", "cases": [
            {"function": "select_value", "arguments": [True],
             "expected": {"status": "returned", "values": [19]}},
            {"function": "select_value", "arguments": [False],
             "expected": {"status": "returned", "values": [83]}}],
            "warmup_iterations": 0, "repetitions": 1}
        self.session.freeze(work)
        imported, _source = self.import_assembly(branch_program())
        candidate = imported["candidate"]
        plan = {"schema": "hepta.hia.agent.block-layout.v1", "core_sha256": candidate["sha256"],
                "block_order": {"select_value": ["entry", "no", "yes"]}}
        plan_ref = self.session.artifact(plan)
        checked = self.session.verify(candidate, subject={"kind": "agent_machine_plan",
            "backend_profile": self.session.backend, "plan_profile": self.session.profiles["plan"],
            "plan": plan_ref}, claims=["lowering_refinement"])
        canonical = self.session.emit(candidate, kind="object")
        planned = self.session.emit(candidate, kind="object", codegen={"kind": "agent_plan",
            "plan_profile": self.session.profiles["plan"], "plan": plan_ref,
            "verification_receipt": checked["verification_receipt"]})
        first, _, _ = self.map_for(canonical)
        record, _, document = self.map_for(planned)
        self.assertNotEqual(first["object_sha256"], record["object_sha256"])
        self.assertEqual(document["mapping"]["machine_plan_sha256"],
                         record["native_build"]["machine_plan_sha256"])
        self.assertEqual(record["codegen"]["plan"], plan_ref)
        self.assert_ranges(record, document)

    def test_completed_replay_and_reading_the_map_do_not_reemit(self):
        self.session.freeze(exhaustive_u8_workload())
        imported, _source = self.import_assembly()
        args = self.session.arguments(candidate=imported["candidate"], backend_profile=self.session.backend,
            output_kind="object", codegen={"kind": "canonical", "lowering_profile": self.session.profiles["lowering"]},
            verification_receipts=[])
        first = self.client.result("hia_emit", args)
        with patch.object(backend, "_emit_program_machine_scoped", side_effect=AssertionError("replayed emit")):
            self.assertEqual(self.client.result("hia_emit", args), first)
            record, _, document = self.map_for(first)
            self.assert_ranges(record, document)

    def import_assembly(self, program=None, *, prefix=""):
        checked = verify_program(program or add_program())
        if checked.as_dict()["schema"] == "hepta.hia.program.v1":
            # The existing arithmetic/layout fixtures are deliberately legacy
            # Core. Use the original explicit, reverified adapter before the
            # unchanged renderer; never relabel source or broaden admission.
            checked, upgrade = upgrade_core_to_v6(checked)
            self.assertTrue(upgrade["claims"]["operational_payload_unchanged_excluding_schema"])
        source = self.session.artifact(prefix + render_assembly(checked))
        result = self.client.result("hia_candidate", self.session.arguments(change={
            "kind": "import", "format": "hia-asm.v1", "source": source}))
        return result, source

    def map_for(self, build):
        record = self.session.read_json(build["build_receipt"])
        binding = record["source_mapping"]
        self.assertEqual(binding["status"], "mapped")
        # This deliberately traverses the real bounded hia_read pagination.
        document = json.loads(self.session.read(binding["object_map"], max_bytes=512))
        self.assertEqual(document["object_artifact"], record["object_artifact"])
        return record, binding, document

    def assert_ranges(self, record, document):
        data = self.session.read(record["object_artifact"], max_bytes=512)
        mapping = document["mapping"]
        self.assertEqual(mapping["object_sha256"], sha256(data).hexdigest())
        for node in mapping["nodes"]:
            for location in node["locations"]:
                start, end = location["object_file_offset_start"], location["object_file_offset_end"]
                self.assertEqual(location["bytes_sha256"], sha256(data[start:end]).hexdigest())
                self.assertEqual(location["domain"], "elf64-et-rel-text-section-and-object-file")
        for key in ("all_machine_bytes_mapped", "relocations_resolved",
                    "mapping_grants_admission", "backend_refinement_proved"):
            self.assertIs(mapping[key], False)
        self.assertIn("terminators", mapping["unmapped"])
        self.assertIn("loaded addresses", mapping["unsupported"])

    def test_original_spellings_and_cross_context_core_reuse_remain_distinct(self):
        self.session.freeze(exhaustive_u8_workload())
        original_context = deepcopy(self.session.context)
        first, first_source = self.import_assembly()
        second, second_source = self.import_assembly(prefix="\n\n")
        self.assertEqual(first["candidate"]["sha256"], second["candidate"]["sha256"])
        self.assertEqual(self.session.read(first["candidate"]), self.session.read(second["candidate"]))
        self.assertNotEqual(first["candidate"], second["candidate"])
        first_diag = self.session.read_json(first["diagnostics"])
        second_diag = self.session.read_json(second["diagnostics"])
        self.assertNotEqual(first_diag["assembly_origin"], second_diag["assembly_origin"])
        for diag, source in ((first_diag, first_source), (second_diag, second_source)):
            origin = self.session.read_json(diag["assembly_origin"])
            self.assertEqual(origin["source"], source)
            self.assertEqual(origin["import_context"], original_context)
        self.session.freeze(exhaustive_u8_workload())
        build = self.session.emit(first["candidate"], kind="object")
        record, binding, document = self.map_for(build)
        self.assertEqual(binding["import_context"], original_context)
        self.assertEqual(binding["emit_context"], self.session.context)
        self.assertNotEqual(binding["import_context"], binding["emit_context"])
        self.assertEqual(document["import_context"], original_context)
        self.assertEqual(document["emit_context"], self.session.context)
        self.assertEqual(document["mapping"]["source_sha256"], first_source["sha256"])
        self.assert_ranges(record, document)

    def test_actual_observed_image_is_published_with_original_independent_rederivation(self):
        self.session.freeze(exhaustive_u8_workload())
        imported, _source = self.import_assembly()
        emitted, compiled = [], []
        real_emit, real_compile = backend._emit_program_machine_scoped, backend.compile_program_machine
        def observe(program, **kwargs):
            image = real_emit(program, **kwargs)
            emitted.append((program, image, kwargs))
            return image
        def publish(image, **kwargs):
            self.assertIs(image, emitted[0][1])
            self.assertIs(kwargs["program"], emitted[0][0])
            compiled.append(image)
            return real_compile(image, **kwargs)
        with patch.object(backend, "_emit_program_machine_scoped", side_effect=observe), \
                patch.object(backend, "compile_program_machine", side_effect=publish), \
                patch.object(backend, "emit_assembly_machine_with_map", side_effect=AssertionError("substitute program")):
            build = self.session.emit(imported["candidate"], kind="object")
        # The original publisher independently re-emits to check its input.
        # Preserve that guard. Only the first, actually supplied image carries
        # the source observer; the check image is never substituted as its map.
        self.assertEqual(len(emitted), 2)
        self.assertIsNotNone(emitted[0][2]["source_capture"])
        self.assertNotIn("source_capture", emitted[1][2])
        self.assertEqual(emitted[1][1], emitted[0][1])
        self.assertEqual(len(compiled), 1)
        self.assertEqual(emitted[0][2]["foreign_buffer_exports"], ())
        record, _binding, document = self.map_for(build)
        self.assertEqual(self.session.read(record["object_artifact"]), emitted[0][1].object_bytes)
        self.assertEqual(document["mapping"]["schema"], "hepta.hia.assembly-object-source-map.v1")
        self.assert_ranges(record, document)


class NativeAgentObjectSourceMapTests(AgentObjectSourceMapTests):
    """All 14 cases under the actual selected native owner, with no fallback."""
    native_owner_selected = True

    @classmethod
    def setUpClass(cls):
        value = os.environ.get("HEPTA_HIA_CORE_LOWERING_DEVELOPMENT_MANIFEST")
        if not value:
            raise unittest.SkipTest("requires this candidate's source-bound native Core lowering fixture")
        cls.manifest = Path(value).resolve(strict=True)

    def setUp(self):
        from tests.test_hia_core_lowering_native import selected_guard
        guard = selected_guard(self.manifest)
        self.addCleanup(guard.close)
        super().setUp()

    def test_actual_observed_image_is_published_with_original_independent_rederivation(self):
        from hepta.hia_core_lowering_native import NativeCoreLowering
        calls = []
        invoke = NativeCoreLowering.invoke
        def observed(owner, name, arguments):
            calls.append(name)
            return invoke(owner, name, arguments)
        with patch.object(NativeCoreLowering, "invoke", observed):
            super().test_actual_observed_image_is_published_with_original_independent_rederivation()
        self.assertIn("_Function.render", calls)
        self.assertIn("_Function.operation", calls)
