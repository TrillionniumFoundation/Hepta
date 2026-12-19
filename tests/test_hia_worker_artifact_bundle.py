"""Worker artifact custody controls and separately gated actual HIA execution.

Source controls use declared non-executable fixtures and stub only the existing
complete source validator and legacy mapper. They never claim HIA execution.
Native controls require a completed matching-source cold report.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import artifact_publication_native as native
from hepta import hia_native_helpers as authority
from hepta import hia_worker_artifact_bundle as capsule
from hepta.artifact_publication import PublicationRejected
from hepta.hia_agent_identity_native import SOURCE, SCHEMA as IDENTITY_SCHEMA
from tools.build_hia_worker_artifact_bundle import bind_artifact_bundle

ROOT = Path(__file__).resolve().parents[1]
COLD = "HEPTA_HIA_WORKER_ARTIFACT_COLD_REPORT"
EVIDENCE = "HEPTA_HIA_WORKER_ARTIFACT_EVIDENCE"
IDENTITY_SELECTOR = "HEPTA_HIA_AGENT_IDENTITY_MANIFEST"


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False).encode()


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


class WorkerArtifactSourceTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        directory = self.stack.enter_context(tempfile.TemporaryDirectory(prefix="hia-v4-source-"))
        self.root = Path(directory)
        clean = {key: value for key, value in os.environ.items()
                 if not (key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST"))}
        self.stack.enter_context(patch.dict(os.environ, clean, clear=True))
        self.runtime = self.root / "runtime.py"
        self.runtime.write_bytes(b"# source-only runtime identity fixture\n")
        self.runtime_paths = {"hepta/runtime.py": self.runtime}
        self.stack.enter_context(patch.object(capsule, "production_paths", lambda: dict(self.runtime_paths)))
        self.code = b"non-executable custody fixture; never called"
        self.executable = self.root / "hia-artifact"
        self.executable.write_bytes(self.code)
        self.helper_image = self.root / "identity.bin"
        self.helper_image.write_bytes(b"non-executable helper fixture")
        self.helper = self.root / "identity.json"
        self.helper.write_bytes(encoded({"schema": IDENTITY_SCHEMA,
            "source_sha256": digest(SOURCE), "image_path": self.helper_image.name,
            "image_sha256": digest(self.helper_image), "compiler_sha256": "a" * 64}))
        self.base = self.root / "base.json"
        self.base.write_bytes(encoded({"schema": authority.SCHEMA, "target": authority.TARGET,
            "abi": authority.ABI, "helpers": [{"selector": IDENTITY_SELECTOR,
            "manifest_path": self.helper.name, "manifest_sha256": digest(self.helper)}]}))
        from hepta.hia_json_preflight_native import _source_resource_path
        self.manifest = self.root / "build.json"
        self.build = {"schema": "hepta.hia.artifact-publication-build.v1",
            "status": "NATIVE_ARTIFACT_PUBLICATION_BUILT",
            "operations": list(native.NATIVE_PUBLICATION_OPERATIONS),
            "executable_path": self.executable.name, "executable_sha256": digest(self.executable),
            "source_sha256": {name: digest(_source_resource_path(name))
                              for name in native.NATIVE_PUBLICATION_SOURCES}}
        self.manifest.write_bytes(encoded(self.build))
        self.validator = self.stack.enter_context(patch.object(native, "_validated_code", return_value=self.code))
        # This explicitly unmapped stub stands in for the existing legacy
        # loader only after the real capsule's complete pure pre-admission.
        self.mapper = self.stack.enter_context(patch.object(authority, "NativeHelpersBinding",
            side_effect=lambda *_: SimpleNamespace(
                selections={IDENTITY_SELECTOR: str(self.helper)}, images={},
                check_files=lambda: None)))

    def record(self):
        return {"schema": capsule.SCHEMA, "target": authority.TARGET, "abi": authority.ABI,
            "base_bundle": str(self.base), "base_bundle_sha256": digest(self.base),
            "artifact_manifest": str(self.manifest), "artifact_manifest_sha256": digest(self.manifest),
            "artifact_executable_sha256": digest(self.executable),
            "artifact_operations": list(capsule.OPERATIONS),
            "runtime_sha256": {name: digest(path) for name, path in self.runtime_paths.items()}}

    def write_capsule(self, record=None):
        path = self.root / "v4.json"
        path.write_bytes(encoded(self.record() if record is None else record))
        return path, digest(path)

    def scope(self):
        path, pin = self.write_capsule()
        return authority.native_helpers_scope(str(path), pin)

    def test_builder_captures_actual_bytes_without_mapping_or_executing(self):
        target = self.root / "created.json"
        with patch.object(native.subprocess, "run", side_effect=AssertionError("process launched")):
            path, pin = bind_artifact_bundle(target, self.base, self.manifest)
        self.assertEqual(path, target)
        self.assertEqual(pin, digest(target))
        self.assertEqual(json.loads(target.read_bytes()), self.record())
        self.assertEqual(target.stat().st_mode & 0o777, 0o600)
        self.mapper.assert_not_called()
        with self.assertRaises(FileExistsError):
            bind_artifact_bundle(target, self.base, self.manifest)

    def test_bad_capsules_refuse_before_legacy_mapping(self):
        record = self.record(); record["schema"] = "unknown"
        path, pin = self.write_capsule(record)
        with self.assertRaises(ValueError):
            capsule.NativeWorkerArtifactBinding(authority._read(path, authority.MAX_BUNDLE_BYTES), pin)
        for field, value in (("target", "other"), ("abi", "other"),
                             ("artifact_operations", ["publish"]), ("artifact_operations", []),
                             ("artifact_manifest_sha256", "0" * 64),
                             ("artifact_executable_sha256", "0" * 64),
                             ("runtime_sha256", {}), ("base_bundle_sha256", "0" * 64)):
            record = self.record(); record[field] = value
            path, pin = self.write_capsule(record)
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                with authority.native_helpers_scope(str(path), pin):
                    self.fail("invalid capsule entered")
        self.mapper.assert_not_called()

    def test_direct_cli_reaches_real_admission_from_outside_checkout(self):
        # This deliberately invalid non-native fixture must reach the real
        # complete-source validator, without inheriting this test's stubs.
        output = self.root / "cli-absent.json"
        result = subprocess.run([sys.executable, "-B", "-E", "-s",
            str(ROOT / "tools/build_hia_worker_artifact_bundle.py"),
            "--output", str(output), "--base-bundle", str(self.base),
            "--artifact-manifest", str(self.manifest)], cwd=self.root,
            capture_output=True, timeout=30)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"E_PUBLISH_NATIVE_CUSTODY", result.stderr)
        self.assertNotIn(b"ModuleNotFoundError", result.stderr)
        self.assertFalse(output.exists())

    def test_v2_companion_inputs_are_pinned_before_its_original_loader(self):
        from hepta import hia_worker_bundle as v2
        from hepta import hia_worker_request_native as request
        from hepta import hia_worker_report_native as report
        from hepta import hia_json_wire_native as wire
        children = {}
        for name, module, schema in (("request", request, request.SCHEMA),
                ("policy", report, report.POLICY_SCHEMA), ("wire", wire, wire.SCHEMA)):
            manifest = self.root / (name + ".json")
            manifest.write_bytes(encoded({"schema": schema, "source_sha256": digest(module.SOURCE),
                "image_path": self.helper_image.name, "image_sha256": digest(self.helper_image),
                "compiler_sha256": "a" * 64}))
            children[name] = manifest
        helpers = self.root / "request-helpers.json"
        helpers.write_bytes(encoded({"schema": authority.SCHEMA, "target": authority.TARGET,
            "abi": authority.ABI, "helpers": [{"selector": v2.REQUEST_SELECTOR,
            "manifest_path": children["request"].name,
            "manifest_sha256": digest(children["request"])}]}))
        companion = self.root / "report.json"
        companion.write_bytes(encoded({"schema": report.SCHEMA,
            "policy_manifest": children["policy"].name,
            "policy_manifest_sha256": digest(children["policy"]),
            "wire_manifest": children["wire"].name,
            "wire_manifest_sha256": digest(children["wire"])}))
        self.base.write_bytes(encoded({"schema": v2.SCHEMA, "target": authority.TARGET,
            "abi": authority.ABI, "helpers_bundle": helpers.name,
            "helpers_bundle_sha256": digest(helpers), "report_bundle": companion.name,
            "report_bundle_sha256": digest(companion)}))
        selections = {v2.REQUEST_SELECTOR: str(children["request"]),
            v2.REPORT_SELECTOR: str(companion), v2.WIRE_SELECTOR: str(children["wire"])}
        sentinel = object()
        legacy = SimpleNamespace(selections=selections, images={"retained": sentinel},
                                 bundles={"report": sentinel}, check_files=lambda: None)
        with patch.object(v2, "NativeWorkerBundleBinding", return_value=legacy) as loader:
            with self.scope() as binding:
                self.assertEqual(binding.selections, {**selections, capsule.SELECTOR: str(self.manifest)})
                self.assertIs(binding.images["retained"], sentinel)
                self.assertIs(binding.bundles["report"], sentinel)
                loader.assert_called_once()
            children["wire"].write_bytes(b"changed report companion")
            loader.reset_mock()
            with self.assertRaises(ValueError):
                with self.scope(): self.fail("changed companion admitted")
            loader.assert_not_called()

    def test_duplicate_fields_and_unknown_v3_composition_refuse(self):
        path, _ = self.write_capsule()
        raw = path.read_bytes()
        path.write_bytes(b'{"schema":"ignored",' + raw[1:])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            with authority.native_helpers_scope(str(path), digest(path)):
                self.fail("duplicate field entered")
        self.base.write_bytes(encoded({"schema": "hepta.hia.native-helpers.v3"}))
        path, pin = self.write_capsule()
        with self.assertRaisesRegex(ValueError, "v1 base"):
            with authority.native_helpers_scope(str(path), pin):
                self.fail("unqualified scheduler composition entered")
        self.mapper.assert_not_called()

    def test_original_full_source_validator_is_mandatory_before_mapping(self):
        path, pin = self.write_capsule()
        self.validator.side_effect = PublicationRejected("current complete source differs")
        with self.assertRaisesRegex(PublicationRejected, "complete source"):
            with authority.native_helpers_scope(str(path), pin):
                self.fail("source rejection was bypassed")
        self.mapper.assert_not_called()

    def test_source_and_executable_pins_refuse_before_output_creation(self):
        self.executable.write_bytes(self.code + b"changed")
        output = self.root / "absent.json"
        with self.assertRaises(ValueError):
            bind_artifact_bundle(output, self.base, self.manifest)
        self.assertFalse(output.exists())
        self.mapper.assert_not_called()

    def test_symlink_fifo_hardlink_and_writable_executable_refuse(self):
        original = self.root / "original"
        original.write_bytes(self.code)
        for kind in ("symlink", "fifo", "hardlink", "writable"):
            self.executable.unlink()
            if kind == "symlink": self.executable.symlink_to(original)
            elif kind == "fifo": os.mkfifo(self.executable)
            elif kind == "hardlink": os.link(original, self.executable)
            else:
                self.executable.write_bytes(self.code)
                self.executable.chmod(0o666)
            record = self.record_without_executable_read()
            path, pin = self.write_capsule(record)
            with self.subTest(kind=kind), self.assertRaises((ValueError, OSError)):
                with authority.native_helpers_scope(str(path), pin):
                    self.fail("unsafe executable admitted")
        self.mapper.assert_not_called()

    def record_without_executable_read(self):
        return {"schema": capsule.SCHEMA, "target": authority.TARGET, "abi": authority.ABI,
            "base_bundle": str(self.base), "base_bundle_sha256": digest(self.base),
            "artifact_manifest": str(self.manifest), "artifact_manifest_sha256": digest(self.manifest),
            "artifact_executable_sha256": sha256(self.code).hexdigest(),
            "artifact_operations": list(capsule.OPERATIONS),
            "runtime_sha256": {name: digest(path) for name, path in self.runtime_paths.items()}}

    def test_scoped_selection_is_reported_and_environment_restored(self):
        path, pin = self.write_capsule()
        with authority.native_helpers_scope(str(path), pin) as binding:
            self.assertIs(authority.artifact_store_binding(str(self.manifest), "store-get"), binding)
            self.assertEqual(authority.native_helpers_identity(), {"native_helpers_sha256": pin})
            self.assertEqual(os.environ[capsule.SELECTOR], str(self.manifest))
            self.assertEqual(os.environ[IDENTITY_SELECTOR], str(self.helper))
        self.assertNotIn(capsule.SELECTOR, os.environ)
        self.assertNotIn(IDENTITY_SELECTOR, os.environ)
        self.assertEqual(authority.native_helpers_identity(), {})

    def test_ambient_selection_and_empty_scope_cannot_launch_artifact_code(self):
        path, pin = self.write_capsule()
        with patch.dict(os.environ, {capsule.SELECTOR: str(self.manifest)}), \
                self.assertRaisesRegex(ValueError, "explicit pinned bundle"):
            with authority.native_helpers_scope(str(path), pin):
                self.fail("ambient selector entered")
        with authority.native_helpers_scope(), \
                patch.object(native.subprocess, "run", side_effect=AssertionError("launched")), \
                self.assertRaises(PublicationRejected):
            native.invoke_artifact_store(str(self.manifest), "store-put", self.root, data=b"data")

    def test_wrong_manifest_generic_publisher_and_foreign_thread_are_refused(self):
        with self.scope(), patch.object(native.subprocess, "run", side_effect=AssertionError("launched")):
            for manifest, operation in (("/unopened/manifest", "store-get"),
                                        (str(self.manifest), "publish")):
                with self.subTest(operation=operation), self.assertRaises(PublicationRejected):
                    native._execute_native(manifest, operation, self.root, "-", b"data")
            with ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(native.admit_artifact_store, str(self.manifest))
                with self.assertRaises(PublicationRejected): future.result()

    def test_public_call_revalidates_but_hash_and_put_share_immutable_admission(self):
        with self.scope() as binding:
            self.validator.reset_mock()
            admission = native.admit_artifact_store(str(self.manifest))
            self.assertIs(admission[2], binding)
            self.assertEqual(admission[1], self.code)
            self.assertEqual(self.validator.call_count, 1)
            self.observed = []
            def capture(argv, **kwargs):
                fd = kwargs["pass_fds"][0]
                self.assertEqual(os.pread(fd, len(self.code) + 1, 0), self.code)
                native._require_sealed_executable(fd)
                self.observed.append(argv[1])
                return subprocess.CompletedProcess(argv, 0, b"observed", b"")
            with patch.object(native.subprocess, "run", side_effect=capture):
                for operation in ("store-hash", "store-put"):
                    self.assertEqual(native._execute_native(str(self.manifest), operation,
                        self.root, "-", b"data", admission), b"observed")
            self.assertEqual(self.observed, ["store-hash", "store-put"])
            self.assertEqual(self.validator.call_count, 1)
            native.admit_artifact_store(str(self.manifest))
            self.assertEqual(self.validator.call_count, 2)

    def test_old_or_forged_admission_cannot_cross_worker_scope(self):
        with self.scope(): admission = native.admit_artifact_store(str(self.manifest))
        with patch.object(native.subprocess, "run", side_effect=AssertionError("launched")):
            with self.assertRaises(PublicationRejected):
                native._execute_native(str(self.manifest), "store-put", self.root, "-", b"data", admission)
            with self.scope():
                with self.assertRaises(PublicationRejected):
                    native._execute_native(str(self.manifest), "store-put", self.root, "-", b"data", admission)

    def test_native_return_with_changed_executable_cannot_publish_success(self):
        with self.scope():
            admission = native.admit_artifact_store(str(self.manifest))
            def changed(argv, **kwargs):
                self.executable.write_bytes(self.code + b"changed after execution")
                return subprocess.CompletedProcess(argv, 0, b"not a validated success", b"")
            with patch.object(native.subprocess, "run", side_effect=changed) as run, \
                    self.assertRaisesRegex(PublicationRejected, "after execution"):
                native._execute_native(str(self.manifest), "store-put", self.root, "-", b"data", admission)
            self.assertEqual(run.call_count, 1)


class WorkerArtifactNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cold = os.environ.get(COLD)
        if not cold:
            raise unittest.SkipTest("requires an explicit completed matching-source worker artifact cold report")
        cls.temporary = None
        if os.environ.get(EVIDENCE):
            cls.folder = Path(os.environ[EVIDENCE]).absolute()
            cls.folder.mkdir(mode=0o700)
        else:
            cls.temporary = tempfile.TemporaryDirectory(prefix="hia-v4-native-")
            cls.folder = Path(cls.temporary.name)
            cls.addClassCleanup(cls.temporary.cleanup)
        report = json.loads(Path(cold).read_bytes())
        nested = json.loads(Path(report["nested_report"]).read_bytes())
        compiler = Path(nested["generations"][-1]["produced_image"])
        from tools.build_hia_artifact_publication import build as build_artifact
        from tools.build_hia_agent_identity import build as build_identity
        app = build_artifact(cls.folder / "artifact", compiler, Path(cold))
        cls.app = app
        cls.manifest = app.parent / "build.json"
        helper = build_identity(cls.folder / "identity", compiler, Path(cold))
        base = cls.folder / "v1.json"
        base.write_bytes(encoded({"schema": authority.SCHEMA, "target": authority.TARGET,
            "abi": authority.ABI, "helpers": [{"selector": IDENTITY_SELECTOR,
            "manifest_path": str(helper), "manifest_sha256": digest(helper)}]}))
        base.chmod(0o600)
        cls.bundle, cls.pin = bind_artifact_bundle(cls.folder / "v4.json", base, cls.manifest)
        cls.serial = 0

    def setUp(self):
        type(self).serial += 1
        self.root = self.folder / ("case-" + str(self.serial))
        self.root.mkdir(mode=0o700)
        self.clean_env = {key: value for key, value in os.environ.items()
                          if not (key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST"))}
        self.sequence = 0

    def worker(self, request=None, *, extra_script="", extra_env=None, installed=None, trace=False):
        self.sequence += 1
        capture = self.root / ("worker-" + str(self.sequence))
        prelude = '''import importlib.abc,os,pathlib,sys
installed=pathlib.Path(os.environ['HIA_V4_INSTALLED'])
sys.path.insert(0,str(installed))
class NoAuthoring(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname in ('tools','tests') or fullname.startswith(('tools.','tests.')):
            raise AssertionError('installed worker imported checkout code: '+fullname)
sys.meta_path.insert(0,NoAuthoring())
import hepta
assert pathlib.Path(hepta.__file__).resolve().parent==installed/'hepta'
''' if installed is not None else ""
        script = prelude + '''import json,os,pathlib,sys
from hepta import artifact_publication_native as native
from hepta import hia_agent_store as store
from hepta.hia_agent_worker import main
original=native._execute_native
def observed(*args,**kwargs):
    result=original(*args,**kwargs)
    with open(os.environ['HIA_V4_CALLS'],'a') as stream:
        stream.write(json.dumps({'operation':args[1],'returned_bytes':len(result)})+'\\n')
    return result
native._execute_native=observed
original_read=store.stable_read
def no_host_payload(path,*args,**kwargs):
    if pathlib.Path(path).parent.name=='artifacts':
        raise AssertionError('host artifact payload read')
    return original_read(path,*args,**kwargs)
store.stable_read=no_host_payload
original_hash=store.sha256
def no_host_payload_hash(data):
    if data==b'actual v4 native artifact bytes':
        raise AssertionError('host artifact payload hash')
    return original_hash(data)
store.sha256=no_host_payload_hash
'''+extra_script+'''\nstatus=main(sys.argv[1:])
if 'HIA_V4_INSTALLED' in os.environ:
    for name,module in tuple(sys.modules.items()):
        if name=='hepta' or name.startswith('hepta.'):
            assert installed in pathlib.Path(module.__file__).resolve().parents,(name,module.__file__)
    assert not any(name in ('tools','tests') or name.startswith(('tools.','tests.')) for name in sys.modules)
raise SystemExit(status)
'''
        flags = ["--native-helpers-manifest", str(self.bundle), "--expected-native-helpers-sha256", self.pin]
        flags = (["--installation-manifest"] if request is None else [
            "--state-root", str(self.root / "state"), "--request-json-stdin"]) + flags
        # Observe the same successful publication syscalls without stopping on
        # every source-custody read. The separate kernel fault-injection controls
        # retain their original tracer and rejection-event observations.
        prefix = ["/usr/bin/strace", "--seccomp-bpf", "-ff", "-s", "256", "-o", str(capture) + ".trace",
            "-e", "trace=process,memfd_create,fcntl,fsync,linkat,unlinkat,write"] if trace else []
        python_flags = ["-I", "-S", "-B"] if installed is not None else ["-B", "-E", "-s"]
        env = {**self.clean_env, "HIA_V4_CALLS": str(capture) + ".calls.jsonl", **(extra_env or {})}
        if installed is not None: env["HIA_V4_INSTALLED"] = str(installed)
        result = subprocess.run([*prefix, sys.executable, *python_flags, "-c", script, *flags],
            input=b"" if request is None else encoded(request), capture_output=True,
            cwd=self.root if installed is not None else ROOT, env=env, timeout=60)
        capture.with_suffix(".stdout").write_bytes(result.stdout)
        capture.with_suffix(".stderr").write_bytes(result.stderr)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        calls = Path(str(capture) + ".calls.jsonl")
        rows = [json.loads(line) for line in calls.read_text().splitlines()] if calls.exists() else []
        if trace:
            traces = [path.read_text() for path in self.root.glob(capture.name + ".trace.*")]
            text = "\n".join(traces)
            self.assertIn('memfd_create("hia-artifact-publication"', text)
            self.assertIn("F_ADD_SEALS", text)
            self.assertIn("F_SEAL_WRITE", text)
            self.assertIn("F_GET_SEALS", text)
            children = [item for item in traces if 'execve("/proc/self/fd/' in item and '"store-put"' in item]
            self.assertTrue(children, "ordinary worker did not execute a sealed artifact store")
            for child in children:
                self.assertIn("fsync(", child)
                self.assertIn("linkat(", child)
                self.assertIn("exited with 0", child)
        return json.loads(result.stdout), rows

    def envelope(self, pins, tool, arguments):
        value = {"schema": "hia-agent-worker-request-v1", "tool": tool, "arguments": arguments,
                 "profile_sha256": "a" * 64, "catalog_sha256": pins["catalog_sha256"]}
        value["request_sha256"] = sha256(encoded(value)).hexdigest()
        return value

    def test_actual_worker_put_read_restart_replay_and_conflict(self):
        self.worker_flow()

    def worker_flow(self, installed=None):
        pins, unused = self.worker(installed=installed)
        self.assertEqual(unused, [])
        self.assertEqual(pins["native_helpers_sha256"], self.pin)
        description, _ = self.worker(self.envelope(pins, "hia_describe", {"section": "manifest"}), installed=installed)
        self.assertEqual(description["response"]["status"], "completed")
        profile = description["response"]["result"]["artifact_profiles"][0]
        arguments = {"catalog_sha256": pins["catalog_sha256"], "artifact_profile": profile,
            "request_key": "v4:artifact", "source": {"kind": "utf8", "text": "actual v4 native artifact bytes"}}
        request = self.envelope(pins, "hia_artifact", arguments)
        first, first_calls = self.worker(request, installed=installed, trace=True)
        self.assertEqual(first["response"]["status"], "completed")
        self.assertIn("store-put", [row["operation"] for row in first_calls])
        read_args = {"catalog_sha256": pins["catalog_sha256"],
            "artifact": first["response"]["result"]["artifact"], "max_bytes": 65536}
        read, read_calls = self.worker(self.envelope(pins, "hia_read", read_args), installed=installed)
        self.assertEqual(read["response"]["status"], "completed")
        self.assertEqual(read["response"]["result"]["content"], arguments["source"]["text"])
        self.assertIn("store-get", [row["operation"] for row in read_calls])
        replay, replay_calls = self.worker(request, installed=installed)
        self.assertEqual(replay["response"], first["response"])
        self.assertNotIn("store-put", [row["operation"] for row in replay_calls])
        changed = deepcopy(arguments); changed["source"]["text"] = "changed same key"
        conflict, calls = self.worker(self.envelope(pins, "hia_artifact", changed), installed=installed)
        self.assertEqual(conflict["response"]["error"]["code"], "E_HIA_REQUEST_CONFLICT")
        self.assertNotIn("store-put", [row["operation"] for row in calls])
        self.assertTrue(any(row["operation"] == "store-get" for row in replay_calls))
        for item in (first, read, replay, conflict):
            self.assertEqual(item["native_helpers_sha256"], self.pin)
            self.assertIs(item["complete"], True)

    def test_installed_wheel_worker_has_no_checkout_or_authoring_fallback(self):
        from tests.test_hia_agent_installed_resources import RESOURCES, SDIST_SUPPORT_FILES
        source = self.root / "wheel-source"
        source.mkdir()
        shutil.copytree(ROOT / "hepta", source / "hepta", ignore=shutil.ignore_patterns("__pycache__"))
        for name in (*RESOURCES, *SDIST_SUPPORT_FILES, "setup.py", "pyproject.toml", "MANIFEST.in"):
            target = source / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        wheels = self.root / "wheels"
        installed = self.root / "installed"
        result = subprocess.run([sys.executable, "-B", "-m", "pip", "wheel", "--no-deps",
            "--no-build-isolation", "--wheel-dir", str(wheels), str(source)], cwd=self.root,
            capture_output=True, env=self.clean_env, timeout=180)
        (self.root / "wheel-build.stdout").write_bytes(result.stdout)
        (self.root / "wheel-build.stderr").write_bytes(result.stderr)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        wheel, = wheels.glob("*.whl")
        result = subprocess.run([sys.executable, "-B", "-m", "pip", "install", "--no-deps", "--no-index",
            "--no-compile", "--target", str(installed), str(wheel)], cwd=self.root,
            capture_output=True, env=self.clean_env, timeout=180)
        (self.root / "wheel-install.stdout").write_bytes(result.stdout)
        (self.root / "wheel-install.stderr").write_bytes(result.stderr)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual((installed / "hepta/hia_worker_artifact_bundle.py").read_bytes(),
                         (ROOT / "hepta/hia_worker_artifact_bundle.py").read_bytes())
        self.worker_flow(installed)

    def test_same_native_store_keeps_existing_kernel_durability_boundaries(self):
        # Reuse the original real-syscall tests against this exact cold-built
        # executable. No duplicate policy model or second compiler build.
        from tests.test_hia_agent_artifact_store_native import AgentArtifactStoreKernelTests
        class SelectedStoreKernelTests(AgentArtifactStoreKernelTests):
            serial = 0
        SelectedStoreKernelTests.app = self.app
        SelectedStoreKernelTests.folder = self.root
        for method in (
                "test_actual_empty_binary_and_multichunk_put_get_dedup_private_file",
                "test_real_file_and_directory_fsync_and_post_fsync_receipt_boundary",
                "test_actual_file_fsync_failure_no_content_or_success_receipt",
                "test_actual_directory_fsync_failure_leaves_no_success_and_preserves_possible_content"):
            with self.subTest(method=method):
                case = SelectedStoreKernelTests(method)
                case.setUp()
                try: getattr(case, method)()
                finally: case.tearDown(); case.doCleanups()


if __name__ == "__main__":
    unittest.main()
