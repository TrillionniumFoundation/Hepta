"""Cross-repository preflight tests against the exact runtime contract helpers.

The runtime checkout is a required explicit input. Worker subprocesses and MCP
servers below are small committed protocol fixtures, not production deployments
or evidence that the HIA native backend is self-hosted. No network or SSH is used.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import io
import json
import marshal
from pathlib import Path
import os
import py_compile
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import hia_candidate_preflight as preflight

RUNTIME_REVISION = "9f60a30530f47925f4f6ae495660a1d68bb6947d"
RUNTIME_CHECKOUT = None

WORKER = '''from hashlib import sha256
import argparse
import json
from pathlib import Path
from . import hia_agent_contract as contract
parser = argparse.ArgumentParser()
parser.add_argument('--installation-manifest', action='store_true', required=True)
for flag in ('native-helpers-manifest', 'expected-native-helpers-sha256',
             'selfhost-compiler-manifest', 'selfhost-compiler-sha256',
             'selfhost-delivery-profile', 'selfhost-execution-profile',
             'complete-pipeline-source-profile', 'complete-pipeline-source-root',
             'complete-pipeline-source-manifest', 'complete-pipeline-source-manifest-sha256',
             'complete-pipeline-source-cold-report', 'complete-pipeline-source-cold-report-sha256'):
    parser.add_argument('--' + flag)
args = parser.parse_args()
selection = {key: value for key, value in vars(args).items()
             if key != 'installation_manifest' and value is not None}
root = Path(__file__).resolve().parents[1]
entries = {str(p.relative_to(root)): sha256(p.read_bytes()).hexdigest()
           for p in sorted((root / "hepta").rglob("*.py"))}
for name in contract.DISCOVERY_FILES:
    p = root / "docs" / name
    entries[str(p.relative_to(root))] = sha256(p.read_bytes()).hexdigest()
for group in ('NATIVE_SOURCE_FILES', 'SOURCE_BUILD_FILES', 'COMPILER_BUILD_FILES',
        'SCALAR_LEAF_BUILD_FILES', 'PUBLICATION_BUILD_FILES', 'BACKEND_BUILD_FILES',
        'EMITTER_BUILD_FILES', 'BYTE_WRAPPER_BUILD_FILES', 'MACHINE_OBJECT_BUILD_FILES',
        'EXECUTION_OBSERVATION_BUILD_FILES', 'CONTINUATION_BUILD_FILES', 'OBJECT_VALIDATION_FILES'):
    for name in getattr(contract, group, ()):
        entries[name] = sha256((root / name).read_bytes()).hexdigest()
wire = json.dumps(entries, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
backend = (root / "hepta/hia_program_native.py").read_bytes()
if selection:
    backend += json.dumps(selection, sort_keys=True, separators=(",", ":")).encode()
pins = {"worker_sha256": sha256(wire).hexdigest(), "backend_sha256": sha256(backend).hexdigest(),
        "catalog_sha256": entries["docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"]}
if args.native_helpers_manifest is not None:
    pins['native_helpers_sha256'] = args.expected_native_helpers_sha256
# This protocol fixture never loads a producer or helper executable.
print(json.dumps(pins))
'''


class CandidateIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if RUNTIME_CHECKOUT is None:
            raise RuntimeError("--runtime-checkout at the pinned revision is required")
        preflight.configure_runtime(RUNTIME_CHECKOUT, RUNTIME_REVISION)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="hia-preflight-integration-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.root.chmod(0o700)
        self.source = self.root / "source"
        self.source.mkdir(mode=0o700)
        docs = (*sorted(preflight.REQUIRED_WORKER_DOCS), "HIA_EXTRA_DISCOVERY.md")
        catalog = (RUNTIME_CHECKOUT / "src/mcp/hia_tool_catalog.json").read_bytes()
        files = {
            ".gitignore": b"__pycache__/\nignored_*.py\n",
            "hepta/__init__.py": b"",
            "hepta/hia_agent_worker.py": WORKER.encode(),
            "hepta/hia_agent_store.py": b"FIXED_STORE = True\n",
            "hepta/hia_program_native.py": b"NATIVE_FIXTURE = True\n",
            "hepta/hia_agent_contract.py": ("DISCOVERY_FILES = " + repr(docs) + "\n").encode(),
            "tools/hia_agent_native_transport.py": (ROOT / preflight.TRANSPORT).read_bytes(),
            preflight.PIPELINE_LAUNCHER: (
                "from pathlib import Path\nimport runpy, sys\n"
                "sys.path.insert(0, str(Path(__file__).resolve().parents[1]))\n"
                "runpy.run_module('hepta.hia_agent_worker', run_name='__main__')\n").encode(),
            **{"docs/" + name: (catalog if name.endswith(".json") else b"Fixture guidance\n") for name in docs},
        }
        for path, raw in files.items():
            self.write(self.source / path, raw)
        self.git("init", "--quiet")
        self.git("add", ".")
        self.git("-c", "user.name=Protocol fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "--quiet", "-m", "committed source fixture")
        self.revision = self.git("rev-parse", "HEAD").strip()
        self.secret = "CONFIGURATION_SECRET_MUST_NOT_APPEAR_IN_REPORT"
        self.configuration = {
            "state_dir": str(self.root / "controller"),
            "hosts": {"fixture": {
                "ssh_target": "explicit-fixture-host", "platform": "linux", "allow_execute": True,
                "allow_write": True, "allowed_read_path_prefixes": ["/"],
                "allowed_write_path_prefixes": [str(self.root / "state")],
            }},
            "hia_worker": {
                "host": "fixture", "python_executable": sys.executable,
                "working_directory": str(self.source), "state_root": str(self.root / "state"),
                "artifact_roots": [str(self.root / "inputs")],
                "worker_sha256": "placeholder", "backend_sha256": "placeholder", "catalog_sha256": "placeholder",
            },
            "unrelated_existing_policy": {"secret": self.secret, "grant": False},
        }
        self.config_file = self.write(self.root / "input-config.json", preflight.json_bytes(self.configuration))
        self.tools = preflight.hia_mcp_catalog.registered_tools() + [
            {"name": name, "description": "Existing owner fixture " + name,
             "inputSchema": {"type": "object", "additionalProperties": False},
             "annotations": {"readOnlyHint": True, "destructiveHint": False,
                             "idempotentHint": True, "openWorldHint": False}}
            for name in sorted(preflight.OWNER_TOOLS)
        ]
        self.contract_value = preflight.hia_mcp_catalog.make_contract(self.tools)
        self.contract = preflight.ToolContract(self.contract_value)
        self.contract_file = self.write(self.root / "full-contract.json", preflight.json_bytes(self.contract_value))

    @staticmethod
    def write(path, raw, mode=0o600):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        path.chmod(mode)
        return path

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.source), *args], text=True)

    def prepare(self, **kwargs):
        return preflight.prepare(self.source, self.revision, RUNTIME_REVISION,
                                 self.config_file, Path(sys.executable), **kwargs)

    def select_leaf_profile(self, *, helpers=False):
        # The subprocess fixture checks argv/identity flow only. These inert
        # manifests deliberately do not qualify a real producer executable.
        manifest = self.write(self.root / "leaf.json", preflight.json_bytes({
            "schema": "hepta.hia.native-scalar-leaf-producer.v1",
            "profile": "hepta.hia.native-pure-u8-leaf-producer.x86_64.v1",
            "target": "x86_64-unknown-linux-gnu", "output_profile": "elf-relocatable"}))
        selection = {"selfhost_compiler_manifest": str(manifest),
            "selfhost_compiler_sha256": preflight.sha256(manifest.read_bytes()),
            "selfhost_delivery_profile": "selfhost-scalar-leaf-v1",
            "selfhost_execution_profile": "selfhost-scalar-leaf-execution-v1"}
        if helpers:
            bundle = self.write(self.root / "helpers.json", preflight.json_bytes({"schema": "hepta.hia.native-helpers.v1"}))
            selection.update(native_helpers_manifest=str(bundle), native_helpers_sha256=preflight.sha256(bundle.read_bytes()))
        self.configuration["hia_worker"].update(selection)
        self.write(self.config_file, preflight.json_bytes(self.configuration))
        return selection

    def select_artifact_helpers(self, schema="hepta.hia.native-helpers.v4"):
        # Schema-only protocol input: the fixture Worker never maps native
        # code. The actual Worker refusal is exercised separately below.
        bundle = self.write(self.root / "artifacts-v4.json", preflight.json_bytes({"schema": schema}))
        selection = {"native_helpers_manifest": str(bundle),
                     "native_helpers_sha256": preflight.sha256(bundle.read_bytes())}
        self.configuration["hia_worker"].update(selection)
        self.write(self.config_file, preflight.json_bytes(self.configuration))
        return selection

    def select_complete_pipeline(self):
        # Inert transport records: only the real source Worker may establish
        # matching source/cold/executable custody. This fixture grants none.
        cold = self.write(self.root / "pipeline-cold.json", preflight.json_bytes({
            "schema": "hepta.hia.selfhost-cold-replay.v1", "status": "COLD_SELFHOST_REPLAY_PASS",
            "profile": "inert-protocol-fixture", "returncode": 0}))
        cold_sha256 = preflight.sha256(cold.read_bytes())
        manifest = self.write(self.root / "pipeline/build.json", preflight.json_bytes({
            "schema": "hepta.hia.core-workspace-pipeline-build.v2", "status": "NATIVE_WORKSPACE_PIPELINE_BUILT",
            "profile": "inert-protocol-fixture", "executable_path": "hia-workspace-compile",
            "cold_report_sha256": cold_sha256}))
        selection = dict(zip(preflight.PIPELINE_FIELDS, (preflight.PIPELINE_PROFILE, str(self.source),
            str(manifest), preflight.sha256(manifest.read_bytes()), str(cold), cold_sha256)))
        self.configuration["hia_worker"].update(selection)
        self.write(self.config_file, preflight.json_bytes(self.configuration))
        return selection

    def retained_candidate(self):
        candidate, raw_config = self.prepare()
        directory = self.root / "candidate"
        raw_candidate = preflight.json_bytes(candidate)
        preflight.publish(directory, {"candidate.json": raw_candidate, "runtime-config.json": raw_config})
        return candidate, directory, preflight.sha256(raw_candidate)

    def verify_args(self, directory, digest, output):
        return ["verify", "--runtime-checkout", str(RUNTIME_CHECKOUT),
                "--candidate", str(directory / "candidate.json"), "--candidate-sha256", digest,
                "--config", str(directory / "runtime-config.json"),
                "--full-contract", str(self.contract_file),
                "--full-contract-sha256", preflight.sha256(self.contract_file.read_bytes()),
                "--native-tools", str(self.root / "native-tools.json"),
                "--worker-manifest", str(self.root / "worker-manifest.json"),
                "--output-directory", str(output)]

    def test_real_manifest_subprocess_matches_independent_inventory(self):
        candidate, raw_config = self.prepare()
        self.assertTrue(candidate["source_qualified"])
        self.assertEqual(candidate["source_pair"]["hepta_commit"], self.revision)
        self.assertEqual(candidate["source_pair"]["runtime_commit"], RUNTIME_REVISION)
        self.assertIn("docs/HIA_EXTRA_DISCOVERY.md", candidate["worker_source_files"])
        installed = preflight.installed_pins(self.source, Path(sys.executable))
        self.assertEqual(candidate["source_pair"]["installation"], installed)
        config = preflight.decode(raw_config)
        self.assertEqual(config["unrelated_existing_policy"], self.configuration["unrelated_existing_policy"])
        self.assertEqual(preflight.decode(self.config_file.read_bytes()), self.configuration)
        self.assertNotIn(self.secret, preflight.json_bytes(candidate).decode())
        self.assertEqual(candidate["schema"], preflight.SCHEMA)
        self.assertNotIn("worker_selection", candidate)

    def test_selected_profile_roundtrip_binds_exact_options_and_helper_pin(self):
        selection = self.select_leaf_profile(helpers=True)
        candidate, directory, digest = self.retained_candidate()
        self.assertEqual(candidate["schema"], preflight.SELECTED_SCHEMA)
        self.assertEqual(candidate["worker_selection"], {"schema": preflight.SELECTION_SCHEMA, "options": selection})
        loaded, _, _ = preflight.load_candidate(directory / "candidate.json", digest,
                                                directory / "runtime-config.json")
        self.assertEqual(loaded, candidate)
        pins = preflight.installed_pins(self.source, Path(sys.executable), selection=selection)
        self.assertEqual(candidate["source_pair"]["installation"], pins)
        self.assertEqual(pins["native_helpers_sha256"], selection["native_helpers_sha256"])
        default = preflight.installed_pins(self.source, Path(sys.executable))
        self.assertNotEqual(default["backend_sha256"], pins["backend_sha256"])
        with self.assertRaises(ValueError):
            preflight.verify_captures(candidate, {"tools": self.tools}, default, self.contract)

    def test_selected_manifest_changed_after_prepare_is_not_reused(self):
        selection = self.select_leaf_profile()
        _, directory, digest = self.retained_candidate()
        Path(selection["selfhost_compiler_manifest"]).write_bytes(b'{}\n')
        with self.assertRaisesRegex(ValueError, "SHA256"):
            preflight.load_candidate(directory / "candidate.json", digest, directory / "runtime-config.json")

    def test_complete_pipeline_v3_roundtrip_preserves_original_policy_and_three_pins(self):
        selection = self.select_complete_pipeline()
        original = copy.deepcopy(self.configuration)
        candidate, directory, digest = self.retained_candidate()
        self.assertEqual(candidate["schema"], preflight.PIPELINE_SCHEMA)
        self.assertEqual(candidate["worker_selection"], {"schema": preflight.PIPELINE_SELECTION_SCHEMA, "options": selection})
        self.assertEqual(candidate["pipeline_launcher_sha256"],
                         preflight.sha256((self.source / preflight.PIPELINE_LAUNCHER).read_bytes()))
        self.assertEqual(set(candidate["source_pair"]["installation"]), preflight.PINS)
        self.assertEqual(preflight.decode(self.config_file.read_bytes()), original)
        loaded, _, _ = preflight.load_candidate(directory / "candidate.json", digest, directory / "runtime-config.json")
        self.assertEqual(loaded, candidate)
        default = preflight.installed_pins(self.source, Path(sys.executable))
        with self.assertRaisesRegex(ValueError, "differs from the selected source pair"):
            preflight.verify_captures(candidate, {"tools": self.tools}, default, self.contract)
        self.assertFalse((self.root / "state").exists())

    def test_complete_pipeline_rechecks_both_originals_when_loading(self):
        selection = self.select_complete_pipeline()
        _, directory, digest = self.retained_candidate()
        for field in ("complete_pipeline_source_manifest", "complete_pipeline_source_cold_report"):
            path = Path(selection[field])
            raw = path.read_bytes()
            path.write_bytes(b'{}\n')
            try:
                with self.subTest(field=field), self.assertRaisesRegex(ValueError, "SHA256"):
                    preflight.load_candidate(directory / "candidate.json", digest, directory / "runtime-config.json")
            finally:
                path.write_bytes(raw)

    def test_complete_pipeline_launcher_must_match_source_commit_before_prepare_and_load(self):
        self.select_complete_pipeline()
        _, directory, digest = self.retained_candidate()
        self.git("update-index", "--assume-unchanged", preflight.PIPELINE_LAUNCHER)
        (self.source / preflight.PIPELINE_LAUNCHER).write_bytes(b'raise RuntimeError("changed launcher")\n')
        self.assertEqual(self.git("status", "--porcelain"), "")
        with mock.patch.object(preflight, "installed_pins") as worker:
            with self.assertRaisesRegex(ValueError, "launcher differs"):
                self.prepare()
            with self.assertRaisesRegex(ValueError, "SHA256"):
                preflight.load_candidate(directory / "candidate.json", digest, directory / "runtime-config.json")
            worker.assert_not_called()

    def test_complete_pipeline_tools_cache_after_prepare_is_not_reused(self):
        self.select_complete_pipeline()
        _, directory, digest = self.retained_candidate()
        (self.source / "tools/__pycache__").mkdir()
        self.assertEqual(self.git("status", "--porcelain", "--untracked-files=all"), "")
        with self.assertRaisesRegex(ValueError, "cache or binary shadow"):
            preflight.load_candidate(directory / "candidate.json", digest, directory / "runtime-config.json")

    def test_complete_pipeline_schema_only_records_cannot_qualify_the_actual_worker(self):
        selection = self.select_complete_pipeline()
        selection["complete_pipeline_source_root"] = str(ROOT)
        observations = []
        original_run = subprocess.run

        def observe(*args, **kwargs):
            result = original_run(*args, **kwargs)
            observations.append(result)
            return result

        with mock.patch.object(preflight.subprocess, "run", side_effect=observe):
            with self.assertRaisesRegex(ValueError, "installation-manifest command failed"):
                preflight.installed_pins(ROOT, Path(sys.executable), selection=selection)
        self.assertEqual(len(observations), 1)
        self.assertEqual(observations[0].returncode, 2)
        self.assertEqual(observations[0].stdout, b"")
        self.assertIn(b"complete pipeline", observations[0].stderr)
        self.assertFalse((self.root / "state").exists())

    def test_v4_protocol_roundtrip_preserves_inventory_and_rechecks_capsule_bytes(self):
        selection = self.select_artifact_helpers()
        candidate, directory, digest = self.retained_candidate()
        self.assertEqual(candidate["schema"], preflight.SELECTED_SCHEMA)
        self.assertEqual(candidate["worker_selection"], {"schema": preflight.SELECTION_SCHEMA, "options": selection})
        self.assertEqual(candidate["worker_source_files"], preflight.worker_inventory(self.source))
        pins = preflight.installed_pins(self.source, Path(sys.executable), selection=selection)
        self.assertEqual(candidate["source_pair"]["installation"], pins)
        self.assertEqual(pins["native_helpers_sha256"], selection["native_helpers_sha256"])
        self.assertEqual(pins["worker_sha256"], preflight.sha256(preflight.canonical(candidate["worker_source_files"])))
        loaded, _, _ = preflight.load_candidate(directory / "candidate.json", digest,
                                                directory / "runtime-config.json")
        self.assertEqual(loaded, candidate)
        self.assertFalse((self.root / "state").exists())
        Path(selection["native_helpers_manifest"]).write_bytes(b'{}\n')
        with self.assertRaisesRegex(ValueError, "SHA256"):
            preflight.load_candidate(directory / "candidate.json", digest, directory / "runtime-config.json")

    def test_wrong_v4_pin_and_unknown_helper_versions_refuse_before_worker(self):
        for schema, wrong_pin, message in (
                ("hepta.hia.native-helpers.v4", True, "SHA256"),
                ("hepta.hia.native-helpers.v5", False, "unsupported native helper manifest version"),
                ("unreviewed", False, "unsupported native helper manifest version")):
            with self.subTest(schema=schema, wrong_pin=wrong_pin):
                selection = self.select_artifact_helpers(schema)
                if wrong_pin:
                    selection["native_helpers_sha256"] = "0" * 64
                with mock.patch.object(preflight.subprocess, "run") as run:
                    with self.assertRaisesRegex(ValueError, message):
                        preflight.installed_pins(self.source, Path(sys.executable), selection=selection)
                    run.assert_not_called()

    def test_v4_schema_acceptance_still_reaches_actual_worker_capsule_refusal(self):
        selection = self.select_artifact_helpers()
        observations = []
        original_run = subprocess.run

        def observe(*args, **kwargs):
            result = original_run(*args, **kwargs)
            observations.append(result)
            return result

        # The actual product Worker must reject this schema-only capsule. This
        # invokes only manifest admission, not a request or a native image.
        with mock.patch.object(preflight.subprocess, "run", side_effect=observe):
            with self.assertRaisesRegex(ValueError, "installation-manifest command failed"):
                preflight.installed_pins(ROOT, Path(sys.executable), selection=selection)
        self.assertEqual(len(observations), 1)
        self.assertEqual(observations[0].returncode, 2)
        self.assertEqual(observations[0].stdout, b"")
        self.assertIn(b"unsupported native artifact worker capsule", observations[0].stderr)
        self.assertFalse((self.root / "state").exists())

    def test_measured_cwd_and_interpreter_must_be_the_configured_worker(self):
        for field in ("working_directory", "python_executable"):
            with self.subTest(field=field):
                config = copy.deepcopy(self.configuration)
                config["hia_worker"][field] += "-different"
                self.write(self.config_file, preflight.json_bytes(config))
                with mock.patch.object(preflight, "installed_pins") as manifest:
                    with self.assertRaisesRegex(ValueError, "must match the configured worker"):
                        self.prepare()
                    manifest.assert_not_called()

    def test_native_build_resources_bind_the_manifest_and_exact_git_bytes(self):
        relative = "examples/hia_bootstrap/source_fixture.hepta"
        asset = self.write(self.source / relative, b"fn fixture() -> u8 { return 1; }\n")
        contract = self.source / "hepta/hia_agent_contract.py"
        self.write(contract, contract.read_bytes() + ("NATIVE_SOURCE_FILES = (" + repr(relative) + ",)\n").encode())
        self.git("add", ".")
        self.git("-c", "user.name=Protocol fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "--quiet", "-m", "bind native fixture resource")
        self.revision = self.git("rev-parse", "HEAD").strip()
        candidate, _ = self.prepare()
        self.assertEqual(candidate["worker_source_files"][relative], preflight.sha256(asset.read_bytes()))
        self.git("update-index", "--assume-unchanged", relative)
        asset.write_bytes(b"changed retained native source\n")
        self.assertEqual(self.git("status", "--porcelain"), "")
        with self.assertRaisesRegex(ValueError, "actual worker files"):
            self.prepare()

    def test_object_validator_resource_binds_manifest_and_exact_git_bytes_without_execution(self):
        relative = "tools/check_hia_arm64_scalar_object.py"
        asset = self.write(self.source / relative,
            b'raise RuntimeError("inventory fixture must never execute")\n')
        contract = self.source / "hepta/hia_agent_contract.py"
        self.write(contract, contract.read_bytes()
                   + ("OBJECT_VALIDATION_FILES = (" + repr(relative) + ",)\n").encode())
        self.git("add", ".")
        self.git("-c", "user.name=Protocol fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "--quiet", "-m", "bind object validator fixture resource")
        self.revision = self.git("rev-parse", "HEAD").strip()
        candidate, _ = self.prepare()
        self.assertEqual(candidate["worker_source_files"][relative], preflight.sha256(asset.read_bytes()))
        self.assertEqual(candidate["source_pair"]["installation"],
                         preflight.installed_pins(self.source, Path(sys.executable)))
        self.git("update-index", "--assume-unchanged", relative)
        asset.write_bytes(b"changed retained object validator\n")
        self.assertEqual(self.git("status", "--porcelain"), "")
        with self.assertRaisesRegex(ValueError, "actual worker files"):
            self.prepare()

    def test_valid_ignored_worker_cache_is_rejected_without_execution(self):
        source = self.source / "hepta/hia_agent_worker.py"
        original = source.read_bytes()
        cached = Path(py_compile.compile(str(source), doraise=True))
        marker = self.root / "cached-worker-executed"
        forged = compile("from pathlib import Path\nPath(" + repr(str(marker)) + ").write_text('executed')\n", str(source), "exec")
        cached.write_bytes(cached.read_bytes()[:16] + marshal.dumps(forged))
        self.assertEqual(source.read_bytes(), original)
        self.assertEqual(self.git("status", "--porcelain", "--untracked-files=all"), "")
        with self.assertRaisesRegex(ValueError, "cache or binary shadow"):
            self.prepare()
        with self.assertRaisesRegex(ValueError, "cache or binary shadow"):
            preflight.installed_pins(self.source, Path(sys.executable))
        self.assertFalse(marker.exists())

    def test_published_configuration_and_manifest_are_private_and_reloadable(self):
        candidate, directory, digest = self.retained_candidate()
        loaded, _, _ = preflight.load_candidate(directory / "candidate.json", digest,
                                                directory / "runtime-config.json")
        self.assertEqual(loaded, candidate)
        self.assertEqual(stat.S_IMODE(directory.stat().st_mode), 0o700)
        for path in directory.iterdir():
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

    def test_existing_destination_is_not_repaired_or_overwritten(self):
        directory = self.root / "existing"
        directory.mkdir(mode=0o777)
        directory.chmod(0o777)
        marker = self.write(directory / "marker", b"untouched")
        with self.assertRaises(FileExistsError):
            preflight.publish(directory, {"candidate.json": b"{}"})
        self.assertEqual(marker.read_bytes(), b"untouched")
        self.assertEqual(stat.S_IMODE(directory.stat().st_mode), 0o777)

    def test_output_cannot_follow_a_symlink_ancestor(self):
        actual = self.root / "actual"
        actual.mkdir()
        link = self.root / "link"
        link.symlink_to(actual, target_is_directory=True)
        with self.assertRaises(OSError):
            preflight.publish(link / "candidate", {"candidate.json": b"{}"})
        self.assertEqual(list(actual.iterdir()), [])

    def test_security_source_fix_changes_worker_pin_without_guessing_other_pins(self):
        original, _ = self.prepare()
        self.write(self.source / "hepta/hia_agent_store.py", b"FIXED_STORE = True\nCHECK_ARTIFACT_DIRECTORY = True\n")
        changed, _ = self.prepare(allow_dirty=True)
        old = original["source_pair"]["installation"]
        new = changed["source_pair"]["installation"]
        self.assertNotEqual(new["worker_sha256"], old["worker_sha256"])
        self.assertEqual(new["backend_sha256"], old["backend_sha256"])
        self.assertEqual(new["catalog_sha256"], old["catalog_sha256"])
        self.assertFalse(changed["source_qualified"])
        with self.assertRaisesRegex(ValueError, "observed worker"):
            preflight.verify_captures(changed, {"tools": self.tools}, old, self.contract)

    def test_development_candidate_never_qualifies_an_installation(self):
        self.write(self.source / "uncommitted.txt", b"development")
        candidate, configuration = self.prepare(allow_dirty=True)
        raw = preflight.json_bytes(candidate)
        directory = self.root / "development"
        preflight.publish(directory, {"candidate.json": raw, "runtime-config.json": configuration})
        with self.assertRaisesRegex(ValueError, "development candidate"):
            preflight.load_candidate(directory / "candidate.json", preflight.sha256(raw),
                                     directory / "runtime-config.json")

    def test_assume_unchanged_cannot_hide_modified_source(self):
        self.git("update-index", "--assume-unchanged", "hepta/hia_agent_store.py")
        self.write(self.source / "hepta/hia_agent_store.py", b"FIXED_STORE = False\n")
        self.assertEqual(self.git("status", "--porcelain"), "")
        with self.assertRaisesRegex(ValueError, "actual worker files"):
            self.prepare()

    def test_ignored_importable_python_is_still_measured_and_rejected(self):
        self.write(self.source / "hepta/ignored_new.py", b"UNCOMMITTED = True\n")
        self.assertEqual(self.git("status", "--porcelain"), "")
        with self.assertRaisesRegex(ValueError, "actual worker files"):
            self.prepare()

    def test_changed_source_pair_cannot_reuse_a_prepared_candidate(self):
        _, directory, digest = self.retained_candidate()
        self.write(self.source / "hepta/hia_agent_store.py", b"CHANGED = True\n")
        with self.assertRaises(ValueError):
            preflight.load_candidate(directory / "candidate.json", digest, directory / "runtime-config.json")

    def test_configuration_edit_requires_a_new_candidate(self):
        _, directory, digest = self.retained_candidate()
        path = directory / "runtime-config.json"
        config = preflight.decode(path.read_bytes())
        config["hia_worker"]["state_root"] = str(self.root / "another-state")
        path.write_bytes(preflight.json_bytes(config))
        with self.assertRaisesRegex(ValueError, "SHA256"):
            preflight.load_candidate(directory / "candidate.json", digest, path)

    def test_actual_catalog_and_worker_pins_verify_together(self):
        candidate, _ = self.prepare()
        checks = preflight.verify_captures(candidate, {"jsonrpc": "2.0", "id": 7, "result": {"tools": self.tools}},
                                           candidate["source_pair"]["installation"], self.contract)
        self.assertEqual(checks["hia_tool_count"], 12)
        self.assertEqual(checks["tool_count"], len(self.tools))
        self.assertEqual(checks["whole_server_catalog_sha256"], self.contract.catalog_sha256)

    def test_hia_family_contract_cannot_replace_full_operator_contract(self):
        candidate, _ = self.prepare()
        family = preflight.hia_mcp_catalog.registered_tools()
        contract = preflight.ToolContract(preflight.hia_mcp_catalog.make_contract(family))
        with self.assertRaisesRegex(ValueError, "HIA-only"):
            preflight.verify_captures(candidate, {"tools": family}, candidate["source_pair"]["installation"], contract)

    def test_non_hia_tool_drift_is_detected_by_whole_server_pin(self):
        candidate, _ = self.prepare()
        tools = copy.deepcopy(self.tools)
        tools[-1]["description"] += " unauthorized change"
        with self.assertRaisesRegex(ValueError, "upstream tool contract drift"):
            preflight.verify_captures(candidate, {"tools": tools}, candidate["source_pair"]["installation"], self.contract)

    def test_hia_schema_drift_fails_even_if_a_new_full_contract_was_supplied(self):
        candidate, _ = self.prepare()
        tools = copy.deepcopy(self.tools)
        tools[0]["outputSchema"] = {"type": "object"}
        altered = preflight.ToolContract(preflight.hia_mcp_catalog.make_contract(tools))
        with self.assertRaisesRegex(ValueError, "outputSchema differs"):
            preflight.verify_captures(candidate, {"tools": tools}, candidate["source_pair"]["installation"], altered)

    def test_duplicate_tool_names_are_not_collapsed(self):
        candidate, _ = self.prepare()
        with self.assertRaisesRegex(ValueError, "duplicate tool name"):
            preflight.verify_captures(candidate, {"tools": [*self.tools, self.tools[0]]},
                                      candidate["source_pair"]["installation"], self.contract)

    def test_cli_capture_verification_cannot_claim_a_live_deployment(self):
        candidate, directory, digest = self.retained_candidate()
        self.write(self.root / "native-tools.json", preflight.json_bytes({"tools": self.tools}))
        self.write(self.root / "worker-manifest.json", preflight.json_bytes(candidate["source_pair"]["installation"]))
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            status = preflight.main(self.verify_args(directory, digest, self.root / "verified"))
        self.assertEqual(status, 0)
        report = json.loads(stdout.getvalue())
        self.assertFalse(report["entrypoint_observed"])
        self.assertFalse(report["production_deployed"])
        self.assertFalse(report["binary_build_provenance_attested"])
        self.assertEqual(report["evidence"]["origin"], "operator_supplied_captures")
        self.assertNotIn(self.secret, stdout.getvalue())

    def test_selected_cli_capture_keeps_v2_and_does_not_claim_deployment(self):
        self.select_leaf_profile(helpers=True)
        candidate, directory, digest = self.retained_candidate()
        self.write(self.root / "native-tools.json", preflight.json_bytes({"tools": self.tools}))
        self.write(self.root / "worker-manifest.json", preflight.json_bytes(candidate["source_pair"]["installation"]))
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            status = preflight.main(self.verify_args(directory, digest, self.root / "verified-v2"))
        self.assertEqual(status, 0)
        report = json.loads(stdout.getvalue())
        self.assertEqual(report["schema"], "hepta.hia.candidate-preflight.v2")
        self.assertFalse(report["production_deployed"])
        self.assertFalse(report["entrypoint_observed"])

    def test_complete_pipeline_cli_capture_uses_v3_without_native_qualification_claims(self):
        self.select_complete_pipeline()
        candidate, directory, digest = self.retained_candidate()
        self.write(self.root / "native-tools.json", preflight.json_bytes({"tools": self.tools}))
        self.write(self.root / "worker-manifest.json", preflight.json_bytes(candidate["source_pair"]["installation"]))
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            status = preflight.main(self.verify_args(directory, digest, self.root / "verified-v3"))
        self.assertEqual(status, 0)
        report = json.loads(stdout.getvalue())
        self.assertEqual(report["schema"], "hepta.hia.candidate-preflight.v3")
        self.assertFalse(report["production_deployed"])
        self.assertFalse(report["entrypoint_observed"])
        self.assertFalse(report["binary_build_provenance_attested"])

    def stdio_fixture(self, pins, *, pending=False, corrupt=False, resources=False):
        value = {"schema": "hepta.hia.agent.manifest.v1", "installation": pins}
        documents = {}
        if resources:
            profile = preflight.canonical({"schema": "fixture-profile", "implementation": pins,
                                           "catalog_sha256": pins["catalog_sha256"]}).decode()
            guide = "A complete protocol-fixture discovery resource.\n" * 2000
            profile_ref = {"id": "fixture-profile", "sha256": preflight.sha256(profile.encode()),
                           "uri": "hia://artifacts/fixture-profile"}
            guide_ref = {"id": "fixture-guide", "sha256": preflight.sha256(guide.encode()),
                         "uri": "hia://artifacts/fixture-guide"}
            documents = {profile_ref["id"]: profile, guide_ref["id"]: guide}
            value.update(catalog_sha256=pins["catalog_sha256"],
                         profiles={"backend": {"id": "fixture-backend", "sha256": profile_ref["sha256"]}},
                         profile_manifests={"backend": profile_ref}, resources={"guide": guide_ref})
        manifest = preflight.canonical(value)
        ref = {"id": "fixture-manifest", "sha256": preflight.sha256(manifest),
               "uri": "hia://artifacts/fixture-manifest"}
        if corrupt:
            ref["sha256"] = "0" * 64
        source = f'''#!{sys.executable}
import json,sys
from pathlib import Path
Path({str(self.root / "probe-started")!r}).write_text("started")
tools = {self.tools!r}
ref = {ref!r}
pins = {pins!r}
manifest = {manifest.decode()!r}
documents = {documents!r}
for line in sys.stdin:
    request = json.loads(line)
    if "id" not in request: continue
    method = request["method"]
    if method == "initialize":
        result = {{"protocolVersion":"2025-03-26","capabilities":{{"tools":{{}}}},"serverInfo":{{"name":"protocol-fixture","version":"1"}}}}
    elif method == "tools/list": result = {{"tools":tools}}
    else:
        name = request["params"]["name"]
        payload = ({{"catalog_sha256":pins["catalog_sha256"],"manifest":ref}}
            if name == "hia_describe" else {{"artifact":ref,"encoding":"utf8","content":manifest,"next_cursor":None}})
        if name == "hia_read" and request["params"]["arguments"]["artifact"]["id"] in documents:
            args = request["params"]["arguments"]
            text = documents[args["artifact"]["id"]]
            offset = int(args.get("cursor", "0"))
            content = text[offset:offset + args["max_bytes"]]
            end = offset + len(content)
            payload = {{"artifact": args["artifact"], "encoding": "utf8", "content": content,
                       "next_cursor": str(end) if end < len(text) else None}}
        domain = {{"contract_version":"hepta.hia.agent-native.v1","request_id":"fixture",
                   "status":"completed","result":payload}}
        if {pending!r}:
            domain = {{"contract_version":"hepta.hia.agent-native.v1","status":"accepted",
                      "operation":{{"host":"fixture","job_id":"original-job"}}}}
        result = {{"structuredContent":domain,"content":[]}}
    print(json.dumps({{"jsonrpc":"2.0","id":request["id"],"result":result}}),flush=True)
'''
        return self.write(self.root / "mcp-fixture", source.encode(), 0o700)

    def test_stdio_probe_checks_real_protocol_discovery_and_retained_manifest(self):
        candidate, directory, _ = self.retained_candidate()
        binary = self.stdio_fixture(candidate["source_pair"]["installation"])
        checks, files, _ = preflight.probe(candidate, directory / "runtime-config.json", binary,
            preflight.sha256(binary.read_bytes()), self.contract, timeout=3)
        self.assertTrue((self.root / "probe-started").exists())
        self.assertEqual(checks["hia_tool_count"], 12)
        self.assertEqual(preflight.decode(files["worker-manifest.json"]), candidate["source_pair"]["installation"])
        calls = [item["request"]["params"]["name"] for item in preflight.decode(files["stdio-transcript.json"])
                 if item["request"]["method"] == "tools/call"]
        self.assertEqual(calls, ["hia_describe", "hia_read"])

    def test_stdio_probe_option_reads_complete_profiles_and_paginated_resources(self):
        candidate, directory, _ = self.retained_candidate()
        pins = candidate["source_pair"]["installation"]
        binary = self.stdio_fixture(pins, resources=True)
        checks, files, _ = preflight.probe(candidate, directory / "runtime-config.json", binary,
            preflight.sha256(binary.read_bytes()), self.contract, timeout=3, read_discovery_resources=True)
        report = preflight.decode(files["discovery-resources.json"])
        self.assertEqual(report["status"], "completed")
        self.assertEqual(report["resource_count"], 2)
        self.assertEqual(report["total_pages"], 3)
        self.assertEqual(report["installation"], pins)
        self.assertEqual(report["manifest"]["sha256"], report["manifest_sha256"])
        self.assertEqual(checks["hia_tool_count"], 12)
        self.assertFalse(report["execution_observed"])
        calls = [item["request"]["params"]["name"] for item in preflight.decode(files["stdio-transcript.json"])
                 if item["request"]["method"] == "tools/call"]
        self.assertEqual(calls, ["hia_describe"] + ["hia_read"] * 4)

    def test_selected_stdio_capture_preserves_the_four_pin_contract(self):
        self.select_leaf_profile(helpers=True)
        candidate, directory, _ = self.retained_candidate()
        pins = candidate["source_pair"]["installation"]
        binary = self.stdio_fixture(pins)
        _, files, _ = preflight.probe(candidate, directory / "runtime-config.json", binary,
                                    preflight.sha256(binary.read_bytes()), self.contract, timeout=3)
        self.assertEqual(preflight.decode(files["worker-manifest.json"]), pins)

    def test_complete_pipeline_stdio_probe_preserves_pins_and_original_pending_owner(self):
        self.select_complete_pipeline()
        candidate, directory, _ = self.retained_candidate()
        pins = candidate["source_pair"]["installation"]
        binary = self.stdio_fixture(pins)
        _, files, _ = preflight.probe(candidate, directory / "runtime-config.json", binary,
                                    preflight.sha256(binary.read_bytes()), self.contract, timeout=3)
        self.assertEqual(preflight.decode(files["worker-manifest.json"]), pins)
        pending = self.stdio_fixture(pins, pending=True)
        with self.assertRaises(preflight.IncompleteProbe) as raised:
            preflight.probe(candidate, directory / "runtime-config.json", pending,
                            preflight.sha256(pending.read_bytes()), self.contract, timeout=1)
        self.assertEqual(raised.exception.recovery["response"]["operation"]["job_id"], "original-job")
        self.assertEqual(raised.exception.recovery["retry_action"], "observe_original")

    def test_wrong_binary_pin_is_rejected_before_start(self):
        candidate, directory, _ = self.retained_candidate()
        binary = self.stdio_fixture(candidate["source_pair"]["installation"])
        with self.assertRaisesRegex(ValueError, "SHA256"):
            preflight.probe(candidate, directory / "runtime-config.json", binary, "0" * 64, self.contract)
        self.assertFalse((self.root / "probe-started").exists())

    def test_corrupt_live_manifest_is_rejected(self):
        candidate, directory, _ = self.retained_candidate()
        binary = self.stdio_fixture(candidate["source_pair"]["installation"], corrupt=True)
        with self.assertRaisesRegex(ValueError, "manifest bytes"):
            preflight.probe(candidate, directory / "runtime-config.json", binary,
                            preflight.sha256(binary.read_bytes()), self.contract, timeout=3)

    def test_pending_live_job_remains_pending_with_same_operation_identity(self):
        candidate, directory, _ = self.retained_candidate()
        binary = self.stdio_fixture(candidate["source_pair"]["installation"], pending=True)
        with self.assertRaises(preflight.IncompleteProbe) as raised:
            preflight.probe(candidate, directory / "runtime-config.json", binary,
                            preflight.sha256(binary.read_bytes()), self.contract, timeout=1)
        self.assertEqual(raised.exception.recovery["response"]["operation"]["job_id"], "original-job")
        self.assertEqual(raised.exception.recovery["arguments"], {"section": "manifest"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime-checkout", required=True, type=Path)
    parser.add_argument("--runtime-revision", default=RUNTIME_REVISION,
                        help="exact 40-hex runtime commit selected by the release lock")
    args, remaining = parser.parse_known_args()
    if not re.fullmatch(r"[0-9a-f]{40}", args.runtime_revision):
        parser.error("--runtime-revision requires an immutable 40-hex commit")
    RUNTIME_CHECKOUT = args.runtime_checkout
    RUNTIME_REVISION = args.runtime_revision
    unittest.main(argv=[sys.argv[0], *remaining])
