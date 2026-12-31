"""Real Agent roundtrips with the removed frontend and foreign backends absent."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CHILD = r'''
import importlib.abc, json, sys
blocked = {
    'hepta.backend', 'hepta.pipeline', 'hepta.protocol', 'hepta.lexer',
    'hepta.parser', 'hepta.checker', 'hepta.modules', 'hepta.packages',
    'hepta.c_backend', 'hepta.llvm_owned_backend', 'hepta.hia_program_source',
    'hepta.hia_program_llvm', 'hepta.hia_rust_crosscheck',
}
class NoFrozenFrontend(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname in blocked:
            raise AssertionError('removed or foreign dependency: ' + fullname)
sys.meta_path.insert(0, NoFrozenFrontend())
from hepta.cli import hia_main
args = json.loads(sys.argv[1])
try:
    result = hia_main(args)
finally:
    assert not blocked.intersection(sys.modules), blocked.intersection(sys.modules)
raise SystemExit(result)
'''


def fixture():
    def value(name):
        return {"name": name, "type": "u32"}
    return {"schema": "hepta.hia.program.v8", "module": "agent_entry", "functions": [
        {"name": "calculate", "params": [value("x")], "returns": ["u32"],
         "effects": [], "entry": "entry", "blocks": [
             {"id": "entry", "params": [value("x")], "ops": [
                 {"op": "const", "args": [], "out": [value("one")], "attrs": {"value": 1}},
                 {"op": "int.add.wrap", "args": ["x", "one"], "out": [value("y")], "attrs": {}}],
              "term": {"op": "ret", "values": ["y"]}}]},
        {"name": "caller", "params": [value("input")], "returns": ["u32"],
         "effects": [], "entry": "entry", "blocks": [
             {"id": "entry", "params": [value("input")], "ops": [
                 {"op": "call", "args": ["input"], "out": [value("answer")],
                  "attrs": {"function": "calculate"}}],
              "term": {"op": "ret", "values": ["answer"]}}]},
    ]}


class AgentEntryTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-agent-entry-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = self.root / "program.hepta"
        self.source.write_text(json.dumps(fixture()))

    def invoke(self, *args, compat=False):
        # The object builder cannot accidentally find rustc/clang/ld via PATH.
        environment = {k: v for k, v in os.environ.items()
                       if not k.startswith("HEPTA_") and k != "PYTHONPATH"}
        environment.update(PATH="", PYTHONDONTWRITEBYTECODE="1")
        return subprocess.run([sys.executable, "-B", "-c", CHILD,
                               json.dumps(list(map(str, args))), "compat" if compat else "agent"],
                              cwd=ROOT, env=environment, capture_output=True, text=True, timeout=30)

    def accepted(self, *args, compat=False):
        result = self.invoke(*args, compat=compat)
        self.assertEqual(result.returncode, 0, (result.stdout, result.stderr))
        return json.loads(result.stdout)

    def query(self):
        target = self.root / "query.json"
        self.accepted("edit-query", self.source, "--function", "calculate", "--block", "entry",
                      "--value", "y", "--fields", "op", "-o", target)
        return target

    def test_capabilities_help_and_verify_do_not_load_frozen_frontend(self):
        result = self.accepted("capabilities")
        self.assertFalse(result["native_only_delivery_qualified"])
        self.assertFalse(result["high_level_source_required"])
        self.assertEqual(result["implementation"], "python_host_bridge")
        help_result = self.invoke("--help")
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        self.assertNotIn("import-executable", help_result.stdout)
        self.assertNotIn("lower", help_result.stdout)
        version = self.invoke("--version")
        self.assertEqual(version.returncode, 0, version.stderr)
        self.assertTrue(version.stdout.startswith("hia "))
        self.assertTrue(self.accepted("verify", self.source)["ok"])
        self.assertTrue(self.accepted("verify", self.source, compat=True)["ok"])
        self.accepted("catalog", "--schema", "hepta.hia.program.v8")

    def test_assembly_roundtrip_uses_only_core(self):
        from hepta.hia_agent_assembly import render_assembly
        assembly = self.root / "program.hepta"
        assembly.write_text(render_assembly(fixture()))
        self.assertTrue(self.accepted("check-assembly", assembly)["accepted"])
        imported = self.root / "imported.hepta"
        self.accepted("import-assembly", assembly, "-o", imported)
        self.assertTrue(self.accepted("verify", imported)["ok"])
        self.accepted("inspect", imported)

    def test_assembly_and_json_match_through_ordinary_cli_actions(self):
        from hepta.hia_agent_assembly import render_assembly
        # Deliberately misleading suffixes: only the explicit wire header may
        # select assembly. Both paths must admit the same complete Core.
        assembly = self.root / "assembly.json"
        assembly.write_bytes(b"\r\n\t" + render_assembly(fixture()).encode())
        for action in ("verify", "inspect", "normalize"):
            with self.subTest(action=action):
                self.assertEqual(self.accepted(action, assembly),
                                 self.accepted(action, self.source))
        rendered = self.invoke("render-assembly", assembly)
        expected = self.invoke("render-assembly", self.source)
        self.assertEqual((rendered.returncode, rendered.stdout, rendered.stderr),
                         (0, expected.stdout, expected.stderr))
        self.assertEqual(expected.returncode, 0)
        outputs = [self.root / "assembly.o", self.root / "json.o"]
        reports = [self.accepted("build", path, "-o", output)
                   for path, output in zip((assembly, self.source), outputs)]
        self.assertEqual(outputs[0].read_bytes(), outputs[1].read_bytes())
        self.assertEqual(reports[0]["core_sha256"], reports[1]["core_sha256"])
        self.assertTrue(reports[0]["claims"]["direct_machine_code"])
        self.assertFalse(reports[0]["claims"]["external_linker_used"])
        arguments = ("--function", "calculate", "--block", "entry",
                     "--value", "y", "--fields", "op")
        self.assertEqual(self.accepted("edit-query", assembly, *arguments),
                         self.accepted("edit-query", self.source, *arguments))

    def test_assembly_admission_rejects_unknown_versions_and_invalid_core(self):
        from hepta.hia_agent_assembly import diagnose_assembly, render_assembly
        text = render_assembly(fixture())
        source = self.root / "invalid.json"
        output = self.root / "invalid.o"
        cases = (
            (text.replace("hia-asm.v1", "hia-asm.v999", 1), "E_HIA_ASSEMBLY", "syntax", 1, 1),
            (text.replace("int.add.wrap(x,one)", "int.add.wrap(x,missing)", 1),
             "E_HIA_SSA", "core_verification", 5, 3),
            (text.replace('{"value":1}', '{"value":4294967296}', 1),
             "E_HIA_TYPE", "core_verification", 4, 3),
        )
        for changed, code, phase, line, column in cases:
            with self.subTest(source=changed):
                self.assertNotEqual(changed, text)
                source.write_text(changed)
                result = self.invoke("build", source, "-o", output)
                self.assertEqual(result.returncode, 2, (result.stdout, result.stderr))
                report = json.loads(result.stdout)
                self.assertFalse(report["ok"])
                diagnostic = report["diagnostics"][0]
                self.assertEqual(diagnostic["code"], code)
                self.assertEqual(diagnostic["phase"], phase)
                self.assertEqual((diagnostic["line"], diagnostic["column"]), (line, column))
                self.assertEqual(diagnostic["source_name"], str(source))
                self.assertEqual(diagnostic, diagnose_assembly(changed, source_name=str(source))["diagnostic"])
                self.assertFalse(output.exists())

    def test_local_edit_executes_changed_result_and_preserves_caller(self):
        from hepta.hia_program_runtime import execute_program
        query = self.query()
        response, target = self.root / "response.json", self.root / "changed.hepta"
        response.write_text('{"op":"int.sub.wrap"}')
        report = self.accepted("edit-apply", self.source, "--query", query,
                               "--response", response, "-o", target)
        self.assertTrue(report["edit_query"]["entire_module_reverified"])
        self.assertEqual(execute_program(self.source.read_bytes(), "caller", [9])["result"], 10)
        self.assertEqual(execute_program(target.read_bytes(), "caller", [9])["result"], 8)
        revised = json.loads(target.read_bytes())
        self.assertEqual(revised["functions"][1], fixture()["functions"][1])
        original = target.read_bytes()
        self.assertNotEqual(self.invoke("edit-apply", self.source, "--query", query,
                                       "--response", response, "-o", target).returncode, 0)
        self.assertEqual(target.read_bytes(), original)

    def test_stale_and_invalid_edits_publish_nothing(self):
        query = self.query()
        response, target = self.root / "response.json", self.root / "forbidden.hepta"
        response.write_text('{"op":"owner.drop"}')
        result = self.invoke("edit-apply", self.source, "--query", query,
                             "--response", response, "-o", target)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(target.exists())
        response.write_text('{"op":"int.sub.wrap"}')
        changed = fixture()
        changed["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = 2
        self.source.write_text(json.dumps(changed))
        result = self.invoke("edit-apply", self.source, "--query", query,
                             "--response", response, "-o", target)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(target.exists())

    def test_real_native_object_without_external_compiler_or_fallback(self):
        from hepta.object_symbols import inspect_object_symbols
        target = self.root / "program.o"
        self.accepted("build", self.source, "-o", target)
        self.assertEqual(target.read_bytes()[:4], b"\x7fELF")
        self.assertIn("calculate", inspect_object_symbols(target.read_bytes(), "ELF64", 62)["defined"])
        original = target.read_bytes()
        self.assertNotEqual(self.invoke("build", self.source, "-o", target).returncode, 0)
        self.assertEqual(target.read_bytes(), original)
        self.assertFalse(list(self.root.glob(".hia-direct-*")))

    def test_source_routes_and_foreign_backend_switches_refuse_before_output(self):
        target = self.root / "forbidden.o"
        for args in (("lower", self.source), ("run", self.source),
                     ("build", self.source, "--backend", "llvm", "-o", target),
                     ("build", self.source, "--kind", "shared", "-o", target),
                     ("verify", self.source, "--rust-shadow-bin", "/absent")):
            with self.subTest(args=args):
                self.assertEqual(self.invoke(*args).returncode, 2)
                self.assertFalse(target.exists())


class ExplicitMigrationEntryTests(unittest.TestCase):
    """All entries select a declared adapter; admission is not equivalence."""

    setUp = AgentEntryTests.setUp
    invoke = AgentEntryTests.invoke
    accepted = AgentEntryTests.accepted

    def cases(self):
        from hepta.hia_core_upgrade import upgrade_core_to_v6, upgrade_core_to_v7, import_legacy_composite_v2
        from hepta.hia_schema import SCHEMA_V2, SCHEMA_V6, SCHEMA_V7
        from tests.test_hia_core_upgrade import owned
        from tests.test_hia_program_composite import stored_loan_program
        nominal = stored_loan_program()
        nominal["schema"] = SCHEMA_V2
        return (
            ("upgrade_core_to_v6", SCHEMA_V6, owned(), upgrade_core_to_v6),
            ("upgrade_core_to_v7", SCHEMA_V7, owned(), upgrade_core_to_v7),
            ("import_legacy_composite_v2", SCHEMA_V6, nominal, import_legacy_composite_v2),
        )

    def sdk(self):
        from hepta import hia_core_api
        function = getattr(hia_core_api, "migrate_core", None)
        self.assertTrue(callable(function), "ordinary SDK has no explicit migration entry")
        return function

    def raw(self, document):
        return ("  " + json.dumps(document, indent=2) + "\n").encode()

    def service(self):
        from hepta.hia_agent_service import HIAAgentService
        from tools.hia_agent_native_qualification import Session, ToolClient, exhaustive_u8_workload
        service = HIAAgentService(self.root / "agent-state", artifact_roots=(self.root,))
        self.addCleanup(service.close)
        session = Session(ToolClient(service.call), prefix=self._testMethodName)
        session.freeze(exhaustive_u8_workload())
        return service, session

    def change(self, source, adapter, target, profile=None):
        return {"kind": "migrate", "source": source, "adapter": adapter,
                "target_core_schema": target, "legacy_profile": profile}

    def check_receipt(self, result, raw, expected, adapter, target, original):
        from hashlib import sha256
        self.assertEqual(result["schema"], "hepta.hia.explicit-migration.v1")
        self.assertEqual(result["selection"]["adapter"], adapter)
        self.assertEqual(result["selection"]["target_core_schema"], target)
        self.assertEqual(result["source"]["input_sha256"], sha256(raw).hexdigest())
        self.assertEqual(result["source"]["input_representation"], "submitted-utf8")
        self.assertEqual(result["source"]["adapter_source_input_sha256"], original["source_input_sha256"])
        self.assertEqual(result["target"]["core_schema"], target)
        self.assertEqual(result["target"]["core_sha256"], expected.sha256)
        self.assertEqual(result["adapter_relation"],
                         {"status": "checked_by_original_adapter", "receipt": original})
        self.assertEqual(result["behavior_relation"]["status"], "unknown")
        self.assertFalse(result["behavior_relation"]["behavior_equivalence_proved"])
        self.assertEqual(result["behavior_relation"]["profile"],
                         "hia.migration.scalar-straight-line.v1-v7.v1")
        self.assertFalse(any(result["behavior_relation"]["claims"].values()))
        self.assertTrue(result["admission"]["source_reverified"])
        self.assertTrue(result["admission"]["target_reverified"])
        self.assertFalse(result["claims"]["execution_authority_granted"])
        self.assertFalse(result["claims"]["whole_language_soundness_proved"])


    def effect_snapshot(self, service):
        """Observe selected generations, leases and native accounting directly."""
        return {
            table: tuple(tuple(row) for row in service.store.db.execute(query))
            for table, query in (
                ("slots", "SELECT * FROM slots ORDER BY name"),
                ("versions", "SELECT * FROM versions ORDER BY slot,generation"),
                ("leases", "SELECT * FROM leases ORDER BY id"),
                ("execution_budgets", "SELECT * FROM execution_budgets ORDER BY context_id"),
            )
        }

    def assert_original_request_binding(self, service, request, response):
        from hepta.hia_agent_store import digest
        expected = digest({"tool": "hia_candidate", "arguments": request})
        key = digest({"tool": "hia_candidate", "key": request["request_key"]})
        row = service.store.db.execute("SELECT * FROM requests WHERE key=?", (key,)).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row["digest"], expected)
        self.assertEqual(row["tool"], "hia_candidate")
        self.assertEqual(row["state"], "completed")
        self.assertEqual(json.loads(row["response"]), response)

    def test_sdk_migration_receipts_keep_original_adapter_relation(self):
        migrate = self.sdk()
        for adapter, target, document, original in self.cases():
            with self.subTest(adapter=adapter):
                raw = self.raw(document)
                expected, receipt = original(raw)
                actual, report = migrate(raw, adapter=adapter, target_core_schema=target)
                self.assertEqual(actual.canonical_bytes, expected.canonical_bytes)
                self.check_receipt(report, raw, expected, adapter, target, receipt)
                self.assertEqual(report["selection"]["legacy_profile"], None)

    def test_cli_migration_matches_all_three_original_adapters(self):
        for adapter, target, document, original in self.cases():
            with self.subTest(adapter=adapter):
                raw = self.raw(document)
                self.source.write_bytes(raw)
                expected, receipt = original(raw)
                result = self.accepted("migrate", self.source, "--adapter", adapter,
                                       "--target-core-schema", target)
                self.assertEqual(result["program"], expected.as_dict())
                self.check_receipt(result, raw, expected, adapter, target, receipt)

    def test_mcp_migration_matches_all_three_original_adapters(self):
        service, session = self.service()
        for adapter, target, document, original in self.cases():
            with self.subTest(adapter=adapter):
                raw = self.raw(document)
                source = session.artifact(raw.decode())
                expected, receipt = original(raw)
                request = session.arguments(change=self.change(source, adapter, target))
                response = service.call("hia_candidate", request)
                self.assertEqual(response["status"], "completed", response)
                value = response["result"]
                self.assertEqual(session.read(value["candidate"]), expected.canonical_bytes)
                report = session.read_json(value["diagnostics"])
                self.assertEqual(report["source_artifact"], source)
                self.check_receipt(report["migration"], raw, expected, adapter, target, receipt)
                self.assertFalse(value["behavior_equivalence_proved"])
                self.assertFalse(value["adopted"])
                self.assertEqual(report["source_mapping"]["status"], "unavailable")

    def test_migration_registry_and_catalog_share_closed_selectors(self):
        from copy import deepcopy
        from jsonschema import Draft202012Validator
        from hepta.hia_agent_contract import catalog
        from hepta.hia_language_registry import language_registry
        from hepta import hia_core_upgrade
        declaration = getattr(hia_core_upgrade, "migration_declaration", None)
        self.assertTrue(callable(declaration))
        value = declaration()
        self.assertEqual(language_registry()["migrations"], value)
        capabilities = self.accepted("capabilities")
        self.assertEqual(capabilities["language_registry"]["migrations"], value)
        self.assertIn("migrate", capabilities["hosted_additional_actions"])
        self.assertEqual(value["entrypoints"]["native_cli"]["supported"], False)
        help_result = self.invoke("migrate", "--help")
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        for option in ("--adapter", "--target-core-schema", "--legacy-profile", "--output"):
            self.assertIn(option, help_result.stdout)
        actual, _ = catalog()
        self.assertEqual(len(actual["tools"]), 12)
        schema = next(tool for tool in actual["tools"]
                      if tool["name"] == "hia_candidate")["inputSchema"]["properties"]["change"]
        reference = {"id": "fixture", "sha256": "a" * 64, "uri": "hia://artifacts/fixture"}
        accepted = []
        for row in value["adapters"]:
            changed = self.change(reference, row["adapter"], row["target_core_schema"])
            Draft202012Validator(schema).validate(changed)
            accepted.append(row["adapter"])
            invalid = deepcopy(changed)
            invalid["target_core_schema"] = "hepta.hia.program.v999"
            self.assertFalse(Draft202012Validator(schema).is_valid(invalid))
            invalid = deepcopy(changed)
            invalid["behavior_equivalence_proved"] = True
            self.assertFalse(Draft202012Validator(schema).is_valid(invalid))
        self.assertEqual(accepted, [row[0] for row in self.cases()] + ["upgrade_core_v8_to_v9"])
        value["adapters"][0]["target_core_schema"] = "forged"
        self.assertNotEqual(value, declaration())

    def test_ambiguous_v2_requires_the_explicit_primitive_profile(self):
        from hepta.hia_program import HIAProgramRejected
        from hepta.hia_schema import SCHEMA_V2, SCHEMA_V7, PROFILE_V2
        from tests.test_hia_core_upgrade import scalar
        raw = self.raw(scalar(SCHEMA_V2))
        migrate = self.sdk()
        with self.assertRaisesRegex(HIAProgramRejected, "E_HIA_VERSION_COLLISION"):
            migrate(raw, adapter="upgrade_core_to_v7", target_core_schema=SCHEMA_V7)
        expected, _ = migrate(raw, adapter="upgrade_core_to_v7",
                              target_core_schema=SCHEMA_V7, legacy_profile=PROFILE_V2)
        self.source.write_bytes(raw)
        target = self.root / "no" / "unpublished.json"
        refusal = self.invoke("migrate", self.source, "--adapter", "upgrade_core_to_v7",
                              "--target-core-schema", SCHEMA_V7, "--output", target)
        self.assertEqual(refusal.returncode, 2, refusal)
        self.assertFalse(target.parent.exists())
        value = self.accepted("migrate", self.source, "--adapter", "upgrade_core_to_v7",
                              "--target-core-schema", SCHEMA_V7, "--legacy-profile", PROFILE_V2)
        self.assertEqual(value["program"], expected.as_dict())
        service, session = self.service()
        source = session.artifact(raw.decode())
        effects = self.effect_snapshot(service)
        before = tuple(service.store.db.execute("SELECT * FROM artifacts WHERE kind IN ('core','candidate-diagnostics') ORDER BY id"))
        rejected = service.call("hia_candidate", session.arguments(change=self.change(
            source, "upgrade_core_to_v7", SCHEMA_V7)))
        self.assertEqual(rejected["status"], "rejected", rejected)
        self.assertEqual(rejected["error"]["code"], "E_HIA_VERSION_COLLISION")
        self.assertEqual(before, tuple(service.store.db.execute("SELECT * FROM artifacts WHERE kind IN ('core','candidate-diagnostics') ORDER BY id")))
        self.assertEqual(self.effect_snapshot(service), effects)
        completed = service.call("hia_candidate", session.arguments(change=self.change(
            source, "upgrade_core_to_v7", SCHEMA_V7, PROFILE_V2)))
        self.assertEqual(completed["status"], "completed", completed)
        self.assertEqual(session.read(completed["result"]["candidate"]), expected.canonical_bytes)
        self.assertEqual(self.effect_snapshot(service), effects)

    def test_refusals_publish_no_candidate_and_keep_request_binding(self):
        from copy import deepcopy
        service, session = self.service()
        adapter, target, document, _ = self.cases()[0]
        source = session.artifact(self.raw(document).decode())
        base = self.change(source, adapter, target)
        rejected_changes = []
        for key, value in (("adapter", "automatic"), ("target_core_schema", "hepta.hia.program.v9"),
                           ("legacy_profile", "trust-me")):
            changed = deepcopy(base)
            changed[key] = value
            rejected_changes.append(changed)
        changed = deepcopy(base)
        changed["source"]["sha256"] = "0" * 64
        rejected_changes.append(changed)
        for changed in rejected_changes:
            with self.subTest(change=changed):
                request = session.arguments(change=changed)
                effects = self.effect_snapshot(service)
                before = tuple(service.store.db.execute("SELECT * FROM artifacts ORDER BY id"))
                result = service.call("hia_candidate", request)
                self.assertEqual(result["status"], "rejected", result)
                self.assertEqual(before, tuple(service.store.db.execute("SELECT * FROM artifacts ORDER BY id")))
                self.assertEqual(self.effect_snapshot(service), effects)
                self.assert_original_request_binding(service, request, result)
                self.assertEqual(service.call("hia_candidate", request), result)
                different = deepcopy(request)
                different["change"] = base
                self.assertEqual(service.call("hia_candidate", different)["error"]["code"],
                                 "E_HIA_REQUEST_CONFLICT")
                self.assert_original_request_binding(service, request, result)
                self.assertEqual(self.effect_snapshot(service), effects)

    def test_invalid_ownership_effects_and_integer_operations_are_not_upgraded(self):
        from copy import deepcopy
        from hepta.hia_program import HIAProgramRejected
        from hepta.hia_program_runtime import execute_program
        from hepta.hia_schema import SCHEMA_V7
        from tests.test_hia_core_upgrade import owned, scalar
        migrate = self.sdk()
        invalid = []
        missing_drop = owned()
        missing_drop["functions"][0]["blocks"][0]["ops"].pop()
        invalid.append(missing_drop)
        missing_effects = owned()
        missing_effects["functions"][0]["effects"] = []
        invalid.append(missing_effects)
        implicit_overflow = scalar()
        implicit_overflow["functions"][0]["blocks"][0]["ops"][0]["op"] = "int.add"
        invalid.append(implicit_overflow)
        forged = scalar()
        forged["proof"] = True
        invalid.append(forged)
        for document in invalid:
            with self.subTest(document=document):
                with self.assertRaises(HIAProgramRejected):
                    migrate(document, adapter="upgrade_core_to_v7", target_core_schema=SCHEMA_V7)
        for source, name, values in ((owned(), "use_owner", [37]),
                                      (scalar(), "compute", [2**31 - 1, 1])):
            original = deepcopy(source)
            revised, report = migrate(source, adapter="upgrade_core_to_v7",
                                      target_core_schema=SCHEMA_V7)
            self.assertEqual(source, original)
            before = execute_program(source, name, values)
            after = execute_program(revised, name, values)
            self.assertEqual(before["result"], after["result"])
            chain_counters = {"chains_created", "chains_consumed", "chain_nodes_created",
                              "chain_nodes_dropped", "live_chain_nodes", "live_chains"}
            self.assertEqual(set(after["resources"]), set(before["resources"]) | chain_counters)
            self.assertEqual({key: after["resources"][key] for key in before["resources"]},
                             before["resources"])
            self.assertEqual({key: after["resources"][key] for key in chain_counters},
                             dict.fromkeys(chain_counters, 0))
            from hashlib import sha256
            canonical_input = json.dumps(original, sort_keys=True, separators=(",", ":"),
                                         ensure_ascii=False, allow_nan=False).encode()
            self.assertEqual(report["source"]["input_sha256"], sha256(canonical_input).hexdigest())
            self.assertEqual(report["source"]["input_representation"], "detached-canonical-json")
            self.assertEqual(report["behavior_relation"]["behavior_equivalence_proved"],
                             name == "compute")
            self.assertEqual(report["behavior_relation"]["status"],
                             "verified" if name == "compute" else "unknown")
            report["selection"]["adapter"] = "forged"
            again, receipt = migrate(source, adapter="upgrade_core_to_v7",
                                     target_core_schema=SCHEMA_V7)
            self.assertEqual(again.canonical_bytes, revised.canonical_bytes)
            self.assertEqual(receipt["selection"]["adapter"], "upgrade_core_to_v7")

    def test_cli_migration_publication_is_no_replace(self):
        from hepta.hia_program import verify_program
        adapter, target, document, original = self.cases()[1]
        self.source.write_bytes(self.raw(document))
        destination = self.root / "migrated.json"
        result = self.accepted("migrate", self.source, "--adapter", adapter,
                              "--target-core-schema", target, "--output", destination)
        expected, _ = original(self.source.read_bytes())
        self.assertEqual(verify_program(destination.read_bytes()).canonical_bytes, expected.canonical_bytes)
        self.assertIn("publication", result)
        saved = destination.read_bytes()
        refused = self.invoke("migrate", self.source, "--adapter", adapter,
                              "--target-core-schema", target, "--output", destination)
        self.assertEqual(refused.returncode, 2)
        self.assertEqual(destination.read_bytes(), saved)

    def test_mcp_replay_is_bound_to_source_selector_and_target(self):
        from copy import deepcopy
        service, session = self.service()
        adapter, target, document, original = self.cases()[0]
        source = session.artifact(self.raw(document).decode())
        request = session.arguments(change=self.change(source, adapter, target))
        effects = self.effect_snapshot(service)
        response = service.call("hia_candidate", request)
        self.assertEqual(response["status"], "completed", response)
        self.assert_original_request_binding(service, request, response)
        self.assertEqual(self.effect_snapshot(service), effects)
        artifacts = tuple(service.store.db.execute("SELECT * FROM artifacts ORDER BY id"))
        self.assertEqual(service.call("hia_candidate", deepcopy(request)), response)
        self.assertEqual(artifacts, tuple(service.store.db.execute("SELECT * FROM artifacts ORDER BY id")))
        for field, value in (("adapter", "upgrade_core_to_v7"),
                             ("target_core_schema", "hepta.hia.program.v7"),
                             ("legacy_profile", "closed-ssa-integer-byte-resources-bulk-64-v2")):
            changed = deepcopy(request)
            changed["change"][field] = value
            self.assertEqual(service.call("hia_candidate", changed)["error"]["code"],
                             "E_HIA_REQUEST_CONFLICT")
        changed = deepcopy(request)
        changed["change"]["source"] = {**source, "sha256": "0" * 64}
        self.assertEqual(service.call("hia_candidate", changed)["error"]["code"],
                         "E_HIA_REQUEST_CONFLICT")
        self.assert_original_request_binding(service, request, response)
        self.assertEqual(self.effect_snapshot(service), effects)
        expected, _ = original(self.raw(document))
        self.assertEqual(session.read(response["result"]["candidate"]), expected.canonical_bytes)

    def test_migration_preserves_original_source_diagnostics(self):
        from hepta.hia_program import HIAProgramRejected
        from hepta.hia_schema import SCHEMA_V7
        from tests.test_hia_core_upgrade import scalar
        document = scalar()
        document["functions"][0]["blocks"][0]["ops"][0]["args"][1] = "missing"
        raw = self.raw(document)
        with self.assertRaises(HIAProgramRejected) as caught:
            self.sdk()(raw, adapter="upgrade_core_to_v7", target_core_schema=SCHEMA_V7,
                       source_name="original-source.json")
        self.assertEqual(caught.exception.code, "E_HIA_SSA")
        self.source.write_bytes(raw)
        response = self.invoke("migrate", self.source, "--adapter", "upgrade_core_to_v7",
                               "--target-core-schema", SCHEMA_V7)
        self.assertEqual(response.returncode, 2)
        diagnostic = json.loads(response.stdout)["diagnostics"][0]
        self.assertEqual(diagnostic["code"], caught.exception.code)
        self.assertEqual(diagnostic["source_name"], str(self.source))
        self.assertGreater(diagnostic["line"], 0)


    def test_wire_identity_and_non_ascii_refusal_remain_original_requests(self):
        from copy import deepcopy
        from hashlib import sha256
        from hepta.hia_agent_store import digest
        from hepta.hia_program import HIAProgramRejected
        service, session = self.service()
        adapter, target, document, original = self.cases()[0]
        wires = (
            self.raw(document),
            (json.dumps(document, sort_keys=True, separators=(",", ":")) + "\n\n").encode(),
            (json.dumps(dict(reversed(tuple(document.items()))), indent=1)
             .replace("\n", "\r\n") + "\r\n").encode(),
        )
        self.assertEqual(len({sha256(raw).hexdigest() for raw in wires}), 3)
        expected, original_receipt = original(wires[0])
        first_request = first_response = None
        request_digests = set()
        effects = self.effect_snapshot(service)
        for raw in wires:
            with self.subTest(raw_sha256=sha256(raw).hexdigest()):
                for submitted in (raw, raw.decode("utf-8")):
                    program, receipt = self.sdk()(submitted, adapter=adapter, target_core_schema=target)
                    self.assertEqual(program.canonical_bytes, expected.canonical_bytes)
                    self.check_receipt(receipt, raw, expected, adapter, target, original_receipt)
                    self.assertNotEqual(receipt["source"]["input_sha256"],
                                        receipt["source"]["adapter_source_input_sha256"])
                self.source.write_bytes(raw)
                cli = self.accepted("migrate", self.source, "--adapter", adapter,
                                    "--target-core-schema", target)
                self.check_receipt(cli, raw, expected, adapter, target, original_receipt)
                source = session.artifact(raw.decode("utf-8"))
                self.assertEqual(source["sha256"], sha256(raw).hexdigest())
                self.assertEqual(session.read(source), raw)
                if first_request is not None:
                    replay = deepcopy(first_request)
                    replay["change"]["source"] = source
                    artifacts = tuple(service.store.db.execute("SELECT * FROM artifacts ORDER BY id"))
                    self.assertEqual(service.call("hia_candidate", replay)["error"]["code"],
                                     "E_HIA_REQUEST_CONFLICT")
                    self.assertEqual(artifacts, tuple(service.store.db.execute(
                        "SELECT * FROM artifacts ORDER BY id")))
                    self.assert_original_request_binding(service, first_request, first_response)
                request = session.arguments(change=self.change(source, adapter, target))
                response = service.call("hia_candidate", request)
                self.assertEqual(response["status"], "completed", response)
                self.assertEqual(session.read(response["result"]["candidate"]), expected.canonical_bytes)
                diagnostic = session.read_json(response["result"]["diagnostics"])
                self.assertEqual(diagnostic["source_artifact"], source)
                self.check_receipt(diagnostic["migration"], raw, expected, adapter, target, original_receipt)
                self.assert_original_request_binding(service, request, response)
                request_digests.add(digest({"tool": "hia_candidate", "arguments": request}))
                if first_request is None:
                    first_request, first_response = deepcopy(request), deepcopy(response)
                self.assertEqual(self.effect_snapshot(service), effects)
        self.assertEqual(len(request_digests), 3)

        # These original Core profiles admit ASCII identifiers only. Actual
        # non-ASCII UTF-8 remains a name refusal, never a new migration grammar;
        # its original wire and request are still retained without replacement.
        non_ascii_document = deepcopy(document)
        non_ascii_document["module"] = "migration_\u00e9"
        non_ascii = (json.dumps(non_ascii_document, ensure_ascii=False, indent=2) + "\n").encode()
        self.assertTrue(any(value >= 128 for value in non_ascii))
        for submitted in (non_ascii, non_ascii.decode("utf-8")):
            with self.assertRaises(HIAProgramRejected) as caught:
                self.sdk()(submitted, adapter=adapter, target_core_schema=target,
                           source_name="original-\u00e9.json")
            self.assertEqual(caught.exception.code, "E_HIA_NAME")
            self.assertEqual(caught.exception.source_sha256, sha256(non_ascii).hexdigest())
            self.assertEqual(caught.exception.source_bytes, len(non_ascii))
        source = session.artifact(non_ascii.decode("utf-8"))
        self.assertEqual(source["sha256"], sha256(non_ascii).hexdigest())
        request = session.arguments(change=self.change(source, adapter, target))
        before = tuple(service.store.db.execute("SELECT * FROM artifacts ORDER BY id"))
        response = service.call("hia_candidate", request)
        self.assertEqual(response["status"], "rejected", response)
        self.assertEqual(response["error"]["code"], "E_HIA_NAME")
        self.assertEqual(before, tuple(service.store.db.execute("SELECT * FROM artifacts ORDER BY id")))
        self.assert_original_request_binding(service, request, response)
        self.assertEqual(self.effect_snapshot(service), effects)
        escaped = session.artifact(json.dumps(non_ascii_document, ensure_ascii=True))
        self.assertNotEqual(escaped["sha256"], source["sha256"])
        replay = deepcopy(request)
        replay["change"]["source"] = escaped
        artifacts = tuple(service.store.db.execute("SELECT * FROM artifacts ORDER BY id"))
        self.assertEqual(service.call("hia_candidate", replay)["error"]["code"],
                         "E_HIA_REQUEST_CONFLICT")
        self.assertEqual(artifacts, tuple(service.store.db.execute("SELECT * FROM artifacts ORDER BY id")))
        self.assert_original_request_binding(service, request, response)
        self.assertEqual(self.effect_snapshot(service), effects)

    def test_operator_native_selection_does_not_fallback_to_hosted_migration(self):
        from unittest.mock import patch
        from hepta.cli import hia_main
        with patch.dict(os.environ, {"HEPTA_HIA_CLI_MANIFEST": str(self.root / "absent.json")}):
            with self.assertRaises((OSError, ValueError)):
                hia_main(["migrate", str(self.source), "--adapter", "upgrade_core_to_v7",
                          "--target-core-schema", "hepta.hia.program.v7"])
        service, session = self.service()
        adapter, target, document, _ = self.cases()[0]
        source = session.artifact(self.raw(document).decode())
        effects = self.effect_snapshot(service)
        before = tuple(service.store.db.execute("SELECT * FROM artifacts ORDER BY id"))
        with patch.dict(os.environ, {"HEPTA_HIA_CORE_PATCH_MANIFEST": str(self.root / "absent.json")}):
            result = service.call("hia_candidate", session.arguments(
                change=self.change(source, adapter, target)))
        self.assertEqual(result["status"], "rejected", result)
        self.assertIn(result["error"]["code"], {"E_HIA_MIGRATION_PROFILE", "E_HIA_IMPLEMENTATION_STALE", "E_HIA_REJECTED"})
        self.assertEqual(before, tuple(service.store.db.execute("SELECT * FROM artifacts ORDER BY id")))
        self.assertEqual(self.effect_snapshot(service), effects)
        from hepta.hia_program import HIAProgramRejected
        with patch.dict(os.environ, {"HEPTA_HIA_CORE_PATCH_MANIFEST": str(self.root / "absent.json")}):
            with self.assertRaisesRegex(HIAProgramRejected, "E_HIA_MIGRATION_PROFILE"):
                self.sdk()(self.raw(document), adapter=adapter, target_core_schema=target)



class MigrationSourceSpanTests(unittest.TestCase):
    """Optional primitive migrations bind each original and canonical token."""

    setUp = AgentEntryTests.setUp
    invoke = AgentEntryTests.invoke
    accepted = AgentEntryTests.accepted
    sdk = ExplicitMigrationEntryTests.sdk
    cases = ExplicitMigrationEntryTests.cases
    raw = ExplicitMigrationEntryTests.raw
    service = ExplicitMigrationEntryTests.service
    change = ExplicitMigrationEntryTests.change
    effect_snapshot = ExplicitMigrationEntryTests.effect_snapshot
    assert_original_request_binding = ExplicitMigrationEntryTests.assert_original_request_binding
    check_receipt = ExplicitMigrationEntryTests.check_receipt

    def source_wire(self):
        from copy import deepcopy
        from tests.test_hia_core_upgrade import owned
        document = owned()
        second = deepcopy(document["functions"][0])
        second["name"] = "use_owner_again"
        document["functions"].append(second)
        # The same SSA identifiers occur in two functions. The original JSON
        # spellings, order and newline widths differ from canonical Core.
        text = json.dumps(dict(reversed(tuple(document.items()))), indent=2)
        text = text.replace('"owner"', '"\\u006fwner"')
        return (" \r\n" + text.replace("\n", "\r\n") + "\r\n").encode("utf-8")

    @staticmethod
    def value_at(document, path):
        for token in path.split("/")[1:]:
            token = token.replace("~1", "/").replace("~0", "~")
            document = document[int(token)] if type(document) is list else document[token]
        return document

    def check_span(self, raw, span, path):
        self.assertEqual(span.get("source_path", span["path"]), path)
        begin, end = span["byte_start"], span["byte_end"]
        self.assertTrue(type(begin) is int and type(end) is int and 0 <= begin < end <= len(raw))
        for offset, line_key, column_key in (
            (begin, "line", "column"), (end, "end_line", "end_column"),
        ):
            prefix = raw[:offset].decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
            self.assertEqual(span[line_key], prefix.count("\n") + 1)
            self.assertEqual(span[column_key], len(prefix.rsplit("\n", 1)[-1]) + 1)
        value = json.loads(raw[begin:end])
        self.assertEqual(value, self.value_at(json.loads(raw), path))
        return value

    def check_mapping(self, mapping, raw, program, adapter, target):
        from hashlib import sha256
        from hepta.hia_program import verify_program
        source = verify_program(raw)
        canonical = program.canonical_bytes
        self.assertEqual(mapping["schema"], "hepta.hia.migration-source-map.v1")
        self.assertEqual(mapping["source_sha256"], sha256(raw).hexdigest())
        self.assertEqual(mapping["source_bytes"], len(raw))
        self.assertEqual(mapping["source_core_sha256"], source.sha256)
        self.assertEqual(mapping["source_core_schema"], source.as_dict()["schema"])
        self.assertEqual(mapping["core_sha256"], program.sha256)
        self.assertEqual(mapping["target_source_sha256"], sha256(canonical).hexdigest())
        self.assertEqual(mapping["target_source_bytes"], len(canonical))
        self.assertEqual(mapping["target_core_schema"], target)
        self.assertEqual(mapping["selection"], {
            "adapter": adapter, "target_core_schema": target, "legacy_profile": None,
        })
        self.assertFalse(mapping["mapping_grants_admission"])
        self.assertFalse(mapping["behavior_equivalence_proved"])
        self.assertFalse(mapping["coverage"]["full_json_token_coverage"])
        schema = mapping["schema_origin"]
        self.assertEqual(schema["origin"], "explicit_adapter_target")
        self.assertFalse(schema["target_token_copied_from_source"])
        self.assertEqual(self.check_span(raw, schema["source_span"], "/schema"),
                         source.as_dict()["schema"])
        self.assertEqual(self.check_span(canonical, schema["target_span"], "/schema"), target)
        self.assertEqual(schema["operation"], "schema_rewrite")
        nodes = mapping["nodes"]
        self.assertTrue(nodes)
        self.assertEqual(len({(row["path"], row["kind"]) for row in nodes}), len(nodes))
        self.assertNotIn("", [row["path"] for row in nodes])
        for row in nodes:
            self.assertEqual(row["relation"], "unchanged_primitive_subtree")
            before = self.check_span(raw, row["source_span"], row["source_path"])
            after = self.check_span(canonical, row["target_span"], row["source_path"])
            self.assertEqual(before, after)
        first = next(row for row in nodes if row["path"] == "/functions/0/blocks/0/ops/2/args/0")
        second = next(row for row in nodes if row["path"] == "/functions/1/blocks/0/ops/2/args/0")
        self.assertEqual(first["value"], second["value"])
        self.assertNotEqual(first["source_span"]["byte_start"], second["source_span"]["byte_start"])
        self.assertEqual(raw[first["source_span"]["byte_start"]:first["source_span"]["byte_end"]],
                         b'"\\u006fwner"')
        self.assertEqual(canonical[first["target_span"]["byte_start"]:first["target_span"]["byte_end"]],
                         b'"owner"')
        loan_ends = [row for row in nodes if row["path"].endswith("/ops/5/args/0")]
        self.assertEqual(len(loan_ends), 2)
        self.assertTrue(all(row["value"] == "writer" for row in loan_ends))

    def mapped(self, raw, adapter, target, source_name="original-\u00e9.json"):
        try:
            return self.sdk()(raw, adapter=adapter, target_core_schema=target,
                              source_name=source_name, source_map=True)
        except TypeError as error:
            self.fail("ordinary SDK lacks optional exact migration source_map: " + str(error))

    def test_sdk_maps_crlf_repeated_ids_and_borrow_positions(self):
        raw = self.source_wire()
        for adapter, target, _, original in self.cases()[:2]:
            with self.subTest(adapter=adapter):
                program, report = self.mapped(raw, adapter, target)
                expected, receipt = original(raw)
                self.assertEqual(program.canonical_bytes, expected.canonical_bytes)
                self.check_receipt(report, raw, expected, adapter, target, receipt)
                self.assertTrue(report["selection"]["source_map"])
                self.assertEqual(report["source_map"]["source_name"], "original-\u00e9.json")
                self.check_mapping(report["source_map"], raw, program, adapter, target)

    def test_cli_maps_same_core_without_schema_offset_guessing(self):
        from hepta.hia_program import verify_program
        raw = self.source_wire()
        adapter, target, _, _ = self.cases()[1]
        self.source.write_bytes(raw)
        value = self.accepted("migrate", self.source, "--adapter", adapter,
                              "--target-core-schema", target, "--source-map")
        expected, report = self.mapped(raw, adapter, target, str(self.source))
        self.assertEqual(value["program"], expected.as_dict())
        self.assertEqual(value["source_map"], report["source_map"])
        self.check_mapping(value["source_map"], raw, verify_program(value["program"]), adapter, target)
        help_result = self.invoke("migrate", "--help")
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        self.assertIn("--source-map", help_result.stdout)

    def test_mcp_maps_complete_pages_and_binds_original_request(self):
        from copy import deepcopy
        service, session = self.service()
        raw = self.source_wire()
        adapter, target, _, _ = self.cases()[1]
        source = session.artifact(raw.decode("utf-8"))
        change = self.change(source, adapter, target)
        change["source_map"] = True
        request = session.arguments(change=change)
        effects = self.effect_snapshot(service)
        response = service.call("hia_candidate", request)
        self.assertEqual(response["status"], "completed", response)
        program, expected = self.mapped(raw, adapter, target, source["uri"])
        self.assertEqual(session.read(response["result"]["candidate"]), program.canonical_bytes)
        diagnostic = session.read_json(response["result"]["diagnostics"])
        self.assertEqual(diagnostic["source_artifact"], source)
        self.assertEqual(diagnostic["source_mapping"]["status"], "exact_primitive_migration")
        self.assertNotIn("source_map", diagnostic["migration"])
        self.assertTrue(diagnostic["migration"]["selection"]["source_map"])
        index = session.read_json(diagnostic["source_map"])
        self.assertEqual(index["schema"], "hepta.hia.migration-source-map-index.v1")
        self.assertTrue(index["complete"])
        nodes = []
        for ref in index["pages"]:
            data = session.read(ref)
            self.assertLessEqual(len(data), 256 * 1024)
            page = json.loads(data)
            self.assertEqual(page["schema"], "hepta.hia.migration-source-map-page.v1")
            self.assertEqual(page["source_sha256"], source["sha256"])
            self.assertEqual(page["core_sha256"], program.sha256)
            nodes.extend(page["nodes"])
        self.assertEqual(index["node_count"], len(nodes))
        rebuilt = {key: value for key, value in index.items()
                   if key not in {"schema", "pages", "node_count", "complete"}}
        rebuilt.update(schema="hepta.hia.migration-source-map.v1", nodes=nodes)
        self.assertEqual(rebuilt, expected["source_map"])
        self.check_mapping(rebuilt, raw, program, adapter, target)
        self.assert_original_request_binding(service, request, response)
        self.assertEqual(service.call("hia_candidate", deepcopy(request)), response)
        artifacts = tuple(service.store.db.execute("SELECT * FROM artifacts ORDER BY id"))
        changed = deepcopy(request)
        changed["change"]["source_map"] = False
        self.assertEqual(service.call("hia_candidate", changed)["error"]["code"],
                         "E_HIA_REQUEST_CONFLICT")
        self.assertEqual(artifacts, tuple(service.store.db.execute("SELECT * FROM artifacts ORDER BY id")))
        self.assertEqual(self.effect_snapshot(service), effects)
        self.assertFalse(response["result"]["behavior_equivalence_proved"])
        self.assertFalse(response["result"]["adopted"])

    def test_unavailable_maps_refuse_before_publication_or_native_fallback(self):
        from copy import deepcopy
        from unittest.mock import patch
        from hepta.hia_program import HIAProgramRejected
        from hepta.hia_schema import COMPOSITE_SCHEMA
        service, session = self.service()
        migrate = self.sdk()
        adapter, target, document, _ = self.cases()[0]
        with self.assertRaisesRegex(HIAProgramRejected, "E_HIA_MIGRATION_MAP_UNSUPPORTED"):
            migrate(document, adapter=adapter, target_core_schema=target, source_map=True)
        for selector, destination, nominal, _ in (self.cases()[2],):
            with self.assertRaisesRegex(HIAProgramRejected, "E_HIA_MIGRATION_MAP_UNSUPPORTED"):
                migrate(self.raw(nominal), adapter=selector, target_core_schema=destination,
                        source_map=True)
        current = deepcopy(self.cases()[2][2])
        current["schema"] = COMPOSITE_SCHEMA
        cases = [(adapter, target, current), self.cases()[2][:3]]
        for selector, destination, document in cases:
            with self.subTest(adapter=selector, source_schema=document["schema"]):
                raw = self.raw(document)
                source = session.artifact(raw.decode())
                change = self.change(source, selector, destination)
                change["source_map"] = True
                request = session.arguments(change=change)
                before = tuple(service.store.db.execute("SELECT * FROM artifacts ORDER BY id"))
                effects = self.effect_snapshot(service)
                result = service.call("hia_candidate", request)
                self.assertEqual(result["status"], "rejected", result)
                self.assertEqual(result["error"]["code"], "E_HIA_MIGRATION_MAP_UNSUPPORTED")
                self.assertEqual(before, tuple(service.store.db.execute("SELECT * FROM artifacts ORDER BY id")))
                self.assertEqual(self.effect_snapshot(service), effects)
                self.assert_original_request_binding(service, request, result)
                self.source.write_bytes(raw)
                output = self.root / "unpublished-map" / "program.json"
                rejected = self.invoke("migrate", self.source, "--adapter", selector,
                                       "--target-core-schema", destination, "--source-map",
                                       "--output", output)
                self.assertEqual(rejected.returncode, 2, rejected)
                self.assertFalse(output.parent.exists())
        raw = self.source_wire()
        with patch.dict(os.environ, {"HEPTA_HIA_JSON_SOURCE_POSITIONS_MANIFEST": str(self.root / "absent.json")}):
            with self.assertRaisesRegex(HIAProgramRejected, "E_HIA_MIGRATION_PROFILE"):
                migrate(raw, adapter=adapter, target_core_schema=target, source_map=True)

    def test_utf8_refusal_positions_bind_original_wire_across_entries(self):
        from hashlib import sha256
        from hepta.hia_core_api import verify_core
        from hepta.hia_diagnostics import program_diagnostic
        from hepta.hia_program import HIAProgramRejected
        document = json.loads(self.source_wire())
        document["functions"][1]["blocks"][0]["ops"][7]["args"][0] = "absent_\u00e9"
        raw = (" \r\n" + json.dumps(document, ensure_ascii=False, indent=2).replace("\n", "\r\n") + "\r\n").encode()
        self.assertTrue(any(byte >= 128 for byte in raw))
        with self.assertRaises(HIAProgramRejected) as original:
            verify_core(raw, source_name=str(self.source))
        expected = program_diagnostic(original.exception)
        self.assertIsNotNone(expected["span"])
        self.assertEqual(expected["source_sha256"], sha256(raw).hexdigest())
        # The original name validator provides a function context here, not
        # an exact offending-argument token. Keep that precise limitation.
        self.assertEqual(expected["code"], "E_HIA_NAME")
        self.assertEqual(expected["span"]["kind"], "function")
        self.assertEqual(expected["span"]["path"], "/functions/1")
        self.assertEqual(expected["span"]["source_path"], "/functions/1/name")
        self.assertEqual(self.check_span(raw, expected["span"], expected["span"]["source_path"]),
                         "use_owner_again")
        self.assertEqual(self.value_at(json.loads(raw), "/functions/1/blocks/0/ops/7/args/0"),
                         "absent_\u00e9")
        adapter, target, _, _ = self.cases()[1]
        with self.assertRaises(HIAProgramRejected) as migrated:
            self.sdk()(raw, adapter=adapter, target_core_schema=target,
                       source_name=str(self.source), source_map=True)
        self.assertEqual(program_diagnostic(migrated.exception), expected)
        self.source.write_bytes(raw)
        result = self.invoke("migrate", self.source, "--adapter", adapter,
                             "--target-core-schema", target, "--source-map")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout)["diagnostics"][0], expected)
        service, session = self.service()
        source = session.artifact(raw.decode("utf-8"))
        change = self.change(source, adapter, target)
        change["source_map"] = True
        request = session.arguments(change=change)
        before = tuple(service.store.db.execute("SELECT * FROM artifacts ORDER BY id"))
        effects = self.effect_snapshot(service)
        rejected = service.call("hia_candidate", request)
        self.assertEqual(rejected["status"], "rejected", rejected)
        self.assertEqual(rejected["error"]["code"], original.exception.code)
        self.assertEqual(before, tuple(service.store.db.execute("SELECT * FROM artifacts ORDER BY id")))
        self.assertEqual(self.effect_snapshot(service), effects)
        self.assert_original_request_binding(service, request, rejected)

    def test_single_declaration_keeps_default_and_closed_map_selection(self):
        from jsonschema import Draft202012Validator
        from hepta.hia_agent_contract import catalog
        from hepta.hia_core_upgrade import migration_declaration
        from hepta.hia_language_registry import language_registry
        from hepta.hia_program import HIAProgramRejected
        declaration = migration_declaration()
        self.assertEqual(language_registry()["migrations"], declaration)
        self.assertFalse(declaration["source_mapping"]["default"])
        self.assertIn("--source-map", declaration["entrypoints"]["cli"]["optional_arguments"])
        self.assertFalse(declaration["entrypoints"]["native_cli"]["supported"])
        expected_mapping = {
            adapter: {
                "supported": supported,
                "source_format": "direct primitive Core JSON in original UTF-8 bytes",
                "nominal_expansion_origins_supported": False,
            }
            for adapter, supported in (
                ("upgrade_core_to_v6", True),
                ("upgrade_core_to_v7", True),
                ("import_legacy_composite_v2", False),
                ("upgrade_core_v8_to_v9", True),
            )
        }
        self.assertEqual([row["adapter"] for row in declaration["adapters"]],
                         list(expected_mapping))
        actual_mapping = {row["adapter"]: row["source_mapping"]
                          for row in declaration["adapters"]}
        # JSON bytes retain the boolean distinction and the complete mapping
        # fields while the separate name check retains order and uniqueness.
        self.assertEqual(json.dumps(actual_mapping, sort_keys=True),
                         json.dumps(expected_mapping, sort_keys=True))
        actual, _ = catalog()
        self.assertEqual(len(actual["tools"]), 12)
        schema = next(tool for tool in actual["tools"] if tool["name"] == "hia_candidate")[
            "inputSchema"]["properties"]["change"]
        raw = self.source_wire()
        adapter, target, _, _ = self.cases()[0]
        reference = {"id": "fixture", "sha256": "a" * 64, "uri": "hia://artifacts/fixture"}
        change = self.change(reference, adapter, target)
        for flag in (False, True):
            change["source_map"] = flag
            Draft202012Validator(schema).validate(change)
        for bad in (0, 1, "true", None, {}):
            change["source_map"] = bad
            self.assertFalse(Draft202012Validator(schema).is_valid(change))
            with self.assertRaisesRegex(HIAProgramRejected, "E_HIA_MIGRATION_SELECTION"):
                self.sdk()(raw, adapter=adapter, target_core_schema=target, source_map=bad)
        program, before = self.sdk()(raw, adapter=adapter, target_core_schema=target)
        same, explicit_false = self.sdk()(raw, adapter=adapter, target_core_schema=target, source_map=False)
        self.assertEqual(program.canonical_bytes, same.canonical_bytes)
        self.assertEqual(before, explicit_false)
        self.assertNotIn("source_map", before)

if __name__ == "__main__":
    unittest.main()
