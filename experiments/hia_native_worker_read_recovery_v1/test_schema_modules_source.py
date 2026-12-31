"""Source-only controls for exact current schema partition and owned requests."""
import copy
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

from experiments.hia_native_worker_read_recovery_v1 import schema_modules as m
from hepta import hia_module_compiler_v9_producer as policy
from hepta.hia_agent_assembly import assemble_program, render_assembly
from tools import generate_hia_agent_schema as schema
from experiments.hia_word64_consumers.word64_workspace_protocol import wire

class CurrentSchemaModuleSourceControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline, cls.manifest_raw = m.current.load_manifest()
        catalog_path = "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"
        cls.catalog = m.admission.capture(m.ROOT, catalog_path, cls.baseline["core_files"][catalog_path])
        cls.generated = {}
        for name, profile in (("agent_schema", "input"), ("agent_response_schema", "response")):
            raw = render_assembly(schema.document(cls.catalog, profile=profile)).encode()
            workspace, facts, value = m.partition(name, raw)
            cls.generated[name] = (raw, workspace, facts, value, assemble_program(raw).as_dict())

    def request(self):
        source, workspace, facts, _value, _document = self.generated["agent_schema"]
        frozen = m.extensions()
        request = {"schema": m.REQUEST, "profile": m.PROFILE, "core": m.current.CORE,
            "catalog": m.current.CATALOG, "root": str(m.ROOT), "name": "agent_schema", "parts": 4,
            "source": m.admission.pin(source), "workspace": m.admission.pin(workspace),
            "partition": m.admission.pin(facts), "current_manifest": m.admission.pin(self.manifest_raw),
            "extensions": frozen, "owners": m.owner_rows(policy),
            "budgets": {"wall_seconds": 20, "CPU_seconds": 10, "cleanup_seconds": 3,
                        "address_bytes": 256 << 20, "stack_bytes": 8 << 20},
            "target_execution": False}
        return request, frozen

    def test_current_full_catalog_and_both_complete_sources_are_preserved(self):
        self.assertEqual(m.admission.pin(self.catalog), m.current.CATALOG)
        tools = json.loads(self.catalog)["tools"]
        self.assertEqual(len(tools), 12)
        self.assertIn(b'"module-workspace-json.v1"', self.catalog)
        for name, (raw, workspace, facts, value, document) in self.generated.items():
            with self.subTest(name=name):
                self.assertEqual(value["counts"], m.SCHEMAS[name]["counts"])
                self.assertEqual(value["counts"]["functions"], len(document["functions"]))
                self.assertEqual(m.bind_bodies(document, workspace, facts, name), value)
                self.assertFalse(value["unreachable_functions_removed"])
                self.assertFalse(value["original_function_bodies_changed"])
                self.assertFalse(value["native_graph_executed"])
                self.assertEqual(render_assembly(document).encode(), raw)

    def test_all_four_modules_retain_original_capacities(self):
        for _raw, _workspace, _facts, value, _doc in self.generated.values():
            self.assertEqual(len(value["budgets"]), 4)
            for row in value["budgets"]:
                self.assertLessEqual(row["function_records_including_imports"], 128)
                self.assertLessEqual(row["blocks"], 1536)
                self.assertLessEqual(row["ops"], 8192)
                self.assertLessEqual(row["max_function_blocks"], 256)
                self.assertLessEqual(row["max_function_ssa"], 2048)
                self.assertLessEqual(row["conservative_relocation_bound"], 12000)
        self.assertGreater(self.generated["agent_schema"][3]["counts"]["blocks"], 1536)
        self.assertGreater(self.generated["agent_response_schema"][3]["counts"]["functions"], 128)

    def test_deleted_duplicated_or_changed_body_is_refused_even_with_rebound_fact_hash(self):
        _raw, workspace, facts, _value, document = self.generated["agent_schema"]
        for mode in ("missing", "duplicate", "changed"):
            changed, bound = json.loads(workspace), json.loads(facts)
            members = changed["modules"][0]["core"]["functions"]
            if mode == "missing":
                members.pop()
            elif mode == "duplicate":
                members.append(copy.deepcopy(members[0]))
            else:
                target = members[0]
                target["effects"] = ["read", "trap", "write"]
                bound["body_sha256"][target["name"]] = m.digest(wire(target))
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                m.bind_bodies(document, wire(changed), wire(bound), "agent_schema")

    def test_import_and_visibility_cannot_retarget_an_original_call(self):
        _raw, workspace, facts, _value, document = self.generated["agent_schema"]
        for mode in ("module", "alias", "export"):
            changed = json.loads(workspace)
            imported = next(module for module in changed["modules"] if module["imports"])
            if mode == "module":
                imported["imports"][0]["module"] = changed["modules"][-1]["core"]["module"]
            elif mode == "alias":
                imported["imports"][0]["alias"] = "wrong"
            else:
                changed["modules"][0]["exports"].pop()
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                m.bind_bodies(document, wire(changed), facts, "agent_schema")

    def test_legacy_partial_or_different_schema_cannot_select_the_current_modules(self):
        raw = self.generated["agent_schema"][0]
        for name, data in (("legacy", raw), ("agent_schema", raw[:-1]),
                           ("agent_schema", b"hia-asm.v1 hepta.hia.program.v7" + raw[34:]),
                           ("agent_response_schema", raw)):
            with self.subTest(name=name), self.assertRaises(ValueError):
                m.partition(name, data)

    def test_closed_request_retains_original_owner_and_budgets(self):
        request, frozen = self.request()
        m.admit_request(request, policy, self.manifest_raw, frozen)
        changes = [("parts", True), ("parts", 3), ("catalog", {}),
                   ("target_execution", True), ("core", {"commit": "legacy"}),
                   ("source", {"bytes": 383410, "sha256": "0" * 64}),
                   ("workspace", {"bytes": True, "sha256": "0" * 64}),
                   ("partition", {"bytes": 1, "sha256": "X" * 64}),
                   ("owners", {}), ("extensions", {}), ("current_manifest", {})]
        for key, value in changes:
            changed = copy.deepcopy(request)
            changed[key] = value
            with self.subTest(field=key), self.assertRaises(ValueError):
                m.admit_request(changed, policy, self.manifest_raw, frozen)
        for key, value in (("wall_seconds", 21), ("CPU_seconds", 11), ("cleanup_seconds", 4),
                           ("stack_bytes", 16 << 20), ("address_bytes", 512 << 20)):
            changed = copy.deepcopy(request)
            changed["budgets"][key] = value
            with self.subTest(budget=key), self.assertRaises(ValueError):
                m.admit_request(changed, policy, self.manifest_raw, frozen)
        changed = copy.deepcopy(request)
        changed["extra"] = 0
        with self.assertRaises(ValueError):
            m.admit_request(changed, policy, self.manifest_raw, frozen)

    def test_bridge_preserves_full_linked_image_and_actual_entry_offset(self):
        from experiments.hia_compiler_modules_v5_install.generate_bridge import template, MAGIC
        image = bytes(range(256)) * 4
        packet, adapted = m.bridge_relation(image, 600)
        prefix, holes = template()
        self.assertEqual(struct.unpack("<4Q", packet[:32]), (MAGIC, len(image), 600, 0))
        self.assertEqual(packet[32:], image)
        self.assertEqual(adapted[99:], image)
        displacement = struct.unpack_from("<i", adapted, holes["call_displacement"])[0]
        self.assertEqual(holes["call_displacement"] + 4 + displacement, 99 + 600)
        expected = bytearray(prefix)
        struct.pack_into("<i", expected, holes["call_displacement"], displacement)
        self.assertEqual(adapted[:99], expected)
        for entry in (True, -1, 255, len(image) - 12):
            with self.subTest(entry=entry), self.assertRaises(ValueError):
                m.bridge_relation(image, entry)
        for raw in (b"", bytes((1 << 20) - 98), bytes(1 << 20)):
            with self.assertRaises(ValueError):
                m.bridge_relation(raw, 256)

    def test_current_owner_sources_are_exact_members_and_whole_authority_stays_false(self):
        for role, row in policy.OWNER_ROLES.items():
            source = m.admission.capture(m.ROOT, row[0], self.baseline["core_files"][row[0]])
            self.assertEqual(m.digest(source), row[1], role)
        self.assertEqual(set(m.owner_rows(policy)), {"graph", "frontend", "object", "linker"})
        self.assertEqual(len(m.current.FALSE_BOUNDARIES), 7)
        self.assertNotIn("cold_qualified", self.request()[0])

    def test_original_evidence_is_rechecked_after_later_component_calls(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            folder = root / 'agent_schema'
            folder.mkdir()
            (folder / 'original-output.bin').write_bytes(b'original')
            records = {'agent_schema': {'passed': True, 'evidence_members': m.evidence_snapshot(folder)}}
            m.recheck_components(root, records)
            (folder / 'original-output.bin').write_bytes(b'changed')
            with self.assertRaises(ValueError):
                m.recheck_components(root, records)
            (folder / 'original-output.bin').write_bytes(b'original')
            (folder / 'unexpected.bin').write_bytes(b'new')
            with self.assertRaises(ValueError):
                m.recheck_components(root, records)

    def test_isolated_owner_bootstrap_binds_actual_package_initializers(self):
        code = '''import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from experiments.hia_native_worker_read_recovery_v1 import schema_modules as m
baseline, _ = m.current.load_manifest()
frozen = m.extensions()
with tempfile.TemporaryDirectory() as directory:
    m.dependencies(Path(directory))
    loaded = m.current_imports(baseline, frozen)
    packages = ("experiments/hia_native_worker_read_recovery_v1/__init__.py",
                "experiments/hia_native_worker_release_recovery_v1/__init__.py")
    refusals = []
    for path in packages:
        assert loaded[path] == frozen[path]
        for mode in ("missing", "changed"):
            changed = dict(frozen)
            if mode == "missing":
                del changed[path]
            else:
                changed[path] = {"bytes": frozen[path]["bytes"], "sha256": "0" * 64}
            try:
                m.current_imports(baseline, changed)
            except m.admission.SourceRefused:
                refusals.append([path, mode])
            else:
                raise AssertionError("unbound package initializer accepted")
    print(json.dumps({"packages": {p: loaded[p] for p in packages}, "refusals": refusals}))
'''
        completed = subprocess.run([sys.executable, "-I", "-B", "-c", code, str(m.ROOT)],
                                   capture_output=True, check=True, timeout=10)
        self.assertEqual(completed.stderr, b"")
        result = json.loads(completed.stdout)
        self.assertEqual(len(result["packages"]), 2)
        self.assertEqual(len(result["refusals"]), 4)
        for path, pin in result["packages"].items():
            self.assertEqual(pin, m.extensions()[path])

if __name__ == "__main__":
    unittest.main()
