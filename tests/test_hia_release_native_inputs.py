"""Release input custody controls, not synthetic cold qualification.

Physical Git objects, generation files and native packer return observations
are real. Only the full cold admission and HIA compilation are fixture setup.
The separate integration job repeats construction with an actual cold compiler.
"""
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import build_hia_release_install as installer
from tools import build_hia_release_selection as selector
from tools.hia_cold_compiler import NATIVE_CUSTODY_INPUTS
from tools.hia_native_cold_admission import SCHEMA
from tools.hia_native_worker_source_authority import SOURCE_SUFFIXES
from tools.hia_sqlite_build_inputs import SELF as SQLITE_INPUT_HELPER
from tests.test_hia_release_install import packer_admission_witness

ROOT = Path(__file__).resolve().parents[1]


class ReleaseNativeInputTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-release-native-inputs-")
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.root = self.base / "authoring"
        self.root.mkdir()
        names = set(installer.SOURCES) | set(installer.DIRECTORY_SOURCES)
        names |= set(selector.SOURCES) | set(NATIVE_CUSTODY_INPUTS)
        names.add(SQLITE_INPUT_HELPER)
        self.captured = {name: (ROOT / name).read_bytes() for name in names}
        for name, raw in self.captured.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        self.git("init", "-q")
        self.git("add", "--all")
        self.commit()
        self.head = self.git("rev-parse", "HEAD").strip()
        self.sources = {name: sha256(raw).hexdigest() for name, raw in self.captured.items()
                        if Path(name).suffix in SOURCE_SUFFIXES}
        self.compiler_bytes = b"nonexecutable compiler fixture; compilation is substituted"
        rows = []
        for name in ("B1", "B2", "B3"):
            path = self.base / (name + ".flat")
            path.write_bytes(self.compiler_bytes)
            rows.append({"name": name, "produced_image": str(path),
                         "produced_bytes": len(self.compiler_bytes),
                         "produced_sha256": sha256(self.compiler_bytes).hexdigest()})
        self.compiler = self.base / "B3.flat"
        self.cold = self.base / "cold.json"
        self.index = {"schema": "hepta.hia.native-cold-generation-index.v1",
                      "source_head": self.head, "location_index_only": True,
                      "hosted_qualification_claimed": False, "generations": rows}
        self.write_cold()
        self.counter = 0
        self.compile_mutation = None
        self.packer_status = 0
        self.variants = ((installer, "installer"), (installer, "directory"), (selector, None))

    def git(self, *args):
        return subprocess.check_output(["/usr/bin/git", *args], cwd=self.root,
                                       stderr=subprocess.PIPE, text=True)

    def commit(self):
        self.git("-c", "user.name=Release control", "-c",
                 "user.email=release@example.invalid", "commit", "--allow-empty",
                 "-qm", "Unexecuted cold/compile setup for input custody")

    def write_cold(self):
        report = {"schema": SCHEMA, "source_manifest": self.sources,
                  "generation_sha256": [sha256(self.compiler_bytes).hexdigest()] * 3}
        self.cold.write_text(json.dumps(report))
        raw = self.cold.read_bytes()
        self.index["native_report"] = {"path": str(self.cold), "bytes": len(raw),
                                      "sha256": sha256(raw).hexdigest()}
        self.cold.with_suffix(".generations.json").write_text(json.dumps(self.index))

    def build(self, module, kind, *, legacy=False, sources=None, compiler=None):
        self.counter += 1
        self.output = self.base / ("output-" + str(self.counter))
        selected = self.sources if sources is None else sources
        cold = self.cold
        if legacy:
            cold = self.base / "legacy-control.json"
            cold.write_text(json.dumps({"schema": "hepta.hia.selfhost-cold-replay.v1",
                                        "source_manifest": selected,
                                        "scope": "isolated control, not qualified"}))
        witness, self.payload = packer_admission_witness(self.packer_status)
        def compile_setup(directory, label, unused_compiler, unused_source):
            path = directory / (label + ".isolated.bin")
            path.write_bytes(witness if label == "packer" else b"unexecuted policy fixture")
            if self.compile_mutation is not None:
                mutation, self.compile_mutation = self.compile_mutation, None
                mutation()
            return path, {"scope": "NONEXECUTING_BUILD_SETUP_FIXTURE"}
        with ExitStack() as context:
            context.enter_context(patch.object(module, "ROOT", self.root))
            context.enter_context(patch.object(module, "admit_cold_build", return_value=selected))
            context.enter_context(patch("tools.build_hia_json_preflight.admit_cold_build",
                                       return_value=selected))
            context.enter_context(patch.object(module, "current_sources", return_value=selected))
            compile_call = context.enter_context(patch.object(module, "compile_stage",
                                                               side_effect=compile_setup))
            options = {} if kind is None else {"kind": kind}
            path = module.build(self.output, compiler or self.compiler, cold, **options)
        self.assertEqual(compile_call.call_count, 4 if module is selector else 3)
        return path, json.loads((self.output / "build.json").read_bytes())

    def assert_unpublished(self):
        for name in ("hia-release", "hia-directory-package-build", "hia-select", "build.json"):
            self.assertFalse((self.output / name).exists(), name)

    def test_three_native_release_variants_bind_all_original_domains(self):
        for module, kind in self.variants:
            with self.subTest(kind=kind):
                executable, report = self.build(module, kind)
                self.assertEqual(executable.read_bytes(), self.payload)
                receipt = report["component_input_custody"]
                self.assertEqual(receipt["source_head"], self.head)
                self.assertEqual(report["source_manifest"], self.sources)
                self.assertFalse(receipt["host_authoring_is_native_qualified"])
                self.assertFalse(receipt["whole_native_delivery_qualified"])
                self.assertEqual(set(report["development_inputs"]), set(NATIVE_CUSTODY_INPUTS))
                self.assertTrue(all(Path(name).suffix in SOURCE_SUFFIXES
                                    for name in receipt["native_inputs"]))
                self.assertIn("tools/build_hia_release_" +
                              ("selection" if module is selector else "install") + ".py",
                              receipt["host_authoring_inputs"])
                self.assertIn(SQLITE_INPUT_HELPER, receipt["host_authoring_inputs"])
                for name, row in (receipt["native_inputs"] | receipt["host_authoring_inputs"]).items():
                    self.assertEqual(self.git("cat-file", "blob", row["git_blob"]).encode(),
                                     self.captured[name])

    def test_absent_native_source_cannot_be_relabelled_as_authoring(self):
        name = "examples/hia_bootstrap/sha256_stream.hepta"
        del self.sources[name]
        self.write_cold()
        for module, kind in self.variants:
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "absent from cold authority"):
                self.build(module, kind)
            self.assertFalse(self.output.exists())

    def test_dirty_or_assume_unchanged_host_inputs_fail_before_output(self):
        name = "tools/hia_component_input_custody.py"
        path = self.root / name
        path.write_bytes(self.captured[name] + b"\n# changed\n")
        for hidden in (False, True):
            if hidden:
                self.git("update-index", "--assume-unchanged", name)
            for module, kind in self.variants:
                with self.subTest(kind=kind, hidden=hidden), self.assertRaises(ValueError):
                    self.build(module, kind)
                self.assertFalse(self.output.exists())

    def test_foreign_campaign_or_other_compiler_fails_before_output(self):
        self.index["source_head"] = "0" * 40
        self.write_cold()
        for module, kind in self.variants:
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "commit differs"):
                self.build(module, kind)
            self.assertFalse(self.output.exists())
        self.index["source_head"] = self.head
        self.write_cold()
        other = self.base / "other.flat"
        other.write_bytes(b"foreign compiler control")
        for module, kind in self.variants:
            with self.subTest(kind=kind), self.assertRaisesRegex(
                    ValueError, "SQLite inputs differ from the admitted physical cold campaign"):
                self.build(module, kind, compiler=other)
            self.assertFalse(self.output.exists())

    def test_all_original_generation_files_and_index_remain_required(self):
        for name in ("B1.flat", "B2.flat", "cold.generations.json"):
            path = self.base / name
            raw = path.read_bytes()
            path.unlink()
            for module, kind in self.variants:
                with self.subTest(kind=kind, missing=name), self.assertRaises(ValueError):
                    self.build(module, kind)
                self.assertFalse(self.output.exists())
            path.write_bytes(raw)

    def test_commit_drift_during_compile_cannot_publish_unchanged_bytes(self):
        for module, kind in self.variants:
            self.index["source_head"] = self.git("rev-parse", "HEAD").strip()
            self.write_cold()
            self.compile_mutation = self.commit
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "custody changed"):
                self.build(module, kind)
            self.assert_unpublished()

    def test_original_generation_mutation_after_capture_cannot_publish(self):
        first = self.base / "B1.flat"
        for module, kind in self.variants:
            first.write_bytes(self.compiler_bytes)
            self.compile_mutation = lambda: first.write_bytes(b"replaced original generation")
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "inputs changed"):
                self.build(module, kind)
            self.assert_unpublished()

    def test_native_packer_error_keeps_no_publication_for_all_three_variants(self):
        self.packer_status = 1
        for module, kind in self.variants:
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                self.build(module, kind)
            self.assert_unpublished()

    def test_legacy_keeps_every_authoring_input_in_its_original_source_map(self):
        complete = {name: sha256(raw).hexdigest() for name, raw in self.captured.items()}
        for module, kind in self.variants:
            with self.subTest(kind=kind):
                executable, report = self.build(module, kind, legacy=True, sources=complete)
                self.assertEqual(executable.read_bytes(), self.payload)
                self.assertNotIn("component_input_custody", report)
                self.assertNotIn("development_inputs", report)
                with self.assertRaisesRegex(
                        ValueError, "legacy component inputs are not bound by the complete cold source"):
                    self.build(module, kind, legacy=True)
                self.assertFalse(self.output.exists())

    def test_current_host_helper_is_required_before_and_after_actual_compile_boundary(self):
        path = self.root / SQLITE_INPUT_HELPER
        original = self.captured[SQLITE_INPUT_HELPER]
        for module, kind in self.variants:
            with self.subTest(kind=kind, boundary="before"):
                path.unlink()
                with self.assertRaises(FileNotFoundError):
                    self.build(module, kind)
                self.assertFalse(self.output.exists())
                path.write_bytes(original)
            with self.subTest(kind=kind, boundary="after"):
                self.compile_mutation = lambda: path.write_bytes(original + b"\n# changed helper\n")
                with self.assertRaisesRegex(ValueError, "captured build input changed"):
                    self.build(module, kind)
                self.assert_unpublished()
                path.write_bytes(original)


if __name__ == "__main__":
    unittest.main()
