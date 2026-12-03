"""Cold-domain refusal controls for the actual executable-release entry points.

Reports/compiler/compile outputs here are explicit NONEXECUTING fixtures. The
complete report and Git/input readers are real; this file grants no cold or
native execution qualification. Final Native5 still runs on the common delivery.
"""
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
import os
import sys
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import build_hia_exec_release as builder
from tools import build_hia_json_preflight as admission
from tools import read_hia_exec_release as reader
from tools import qualify_hia_exec_release as qualifier
from tools.generate_hia_native_observer import reference_image
from tools.hia_native_cold_admission import admit_native_report
from tools.hia_component_input_custody import capture_component_custody

ROOT = Path(__file__).resolve().parents[1]


class ExecReleaseColdInputTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-exec-cold-inputs-")
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.root = self.base / "authoring"
        self.root.mkdir()
        names = set(reader.EXEC_SOURCES) | set(reader.INSTALLER_CUSTODY_INPUTS) | set(reader.DEVELOPMENT_INPUTS)
        names.add("tools/hia_selfhost_process_owner.py")
        for name in names:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((ROOT / name).read_bytes())
        native = {name for name in names if Path(name).suffix in reader.SOURCE_SUFFIXES}
        native.update((reader.CONTRACT, reader.NATIVE_METADATA, reader.NATIVE_AUTHORITY, "Makefile"))
        (self.root / "Makefile").write_bytes(b"# NONEXECUTING custody fixture\n")
        self.metadata = json.loads((ROOT / reader.NATIVE_METADATA).read_bytes())
        self.put(reader.NATIVE_METADATA, self.metadata)
        self.put(reader.NATIVE_AUTHORITY, {"schema": "hepta.hia.native-source-authority.v1",
                                         "paths": sorted(native)})
        self.contract = deepcopy(self.metadata)
        self.contract["source_identity"]["files"] = {
            name: sha256((self.root / name).read_bytes()).hexdigest()
            for name in sorted(native) if name != reader.CONTRACT}
        self.put(reader.CONTRACT, self.contract)
        self.sources = {name: sha256((self.root / name).read_bytes()).hexdigest() for name in sorted(native)}
        self.git("init", "-q")
        self.git("add", "--all")
        self.commit()
        self.head = self.git("rev-parse", "HEAD").strip()
        self.compiler_raw = b"NONEXECUTING compiler fixture; every native call is replaced"
        self.compiler_sha = sha256(self.compiler_raw).hexdigest()
        self.compiler = self.base / "B3.flat"
        self.cold = self.base / "cold.json"
        rows = []
        for number in (1, 2, 3):
            path = self.base / ("B" + str(number) + ".flat")
            path.write_bytes(self.compiler_raw)
            rows.append({"name": "B" + str(number), "produced_image": str(path),
                         "produced_bytes": len(self.compiler_raw), "produced_sha256": self.compiler_sha})
        self.index = {"schema": "hepta.hia.native-cold-generation-index.v1", "source_head": self.head,
                      "location_index_only": True, "hosted_qualification_claimed": False, "generations": rows}
        metadata = self.metadata["native_cold_qualification"]
        families = {row["family"] for row in metadata["phase_plan_catalog"] if row["kind"] == "qualification"}
        self.cold_record = {
            "schema": reader.NATIVE_COLD, "status": "NATIVE_COLD_SELFHOST_REPLAY_PASS",
            "returncode": 0, "profile": self.contract["profile"], "source_manifest": self.sources,
            "checks": {name: True for name in metadata["checks"]},
            "generation_sha256": [self.compiler_sha] * 3, "modified_generation_sha256": ["1" * 64, "2" * 64, "2" * 64],
            "seed_sha256": "3" * 64, "native_flat_observer_hex": reference_image().hex(),
            "qualification_wall_limit_seconds": 180, "cleanup_wall_limit_seconds": 3,
            "nested_wall_elapsed_ns": 1, "cleanup_wall_elapsed_ns": 0,
            "scheduler": {**metadata["scheduler"], "peak_phase_workers": 2, "peak_archive_workers": 1,
                          "peak_pending_archives": 2, "peak_unsealed_phases": 4},
            "qualification_families": {name: {"original": True, "modified": True} for name in families},
            "phases": [{**row, "nodes_retained": row["node_count"], "returncode": 0,
                        "cleanup_complete": True, "sealed": True, "journal_sha256": "4" * 64,
                        "archive_sha256": "5" * 64} for row in metadata["phase_plan_catalog"]],
            "fixture_only": "NONEXECUTING unit control, not a real qualification",
        }
        self.write_cold()
        self.counter = 0
        self.compile_mutation = None

    def put(self, name, value):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, sort_keys=True))

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, stderr=subprocess.PIPE, text=True)

    def commit(self):
        self.git("-c", "user.name=Exec custody control", "-c", "user.email=exec@example.invalid",
                 "commit", "--allow-empty", "-qm", "NONEXECUTING input-custody fixture")

    def write_cold(self, raw=None):
        if raw is None:
            raw = json.dumps(self.cold_record, sort_keys=True, separators=(",", ":")).encode()
        self.cold.write_bytes(raw)
        self.index["native_report"] = {"path": str(self.cold), **reader.pin(raw)}
        index_path = self.cold.with_suffix(".generations.json")
        index_path.write_text(json.dumps(self.index))
        self.binding = {"report": self.index["native_report"],
                        "location_index": {"path": str(index_path), **reader.pin(index_path.read_bytes())},
                        "generations": [{"name": row["name"], "path": row["produced_image"],
                                         "bytes": row["produced_bytes"], "sha256": row["produced_sha256"]}
                                        for row in self.index["generations"]]}

    def context(self, capture=None):
        capture = reader.Capture() if capture is None else capture
        context = reader.native_locations(capture, self.binding, self.root, self.sources,
                                          compiler=self.compiler_raw, cold_raw=self.cold.read_bytes())
        return capture, context

    def custody(self, names=reader.EXEC_SOURCES):
        captured = {name: (self.root / name).read_bytes() for name in (*names, *reader.DEVELOPMENT_INPUTS)}
        return capture_component_custody(self.compiler_raw, self.cold.read_bytes(), self.sources,
                                         captured, root=self.root)

    @staticmethod
    def elf():
        size = 178
        raw = b"\x7fELF\x02\x01\x01" + bytes(9)
        raw += struct.pack("<HHIQQQIHHHHHH", 2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
        raw += struct.pack("<IIQQQQQQ", 1, 5, 0, 0x400000, 0x400000, size, size, 4096)
        raw += struct.pack("<IIQQQQQQ", 0x6474e551, 6, 0, 0, 0, 0, 0, 16)
        return raw + b"\x0f\x0b"  # Deliberately never executed.

    def call_fixture(self, directory, label, artifact, source, produced):
        artifact = Path(artifact)
        artifact_raw = artifact.read_bytes()
        output = produced + bytes((1 << 20) - len(produced))
        input_path = directory / (label + ".input.bin")
        input_path.write_bytes(source)
        output_path = directory / (label + ".output.bin")
        output_path.write_bytes(output)
        request = {"source": str(input_path), "image": str(artifact),
                   "source_sha256": sha256(source).hexdigest(), "image_sha256": sha256(artifact_raw).hexdigest(),
                   "capacity": 1 << 20, "workspace_size": 1 << 20, "workspace_fill": 0,
                   "format": "flat-x86-64", "output": str(output_path)}
        receipt = {"status": "returned", "abi_status": 0, "core_u32": len(produced), "result_u64": len(produced),
                   "artifact_sha256": sha256(artifact_raw).hexdigest(), "image_sha256": sha256(artifact_raw).hexdigest(),
                   "input_sha256": sha256(source).hexdigest(), "source_sha256": sha256(source).hexdigest(),
                   "input_bytes": len(source), "source_unchanged": True, "forbidden_compiler_modules_loaded": [],
                   "output_sha256": sha256(output).hexdigest(), "format": "flat-x86-64",
                   "return_encoding": "zero-extended-u32", "produced_bytes": len(produced),
                   "produced_sha256": sha256(produced).hexdigest(),
                   "fixture_only": "NONEXECUTING_NATIVE_CALL_CONTROL"}
        for suffix, value in ((".request.json", request), (".receipt.json", receipt), (".stdout.log", receipt)):
            (directory / (label + suffix)).write_text(json.dumps(value))
        (directory / (label + ".stderr.log")).write_bytes(b"")
        return receipt, output

    def compile_setup(self, directory, label, compiler, source):
        produced = b"\x0f\x0b"
        path = directory / (label + ".image.bin")
        path.write_bytes(produced)
        receipt, unused = self.call_fixture(directory, label, compiler, source, produced)
        if self.compile_mutation is not None:
            callback, self.compile_mutation = self.compile_mutation, None
            callback()
        return path, receipt

    def pack_setup(self, directory, label, artifact, source):
        return self.call_fixture(directory, label, artifact, source, self.elf())

    def patched_builder(self):
        stack = ExitStack()
        stack.enter_context(patch.object(builder, "ROOT", self.root))
        stack.enter_context(patch.object(admission, "ROOT", self.root))
        stack.enter_context(patch.object(builder, "compile_stage", side_effect=self.compile_setup))
        stack.enter_context(patch.object(builder, "invoke", side_effect=self.pack_setup))
        return stack

    def build(self):
        self.counter += 1
        self.output = self.base / ("build-" + str(self.counter))
        with self.patched_builder():
            executable = builder.build(self.output, self.compiler, self.cold)
        record = json.loads((self.output / "build.json").read_bytes())
        return executable, record

    def test_actual_builder_and_independent_reader_keep_native_and_host_domains(self):
        executable, report = self.build()
        self.assertEqual(executable.read_bytes(), self.elf())
        self.assertEqual(report["native_cold_inputs"], self.binding)
        self.assertNotIn("tools/build_hia_exec_release.py", report["source_manifest"])
        self.assertIn("tools/build_hia_exec_release.py", report["component_input_custody"]["host_authoring_inputs"])
        self.assertFalse(report["whole_native_delivery_qualified"])
        capture = reader.Capture()
        pin = {"path": str(self.output / "build.json"), **reader.pin((self.output / "build.json").read_bytes())}
        actual, image, compiler = reader.build_evidence(capture, pin, self.root, False)
        capture.stable()
        self.assertEqual((actual, image, compiler), (report, self.elf(), self.compiler_raw))

    def test_independent_native_reader_runs_without_site_or_producer_imports(self):
        payload = {"repo": str(self.root), "binding": self.binding, "sources": self.sources,
                   "custody": self.custody(), "reader": str(ROOT / "tools/read_hia_exec_release.py")}
        code = """
import json,runpy,sys
from pathlib import Path
data=json.load(sys.stdin)
api=runpy.run_path(data['reader'],run_name='independent_data_reader')
capture=api['Capture']()
context=api['native_locations'](capture,data['binding'],Path(data['repo']),data['sources'])
api['native_custody'](capture,Path(data['repo']),data['custody'],context,
                     (*api['EXEC_SOURCES'],*api['DEVELOPMENT_INPUTS']))
capture.stable()
assert not any(n=='hepta' or n.startswith(('hepta.','tools.','tests.')) for n in sys.modules)
print('PASS_ISOLATED_DATA_READER_NONEXECUTING_CONTROL')
"""
        result = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", code],
                                cwd=self.base, env={"PATH": os.defpath},
                                input=json.dumps(payload).encode(), stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, timeout=120)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual(result.stdout, b"PASS_ISOLATED_DATA_READER_NONEXECUTING_CONTROL\n")

    def test_missing_original_index_or_any_generation_refuses_before_output(self):
        for path in [self.cold.with_suffix(".generations.json"), *(self.base / (name + ".flat")
                                                                  for name in ("B1", "B2", "B3"))]:
            raw = path.read_bytes()
            path.unlink()
            with self.subTest(path=path), self.assertRaises((OSError, ValueError)):
                self.build()
            self.assertFalse(self.output.exists())
            with self.assertRaises((OSError, ValueError)):
                self.context()
            path.write_bytes(raw)

    def test_foreign_cold_commit_is_rejected_by_builder_and_independent_custody(self):
        self.index["source_head"] = "0" * 40
        self.write_cold()
        with self.assertRaisesRegex(ValueError, "commit differs"):
            self.build()
        self.assertFalse(self.output.exists())
        capture, context = self.context()
        with self.assertRaisesRegex(ValueError, "commit differs"):
            reader.native_custody(capture, self.root, self.custody(), context,
                                  (*reader.EXEC_SOURCES, *reader.DEVELOPMENT_INPUTS))

    def test_dirty_hidden_host_blob_and_mode_cannot_enter_native_custody(self):
        name = "tools/read_hia_exec_release.py"
        path = self.root / name
        original = path.read_bytes()
        self.git("update-index", "--assume-unchanged", name)
        for mutation in ("bytes", "mode"):
            path.write_bytes(original)
            path.chmod(0o644)
            if mutation == "bytes":
                path.write_bytes(original + b"\n# altered author\n")
            else:
                path.chmod(0o755)
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                self.build()
            self.assertFalse(self.output.exists())

    def test_original_generation_or_git_commit_mutation_cannot_publish(self):
        path = self.base / "B1.flat"
        self.compile_mutation = lambda: path.write_bytes(b"changed original generation")
        with self.assertRaisesRegex(ValueError, "inputs changed"):
            self.build()
        self.assertFalse((self.output / "hia-exec-release").exists())
        self.assertFalse((self.output / "build.json").exists())
        path.write_bytes(self.compiler_raw)
        self.compile_mutation = self.commit
        with self.assertRaisesRegex(ValueError, "custody changed"):
            self.build()
        self.assertFalse((self.output / "hia-exec-release").exists())
        self.assertFalse((self.output / "build.json").exists())

    def test_independent_reader_rejects_false_custody_and_missing_host_or_native_inputs(self):
        capture, context = self.context()
        custody = self.custody()
        cases = []
        value = deepcopy(custody); value["host_authoring_is_native_qualified"] = True; cases.append(value)
        value = deepcopy(custody); value["whole_native_delivery_qualified"] = True; cases.append(value)
        value = deepcopy(custody); value["source_tree"] = "0" * 40; cases.append(value)
        value = deepcopy(custody); del value["host_authoring_inputs"]["tools/read_hia_exec_release.py"]; cases.append(value)
        value = deepcopy(custody); next(iter(value["native_inputs"].values()))["git_blob"] = "0" * 40; cases.append(value)
        for value in cases:
            with self.subTest(custody=value), self.assertRaises(ValueError):
                reader.native_custody(capture, self.root, value, context,
                                      (*reader.EXEC_SOURCES, *reader.DEVELOPMENT_INPUTS))

    def test_independent_terminal_guard_rechecks_head_mode_and_original_inputs(self):
        capture, context = self.context()
        reader.native_custody(capture, self.root, self.custody(), context,
                              (*reader.EXEC_SOURCES, *reader.DEVELOPMENT_INPUTS))
        path = self.base / "B1.flat"
        path.write_bytes(b"changed after independent read")
        with self.assertRaises(ValueError):
            capture.stable()
        path.write_bytes(self.compiler_raw)
        capture.stable()
        name = "tools/read_hia_exec_release.py"
        path = self.root / name
        self.git("update-index", "--assume-unchanged", name)
        path.chmod(0o755)
        with self.assertRaises(ValueError):
            capture.stable()
        path.chmod(0o644)
        capture.stable()
        self.commit()
        with self.assertRaises(ValueError):
            capture.stable()

    def test_independent_report_gate_preserves_all_native_budget_phase_and_observer_controls(self):
        good = deepcopy(self.cold_record)
        changes = (
            lambda r: r["checks"].update({next(iter(r["checks"])): False}),
            lambda r: r.update(qualification_wall_limit_seconds=181),
            lambda r: r.update(nested_wall_elapsed_ns=180_000_000_001),
            lambda r: r.update(cleanup_wall_elapsed_ns=3_000_000_001),
            lambda r: r.update(returncode=True),
            lambda r: r["scheduler"].update(peak_phase_workers=3),
            lambda r: r["qualification_families"].pop(next(iter(r["qualification_families"]))),
            lambda r: r["phases"].pop(),
            lambda r: r["phases"][0].update(returncode=False),
            lambda r: r["phases"][0].update(nodes_retained=r["phases"][0]["node_count"] - 1),
            lambda r: r["phases"][0].update(journal_sha256="0" * 64),
            lambda r: r.update(native_flat_observer_hex="00" * 1107),
            lambda r: r.update(modified_generation_sha256=["2" * 64] * 3),
            lambda r: r.update(generation_sha256=[self.compiler_sha, "6" * 64, self.compiler_sha]),
        )
        for change in changes:
            self.cold_record = deepcopy(good)
            change(self.cold_record)
            self.write_cold()
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.context()
            with self.assertRaises(ValueError):
                admit_native_report(self.compiler_raw, self.cold.read_bytes(), contract=self.contract,
                                    sources=self.sources, observer_bytes=reference_image())

    def test_negative_zero_matches_native_token_semantics_only_for_top_level_exit(self):
        raw = json.dumps(self.cold_record, sort_keys=True, separators=(",", ":")).encode()
        altered = raw.replace(b'"returncode":0,"scheduler"', b'"returncode":-0,"scheduler"', 1)
        self.assertNotEqual(altered, raw)
        self.write_cold(altered)
        self.context()
        admit_native_report(self.compiler_raw, altered, contract=self.contract,
                            sources=self.sources, observer_bytes=reference_image())
        altered = raw.replace(b'"cleanup_wall_elapsed_ns":0', b'"cleanup_wall_elapsed_ns":-0', 1)
        self.write_cold(altered)
        with self.assertRaises(ValueError):
            self.context()
        with self.assertRaises(ValueError):
            admit_native_report(self.compiler_raw, altered, contract=self.contract,
                                sources=self.sources, observer_bytes=reference_image())

    def test_original_report_path_and_sidecar_cannot_be_relabelled_as_captured_copy(self):
        changed = deepcopy(self.binding)
        copy = self.base / "copied-cold.json"
        copy.write_bytes(self.cold.read_bytes())
        changed["report"]["path"] = str(copy)
        with self.assertRaises(ValueError):
            reader.native_locations(reader.Capture(), changed, self.root, self.sources)
        changed["location_index"]["path"] = str(copy.with_suffix(".generations.json"))
        copy.with_suffix(".generations.json").write_bytes(self.cold.with_suffix(".generations.json").read_bytes())
        with self.assertRaisesRegex(ValueError, "exact original report"):
            reader.native_locations(reader.Capture(), changed, self.root, self.sources)

    def test_native_source_omission_or_redirect_is_not_host_authoring(self):
        name = reader.EXEC_SOURCES[0]
        path = self.root / name
        raw = path.read_bytes()
        target = self.base / "redirected-native.hepta"
        target.write_bytes(raw)
        path.unlink()
        path.symlink_to(target)
        with self.assertRaises((OSError, ValueError)):
            self.context()
        with self.assertRaises((OSError, ValueError)):
            self.build()
        self.assertFalse(self.output.exists())
        path.unlink(); path.write_bytes(raw)
        changed = dict(self.sources); del changed[name]
        with self.assertRaises(ValueError):
            reader.native_locations(reader.Capture(), self.binding, self.root, changed)

    def test_legacy_independent_reader_retains_exact_return_checks_and_all_source_pins(self):
        unused, original = self.build()
        full = {name: sha256((self.root / name).read_bytes()).hexdigest() for name in reader.EXEC_SOURCES}
        cold = {"schema": "hepta.hia.selfhost-cold-replay.v1", "status": "COLD_SELFHOST_REPLAY_PASS",
                "returncode": 0, "checks": {name: True for name in reader.COLD_CHECKS},
                "generation_sha256": [self.compiler_sha] * 3, "source_manifest": full}
        legacy = deepcopy(original)
        for name in ("native_cold_inputs", "component_input_custody", "development_inputs"):
            del legacy[name]
        legacy["source_manifest"] = full
        def observed():
            raw = json.dumps(cold).encode()
            (self.output / "captured-cold.json").chmod(0o600)
            (self.output / "captured-cold.json").write_bytes(raw)
            legacy["cold_report_sha256"] = sha256(raw).hexdigest()
            (self.output / "build.json").chmod(0o600)
            (self.output / "build.json").write_text(json.dumps(legacy))
            record = {"path": str(self.output / "build.json"), **reader.pin((self.output / "build.json").read_bytes())}
            return reader.build_evidence(reader.Capture(), record, self.root, False)
        observed()
        for value in (True, False, 0.0, 1, None):
            cold["returncode"] = value
            with self.subTest(returncode=value), self.assertRaises(ValueError):
                observed()
        cold["returncode"] = 0
        cold["checks"].pop(next(iter(cold["checks"])))
        with self.assertRaises(ValueError):
            observed()
        cold["checks"] = {name: True for name in reader.COLD_CHECKS}
        del full["tools/read_hia_exec_release.py"]
        with self.assertRaises(ValueError):
            observed()

    def test_actual_installer_and_independent_reader_share_original_native_campaign(self):
        from tools import build_hia_release_install as installer
        output = self.base / "installer"
        with self.patched_builder(), patch.object(installer, "ROOT", self.root), \
                patch.object(installer, "compile_stage", side_effect=self.compile_setup), \
                patch.object(installer, "invoke", side_effect=self.pack_setup):
            executable = installer.build(output, self.compiler, self.cold)
        path = output / "build.json"
        good = json.loads(path.read_bytes())
        def observe(record):
            path.write_text(json.dumps(record))
            capture, context = self.context()
            pin = {"path": str(path), **reader.pin(path.read_bytes())}
            actual = reader.installer_evidence(capture, pin, self.root, False,
                                               self.compiler_raw, native_context=context)
            capture.stable()
            return actual
        self.assertEqual(observe(good), executable.read_bytes())
        mutations = (
            lambda row: row.update(cold_report_sha256="0" * 64),
            lambda row: row["source_sha256"].pop("tools/build_hia_release_install.py"),
            lambda row: row["development_inputs"].pop("tools/hia_cold_compiler.py"),
            lambda row: row["component_input_custody"]["host_authoring_inputs"][
                "tools/build_hia_release_install.py"].update(git_blob="0" * 40),
            lambda row: row["component_input_custody"]["host_authoring_inputs"].pop(
                "tools/hia_sqlite_build_inputs.py"),
            lambda row: row["component_input_custody"]["host_authoring_inputs"][
                "tools/hia_sqlite_build_inputs.py"].update(sha256="0" * 64),
        )
        for mutation in mutations:
            record = deepcopy(good)
            mutation(record)
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                observe(record)

    def test_independent_git_reader_recomputes_raw_commit_tree_and_blob_identities(self):
        custody = self.custody()
        real = reader.git_read
        for kind in ("commit", "tree", "--batch"):
            capture, context = self.context()
            seen = []
            def altered(repo, *args, data=None):
                raw = real(repo, *args, data=data)
                if len(args) == 3 and args[:2] == ("cat-file", kind):
                    seen.append(kind)
                    return raw + b"\n"
                if kind == "--batch" and args == ("cat-file", "--batch"):
                    seen.append(kind)
                    # Keep the advertised object name/length; alter actual bytes.
                    end = raw.index(b"\n") + 1
                    return raw[:end] + bytes([raw[end] ^ 1]) + raw[end + 1:]
                return raw
            with self.subTest(kind=kind), patch.object(reader, "git_read", side_effect=altered), \
                    self.assertRaises(ValueError):
                reader.native_custody(capture, self.root, custody, context,
                                      (*reader.EXEC_SOURCES, *reader.DEVELOPMENT_INPUTS))
            self.assertTrue(seen)

    def test_real_qualifier_handoff_preserves_original_native_inputs_after_original_first_freeze(self):
        def original(run, identity):
            folder = run.directory / identity
            folder.mkdir()
            raw = json.dumps({"schema": "NONEXECUTING_ORIGINAL_FIXTURE", "cases": [
                {"id": name, "source_hex": b"v8 selfhost_exec\n".hex(), "executions": []}
                for name in qualifier.VALID_CASES]}).encode()
            path = run.remember(folder / "original.json", raw)
            run.commands.append({"id": identity, "original": {"path": str(path), **reader.pin(raw)}})
            return raw
        directory = self.base / "qualifier"
        with self.patched_builder(), patch.object(qualifier, "ROOT", self.root), \
                patch.object(qualifier.Run, "original", original), \
                patch.object(qualifier, "installer", side_effect=RuntimeError("END_NONEXECUTING_HANDOFF_CONTROL")) as install:
            report = qualifier.qualify(directory, self.compiler, self.cold)
        self.assertEqual(install.call_count, 1)
        self.assertEqual(install.call_args.args[1:], (self.compiler, self.cold, False))
        self.assertEqual(report["status"], "HOLD")
        self.assertEqual(report["native_cold_inputs"], self.binding)
        frozen = json.loads((directory / "expectations.json").read_bytes())
        self.assertFalse(frozen["candidate_started"])
        self.assertEqual(frozen["native_cold_inputs"], self.binding)
        self.assertEqual(frozen["component_input_custody"], report["component_input_custody"])
        self.assertEqual([row["id"] for row in report["commands"]], ["original-first", "original-second"])
        self.assertTrue(any("END_NONEXECUTING_HANDOFF_CONTROL" in error for error in report["errors"]))
        capture, context = self.context()
        reader.native_custody(capture, self.root, report["component_input_custody"], context,
            (*reader.EXEC_SOURCES, "tools/hia_selfhost_process_owner.py", *reader.DEVELOPMENT_INPUTS))
        capture.stable()


if __name__ == "__main__":
    unittest.main()
