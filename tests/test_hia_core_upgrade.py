"""Executable HIA lineage can upgrade only without changing instruction meaning."""
from __future__ import annotations

from copy import deepcopy
import unittest

from hepta.hia_core_upgrade import upgrade_core_to_v6, upgrade_core_to_v7
from hepta.hia_schema import SCHEMA_V7, PROFILE_V2
from hepta.hia_program import (
    HIAProgramRejected, SCHEMA, SCHEMA_V2, SCHEMA_V3,
    SCHEMA_V4, SCHEMA_V5, SCHEMA_V6, verify_program,
)
from hepta.hia_program_runtime import execute_program


def scalar(schema=SCHEMA):
    return {"schema": schema, "module": "upgrade_case", "functions": [{
        "name": "compute", "params": [{"name": "a", "type": "i32"},
                                      {"name": "b", "type": "i32"}],
        "returns": ["i32"], "effects": [], "entry": "entry", "blocks": [{
            "id": "entry", "params": [{"name": "a", "type": "i32"},
                                        {"name": "b", "type": "i32"}],
            "ops": [{"op": "int.add.wrap", "args": ["a", "b"],
                     "out": [{"name": "sum", "type": "i32"}], "attrs": {}}],
            "term": {"op": "ret", "values": ["sum"]},
        }],
    }]}


def owned(schema=SCHEMA):
    return {"schema": schema, "module": "owned_case", "functions": [{
        "name": "use_owner", "params": [{"name": "value", "type": "u8"}],
        "returns": ["u8"], "effects": ["alloc", "read", "write", "trap"],
        "entry": "entry", "blocks": [{"id": "entry",
            "params": [{"name": "value", "type": "u8"}],
            "ops": [
                {"op": "const", "args": [], "out": [{"name": "n", "type": "usize"}],
                 "attrs": {"value": 1}},
                {"op": "buffer.new", "args": ["n"],
                 "out": [{"name": "owner", "type": "buffer"}], "attrs": {}},
                {"op": "borrow.mut", "args": ["owner"],
                 "out": [{"name": "writer", "type": "mutbuf"}], "attrs": {}},
                {"op": "const", "args": [], "out": [{"name": "at", "type": "usize"}],
                 "attrs": {"value": 0}},
                {"op": "buffer.store", "args": ["writer", "at", "value"],
                 "out": [], "attrs": {}},
                {"op": "loan.end", "args": ["writer"], "out": [], "attrs": {}},
                {"op": "borrow.read", "args": ["owner"],
                 "out": [{"name": "reader", "type": "readbuf"}], "attrs": {}},
                {"op": "buffer.load", "args": ["reader", "at"],
                 "out": [{"name": "readback", "type": "u8"}], "attrs": {}},
                {"op": "loan.end", "args": ["reader"], "out": [], "attrs": {}},
                {"op": "owner.drop", "args": ["owner"], "out": [], "attrs": {}},
            ],
            "term": {"op": "ret", "values": ["readback"]},
        }],
    }]}


class UpgradeTests(unittest.TestCase):
    def test_explicit_v7_preserves_old_payload_and_v6_does_not_downgrade(self):
        for version in (SCHEMA, SCHEMA_V3, SCHEMA_V4, SCHEMA_V5, SCHEMA_V6, SCHEMA_V7):
            with self.subTest(version=version):
                source = owned(version)
                upgraded, receipt = upgrade_core_to_v7(source)
                self.assertEqual(upgraded.as_dict(), {**source, "schema": SCHEMA_V7})
                self.assertEqual(execute_program(upgraded, "use_owner", [37])["result"], 37)
                self.assertEqual(receipt["target_schema"], SCHEMA_V7)
        with self.assertRaises(HIAProgramRejected):
            upgrade_core_to_v6(upgraded)

    def test_v7_upgrade_preserves_explicit_legacy_selection_requirement(self):
        with self.assertRaisesRegex(HIAProgramRejected, "E_HIA_VERSION_COLLISION"):
            upgrade_core_to_v7(scalar(SCHEMA_V2))
        upgraded, _ = upgrade_core_to_v7(scalar(SCHEMA_V2), legacy_profile=PROFILE_V2)
        self.assertEqual(execute_program(upgraded, "compute", [7, 9])["result"], 16)
        with self.assertRaisesRegex(HIAProgramRejected, "E_HIA_VERSION_COLLISION"):
            upgrade_core_to_v7(upgraded, legacy_profile=PROFILE_V2)

    def test_safe_versions_are_reverified_and_payload_is_identical(self):
        for version in (SCHEMA, SCHEMA_V3, SCHEMA_V4, SCHEMA_V5, SCHEMA_V6):
            with self.subTest(version=version):
                source = scalar(version)
                before = deepcopy(source)
                upgraded, receipt = upgrade_core_to_v6(source)
                self.assertEqual(source, before)
                self.assertEqual(upgraded.as_dict(), {**source, "schema": SCHEMA_V6})
                self.assertTrue(receipt["claims"]["operational_payload_unchanged_excluding_schema"])
                self.assertFalse(receipt["claims"]["llvm_backend_refinement_proved"])
                self.assertEqual(receipt["source_program_sha256"], verify_program(source).sha256)
                for a, b in ((0, 2), (-1, 2), (2**31 - 1, 1)):
                    self.assertEqual(execute_program(source, "compute", [a, b])["result"],
                                     execute_program(upgraded, "compute", [a, b])["result"])

    def test_owner_loan_drop_transition_unmodified(self):
        source = owned()
        upgraded, _ = upgrade_core_to_v6(source)
        before = execute_program(source, "use_owner", [17])
        after = execute_program(upgraded, "use_owner", [17])
        self.assertEqual(before["result"], after["result"])
        self.assertEqual(before["resources"], after["resources"])

    def test_v2_collision_is_rejected_even_for_accepted_local_v2_bytes(self):
        old = scalar(SCHEMA_V2)
        verify_program(old)  # Its current local interpretation is well formed.
        with self.assertRaisesRegex(HIAProgramRejected, "E_HIA_VERSION_COLLISION"):
            upgrade_core_to_v6(old)
        with self.assertRaisesRegex(HIAProgramRejected, "E_HIA_VERSION_COLLISION"):
            upgrade_core_to_v6(verify_program(old))

    def test_unknown_shape_or_forged_safety_claims_fail_closed(self):
        for name, value in (("legacy_profile", "trusted"), ("proof", True)):
            with self.subTest(name=name):
                old = scalar()
                old[name] = value
                with self.assertRaises(HIAProgramRejected):
                    upgrade_core_to_v6(old)
        damaged = owned()
        damaged["functions"][0]["blocks"][0]["ops"] = damaged["functions"][0]["blocks"][0]["ops"][:-1]
        with self.assertRaises(HIAProgramRejected):
            upgrade_core_to_v6(damaged)


class MigrationBehaviorRelationTests(unittest.TestCase):
    """Finite relation evidence stays distinct from an adapter and a backend."""

    def relation(self, source, target, **options):
        from hepta.hia_core_upgrade import verify_migration_behavior
        return verify_migration_behavior(source, target, **options)

    def target(self, source, schema=SCHEMA_V7):
        result = deepcopy(source)
        result["schema"] = schema
        return result

    def operation(self, name, typ="i8"):
        result = scalar()
        function = result["functions"][0]
        function["params"] = [{"name": "a", "type": typ}, {"name": "b", "type": typ}]
        function["returns"] = [typ]
        function["effects"] = ["trap"]
        block = function["blocks"][0]
        block["params"] = deepcopy(function["params"])
        block["ops"][0]["op"] = name
        block["ops"][0]["out"][0]["type"] = typ
        return result

    def verified(self, result):
        self.assertEqual(result["status"], "verified", result)
        self.assertTrue(result["behavior_equivalence_proved"])
        self.assertTrue(result["source_reverified"])
        self.assertTrue(result["target_reverified"])
        self.assertEqual(result["preconditions"], [])
        self.assertEqual(result["profile"], "hia.migration.scalar-straight-line.v1-v7.v1")
        self.assertTrue(result["obligations"])
        self.assertEqual({r["result"] for r in result["obligations"]}, {"unsat"})
        self.assertFalse(any(result["claims"].values()))
        self.assertEqual(len(result["verification_sha256"]), 64)

    def test_sdk_establishes_finite_source_target_relation(self):
        from hepta.hia_core_api import migrate_core
        source = scalar()
        before = deepcopy(source)
        target, receipt = migrate_core(source, adapter="upgrade_core_to_v7",
                                       target_core_schema=SCHEMA_V7)
        self.verified(receipt["behavior_relation"])
        self.assertEqual(source, before)
        self.assertEqual(receipt["behavior_relation"]["source"]["core_sha256"],
                         verify_program(source).sha256)
        self.assertEqual(receipt["behavior_relation"]["target"]["core_sha256"], target.sha256)
        self.assertTrue(receipt["adapter_relation"]["receipt"]["claims"]
                        ["operational_payload_unchanged_excluding_schema"])
        self.assertFalse(any(receipt["claims"].values()))
        self.assertEqual(execute_program(source, "compute", [2**31 - 1, 1])["result"],
                         execute_program(target, "compute", [2**31 - 1, 1])["result"])

    def test_each_admitted_primitive_version_uses_the_shared_model(self):
        for schema in (SCHEMA, SCHEMA_V3, SCHEMA_V4, SCHEMA_V5, SCHEMA_V6, SCHEMA_V7):
            with self.subTest(schema=schema):
                source = scalar(schema)
                self.verified(self.relation(source, self.target(source)))
        source = scalar(SCHEMA_V2)
        self.assertEqual(self.relation(source, self.target(source))["status"], "rejected")
        self.verified(self.relation(source, self.target(source), legacy_profile=PROFILE_V2))
        self.assertEqual(self.relation(scalar(), self.target(scalar()),
                                       legacy_profile=PROFILE_V2)["status"], "rejected")

    def test_all_signed_unsigned_widths_and_boolean_unit_values(self):
        for typ in ("i8", "u8", "i16", "u16", "i32", "u32",
                    "i64", "u64", "isize", "usize"):
            with self.subTest(typ=typ):
                source = self.operation("int.add.wrap", typ)
                self.verified(self.relation(source, self.target(source)))
        for typ, value in (("bool", True), ("unit", None)):
            with self.subTest(typ=typ):
                source = scalar()
                function = source["functions"][0]
                function["params"] = []
                function["returns"] = [typ]
                block = function["blocks"][0]
                block["params"] = []
                block["ops"] = [{"op": "const", "args": [], "out": [
                    {"name": "answer", "type": typ}], "attrs": {"value": value}}]
                block["term"] = {"op": "ret", "values": ["answer"]}
                self.verified(self.relation(source, self.target(source)))

    def test_wrap_to_checked_overflow_has_a_real_vm_counterexample(self):
        from hepta.hia_program_runtime import HIAProgramTrap
        source = self.operation("int.add.wrap")
        target = self.target(source)
        target["functions"][0]["blocks"][0]["ops"][0]["op"] = "int.add.checked"
        result = self.relation(source, target)
        self.assertEqual(result["status"], "rejected", result)
        self.assertFalse(result["behavior_equivalence_proved"])
        witness = result["obligations"][0]["counterexample"]
        values = []
        for name in ("a", "b"):
            value = int(witness[name]["value"])
            values.append(value - 256 if value >= 128 else value)
        execute_program(source, "compute", values)
        with self.assertRaises(HIAProgramTrap):
            execute_program(target, "compute", values)

    def test_division_remainder_shift_and_cast_edges_are_modeled(self):
        for op in ("int.div.checked", "int.rem.checked", "int.shl.checked",
                   "int.shr.checked", "int.mul.checked", "int.sub.checked"):
            with self.subTest(op=op):
                source = self.operation(op)
                self.verified(self.relation(source, self.target(source)))
        source = self.operation("int.cast", "i16")
        function = source["functions"][0]
        function["returns"] = ["i8"]
        operation = function["blocks"][0]["ops"][0]
        operation["args"] = ["a"]
        operation["out"][0]["type"] = "i8"
        operation["attrs"] = {"mode": "wrap"}
        target = self.target(source)
        target["functions"][0]["blocks"][0]["ops"][0]["attrs"]["mode"] = "checked"
        self.assertEqual(self.relation(source, target)["status"], "rejected")

    def test_first_trap_order_is_not_discarded(self):
        source = self.operation("int.div.checked")
        operations = source["functions"][0]["blocks"][0]["ops"]
        operations.append({"op": "int.add.checked", "args": ["a", "a"],
                           "out": [{"name": "overflow", "type": "i8"}], "attrs": {}})
        target = self.target(source)
        target["functions"][0]["blocks"][0]["ops"].reverse()
        result = self.relation(source, target)
        self.assertEqual(result["status"], "rejected", result)
        outcomes = result["obligations"][0]["trap_outcomes"]
        self.assertNotEqual((outcomes["source"], outcomes["source_operation"]),
                            (outcomes["target"], outcomes["target_operation"]))

    def test_effect_contract_change_is_rejected_before_solving(self):
        source = scalar()
        target = self.target(source)
        target["functions"][0]["effects"] = ["trap"]
        verify_program(source)
        verify_program(target)
        result = self.relation(source, target)
        self.assertEqual(result["status"], "rejected", result)
        self.assertEqual(result["obligations"], [])
        self.assertIn("effects", result["reason"])

    def test_resources_remain_unknown_and_invalid_ownership_is_rejected(self):
        source = owned()
        result = self.relation(source, self.target(source))
        self.assertEqual(result["status"], "unknown", result)
        self.assertFalse(result["behavior_equivalence_proved"])
        target = self.target(source)
        target["functions"][0]["blocks"][0]["ops"].pop()
        self.assertEqual(self.relation(source, target)["status"], "rejected")

    def test_changed_returned_loan_contract_is_rejected_without_extending_v8(self):
        from hepta.hia_schema import SCHEMA_V8
        source = {"schema": SCHEMA_V8, "module": "returned_contract", "functions": [{
            "name": "pick", "params": [{"name": "left", "type": "readbuf"},
                                      {"name": "right", "type": "readbuf"}],
            "returns": ["readbuf"], "effects": [], "return_loans": ["left"],
            "entry": "entry", "blocks": [{
                "id": "entry", "params": [{"name": "left", "type": "readbuf"},
                                         {"name": "right", "type": "readbuf"}],
                "ops": [], "term": {"op": "ret", "values": ["left"]}}]}]}
        target = deepcopy(source)
        target["functions"][0]["return_loans"] = ["right"]
        target["functions"][0]["blocks"][0]["term"]["values"] = ["right"]
        verify_program(source)
        verify_program(target)
        self.assertEqual(self.relation(source, target)["status"], "rejected")
        self.assertEqual(self.relation(source, source)["status"], "unknown")

    def test_loops_and_modern_versions_remain_unknown(self):
        source = scalar()
        block = source["functions"][0]["blocks"][0]
        block["ops"] = []
        block["term"] = {"op": "jump", "target": "loop", "args": ["a", "b"]}
        source["functions"][0]["blocks"].append({
            "id": "loop", "params": [{"name": "x", "type": "i32"},
                                    {"name": "y", "type": "i32"}],
            "ops": [], "term": {"op": "jump", "target": "loop", "args": ["x", "y"]}})
        verify_program(source)
        self.assertEqual(self.relation(source, self.target(source))["status"], "unknown")
        for schema in ("hepta.hia.program.v8", "hepta.hia.program.v9"):
            source = scalar(schema)
            self.assertEqual(self.relation(source, source)["status"], "unknown")

    def test_zero_deadline_and_invalid_policy_never_prove(self):
        from unittest.mock import patch
        import hepta.hia_core_upgrade as upgrade
        source = scalar()
        with patch.object(upgrade, "_migration_solver_identity", side_effect=AssertionError("solver entered")):
            result = self.relation(source, self.target(source), timeout_ms=0)
        self.assertEqual(result["status"], "timeout")
        self.assertFalse(result["behavior_equivalence_proved"])
        for value in (True, -1, 5001, 1.5, "5000"):
            with self.subTest(value=value):
                self.assertEqual(self.relation(source, self.target(source),
                                               timeout_ms=value)["status"], "rejected")

    def test_solver_absence_wrong_version_and_unknown_do_not_grant_equivalence(self):
        import builtins
        import z3
        from unittest.mock import patch
        source = scalar()
        original_import = builtins.__import__
        def missing(name, *args, **kwargs):
            if name == "z3":
                raise ImportError("deliberately unavailable")
            return original_import(name, *args, **kwargs)
        with patch.object(builtins, "__import__", side_effect=missing):
            self.assertEqual(self.relation(source, self.target(source))["status"], "unknown")
        with patch.object(z3, "get_version_string", return_value="0.0.0"):
            self.assertEqual(self.relation(source, self.target(source))["status"], "unknown")
        with (patch.object(z3.Solver, "check", return_value=z3.unknown),
              patch.object(z3.Solver, "reason_unknown", return_value="incomplete")):
            result = self.relation(source, self.target(source))
        self.assertEqual(result["status"], "unknown")
        self.assertFalse(result["behavior_equivalence_proved"])

    def test_identity_drift_rejects_an_otherwise_unsat_relation(self):
        from unittest.mock import patch
        import hepta.hia_core_upgrade as upgrade
        source = scalar()
        with patch.object(upgrade, "_migration_behavior_identity",
                          side_effect=["a" * 64, "b" * 64]):
            result = self.relation(source, self.target(source))
        self.assertEqual(result["status"], "unknown")
        self.assertFalse(result["behavior_equivalence_proved"])
        self.assertEqual(result["obligations"][0]["result"], "unsat")

    def test_report_and_caller_mutation_cannot_supply_proof(self):
        source = scalar()
        target = self.target(source)
        result = self.relation(source, target)
        self.verified(result)
        result["behavior_equivalence_proved"] = False
        source["proof"] = {"status": "verified"}
        self.assertEqual(self.relation(source, target)["status"], "rejected")
        del source["proof"]
        target["functions"][0]["blocks"][0]["ops"][0]["op"] = "int.sub.wrap"
        self.assertEqual(self.relation(source, target)["status"], "rejected")

    def test_registry_declaration_is_finite_and_does_not_itself_prove(self):
        from hepta.hia_core_upgrade import migration_declaration
        declaration = migration_declaration()
        model = declaration["behavior_relation"]
        self.assertEqual(model["profile"], "hia.migration.scalar-straight-line.v1-v7.v1")
        self.assertFalse(model["behavior_equivalence_proved"])
        self.assertFalse(model["backend_refinement_proved"])
        self.assertEqual(model["preconditions"], [])
        self.assertEqual(model["limits"]["timeout_ms"], 5000)
        self.assertIn("returned loans", model["unsupported"])
        for row in declaration["adapters"]:
            self.assertFalse(row["behavior_equivalence_proved"])


    def test_each_function_and_the_finite_function_budget_are_checked(self):
        source = scalar()
        other = deepcopy(source["functions"][0])
        other["name"] = "other"
        source["functions"].append(other)
        target = self.target(source)
        target["functions"][1]["blocks"][0]["ops"][0]["op"] = "int.sub.wrap"
        result = self.relation(source, target)
        self.assertEqual(result["status"], "rejected")
        self.assertEqual([r["result"] for r in result["obligations"]], ["unsat", "sat"])
        original = scalar()["functions"][0]
        source["functions"] = []
        for index in range(65):
            function = deepcopy(original)
            function["name"] = "f" + str(index)
            source["functions"].append(function)
        self.assertEqual(self.relation(source, self.target(source))["status"], "unknown")

    def test_an_incorrect_adapter_result_is_rejected_by_actual_semantics(self):
        from unittest.mock import patch
        import hepta.hia_core_upgrade as upgrade
        original = upgrade.upgrade_core_to_v7
        def changed(document, *, legacy_profile=None):
            target, receipt = original(document, legacy_profile=legacy_profile)
            altered = target.as_dict()
            altered["functions"][0]["blocks"][0]["ops"][0]["op"] = "int.sub.wrap"
            return verify_program(altered), receipt
        changed.__name__ = "upgrade_core_to_v7"
        rows = ((changed, SCHEMA_V7, (SCHEMA,), (None,)),)
        with patch.object(upgrade, "_migration_implementations", return_value=rows):
            with self.assertRaisesRegex(HIAProgramRejected, "finite behavior relation"):
                upgrade.migrate_program(scalar(), adapter="upgrade_core_to_v7",
                                        target_core_schema=SCHEMA_V7)


    def test_solver_library_bytes_are_bounded_and_name_races_close_descriptors(self):
        import errno
        import os
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from hepta.hia_core_upgrade import _migration_solver_library as read_library
        with tempfile.TemporaryDirectory(prefix="hia-migration-solver-") as folder:
            root = Path(folder)
            path = root / "library"
            path.write_bytes(b"actual library bytes")
            self.assertEqual(read_library(path), b"actual library bytes")
            path.write_bytes(b"")
            with self.assertRaisesRegex(ValueError, "bounded ordinary nonempty"):
                read_library(path)
            with path.open("wb") as stream:
                stream.truncate(64 * 1024 * 1024 + 1)
            with self.assertRaisesRegex(ValueError, "bounded ordinary nonempty"):
                read_library(path)
            path.unlink()
            target = root / "target"
            target.write_bytes(b"not a selected library")
            path.symlink_to(target)
            with self.assertRaisesRegex(ValueError, "bounded ordinary nonempty"):
                read_library(path)
            path.unlink()
            os.mkfifo(path)
            with self.assertRaisesRegex(ValueError, "bounded ordinary nonempty"):
                read_library(path)
            path.unlink()
            original_open = os.open
            for timing in ("before-open", "after-open", "fifo-before-open"):
                with self.subTest(timing=timing):
                    path.write_bytes(b"selected")
                    replacement = root / "replacement"
                    if timing == "fifo-before-open":
                        os.mkfifo(replacement)
                    else:
                        replacement.write_bytes(b"replaced")
                    descriptors = []
                    def exchanged(name, flags, *args, **kwargs):
                        self.assertEqual(Path(name), path)
                        self.assertTrue(flags & os.O_NONBLOCK)
                        self.assertTrue(flags & os.O_CLOEXEC)
                        if timing != "after-open":
                            replacement.replace(path)
                        fd = original_open(name, flags, *args, **kwargs)
                        descriptors.append(fd)
                        if timing == "after-open":
                            replacement.replace(path)
                        return fd
                    with patch.object(os, "open", side_effect=exchanged):
                        with self.assertRaisesRegex(ValueError, "changed"):
                            read_library(path)
                    self.assertEqual(len(descriptors), 1)
                    with self.assertRaises(OSError) as closed:
                        os.fstat(descriptors[0])
                    self.assertEqual(closed.exception.errno, errno.EBADF)
                    path.unlink()
            path.write_bytes(b"selected")
            descriptors = []
            def recorded(name, flags, *args, **kwargs):
                fd = original_open(name, flags, *args, **kwargs)
                descriptors.append(fd)
                return fd
            with (patch.object(os, "open", side_effect=recorded),
                  patch.object(os, "fdopen", side_effect=OSError("stream refusal"))):
                with self.assertRaisesRegex(OSError, "stream refusal"):
                    read_library(path)
            self.assertEqual(len(descriptors), 1)
            with self.assertRaises(OSError) as closed:
                os.fstat(descriptors[0])
            self.assertEqual(closed.exception.errno, errno.EBADF)


class MigrationBehaviorEntryTests(unittest.TestCase):
    """The same source-bound relation is visible through SDK, CLI and MCP."""

    from tests import test_hia_agent_entry as _entries
    setUp = _entries.AgentEntryTests.setUp
    invoke = _entries.AgentEntryTests.invoke
    accepted = _entries.AgentEntryTests.accepted
    service = _entries.ExplicitMigrationEntryTests.service
    raw = _entries.ExplicitMigrationEntryTests.raw
    change = _entries.ExplicitMigrationEntryTests.change
    effect_snapshot = _entries.ExplicitMigrationEntryTests.effect_snapshot
    assert_original_request_binding = _entries.ExplicitMigrationEntryTests.assert_original_request_binding

    def assert_relation(self, report, expected):
        relation = report["behavior_relation"]
        self.assertEqual(relation["status"], "verified", relation)
        self.assertTrue(relation["behavior_equivalence_proved"])
        self.assertEqual(relation["source"]["core_sha256"], verify_program(scalar()).sha256)
        self.assertEqual(relation["target"]["core_sha256"], expected.sha256)
        self.assertEqual({r["result"] for r in relation["obligations"]}, {"unsat"})
        self.assertFalse(any(relation["claims"].values()))
        self.assertFalse(any(report["claims"].values()))

    def test_migration_help_and_registry_project_the_same_finite_capability(self):
        import io
        import json
        import os
        from contextlib import redirect_stdout
        from unittest.mock import patch
        from hepta import cli
        import hepta.hia_core_upgrade as upgrade
        from hepta.hia_language_registry import language_registry, render_language_reference
        actual = upgrade.migration_behavior_declaration()
        changed = deepcopy(actual)
        changed["profile"] = "hia.test.migration.finite-profile"
        changed["function_shape"] = "a deliberately distinct finite test shape"
        changed["unsupported"] += ["a test-only unsupported domain"]
        environment = {k: v for k, v in os.environ.items() if not k.startswith("HEPTA_HIA_")}
        with (patch.dict(os.environ, environment, clear=True),
              patch.object(upgrade, "verify_migration_behavior",
                           side_effect=AssertionError("help entered semantic verification"))):
            for behavior in (actual, changed):
                with (self.subTest(profile=behavior["profile"]),
                      patch.object(upgrade, "migration_behavior_declaration",
                                   return_value=deepcopy(behavior))):
                    declaration = upgrade.migration_declaration()
                    description = declaration["entrypoints"]["cli"]["description"]
                    self.assertEqual(declaration["behavior_relation"], behavior)
                    for value in (behavior["profile"], behavior["function_shape"],
                                  behavior["proof_method"], *behavior["observables"],
                                  *behavior["unsupported"]):
                        self.assertIn(value, description)
                    self.assertIn("Unsupported or inconclusive checks remain unknown", description)
                    self.assertIn("not a proof receipt", description)
                    self.assertIn("no backend or execution authority", description)
                    output = io.StringIO()
                    with redirect_stdout(output):
                        with self.assertRaises(SystemExit) as stopped:
                            cli.hia_main(["migrate", "--help"])
                    self.assertEqual(stopped.exception.code, 0)
                    self.assertIn(" ".join(description.split()), " ".join(output.getvalue().split()))
                    registry = language_registry()
                    self.assertEqual(registry["migrations"], declaration)
                    reference = render_language_reference()
                    self.assertIn(json.dumps(description), reference)

    def test_sdk_and_hosted_cli_return_the_same_finite_model_and_subjects(self):
        from hepta.hia_core_api import migrate_core
        raw = self.raw(scalar())
        self.source.write_bytes(raw)
        target, sdk = migrate_core(raw, adapter="upgrade_core_to_v7", target_core_schema=SCHEMA_V7)
        cli = self.accepted("migrate", self.source, "--adapter", "upgrade_core_to_v7",
                            "--target-core-schema", SCHEMA_V7)
        self.assert_relation(sdk, target)
        self.assert_relation(cli, target)
        for key in ("profile", "source", "target", "model", "preconditions"):
            self.assertEqual(sdk["behavior_relation"][key], cli["behavior_relation"][key])
        self.assertEqual(cli["program"], target.as_dict())

    def test_mcp_source_relation_does_not_claim_context_candidate_equivalence(self):
        from hepta.hia_core_api import migrate_core
        service, session = self.service()
        raw = self.raw(scalar())
        source = session.artifact(raw.decode())
        target, _ = migrate_core(raw, adapter="upgrade_core_to_v7", target_core_schema=SCHEMA_V7)
        before = self.effect_snapshot(service)
        request = session.arguments(change=self.change(source, "upgrade_core_to_v7", SCHEMA_V7))
        response = service.call("hia_candidate", request)
        self.assertEqual(response["status"], "completed", response)
        value = response["result"]
        diagnostics = session.read_json(value["diagnostics"])
        self.assert_relation(diagnostics["migration"], target)
        self.assertEqual(session.read(value["candidate"]), target.canonical_bytes)
        self.assertEqual(diagnostics["source_artifact"], source)
        self.assertFalse(value["behavior_equivalence_proved"])
        self.assertFalse(value["adopted"])
        self.assertEqual(self.effect_snapshot(service), before)
        self.assert_original_request_binding(service, request, response)
        self.assertEqual(service.call("hia_candidate", request), response)
        self.assertEqual(self.effect_snapshot(service), before)

    def test_unsupported_resource_migration_remains_unknown_in_the_cli(self):
        raw = self.raw(owned())
        self.source.write_bytes(raw)
        report = self.accepted("migrate", self.source, "--adapter", "upgrade_core_to_v7",
                               "--target-core-schema", SCHEMA_V7)
        self.assertEqual(report["behavior_relation"]["status"], "unknown")
        self.assertFalse(report["behavior_relation"]["behavior_equivalence_proved"])
        self.assertTrue(report["admission"]["source_reverified"])
        self.assertTrue(report["admission"]["target_reverified"])
        self.assertFalse(any(report["claims"].values()))


class ModernMigrationBehaviorTests(unittest.TestCase):
    """The explicit v8 to v9 relation does not widen an existing profile."""

    def pair(self, document=None):
        from hepta.hia_schema import SCHEMA_V8, SCHEMA_V9
        source = owned(SCHEMA_V8) if document is None else deepcopy(document)
        target = deepcopy(source)
        target["schema"] = SCHEMA_V9
        return source, target

    def relation(self, source, target, **options):
        from hepta.hia_core_upgrade import verify_migration_behavior
        return verify_migration_behavior(source, target, **options)

    def assert_verified(self, result):
        self.assertEqual(result["status"], "verified", result)
        self.assertTrue(result["behavior_equivalence_proved"])
        self.assertTrue(result["source_reverified"] and result["target_reverified"])
        self.assertEqual(result["profile"], "hia.migration.resource-cfg.v8-to-v9.v1")
        self.assertEqual(result["preconditions"], [])
        self.assertTrue(result["obligations"])
        self.assertEqual({row["result"] for row in result["obligations"]}, {"unsat"})
        self.assertFalse(any(result["claims"].values()))
        self.assertFalse(result["version_relation"]["source_schema_relabelled_for_optimizer"])
        self.assertFalse(result["version_relation"]["termination_proved"])
        self.assertFalse(result["model"]["backend_support"]["backend_refinement_proved"])

    def returned_loan(self):
        from hepta.hia_schema import SCHEMA_V8
        source = owned(SCHEMA_V8)
        main = source["functions"][0]
        ops = main["blocks"][0]["ops"]
        ops.insert(7, {"op": "call", "args": ["reader"],
                       "out": [{"name": "child", "type": "readbuf"}],
                       "attrs": {"function": "forward"}})
        ops[8]["args"][0] = "child"
        ops.insert(9, {"op": "loan.end", "args": ["child"], "out": [], "attrs": {}})
        source["functions"].append({
            "name": "forward", "params": [{"name": "input", "type": "readbuf"}],
            "returns": ["readbuf"], "effects": [], "return_loans": ["input"],
            "entry": "entry", "blocks": [{"id": "entry",
                "params": [{"name": "input", "type": "readbuf"}], "ops": [],
                "term": {"op": "ret", "values": ["input"]}}]})
        return source

    def test_explicit_adapter_is_independently_admitted_and_payload_exact(self):
        from hepta.hia_core_upgrade import upgrade_core_v8_to_v9
        source, expected = self.pair()
        before = deepcopy(source)
        target, receipt = upgrade_core_v8_to_v9(source)
        self.assertEqual(source, before)
        self.assertEqual(target.as_dict(), expected)
        self.assertEqual(receipt["source_program_sha256"], verify_program(source).sha256)
        self.assertEqual(receipt["target_program_sha256"], target.sha256)
        self.assertFalse(receipt["claims"]["behavior_equivalence_proved"])
        self.assertTrue(receipt["claims"]["operational_payload_unchanged_excluding_schema"])
        for bad in (scalar(), expected, {**source, "unverified_receipt": True}):
            with self.subTest(schema=bad["schema"]), self.assertRaises(HIAProgramRejected):
                upgrade_core_v8_to_v9(bad)
        with self.assertRaises(HIAProgramRejected):
            upgrade_core_v8_to_v9(source, legacy_profile=PROFILE_V2)

    def test_real_owned_bytes_and_complete_resource_ledger_agree(self):
        source, target = self.pair()
        self.assert_verified(self.relation(source, target))
        for value in (0, 37, 255):
            a = execute_program(source, "use_owner", [value])
            b = execute_program(target, "use_owner", [value])
            self.assertEqual(a["result"], b["result"])
            self.assertEqual(a["resources"], b["resources"])
            self.assertEqual(a["resources"]["live_owners"], 0)
            self.assertEqual(a["resources"]["live_local_loans"], 0)

    def test_nontrivial_scalar_rewrite_before_same_resource_barrier(self):
        source, target = self.pair()
        op = target["functions"][0]["blocks"][0]["ops"][3]
        op.update(op="int.sub.wrap", args=["n", "n"], attrs={})
        result = self.relation(source, target)
        self.assert_verified(result)
        self.assertFalse(result["operational_payload_unchanged_excluding_schema"])
        self.assertEqual(execute_program(target, "use_owner", [211])["result"], 211)

    def test_returned_loan_parent_and_callee_bodies_are_related(self):
        source, target = self.pair(self.returned_loan())
        result = self.relation(source, target)
        self.assert_verified(result)
        self.assertEqual(result["resource_models"]["source"]["returned_loan_contracts"],
                         result["resource_models"]["target"]["returned_loan_contracts"])
        self.assertEqual({row["function"] for row in result["obligations"]},
                         {"use_owner", "forward"})
        for value in (0, 83, 255):
            left = execute_program(source, "use_owner", [value])
            right = execute_program(target, "use_owner", [value])
            self.assertEqual(left["result"], right["result"])
            self.assertEqual(left["resources"], right["resources"])
            self.assertEqual(left["resources"]["loans_started"], 3)
            self.assertEqual(left["resources"]["loans_ended"], 3)

    def test_allocation_failure_is_coupled_and_is_not_cleanup(self):
        from hepta.hia_program_runtime import HIAProgramTrap
        source, target = self.pair()
        self.assert_verified(self.relation(source, target))
        reports = []
        for program in (source, target):
            with self.assertRaises(HIAProgramTrap) as trapped:
                execute_program(program, "use_owner", [7], allocation_fail_at=1)
            self.assertEqual(trapped.exception.code, "allocation")
            reports.append(trapped.exception.report)
        self.assertEqual(reports[0]["resources"], reports[1]["resources"])
        self.assertEqual(reports[0]["error"]["code"], reports[1]["error"]["code"])

    def test_wrap_to_checked_has_a_real_signed_overflow_counterexample(self):
        from hepta.hia_schema import SCHEMA_V8
        from hepta.hia_program_runtime import HIAProgramTrap
        source, target = self.pair(scalar(SCHEMA_V8))
        source["functions"][0]["effects"] = ["trap"]
        target["functions"][0]["effects"] = ["trap"]
        target["functions"][0]["blocks"][0]["ops"][0]["op"] = "int.add.checked"
        result = self.relation(source, target)
        self.assertEqual(result["status"], "rejected", result)
        self.assertEqual(result["obligations"][0]["result"], "sat")
        self.assertFalse(result["behavior_equivalence_proved"])
        self.assertEqual(execute_program(source, "compute", [2**31 - 1, 1])["result"], -2**31)
        with self.assertRaises(HIAProgramTrap):
            execute_program(target, "compute", [2**31 - 1, 1])

    def test_scalar_commutativity_is_proved_without_relabeling_optimizer_input(self):
        from hepta.hia_schema import SCHEMA_V8
        from unittest.mock import patch
        import hepta.hia_optimization as optimizer
        source, target = self.pair(scalar(SCHEMA_V8))
        target["functions"][0]["blocks"][0]["ops"][0]["args"].reverse()
        with patch.object(optimizer, "verify_optimization",
                          side_effect=AssertionError("same-schema optimizer was invoked")):
            result = self.relation(source, target)
        self.assert_verified(result)
        self.assertFalse(result["operational_payload_unchanged_excluding_schema"])
        self.assertEqual(optimizer.verify_optimization(source, target)["status"], "unknown")

    def test_first_trap_order_and_resource_trap_ordinal_are_preserved(self):
        from hepta.hia_schema import SCHEMA_V8
        source, target = self.pair(scalar(SCHEMA_V8))
        for program in (source, target):
            function = program["functions"][0]
            function["effects"] = ["trap"]
            ops = function["blocks"][0]["ops"]
            ops[0]["op"] = "int.div.checked"
            ops.append({"op": "int.add.checked", "args": ["a", "a"],
                        "out": [{"name": "overflow", "type": "i32"}], "attrs": {}})
        target["functions"][0]["blocks"][0]["ops"].reverse()
        self.assertEqual(self.relation(source, target)["status"], "rejected")
        source, target = self.pair()
        target["functions"][0]["blocks"][0]["ops"].insert(0, {
            "op": "const", "args": [], "out": [{"name": "unused", "type": "unit"}],
            "attrs": {"value": None}})
        result = self.relation(source, target)
        self.assertEqual(result["status"], "rejected", result)
        self.assertIn("ordinal", result["reason"])

    def test_ownership_drop_and_effect_changes_are_rejected(self):
        from hepta.hia_schema import SCHEMA_V8
        source, target = self.pair()
        target["functions"][0]["blocks"][0]["ops"].pop()
        self.assertEqual(self.relation(source, target)["status"], "rejected")
        source, target = self.pair(scalar(SCHEMA_V8))
        target["functions"][0]["effects"] = ["trap"]
        verify_program(target)
        result = self.relation(source, target)
        self.assertEqual(result["status"], "rejected", result)
        self.assertEqual(result["obligations"], [])

    def test_changed_returned_formal_origin_is_rejected_before_solver(self):
        from hepta.hia_schema import SCHEMA_V8
        source = {"schema": SCHEMA_V8, "module": "origin", "functions": [{
            "name": "pick", "params": [{"name": "left", "type": "readbuf"},
                                      {"name": "right", "type": "readbuf"}],
            "returns": ["readbuf"], "effects": [], "return_loans": ["left"],
            "entry": "entry", "blocks": [{"id": "entry",
                "params": [{"name": "left", "type": "readbuf"},
                           {"name": "right", "type": "readbuf"}], "ops": [],
                "term": {"op": "ret", "values": ["left"]}}]}]}
        source, target = self.pair(source)
        target["functions"][0]["return_loans"] = ["right"]
        target["functions"][0]["blocks"][0]["term"]["values"] = ["right"]
        verify_program(source)
        verify_program(target)
        result = self.relation(source, target)
        self.assertEqual(result["status"], "rejected", result)
        self.assertEqual(result["obligations"], [])

    def test_new_target_word_operation_is_not_inherited_from_v8(self):
        source, target = self.pair()
        ops = target["functions"][0]["blocks"][0]["ops"]
        ops[5:5] = [
            {"op": "const", "args": [], "out": [{"name": "word", "type": "u64"}],
             "attrs": {"value": 7}},
            {"op": "buffer.store.u64.le", "args": ["writer", "at", "word"],
             "out": [], "attrs": {}}]
        verify_program(target)
        result = self.relation(source, target)
        self.assertEqual(result["status"], "rejected", result)
        self.assertFalse(result["behavior_equivalence_proved"])

    def test_cfg_edges_are_related_without_claiming_termination(self):
        from hepta.hia_schema import SCHEMA_V8
        source = {"schema": SCHEMA_V8, "module": "loop", "functions": [{
            "name": "count", "params": [{"name": "n", "type": "u8"}],
            "returns": ["u8"], "effects": [], "entry": "entry", "blocks": [
                {"id": "entry", "params": [{"name": "n", "type": "u8"}],
                 "ops": [{"op": "const", "args": [], "out": [{"name": "zero", "type": "u8"}],
                          "attrs": {"value": 0}}],
                 "term": {"op": "jump", "target": "loop", "args": ["n", "zero"]}},
                {"id": "loop", "params": [{"name": "limit", "type": "u8"},
                                         {"name": "current", "type": "u8"}],
                 "ops": [{"op": "compare.lt", "args": ["current", "limit"],
                          "out": [{"name": "again", "type": "bool"}], "attrs": {}}],
                 "term": {"op": "branch", "cond": "again",
                          "then": {"target": "increment", "args": ["limit", "current"]},
                          "else": {"target": "exit", "args": ["current"]}}},
                {"id": "increment", "params": [{"name": "bound", "type": "u8"},
                                               {"name": "old", "type": "u8"}],
                 "ops": [{"op": "const", "args": [], "out": [{"name": "one", "type": "u8"}],
                          "attrs": {"value": 1}},
                         {"op": "int.add.wrap", "args": ["old", "one"],
                          "out": [{"name": "next", "type": "u8"}], "attrs": {}}],
                 "term": {"op": "jump", "target": "loop", "args": ["bound", "next"]}},
                {"id": "exit", "params": [{"name": "result", "type": "u8"}], "ops": [],
                 "term": {"op": "ret", "values": ["result"]}}]}]}
        source, target = self.pair(source)
        result = self.relation(source, target)
        self.assert_verified(result)
        for value in (0, 9, 255):
            self.assertEqual(execute_program(source, "count", [value])["result"],
                             execute_program(target, "count", [value])["result"])
        self.assertFalse(result["version_relation"]["termination_proved"])

    def test_other_version_pairs_and_nominal_scope_remain_unknown(self):
        from hepta.hia_schema import SCHEMA_V8, SCHEMA_V9
        for source, target in ((scalar(SCHEMA_V8), scalar(SCHEMA_V8)),
                               (scalar(SCHEMA_V9), scalar(SCHEMA_V9)),
                               (scalar(SCHEMA_V9), scalar(SCHEMA_V8)),
                               (scalar(SCHEMA_V7), scalar(SCHEMA_V8))):
            result = self.relation(source, target)
            self.assertEqual(result["status"], "unknown", result)
            self.assertFalse(result["behavior_equivalence_proved"])

    def test_original_function_and_total_operation_limits_are_not_raised(self):
        from hepta.hia_schema import SCHEMA_V8
        source = scalar(SCHEMA_V8)
        template = source["functions"][0]
        source["functions"] = []
        for i in range(65):
            function = deepcopy(template)
            function["name"] = "f" + str(i)
            source["functions"].append(function)
        a, b = self.pair(source)
        self.assertEqual(self.relation(a, b)["status"], "unknown")
        source = scalar(SCHEMA_V8)
        ops = source["functions"][0]["blocks"][0]["ops"]
        ops += [{"op": "const", "args": [], "out": [{"name": "u" + str(i), "type": "unit"}],
                 "attrs": {"value": None}} for i in range(2048)]
        a, b = self.pair(source)
        result = self.relation(a, b)
        self.assertEqual(result["status"], "unknown", result)
        self.assertIn("both documents", result["reason"])

    def test_zero_deadline_and_bad_options_never_establish_relation(self):
        source, target = self.pair()
        self.assertEqual(self.relation(source, target, timeout_ms=0)["status"], "timeout")
        for value in (True, -1, 5001, 1.5, "5000"):
            self.assertEqual(self.relation(source, target, timeout_ms=value)["status"], "rejected")
        self.assertEqual(self.relation(source, target, legacy_profile=PROFILE_V2)["status"], "rejected")

    def test_unavailable_wrong_solver_and_unknown_are_not_verified(self):
        import builtins
        import z3
        from unittest.mock import patch
        source, target = self.pair()
        old = builtins.__import__
        def missing(name, *args, **kwargs):
            if name == "z3":
                raise ImportError("deliberately unavailable")
            return old(name, *args, **kwargs)
        with patch.object(builtins, "__import__", side_effect=missing):
            self.assertEqual(self.relation(source, target)["status"], "unknown")
        with patch.object(z3, "get_version_string", return_value="0.0.0"):
            self.assertEqual(self.relation(source, target)["status"], "unknown")
        with (patch.object(z3.Solver, "check", return_value=z3.unknown),
              patch.object(z3.Solver, "reason_unknown", return_value="incomplete")):
            self.assertEqual(self.relation(source, target)["status"], "unknown")

    def test_model_and_solver_identity_changes_prevent_verification(self):
        from unittest.mock import patch
        import hepta.hia_core_upgrade as upgrade
        source, target = self.pair()
        with patch.object(upgrade, "_migration_behavior_identity", side_effect=["a" * 64, "b" * 64]):
            result = self.relation(source, target)
        self.assertEqual(result["status"], "unknown", result)
        self.assertTrue(result["obligations"])

    def test_version_specific_opcode_contract_drift_stays_unknown(self):
        from dataclasses import replace
        from unittest.mock import patch
        import hepta.hia_opcodes as opcodes
        from hepta.hia_schema import SCHEMA_V9
        source, target = self.pair()
        original = opcodes.opcode_spec
        def drift(name, schema):
            spec = original(name, schema)
            if name == "buffer.len" and schema == SCHEMA_V9:
                return replace(spec, semantic_rule="unreviewed_byte_extent")
            return spec
        for document in (source, target):
            ops = document["functions"][0]["blocks"][0]["ops"]
            ops.insert(2, {"op": "buffer.len", "args": ["owner"],
                           "out": [{"name": "extent", "type": "usize"}], "attrs": {}})
        with patch.object(opcodes, "opcode_spec", side_effect=drift):
            result = self.relation(source, target)
        self.assertEqual(result["status"], "unknown", result)
        self.assertFalse(result["behavior_equivalence_proved"])

    def test_declared_backend_profiles_do_not_become_machine_qualification(self):
        from unittest.mock import patch
        import hepta.hia_optimization_models as models
        from hepta.hia_core_upgrade import migration_declaration, modern_migration_behavior_declaration
        declaration = migration_declaration()
        selected = next(row for row in declaration["adapters"]
                        if row["adapter"] == "upgrade_core_v8_to_v9")
        self.assertEqual(selected["finite_behavior_profile"],
                         "hia.migration.resource-cfg.v8-to-v9.v1")
        self.assertEqual(len(declaration["behavior_relations"]), 2)
        model = modern_migration_behavior_declaration()
        backend = model["backend_support"]
        self.assertEqual(len(backend["profiles"]), 3)
        self.assertFalse(backend["backend_refinement_proved"])
        self.assertFalse(backend["migration_receipt_selects_machine_validation"])
        with patch.object(models, "expected_new_native_profile", return_value="explicit-test-profile"):
            changed = modern_migration_behavior_declaration()
        self.assertTrue(all(row["source"] == row["target_profile"] == "explicit-test-profile"
                            for row in changed["backend_support"]["profiles"]))
        model["limits"]["timeout_ms"] = 99999
        self.assertEqual(modern_migration_behavior_declaration()["limits"]["timeout_ms"], 5000)

    def test_selected_macos_scope_refuses_before_owner_or_input_contact(self):
        from unittest.mock import patch
        from pathlib import Path
        import hepta.hia_core_upgrade as upgrade
        import hepta.hia_macos_scalar_scope as scope
        token = scope._SELECTED.set(object())
        try:
            with (patch.object(upgrade, "_migration_input_bytes", side_effect=AssertionError("input touched")),
                  patch.object(scope, "selected_macos_scalar_execution", side_effect=AssertionError("owner queried")),
                  patch.object(Path, "read_bytes", side_effect=AssertionError("file touched"))):
                with self.assertRaisesRegex(HIAProgramRejected, "E_HIA_MIGRATION_PROFILE"):
                    upgrade.verify_migration_behavior(b"unused", b"unused")
            self.assertIsNotNone(scope._SELECTED.get())
        finally:
            scope._SELECTED.reset(token)
        source, target = self.pair()
        self.assert_verified(self.relation(source, target))


class ModernMigrationEntryTests(unittest.TestCase):
    """Current public hosted entries consume the actual new relation."""

    from tests import test_hia_agent_entry as _entries
    setUp = _entries.AgentEntryTests.setUp
    invoke = _entries.AgentEntryTests.invoke
    accepted = _entries.AgentEntryTests.accepted
    service = _entries.ExplicitMigrationEntryTests.service
    raw = _entries.ExplicitMigrationEntryTests.raw
    change = _entries.ExplicitMigrationEntryTests.change
    effect_snapshot = _entries.ExplicitMigrationEntryTests.effect_snapshot
    assert_original_request_binding = _entries.ExplicitMigrationEntryTests.assert_original_request_binding

    def test_sdk_cli_and_exact_primitive_map_bind_the_same_versions(self):
        from hepta.hia_core_api import migrate_core
        from hepta.hia_schema import SCHEMA_V8, SCHEMA_V9
        raw = self.raw(owned(SCHEMA_V8))
        self.source.write_bytes(raw)
        target, sdk = migrate_core(raw, adapter="upgrade_core_v8_to_v9",
                                  target_core_schema=SCHEMA_V9, source_map=True)
        cli = self.accepted("migrate", self.source, "--adapter", "upgrade_core_v8_to_v9",
                            "--target-core-schema", SCHEMA_V9, "--source-map")
        for report in (sdk, cli):
            self.assertEqual(report["behavior_relation"]["status"], "verified", report)
            self.assertEqual(report["source_map"]["source_core_schema"], SCHEMA_V8)
            self.assertEqual(report["source_map"]["target_core_schema"], SCHEMA_V9)
            self.assertFalse(any(report["claims"].values()))
        self.assertEqual(cli["program"], target.as_dict())
        for key in ("profile", "source", "target", "model", "version_relation"):
            self.assertEqual(cli["behavior_relation"][key], sdk["behavior_relation"][key])

    def test_mcp_preserves_request_identity_and_never_adopts_source_equivalence(self):
        from hepta.hia_core_api import migrate_core
        from hepta.hia_schema import SCHEMA_V8, SCHEMA_V9
        service, session = self.service()
        raw = self.raw(owned(SCHEMA_V8))
        artifact = session.artifact(raw.decode())
        target, _ = migrate_core(raw, adapter="upgrade_core_v8_to_v9", target_core_schema=SCHEMA_V9)
        before = self.effect_snapshot(service)
        request = session.arguments(change=self.change(artifact, "upgrade_core_v8_to_v9", SCHEMA_V9))
        response = service.call("hia_candidate", request)
        self.assertEqual(response["status"], "completed", response)
        value = response["result"]
        diagnostics = session.read_json(value["diagnostics"])
        self.assertEqual(diagnostics["migration"]["behavior_relation"]["status"], "verified")
        self.assertEqual(session.read(value["candidate"]), target.canonical_bytes)
        self.assertFalse(value["behavior_equivalence_proved"])
        self.assertFalse(value["adopted"])
        self.assertEqual(self.effect_snapshot(service), before)
        self.assert_original_request_binding(service, request, response)
        self.assertEqual(service.call("hia_candidate", request), response)
        self.assertEqual(self.effect_snapshot(service), before)

    def test_help_projects_the_same_modern_capability_and_unknown_boundary(self):
        import io
        from contextlib import redirect_stdout
        from hepta import cli
        from hepta.hia_core_upgrade import migration_declaration
        declaration = migration_declaration()
        modern = declaration["behavior_relations"][1]
        description = declaration["entrypoints"]["cli"]["description"]
        self.assertIn(modern["profile"], description)
        self.assertIn(modern["proof_method"], description)
        for unsupported in modern["unsupported"]:
            self.assertIn(unsupported, description)
        output = io.StringIO()
        with redirect_stdout(output), self.assertRaises(SystemExit) as stopped:
            cli.hia_main(["migrate", "--help"])
        self.assertEqual(stopped.exception.code, 0)
        self.assertIn(" ".join(description.split()), " ".join(output.getvalue().split()))


if __name__ == "__main__":
    unittest.main()
