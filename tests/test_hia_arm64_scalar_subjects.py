"""Metadata controls only: synthetic receipts are never native qualifications.

The positive fixture uses the existing hosted Python object writer solely to
supply ordinary bytes to the closed object reader. No HIA image, target code,
solver, compiler, ADB process, or real worker is executed by these controls.
"""
from copy import deepcopy
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import tempfile
import subprocess
import sys
import unittest
from unittest.mock import patch

from tools.hia_arm64_scalar_subjects import (
    RetainedScalarSubjects, OWNER_SOURCES, PROFILE, SCHEMA, TARGETS, FORMATS,
    SCALAR_PROFILES, wire, _tree, _installation_sources, _source_pins,
)
from tools.qualify_hia_macos_arm64_scalar import fixtures, fixture_files
from hepta.hia_program import verify_program
from hepta.hia_agent_store import wire as request_wire

ROOT = Path(__file__).resolve().parents[1]


class SyntheticSubjects:
    _source_basis = None

    def __init__(self, root):
        from hepta.hia_arm64_scalar import emit_macos_arm64_scalar_object
        from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
        self.root = root
        self.workload, self.fixtures = fixtures(), fixture_files()
        if SyntheticSubjects._source_basis is None:
            paths = [path for path in (ROOT / "hepta").rglob("*.py")
                     if path.relative_to(ROOT / "hepta").parts[0] != "_data"]
            paths += [ROOT / name for name in _installation_sources()]
            basis = {}
            for path in paths:
                raw = path.read_bytes()
                basis[path.relative_to(ROOT).as_posix()] = {
                    "mode": "100755" if path.stat().st_mode & 0o100 else "100644",
                    "size": len(raw), "sha256": sha256(raw).hexdigest(),
                    "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
            SyntheticSubjects._source_basis = basis
        self.source = deepcopy(SyntheticSubjects._source_basis)
        self.source_pins = _source_pins(self.source)
        self.consumer = {name: row["sha256"] for name, row in self.source.items()}
        source_ref = self.put("source-map.json", wire(self.source))
        self.owners = {"compiler_sha256": "c" * 64}
        manifests = {}
        for role, (protocol, source_name) in OWNER_SOURCES.items():
            native_manifest = {
                "schema": "hepta.hia." + protocol + "-native.v1",
                "source_sha256": self.source["examples/hia_bootstrap/" + source_name + ".hepta"]["sha256"],
                "image_path": role + ".bin", "image_sha256": sha256(role.encode()).hexdigest(),
                "compiler_sha256": self.owners["compiler_sha256"]}
            ref = self.put("owners/" + role + ".json", wire(native_manifest))
            manifests[role] = ref
            self.owners[role] = {**native_manifest, "host": "linux-x86_64-lp64",
                "manifest_path": "/synthetic/owners/" + role + ".json",
                "image_path": "/synthetic/owners/" + role + ".bin",
                "manifest_sha256": ref["sha256"]}
        self.value = {"schema": SCHEMA, "owner_profile": PROFILE,
            "producer_source": {"commit": "a" * 40, "tree": _tree(self.source),
                "files": len(self.source), "bytes": sum(x["size"] for x in self.source.values()),
                "manifest": source_ref,
                "source_snapshot_sha256": self.source_pins["source_snapshot_sha256"]},
            "owner_binding": self.owners, "owner_manifests": manifests,
            "producer_anchors": [], "subjects": []}
        self.owner_docs, self.summaries = {}, {}
        for target_index, target in enumerate(TARGETS):
            installation = {"worker_sha256": self.source_pins["worker_sha256"],
                "backend_sha256": str(target_index + 2) * 64,
                "catalog_sha256": self.source_pins["catalog_sha256"]}
            profile = str(target_index + 5) * 64
            self.value["producer_anchors"].append({"target": target, "installation": installation,
                "profile_sha256": profile, "owner": None, "summary": None})
            self.owner_docs[target] = {"status": "OWNED_PROCESS_COMPLETED", "returncode": 0,
                "supervisor_returncode": 0, "timed_out": False, "exit_observed_before_deadline": True,
                "qualification_seconds": 180, "cleanup_seconds": 3,
                "cleanup": {"complete": True, "leader_reaped": True, "observed_echild": True}}
            self.summaries[target] = {"schema": "hepta.audit.six-owner-platform-producer.v1",
                "status": "PASS", "target": target, "source_tree": self.value["producer_source"]["tree"],
                "source_manifest_sha256": source_ref["sha256"], "objects": 11,
                "target_native_calls": 0, "installation": installation, "profile_sha256": profile}
            for fixture in self.workload:
                name = fixture["name"]
                prefix = str(target_index) + "/" + name
                raw = self.fixtures[name + ".core.json"]
                checked = verify_program(raw)
                canonical = checked.canonical_bytes
                image = (emit_macos_arm64_scalar_object(checked) if target_index == 0
                         else emit_android_arm64_scalar_object(checked))
                source_artifact = self.artifact(raw, name + "-raw")
                candidate = self.artifact(canonical, name + "-candidate")
                imported = {"raw_core_intake_observation":
                            self.intake(raw, canonical, source_artifact, "agent_candidate_import")}
                imported_ref = self.put(prefix + "/import-diagnostics.json", wire(imported))
                produced = {
                    "schema": "hepta.hia.arm64-scalar-native-lowering-object-build.v3",
                    "profile": PROFILE, "target": target, "format": FORMATS[target_index],
                    "ok": True, "source_files_stable": True, "fallback_used": False,
                    "core_sha256": sha256(canonical).hexdigest(),
                    "artifact_sha256": sha256(image.object_bytes).hexdigest(),
                    "artifact_bytes": len(image.object_bytes),
                    "text_sha256": sha256(image.text_bytes).hexdigest(), "text_bytes": len(image.text_bytes),
                    "source_snapshot_sha256": self.source_pins["source_snapshot_sha256"],
                    "exports": [name],
                    "status": "native_core_json_selected_arm64_scalar_object_published",
                    "publication_receipt": {"sha256": sha256(image.object_bytes).hexdigest(),
                                            "bytes": len(image.object_bytes)},
                    "native_owners_share_compiler_sha256": True, **self.owners,
                    "packet_input_core_sha256": sha256(canonical).hexdigest(),
                    "packet_input_bytes": len(canonical), "packet_sha256": "e" * 64,
                    "packet_bytes": 192 + 432 * (len(fixture["document"]["functions"][0]["params"]) +
                        len(fixture["document"]["functions"][0]["blocks"][0]["ops"])),
                    "core_admission_observation": self.admission(canonical)}
                selected = {"hosted_scalar_object_profile": SCALAR_PROFILES[target_index],
                    "hosted_scalar_object_owner_profile": PROFILE,
                    "target_triple": target, "object_format": FORMATS[target_index]}
                producer = {"schema": "hepta.hia.agent.native-arm64-object-producer.v3",
                    "profile": SCALAR_PROFILES[target_index], "hosted_scalar_object_owner_profile": PROFILE,
                    "target": target, "format": FORMATS[target_index], **self.owners,
                    "native_owner_count": 6, "owner_selection_implies_execution_or_proof": False,
                    "verification_claims": ["core_admission"],
                    **{key: False for key in ("encoding_check_supported", "behavior_equivalence_supported",
                        "lowering_refinement_supported", "evaluate_supported", "adopt_supported", "rollback_supported")}}
                context = {"id": "synthetic-context", "sha256": "6" * 64}
                backend_profile = {"uri": "profile://synthetic/backend", "sha256": "7" * 64}
                target_profile = {"uri": "profile://synthetic/target", "sha256": "8" * 64}
                object_ref = self.artifact(image.object_bytes, name + "-object")
                arguments = {"request_key": prefix + "/emit", "context": context, "candidate": candidate,
                    "backend_profile": backend_profile,
                    "verification_receipts": [self.artifact(b"synthetic admission only", name + "-admission")],
                    "output_kind": "object", "codegen": {"kind": "canonical",
                        "lowering_profile": {"uri": "profile://synthetic/lowering", "sha256": "9" * 64}}}
                native_build = {"schema": "hepta.hia.agent.native-arm64-object-build.v3",
                    "kind": "object", "core_sha256": sha256(canonical).hexdigest(),
                    "implementation_sha256": installation["backend_sha256"], "producer": producer,
                    "producer_receipt": produced, **selected,
                    "foreign_buffer_exports": [], "machine_plan_sha256": None,
                    "object_artifact": object_ref, "object_sha256": object_ref["sha256"],
                    "artifact_sha256": object_ref["sha256"], "commands": [],
                    "target_execution_observed": False}
                build = {"schema": "hepta.hia.agent.build.native-arm64-object.v3",
                    **{key: arguments[key] for key in
                       ("context", "candidate", "codegen", "verification_receipts", "backend_profile")},
                    "target_profile": target_profile, "installation": installation,
                    "native_artifact": object_ref, "object_artifact": object_ref,
                    "object_sha256": object_ref["sha256"], "core_sha256": sha256(canonical).hexdigest(),
                    "output_kind": "object", "machine_plan": None, "foreign_buffer_exports": [],
                    "producer": producer, **selected, "native_build": native_build,
                    "raw_core_intake_observation":
                        self.intake(canonical, canonical, candidate, "agent_program")}
                build_ref = self.put(prefix + "/build.json", wire(build))
                emit_request = self.request("hia_emit", arguments, profile)
                emit_report = self.report(emit_request, installation, {
                    **selected, "candidate": candidate, "backend_profile": backend_profile,
                    "target_profile": target_profile, "codegen_backend": "hia-native-arm64",
                    "llvm_codegen_used": False, "external_assembler_used": False, "adopted": False,
                    "linker_used": False, "native_execution_observed": False,
                    "native_artifact": object_ref,
                    "build_receipt": self.artifact(wire(build), name + "-build")})
                import_request = self.request("hia_candidate", {
                    "request_key": prefix + "/import", "context": context,
                    "change": {"kind": "import", "format": "core-json", "source": source_artifact}}, profile)
                import_report = self.report(import_request, installation, {
                    "candidate": candidate, "diagnostics": self.artifact(wire(imported), name + "-diagnostics")})
                self.value["subjects"].append({
                    "name": name, "target": target,
                    "raw_core": self.put("fixtures/" + name + ".core.json", raw),
                    "cases": self.put("fixtures/" + name + ".cases.json", self.fixtures[name + ".cases.json"]),
                    "canonical_core": self.put("fixtures/" + name + ".canonical.json", canonical),
                    "object": self.put(prefix + "/object.o", image.object_bytes),
                    "import_diagnostics": imported_ref,
                    "import_request": self.put(prefix + "/import.request.json", wire(import_request)),
                    "import_report": self.put(prefix + "/import.report.json", wire(import_report)),
                    "build_receipt": build_ref,
                    "worker_request": self.put(prefix + "/emit.request.json", wire(emit_request)),
                    "worker_report": self.put(prefix + "/emit.report.json", wire(emit_report))})
        self.refresh()

    @staticmethod
    def artifact(raw, name):
        return {"id": name, "sha256": sha256(raw).hexdigest(), "uri": "artifact://" + name}

    def request(self, tool, arguments, profile):
        result = {"schema": "hia-agent-worker-request-v1", "tool": tool, "arguments": arguments,
                  "profile_sha256": profile, "catalog_sha256": self.source_pins["catalog_sha256"]}
        return {**result, "request_sha256": sha256(request_wire(result)).hexdigest()}

    @staticmethod
    def report(request, installation, result):
        return {"schema": "hia-agent-worker-report-v1", "complete": True, **installation,
                **{key: request[key] for key in
                   ("tool", "request_sha256", "profile_sha256", "catalog_sha256")},
                "response": {"status": "completed", "result": result}}

    def admission(self, canonical):
        return {"schema": "hepta.hia.core-admission-observation.v1", "observation_scope": "0" * 32,
                "invocation": 1, "canonical_core_sha256": sha256(canonical).hexdigest(),
                "canonical_bytes": len(canonical), "native_entry_completed": True,
                "return_status": 0, "owner_binding": self.owners}

    def intake(self, raw, canonical, artifact, caller):
        names = ("edit_decode", "core_submitted_decode", "core_canonicalize",
                 "core_detached_decode", "primitive_core_admission")
        roles = ("json_decode_identity", "json_decode_identity", "json_canonical_identity",
                 "json_decode_identity", "core_admission_identity")
        stages = []
        for index, (name, role) in enumerate(zip(names, roles)):
            actual = raw if index < 3 else canonical
            stages.append({"stage": name, "owner_role": role,
                "input_sha256": sha256(actual).hexdigest(), "input_bytes": len(actual),
                "max_nodes": 262144 if index < 4 else None,
                "max_depth": (128 if index == 0 else 64) if index < 4 else None,
                "api_completed": True,
                "output_sha256": sha256(canonical).hexdigest() if index == 2 else None,
                "output_bytes": len(canonical) if index == 2 else None})
        return {"schema": "hepta.hia.core-json-intake-observation.v1", "owner_profile": PROFILE,
            "observation_scope": "0" * 32, "invocation": 1, "caller_kind": caller,
            "original_artifact_reference": artifact, "raw_input_sha256": sha256(raw).hexdigest(),
            "raw_input_bytes": len(raw), "canonical_core_sha256": sha256(canonical).hexdigest(),
            "canonical_bytes": len(canonical), "stages": stages,
            "completed_owner_calls_by_role": {"json_decode_identity": 3, "json_canonical_identity": 1,
                "core_admission_identity": 1, "packet_identity": 0, "lowering_identity": 0,
                "container_identity": 0}, "core_admission_observation": self.admission(canonical),
            "owner_binding": self.owners}

    def put(self, name, raw):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        path.write_bytes(raw)
        path.chmod(0o600)
        return {"path": name, "bytes": len(raw), "sha256": sha256(raw).hexdigest()}

    def edit(self, row, field, update):
        ref = row[field]
        value = json.loads((self.root / ref["path"]).read_bytes())
        update(value)
        row[field] = self.put(ref["path"], wire(value))

    def refresh(self):
        for index, anchor in enumerate(self.value["producer_anchors"]):
            target = anchor["target"]
            anchor["owner"] = self.put("anchors/" + str(index) + ".owner.json", wire(self.owner_docs[target]))
            summary = self.summaries[target]
            summary.update(subject_records_sha256=sha256(wire([
                row for row in self.value["subjects"] if row["target"] == target])).hexdigest(),
                owned_result_sha256=anchor["owner"]["sha256"])
            anchor["summary"] = self.put("anchors/" + str(index) + ".summary.json", wire(summary))
        self.manifest = self.root / "subjects.json"
        self.pin = self.put("subjects.json", wire(self.value))["sha256"]

    def load(self, target=TARGETS[0]):
        return RetainedScalarSubjects(self.manifest, self.pin, target=target,
            consumer_source=self.consumer, workload=self.workload, fixtures=self.fixtures)



class RetainedSourceSnapshotModeTests(unittest.TestCase):
    def test_complete_consumer_snapshot_matches_real_git_owner_execute_modes(self):
        from tools.qualify_hia_macos_arm64_scalar import source_snapshot
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            names = ("hepta/hia_program.py", "hepta/clang_capture.py",
                     "hepta/hia_program_native.py", "docs/HIA_SELFHOST_CORE_SUPPORT.json",
                     "tools/run.sh")
            for name in names:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"source snapshot fixture\n")
                path.chmod(0o644)
            manifest = {name: sha256((root / name).read_bytes()).hexdigest() for name in names}
            script = root / names[-1]
            def git(*args):
                return subprocess.run(["git", "-C", str(root), *args], check=True,
                                      capture_output=True, text=True, timeout=10).stdout
            git("init", "--quiet")
            for mode, expected_mode in ((0o644, "100644"), (0o755, "100755"),
                                        (0o645, "100644"), (0o654, "100644"),
                                        (0o744, "100755"), (0o400, "100644"),
                                        (0o500, "100755")):
                with self.subTest(mode=oct(mode)):
                    script.chmod(mode)
                    git("-c", "core.filemode=true", "add", "--all")
                    tree = git("write-tree").strip()
                    self.assertEqual(git("ls-tree", tree, "--", names[-1]).split()[0], expected_mode)
                    result = source_snapshot(root, manifest, expected_tree=tree)
                    self.assertEqual(result["git_tree"], tree)
                    self.assertEqual(result["files"], manifest)
                    self.assertEqual(result["scope"], "complete-tracked-tree")
            script.chmod(0o400)
            with self.assertRaisesRegex(ValueError, "actual complete consumer source tree differs"):
                source_snapshot(root, manifest, expected_tree=tree)


class RetainedArm64InstallationIdentityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Enumerate the complete checkout independently of the reader's role list.
        names = subprocess.run(
            ["git", "ls-files", "-z"], cwd=ROOT, check=True,
            stdout=subprocess.PIPE, timeout=10).stdout.split(b"\0")
        cls.source = {}
        for encoded in names:
            if not encoded:
                continue
            name = encoded.decode("utf-8")
            path = ROOT / name
            if path.is_symlink():
                raise AssertionError("source authority must be an ordinary file")
            raw = path.read_bytes()
            cls.source[name] = {
                "mode": "100755" if path.stat().st_mode & 0o100 else "100644",
                "size": len(raw), "sha256": sha256(raw).hexdigest(),
                "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

    def setUp(self):
        # Identity comparison does not select or execute a native owner.
        clean = {key: value for key, value in os.environ.items()
                 if not (key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST"))}
        selection = patch.dict(os.environ, clean, clear=True)
        selection.start()
        self.addCleanup(selection.stop)

    def actual_installation(self):
        from hepta.hia_agent_contract import installation_manifest
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        with patch.object(NativeHiaJsonImage, "__init__",
                          side_effect=AssertionError("native mapping")):
            return installation_manifest()

    def test_full_source_map_matches_actual_installed_worker_identity(self):
        actual = self.actual_installation()
        expected = _source_pins(self.source)
        self.assertEqual(expected["worker_sha256"], actual["worker_sha256"])
        self.assertEqual(expected["catalog_sha256"], actual["catalog_sha256"])

    def test_leaf_source_single_byte_change_changes_worker_identity(self):
        from hepta.hia_agent_contract import SCALAR_LEAF_BUILD_FILES
        actual = self.actual_installation()
        original = _source_pins(self.source)
        self.assertEqual(original["worker_sha256"], actual["worker_sha256"])
        for name in SCALAR_LEAF_BUILD_FILES:
            with self.subTest(source=name):
                raw = bytearray((ROOT / name).read_bytes())
                self.assertTrue(raw)
                raw[0] ^= 1
                changed = deepcopy(self.source)
                changed[name].update(
                    size=len(raw), sha256=sha256(raw).hexdigest(),
                    git_blob=sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest())
                altered = _source_pins(changed)
                self.assertNotEqual(altered["worker_sha256"], actual["worker_sha256"])
                self.assertEqual(altered["catalog_sha256"], original["catalog_sha256"])
                self.assertEqual(altered["source_snapshot_sha256"],
                                 original["source_snapshot_sha256"])

    def test_missing_leaf_source_is_not_a_complete_worker_identity(self):
        from hepta.hia_agent_contract import SCALAR_LEAF_BUILD_FILES
        for name in SCALAR_LEAF_BUILD_FILES:
            with self.subTest(source=name):
                missing = deepcopy(self.source)
                del missing[name]
                with self.assertRaisesRegex(ValueError, "complete installed-worker source authority"):
                    _source_pins(missing)


class RetainedArm64FileReadTests(unittest.TestCase):
    @unittest.skipUnless(hasattr(os, "mkfifo"), "requires a POSIX FIFO")
    def test_regular_input_replaced_with_fifo_before_open_refuses_without_waiting(self):
        # Force the lstat/open race, then use the real kernel open with no
        # writer. The child deadline also fails the pre-fix blocking reader.
        script = '''from pathlib import Path
import errno, os, sys
from unittest.mock import patch
from tools import hia_arm64_scalar_subjects as subject
path = Path(sys.argv[1])
original_open = os.open
descriptors = []
def replaced(name, flags, *args, **kwargs):
    assert Path(name) == path
    path.unlink()
    os.mkfifo(path, 0o600)
    fd = original_open(name, flags, *args, **kwargs)
    descriptors.append(fd)
    return fd
with patch.object(subject.os, "open", replaced):
    try:
        subject._read(path, 1024)
    except ValueError as error:
        assert "input changed before open" in str(error), str(error)
    else:
        raise AssertionError("nonordinary replacement was accepted")
assert len(descriptors) == 1
try:
    os.fstat(descriptors[0])
except OSError as error:
    assert error.errno == errno.EBADF, error
else:
    raise AssertionError("rejected input descriptor leaked")
'''
        with tempfile.TemporaryDirectory(prefix="hia-retained-fifo-") as directory:
            path = Path(directory) / "input.json"
            path.write_bytes(b"{}")
            result = subprocess.run([sys.executable, "-B", "-c", script, str(path)],
                cwd=ROOT, capture_output=True, timeout=3)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual(result.stdout, b"")


class RetainedArm64SubjectsSourceTests(unittest.TestCase):
    def bundle(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-retained-metadata-")
        self.addCleanup(temporary.cleanup)
        return SyntheticSubjects(Path(temporary.name))

    def test_complete_synthetic22_consumes_raw_objects_without_native_images(self):
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        bundle = self.bundle()
        with patch.object(NativeHiaJsonImage, "__init__", side_effect=AssertionError("native mapping")):
            for target in TARGETS:
                actual = bundle.load(target)
                for row in bundle.value["subjects"]:
                    if row["target"] == target:
                        self.assertEqual(actual.object(row["name"]).object_bytes,
                            (bundle.root / row["object"]["path"]).read_bytes())
                self.assertFalse(actual.check()["native_images_mapped_here"])
                self.assertFalse(actual.check()["packet_bytes_independently_checked"])

    def test_manifest_pin_and_duplicate_JSON_keys_reject(self):
        # A separate reader call must refuse every selected-owner route before
        # manifest I/O, selected wire rendering or native Core admission.
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        clean = {key: value for key, value in os.environ.items()
                 if not (key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST"))}
        for kind, selected, intake, environment, message in (
            ("manifest", False, None,
             {"HEPTA_HIA_AGENT_BINARY64_FORMAT_MANIFEST": "/not-read/selected.json"},
             "native helper selections"),
            ("composition", True, None, {}, "native Core ARM64 composition"),
            ("raw-intake", False, object(), {}, "inside raw Core intake"),
        ):
            with self.subTest(kind=kind), \
                    patch.dict(os.environ, {**clean, **environment}, clear=True), \
                    patch("hepta.hia_native_helpers.core_arm64_composition_selected",
                          return_value=selected), \
                    patch("hepta.hia_native_helpers.current_core_json_intake",
                          return_value=intake), \
                    patch("tools.hia_arm64_scalar_subjects._read",
                          side_effect=AssertionError("manifest read")) as read, \
                    patch("hepta.hia_agent_store.wire",
                          side_effect=AssertionError("selected wire renderer")) as render, \
                    patch("hepta.hia_program.verify_program",
                          side_effect=AssertionError("Core validation")) as validate, \
                    patch.object(NativeHiaJsonImage, "__init__",
                          side_effect=AssertionError("native mapping")) as mapped:
                with self.assertRaisesRegex(ValueError, message):
                    RetainedScalarSubjects("/not-read/subjects.json", "0" * 64,
                        target=TARGETS[0], consumer_source={}, workload=[], fixtures={})
                read.assert_not_called()
                render.assert_not_called()
                validate.assert_not_called()
                mapped.assert_not_called()
        bundle = self.bundle()
        bundle.pin = "0" * 64
        with self.assertRaisesRegex(ValueError, "manifest SHA256"):
            bundle.load()
        raw = b'{"schema":"one","schema":"two"}\n'
        bundle.pin = bundle.put("subjects.json", raw)["sha256"]
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            bundle.load()

    def test_inventory_missing_duplicate_and_swapped_target_reject(self):
        for change in ("missing", "duplicate", "target"):
            with self.subTest(change=change):
                bundle = self.bundle()
                if change == "missing":
                    bundle.value["subjects"].pop()
                elif change == "duplicate":
                    bundle.value["subjects"][1] = deepcopy(bundle.value["subjects"][0])
                else:
                    bundle.value["subjects"][0]["target"] = TARGETS[1]
                bundle.refresh()
                with self.assertRaisesRegex(ValueError, "inventory"):
                    bundle.load()

    def test_supplied_object_and_case_bytes_are_not_recreated(self):
        for field in ("object", "cases"):
            with self.subTest(field=field):
                bundle = self.bundle()
                row = bundle.value["subjects"][0]
                ref = row[field]
                raw = (bundle.root / ref["path"]).read_bytes()
                changed = b"BAD!" + raw[4:] if field == "object" else b"[]\n"
                row[field] = bundle.put(ref["path"], changed)
                bundle.refresh()
                with self.assertRaises(ValueError):
                    bundle.load()

    def test_worker_request_and_original_import_link_must_match(self):
        for field in ("worker_request", "worker_report", "import_report", "build_receipt"):
            with self.subTest(field=field):
                bundle = self.bundle()
                row = bundle.value["subjects"][0]
                if field == "worker_request":
                    bundle.edit(row, field, lambda value: value["arguments"].update(request_key="changed"))
                elif field == "worker_report":
                    bundle.edit(row, field, lambda value: value.update(worker_sha256="9" * 64))
                elif field == "import_report":
                    bundle.edit(row, field, lambda value:
                                value["response"]["result"]["candidate"].update(sha256="9" * 64))
                else:
                    bundle.edit(row, field, lambda value: value["installation"].update(worker_sha256="9" * 64))
                    updated_sha = row[field]["sha256"]
                    bundle.edit(row, "worker_report", lambda value:
                        value["response"]["result"]["build_receipt"].update(sha256=updated_sha))
                bundle.refresh()
                with self.assertRaises(ValueError):
                    bundle.load()

    def test_raw_intake_absence_counts_and_different_owner_refuse(self):
        for change in ("absent", "counts", "owner"):
            with self.subTest(change=change):
                bundle = self.bundle()
                row = bundle.value["subjects"][0]
                def update(value):
                    if change == "absent":
                        value.pop("raw_core_intake_observation")
                    elif change == "counts":
                        value["raw_core_intake_observation"]["completed_owner_calls_by_role"]["json_decode_identity"] = 0
                    else:
                        value["raw_core_intake_observation"]["owner_binding"]["packet_identity"]["image_sha256"] = "0" * 64
                bundle.edit(row, "import_diagnostics", update)
                # The original report must track the edited raw artifact so
                # this control reaches the raw-intake binding, not a stale hash.
                new_sha = row["import_diagnostics"]["sha256"]
                bundle.edit(row, "import_report", lambda value:
                    value["response"]["result"]["diagnostics"].update(sha256=new_sha))
                bundle.refresh()
                with self.assertRaises(ValueError):
                    bundle.load()

    def test_original_failed_late_unknown_cleanup_is_not_accepted(self):
        for change in ("returncode", "late", "echild", "summary"):
            with self.subTest(change=change):
                bundle = self.bundle()
                owner = bundle.owner_docs[TARGETS[0]]
                if change == "returncode":
                    owner["returncode"] = 1
                elif change == "late":
                    owner["exit_observed_before_deadline"] = False
                elif change == "echild":
                    owner["cleanup"]["observed_echild"] = False
                else:
                    bundle.summaries[TARGETS[0]]["status"] = "UNKNOWN"
                bundle.refresh()
                with self.assertRaises(ValueError):
                    bundle.load()

    def test_raw_custody_parent_escape_unlisted_and_late_change_reject(self):
        bundle = self.bundle()
        actual = bundle.load()
        path = bundle.root / bundle.value["subjects"][0]["object"]["path"]
        path.write_bytes(path.read_bytes() + b"\0")
        with self.assertRaises(ValueError):
            actual.check()
        for change in ("escape", "unlisted", "symlink", "hardlink", "writable"):
            with self.subTest(change=change):
                bundle = self.bundle()
                ref = bundle.value["subjects"][0]["object"]
                path = bundle.root / ref["path"]
                if change == "escape":
                    ref["path"] = "../outside.o"
                    bundle.refresh()
                elif change == "unlisted":
                    bundle.put("not-declared.txt", b"extra")
                elif change == "symlink":
                    raw = path.read_bytes(); path.unlink()
                    other = bundle.root / "outside-copy.o"; other.write_bytes(raw)
                    path.symlink_to(other)
                elif change == "hardlink":
                    os.link(path, bundle.root / "extra-link.o")
                else:
                    path.chmod(0o622)
                with self.assertRaises(ValueError):
                    bundle.load()


if __name__ == "__main__":
    unittest.main()
