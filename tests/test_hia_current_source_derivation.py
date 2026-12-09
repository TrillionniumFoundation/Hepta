"""Current 1912 derivation selection, real capture, and exact prior refusals."""
import ast
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_current_source_derivation as current
from tools import qualify_hia_current_source_derivation as history
from tools import hia_native_service_entry_prepare as old_entry
from tests import test_hia_native_source_manifest_scope as fixtures

ROOT = Path(__file__).resolve().parents[1]


class CurrentSourceDerivationTests(unittest.TestCase):
    def test_complete_retained_rank_contract_and_compiler_replay_the_original_c2_check(self):
        from tools import hia_borrowed_u64_ndu as ndu
        from tests import test_hia_c2_source_history as original
        from tests.hia_installed_resource_history import NDU_COMPILER_SUCCESSOR

        capture = history.PhysicalInputs(ROOT)
        replacements, _ = history.current_inputs(capture)
        self.assertEqual(history.pin(replacements[ndu.RANK]), ndu.PREVIOUS_RANK)
        current_contract = capture.read(ndu.RANK)
        self.assertNotEqual(current_contract, replacements[ndu.RANK])
        prior = json.loads(replacements[ndu.RANK])
        self.assertEqual(prior["current_construction"]["compiler"],
                         NDU_COMPILER_SUCCESSOR["compiler_image"])
        with tempfile.TemporaryDirectory(prefix="hia-current-derivation-ndu-history-") as folder:
            fixture = Path(folder)
            for name in (ndu.RANK, NDU_COMPILER_SUCCESSOR["compiler_source"], original.history.COLD_WORKFLOW):
                path = fixture / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(replacements.get(name, capture.read(name)))
            case = original.C2SourceHistoryTests(
                "test_current_cold_readback_binds_independently_declared_source_and_compiler")
            with patch.object(original, "ROOT", fixture):
                result = unittest.TestResult()
                case.run(result)
            self.assertEqual(result.testsRun, 1)
            self.assertEqual(result.failures, [])
            self.assertEqual(result.errors, [])
            self.assertEqual(result.skipped, [])
        self.assertEqual((ROOT / ndu.RANK).read_bytes(), current_contract)
        capture.verify()

    def test_physical_capture_keeps_complete_pins_without_retaining_payload_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            raw = b"complete source capture\n" * 1024
            (root / "source").write_bytes(raw)
            capture = history.PhysicalInputs(root)
            self.assertEqual(capture.read("source"), raw)
            self.assertEqual(capture.rows["source"][:2], (len(raw), history.pin(raw)["sha256"]))
            self.assertFalse(any(isinstance(value, bytes) for value in capture.rows["source"]))
            capture.verify()
            replacement = root / "replacement"
            replacement.write_bytes(raw)
            replacement.replace(root / "source")
            with self.assertRaises(ValueError):
                capture.verify()

    def test_physical_capture_refuses_mutation_symlink_and_owner_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "source"
            source.write_bytes(b"original source")
            capture = history.PhysicalInputs(root)
            capture.read("source")
            source.write_bytes(b"changed source!")
            with self.assertRaises(ValueError):
                capture.verify()
            link = root / "link"
            link.symlink_to(source)
            with self.assertRaises(ValueError):
                history.PhysicalInputs(root).read("link")
            capture.rows.clear()
            with self.assertRaises(ValueError):
                capture.verify()

    def test_complete_current_authority_and_every_original_capture_domain(self):
        raw = (ROOT / current.current.AUTHORITY).read_bytes()
        previous = current.current.inverse_authority(raw)
        self.assertEqual(len(current.selected_authority_paths(raw, current.PROFILE)), 1912)
        self.assertEqual(len(current.previous_capture.selected_authority_paths(
            previous, current.previous_capture.PROFILE)), 1911)
        for tool, body, profile in ((current, previous, current.PROFILE),
                                    (current, raw, current.previous_capture.PROFILE),
                                    (current, raw, "current"),
                                    (current.previous_capture, raw, current.previous_capture.PROFILE)):
            with self.subTest(profile=profile, size=len(body)), self.assertRaises(ValueError):
                tool.selected_authority_paths(body, profile)

    def test_current_capture_retains_original_private_scope_and_descriptor_body(self):
        previous = dict(vars(current.previous_capture))
        original = current.previous_capture.prior.original
        globals_before = dict(vars(original))
        selected = current.capture_function()
        self.assertEqual(vars(current.previous_capture), previous)
        self.assertEqual(vars(original), globals_before)
        self.assertIsNot(selected.__globals__, vars(original))
        baseline = current.current.service.retained_function(original, "capture",
            current.previous_capture.prior.current.CAPTURE_PIN)
        self.assertEqual(selected.__code__.co_code, baseline.__code__.co_code)
        self.assertEqual(selected.__code__.co_consts, baseline.__code__.co_consts)
        self.assertEqual(selected.__code__.co_names, baseline.__code__.co_names)
        self.assertIs(selected.__globals__["selected_authority_paths"], current.selected_authority_paths)
        self.assertEqual(selected.__globals__["COMMON_AUTHORITY_PROFILE"], current.PROFILE)

    def test_actual_isolated_cli_captures_all_1912_git_blobs_and_manifest_bytes(self):
        helper = fixtures.NativeSourceManifestScopeTests("test_original_default_domain_and_report_shape_are_retained")
        raw = (ROOT / current.current.AUTHORITY).read_bytes()
        with tempfile.TemporaryDirectory(prefix="hia-current-derivation-capture-") as folder:
            base = Path(folder).resolve()
            source, head, tree = helper.fixture(base, raw)
            output = base / "captured"
            result = subprocess.run([sys.executable, "-I", "-B",
                str(ROOT / "tools/hia_current_source_derivation.py"), "capture-inputs",
                "--source", str(source), "--expected-head", head, "--expected-tree", tree,
                "--output", str(output), "--authority-profile", current.PROFILE],
                capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr.decode())
            self.assertEqual(result.stderr, b"")
            report = helper.check_complete_result(source, output, 1912)
            self.assertEqual(report["authority_profile"], {
                "name": current.PROFILE, "paths": 1912,
                "complete_authority": dict(zip(("bytes", "sha256"), current.current.AUTHORITY_PIN))})
            self.assertIn(current.current.ADAPTER, [row["path"] for row in report["files"]])

    def test_hidden_changed_and_missing_status_adapter_refuse_publication(self):
        helper = fixtures.NativeSourceManifestScopeTests("test_original_default_domain_and_report_shape_are_retained")
        raw = (ROOT / current.current.AUTHORITY).read_bytes()
        with tempfile.TemporaryDirectory(prefix="hia-current-derivation-refusal-") as folder:
            base = Path(folder).resolve()
            source, head, tree = helper.fixture(base, raw)
            name = current.current.ADAPTER
            path = source / name
            original = path.read_bytes()
            helper.git(source, "update-index", "--assume-unchanged", name)
            path.write_bytes(b"uncommitted current status adapter\n")
            self.assertEqual(helper.git(source, "status", "--porcelain=v1", "--untracked-files=no"), b"")
            output = base / "hidden-refused"
            with redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, "source file bytes differ"):
                current.capture(source, head, tree, output, authority_profile=current.PROFILE)
            self.assertFalse(output.exists())
            path.write_bytes(original)
            helper.git(source, "update-index", "--no-assume-unchanged", name)
            path.unlink()
            head, tree = helper.commit(source)
            output = base / "missing-refused"
            with redirect_stdout(io.StringIO()), self.assertRaises((ValueError, FileNotFoundError)):
                current.capture(source, head, tree, output, authority_profile=current.PROFILE)
            self.assertFalse(output.exists())

    def test_complete_workflow_inverse_keeps_original_steps_tests_and_budgets(self):
        raw = (ROOT / history.WORKFLOW).read_bytes()
        previous = history.workflow_predecessor(raw)
        self.assertEqual(history.pin(previous), history.PRIOR_WORKFLOW)
        old_entry.workflow_predecessor(previous)
        with self.assertRaises(ValueError):
            old_entry.workflow_predecessor(raw)
        names = lambda body: [line for line in body.splitlines() if line.startswith(b"      - name:")]
        self.assertEqual(names(raw), names(previous))
        for pattern in (rb"timeout-minutes: [0-9]+", rb"--kill-after=[0-9]+s [0-9]+s",
                        rb"--qualification-seconds [0-9]+", rb"trace=execve,execveat"):
            self.assertEqual(re.findall(pattern, raw), re.findall(pattern, previous))
        for module in history.MODULES:
            self.assertEqual(previous.count((module + " ").encode()), 1)
        for name, expected in history.TEST_PINS.items():
            self.assertEqual(current.pin((ROOT / name).read_bytes()), expected)

    def test_workflow_mutations_cannot_change_profiles_observers_or_original_limits(self):
        raw = (ROOT / history.WORKFLOW).read_bytes()
        markers = (b"timeout-minutes: 20", b"--kill-after=3s 240s",
                   b"current-package-rank-status-1912-v1",
                   b"inline-read-guarded-word-c2-service-borrowed-u64-v1",
                   b"tools/qualify_hia_current_source_derivation.py",
                   b"validate_preparation_selection", b"prep['source_count'] == 1912",
                   b"len(seeds['invocations']) == 61")
        for marker in markers:
            self.assertIn(marker, raw)
            with self.subTest(marker=marker), self.assertRaises(ValueError):
                history.workflow_predecessor(raw.replace(marker, b"unreviewed", 1))
        for body in (raw + b"\n", raw[:-1], bytearray(raw), history.workflow_predecessor(raw)):
            with self.assertRaises(ValueError):
                history.workflow_predecessor(body)

    def test_current_workflow_selects_all_three_coupled_observers_and_exact_entry(self):
        raw = (ROOT / history.WORKFLOW).read_bytes()
        for marker in (b"tools/hia_current_source_derivation.py capture-inputs ",
                       b"tools/hia_current_source_derivation.py capture-products ",
                       b"python -I -B tools/hia_current_native_prepare.py ",
                       b"--native-source-profile current-package-rank-status-1912-v1 ",
                       b"python -I -B tools/qualify_hia_current_source_derivation.py "):
            self.assertEqual(raw.count(marker), 1)
        for name in history.SUPPORT:
            self.assertEqual(raw.count(("      - '" + name + "'\n").encode()), 1)
        self.assertNotIn(b"prep['frontend_vm_profile']", raw)

    def test_git_checkout_observers_do_not_expand_native_or_sdist_support(self):
        from tools.hia_selfhost_contract import SOURCE_FILES
        declared = set(history.splices._names((ROOT / "MANIFEST.in").read_bytes()))
        native = set(json.loads((ROOT / current.current.AUTHORITY).read_bytes())["paths"])
        self.assertFalse(set(history.SUPPORT).intersection(declared | native | set(SOURCE_FILES)))
        profile = history.load_profile()
        self.assertEqual(profile["scope"], "complete-git-checkout-ci-observers")
        self.assertIs(profile["sdist_support_added"], False)

    def test_bootstrap_export_selects_current_metadata_and_rechecks_actual_preparation(self):
        from tools import export_hia_borrowed_u64_bootstrap as export

        raw = (ROOT / history.WORKFLOW).read_bytes()
        previous = history.workflow_predecessor(raw)
        title = b"      - name: Read all original evidence and export the eight bootstrap inputs\n"

        def step(body):
            self.assertEqual(body.count(title), 1)
            return body.split(title, 1)[1].split(b"      - name:", 1)[0]

        selected, retained = step(raw), step(previous)
        old_entry = b"python -I -B tools/export_hia_native_cold_bootstrap.py"
        new_entry = b"python -I -B tools/export_hia_borrowed_u64_bootstrap.py"
        self.assertNotIn(old_entry, selected)
        self.assertEqual(selected.count(new_entry), 1)

        def arguments(body, entry):
            command = body.split(entry, 1)[1].replace(b"\\\n", b" ")
            return shlex.split(command.decode())

        old_args, new_args = arguments(retained, old_entry), arguments(selected, new_entry)
        self.assertEqual(new_args[:2], ["--source-profile", export.selection.PROFILE])
        self.assertEqual(new_args[2:], old_args)
        self.assertEqual(raw.count(b"tests.test_hia_borrowed_u64_export "), 1)
        for name in (*export.EXECUTED_SOURCES, "tests/test_hia_borrowed_u64_export.py"):
            self.assertEqual(raw.count(("      - '" + name + "'\n").encode()), 1)
        metadata = (ROOT / export.cold.METADATA).read_bytes()
        self.assertEqual(export.reviewed_metadata(metadata), 479890)
        with self.assertRaises(ValueError):
            export.retained.reviewed_preparation_metadata(metadata)

        before_export = selected.split(new_entry, 1)[0]
        marker = b"python -I -B - <<'PY'\n"
        self.assertEqual(before_export.count(marker), 1)
        block = before_export.split(marker, 1)[1].split(b"          PY\n", 1)[0]
        self.assertTrue(all(line.startswith(b"          ") for line in block.splitlines()))
        program = compile(b"\n".join(line[10:] for line in block.splitlines()),
                          "<current-workflow-pre-export-selection>", "exec")
        with tempfile.TemporaryDirectory(prefix="hia-current-export-selection-") as folder:
            output = Path(folder)
            (output / "preparation").mkdir()
            report = {"actual_report_read_before_export": True}
            (output / "preparation/report.json").write_text(json.dumps(report))
            environment = {"GITHUB_WORKSPACE": str(ROOT), "HIA_DERIVATION": str(output)}
            for accepted in (True, False):
                with patch.dict(os.environ, environment), patch.object(sys, "path", list(sys.path)), \
                        patch.object(current, "validate_preparation_selection", return_value=accepted) as check:
                    if accepted:
                        exec(program, {})
                    else:
                        with self.assertRaises(AssertionError):
                            exec(program, {})
                    check.assert_called_once_with(report, ROOT)

    def test_complete_source_inventory_expands_all_fifteen_starred_domains(self):
        from tools.hia_selfhost_contract import SOURCE_FILES
        raw = (ROOT / "tools/hia_selfhost_contract.py").read_bytes()
        self.assertEqual(history.source_inventory(raw), SOURCE_FILES)
        tree = ast.parse(raw)
        node = next(node.value for node in tree.body if isinstance(node, ast.Assign)
                    and any(isinstance(target, ast.Name) and target.id == "SOURCE_FILES"
                            for target in node.targets))
        self.assertEqual(sum(isinstance(item, ast.Starred) for item in node.elts), 15)
        sample = b"FIRST = ('one', 'two')\nSECOND = ('three', *FIRST)\nSOURCE_FILES = ('zero', *SECOND, 'last')\n"
        self.assertEqual(history.source_inventory(sample), ("zero", "three", "one", "two", "last"))
        self.assertEqual(history.source_inventory(sample.replace(b"'last'", b"'one'")),
                         ("zero", "three", "one", "two", "one"))
        for changed in (sample.replace(b"*SECOND", b"*UNKNOWN"),
                        sample.replace(b"*FIRST", b"*SOURCE_FILES"),
                        sample.replace(b"*SECOND", b"*tuple(SECOND)"),
                        sample + b"FIRST = ('reassigned',)\n"):
            with self.subTest(source=changed), self.assertRaises(ValueError):
                history.source_inventory(changed)

    def test_nested_original_suites_require_every_declared_and_dynamic_case(self):
        report = {"started": ["original.a", "nested.b", "original.c"],
                  "ended": ["nested.b", "original.a", "original.c"], "tests_run": 3,
                  "events": [["start", "original.a"], ["start", "nested.b"],
                             ["stop", "nested.b"], ["stop", "original.a"],
                             ["start", "original.c"], ["stop", "original.c"]],
                  "failures": 0, "errors": 0, "skips": 0,
                  "expected_failures": 0, "unexpected_successes": 0}
        expected = ["original.a", "nested.b", "original.c"]
        self.assertTrue(history.complete_results(report, expected))
        for changes in ({"tests_run": 2}, {"skips": 1}, {"expected_failures": 1},
                        {"started": ["original.a", "original.a", "original.c"]},
                        {"ended": ["original.a", "original.c"]},
                        {"started": ["original.a", "unknown.b", "original.c"]},
                        {"events": [["start", "original.a"], ["start", "nested.b"],
                                    ["stop", "original.a"], ["stop", "nested.b"],
                                    ["start", "original.c"], ["stop", "original.c"]]},
                        {"started": ["original.c", "nested.b", "original.a"],
                         "ended": ["original.c", "nested.b", "original.a"]}):
            with self.subTest(changes=changes):
                self.assertFalse(history.complete_results(dict(report, **changes), expected))
        identities = history.nested_control_ids(lambda name: (ROOT / name).read_bytes())
        self.assertEqual(len(identities), len(set(identities)))
        self.assertEqual(len(identities), 32)
        self.assertEqual([sum(name.startswith(row[1] + ".") for name in identities)
                          for row in history.NESTED_CONTROLS], [11, 9, 8, 4])
        for changed, *_ in history.NESTED_CONTROLS:
            with self.subTest(path=changed), self.assertRaises(ValueError):
                history.nested_control_ids(lambda name: (ROOT / name).read_bytes() + (b"\n" if name == changed else b""))

    def test_exact_worker_record_successor_changes_only_five_declared_fields(self):
        profile = history.load_profile()
        for role, name in history.WORKER_PATHS.items():
            physical = (ROOT / name).read_bytes()
            before = physical if current.pin(physical) == current.previous_products.CURRENT[role] else history.worker_predecessor(role, physical)
            after = history.worker_current(role, before)
            self.assertEqual(history.worker_predecessor(role, after), before)
            self.assertEqual(history.pin(after), profile["worker_records"][role]["after"])
            for raw in (after + b"\n", after[:-1], before, bytearray(after)):
                with self.subTest(role=role), self.assertRaises(ValueError):
                    history.worker_predecessor(role, raw)
        record = json.loads(history.worker_current("record", (ROOT / history.WORKER_PATHS["record"]).read_bytes()
            if current.pin((ROOT / history.WORKER_PATHS["record"]).read_bytes()) == current.previous_products.CURRENT["record"]
            else history.worker_predecessor("record", (ROOT / history.WORKER_PATHS["record"]).read_bytes())))
        self.assertEqual(len(record["sources"]["native_source_authority"]["paths"]), 1912)
        self.assertEqual(len(record["sources"]["runtime_files"]), 1722)

    def test_product_scope_retains_full_original_observer_and_current_domain(self):
        before = dict(vars(current.previous_products.prior))
        selected = current.product_scope()
        self.assertEqual(vars(current.previous_products.prior), before)
        self.assertEqual(selected["PROFILE"], current.PROFILE)
        self.assertEqual(selected["AUTHORITY_PIN"], dict(zip(("bytes", "sha256"), current.current.AUTHORITY_PIN)))
        self.assertEqual(selected["DEVELOPMENT"], current.previous_products.prior.DEVELOPMENT)
        self.assertEqual(selected["MAXIMUM_RECEIPT_BYTES"], 4 * 1024 * 1024)
        self.assertIn("_current_preparation_selection", selected["capture"].__code__.co_names)
        self.assertIs(selected["_current_preparation_selection"], current.validate_preparation_selection)
        baseline = current.current.service.retained_function(
            current.previous_products, "_capture_record", current.PRODUCTS_PIN)
        self.assertEqual(selected["_service_record_capture"].__code__.co_code, baseline.__code__.co_code)
        self.assertEqual(selected["_service_record_capture"].__code__.co_consts, baseline.__code__.co_consts)

    def test_unregistered_observer_statement_cannot_be_silently_selected(self):
        tree = ast.parse("require(value == 1911, 'old domain')\n")
        with self.assertRaises(ValueError):
            current._statement_successor(tree, "require(value == 1912, 'old domain')",
                                          "require(value == 1912, 'current domain')")
        self.assertEqual(ast.dump(tree), ast.dump(ast.parse("require(value == 1911, 'old domain')\n")))

    def test_actual_selection_fields_are_checked_and_legacy_field_cannot_substitute(self):
        entry = current.preparation
        report = {"schema": "hepta.hia.current-native-source-preparation.v1", "passed": True,
                  "source_count": 1912, "phase_count": 60, "qualification_nodes": 479890,
                  "plan_regeneration_twice_exact": True, "target_or_successor_compiler_used": False,
                  "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
                  "source_authority": dict(zip(("bytes", "sha256"), current.current.AUTHORITY_PIN)),
                  "current_native_source_successor": entry.capture_selection(ROOT),
                  "borrowed_u64_successor": entry.borrowed.capture_selection(ROOT)}
        self.assertTrue(current.validate_preparation_selection(report, ROOT))
        for name, value in (("source_count", 1911), ("phase_count", 59),
                            ("qualification_nodes", 479891), ("whole_cold_qualified", True)):
            changed = dict(report, **{name: value})
            with self.subTest(field=name), self.assertRaises(ValueError):
                current.validate_preparation_selection(changed, ROOT)
        for name in ("current_native_source_successor", "borrowed_u64_successor"):
            changed = deepcopy(report)
            changed[name]["profile"] = "inline-read-guarded-word-c2-service-v1"
            changed["frontend_vm_profile"] = "inline-read-guarded-word-c2-service-v1"
            with self.subTest(field=name), self.assertRaises(ValueError):
                current.validate_preparation_selection(changed, ROOT)


if __name__ == "__main__":
    unittest.main()
