"""Additional c245 source-only controls; these execute no HIA image."""
from __future__ import annotations
from contextlib import ExitStack
import copy
import errno
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from experiments.hia_native_worker_read_c245_v1 import build_request as build
from experiments.hia_native_worker_read_c245_v1 import request_controls as selected
from experiments.hia_native_worker_read_c245_v1 import request_imports
from experiments.hia_native_worker_read_recovery_v1 import request_controls as retained

ROOT = request_imports.ROOT


class RequestEvidenceSourceControls(unittest.TestCase):
    def test_new_v4_shapes_and_original_target_constraints(self):
        from jsonschema import Draft202012Validator
        baseline, _ = build.profile.load_manifest()
        name = "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"
        raw = build.admission.capture(ROOT, name, baseline["core_files"][name])
        self.assertEqual(build.admission.pin(raw), build.profile.CATALOG)
        catalog = json.loads(raw)["tools"]
        rows = selected.schema_response_fixtures()
        self.assertEqual(len(rows), 12)
        self.assertEqual(sum(row[3] == 0 for row in rows), 4)
        for label, ordinal, value, expected in rows:
            with self.subTest(fixture=label):
                self.assertEqual(catalog[ordinal - 1]["name"], {7: "hia_verify", 8: "hia_emit"}[ordinal])
                self.assertEqual(Draft202012Validator(catalog[ordinal - 1]["outputSchema"]).is_valid(value),
                                 expected == 0)
                self.assertFalse(value["result"]["adopted"])
        self.assertIs(selected.terminal_modules, retained.terminal_modules)
        self.assertIs(selected.original_terminal_controls, retained.original_terminal_controls)

    def test_old_report_header_cannot_relabel_new_programs(self):
        from experiments.hia_native_worker_read_c245_v1.test_request_build_source import CurrentRequestBuildSourceControls
        report, drivers = CurrentRequestBuildSourceControls().report()
        build.admit_author(report, drivers)
        for key, value in (("schema", "hepta.hia.current-native-read-request-author-replay.v1"),
                           ("status", "CURRENT_NATIVE_REQUEST_AUTHORS_REPRODUCED")):
            changed = copy.deepcopy(report); changed[key] = value
            with self.subTest(field=key), self.assertRaises(build.admission.SourceRefused):
                build.admit_author(changed, drivers)

    def test_author_timeout_preserves_partial_streams_and_primary_on_storage_failure(self):
        for fail_first in (False, True):
            with self.subTest(storage_failure=fail_first), tempfile.TemporaryDirectory() as temporary:
                folder = Path(temporary)
                original = subprocess.TimeoutExpired(["source-author"], 90,
                    output=b"original\x00out", stderr=b"original\x00err")
                storage = OSError(errno.ENOSPC, "source-only first stream failure")
                save = build.save
                def selected_save(path, raw, mode=0o600):
                    if fail_first and path.name == "source-author.stdout":
                        raise storage
                    return save(path, raw, mode)
                with patch.object(build.subprocess, "run", side_effect=original) as run, \
                     patch.object(build, "save", side_effect=selected_save):
                    with self.assertRaises(subprocess.TimeoutExpired) as caught:
                        build.author_process(ROOT, folder / "authored", folder, {})
                self.assertIs(caught.exception, original)
                self.assertEqual(run.call_count, 1)
                self.assertEqual(run.call_args.kwargs["timeout"], 90)
                self.assertEqual((folder / "source-author.stderr").read_bytes(), original.stderr)
                if fail_first:
                    self.assertIn("stream retention", " ".join(original.__notes__))
                else:
                    self.assertEqual((folder / "source-author.stdout").read_bytes(), original.stdout)

    def test_successful_author_with_missing_evidence_is_refused(self):
        failure = OSError(errno.ENOSPC, "source-only stream failure")
        result = subprocess.CompletedProcess(["source-author"], 0, b"out", b"err")
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            with patch.object(build.subprocess, "run", return_value=result), \
                 patch.object(build, "save", side_effect=failure):
                with self.assertRaises(build.admission.SourceRefused) as caught:
                    build.author_process(ROOT, folder / "authored", folder, {})
            self.assertIs(caught.exception.__cause__, failure)

    def test_build_preflight_primary_survives_report_failure_after_stage_cleanup(self):
        baseline, _ = build.profile.load_manifest()
        runner_name = "tools/hia_selfhost_child.py"
        runner = build.admission.capture(ROOT, runner_name, baseline["core_files"][runner_name])
        compiler = b"source-only-non-executable-compiler-fixture"
        original = subprocess.TimeoutExpired(["source-import-preflight"], 30,
                                             output=b"original out", stderr=b"original err")
        failures, closed, rechecked = [], [], []
        class SourceOnlyStages:
            def __init__(self, *_args):
                self.calls = []; self.attempts = []
            def recheck(self):
                rechecked.append(True)
            def close(self):
                closed.append(True)
        save = build.save
        def fail_report(path, raw, mode=0o600):
            if path.name == "BUILD.json":
                error = OSError(errno.ENOSPC, "source-only final report failure")
                failures.append(error); raise error
            return save(path, raw, mode)
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary); image = folder / "compiler"; image.write_bytes(compiler)
            with ExitStack() as scope:
                for mocked in (
                    patch.object(build, "B3_BYTES", len(compiler)),
                    patch.object(build, "B3_SHA256", build.admission.pin(compiler)["sha256"]),
                    patch.object(build, "B3_SOURCE", runner_name),
                    patch.object(build, "B3_SOURCE_PIN", build.admission.pin(runner)),
                    patch.object(build, "NativeStages", SourceOnlyStages),
                    patch.object(build, "save", side_effect=fail_report),
                    patch.object(request_imports, "run_preflight", side_effect=original),
                ):
                    scope.enter_context(mocked)
                with self.assertRaises(subprocess.TimeoutExpired) as caught:
                    build.build(ROOT, image, folder / "build")
        self.assertIs(caught.exception, original)
        self.assertEqual(closed, [True])
        self.assertEqual(rechecked, [True])
        self.assertEqual(len(failures), 1)
        self.assertIn("report-retention", " ".join(original.__notes__))


if __name__ == "__main__":
    unittest.main()
