"""Installed-release source closure and build custody, without native claims.

Recording compile stages below never execute a machine image. The actual
ledger/journal and captured helper controls run separately after a new cold
qualification of the complete source tree.
"""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_installed_release_ledger_protocol import SOURCE_NAME
from tools import build_hia_installed_release_ledger as builder
from tools.generate_hia_installed_release_ledger import document
from tools.hia_selfhost_contract import ROOT, validate_contract

CLOSURE = (
    SOURCE_NAME,
    "tools/generate_hia_installed_release_ledger.py",
    "tools/build_hia_installed_release_ledger.py",
    "tools/build_hia_installed_release_ledger_candidate.py",
    "tools/hia_installed_release_ledger_helper.py",
    "tools/qualify_hia_installed_release_ledger.py",
    "tools/qualify_hia_installed_release_ledger_helper.py",
    "tests/test_hia_installed_release_source.py",
    "tests/fixtures/hia_installed_release/prepared_worker_release_subject.json",
    "hepta/hia_loaded_source.py",
    "hepta/hia_native_admission_io.py",
    "hepta/hia_json_preflight_native.py",
    "hepta/hia_installed_release_ledger_protocol.py",
    "hepta/hia_installed_release_ledger_native.py",
    "hepta/hia_installed_release_journal.py",
    "hepta/hia_installed_release_helper_ops.py",
)


class InstalledReleaseSourceTests(unittest.TestCase):
    def test_current_authoring_reproduces_the_complete_retained_hia(self):
        raw = (ROOT / SOURCE_NAME).read_bytes()
        self.assertEqual(raw, render_assembly(document()).encode())
        checked = assemble_program(raw)
        self.assertGreater(len(checked.as_dict()["functions"]), 1)

    def test_complete_source_contract_includes_native_and_helper_closure(self):
        files = validate_contract()["source_identity"]["files"]
        for name in CLOSURE:
            with self.subTest(path=name):
                self.assertEqual(files[name], sha256((ROOT / name).read_bytes()).hexdigest())

    def test_cold_refusal_preserves_absent_and_existing_output(self):
        with tempfile.TemporaryDirectory(prefix="hia-installed-cold-refusal-") as temporary:
            root = Path(temporary)
            compiler = root / "never-executed.bin"
            compiler.write_bytes(b"unqualified compiler; never executed")
            cold = root / "cold.json"
            existing = root / "existing"
            existing.mkdir()
            marker = existing / "owned.txt"
            marker.write_bytes(b"original owned bytes")
            before = existing.stat()
            absent = root / "absent"
            for value in ([], {}, {"status": "COLD_SELFHOST_REPLAY_PASS", "checks": {}},
                          {"status": "COLD_SELFHOST_REPLAY_PASS", "checks": []}):
                cold.write_text(json.dumps(value))
                for output in (absent, existing):
                    with self.subTest(report=value, existing=output == existing):
                        with patch("tools.qualify_hia_selfhost.compile_stage") as stage:
                            with self.assertRaises(ValueError):
                                builder.build(output, compiler, cold)
                            stage.assert_not_called()
                        self.assertFalse(absent.exists())
                        self.assertEqual(list(existing.iterdir()), [marker])
                        self.assertEqual(marker.read_bytes(), b"original owned bytes")
                        after = existing.stat()
                        self.assertEqual((after.st_ino, after.st_mode, after.st_mtime_ns),
                                         (before.st_ino, before.st_mode, before.st_mtime_ns))

    def test_admitted_closure_must_contain_the_exact_ledger_before_output(self):
        with tempfile.TemporaryDirectory(prefix="hia-installed-source-refusal-") as temporary:
            root = Path(temporary)
            compiler, cold = root / "compiler", root / "cold"
            compiler.write_bytes(b"custody fixture")
            cold.write_bytes(b"custody fixture")
            for sources in ({}, {SOURCE_NAME: "0" * 64}):
                with self.subTest(sources=sources), patch.object(
                    builder, "admit_cold_build", return_value=sources
                ), patch("tools.qualify_hia_selfhost.compile_stage") as stage:
                    with self.assertRaises(ValueError):
                        builder.build(root / "absent", compiler, cold)
                    stage.assert_not_called()
                    self.assertFalse((root / "absent").exists())

    def custody_build(self, mutation=None):
        temporary = tempfile.TemporaryDirectory(prefix="hia-installed-build-custody-")
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        source = root / SOURCE_NAME
        source.parent.mkdir(parents=True)
        source.write_bytes(b"not HIA: source identity fixture only")
        compiler, cold, related = root / "compiler", root / "cold", root / "related.py"
        compiler.write_bytes(b"not executable: compiler identity fixture only")
        cold.write_bytes(b"admission is explicitly stubbed for custody controls")
        related.write_bytes(b"original dependency")
        def sources():
            return {SOURCE_NAME: sha256(source.read_bytes()).hexdigest(),
                    "related.py": sha256(related.read_bytes()).hexdigest()}
        admitted = sources()
        paths = {"source": source, "compiler": compiler, "cold": cold, "related": related}
        def compile_stage(output, name, supplied_compiler, supplied_source):
            self.assertEqual(name, "installed-release-ledger")
            self.assertEqual(supplied_compiler, compiler)
            self.assertEqual(supplied_source, source.read_bytes())
            image = output / "fixture.bin"
            image.write_bytes(b"not an executable; no native call")
            receipt = {"custody_stub": True, "native_execution": False,
                       "produced_sha256": sha256(image.read_bytes()).hexdigest()}
            if mutation == "receipt":
                receipt["produced_sha256"] = "0" * 64
            elif mutation is not None:
                target = paths[mutation]
                target.write_bytes(target.read_bytes() + b" changed")
            return image, receipt
        output = root / "output"
        with patch.object(builder, "ROOT", root), patch.object(
            builder, "admit_cold_build", return_value=admitted
        ), patch.object(builder, "current_sources", side_effect=sources), patch(
            "tools.qualify_hia_selfhost.compile_stage", side_effect=compile_stage
        ) as stage:
            if mutation is None:
                result = builder.build(output, compiler, cold)
                self.assertEqual(result, output / "manifest.json")
            else:
                with self.assertRaises(ValueError):
                    builder.build(output, compiler, cold)
                self.assertFalse((output / "manifest.json").exists())
                self.assertFalse((output / "build.json").exists())
            self.assertEqual(stage.call_count, 1)
        return output

    def test_changed_complete_inputs_and_image_receipt_prevent_publication(self):
        for target in ("source", "compiler", "cold", "related", "receipt"):
            with self.subTest(target=target):
                self.custody_build(target)

    def test_recording_stage_does_not_claim_semantics_or_worker_selection(self):
        output = self.custody_build()
        report = json.loads((output / "build.json").read_bytes())
        self.assertTrue(report["native_compile_receipt"]["custody_stub"])
        self.assertFalse(report["native_compile_receipt"]["native_execution"])
        for key in ("candidate_semantic_qualification", "historical_qualification_transferred",
                    "installed_worker_selection", "default_route_enabled",
                    "unknown_owner_recovery_qualified", "whole_stack_rewritten_in_hia"):
            self.assertIs(report[key], False, key)


if __name__ == "__main__":
    unittest.main()
