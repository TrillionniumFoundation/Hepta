"""Finite source and file controls for the explicit current app-server runner.

All plans below are schema-only neutral records, with no task program, oracle,
qualified parent, provider process or study grant. Delegate controls use named
recorders and never construct a ProviderAdmission or ParentAdmission.
"""
from __future__ import annotations

import argparse
import ast
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha1, sha256
import importlib.util
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import types
import unittest
from unittest.mock import patch, Mock

_ARGUMENTS = argparse.ArgumentParser(add_help=False)
_ARGUMENTS.add_argument("--source-root", required=True, type=Path)
_ARGUMENTS.add_argument("--legacy-runner", required=True, type=Path)
_OPTIONS, _REST = _ARGUMENTS.parse_known_args()
sys.argv = [sys.argv[0], *_REST]
ROOT = _OPTIONS.source_root.resolve(strict=True)
sys.path.insert(0, str(ROOT))
_PATH = ROOT / "tools/hia_maintenance_current_runner.py"
_SPEC = importlib.util.spec_from_file_location("_current_runner_finite_subject", _PATH)
R = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(R)
from tools import hia_maintenance_app_server_readback as READBACK
from tools import hia_maintenance_app_server_admission as ADMISSION

RAW = _PATH.read_bytes()
OLD = _OPTIONS.legacy_runner.read_bytes()
HISTORICAL = (ROOT / R.PROTOCOL).read_bytes()
DRAFT = (ROOT / R.CURRENT_PROFILE).read_bytes()


def reference(path, content=None, *, extent=17, mode=0o400, key="a"):
    return {"path": str(path), "bytes": extent if content is None else len(content),
            "sha256": key * 64 if content is None else sha256(content).hexdigest(),
            "mode": mode}


def selection(root):
    return {"schema": R.PROVIDER_SELECTION_SCHEMA, "profile": R.PROVIDER_PROFILE,
        "binary": reference(root / "native-codex", extent=286754152, mode=0o755),
        "model": "gpt-6.1-sol",
        "version_observation": reference(root / "VERSION.json", key="b"),
        "state_seed": reference(root / "SEED.json", key="c"),
        "normal_environment": reference(root / "NORMAL.json", key="d"),
        "disabled_mcp_servers": ["hepta-paper-cloud", "node_repl"],
        "evidence_layout": R.PROVIDER_EVIDENCE_LAYOUT}


def neutral_plan(root):
    """Closed shape only; no files exist at any public-task reference."""
    study = root / "study"
    support = root / "support"
    cells = []
    for phase, count in R.TASK_COUNTS.items():
        for number in range(count):
            ordinal = number + (0 if phase == "calibration" else 2)
            public = reference(root / "schema-only-public" / (str(ordinal) + ".json"))
            public["sha256"] = format(ordinal + 1, "064x")
            for arm in R.ARMS:
                cells.append({"id": phase + "-" + str(number) + "-" + arm,
                    "arm": arm, "phase": phase, "public": deepcopy(public), "calibration": []})
    for row in cells:
        if row["phase"] == "heldout":
            row["calibration"] = sorted(other["id"] for other in cells
                if other["phase"] == "calibration" and other["arm"] == row["arm"])
    return {"schema": R.PLAN_SCHEMA,
        "study": {"root": str(study), "commit": "1" * 40, "tree": "2" * 40,
                  "inventory": reference(root / "STUDY.json")},
        "parent": {"runtime_source": str(root / "runtime"), "frontend_source": str(root / "frontend"),
            "hepta_source": str(root / "distribution"), "campaign": str(root / "campaign"),
            "outer_sha256": "3" * 64, "binding_sha256": "4" * 64,
            "source_selection": reference(root / "SOURCE-SELECTION.json", key="e"),
            "release_archive": reference(root / "RELEASE.zip")},
        "provider": selection(root), "grammar": reference(root / "GRAMMAR.txt"),
        "support": {"output": str(support), "manifest": reference(support / "SUPPORT.json"),
                    "binding_sha256": "a" * 64},
        "cells": cells, "budget": deepcopy(R.BUDGET), "output_root": str(root / "outputs"),
        "shared_preparation": reference(root / "PREPARATION.json"),
        "audit_commitment_sha256": "f" * 64,
        "current_profile": reference(study / R.CURRENT_PROFILE, mode=0o644)}


def validate(plan):
    raw = R.encoded(plan)
    return R.validate_plan(raw, sha256(raw).hexdigest())


def frozen_shape(plan):
    value = json.loads(DRAFT)
    value["status"] = "FROZEN"
    value["parent"]["source_selection_sha256"] = plan["parent"]["source_selection"]["sha256"]
    return value


def check_profile(plan, value):
    raw = R.encoded(value)
    selected = deepcopy(plan)
    selected["current_profile"].update(R.pin(raw))
    return R.validate_current_profile(raw, selected, HISTORICAL)


def normal_file(root, selected, variables):
    value = {"schema": "hepta.hia.maintenance-normal-client-environment.v1",
        "variables": deepcopy(variables),
        "cli_identity": {key: selected["binary"][key] for key in ("path", "bytes", "sha256")},
        "version_observation_sha256": selected["version_observation"]["sha256"],
        "source_job": "neutral-schema-observation-no-native"}
    path = root / "normal-environment.json"
    raw = R.encoded(value)
    path.write_bytes(raw)
    path.chmod(0o600)
    selected = deepcopy(selected)
    selected["normal_environment"] = reference(path, raw, mode=0o600)
    return selected, value


class PassiveReferences:
    def __init__(self):
        self.seen = []

    def retain_provider(self, value):
        self.seen.append(value)


class CurrentRunnerControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-current-runner-neutral-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve(strict=True)
        self.plan = neutral_plan(self.root)

    def test_complete_40_schema_rows_preserve_two_plus_eight_and_four_arms(self):
        got = validate(self.plan)
        self.assertEqual(got, self.plan)
        self.assertEqual(len(got["cells"]), 40)
        self.assertEqual(sum(r["phase"] == "calibration" for r in got["cells"]), 8)
        self.assertEqual(sum(r["phase"] == "heldout" for r in got["cells"]), 32)
        self.assertFalse((self.root / "schema-only-public").exists())

    def test_original_budgets_and_every_complete_cell_are_mandatory(self):
        for key in R.BUDGET:
            for value in (True, R.BUDGET[key] + 1):
                plan = deepcopy(self.plan)
                plan["budget"][key] = value
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    validate(plan)
        for count in (0, 24, 36, 39):
            plan = deepcopy(self.plan)
            plan["cells"] = plan["cells"][:count]
            with self.subTest(count=count), self.assertRaises(ValueError):
                validate(plan)

    def test_same_arm_original_calibrations_are_required_without_future_hashes(self):
        for change in ("empty", "other-arm", "receipt", "calibration-reads-feedback"):
            plan = deepcopy(self.plan)
            held = next(row for row in plan["cells"] if row["phase"] == "heldout")
            if change == "empty":
                held["calibration"] = []
            elif change == "other-arm":
                held["calibration"][0] = "calibration-0-ndu"
            elif change == "receipt":
                held["calibration"] = [{"sha256": "a" * 64}]
            else:
                plan["cells"][0]["calibration"] = [held["id"]]
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate(plan)

    def test_current_parent_closed_shape_requires_frontend_selection_and_archive(self):
        for name in ("frontend_source", "source_selection", "release_archive"):
            plan = deepcopy(self.plan)
            del plan["parent"][name]
            with self.subTest(name=name), self.assertRaises(ValueError):
                validate(plan)
        plan = deepcopy(self.plan)
        plan["parent"]["source_selection"]["bytes"] = 65537
        with self.assertRaises(ValueError):
            validate(plan)
        plan = deepcopy(self.plan)
        plan["parent"]["legacy_parent"] = {}
        with self.assertRaises(ValueError):
            validate(plan)

    def test_profile_must_name_exact_tracked_study_path_and_mode(self):
        for path, mode in ((self.root / "PROFILE.json", 0o644),
                           (Path(self.plan["current_profile"]["path"]), 0o600)):
            plan = deepcopy(self.plan)
            plan["current_profile"].update(path=str(path), mode=mode)
            with self.subTest(path=path, mode=mode), self.assertRaises(ValueError):
                validate(plan)
        plan = deepcopy(self.plan)
        plan["output_root"] = str(Path(plan["parent"]["frontend_source"]) / "output")
        with self.assertRaises(ValueError):
            validate(plan)

    def test_legacy_exec_and_fabricated_process_layout_are_rejected(self):
        for field, value in (("schema", "hepta.hia.maintenance-runner.v3"),
                             ("profile", "codex-0.159.2"), ("evidence_layout", "PROCESS.json")):
            chosen = deepcopy(self.plan["provider"])
            chosen[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                R.validate_provider_selection(chosen)
        chosen = deepcopy(self.plan["provider"])
        chosen["stdin.raw"] = reference(self.root / "invented")
        with self.assertRaises(ValueError):
            R.validate_provider_selection(chosen)

    def test_actual_cli_extent_uses_original_512_mib_boundary_without_binary_execution(self):
        chosen = self.plan["provider"]
        self.assertEqual(R.validate_provider_selection(chosen), READBACK.validate_selection(chosen))
        self.assertEqual(chosen["binary"]["bytes"], 286754152)
        for extent in (True, 0, (512 << 20) + 1):
            bad = deepcopy(chosen)
            bad["binary"]["bytes"] = extent
            with self.subTest(extent=extent), self.assertRaises(ValueError):
                R.validate_provider_selection(bad)
        bad = deepcopy(chosen)
        bad["binary"]["mode"] = 0o644
        with self.assertRaises(ValueError):
            R.validate_provider_selection(bad)
        self.assertFalse(Path(chosen["binary"]["path"]).exists())

    def test_observed_mcp_names_are_complete_sorted_unique_and_exact_grammar(self):
        for names in (["node_repl", "hepta-paper-cloud"], ["node_repl", "node_repl"],
                      ["x.y"], [False], ["x" * 129], ["x" + str(n) for n in range(65)]):
            chosen = deepcopy(self.plan["provider"])
            chosen["disabled_mcp_servers"] = names
            with self.subTest(names=names), self.assertRaises(ValueError):
                R.validate_provider_selection(chosen)

    def test_published_draft_profile_prevents_execution(self):
        value = json.loads(DRAFT)
        self.assertEqual(value["status"], "DRAFT")
        self.assertIsNone(value["parent"]["source_selection_sha256"])
        with self.assertRaisesRegex(ValueError, "draft"):
            check_profile(self.plan, value)

    def test_neutral_frozen_shape_retains_original_protocol_without_minting_parent(self):
        value = frozen_shape(self.plan)
        self.assertEqual(check_profile(self.plan, value), value)
        self.assertEqual(value["base_protocol"]["git_blob"],
            sha1(b"blob " + str(len(HISTORICAL)).encode() + b"\0" + HISTORICAL).hexdigest())
        self.assertEqual(value["provider"]["charged_fields"], ["input_tokens", "output_tokens"])

    def test_profile_boolean_usage_and_source_commitment_cannot_be_relabelled(self):
        mutations = (
            ("old_records_remain_separate", False),
            ("contains_private_task_material", 0),
            ("provider", {"unknown_usage_is_zero": True}),
            ("provider", {"all_six_original_counters_retained": 1}),
            ("parent", {"source_selection_sha256": "b" * 64}),
            ("parent", {"supplemental_source_profile": "whole-runtime"}),
            ("base_protocol", {"bytes": len(HISTORICAL) + 1}),
            ("base_protocol", {"git_blob": "1" * 40}),
        )
        for key, item in mutations:
            value = frozen_shape(self.plan)
            if isinstance(item, dict):
                value[key].update(item)
            else:
                value[key] = item
            with self.subTest(key=key, item=item), self.assertRaises(ValueError):
                check_profile(self.plan, value)

    def test_complete_protocol_reader_uses_two_explicit_source_files(self):
        study_root = self.root / "protocol-only-source"
        plan = deepcopy(self.plan)
        plan["study"]["root"] = str(study_root)
        value = frozen_shape(plan)
        raw = R.encoded(value)
        files = {}
        for name, data in ((R.PROTOCOL, HISTORICAL), (R.CURRENT_PROFILE, raw)):
            path = study_root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            path.chmod(0o644)
            files[name] = {**R.pin(data), "mode": 0o644,
                "git_blob": sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()}
        plan["current_profile"] = reference(study_root / R.CURRENT_PROFILE, raw, mode=0o644)
        study = types.SimpleNamespace(root=study_root, files=files)
        observed = R.protocol_admission(study, plan, None)
        self.assertTrue(observed["original_budgets_and_cohorts_retained"])
        self.assertTrue(observed["historical_parent_and_exec_profile_not_relabelled"])
        self.assertEqual(observed["historical_protocol"]["sha256"], sha256(HISTORICAL).hexdigest())
        (study_root / R.CURRENT_PROFILE).write_bytes(DRAFT)
        with self.assertRaises(ValueError):
            R.protocol_admission(study, plan, None)

    def variables(self):
        return {"PATH": "/usr/bin:/bin", "HOME": str(self.root / "home-not-read"),
            "CODEX_HOME": str(self.root / "codex-home-not-read"), "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"}

    def test_normal_environment_reads_only_frozen_observation_and_preserves_values(self):
        variables = self.variables()
        chosen, _ = normal_file(self.root, self.plan["provider"], variables)
        opened = []
        original_open = os.open

        def tracked(path, *args, **kwargs):
            opened.append(str(path))
            return original_open(path, *args, **kwargs)

        with patch.object(R.os, "environ", dict(variables)), patch.object(R.os, "open", side_effect=tracked):
            env, binding = R.inherited_normal_environment(chosen)
        self.assertEqual(env, {**variables, "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual(opened, [chosen["normal_environment"]["path"]])
        self.assertFalse(binding["home_changed"])
        self.assertFalse(binding["credential_files_read"])
        self.assertFalse(binding["credential_values_copied"])
        self.assertFalse(Path(variables["HOME"]).exists())
        self.assertFalse(Path(variables["CODEX_HOME"]).exists())

    def test_normal_environment_must_equal_actual_whole_allowed_projection(self):
        variables = self.variables()
        chosen, _ = normal_file(self.root, self.plan["provider"], variables)
        for actual in ({**variables, "HOME": str(self.root / "different")},
                       {**variables, "TMPDIR": str(self.root / "new")},
                       {k: v for k, v in variables.items() if k != "CODEX_HOME"}):
            with self.subTest(actual=actual), patch.object(R.os, "environ", actual), self.assertRaises(ValueError):
                R.inherited_normal_environment(chosen)

    def test_present_credential_is_refused_without_reading_its_value(self):
        variables = self.variables()
        chosen, _ = normal_file(self.root, self.plan["provider"], variables)

        class NoSecretValue(dict):
            def __getitem__(self, key):
                if key.endswith("API_KEY"):
                    raise AssertionError("credential value was read")
                return super().__getitem__(key)

        for name in ("OPENAI_API_KEY", "CODEX_API_KEY", "CHATGPT_API_KEY"):
            actual = NoSecretValue({**variables, name: "neutral-never-read"})
            with self.subTest(name=name), patch.object(R.os, "environ", actual), self.assertRaisesRegex(ValueError, "credential"):
                R.inherited_normal_environment(chosen)

    def test_normal_observation_binary_and_version_are_bound(self):
        variables = self.variables()
        chosen, document = normal_file(self.root, self.plan["provider"], variables)
        for key in ("cli_identity", "version_observation_sha256"):
            bad = deepcopy(document)
            bad[key] = "e" * 64
            self.assertNotEqual(bad[key], document[key])
            raw = R.encoded(bad)
            path = Path(chosen["normal_environment"]["path"])
            path.write_bytes(raw)
            local = deepcopy(chosen)
            local["normal_environment"] = reference(path, raw, mode=0o600)
            with self.subTest(key=key), patch.object(R.os, "environ", dict(variables)), self.assertRaises(ValueError):
                R.inherited_normal_environment(local)

    def test_references_reject_equal_bytes_replaced_inode_at_terminal(self):
        path = self.root / "fixed-source"
        path.write_bytes(b"neutral full bytes")
        path.chmod(0o600)
        row = reference(path, path.read_bytes(), mode=0o600)
        refs = R.References()
        refs.read(row)
        refs.terminal()
        path.rename(self.root / "original-inode")
        path.write_bytes(b"neutral full bytes")
        path.chmod(0o600)
        with self.assertRaisesRegex(ValueError, "changed"):
            refs.terminal()

    def test_provider_summary_and_duck_capability_cannot_enter_references(self):
        refs = R.References()
        for value in ({}, types.SimpleNamespace(binding={}, check_files=lambda: {})):
            with self.subTest(value=type(value).__name__), self.assertRaises(ValueError):
                refs.retain_provider(value)
        self.assertEqual(refs.provider_capabilities, [])

    def test_provider_admission_forwards_actual_interval_and_captured_source_once(self):
        refs = PassiveReferences()
        interval = {"origin_ns": 100, "deadline_ns": 180000000100, "boot_id": "neutral"}
        study = types.SimpleNamespace(root=self.root, files={"neutral": {"whole": "source"}})
        sentinel = object()
        method = Mock(return_value=sentinel)
        observed = R.provider_admission(self.plan, refs,
            types.SimpleNamespace(admit_app_server_provider=method), study, interval)
        self.assertIs(observed, sentinel)
        self.assertEqual(refs.seen, [sentinel])
        self.assertEqual(method.call_count, 1)
        supplied = method.call_args.kwargs
        self.assertIs(supplied["original_interval"], interval)
        self.assertIs(supplied["source_files"], study.files)
        self.assertEqual(supplied["selection_raw"], R.encoded(self.plan["provider"]))
        self.assertEqual(supplied["selection_sha256"], sha256(supplied["selection_raw"]).hexdigest())

    def invoke_calibration(self, returned=None, error=None):
        references = PassiveReferences()
        original = {"origin_ns": 100, "deadline_ns": 180000000100, "boot_id": "neutral"}
        study = types.SimpleNamespace(root=self.root, files={"only": "captured-source"})
        callback = Mock(return_value=returned, side_effect=error)
        neutral_module = types.SimpleNamespace(read_app_server_turn=callback)
        feedback = ({"neutral": 1}, {"neutral": 2})
        with patch.object(R.importlib, "import_module", return_value=neutral_module) as imported:
            result = R.calibration_turn(self.root / "old-cell", {"receipt": "neutral"}, 1,
                {"kind": "schema-only"}, "neutral grammar", self.plan, None, references,
                study=study, original_interval=original, provider_parent_pid=37,
                interpreter="/usr/bin/python3", read_deadline_ns=400000000100,
                settled_failure=True, expected_calibration=feedback)
        self.assertEqual(imported.call_args.args, ("tools.hia_maintenance_app_server_admission",))
        return result, callback, references, original, feedback

    def test_known_failed_calibration_keeps_charge_and_both_original_clocks(self):
        sentinel = object()
        returned = {"model_usage_complete": True, "charged_model_tokens": 32769,
                    "provider_readback": sentinel, "status": "failed"}
        result, callback, references, interval, feedback = self.invoke_calibration(returned)
        self.assertEqual(result, 32769)
        self.assertEqual(callback.call_count, 1)
        args = callback.call_args.kwargs
        self.assertIs(args["original_interval"], interval)
        self.assertEqual(args["read_deadline_ns"], 400000000100)
        self.assertEqual(args["provider_parent_pid"], 37)
        self.assertEqual(args["interpreter"], "/usr/bin/python3")
        self.assertIs(args["expected_calibration"], feedback)
        self.assertTrue(args["settled_failure"])
        self.assertEqual(references.seen, [sentinel])

    def test_incomplete_unknown_and_boolean_usage_never_become_zero(self):
        for usage, complete in ((None, False), (0, False), (True, True), (-1, True)):
            with self.subTest(usage=usage, complete=complete), self.assertRaises(ValueError):
                self.invoke_calibration({"model_usage_complete": complete,
                    "charged_model_tokens": usage, "provider_readback": object()})
        failure = READBACK.UnsettledProvider("neutral original owner is incomplete", types.SimpleNamespace(rows={}))
        with self.assertRaises(type(failure)):
            self.invoke_calibration(error=failure)

    def launch_fixture(self, *, environment_failure=False, terminal_change=False):
        plan = deepcopy(self.plan)
        plan["study"]["root"] = str(ROOT)
        plan["current_profile"]["path"] = str(ROOT / R.CURRENT_PROFILE)
        output_root = Path(plan["output_root"])
        output_root.mkdir()
        cell_id = plan["cells"][0]["id"]
        plan_path = self.root / "PLAN.json"
        plan_raw = R.encoded(plan)
        plan_path.write_bytes(plan_raw)
        plan_path.chmod(0o600)
        stamp = (1, 2, 0o100600, 1, 0, 0, len(plan_raw), 4, 5)
        source_stamp = (1, 3, 0o100644, 1, 0, 0, len(RAW), 4, 5)
        owner_raw = (ROOT / R.OWNER).read_bytes()
        owner_stamp = (1, 4, 0o100644, 1, 0, 0, len(owner_raw), 4, 5)
        rows = {R.SELF: {"neutral": True}, R.OWNER: {"neutral": True}}
        fake_owner = types.SimpleNamespace(run_owned=Mock(return_value={"supervisor_returncode": 0}))
        env = {"PATH": "/usr/bin:/bin", "HOME": str(self.root / "normal")}
        binding = {"neutral": "source-captured-observation"}
        env_values = [ValueError("normal observation refused")] if environment_failure else [
            (env, binding), ValueError("terminal environment changed") if terminal_change else (env, binding)]
        actual_read = R.read_regular

        def read(path, maximum=R.LIMIT, mode=None):
            if Path(path) == plan_path:
                return plan_raw, stamp
            if Path(path) == _PATH:
                return RAW, source_stamp
            return actual_read(path, maximum, mode)

        def sources(root, name, row):
            return (RAW, source_stamp) if name == R.SELF else (owner_raw, owner_stamp)

        def original(path):
            name = Path(path).name
            if name == "CHILD-RESULT.json":
                value = {"protocol": {"neutral": True}, "provider_admission": {"neutral": True}}
            elif name == "CELL-RESULT.json":
                value = {"costs": {"known_model_tokens": 14, "model_usage_complete": True}}
            else:
                value = {}
            raw = R.encoded(value)
            return {"path": str(path), **R.pin(raw), "mode": 0o400, "present": True}, raw

        with ExitStack() as guards:
            guards.enter_context(patch.object(R, "validate_plan", return_value=plan))
            guards.enter_context(patch.object(R, "study_manifest", return_value=({"files": rows}, b"{}", ())))
            guards.enter_context(patch.object(R, "source_bytes", side_effect=sources))
            guards.enter_context(patch.object(R, "read_regular", side_effect=read))
            normal = guards.enter_context(patch.object(R, "inherited_normal_environment", side_effect=env_values))
            guards.enter_context(patch.object(R, "load_frozen", return_value=fake_owner))
            guards.enter_context(patch.object(R, "raw_evidence", side_effect=original))
            guards.enter_context(patch.object(R, "original_links", return_value=None))
            guards.enter_context(patch.object(R, "classify", return_value="completed"))
            if environment_failure:
                with self.assertRaisesRegex(ValueError, "normal observation refused"):
                    R.launch_cell(plan_path, sha256(plan_raw).hexdigest(), cell_id)
                self.assertFalse((output_root / cell_id).exists())
                self.assertEqual(fake_owner.run_owned.call_count, 0)
                return None
            result = R.launch_cell(plan_path, sha256(plan_raw).hexdigest(), cell_id)
        self.assertEqual(fake_owner.run_owned.call_count, 1)
        self.assertEqual(fake_owner.run_owned.call_args.kwargs["env"], env)
        self.assertEqual(fake_owner.run_owned.call_args.kwargs["qualification_seconds"], 180)
        self.assertEqual(fake_owner.run_owned.call_args.kwargs["cleanup_seconds"], 3)
        self.assertEqual(normal.call_count, 2)
        self.assertTrue(result["pre_owner_admission_wall_ns"] >= 0)
        self.assertTrue(result["original_interval_is_not_renewed"])
        self.assertFalse(result["whole_study_qualified"])
        self.assertFalse(result["automatically_retry_unknown"])
        return result

    def test_environment_refusal_precedes_permanent_intent_and_owner_dispatch(self):
        self.launch_fixture(environment_failure=True)

    def test_launch_keeps_known_cost_and_original_budget_after_terminal_environment_failure(self):
        result = self.launch_fixture(terminal_change=True)
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["known_model_tokens"], 14)
        self.assertTrue(result["model_usage_complete"])
        self.assertEqual(result["launch_error"]["type"], "ValueError")

    def test_neutral_complete_outer_path_repeats_environment_and_retains_source_profile(self):
        result = self.launch_fixture()
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["current_profile"]["path"], str(ROOT / R.CURRENT_PROFILE))

    def test_original_owner_readers_and_unchanged_definitions_are_whole_text_identical(self):
        def definitions(raw):
            text = raw.decode("utf-8")
            lines = text.splitlines(keepends=True)
            return {node.name: "".join(lines[node.lineno - 1:node.end_lineno])
                    for node in ast.parse(text).body if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
        before, after = definitions(OLD), definitions(RAW)
        changed = {"validate_plan", "study_manifest", "calibration_turn", "calibrations",
            "protocol_admission", "References", "provider_admission", "child_main", "launch_cell"}
        added = {"validate_provider_selection", "inherited_normal_environment", "validate_current_profile"}
        self.assertEqual(set(after) - set(before), added)
        self.assertEqual(set(before) - set(after), set())
        self.assertEqual({name for name in before if before[name] != after[name]}, changed)
        self.assertEqual(sum(before[name] == after[name] for name in before), 37)

    def test_actual_child_calls_only_new_parent_support_and_provider_under_original_interval(self):
        tree = ast.parse(RAW)
        child = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "child_main")
        calls = [node for node in ast.walk(child) if isinstance(node, ast.Call)]
        imports = [node.args[0].value for node in calls
            if isinstance(node.func, ast.Attribute) and node.func.attr == "import_module"
            and node.args and isinstance(node.args[0], ast.Constant)]
        self.assertIn("tools.hia_maintenance_current_parent", imports)
        self.assertIn("tools.hia_maintenance_current_support", imports)
        self.assertIn("tools.hia_maintenance_app_server_admission", imports)
        self.assertNotIn("tools.hia_maintenance_support", imports)
        parent_calls = [node for node in calls if isinstance(node.func, ast.Attribute)
                        and node.func.attr == "admit_current_parent"]
        self.assertEqual(len(parent_calls), 1)
        interval = next(k.value for k in parent_calls[0].keywords if k.arg == "owner_interval")
        self.assertEqual(ast.dump(interval), ast.dump(ast.Name(id="interval", ctx=ast.Load())))
        self.assertFalse(any(isinstance(node.func, ast.Attribute) and node.func.attr == "admit_parent"
                             for node in calls))
        self.assertNotIn("PROCESS.json", ast.get_source_segment(RAW.decode(), child))


if __name__ == "__main__":
    unittest.main(verbosity=2)
