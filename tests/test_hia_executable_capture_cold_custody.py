"""Real builder custody controls over physical Git inputs and generation files.

These tests do not qualify a compiler or HIA cold report. Only the preceding
complete cold admission and native compilation/assembly are doubles. The
unchanged builder input inventory, native location reader, Git custody,
complete pack receipt checker and terminal rereads execute normally.
"""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import build_hia_executable_capture as builder
from tools import build_hia_json_preflight as preflight
from tools.hia_cold_compiler import INDEX_SCHEMA, NATIVE_CUSTODY_INPUTS
from tools.hia_native_cold_admission import SCHEMA as NATIVE_SCHEMA

REPOSITORY = Path(__file__).resolve().parents[1]


class ExecutableCaptureColdCustodyTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-capture-custody-")
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name).resolve()
        self.root = self.directory / "source"
        self.root.mkdir()
        self.git("init", "-q")
        self.git("config", "user.name", "Capture custody control")
        self.git("config", "user.email", "capture-custody@example.invalid")
        self.captured = {}
        for name in (*builder.INPUTS, *NATIVE_CUSTODY_INPUTS):
            data = (REPOSITORY / name).read_bytes()
            self.put(name, data)
        self.put("hepta/runtime_control.py", b"# additional captured runtime input\n")
        self.commit()
        self.head = self.git("rev-parse", "HEAD").decode().strip()
        self.compiler_bytes = b"synthetic-generation-control-never-executed"
        self.generations = [self.directory / ("B" + str(number)) for number in (1, 2, 3)]
        for path in self.generations:
            path.write_bytes(self.compiler_bytes)
        self.compiler = self.generations[-1]
        self.assembler = self.directory / "assembler"
        self.assembler.write_bytes(b"synthetic-assembler-control-never-executed")
        self.sources = {name: sha256(self.captured[name]).hexdigest()
                        for name in (builder.POLICY_SOURCE, builder.RAW_SOURCE)}
        self.report_path = self.directory / "cold.json"
        self.index_path = self.report_path.with_suffix(".generations.json")
        self.report = {"schema": NATIVE_SCHEMA, "source_manifest": self.sources,
                       "generation_sha256": [sha256(self.compiler_bytes).hexdigest()] * 3}
        self.write_report()
        self.output = self.directory / "component"
        self.compiles = []
        self.assemblies = []
        self.mutate = None
        self.start_patch(patch.object(builder, "ROOT", self.root))
        self.start_patch(patch.object(builder, "admit_cold_build", side_effect=self.admit))
        self.start_patch(patch.object(preflight, "admit_cold_build", side_effect=self.admit))
        self.start_patch(patch.object(builder, "current_sources", side_effect=lambda: dict(self.sources)))
        self.start_patch(patch.object(builder, "compile_stage", side_effect=self.compile))
        self.start_patch(patch.object(builder, "assemble", side_effect=self.assemble))

    def start_patch(self, value):
        result = value.start()
        self.addCleanup(value.stop)
        return result

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, stderr=subprocess.PIPE)

    def put(self, name, raw):
        target = self.root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        self.captured[name] = raw

    def commit(self):
        self.git("add", "--all")
        self.git("commit", "-qm", "capture custody control source")

    def write_report(self):
        self.report["source_manifest"] = self.sources
        raw = (json.dumps(self.report, sort_keys=True) + "\n").encode()
        self.report_path.write_bytes(raw)
        index = {"schema": INDEX_SCHEMA, "source_head": self.head,
                 "native_report": {"path": str(self.report_path), "bytes": len(raw),
                                   "sha256": sha256(raw).hexdigest()},
                 "generations": [
                     {"name": "B" + str(number), "produced_image": str(path),
                      "produced_bytes": len(self.compiler_bytes),
                      "produced_sha256": sha256(self.compiler_bytes).hexdigest()}
                     for number, path in enumerate(self.generations, 1)],
                 "location_index_only": True, "hosted_qualification_claimed": False}
        self.index_path.write_text(json.dumps(index, sort_keys=True) + "\n")

    def admit(self, compiler, report):
        self.assertEqual(compiler, self.compiler_bytes)
        self.assertEqual(report, self.report_path.read_bytes())
        return dict(self.sources)

    def compile(self, output, label, compiler, source):
        self.assertEqual(label, "executable-capture")
        self.assertEqual(Path(compiler), self.compiler)
        self.assertEqual(source, self.captured[builder.POLICY_SOURCE])
        self.compiles.append((str(compiler), bytes(source)))
        policy = b"synthetic-policy-control-never-executed"
        image = Path(output) / (label + ".image.bin")
        image.write_bytes(policy)
        (Path(output) / (label + ".output.bin")).write_bytes(policy)
        artifact_sha = sha256(self.compiler_bytes).hexdigest()
        source_sha = sha256(source).hexdigest()
        receipt = {"status": "returned", "abi_status": 0, "core_u32": len(policy),
                   "result_u64": len(policy), "format": "flat-x86-64",
                   "return_encoding": "zero-extended-u32",
                   "output_sha256": sha256(policy).hexdigest(),
                   "artifact_sha256": artifact_sha, "image_sha256": artifact_sha,
                   "input_sha256": source_sha, "source_sha256": source_sha,
                   "input_bytes": len(source), "source_unchanged": True,
                   "forbidden_compiler_modules_loaded": []}
        if self.mutate is not None:
            self.mutate()
        return image, receipt

    def assemble(self, output, source, assembler):
        self.assertEqual(source, self.captured[builder.RAW_SOURCE])
        self.assertEqual(Path(assembler), self.assembler)
        self.assemblies.append((str(assembler), bytes(source)))
        return b"synthetic-effects-control-never-executed", {"scope": "unexecuted-unit-double"}

    def build(self, *, development=False):
        return builder.build(self.output, self.compiler, self.assembler,
                             None if development else self.report_path,
                             development=development)

    def refuse(self, pattern=None):
        context = self.assertRaises(ValueError) if pattern is None else self.assertRaisesRegex(ValueError, pattern)
        with context:
            self.build()
        self.assertFalse((self.output / "manifest.json").exists())
        self.assertFalse((self.output / "build.json").exists())

    def test_native_map_stays_native_and_all_host_inputs_have_exact_git_custody(self):
        manifest_path = self.build()
        report = json.loads((self.output / "build.json").read_bytes())
        manifest = json.loads(manifest_path.read_bytes())
        custody = report["component_input_custody"]
        self.assertEqual(set(custody["native_inputs"]), {builder.POLICY_SOURCE, builder.RAW_SOURCE})
        expected = set(self.captured)
        self.assertEqual(set(custody["native_inputs"]) | set(custody["host_authoring_inputs"]), expected)
        self.assertEqual(report["source_manifest"], self.sources)
        self.assertFalse(set(custody["host_authoring_inputs"]) & set(self.sources))
        self.assertEqual(custody["source_head"], self.head)
        self.assertEqual(set(report["component_inputs"]), set(builder.INPUTS))
        self.assertEqual(set(report["development_inputs"]), set(NATIVE_CUSTODY_INPUTS))
        self.assertIs(custody["host_authoring_is_native_qualified"], False)
        self.assertIs(custody["whole_native_delivery_qualified"], False)
        self.assertIs(report["whole_native_delivery_qualified"], False)
        self.assertEqual(manifest["receipt_sha256"],
                         sha256((self.output / "build.json").read_bytes()).hexdigest())
        for name, row in (custody["native_inputs"] | custody["host_authoring_inputs"]).items():
            self.assertEqual(self.git("cat-file", "blob", row["git_blob"]), self.captured[name])
            self.assertEqual(row["sha256"], sha256(self.captured[name]).hexdigest())
        self.assertEqual(len(self.compiles), 1)
        self.assertEqual(len(self.assemblies), 1)

    def test_native_assembly_omission_cannot_be_relabelled_as_authoring(self):
        del self.sources[builder.RAW_SOURCE]
        self.write_report()
        self.refuse("native implementation source is absent")
        self.assertEqual(self.compiles, [])

    def test_current_commit_must_match_generation_index_source_head(self):
        self.put("new_authoring.txt", b"new commit, identical captured producer bytes\n")
        self.commit()
        self.refuse("component authoring commit differs")
        self.assertEqual(self.compiles, [])

    def test_late_authoring_helper_bytes_are_rejected(self):
        name = NATIVE_CUSTODY_INPUTS[0]
        self.mutate = lambda: (self.root / name).write_bytes(self.captured[name] + b"\n# changed\n")
        self.refuse()
        self.assertEqual(len(self.compiles), 1)

    def test_mode_only_drift_is_rejected_even_when_git_ignores_modes(self):
        self.git("config", "core.filemode", "false")
        name = NATIVE_CUSTODY_INPUTS[0]
        def mutate():
            (self.root / name).chmod(0o755)
            self.assertEqual(self.git("status", "--porcelain", "--untracked-files=no"), b"")
        self.mutate = mutate
        self.refuse("executable mode")

    def test_late_new_commit_is_rejected_with_identical_captured_input_bytes(self):
        def mutate():
            self.put("unrelated.txt", b"advance source commit\n")
            self.commit()
        self.mutate = mutate
        self.refuse("custody changed")

    def test_each_physical_cold_generation_is_reread_after_compile(self):
        for number, generation in enumerate(self.generations, 1):
            with self.subTest(generation=number):
                self.output = self.directory / ("component-B" + str(number))
                self.mutate = lambda path=generation: path.write_bytes(self.compiler_bytes + b"-changed")
                self.refuse()
                generation.write_bytes(self.compiler_bytes)
        self.assertEqual(len(self.compiles), 3)

    def test_location_index_is_reread_after_compile(self):
        original = self.index_path.read_bytes()
        self.mutate = lambda: self.index_path.write_bytes(original + b"\n")
        self.refuse("cold generation inputs changed")

    def test_complete_cold_report_is_reread_after_compile(self):
        original = self.report_path.read_bytes()
        self.mutate = lambda: self.report_path.write_bytes(original + b"\n")
        self.refuse("construction input drift")

    def test_legacy_all_input_map_requirement_remains_unchanged(self):
        self.report["schema"] = "hepta.hia.selfhost-cold-replay.v1"
        self.sources = {name: sha256(raw).hexdigest() for name, raw in self.captured.items()}
        self.write_report()
        self.build()
        report = json.loads((self.output / "build.json").read_bytes())
        self.assertNotIn("component_input_custody", report)
        self.assertNotIn("development_inputs", report)
        self.assertEqual(report["source_manifest"], self.sources)
        self.output = self.directory / "legacy-missing"
        del self.sources["tools/build_hia_executable_capture.py"]
        self.write_report()
        self.refuse("inputs differ from matching cold source")
        self.assertEqual(len(self.compiles), 1)

    def test_explicit_development_does_not_select_or_claim_cold_inputs(self):
        self.report_path.unlink()
        self.index_path.unlink()
        for generation in self.generations[:2]:
            generation.unlink()
        self.build(development=True)
        report = json.loads((self.output / "build.json").read_bytes())
        self.assertEqual(report["scope"], "DEVELOPMENT_COMPONENT")
        self.assertIsNone(report["cold_report_sha256"])
        self.assertIsNone(report["source_manifest"])
        self.assertNotIn("component_input_custody", report)
        self.assertIs(report["whole_native_delivery_qualified"], False)

    def test_failed_original_cold_admission_stops_before_construction(self):
        with patch.object(builder, "admit_cold_build", side_effect=ValueError("original gate rejected")):
            self.refuse("original gate rejected")
        self.assertFalse(self.output.exists())
        self.assertEqual(self.compiles, [])
        self.assertEqual(self.assemblies, [])


if __name__ == "__main__":
    unittest.main()
