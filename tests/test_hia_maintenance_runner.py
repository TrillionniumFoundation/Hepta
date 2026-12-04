"""Runner boundary controls; no qualified parent, model or native product run.

All plan/provider/parent documents below are explicitly synthetic fixtures.
The one process control executes the unchanged original Python 180+3 owner
around a harmless Python clock reader. It does not execute run_cell or grant
actual Rust/native, installation, provider or maintenance-task qualification.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha1, sha256
import importlib.util
import importlib
import json
import os
from pathlib import Path
import py_compile
import stat
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "tools/hia_maintenance_runner.py"
SPEC = importlib.util.spec_from_file_location("_runner_controls_source", PATH)
runner = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = runner
exec(compile(PATH.read_bytes(), str(PATH), "exec"), runner.__dict__)


def source_row(raw, mode=0o644):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest(), "mode": mode,
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


class Controls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-maintenance-runner-control-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.counter = 0

    def file(self, raw, mode=0o600):
        self.counter += 1
        path = self.root / ("input-" + str(self.counter))
        path.write_bytes(raw); path.chmod(mode)
        return {"path": str(path), **runner.pin(raw), "mode": mode}

    def document(self, value, mode=0o600):
        return self.file(runner.encoded(value), mode)

    def plan(self):
        public = [self.document({"synthetic_fixture": n}) for n in range(10)]
        support = self.root / "support"
        support.mkdir()
        manifest = support / "SUPPORT.json"
        manifest.write_bytes(b"{}"); manifest.chmod(0o400)
        return {"schema": runner.PLAN_SCHEMA, "audit_commitment_sha256": "e" * 64,
            "study": {"root": str(self.root / "study"), "commit": "a" * 40, "tree": "b" * 40,
                      "inventory": self.file(b"{}")},
            "parent": {"runtime_source": str(self.root / "runtime"), "hepta_source": str(self.root / "hepta"),
                       "campaign": str(self.root / "campaign"), "outer_sha256": "c" * 64,
                       "binding_sha256": "d" * 64},
            "provider": {"binary": self.file(b"synthetic-provider", 0o500), "model": "fixture",
                         "version_observation": self.file(b"{}")},
            "grammar": self.file(b"synthetic grammar"),
            "support": {"output": str(support), "manifest": {"path": str(manifest), **runner.pin(b"{}"), "mode": 0o400},
                        "binding_sha256": sha256(b"{}").hexdigest()},
            "cells": [{"id": "task." + str(n) + "." + arm, "arm": arm,
                       "phase": "calibration" if n < 2 else "heldout", "public": public[n],
                       "calibration": [] if n < 2 else ["task.0." + arm, "task.1." + arm]}
                      for n in range(10) for arm in runner.ARMS],
            "budget": deepcopy(runner.BUDGET), "output_root": str(self.root / "cells"),
            "shared_preparation": self.file(b"{}")}

    def validate(self, plan):
        raw = runner.encoded(plan)
        return runner.validate_plan(raw, sha256(raw).hexdigest())

    def owner_fixture(self):
        launch = {"output": str(self.root / "cell"), "study": {"root": str(ROOT)}, "phase": "heldout",
            "created_ns": 100, "boot_id": "fixture-boot", "launcher": {"pid": 77},
            "child_environment": deepcopy(runner.ENVIRONMENT)}
        request = {"schema": "hepta.hia.selfhost-process-owner.v1", "command": ["python", "fixture"],
            "cwd": str(ROOT), "env": deepcopy(runner.ENVIRONMENT),
            "stdout_path": str(self.root / "cell/child.stdout"),
            "stderr_path": str(self.root / "cell/child.stderr"),
            "receipt_path": str(self.root / "cell/owner.json"), "parent_pid": 77,
            "started_ns": 150, "deadline_ns": 150 + runner.BUDGET["wall_ns"],
            "qualification_seconds": 180, "cleanup_seconds": 3,
            "implementation_sha256": runner.OWNER_SHA256}
        raw = runner.encoded(request)
        owner = {"schema": request["schema"], "request_sha256": sha256(raw).hexdigest(),
            "implementation_sha256": runner.OWNER_SHA256,
            "qualification_seconds": 180, "cleanup_seconds": 3,
            "subreaper_enabled": True, "event_overflow": False,
            "cleanup": {"complete": True, "observed_echild": True, "leader_reaped": True,
                        "deadline_exceeded": False, "remaining_direct_children": [], "errors": [], "elapsed_ns": 1},
            "parent_pid": 77, "supervisor_pid": 78, "status": "OWNED_PROCESS_COMPLETED",
            "returncode": 0, "exit_observed_before_deadline": True, "timed_out": False}
        return launch, request, raw, owner

    def test_complete_two_calibration_eight_heldout_four_arm_public_plan(self):
        plan = self.plan()
        self.assertEqual(self.validate(plan), plan)
        self.assertEqual(sum(row["phase"] == "calibration" for row in plan["cells"]), 8)
        self.assertEqual(sum(row["phase"] == "heldout" for row in plan["cells"]), 32)
        self.assertTrue(all(type(key) is str for row in plan["cells"] for key in row["calibration"]))
        self.assertFalse(Path(plan["output_root"]).exists())

    def test_private_audit_commitment_is_required_typed_and_frozen_without_a_path(self):
        plan = self.plan()
        raw = runner.encoded(plan)
        expected = sha256(raw).hexdigest()
        missing = deepcopy(plan); del missing["audit_commitment_sha256"]
        with self.assertRaisesRegex(ValueError, "closed complete runner plan"):
            self.validate(missing)
        for value in (None, True, 1, [], {}, "", "0" * 64, "e" * 63, "E" * 64, "/private/oracle.json"):
            changed = deepcopy(plan); changed["audit_commitment_sha256"] = value
            with self.subTest(value=repr(value)), self.assertRaisesRegex(ValueError, "manifest commitment"):
                self.validate(changed)
        changed = deepcopy(plan); changed["audit_commitment_sha256"] = "f" * 64
        with self.assertRaisesRegex(ValueError, "complete plan bytes differ"):
            runner.validate_plan(runner.encoded(changed), expected)
        changed = deepcopy(plan); changed["private_audit_path"] = "/private/oracle.json"
        with self.assertRaisesRegex(ValueError, "closed complete runner plan"):
            self.validate(changed)
        self.assertFalse(Path(plan["output_root"]).exists())

    def test_unknown_plan_field_and_partial_cohort_refused(self):
        plan = self.plan(); plan["synthetic_extra_authority"] = True
        with self.assertRaisesRegex(ValueError, "closed complete runner plan"):
            self.validate(plan)
        del plan["synthetic_extra_authority"]; plan["cells"].pop()
        with self.assertRaisesRegex(ValueError, "two-calibration/eight-heldout"):
            self.validate(plan)

    def test_arm_public_information_mismatch_refused(self):
        plan = self.plan(); plan["cells"][0]["public"] = self.document({"synthetic_fixture": "extra information"})
        with self.assertRaisesRegex(ValueError, "identical complete public bytes"):
            self.validate(plan)

    def test_duplicate_cell_and_missing_arm_refused(self):
        plan = self.plan(); plan["cells"][1]["id"] = plan["cells"][0]["id"]
        with self.assertRaisesRegex(ValueError, "unique original cell"):
            self.validate(plan)
        plan["cells"][1]["id"] = "distinct"; plan["cells"][1]["arm"] = "fixed"
        with self.assertRaisesRegex(ValueError, "all four arms"):
            self.validate(plan)

    def test_original_budgets_exact_integer_and_not_extended(self):
        plan = self.plan()
        for key in runner.BUDGET:
            changed = deepcopy(plan); changed["budget"][key] += 1
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "original cell budget"):
                self.validate(changed)
        changed = deepcopy(plan); changed["budget"]["wall_ns"] = float(runner.BUDGET["wall_ns"])
        with self.assertRaisesRegex(ValueError, "original cell budget"):
            self.validate(changed)

    def test_source_bound_protocol_refuses_double_counting_or_ambiguous_zero_allowance(self):
        original = json.loads((ROOT / runner.PROTOCOL).read_bytes())
        selected = original["required_parent"]
        reader = types.SimpleNamespace(SOURCES={
            "runtime": {"commit": selected["runtime_source"], "tree": selected["runtime_tree"]},
            "hepta": {"commit": selected["hepta_source"], "tree": selected["hepta_tree"]}},
            CATALOG_SHA256=selected["catalog_sha256"])
        plan = {"provider": {"model": original["provider"]["requested_model"]}}
        path = self.root / runner.PROTOCOL
        path.parent.mkdir(parents=True)
        def admit(value):
            raw = runner.encoded(value)
            path.write_bytes(raw); path.chmod(0o644)
            study = types.SimpleNamespace(root=self.root, files={runner.PROTOCOL: source_row(raw)})
            return runner.protocol_admission(study, plan, reader)
        self.assertEqual(admit(original)["sha256"], sha256(runner.encoded(original)).hexdigest())
        for field, value in (("charged_fields", ["input_tokens", "output_tokens", "reasoning_output_tokens"]),
                             ("detail_fields_included_in_totals", {}),
                             ("zero_counter_usage_is_unknown", False),
                             ("zero_counter_usage_is_unknown", 1)):
            changed = deepcopy(original); changed["provider"][field] = value
            with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, "provider selector"):
                admit(changed)

    def test_more_than_two_or_duplicate_calibrations_refused(self):
        plan = self.plan(); ref = "task.0.fixed"
        plan["cells"][8]["calibration"] = [ref] * 3
        with self.assertRaisesRegex(ValueError, "calibration count"):
            self.validate(plan)
        plan["cells"][8]["calibration"] = [ref] * 2
        with self.assertRaisesRegex(ValueError, "cannot duplicate"):
            self.validate(plan)

    def test_source_output_overlap_and_support_relabel_refused(self):
        plan = self.plan(); plan["output_root"] = plan["study"]["root"] + "/cell"
        with self.assertRaisesRegex(ValueError, "independent of fixed inputs"):
            self.validate(plan)
        plan["output_root"] = str(self.root / "cells"); plan["support"]["binding_sha256"] = "f" * 64
        with self.assertRaisesRegex(ValueError, "complete support manifest"):
            self.validate(plan)

    def test_canonical_complete_plan_not_serialized_claim(self):
        plan = self.plan(); raw = runner.encoded(plan)
        with self.assertRaisesRegex(ValueError, "bytes differ"):
            runner.validate_plan(raw, "f" * 64)
        suffix = raw + b"\n"
        with self.assertRaisesRegex(ValueError, "without a suffix"):
            runner.validate_plan(suffix, sha256(suffix).hexdigest())
        with self.assertRaisesRegex(ValueError, "duplicate"):
            runner.strict_json(b'{"a":1,"a":2}')

    def test_fixed_reference_rejects_changed_full_bytes(self):
        ref = self.file(b"old bytes"); refs = runner.References(); refs.read(ref)
        Path(ref["path"]).write_bytes(b"new bytes")
        with self.assertRaisesRegex(ValueError, "bytes differ"):
            refs.terminal()

    def test_fixed_reference_rejects_mode_or_inode_aba(self):
        ref = self.file(b"same bytes"); refs = runner.References(); refs.read(ref)
        path = Path(ref["path"]); path.chmod(0o400); path.chmod(0o600)
        with self.assertRaisesRegex(ValueError, "fixed input changed"):
            refs.terminal()
        refs = runner.References(); refs.read(ref)
        moved = path.with_name("original"); path.rename(moved)
        path.write_bytes(b"same bytes"); path.chmod(0o600)
        with self.assertRaisesRegex(ValueError, "fixed input changed"):
            refs.terminal()

    def test_no_follow_symlink_or_hardlink_reference(self):
        ref = self.file(b"contents"); target = Path(ref["path"])
        link = self.root / "link"; link.symlink_to(target)
        with self.assertRaises(OSError):
            runner.read_regular(link)
        hard = self.root / "hard"; os.link(target, hard)
        with self.assertRaisesRegex(ValueError, "ordinary complete physical"):
            runner.read_regular(hard)

    def test_permanent_intent_cannot_be_reused_even_if_empty(self):
        intent = self.root / "LAUNCH.json"
        runner.create(intent, b"original unknown intent")
        with self.assertRaises(FileExistsError):
            runner.create(intent, b"replacement")
        self.assertEqual(intent.read_bytes(), b"original unknown intent")
        empty = self.root / "partial-intent"; empty.write_bytes(b"")
        with self.assertRaises(FileExistsError):
            runner.create(empty, b"recovered by pretending no launch")

    def test_original_clock_and_deadline_are_inherited(self):
        launch, request, _, _ = self.owner_fixture()
        observed = runner.validate_owner_request(request, launch, now_ns=200,
                         current_boot="fixture-boot", command=request["command"])
        self.assertEqual(observed, {"origin_ns": 150, "deadline_ns": request["deadline_ns"], "boot_id": "fixture-boot"})
        request["deadline_ns"] += 1
        with self.assertRaisesRegex(ValueError, "cannot renew"):
            runner.validate_owner_request(request, launch, now_ns=200, current_boot="fixture-boot", command=request["command"])

    def test_expired_or_future_clock_refused(self):
        launch, request, _, _ = self.owner_fixture()
        for now in (149, request["deadline_ns"], request["deadline_ns"] + 1):
            with self.subTest(now=now), self.assertRaisesRegex(ValueError, "cannot renew"):
                runner.validate_owner_request(request, launch, now_ns=now,
                     current_boot="fixture-boot", command=request["command"])

    def test_owner_boot_command_environment_and_namespace_refused(self):
        launch, request, _, _ = self.owner_fixture()
        for key, value in (("command", ["other"]), ("env", {}), ("cwd", "/different"),
                           ("parent_pid", 78), ("receipt_path", "/elsewhere")):
            changed = deepcopy(request); changed[key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "clock, process, command"):
                runner.validate_owner_request(changed, launch, now_ns=200,
                    current_boot="fixture-boot", command=request["command"])
        with self.assertRaisesRegex(ValueError, "clock, process, command"):
            runner.validate_owner_request(request, launch, now_ns=200, current_boot="new-boot", command=request["command"])

    def test_changed_owner_source_or_budget_refused(self):
        launch, request, _, _ = self.owner_fixture()
        for key, value in (("implementation_sha256", "f" * 64), ("qualification_seconds", 181),
                           ("qualification_seconds", 180.0), ("cleanup_seconds", 4)):
            changed = deepcopy(request); changed[key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "180\\+3 owner"):
                runner.validate_owner_request(changed, launch, now_ns=200,
                    current_boot="fixture-boot", command=request["command"])

    def test_absent_corrupt_or_unconfirmed_owner_is_unknown(self):
        _, _, raw, owner = self.owner_fixture()
        self.assertTrue(runner.complete_owner(owner, raw))
        for broken in (None, b"", b"[]", b"broken"):
            self.assertFalse(runner.complete_owner(owner, broken))
        for field, value in (("complete", False), ("observed_echild", False),
                             ("leader_reaped", False), ("elapsed_ns", runner.BUDGET["cleanup_ns"] + 1)):
            changed = deepcopy(owner); changed["cleanup"][field] = value
            self.assertEqual(runner.classify(changed, raw, {}, {}), "unknown")

    def test_unknown_usage_and_over_budget_never_become_completed(self):
        _, _, raw, owner = self.owner_fixture()
        child = {"run_cell_entered": True, "status": "completed", "complete_terminal_readback": True}
        cell = {"status": "completed", "original_pending_mcp_request": None,
                "costs": {"model_usage_complete": True, "pending_phase": None,
                          "child_measurement_within_original_budget": True}}
        self.assertEqual(runner.classify(owner, raw, child, cell), "completed")
        cell["costs"]["model_usage_complete"] = False
        self.assertEqual(runner.classify(owner, raw, child, cell), "unknown")
        cell["costs"]["model_usage_complete"] = True
        cell["costs"]["child_measurement_within_original_budget"] = False
        self.assertEqual(runner.classify(owner, raw, child, cell), "unknown")
        cell["original_pending_mcp_request"] = {"original": "unknown"}
        self.assertEqual(runner.classify(owner, raw, child, cell), "unknown")

    def test_original_timeout_and_missing_child_are_not_failed(self):
        _, _, raw, owner = self.owner_fixture()
        owner["status"] = "QUALIFICATION_TIMEOUT"; owner["timed_out"] = True
        self.assertEqual(runner.classify(owner, raw, None, None), "unknown")
        self.assertEqual(runner.classify(owner, raw, {"run_cell_entered": True}, None), "unknown")
        self.assertEqual(runner.classify(owner, raw, {"run_cell_entered": False}, None), "timed_out")

    def test_known_admission_refusal_requires_original_failed_owner(self):
        _, _, raw, owner = self.owner_fixture()
        child = {"run_cell_entered": False, "status": "refused"}
        self.assertEqual(runner.classify(owner, raw, child, None), "unknown")
        owner["status"] = "QUALIFICATION_FAILED"; owner["returncode"] = 2
        self.assertEqual(runner.classify(owner, raw, child, None), "refused")

    def test_original_owner_request_linkage_cannot_be_relabelled(self):
        launch, request, raw, owner = self.owner_fixture()
        launch.update(cell_id="fixture", arm="fixed", public_task={"sha256": "a" * 64})
        documents = {"owner.json": owner, "CHILD-RESULT.json": None, "cell/CELL-RESULT.json": None}
        runner.original_links(launch, request["command"], {}, {"owner.json.request.json": raw}, documents)
        changed = deepcopy(request); changed["command"] = ["different original child"]
        with self.assertRaisesRegex(ValueError, "permanent intent"):
            runner.original_links(launch, request["command"], {},
                                  {"owner.json.request.json": runner.encoded(changed)}, documents)
        owner["request_sha256"] = "f" * 64
        with self.assertRaisesRegex(ValueError, "bind its request"):
            runner.original_links(launch, request["command"], {}, {"owner.json.request.json": raw}, documents)

    def test_child_clock_linkage_rejects_new_deadline(self):
        launch, request, raw, owner = self.owner_fixture()
        launch.update(cell_id="fixture", arm="fixed", public_task={"sha256": "a" * 64})
        child = {"schema": runner.SCHEMA, "cell_id": "fixture", "launch_sha256": sha256(runner.encoded(launch)).hexdigest(),
                 "phase": "heldout",
                 "owner_request": runner.pin(raw), "owner_interval": {"origin_ns": request["started_ns"],
                 "deadline_ns": request["deadline_ns"] + 1, "boot_id": launch["boot_id"]},
                 "supervisor": {"pid": 78}, "cell_result": None}
        documents = {"owner.json": owner, "CHILD-RESULT.json": child, "cell/CELL-RESULT.json": None}
        with self.assertRaisesRegex(ValueError, "original owner clock"):
            runner.original_links(launch, request["command"], {}, {"owner.json.request.json": raw}, documents)

    def test_raw_empty_evidence_stays_empty_and_absence_stays_absent(self):
        empty = self.root / "empty"; empty.write_bytes(b""); empty.chmod(0o600)
        row, raw = runner.raw_evidence(empty)
        self.assertTrue(row["present"]); self.assertEqual(raw, b""); self.assertEqual(row["bytes"], 0)
        self.assertIsNone(runner.evidence_reference(row))
        row, raw = runner.raw_evidence(self.root / "missing")
        self.assertIsNone(raw); self.assertFalse(row["present"])

    def test_combined_admission_keeps_all_auxiliary_and_checks_both_sources(self):
        original = types.SimpleNamespace(command=["/actual/fixture"], cwd="/fixture", environment={}, catalog_raw=b"fixture",
                     binding={"auxiliary_inventory": [{"name": "one"}, {"name": "two"}]})
        original.check_parent = lambda: deepcopy(original.binding)
        support = types.SimpleNamespace(binding={"synthetic": "support"})
        support.check_files = lambda: deepcopy(support.binding)
        combined = runner.CombinedAdmission(original, support, {"commit": "a", "tree": "b", "inventory": {}})
        self.assertEqual(combined.check_parent()["auxiliary_inventory"], original.binding["auxiliary_inventory"])
        support.binding["synthetic"] = "changed"
        with self.assertRaisesRegex(ValueError, "prepared support changed"):
            combined.check_parent()

    def test_provider_non_elf_or_wrong_actual_version_refused_before_constructor(self):
        plan = self.plan(); constructor = mock.Mock()
        module = types.SimpleNamespace(MaintenanceProvider=constructor)
        with self.assertRaisesRegex(ValueError, "native provider image"):
            runner.provider_admission(plan, runner.References(), module)
        raw = bytearray(64); raw[:7] = b"\x7fELF\x02\x01\x01"; raw[18:20] = b"\x3e\x00"
        plan["provider"]["binary"] = self.file(bytes(raw), 0o500)
        identity = {key: plan["provider"]["binary"][key] for key in ("path", "bytes", "sha256")}
        plan["provider"]["version_observation"] = self.document({"returncode": 0, "stdout": "codex-cli 0.144.1\n",
                                             "stderr": "", "cli_identity": identity})
        with self.assertRaisesRegex(ValueError, "exact provider version"):
            runner.provider_admission(plan, runner.References(), module)
        constructor.assert_not_called()

    def test_separately_charged_preparation_does_not_invent_missing_usage(self):
        plan = self.plan()
        ledger = {"schema": "hepta.hia.maintenance-shared-preparation.v3",
                  "scope": "outside-each-cell-separately-charged", "receipts": [self.file(b"actual fixture raw")],
                  "costs": {"measured_wall_ns": 12, "known_model_tokens": None,
                            "model_usage_complete": False, "billed_cost": None}}
        plan["shared_preparation"] = self.document(ledger)
        result = runner.preparation(plan, runner.References())
        self.assertIsNone(result["document"]["costs"]["known_model_tokens"])
        self.assertFalse(result["grants_extra_cell_time_or_tokens"])
        ledger["costs"]["model_usage_complete"] = True
        plan["shared_preparation"] = self.document(ledger)
        with self.assertRaisesRegex(ValueError, "cannot become zero"):
            runner.preparation(plan, runner.References())

    def test_heldout_task_cannot_be_its_own_calibration(self):
        plan = self.plan()
        with self.assertRaisesRegex(ValueError, "same-arm calibration phase"):
            runner.calibrations([plan["cells"][8]["id"]], "fixed", plan, None, runner.References())

    def test_calibration_and_heldout_complete_task_sets_must_be_disjoint(self):
        plan = self.plan()
        for index in range(8, 12):
            plan["cells"][index]["public"] = plan["cells"][0]["public"]
        with self.assertRaisesRegex(ValueError, "separate calibration and held-out"):
            self.validate(plan)

    def test_heldout_requires_both_same_arm_original_calibration_ids(self):
        plan = self.plan()
        for keys in ([], ["task.0.fixed"], ["task.0.greedy", "task.1.greedy"],
                     ["task.0.fixed", "task.2.fixed"], ["invented.0", "invented.1"]):
            changed = deepcopy(plan); changed["cells"][8]["calibration"] = keys
            with self.subTest(keys=keys), self.assertRaisesRegex(ValueError, "both frozen same-arm calibrations"):
                self.validate(changed)

    def test_calibration_phase_never_reads_a_heldout_outcome(self):
        plan = self.plan(); plan["cells"][0]["calibration"] = ["task.2.fixed"]
        with self.assertRaisesRegex(ValueError, "never reads heldout"):
            self.validate(plan)

    def test_future_calibration_receipt_digest_cannot_be_invented_in_plan(self):
        plan = self.plan(); plan["cells"][8]["calibration"] = [self.file(b"invented future result")]
        with self.assertRaisesRegex(ValueError, "never invent a future receipt hash"):
            self.validate(plan)

    def test_missing_or_unknown_original_calibration_blocks_heldout(self):
        plan = self.plan()
        with self.assertRaises(FileNotFoundError):
            runner.calibrations(["task.0.fixed"], "fixed", plan, None, runner.References())
        output = Path(plan["output_root"]) / "task.0.fixed"; output.mkdir(parents=True)
        (output / "RUNNER-RESULT.json").write_bytes(runner.encoded({"schema": runner.SCHEMA,
             "status": "unknown", "phase": "calibration", "cell_id": "task.0.fixed"}))
        (output / "RUNNER-RESULT.json").chmod(0o400)
        with self.assertRaisesRegex(ValueError, "distinct previously settled"):
            runner.calibrations(["task.0.fixed"], "fixed", plan, None, runner.References())

    def test_admission_log_preserves_partial_original_endpoints(self):
        log = runner.AdmissionLog(self.root, {"origin_ns": 1, "deadline_ns": 2, "boot_id": "fixture"}, "heldout")
        log.write("first"); log.write("refused", model_usage_complete=False); log.close()
        rows = [json.loads(raw) for raw in log.path.read_bytes().splitlines()]
        self.assertEqual([row["sequence"] for row in rows], [1, 2])
        self.assertFalse(rows[1]["model_usage_complete"])
        self.assertEqual([row["phase"] for row in rows], ["heldout", "heldout"])
        with self.assertRaises(FileExistsError):
            runner.AdmissionLog(self.root, {}, "heldout")

    def study_fixture(self):
        root = self.root / "study-source"; root.mkdir()
        (root / "tools").mkdir()
        sources = {runner.SELF: b"value = 'synthetic runner'\n", runner.OWNER: b"value = 'synthetic owner'\n",
                   "tools/another.py": b"value = 'complete source'\n", runner.PROTOCOL: b"{}"}
        files = {}
        for name, raw in sources.items():
            path = root / name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw); path.chmod(0o644)
            files[name] = source_row(raw)
        selected = {"root": str(root), "commit": "a" * 40, "tree": "b" * 40,
                    "inventory": self.document({"schema": runner.STUDY_SCHEMA,
                        "commit": "a" * 40, "tree": "b" * 40, "files": files})}
        def fake_git(_root, *args):
            self.assertEqual(_root, root)
            if args == ("rev-parse", "HEAD"):
                return b"a" * 40 + b"\n"
            if args == ("rev-parse", "HEAD^{tree}"):
                return b"b" * 40 + b"\n"
            if args == ("ls-tree", "-r", "-z", "a" * 40):
                return b"".join(b"100644 blob " + row["git_blob"].encode() + b"\t" + name.encode() + b"\0"
                                for name, row in sorted(files.items()))
            raise AssertionError(args)
        return selected, files, fake_git

    def test_complete_study_file_mutation_refused_after_admission(self):
        selected, _, fake_git = self.study_fixture()
        with mock.patch.object(runner, "git", fake_git):
            study = runner.Study(selected)
            (Path(selected["root"]) / "tools/another.py").write_bytes(b"value = 'different bytes'\n")
            with self.assertRaisesRegex(ValueError, "whole study source bytes"):
                study.check()

    def test_study_inventory_cannot_omit_a_git_source(self):
        selected, _, fake_git = self.study_fixture()
        raw = Path(selected["inventory"]["path"]).read_bytes(); value = json.loads(raw)
        del value["files"]["tools/another.py"]
        selected["inventory"] = self.document(value)
        with mock.patch.object(runner, "git", fake_git), self.assertRaisesRegex(ValueError, "omitted or added"):
            runner.Study(selected)

    def test_study_physical_source_replacement_refused_with_equal_bytes(self):
        selected, _, fake_git = self.study_fixture()
        with mock.patch.object(runner, "git", fake_git):
            study = runner.Study(selected)
            path = Path(selected["root"]) / "tools/another.py"
            raw = path.read_bytes(); path.rename(path.with_name("previous-file"))
            path.write_bytes(raw); path.chmod(0o644)
            with self.assertRaisesRegex(ValueError, "physical custody"):
                study.check()

    def test_self_reported_pass_without_complete_owner_is_unknown(self):
        child = {"status": "completed", "run_cell_entered": True, "complete_terminal_readback": True}
        cell = {"status": "completed", "costs": {"model_usage_complete": True,
                "pending_phase": None, "child_measurement_within_original_budget": True}}
        self.assertEqual(runner.classify({"status": "OWNED_PROCESS_COMPLETED"}, b"{}", child, cell), "unknown")

    def calibration_provider_fixture(self, *, missing_usage=False, wrong_stdin=False, tokens=30, calibration=()):
        # This is deliberately a file fixture, not an executed provider. It uses
        # the real observer's five-counter parser and complete prompt encoder.
        sys.path.insert(0, str(ROOT))
        try:
            provider = importlib.import_module("tools.hia_maintenance_provider")
        finally:
            sys.path.remove(str(ROOT))
        self.assertEqual(Path(provider.__file__).resolve(), ROOT / "tools/hia_maintenance_provider.py")
        plan = self.plan(); root = self.root / "calibration-cell"; root.mkdir()
        (root / "objects").mkdir(); output = root / "provider.1"; output.mkdir()
        (output / "cwd").mkdir(); (output / "transport").mkdir()
        public = {key: "synthetic " + key for key in provider.PUBLIC_FIELDS}
        public["id"] = "synthetic-calibration"; grammar = "synthetic normative grammar"
        identity = {key: plan["provider"]["binary"][key] for key in ("path", "bytes", "sha256")}
        version = {"returncode": 0, "stdout": "codex-cli 0.159.2\n", "stderr": "", "cli_identity": identity}
        plan["provider"]["version_observation"] = self.document(version)
        request = provider.request_document(public, [], {"remaining_tokens": tokens}, grammar, calibration=calibration)
        usage = {"input_tokens": 10, "cached_input_tokens": 4, "cache_write_input_tokens": 3,
                 "output_tokens": 7, "reasoning_output_tokens": 2}
        events = [{"type": "thread.started", "thread_id": "synthetic-fixture-thread"},
                  {"type": "turn.started"}, {"type": "item.completed", "item": {
                  "id": "a", "type": "agent_message", "text": json.dumps({"assembly": None, "reason": "fixture"})}}]
        if not missing_usage:
            events.append({"type": "turn.completed", "usage": usage})
        streams = {"stdin.raw": b"foreign private prompt" if wrong_stdin else provider.prompt_bytes(request),
                   "stdout.raw": b"\n".join(provider.encoded(event) for event in events) + b"\n", "stderr.raw": b""}
        def object_raw(raw):
            key = sha256(raw).hexdigest(); path = root / "objects" / key
            if not path.exists():
                path.write_bytes(raw); path.chmod(0o400)
            return key
        request_key = object_raw(provider.encoded(request))
        command = provider.command(plan["provider"]["binary"]["path"], plan["provider"]["model"], output)
        process = {"argv": command, "cwd": str(output / "cwd"), "status": "exited", "returncode": 0,
                   "leader_reaped": True, "cleanup_confirmed": True, "streams_complete": True,
                   "wall_ns": 50, "files": {}}
        raw_rows = {}
        for name, raw in streams.items():
            path = output / "transport" / name; path.write_bytes(raw); path.chmod(0o600)
            process["files"][name] = {"path": str(path), **runner.pin(raw)}
            raw_rows[name] = {**runner.pin(raw), "chunks": [object_raw(raw)] if raw else []}
        path = output / "transport/PROCESS.json"; path.write_bytes(runner.encoded(process) + b"\n"); path.chmod(0o600)
        actual = {"schema": provider.SCHEMA, "provider": {"cli_identity": identity, "model": plan["provider"]["model"],
                   "version_observation": version, "client_profile": "codex-0.159.2"},
                  "request_sha256": request_key, "provider_process_and_usage_settled": True,
                  "within_original_remaining_allowance": tokens >= 17,
                  "process": process, "argv": command, "cli_identity_after": identity,
                  "raw": raw_rows, "usage": usage, "charged_model_tokens": 17,
                  "remaining_wall_ns": 1000, "remaining_tokens": tokens,
                  "status": "completed" if tokens >= 17 else "failed"}
        turn = {"index": 1, "receipt": actual, "receipt_sha256": object_raw(runner.encoded(actual))}
        return root, turn, public, grammar, plan, provider, object_raw

    def check_calibration_fixture(self, fixture, *, settled_failure=False, expected_calibration=()):
        root, turn, public, grammar, plan, provider, _ = fixture
        refs = runner.References()
        value = runner.calibration_turn(root, turn, 1, public, grammar, plan, provider, refs,
                                        settled_failure=settled_failure, expected_calibration=expected_calibration)
        refs.terminal()
        return value, refs

    def test_calibration_reads_real_process_files_and_five_counter_parser(self):
        fixture = self.calibration_provider_fixture()
        value, refs = self.check_calibration_fixture(fixture)
        self.assertEqual(value, 17)
        self.assertTrue(refs.empty_rows)
        self.assertTrue(any(name.endswith("PROCESS.json") for name in refs.rows))
        self.assertTrue(any(name.endswith("stdin.raw") for name in refs.rows))

    def test_heldout_turn_matches_both_original_calibration_feedback_values(self):
        feedback = [{"fixture_only": "settled calibration one"}, {"fixture_only": "settled calibration two"}]
        fixture = self.calibration_provider_fixture(calibration=feedback)
        value, _ = self.check_calibration_fixture(fixture, expected_calibration=feedback)
        self.assertEqual(value, 17)
        for wrong in ((), feedback[:1], list(reversed(feedback)),
                      [feedback[0], {"fixture_only": "unrelated calibration"}]):
            with self.subTest(wrong=wrong), self.assertRaisesRegex(ValueError, "foreign task, feedback"):
                self.check_calibration_fixture(fixture, expected_calibration=wrong)

    def test_calibration_missing_raw_terminal_usage_cannot_become_zero(self):
        fixture = self.calibration_provider_fixture(missing_usage=True)
        with self.assertRaisesRegex(ValueError, "usage cannot be inferred"):
            self.check_calibration_fixture(fixture)

    def test_calibration_declared_usage_cannot_replace_full_original_counters(self):
        fixture = self.calibration_provider_fixture()
        _, turn, _, _, _, _, object_raw = fixture
        turn["receipt"]["usage"]["cache_write_input_tokens"] = 0
        turn["receipt"]["charged_model_tokens"] = 17
        turn["receipt_sha256"] = object_raw(runner.encoded(turn["receipt"]))
        with self.assertRaisesRegex(ValueError, "usage cannot be inferred"):
            self.check_calibration_fixture(fixture)

    def test_calibration_source_prompt_must_equal_actual_original_stdin(self):
        fixture = self.calibration_provider_fixture(wrong_stdin=True)
        with self.assertRaisesRegex(ValueError, "stdin differs"):
            self.check_calibration_fixture(fixture)

    def test_calibration_settled_flag_cannot_replace_actual_process_receipt(self):
        fixture = self.calibration_provider_fixture()
        root = fixture[0]; path = root / "provider.1/transport/PROCESS.json"
        value = json.loads(path.read_bytes()); value["cleanup_confirmed"] = False
        path.write_bytes(runner.encoded(value) + b"\n")
        with self.assertRaisesRegex(ValueError, "actual original provider process"):
            self.check_calibration_fixture(fixture)

    def test_calibration_keeps_known_overrun_failed_with_complete_cost(self):
        fixture = self.calibration_provider_fixture(tokens=1)
        with self.assertRaisesRegex(ValueError, "original failure accounting"):
            self.check_calibration_fixture(fixture)
        value, _ = self.check_calibration_fixture(fixture, settled_failure=True)
        self.assertEqual(value, 17)
        self.assertEqual(fixture[1]["receipt"]["status"], "failed")
        self.assertFalse(fixture[1]["receipt"]["within_original_remaining_allowance"])

    def test_calibration_empty_stream_remains_original_empty_until_terminal(self):
        fixture = self.calibration_provider_fixture()
        _, refs = self.check_calibration_fixture(fixture)
        (fixture[0] / "provider.1/transport/stderr.raw").write_bytes(b"late original bytes")
        with self.assertRaises(ValueError):
            refs.terminal()

    def test_settled_calibration_failure_and_public_refusals_are_not_discarded(self):
        cell = {"status": "failed", "native_outcomes_complete": True,
                "original_pending_mcp_request": None,
                "costs": {"model_usage_complete": True, "pending_phase": None, "known_model_tokens": 40000},
                "error": {"type": "ValueError", "message": "known token allowance exceeded"},
                "proposals": [{"attempt": 1, "status": "rejected", "tool": "hia_candidate",
                               "response": {"status": "rejected", "error": "public refusal"}},
                              {"feedback": {"attempt": 2, "status": "completed", "public_measurements": [123]}}],
                "provider_turns": [{"index": 3, "receipt": {"recoverable_content_rejection": True,
                                                           "content_error": "known public syntax refusal"}}]}
        feedback = runner.calibration_feedback("a" * 64, cell)
        self.assertEqual(feedback["calibration_status"], "failed")
        self.assertEqual(len(feedback["settled_feedback"]), 2)
        self.assertEqual(feedback["public_model_refusals"][0]["status"], "rejected")
        self.assertEqual(feedback["observed_costs"]["known_model_tokens"], 40000)
        self.assertNotIn("arm", feedback)
        for change in ({"status": "unknown"}, {"native_outcomes_complete": False},
                       {"original_pending_mcp_request": {"job": "unknown"}}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "unknown or partial"):
                runner.calibration_feedback("a" * 64, {**cell, **change})

    def origin_links_fixture(self, change=None):
        launch, request, request_raw, owner = self.owner_fixture()
        public = self.document({"id": "synthetic-origin-task"})
        launch.update(cell_id="fixture", arm="fixed", public_task=public)
        origin = {"schema": "hepta.hia.maintenance-cell-origin.v3", "cell_id": "fixture",
                  "arm": "fixed", "scope": "learner", "cohort": "heldout", "task_id": "synthetic-origin-task",
                  "origin_ns": request["started_ns"], "deadline_ns": request["deadline_ns"],
                  "boot_id": launch["boot_id"], "budget": {"wall_ns": runner.BUDGET["wall_ns"], "model_tokens": 32768}}
        if change:
            change(origin)
        origin_ref = self.document(origin, 0o400)
        origin_row, origin_raw = runner.raw_evidence(Path(origin_ref["path"]))
        cell = {"schema": "hepta.hia.maintenance-cell.v3", "cell_id": "fixture", "task_id": "synthetic-origin-task",
                "arm": "fixed", "phase": "heldout", "public_task_sha256": public["sha256"],
                "costs": {"scope": "learner", "cohort": "heldout", "original_deadline_ns": request["deadline_ns"]}}
        cell_ref = self.document(cell, 0o400); cell_row, _ = runner.raw_evidence(Path(cell_ref["path"]))
        keys = ("path", "bytes", "sha256", "mode", "physical")
        child = {"schema": runner.SCHEMA, "cell_id": "fixture", "phase": "heldout",
                 "launch_sha256": sha256(runner.encoded(launch)).hexdigest(), "owner_request": runner.pin(request_raw),
                 "owner_interval": {"origin_ns": request["started_ns"], "deadline_ns": request["deadline_ns"],
                                    "boot_id": launch["boot_id"]}, "supervisor": {"pid": owner["supervisor_pid"]},
                 "cell_result": {k: cell_row[k] for k in keys}, "cell_origin": {k: origin_row[k] for k in keys}}
        return launch, request["command"], {"cell/CELL-RESULT.json": cell_row, "cell/CELL-ORIGIN.json": origin_row}, \
            {"owner.json.request.json": request_raw, "cell/CELL-ORIGIN.json": origin_raw}, \
            {"owner.json": owner, "CHILD-RESULT.json": child, "cell/CELL-RESULT.json": cell}

    def test_immutable_cell_origin_matches_actual_owner_phase_clock_and_budget(self):
        runner.original_links(*self.origin_links_fixture())
        for change in (lambda origin: origin.update(cohort="calibration"),
                       lambda origin: origin.update(origin_ns=origin["origin_ns"] + 1),
                       lambda origin: origin["budget"].update(wall_ns=float(runner.BUDGET["wall_ns"]))):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "immutable cell origin"):
                runner.original_links(*self.origin_links_fixture(change))

    def test_missing_original_cell_origin_is_never_synthesized(self):
        args = list(self.origin_links_fixture())
        del args[2]["cell/CELL-ORIGIN.json"]
        with self.assertRaises(KeyError):
            runner.original_links(*args)

    def test_captured_bootstrap_ignores_valid_timestamp_pyc(self):
        path = self.root / "shadow.py"
        marker = self.root / "evil-executed"
        evil = "from pathlib import Path\nPath(" + repr(str(marker)) + ").write_text('evil')\ndef child_main(packet): return 7\n"
        good = "def child_main(packet): return 0\n"
        length = max(len(evil), len(good))
        evil = evil.ljust(length, " "); good = good.ljust(length, " ")
        path.write_text(evil); stamp = path.stat()
        py_compile.compile(str(path), doraise=True, invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
        path.write_text(good); os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
        done = subprocess.run([sys.executable, "-I", "-B", "-c", runner.bootstrap(good.encode(), {}, path)],
                              capture_output=True, timeout=5)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertFalse(marker.exists())

    def test_actual_original_owner_carries_clock_into_harmless_python_child(self):
        owner_path = ROOT / runner.OWNER
        owner_raw = owner_path.read_bytes()
        self.assertEqual(sha256(owner_raw).hexdigest(), runner.OWNER_SHA256)
        owner = runner.load_frozen(ROOT, runner.OWNER, source_row(owner_raw), "_runner_controls_actual_original_owner")
        self.addCleanup(sys.modules.pop, "_runner_controls_actual_original_owner", None)
        output = self.root / "owned-clock"; output.mkdir(mode=0o700)
        launch = {"output": str(output), "study": {"root": str(ROOT)},
                  "created_ns": runner.time.monotonic_ns(), "boot_id": runner.boot_id(),
                  "launcher": runner.process_identity(os.getpid()), "child_environment": deepcopy(runner.ENVIRONMENT)}
        raw = runner.encoded(launch); runner.create(output / "LAUNCH.json", raw)
        code = ("import base64,types,sys,pathlib\n"
                "m=types.ModuleType('_actual_original_clock_fixture');m.__file__=" + repr(str(PATH)) + "\n"
                "sys.modules[m.__name__]=m\n"
                "exec(compile(base64.b64decode(" + repr(runner.base64.b64encode(PATH.read_bytes()).decode())
                + "),m.__file__,'exec'),m.__dict__)\n"
                "out=pathlib.Path(" + repr(str(output)) + ")\n"
                "launch=m.strict_json((out/'LAUNCH.json').read_bytes())\n"
                "interval,raw,supervisor=m.owned_interval(out,launch," + repr(sha256(raw).hexdigest()) + ")\n"
                "m.create(out/'CLOCK.json',m.encoded({'interval':interval,'request':m.pin(raw),'supervisor':supervisor}))\n")
        response = owner.run_owned([sys.executable, "-I", "-B", "-c", code], cwd=ROOT,
                env=launch["child_environment"], stdout_path=output / "child.stdout",
                stderr_path=output / "child.stderr", receipt_path=output / "owner.json",
                qualification_seconds=180, cleanup_seconds=3)
        self.assertEqual(response["status"], "OWNED_PROCESS_COMPLETED", (output / "child.stderr").read_bytes())
        request_raw = (output / "owner.json.request.json").read_bytes()
        request = json.loads(request_raw); observed = json.loads((output / "CLOCK.json").read_bytes())
        self.assertEqual(observed["interval"]["origin_ns"], request["started_ns"])
        self.assertEqual(observed["interval"]["deadline_ns"], request["deadline_ns"])
        self.assertEqual(request["deadline_ns"] - request["started_ns"], runner.BUDGET["wall_ns"])
        self.assertEqual(observed["request"], runner.pin(request_raw))
        self.assertTrue(runner.complete_owner(response, request_raw))
        self.assertTrue(response["cleanup"]["observed_echild"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
