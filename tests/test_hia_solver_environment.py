"""A complete solver bundle is required before any positive SMT result."""
from __future__ import annotations

import base64
import csv
from hashlib import sha256
from importlib import metadata
import importlib.util
import io
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import hia_solver_environment as environment

ROOT = Path(__file__).resolve().parents[1]
HAVE_SOLVER = importlib.util.find_spec("z3") is not None
NATIVE = platform.system() == "Linux" and platform.machine() in ("x86_64", "amd64") and shutil.which("ld")


class RecordedDistribution:
    version = environment.DISTRIBUTION_VERSION

    def __init__(self, root):
        self.root = root
        self.records = {}
        self.metadata_directory = root / ("z3_solver-" + self.version + ".dist-info")
        self.metadata_directory.mkdir(parents=True)
        (self.metadata_directory / "METADATA").write_text("Metadata-Version: 2.1\nName: z3-solver\nVersion: " + self.version + "\n")
        self.metadata = metadata.PathDistribution(self.metadata_directory)
        suffix = "dll" if sys.platform in ("win32", "cygwin") else "dylib" if sys.platform == "darwin" else "so"
        self.library_name = "z3/lib/libz3." + suffix
        for name in ("z3/__init__.py", "z3/z3.py", "z3/z3core.py", "z3/z3types.py", "z3/z3consts.py"):
            self.add(name, b"# recorded binding\n")
        self.add(self.library_name, b"recorded native payload")
        self.add(self.library_name + ".version", b"recorded native alias")

    def add(self, name, data):
        path = self.locate_file(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        self.records[name] = ("sha256=" + base64.urlsafe_b64encode(sha256(data).digest()).decode().rstrip("="), str(len(data)))
        self.save_record()

    def locate_file(self, name):
        return self.root / name

    def save_record(self):
        out = io.StringIO()
        writer = csv.writer(out, lineterminator="\n")
        writer.writerows((name, *values) for name, values in sorted(self.records.items()))
        (self.metadata_directory / "RECORD").write_text(out.getvalue())

    def module(self, *, library=None, version=environment.SOLVER_VERSION):
        native = SimpleNamespace(_name=str(library or self.locate_file(self.library_name)))
        raw_function = SimpleNamespace(_objects={"library": native})
        version_wrapper = SimpleNamespace(__defaults__=(SimpleNamespace(f=raw_function),))
        return SimpleNamespace(__file__=str(self.locate_file("z3/__init__.py")),
            z3core=SimpleNamespace(Z3_get_version=version_wrapper), get_version_string=lambda: version)

    def controlled_identity(self, module, *, expected_version):
        """Model only this fake fixture's monitor; no native proof uses it."""
        bindings = sha256()
        for path in sorted(self.locate_file("z3").glob("*.py")):
            bindings.update(path.name.encode() + b"\0" + path.read_bytes() + b"\0")
        return {"name": "Z3", "version": expected_version,
                "binding_sha256": bindings.hexdigest(),
                "library_sha256": sha256(self.locate_file(self.library_name).read_bytes()).hexdigest(),
                "load_binding": {"fixture_only": True}}


class SolverInstallationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-solver-installation-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.distribution = RecordedDistribution(self.root / "package")
        self.metadata = patch.object(environment.metadata, "distribution", return_value=self.distribution.metadata)
        self.metadata.start()
        self.addCleanup(self.metadata.stop)
        self.controlled = patch.object(environment, "_controlled_solver_identity",
                                       side_effect=self.distribution.controlled_identity)
        self.controlled.start()
        self.addCleanup(self.controlled.stop)

    def failure(self, code):
        result = environment.inspect_solver_installation()
        self.assertEqual(result["status"], "unavailable", result)
        self.assertEqual(result["code"], code, result)
        self.assertNotIn("solver", result)
        return result

    def test_complete_raw_record_and_actual_loaded_library_are_bound(self):
        with patch.object(environment.importlib, "import_module", return_value=self.distribution.module()), \
                patch.object(metadata.PathDistribution, "read_text", side_effect=AssertionError("unbounded metadata read")), \
                patch.object(metadata.PathDistribution, "files", new=property(lambda self: (_ for _ in ()).throw(AssertionError("filtered metadata inventory")))):
            result = environment.inspect_solver_installation()
        self.assertEqual(result["status"], "available")
        self.assertEqual(result["solver"]["library_sha256"], sha256(b"recorded native payload").hexdigest())
        self.assertIn(self.distribution.library_name + ".version", result["files"])

    def test_load_identity_is_detached_and_never_reused_after_payload_change(self):
        module = self.distribution.module()
        with patch.object(environment.importlib, "import_module", return_value=module):
            loaded, identity = environment.load_pinned_solver_with_identity(include_path=True)
            self.assertIs(loaded, module)
            self.assertEqual(identity["library_path"], str(self.distribution.locate_file(self.distribution.library_name)))
            self.assertEqual(identity["library_sha256"], sha256(b"recorded native payload").hexdigest())
            self.distribution.locate_file(self.distribution.library_name).write_bytes(b"replaced native payload")
            with self.assertRaises(environment.SolverEnvironmentError) as final_boundary:
                environment.solver_identity(module)
            self.assertEqual(final_boundary.exception.code, "payload_identity")
            with self.assertRaises(environment.SolverEnvironmentError) as next_load:
                environment.load_pinned_solver_with_identity()
            self.assertEqual(next_load.exception.code, "payload_identity")
            self.assertEqual(identity["library_sha256"], sha256(b"recorded native payload").hexdigest())

    def test_same_size_native_change_during_import_is_rejected(self):
        library = self.distribution.locate_file(self.distribution.library_name)
        original = library.read_bytes()
        changed = original[:-1] + bytes([original[-1] ^ 1])
        self.assertEqual(len(original), len(changed))

        def change_during_import(name):
            self.assertEqual(name, "z3")
            library.write_bytes(changed)
            return self.distribution.module()

        with patch.object(environment.importlib, "import_module", side_effect=change_during_import):
            self.failure("loaded_library_changed")

    def test_missing_recorded_library_fails_before_import_without_distribution_files(self):
        self.distribution.locate_file(self.distribution.library_name).unlink()
        with patch.object(environment.importlib, "import_module") as importer:
            result = self.failure("payload_unavailable")
        importer.assert_not_called()
        self.assertIn(self.distribution.library_name, result["files"])

    def test_missing_alias_is_also_incomplete_even_if_primary_library_exists(self):
        self.distribution.locate_file(self.distribution.library_name + ".version").unlink()
        with patch.object(environment.importlib, "import_module") as importer:
            self.failure("payload_unavailable")
        importer.assert_not_called()

    def test_deleted_native_record_does_not_make_missing_bundle_acceptable(self):
        del self.distribution.records[self.distribution.library_name]
        self.distribution.save_record()
        self.failure("required_payload_unrecorded")

    def test_changed_native_bytes_do_not_match_valid_version_metadata(self):
        self.distribution.locate_file(self.distribution.library_name).write_bytes(b"changed! native payload")
        self.failure("payload_identity")

    def test_unrecorded_binding_code_is_not_part_of_qualified_bundle(self):
        self.distribution.locate_file("z3/extra.py").write_text("unrecorded = True\n")
        self.failure("unrecorded_binding")

    def test_system_library_with_same_version_cannot_substitute_for_bundle(self):
        other = self.root / "system-libz3.so"
        other.write_bytes(b"recorded native payload")
        with patch.object(environment.importlib, "import_module", return_value=self.distribution.module(library=other)):
            self.failure("loaded_library_origin")

    def test_native_version_must_match_distribution_version(self):
        with patch.object(environment.importlib, "import_module", return_value=self.distribution.module(version="4.8.12")):
            self.failure("loaded_solver_version")

    def test_controlled_import_rejection_cannot_be_replaced_by_disk_identity(self):
        with patch.object(environment.importlib, "import_module", return_value=self.distribution.module()), \
                patch.object(environment, "_controlled_solver_identity",
                             side_effect=environment.VerifiedSolverRejected("controlled admission refused")):
            self.failure("controlled_import_unavailable")

    def test_controlled_binding_must_match_the_same_recorded_payload(self):
        module = self.distribution.module()
        identity = self.distribution.controlled_identity(module, expected_version=environment.SOLVER_VERSION)
        identity["library_sha256"] = "0" * 64
        with patch.object(environment.importlib, "import_module", return_value=module), \
                patch.object(environment, "_controlled_solver_identity", return_value=identity):
            self.failure("controlled_identity_mismatch")

    def test_binding_import_undefined_symbol_becomes_structured_unavailable(self):
        with patch.object(environment.importlib, "import_module", side_effect=AttributeError("undefined symbol: Z3_solver_register_on_clause")):
            self.failure("binding_load_failed")
            with self.assertRaises(environment.SolverEnvironmentError):
                environment.load_pinned_solver()

    def test_missing_package_remains_optional_but_cannot_load(self):
        self.metadata.stop()
        with patch.object(environment.metadata, "distribution", side_effect=environment.metadata.PackageNotFoundError("z3-solver")):
            self.failure("distribution_missing")
            with self.assertRaises(environment.SolverEnvironmentError):
                environment.load_pinned_solver()

    def test_worker_pin_changes_if_the_recorded_native_payload_disappears(self):
        from hepta.hia_agent_contract import installation_manifest
        with patch.object(environment.importlib, "import_module", return_value=self.distribution.module()):
            before = installation_manifest()
            self.distribution.locate_file(self.distribution.library_name).unlink()
            after = installation_manifest()
        self.assertNotEqual(before["worker_sha256"], after["worker_sha256"])
        self.assertEqual(before["backend_sha256"], after["backend_sha256"])
        self.assertEqual(before["catalog_sha256"], after["catalog_sha256"])

    def test_record_failure_is_reported_without_import_or_exception_escape(self):
        (self.distribution.metadata_directory / "RECORD").unlink()
        with patch.object(environment.importlib, "import_module") as importer:
            self.failure("payload_unavailable")
        importer.assert_not_called()

    def test_record_changed_during_capture_is_not_a_valid_installation(self):
        original = environment._read_file
        record = self.distribution.metadata_directory / "RECORD"
        def change_after_metadata(path, limit, observation):
            result = original(path, limit, observation)
            if path.name == "__init__.py":
                record.write_bytes(record.read_bytes() + b"\n")
            return result
        with patch.object(environment, "_read_file", side_effect=change_after_metadata):
            self.failure("record_changed")

    def test_oversized_record_is_rejected_before_read_or_binding_import(self):
        record = self.distribution.metadata_directory / "RECORD"
        with record.open("wb") as handle:
            handle.truncate(environment.MAX_RECORD_BYTES + 1)
        with patch.object(environment.importlib, "import_module") as importer:
            self.failure("payload_bounds")
        importer.assert_not_called()

    def test_custom_distribution_and_noncanonical_metadata_are_rejected(self):
        with patch.object(environment.metadata, "distribution", return_value=self.distribution):
            self.failure("distribution_layout")
        alternate = self.root / "different.dist-info"
        alternate.mkdir()
        with patch.object(environment.metadata, "distribution", return_value=metadata.PathDistribution(alternate)):
            self.failure("distribution_layout")

    @unittest.skipUnless(hasattr(os, "mkfifo"), "POSIX FIFO support is required")
    def test_record_and_metadata_fifos_fail_before_waiting_or_binding_import(self):
        script = '''
import json,sys
from importlib import metadata
from pathlib import Path
from unittest.mock import patch
from hepta.hia_solver_environment import inspect_solver_installation
distribution=metadata.PathDistribution(Path(sys.argv[1]))
with patch.object(metadata,"distribution",return_value=distribution):
 result=inspect_solver_installation()
print(json.dumps({"status":result["status"],"code":result["code"]}))
'''
        for name in ("RECORD", "METADATA"):
            with self.subTest(name=name):
                path = self.distribution.metadata_directory / name
                original = path.read_bytes()
                path.unlink()
                os.mkfifo(path)
                try:
                    completed = subprocess.run([sys.executable, "-B", "-c", script, str(path.parent)],
                        cwd=ROOT, text=True, capture_output=True, timeout=5)
                finally:
                    path.unlink()
                    path.write_bytes(original)
                self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
                self.assertEqual(json.loads(completed.stdout), {"status": "unavailable", "code": "payload_bounds"})

    @unittest.skipUnless(hasattr(os, "symlink"), "symlinks are required")
    def test_native_symlink_is_not_a_recorded_regular_payload(self):
        path = self.distribution.locate_file(self.distribution.library_name)
        outside = self.root / "outside-native"
        outside.write_bytes(path.read_bytes())
        path.unlink()
        path.symlink_to(outside)
        with patch.object(environment.importlib, "import_module") as importer:
            self.failure("payload_unavailable")
        importer.assert_not_called()

    @unittest.skipUnless(hasattr(os, "mkfifo"), "POSIX FIFO support is required")
    def test_native_fifo_is_rejected_without_waiting_for_a_writer(self):
        fifo = self.root / "native-fifo"
        os.mkfifo(fifo)
        script = '''
import json,sys
from pathlib import Path
from hepta.hia_solver_environment import _read_file,SolverEnvironmentError
try:
 _read_file(Path(sys.argv[1]),1024,{"status":"unavailable"})
except SolverEnvironmentError as error:
 print(json.dumps({"status":"unavailable","code":error.code}))
else:
 raise AssertionError("FIFO admitted")
'''
        completed = subprocess.run([sys.executable, "-B", "-c", script, str(fifo)],
            cwd=ROOT, text=True, capture_output=True, timeout=5)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertEqual(json.loads(completed.stdout), {"status": "unavailable", "code": "payload_bounds"})

    def test_helper_bytes_are_in_standalone_checker_and_worker_identities(self):
        from hepta.hia_agent_contract import installation_manifest
        from hepta.hia_optimization import checker_identity
        from hepta.hia_safe_core import _checker_source_identity
        from hepta.hia_scalar_proof_contract import _source_identity
        from hepta.hia_scalar_totality import _primitive_implementation_identity, _call_implementation_identity
        from tools.hia_selfhost_contract import file_digests
        name = "hia_solver_environment.py"
        observed = (_checker_source_identity(), _source_identity("validate_translation"),
                    _primitive_implementation_identity(), _call_implementation_identity())
        self.assertTrue(all(name in identity for identity in observed))
        closure = file_digests()
        self.assertIn("hepta/" + name, closure)
        self.assertIn("tests/test_hia_solver_environment.py", closure)
        original = Path.read_bytes
        with patch.object(environment.importlib, "import_module", return_value=self.distribution.module()):
            before = (checker_identity(), installation_manifest()["worker_sha256"])
            def changed(path):
                raw = original(path)
                return raw + b"\n# helper mutation control\n" if path.name == name else raw
            with patch.object(Path, "read_bytes", changed):
                after = (checker_identity(), installation_manifest()["worker_sha256"])
                # Native loaded-source custody reads actual descriptors. A
                # patched convenience reader must not relabel executed code.
                self.assertEqual(_checker_source_identity()[name], observed[0][name])
                self.assertNotEqual(_source_identity("validate_translation")[name], observed[1][name])
        self.assertTrue(all(left != right for left, right in zip(before, after)))
        package = self.root / "solver_source_fixture"
        package.mkdir()
        (package / "__init__.py").write_text("")
        for filename in (name, "hia_solver_identity.py", "hia_loaded_source.py"):
            shutil.copyfile(ROOT / "hepta" / filename, package / filename)
        script = '''
import hashlib,json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from solver_source_fixture import hia_solver_environment as environment
from solver_source_fixture.hia_loaded_source import loaded_source_identity,VerifiedSourceRejected
name="hia_solver_environment.py"
before=loaded_source_identity(environment.__name__,(name,))[name]
path=Path(environment.__file__)
path.write_bytes(path.read_bytes()+b"\\n# changed helper after actual import\\n")
after=hashlib.sha256(path.read_bytes()).hexdigest()
assert before != after
try:
 loaded_source_identity(environment.__name__,(name,))
except VerifiedSourceRejected as error:
 assert "source changed" in str(error),str(error)
else:
 raise AssertionError("changed helper source received a fresh executed identity")
print(json.dumps({"before":before,"after":after,"rejected":True}))
'''
        completed = subprocess.run([sys.executable, "-I", "-B", "-c", script, str(self.root)],
            cwd=ROOT, text=True, capture_output=True, timeout=5)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        mutation = json.loads(completed.stdout)
        self.assertNotEqual(mutation["before"], mutation["after"])
        self.assertTrue(mutation["rejected"])


@unittest.skipUnless(HAVE_SOLVER and NATIVE, "pinned Z3 and Linux x86-64 GNU ld are required")
class ActualSolverInstallationTests(unittest.TestCase):
    PUBLIC_PROOF_MODULES = (
        "hia_bounded_unroll", "hia_finite_context", "hia_guarded_optimization",
        "hia_optimization", "hia_optimization_contract", "hia_safe_core",
        "hia_scalar_call_validation", "hia_scalar_lowering_check",
        "hia_scalar_proof_contract", "hia_scalar_totality",
        "hia_translation_validation", "hia_x86_search", "hia_solver_environment",
    )

    def test_public_proof_import_precedes_clients_optional_solver_import(self):
        script = '''
import importlib,json,sys
importlib.import_module("hepta."+sys.argv[1])
assert "z3" not in sys.modules,"proof entry point eagerly loaded the optional solver"
import z3
from hepta.hia_solver_environment import inspect_solver_installation,solver_identity
observed=inspect_solver_installation()
assert observed["status"]=="available",observed
binding=observed["solver"]["load_binding"]
assert binding["controlled_import"] and binding["binding_code_matches_source"],binding
assert not binding["preloaded_solver_authorized"],binding
assert solver_identity(z3)==observed["solver"]
print(json.dumps({"entry":sys.argv[1],"status":observed["status"],"controlled_import":True}))
'''
        for name in self.PUBLIC_PROOF_MODULES:
            with self.subTest(entry=name):
                completed = subprocess.run([sys.executable, "-B", "-c", script, name],
                    cwd=ROOT, text=True, capture_output=True, timeout=15)
                self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
                self.assertEqual(json.loads(completed.stdout),
                    {"entry": name, "status": "available", "controlled_import": True})

    def test_public_proof_import_cannot_reauthorize_a_preloaded_solver(self):
        script = '''
import importlib,json,sys,z3
importlib.import_module("hepta."+sys.argv[1])
from hepta.hia_solver_environment import inspect_solver_installation
observed=inspect_solver_installation()
assert observed["status"]=="unavailable" and observed["code"]=="controlled_import_unavailable",observed
assert "before controlled admission" in observed["diagnostic"] and "new process" in observed["diagnostic"],observed
print(json.dumps({"entry":sys.argv[1],"status":observed["status"],"code":observed["code"]}))
'''
        for name in self.PUBLIC_PROOF_MODULES:
            with self.subTest(entry=name):
                completed = subprocess.run([sys.executable, "-B", "-c", script, name],
                    cwd=ROOT, text=True, capture_output=True, timeout=15)
                self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
                self.assertEqual(json.loads(completed.stdout),
                    {"entry": name, "status": "unavailable", "code": "controlled_import_unavailable"})

    def test_installation_discovery_precedes_and_preserves_controlled_import(self):
        script = '''
import json,sys
from hepta.hia_solver_environment import inspect_solver_installation
assert "z3" not in sys.modules
observed=inspect_solver_installation()
assert observed["status"]=="available",observed
binding=observed["solver"]["load_binding"]
assert binding["controlled_import"] and binding["binding_code_matches_source"]
assert not binding["preloaded_solver_authorized"]
from hepta.hia_safe_core import _solver_identity
assert _solver_identity(sys.modules["z3"])==observed["solver"]
print(json.dumps({"status":observed["status"],"controlled_import":True}))
'''
        completed = subprocess.run([sys.executable, "-B", "-c", script], cwd=ROOT,
                                   text=True, capture_output=True, timeout=15)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertEqual(json.loads(completed.stdout), {"status": "available", "controlled_import": True})

    def test_preloaded_binding_is_not_reauthorized_by_complete_wheel_discovery(self):
        script = '''
import json,z3
from hepta.hia_solver_environment import inspect_solver_installation,load_pinned_solver,SolverEnvironmentError
observed=inspect_solver_installation()
assert observed["status"]=="unavailable" and observed["code"]=="controlled_import_unavailable",observed
assert "before controlled admission" in observed["diagnostic"] and "new process" in observed["diagnostic"],observed
try:
 load_pinned_solver()
except SolverEnvironmentError as error:
 assert error.code=="controlled_import_unavailable",str(error)
else:
 raise AssertionError("complete wheel retroactively authorized a preloaded solver")
print(json.dumps({"status":observed["status"],"code":observed["code"]}))
'''
        completed = subprocess.run([sys.executable, "-B", "-c", script], cwd=ROOT,
                                   text=True, capture_output=True, timeout=15)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertEqual(json.loads(completed.stdout),
                         {"status": "unavailable", "code": "controlled_import_unavailable"})

    def test_guarded_proof_rejects_incomplete_bundle_before_loading_binding(self):
        distribution = metadata.distribution("z3-solver")
        with tempfile.TemporaryDirectory(prefix="hia-guarded-solver-broken-") as temporary:
            folder = Path(temporary)
            shutil.copytree(Path(distribution.locate_file("z3")), folder / "z3",
                            ignore=shutil.ignore_patterns("lib", "__pycache__"))
            # A sealed installation may be read-only; only this private copy
            # needs owner write permission to construct the missing-lib fixture.
            (folder / "z3").chmod((folder / "z3").stat().st_mode | 0o200)
            (folder / "z3" / "lib").mkdir()
            metadata_dir = folder / "z3_solver-4.15.4.0.dist-info"
            metadata_dir.mkdir()
            for name in ("METADATA", "WHEEL", "RECORD"):
                (metadata_dir / name).write_text(distribution.read_text(name))
            script = '''
import json,sys
sys.path.insert(0,sys.argv[1])
from hepta.hia_guarded_optimization import propose_guarded_reduction,verify_guarded_optimization
from tests.hia_artifact_session_fixture import checksum_program
base=checksum_program("byte_sum")
result=verify_guarded_optimization(base,propose_guarded_reduction(base,maximum=128))
assert result["status"]=="unknown",result
assert "E_HIA_SOLVER_ENVIRONMENT: payload_unavailable" in result["reason"],result
assert result["obligations"]==[] and all(value is False for value in result["claims"].values()),result
assert "z3" not in sys.modules,"incomplete binding was imported"
print(json.dumps({"status":result["status"],"reason":result["reason"],"binding_imported":False}))
'''
            completed = subprocess.run([sys.executable, "-B", "-c", script, str(folder)],
                cwd=ROOT, text=True, capture_output=True, timeout=15)
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
            self.assertEqual(json.loads(completed.stdout)["status"], "unknown")

    def test_real_bundle_and_independent_native_proof(self):
        from hepta.hia_program import verify_program
        from hepta.hia_program_native import compile_program_machine, emit_program_machine
        from hepta.hia_safe_core import validate_safe_core_artifact
        from tests.test_hia_program import arithmetic
        module = environment.load_pinned_solver()
        identity = environment.solver_identity(module)
        self.assertEqual(identity["version"], "4.15.4")
        core = verify_program(arithmetic("int.add.wrap", "u8"))
        image = emit_program_machine(core)
        with tempfile.TemporaryDirectory(prefix="hia-solver-proof-") as temporary:
            shared = Path(temporary) / "program.so"
            compile_program_machine(image, program=core, output=shared, linker="ld")
            result = validate_safe_core_artifact(core, image.object_bytes, shared.read_bytes())
        self.assertEqual(result["status"], "smt_validated")
        self.assertEqual(result["solver"], identity)
        self.assertEqual([item["result"] for item in result["obligations"]], ["sat"] + ["unsat"] * 4)

    def test_real_missing_native_payload_yields_scoped_unknown_in_agent_service(self):
        # A fresh child sees an incomplete copy, never the parent loaded solver.
        from importlib import metadata
        distribution = metadata.distribution("z3-solver")
        with tempfile.TemporaryDirectory(prefix="hia-solver-broken-copy-") as temporary:
            folder = Path(temporary)
            package = Path(distribution.locate_file("z3"))
            shutil.copytree(package, folder / "z3", ignore=shutil.ignore_patterns("lib", "__pycache__"))
            (folder / "z3").chmod((folder / "z3").stat().st_mode | 0o200)
            (folder / "z3" / "lib").mkdir()
            metadata_dir = folder / "z3_solver-4.15.4.0.dist-info"
            metadata_dir.mkdir()
            for name in ("METADATA", "WHEEL", "RECORD"):
                (metadata_dir / name).write_text(distribution.read_text(name))
            script = '''
import json,sys,tempfile
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_solver_environment import inspect_solver_installation
from tools.hia_agent_native_qualification import Session,ToolClient,add_program
observed=inspect_solver_installation()
assert observed["status"]=="unavailable" and observed["code"]=="payload_unavailable",observed
with tempfile.TemporaryDirectory() as state:
 service=HIAAgentService(Path(state))
 try:
  session=Session(ToolClient(service.call),prefix="solver-missing")
  session.freeze({"schema":"hepta.hia.agent.workload.v1","cases":[{"function":"transform","arguments":[0]}],"warmup_iterations":0,"repetitions":1})
  candidate=session.import_program(add_program())
  admitted=session.verify(candidate)
  emitted=session.emit(candidate,receipts=[admitted["verification_receipt"]])
  proof=session.verify(candidate,subject={"kind":"native_artifact","backend_profile":session.backend,"native_artifact":emitted["native_artifact"],"build_receipt":emitted["build_receipt"]},claims=["lowering_refinement"])
  check=proof["checks"][0]
  assert check["status"]=="unknown",check
  assert check["checker"]["solver"] is None,check
  assert not check["global_safety_proved"] and not check["execution_authority_granted"],check
  for key in ("subject","property","profile","assumptions","checker","unproved_obligations"): assert key in check
  print(json.dumps({"installation":observed["code"],"claim":check["claim"],"status":check["status"],"scope_complete":True}))
 finally:
  service.close()
'''
            completed = subprocess.run([sys.executable, "-B", "-c", script, str(folder)],
                cwd=ROOT, text=True, capture_output=True, timeout=90)
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
            result = json.loads(completed.stdout)
            self.assertEqual(result["status"], "unknown")
            self.assertTrue(result["scope_complete"])


if __name__ == "__main__":
    unittest.main()
