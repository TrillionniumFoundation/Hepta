"""Current v9 selection boundaries; actual native installation has separate gates."""
from __future__ import annotations

import ast
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace

from hepta import hia_module_compiler_v9_producer as policy
from hepta.hia_compiler_producer import SelfhostProducer
from hepta.hia_module_compiler_producer import ModuleProducer
from hepta.hia_program import verify_program
from hepta.hia_program_selfhost import SelfhostBuildRejected
from tools.hia_agent_native_qualification import add_program
from tools.hia_word_memory_cases import owned_program


class CurrentModuleProfileTests(unittest.TestCase):
    def test_object_only_service_refuses_execution_and_slots_before_state_access(self):
        from hepta.hia_agent_service import HIAAgentService
        from hepta.hia_agent_store import AgentRejected
        service = object.__new__(HIAAgentService)
        service.producer = SimpleNamespace(object_only_runtime=True)
        service.complete_pipeline_source = service.typed_workspace = None
        actions = (lambda: service._hia_evaluate({}), lambda: service._hia_adopt({}),
            lambda: service._hia_rollback({}), lambda: service._hia_slot_status({"target_slot": "unused"}),
            lambda: service.acquire_slot("unused"), lambda: service.invoke_lease({}, "unused", []),
            lambda: service.release_slot({}))
        for action in actions:
            with self.assertRaises(AgentRejected) as caught:
                action()
            self.assertEqual(caught.exception.code, "E_HIA_MODULE_V9_PROFILE")

    def test_object_only_request_journal_binds_the_exact_selected_backend(self):
        from hepta.hia_agent_service import HIAAgentService
        service = object.__new__(HIAAgentService)
        service.producer = SimpleNamespace(object_only_runtime=True)
        service.complete_pipeline_source = service.typed_workspace = service.hosted_scalar = None
        service.scalar_call_execution = None
        service.identities = {"backend_sha256": "1" * 64}
        first = service._journal_request_binding("hia_emit", {"request_key": "fixed"})
        service.identities = {"backend_sha256": "2" * 64}
        second = service._journal_request_binding("hia_emit", {"request_key": "fixed"})
        self.assertNotEqual(first, second)
        self.assertEqual(first["current_v9_module_backend"], "1" * 64)

    def test_v9_word_core_requires_its_explicit_producer(self):
        document = owned_program()
        checked = verify_program(document)
        self.assertIs(policy.ModuleV9Producer.require_core(checked), checked)
        self.assertEqual(policy.ModuleV9Producer.require_core(document).canonical_bytes, checked.canonical_bytes)
        for producer in (SelfhostProducer, ModuleProducer):
            with self.subTest(producer=producer.__name__):
                self.assertEqual(producer.core_schemas, ("hepta.hia.program.v8",))
                with self.assertRaises(SelfhostBuildRejected) as caught:
                    producer.require_core(checked)
                self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_PROFILE")

    def test_existing_v8_is_accepted_without_implicit_schema_rewrite(self):
        document = add_program()
        document["schema"] = "hepta.hia.program.v8"
        original = deepcopy(document)
        for producer in (SelfhostProducer, ModuleProducer, policy.ModuleV9Producer):
            self.assertEqual(producer.require_core(document).as_dict()["schema"], document["schema"])
        self.assertEqual(document, original)
        document["schema"] = "hepta.hia.program.v7"
        with self.assertRaises(SelfhostBuildRejected):
            policy.ModuleV9Producer.require_core(document)

    def test_current_source_map_contains_the_actual_consumer_chain(self):
        raw, captures = policy.capture_sources()
        value = policy._decode(raw)
        self.assertEqual(value["schema"], policy.SOURCE_MAP_SCHEMA)
        required = {"hepta/hia_module_compiler_v9_producer.py", "hepta/hia_agent_worker.py",
            "experiments/hia_compiler_modules_v9_worker/build.py",
            "experiments/hia_compiler_modules_v9_worker/run_bridge_controls.py",
            "experiments/hia_word64_consumers/word64_products.py",
            "experiments/hia_word64_consumers/word64_pipeline.py",
            "experiments/hia_word64_consumers/word64_workspace_protocol.py",
            "tools/hia_selfhost_process_owner.py", "docs/HIA_SELFHOST_CORE_SUPPORT.json"}
        self.assertTrue(required <= set(value["files"]))
        self.assertEqual(len(captures), len(value["files"]))
        self.assertEqual(value["files"]["examples/hia_bootstrap/selfhost.hepta"]["sha256"], policy.SOURCE_SHA)

    def compiler_request(self):
        return {"schema": policy.REQUEST_SCHEMA, "profile": policy.PROFILE, "stage": "compiler",
            "root": str(policy.ROOT), "source_map_sha256": "1" * 64,
            "prior": {"owners": "2" * 64}, "owners": policy.owner_specs(),
            "workspace_sha256": policy.WORKSPACE_SHA}

    def test_new_source_request_cannot_import_frozen_or_incomplete_owner_roster(self):
        request = self.compiler_request()
        policy.check_request(request, "compiler", "1" * 64)
        changes = (
            lambda v: v.update(profile="hia.classic-compiler-slots.v5-linux-x86_64"),
            lambda v: v.update(historical_G3_lineage_inherited=True),
            lambda v: v["owners"].pop("object"),
            lambda v: v["owners"]["object"].update(bytes=True),
            lambda v: v["owners"]["object"].update(sha256="0" * 64),
            lambda v: v["owners"]["object"].update(source_sha256="0" * 64),
            lambda v: v["prior"].clear(),
            lambda v: v.update(source_map_sha256="0" * 64),
        )
        for mutate in changes:
            value = deepcopy(request)
            mutate(value)
            with self.subTest(request=value):
                with self.assertRaises(SelfhostBuildRejected):
                    policy.check_request(value, "compiler", "1" * 64)

    def test_entry_rejects_both_previous_offsets_with_all_other_fields_current(self):
        value = {
            'callable_offset': 679560,
            'descriptor_sha256': 'a38246ead798b5a18ce0638f10df3b8ff5c4be25c257f77541bc858a4b487a7c',
            'effects': ['read', 'write', 'trap'],
            'entry_symbol': '.hia_compiler_v5_r6m7m7_r3_e0e_p03.f0',
            'image_sha256': '8d269102458a1f58e4cbec0975f1c260af5ae5d92cd403309bed7b6815cfaa5e',
            'memory_authority_required': 'owned-disjoint-readbuf-two-exclusive-mutbuf.v1',
            'object_index': 3,
            'object_sha256': 'a11011da4a4da97185d58530225e7e3cd16f8dfa52769c3594e5beb26b0991ea',
            'os_entry_action': 'trap',
            'parameters': ['readbuf', 'mutbuf', 'mutbuf'],
            'payload_sha256': '23d59156a3c64cf551736d255ac9cafffd22c49636be6e8322e9752fff60feba',
            'pointer_ownership_established': False,
            'profile': 'hia.classic-compiler-slots.v5-linux-x86_64',
            'returns': ['u32'],
            'schema': 'hepta.audit.compiler-module-slot-entry.v5',
            'symbol_index': 3,
        }
        policy.check_entry(value)
        for previous in (676568, 676804):
            with self.subTest(previous=previous), self.assertRaises(SelfhostBuildRejected):
                policy.check_entry(dict(value, callable_offset=previous))
        with self.assertRaises(SelfhostBuildRejected):
            policy.check_entry(dict(value, descriptor_sha256="0" * 64))

    def test_module_claims_follow_complete_source_and_declared_limits(self):
        from hepta.hia_agent_assembly import assemble_program
        from experiments.hia_word64_consumers.word64_partition_binding import partition, bind_partition
        raw = (policy.ROOT / "examples/hia_bootstrap/selfhost.hepta").read_bytes()
        self.assertEqual(policy.digest(raw), policy.SOURCE_SHA)
        checked = assemble_program(raw)
        self.assertEqual(checked.sha256, policy.COMPLETE_CORE_SHA256)
        self.assertEqual(len(checked.canonical_bytes), policy.COMPLETE_CORE_BYTES)
        functions = checked.as_dict()["functions"]
        blocks = [b for f in functions for b in f["blocks"]]
        operations = [op for b in blocks for op in b["ops"]]
        self.assertEqual((len(functions), len(blocks), len(operations)), policy.COMPILER_COUNTS)
        self.assertEqual(sum(op["op"] == "call" for op in operations), policy.COMPILER_CALLS)
        scope = policy.installation_scope()
        self.assertLessEqual(len(operations), scope["user_compiler_operation_limit"])
        self.assertLessEqual(len(functions), scope["user_compiler_function_limit"])
        workspace, facts = partition(raw, "compiler", 4)
        bind_partition(workspace, facts, "compiler", 4)
        self.assertEqual(policy.digest(workspace), policy.WORKSPACE_SHA)

    def test_no_unknown_or_historical_manifest_can_start_artifact_loading(self):
        value = {"schema": policy.SCHEMA, "profile": policy.PROFILE, "target": policy.TARGET,
            "qualification": "development", "source_map_sha256": "1" * 64,
            "compiler_manifest_sha256": "2" * 64,
            "files": {name: {"bytes": 0, "sha256": "0" * 64}
                      for name in policy.IMAGE_FILES + policy.RECORD_FILES}}
        changes = (lambda v: v.update(profile="historical-G3"),
            lambda v: v.update(qualification="cold-qualified"),
            lambda v: v.update(execution_authority=True),
            lambda v: v["files"].pop("compiler-native.json"),
            lambda v: v.update(source_map_sha256=True))
        with tempfile.TemporaryDirectory(prefix="hia-v9-selection-") as directory:
            path = Path(directory) / "module-manifest.json"
            for mutate in changes:
                changed = deepcopy(value)
                mutate(changed)
                raw = policy.canonical(changed)
                path.write_bytes(raw)
                with self.subTest(manifest=changed):
                    with self.assertRaises(SelfhostBuildRejected):
                        policy.ModuleV9Selection(path, policy.digest(raw))

    def test_bridge_observer_preserves_the_original_five_machine_fixtures(self):
        def constants(path):
            tree = ast.parse(path.read_text())
            values = {node.targets[0].id: node.value for node in tree.body
                if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id in {"OBSERVER", "OBSERVER_ASM", "GOOD_STUB", "STUBS"}}
            return {name: ast.dump(node) for name, node in values.items()}, len(values["STUBS"].keys)
        root = policy.ROOT / "experiments"
        previous = constants(root / "hia_compiler_modules_v5_install/run_bridge_controls.py")
        current = constants(root / "hia_compiler_modules_v9_worker/run_bridge_controls.py")
        self.assertEqual(current, previous)
        self.assertEqual(current[1], 5)


if __name__ == "__main__":
    unittest.main()
