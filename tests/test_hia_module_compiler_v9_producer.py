"""Current v9 selection boundaries; actual native installation has separate gates."""
from __future__ import annotations

import ast
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from hepta import hia_module_compiler_v9_producer as policy
from hepta.hia_compiler_producer import SelfhostProducer
from hepta.hia_module_compiler_producer import ModuleProducer
from hepta.hia_program import verify_program
from hepta.hia_program_selfhost import SelfhostBuildRejected
from tools.hia_agent_native_qualification import add_program
from tools.hia_word_memory_cases import owned_program


class CurrentModuleProfileTests(unittest.TestCase):
    def test_fresh_source_names_match_glob_across_renames_and_nested_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve() / "long checkout" / "tree"
            nested = root / "src" / ".nested"
            nested.mkdir(parents=True)
            (nested / "plain.py").write_bytes(b"# original")
            (nested / "ignore.pyc").touch()
            (nested / "directory.py").mkdir()
            (root / "src" / ".hidden.py").touch()
            (root / "src" / "link.py").symlink_to(nested / "plain.py")
            (root / "src" / "loop").symlink_to(root / "src", target_is_directory=True)
            with (patch.object(policy, "ROOT", root), patch.object(policy, "SOURCE_DIRECTORIES", ("src",)),
                  patch.object(policy, "SOURCE_EXTRA", ("extra", "src/.hidden.py"))):
                def reference():
                    return tuple(sorted({"extra", *(p.relative_to(root).as_posix()
                        for p in (root / "src").rglob("*.py"))}))
                first = policy.source_paths()
                self.assertEqual(first, reference())
                (nested / "plain.py").rename(nested / "other.py")
                self.assertNotEqual(policy.source_paths(), first)
                self.assertEqual(policy.source_paths(), reference())
                with patch.object(policy, "MAX_SOURCE_FILES", len(first) - 1):
                    with self.assertRaisesRegex(SelfhostBuildRejected, "inventory"):
                        policy.source_paths()
                with patch.object(policy, "SOURCE_DIRECTORIES", ("src/loop",)):
                    with self.assertRaisesRegex(SelfhostBuildRejected, "ordinary"):
                        policy.source_paths()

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

    def test_old_entry_is_not_the_current_word64_entry(self):
        self.assertEqual(policy.ENTRY_OFFSET, 676568)
        with self.assertRaises(SelfhostBuildRejected):
            policy.check_entry({"callable_offset": 676804, "image_sha256": policy.IMAGE_SHA})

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
