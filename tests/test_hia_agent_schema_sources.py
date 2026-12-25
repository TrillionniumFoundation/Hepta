"""Current catalog replay and refusal controls for all three shipped schema sources."""
from __future__ import annotations

from contextlib import contextmanager
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import check_hia_agent_schema_sources as checker


class AgentSchemaSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        checker._require_source_scope()
        cls.catalog = (checker.ROOT / checker.CATALOG).read_bytes()
        cls.generated = {
            name: checker.render_assembly(checker.document(raw=cls.catalog, profile=profile)).encode("utf-8")
            for profile, name in checker.SOURCES
        }

    @contextmanager
    def tree(self):
        with tempfile.TemporaryDirectory(prefix="hia-current-schema-source-") as directory:
            root = Path(directory)
            for name, raw in {checker.CATALOG: self.catalog, **self.generated}.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            yield root

    def test_complete_current_sources_reproduce_without_native_execution(self):
        result = checker.check()
        self.assertEqual(result["status"], "PASS")
        self.assertFalse(result["native_execution"])
        self.assertEqual({row["profile"] for row in result["files"].values()},
                         {"input", "response", "verify"})

    def test_stale_input_and_verify_are_both_reported_without_overwrite(self):
        with self.tree() as root:
            names = [name for profile, name in checker.SOURCES if profile != "response"]
            for name in names:
                (root / name).write_bytes(self.generated[name] + b"\n")
            before = {name: (root / name).read_bytes() for _, name in checker.SOURCES}
            with self.assertRaisesRegex(ValueError, "complete current schema replay differs") as error:
                checker.check(root)
            for name in names:
                self.assertIn(name, str(error.exception))
            self.assertEqual(before, {name: (root / name).read_bytes() for _, name in checker.SOURCES})

    def changed_during_replay(self, name, replacement):
        with self.tree() as root:
            path = root / name
            original = checker.document
            changed = False

            def generate(*args, **kwargs):
                nonlocal changed
                value = original(*args, **kwargs)
                if not changed:
                    changed = True
                    if replacement:
                        alternate = path.with_name(path.name + ".replacement")
                        alternate.write_bytes(path.read_bytes())
                        os.replace(alternate, path)
                    else:
                        path.write_bytes(path.read_bytes() + b"\n")
                return value

            with patch.object(checker, "document", side_effect=generate):
                with self.assertRaisesRegex(ValueError, "catalog or schema source changed during replay"):
                    checker.check(root)

    def test_catalog_byte_change_and_same_byte_replacement_are_refused(self):
        for replacement in (False, True):
            with self.subTest(replacement=replacement):
                self.changed_during_replay(checker.CATALOG, replacement)

    def test_schema_byte_change_and_same_byte_replacement_are_refused(self):
        name = checker.SOURCES[-1][1]
        for replacement in (False, True):
            with self.subTest(replacement=replacement):
                self.changed_during_replay(name, replacement)

    def test_missing_shared_and_symlink_sources_refuse_before_author_entry(self):
        for kind in ("missing", "hardlink", "symlink"):
            with self.subTest(kind=kind), self.tree() as root:
                path = root / checker.SOURCES[0][1]
                other = path.with_name("retained.hepta")
                path.rename(other)
                if kind == "hardlink":
                    os.link(other, path)
                elif kind == "symlink":
                    path.symlink_to(other)
                with patch.object(checker, "document", side_effect=AssertionError("author entered")):
                    with self.assertRaises((OSError, ValueError)):
                        checker.check(root)

    def test_unknown_author_failure_cannot_publish_a_pass(self):
        with self.tree() as root:
            with patch.object(checker, "document", side_effect=ValueError("unsupported schema")):
                with self.assertRaisesRegex(ValueError, "unsupported schema"):
                    checker.check(root)
            self.assertEqual(self.generated,
                             {name: (root / name).read_bytes() for _, name in checker.SOURCES})

    def test_native_selections_refuse_before_source_read_or_author_entry(self):
        from hepta.hia_native_helpers import native_helpers_scope

        def refused():
            with patch.object(checker, "_capture", side_effect=AssertionError("source read")), \
                    patch.object(checker, "document", side_effect=AssertionError("author entered")):
                with self.assertRaisesRegex(ValueError, "refuses native owner selection"):
                    checker.check()

        for name in checker.HELPERS:
            for value in ("", "/must-not-open-native-manifest"):
                with self.subTest(selector=name, value=value), patch.dict(os.environ, {name: value}):
                    refused()
        with native_helpers_scope():
            refused()
        token = checker.MODULE_CORE_JSON_INTAKE.set(object())
        try:
            refused()
        finally:
            checker.MODULE_CORE_JSON_INTAKE.reset(token)



class ExternalRuntimeCatalogReplayTests(unittest.TestCase):
    """Exercise the real author with an inert external checker fixture."""

    RUNTIME_COMMIT = "02c390876d4681ddfb90bb9dd6269bbf4e6f6419"
    RUNTIME_PATH = "deploy/mcp_tool_contract.py"
    RUNTIME_CASES = (
        "runtime_catalog.reviewed_checker_accepts_catalog",
        "runtime_catalog.missing_annotation_rejected",
        "runtime_catalog.schema_drift_rejected",
    )
    CHECKER = """
import copy
def catalog(tools):
    if any("openWorldHint" not in tool["annotations"] for tool in tools):
        raise ValueError("missing annotation")
    return copy.deepcopy(tools)
def make_contract(tools):
    return catalog(tools)
class ToolContract:
    def __init__(self, value):
        self.expected = copy.deepcopy(value)
    def verify(self, tools):
        if catalog(tools) != self.expected:
            raise ValueError("catalog drift")
"""

    @contextmanager
    def author_tree(self):
        with tempfile.TemporaryDirectory(prefix="hia-catalog-replay-") as directory:
            root = Path(directory) / "source"
            (root / "tools").mkdir(parents=True)
            (root / "docs").mkdir()
            driver = root / "tools/generate_hia_agent_native_contract.py"
            driver.write_bytes((checker.ROOT / "tools/generate_hia_agent_native_contract.py").read_bytes())
            document = "HIA_AGENT_NATIVE_RUNTIME_CONTRACT.md"
            (root / "docs" / document).write_bytes((checker.ROOT / "docs" / document).read_bytes())
            yield root, driver, Path(directory) / "external-replay.json"

    def run_author(self, driver, arguments=(), runtime_source=None):
        from contextlib import redirect_stderr, redirect_stdout
        import io
        import json
        import runpy
        import subprocess
        import sys

        captured = io.StringIO()
        calls = []

        def git_read(argv, **kwargs):
            self.assertEqual(argv, [
                "git", "-C", "/fixture/runtime", "show",
                self.RUNTIME_COMMIT + ":" + self.RUNTIME_PATH,
            ])
            self.assertEqual(kwargs, {"check": True, "capture_output": True, "timeout": 10})
            self.assertIsNotNone(runtime_source, "unrequested external Runtime replay")
            calls.append(argv)
            return subprocess.CompletedProcess(argv, 0, stdout=runtime_source.encode())

        with patch.object(sys, "argv", [str(driver), *map(str, arguments)]), \
                patch.object(sys, "path", list(sys.path)), \
                patch("subprocess.run", side_effect=git_read), \
                redirect_stdout(captured), redirect_stderr(io.StringIO()):
            runpy.run_path(str(driver), run_name="__main__")
        return json.loads(captured.getvalue()), calls

    def outputs(self, root):
        return {name: (root / "docs" / name).read_bytes() for name in (
            "HIA_AGENT_NATIVE_TOOL_CATALOG.json",
            "HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json",
        )}

    def test_optional_replay_keeps_complete_canonical_bytes_and_all_three_checks(self):
        from hashlib import sha256
        import json

        with self.author_tree() as (root, driver, external):
            baseline, no_calls = self.run_author(driver)
            before = self.outputs(root)
            summary, calls = self.run_author(
                driver, ("--runtime-checkout", "/fixture/runtime",
                         "--runtime-report", external), self.CHECKER)
            self.assertEqual(no_calls, [])
            self.assertEqual(len(calls), 1)
            self.assertEqual(self.outputs(root), before)
            canonical = json.loads(before["HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json"])
            self.assertEqual(canonical["runtime_catalog_check"], {"status": "not_run"})
            from hepta.hia_core_upgrade import migration_declaration

            migration_checks = []
            for adapter in migration_declaration()["adapters"]:
                name = "candidate.migrate." + adapter["adapter"]
                migration_checks.append(
                    {"case": name, "expected": "accept", "passed": True})
                migration_checks.extend(
                    {"case": name + ".reject_" + field,
                     "expected": "reject", "passed": True}
                    for field in ("adapter", "target_core_schema", "legacy_profile",
                                  "behavior_equivalence_proved"))
            self.assertEqual(len(migration_checks), 15)
            self.assertEqual(
                [row for row in canonical["checks"]
                 if row["case"].startswith("candidate.migrate.")],
                migration_checks)
            retained = [row for row in canonical["checks"]
                        if not row["case"].startswith("candidate.migrate.")]
            self.assertEqual(len(retained), 380)
            # Complete ordered checks from b158b21a453b6ac86987a97757f141ee810b8ebc.
            self.assertEqual(
                sha256(json.dumps(retained, sort_keys=True, separators=(",", ":"),
                                  ensure_ascii=True).encode("ascii")).hexdigest(),
                "46bb09e54fad30b43d51a39cc45c8b9cc30534e731b5180e6d6e365a86ebe881")
            self.assertEqual(canonical["check_count"], 380 + len(migration_checks))
            self.assertEqual(len(canonical["checks"]), canonical["check_count"])
            self.assertEqual(len({row["case"] for row in canonical["checks"]}),
                             canonical["check_count"])
            self.assertEqual(canonical["catalog_sha256"],
                             sha256(before["HIA_AGENT_NATIVE_TOOL_CATALOG.json"]).hexdigest())
            self.assertEqual(canonical["generator_sha256"],
                             sha256(driver.read_bytes()).hexdigest())
            self.assertEqual(
                [row for row in canonical["checks"]
                 if row["case"] in self.RUNTIME_CASES], [])
            self.assertEqual(
                [row for row in canonical["checks"]
                 if row["case"].startswith("runtime_catalog.")],
                [{"case": "runtime_catalog.explicit_four_boolean_annotations",
                  "passed": True}])
            replay = json.loads(external.read_bytes())
            self.assertEqual(replay, summary["runtime_catalog_replay"])
            self.assertEqual(replay["check_count"], 3)
            self.assertEqual(replay["checks"], [
                {"case": name, "passed": True} for name in self.RUNTIME_CASES])
            self.assertEqual(replay["canonical_report_sha256"],
                             sha256(before["HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json"]).hexdigest())
            self.assertEqual(replay["catalog_sha256"], canonical["catalog_sha256"])
            self.assertEqual(replay["generator_sha256"], canonical["generator_sha256"])
            self.assertEqual(replay["runtime_catalog_check"]["source_commit"], self.RUNTIME_COMMIT)
            self.assertEqual(replay["runtime_catalog_check"]["source_path"], self.RUNTIME_PATH)
            self.assertEqual(replay["runtime_catalog_check"]["source_sha256"],
                             sha256(self.CHECKER.encode()).hexdigest())
            self.assertTrue(replay["claims"]["runtime_catalog_checker_replayed"])
            self.assertTrue(all(value is False for name, value in replay["claims"].items()
                                if name != "runtime_catalog_checker_replayed"))
            self.assertEqual({key: summary[key] for key in baseline}, baseline)

    def test_check_mode_replays_external_checks_without_modifying_canonical_outputs(self):
        with self.author_tree() as (root, driver, external):
            self.run_author(driver)
            before = self.outputs(root)
            summary, calls = self.run_author(
                driver, ("--check", "--runtime-checkout", "/fixture/runtime",
                         "--runtime-report", external), self.CHECKER)
            self.assertEqual(len(calls), 1)
            self.assertEqual(summary["runtime_catalog_replay"]["check_count"], 3)
            self.assertEqual(self.outputs(root), before)
            self.assertTrue(external.is_file())

    def test_external_refusal_and_each_missing_negative_check_cannot_publish_a_pass(self):
        refused = self.CHECKER.replace(
            "        if catalog(tools) != self.expected:",
            "        if True:")
        missing_annotation_accepted = self.CHECKER.replace(
            'if any("openWorldHint" not in tool["annotations"] for tool in tools):',
            "if False:")
        changed_catalog_accepted = self.CHECKER.replace(
            "        if catalog(tools) != self.expected:",
            "        if False:")
        for source, error in (
                (refused, ValueError),
                (missing_annotation_accepted, AssertionError),
                (changed_catalog_accepted, AssertionError)):
            with self.subTest(source=source), self.author_tree() as (root, driver, external):
                self.run_author(driver)
                before = self.outputs(root)
                with self.assertRaises(error):
                    self.run_author(
                        driver, ("--runtime-checkout", "/fixture/runtime",
                                 "--runtime-report", external), source)
                self.assertEqual(self.outputs(root), before)
                self.assertFalse(external.exists())

    def test_stale_canonical_check_refuses_before_external_replay_without_overwriting(self):
        with self.author_tree() as (root, driver, external):
            self.run_author(driver)
            path = root / "docs/HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json"
            path.write_bytes(path.read_bytes() + b"\n")
            before = self.outputs(root)
            with self.assertRaisesRegex(SystemExit, "current catalog author outputs differ"):
                self.run_author(
                    driver, ("--check", "--runtime-checkout", "/fixture/runtime",
                             "--runtime-report", external))
            self.assertEqual(self.outputs(root), before)
            self.assertFalse(external.exists())

    def test_report_requires_explicit_runtime_and_new_external_destination(self):
        with self.author_tree() as (root, driver, external):
            self.run_author(driver)
            before = self.outputs(root)
            external.write_bytes(b"retained external report\n")
            for arguments in (
                    ("--runtime-report", external),
                    ("--runtime-checkout", "/fixture/runtime",
                     "--runtime-report", root / "docs/HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json"),
                    ("--runtime-checkout", "/fixture/runtime", "--runtime-report", external)):
                with self.subTest(arguments=arguments), self.assertRaises(SystemExit):
                    self.run_author(driver, arguments)
            self.assertEqual(self.outputs(root), before)
            self.assertEqual(external.read_bytes(), b"retained external report\n")

    def test_original_checkout_option_preserves_external_results_on_stdout(self):
        with self.author_tree() as (root, driver, external):
            self.run_author(driver)
            before = self.outputs(root)
            summary, calls = self.run_author(
                driver, ("--runtime-checkout", "/fixture/runtime"), self.CHECKER)
            self.assertEqual(len(calls), 1)
            self.assertEqual(self.outputs(root), before)
            self.assertEqual(summary["runtime_catalog_replay"]["checks"], [
                {"case": name, "passed": True} for name in self.RUNTIME_CASES])
            self.assertFalse(external.exists())

if __name__ == "__main__":
    unittest.main()
