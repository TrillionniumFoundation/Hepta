"""Refusals for the explicit current-source generation installation boundary."""
from __future__ import annotations
import argparse
import json
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import struct
import sys
import tempfile
import unittest
from unittest import mock
import venv
from hepta import hia_module_compiler_v9_generation_producer as policy
from hepta.hia_program_selfhost import SelfhostBuildRejected
from experiments.hia_compiler_modules_v9_generations import run as generation
from experiments.hia_compiler_modules_v9_generations import build_installation as builder


class GenerationInstallationBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name).resolve()

    def checkout(self, name="source"):
        root = self.folder / name
        root.mkdir()
        env = {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C",
               "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null"}
        def git(*args):
            return subprocess.check_output(["git", "-C", str(root), *args], env=env,
                                           stderr=subprocess.DEVNULL, text=True).strip()
        git("init", "-q")
        git("config", "user.name", "Generation boundary fixture")
        git("config", "user.email", "generation-fixture@example.invalid")
        (root / "source.py").write_text("value = 1\n")
        git("add", "source.py")
        git("commit", "-q", "-m", "original source")
        identity = {"root": str(root), "head": git("rev-parse", "HEAD"),
                    "tree": git("rev-parse", "HEAD^{tree}"), "status": ""}
        return root, identity, git

    def arguments(self, head="a" * 40):
        original = self.folder / "generation"
        original.mkdir(exist_ok=True)
        m0 = self.folder / "m0"
        m0.mkdir(exist_ok=True)
        manifest = m0 / "module-manifest.json"
        manifest.write_text("{}\n")
        return argparse.Namespace(expected_head=head, expected_generation_inputs_sha256="b" * 64,
            expected_generation_result_sha256="c" * 64, module_manifest_sha256="d" * 64,
            generation_root=original, module_manifest=manifest, output=self.folder / "new-installation")

    def test_clean_exact_original_checkout_is_accepted(self):
        root, identity, _git = self.checkout()
        policy.require_checkout(identity, root=root)

    def test_expected_head_requires_exact_lowercase_hex_before_output_creation(self):
        for head in (None, True, "", "A" * 40, "a" * 39, "a" * 41, "g" * 40):
            with self.subTest(head=head):
                args = self.arguments(head)
                with self.assertRaisesRegex(SelfhostBuildRejected, "expected-head"):
                    builder.validate_arguments(args)
                self.assertFalse(args.output.exists())

    def test_driver_rejects_wrong_expected_head(self):
        root, identity, _git = self.checkout()
        wrong = ("a" if identity["head"][0] != "a" else "b") + identity["head"][1:]
        with self.assertRaisesRegex(ValueError, "frozen source HEAD"):
            generation.git_identity(root, clean=True, expected_head=wrong)

    def test_selector_rejects_same_files_and_tree_at_a_different_head(self):
        root, identity, git = self.checkout()
        before = (root / "source.py").read_bytes()
        git("commit", "--allow-empty", "-q", "-m", "same source different commit")
        self.assertEqual(git("rev-parse", "HEAD^{tree}"), identity["tree"])
        self.assertEqual((root / "source.py").read_bytes(), before)
        self.assertNotEqual(git("rev-parse", "HEAD"), identity["head"])
        with self.assertRaisesRegex(SelfhostBuildRejected, "HEAD/tree/source"):
            policy.require_checkout(identity, root=root)

    def test_identical_checkout_cannot_replace_its_original_root(self):
        root, identity, _git = self.checkout()
        other = self.folder / "copy"
        subprocess.run(["git", "clone", "-q", "--no-hardlinks", str(root), str(other)],
                       env={"PATH": "/usr/bin:/bin", "LANG": "C"}, check=True)
        self.assertEqual((root / "source.py").read_bytes(), (other / "source.py").read_bytes())
        with self.assertRaisesRegex(SelfhostBuildRejected, "original root"):
            policy.require_checkout(identity, root=other)

    def test_dirty_checkout_is_not_current_source_evidence(self):
        root, identity, _git = self.checkout()
        (root / "source.py").write_text("value = 2\n")
        with self.assertRaisesRegex(SelfhostBuildRejected, "HEAD/tree/source"):
            policy.require_checkout(identity, root=root)

    def test_selector_head_and_tree_shapes_are_closed(self):
        root, identity, _git = self.checkout()
        for field in ("head", "tree"):
            for invalid in (None, True, 0, "A" * 40, "a" * 64):
                with self.subTest(field=field, value=invalid):
                    changed = dict(identity)
                    changed[field] = invalid
                    with self.assertRaises(SelfhostBuildRejected):
                        policy.require_checkout(changed, root=root)

    def test_selector_builder_and_driver_source_changes_are_each_refused(self):
        names = ("hepta/hia_module_compiler_v9_generation_producer.py",
                 "experiments/hia_compiler_modules_v9_generations/build_installation.py",
                 "experiments/hia_compiler_modules_v9_generations/run.py")
        paths = []
        for name in names:
            path = self.folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"source = 'A'\n")
            path.chmod(0o600)
            paths.append(path)
        for changed in paths:
            with self.subTest(source=changed.name):
                snapshots = [(policy.module._read(path, 1024), 1024) for path in paths]
                policy.check_snapshots(snapshots)
                old = changed.stat()
                changed.write_bytes(b"source = 'B'\n")
                os.utime(changed, ns=(old.st_atime_ns, old.st_mtime_ns))
                with self.assertRaisesRegex(SelfhostBuildRejected, "source or artifact changed"):
                    policy.check_snapshots(snapshots)
                changed.write_bytes(b"source = 'A'\n")

    def test_same_bytes_source_replacement_does_not_restore_custody(self):
        path = self.folder / "driver.py"
        path.write_bytes(b"source = 1\n")
        original = policy.module._read(path, 1024)
        replacement = self.folder / "replacement.py"
        replacement.write_bytes(original.raw)
        os.replace(replacement, path)
        self.assertEqual(sha256(path.read_bytes()).digest(), sha256(original.raw).digest())
        with self.assertRaisesRegex(SelfhostBuildRejected, "source or artifact changed"):
            policy.check_snapshots([(original, 1024)])

    def test_installation_output_cannot_be_inside_original_generation(self):
        args = self.arguments()
        args.output = args.generation_root / "ignored"
        with self.assertRaisesRegex(SelfhostBuildRejected, "outside original generation"):
            builder.validate_arguments(args)
        self.assertFalse(args.output.exists())

    def test_installation_output_cannot_contain_original_generation(self):
        args = self.arguments()
        args.output = self.folder
        with self.assertRaisesRegex(SelfhostBuildRejected, "outside original generation"):
            builder.validate_arguments(args)

    def test_staging_manifest_is_never_selectable(self):
        folder = self.folder / ".installation-files-staging"
        folder.mkdir()
        path = folder / policy.MANIFEST_NAME
        path.write_bytes(b"{}\n")
        with self.assertRaisesRegex(SelfhostBuildRejected, "completed atomic installation"):
            policy.ModuleV9GenerationSelection(path, sha256(path.read_bytes()).hexdigest())

    def test_retired_publication_has_no_selectable_manifest_path(self):
        folder = self.folder / "installation-files"
        folder.mkdir()
        (folder / policy.MANIFEST_NAME).write_bytes(b"{}\n")
        builder.retire_publication(self.folder)
        self.assertFalse(folder.exists())
        path = self.folder / ".installation-files-rejected" / policy.MANIFEST_NAME
        self.assertTrue(path.is_file())
        with self.assertRaisesRegex(SelfhostBuildRejected, "completed atomic installation"):
            policy.ModuleV9GenerationSelection(path, sha256(path.read_bytes()).hexdigest())

    def test_shared_fresh_m0_source_roster_includes_generation_implementation(self):
        names = set(policy.module.source_paths())
        self.assertTrue(set(policy.SOURCE_EXTRA) <= names)
        self.assertIn("hepta/hia_module_compiler_v9_generation_producer.py", names)

    def test_every_module_and_installation_row_is_bound_to_its_original_owner_window(self):
        owner = {"started_ns": 100, "deadline_ns": 1000}
        for count in (10, 16):
            rows = [{"native_started_ns": 200 + i, "native_finished_ns": 300 + i} for i in range(count)]
            policy.check_call_intervals(rows, owner)
            for index in range(count):
                changed = [dict(row) for row in rows]
                changed[index]["native_finished_ns"] = owner["deadline_ns"]
                with self.subTest(count=count, row=index):
                    with self.assertRaisesRegex(SelfhostBuildRejected, "outside its original owner budget"):
                        policy.check_call_intervals(changed, owner)

    def test_missing_boolean_reversed_and_pre_owner_windows_are_refused(self):
        owner = {"started_ns": 100, "deadline_ns": 1000}
        for row in (None, True, "row", {}, {"native_started_ns": True, "native_finished_ns": 200},
                    {"native_started_ns": 200, "native_finished_ns": True},
                    {"native_started_ns": 200, "native_finished_ns": 199},
                    {"native_started_ns": 99, "native_finished_ns": 200},
                    {"native_started_ns": 200, "native_finished_ns": 1001}):
            with self.subTest(row=row):
                with self.assertRaisesRegex(SelfhostBuildRejected, "outside its original owner budget"):
                    policy.check_call_intervals([row], owner)

    def test_interval_observer_does_not_overwrite_preexisting_observation_fields(self):
        row = {"name": "actual-owner-call", "core_u32": 17}
        builder.observe_native_interval(row, 120, 121)
        self.assertEqual(row["name"], "actual-owner-call")
        self.assertEqual(row["core_u32"], 17)
        self.assertEqual((row["native_started_ns"], row["native_finished_ns"]), (120, 121))
        with self.assertRaisesRegex(SelfhostBuildRejected, "fresh actual"):
            builder.observe_native_interval(row, 130, 131)

    def test_paired_manifest_basename_survives_atomic_directory_rename(self):
        # This closed-header byte fixture is never executed. Only path/byte
        # admission through the original manifest_value and _Selection is tested.
        staging = self.folder / ".installation-files-staging"
        staging.mkdir()
        image = bytearray(177)
        image[:16] = b"\x7fELF\x02\x01\x01" + bytes(9)
        struct.pack_into("<HHIQQQIHHHHHH", image, 16, 2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
        struct.pack_into("<IIQQQQQQ", image, 64, 1, 5, 0, 0x400000, 0x400000, len(image), len(image), 4096)
        struct.pack_into("<IIQQQQQQ", image, 120, 0x6474e551, 6, 0, 0, 0, 0, 0, 16)
        image[176] = 0xcc
        executable = staging / "hia-core-json"
        executable.write_bytes(image)
        sources = {name: sha256((policy.ROOT / name).read_bytes()).hexdigest()
                   for name in policy.module.LEGACY_SOURCES}
        value = policy.manifest_value(executable, compiler_sha256="a" * 64, frontend_sha256="b" * 64,
            packer_sha256="c" * 64, source_sha256=sources, cold_report_sha256=None)
        self.assertEqual(value["executable_path"], "hia-core-json")
        raw = policy.wire(value)
        (staging / "compiler-manifest.json").write_bytes(raw)
        before = policy._Selection(staging / "compiler-manifest.json", sha256(raw).hexdigest())
        published = self.folder / "installation-files"
        os.rename(staging, published)
        after = policy._Selection(published / "compiler-manifest.json", sha256(raw).hexdigest())
        self.assertEqual(after.executable, before.executable)
        self.assertEqual(after.value, before.value)

    def test_original_product_capacities_are_bounded_before_tail_hashing(self):
        for role, out, work in (("object", policy.LIMIT, policy.LIMIT),
                                ("linker", 8 << 20, 16 << 20)):
            policy.check_product_capacities({"output_bytes": out, "workspace_bytes": work}, role)
            for changed in ({"output_bytes": 1 << 62, "workspace_bytes": work},
                            {"output_bytes": True, "workspace_bytes": work},
                            {"output_bytes": out, "workspace_bytes": work + 1}):
                with self.subTest(role=role, capacities=changed):
                    with self.assertRaisesRegex(SelfhostBuildRejected, "allocation capacities"):
                        policy.check_product_capacities(changed, role)


    def implementation_fixture(self):
        from experiments.hia_compiler_modules_v5_workspace.owner_selection import capture_file
        path = self.folder / "implementation.py"
        path.write_bytes(b"value = 'stable'\n")
        path.chmod(0o600)
        return path, generation.file_pin(capture_file(path, policy.LIMIT))

    def test_original_generation_implementation_pin_round_trips(self):
        path, pin = self.implementation_fixture()
        self.assertEqual(len(pin["identity"]), 9)
        self.assertEqual(pin["identity"][4], path.stat().st_gid)
        self.assertEqual(policy.check_implementation_pin(path, pin), path.read_bytes())

    def test_original_generation_pin_rejects_legacy_eight_field_identity(self):
        path, pin = self.implementation_fixture()
        legacy = policy.module._read(path, policy.LIMIT)
        self.assertEqual(len(legacy.identity), 8)
        changed = {**pin, "identity": list(legacy.identity)}
        with self.assertRaisesRegex(SelfhostBuildRejected, "artifact pin differs"):
            policy.check_implementation_pin(path, changed)

    def test_original_generation_pin_rejects_every_custody_field_change(self):
        path, pin = self.implementation_fixture()
        fields = ("dev", "ino", "mode", "uid", "gid", "nlink", "size", "mtime_ns", "ctime_ns")
        for index, field in enumerate(fields):
            changed = {**pin, "identity": list(pin["identity"])}
            changed["identity"][index] += 1
            with self.subTest(field=field):
                with self.assertRaises(SelfhostBuildRejected):
                    policy.check_implementation_pin(path, changed)

    def test_original_generation_pin_rejects_byte_equal_inode_replacement(self):
        path, pin = self.implementation_fixture()
        raw = path.read_bytes()
        replacement = self.folder / "replacement.py"
        replacement.write_bytes(raw)
        replacement.chmod(0o600)
        os.replace(replacement, path)
        self.assertEqual(path.read_bytes(), raw)
        self.assertNotEqual(path.stat().st_ino, pin["identity"][1])
        with self.assertRaisesRegex(SelfhostBuildRejected, "source custody changed"):
            policy.check_implementation_pin(path, pin)



    def test_owned_git_queries_preserve_full_status_under_native_limits(self):
        root, _initial, git = self.checkout()
        inventory = root / "tracked"
        inventory.mkdir()
        for index in range(4000):
            (inventory / ("%04d.txt" % index)).write_bytes(b"tracked source\n")
        git("add", "tracked")
        git("commit", "-q", "-m", "bounded Git inventory")
        identity = {"root": str(root), "head": git("rev-parse", "HEAD"),
                    "tree": git("rev-parse", "HEAD^{tree}"), "status": ""}
        config = (root / ".git/config").read_bytes()
        code = r"""import json, pathlib, resource, subprocess, sys
sys.path.insert(0, sys.argv[1])
from hepta import hia_module_compiler_v9_generation_producer as policy
from hepta.hia_program_selfhost import SelfhostBuildRejected
from experiments.hia_compiler_modules_v9_generations import run as generation
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
root = pathlib.Path(sys.argv[2])
expected = json.loads(sys.argv[3])
observed = generation.git_identity(root)
def refused(function, error):
    try:
        function()
    except error:
        return True
    return False
if observed["status"]:
    assert refused(lambda: generation.git_identity(root, clean=True, expected_head=expected["head"]), ValueError)
    assert refused(lambda: policy.require_checkout(expected, root=root), SelfhostBuildRejected)
else:
    assert generation.git_identity(root, clean=True, expected_head=expected["head"]) == expected
    policy.require_checkout(expected, root=root)
wrong_head = ("0" if expected["head"][0] != "0" else "1") + expected["head"][1:]
wrong_tree = ("0" if expected["tree"][0] != "0" else "1") + expected["tree"][1:]
assert refused(lambda: generation.git_identity(root, clean=True, expected_head=wrong_head), ValueError)
assert refused(lambda: policy.require_checkout({**expected, "head": wrong_head}, root=root), SelfhostBuildRejected)
assert refused(lambda: policy.require_checkout({**expected, "tree": wrong_tree}, root=root), SelfhostBuildRejected)
raw = subprocess.check_output(["git", "-c", "core.preloadIndex=false", "-C", str(root),
                               "status", "--porcelain=v1"], env=generation.CLEAN_ENV).decode()
limits = {name: resource.getrlimit(getattr(resource, name)) for name in
          ("RLIMIT_CORE", "RLIMIT_CPU", "RLIMIT_AS", "RLIMIT_STACK")}
print(json.dumps({"identity": observed, "raw_porcelain": raw, "limits": limits,
                  "wrong_head_and_tree_refused": True}))
"""
        env = {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C",
               "PYTHONDONTWRITEBYTECODE": "1"}
        for dirty in (False, True):
            if dirty:
                (root / "source.py").write_text("value = 2\n")
                (root / "untracked-control.txt").write_bytes(b"new input\n")
            reference = subprocess.check_output(
                ["git", "-C", str(root), "status", "--porcelain=v1"], env=env).decode()
            result = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", code,
                str(policy.ROOT), str(root), json.dumps(identity)], env=env, cwd=self.folder,
                capture_output=True, text=True, timeout=20)
            with self.subTest(dirty=dirty):
                self.assertEqual(result.returncode, 0, result.stderr)
                value = json.loads(result.stdout)
                self.assertEqual(value["identity"], {**identity, "status": reference.strip()})
                self.assertEqual(value["raw_porcelain"], reference)
                self.assertEqual(bool(reference), dirty)
                self.assertTrue(value["wrong_head_and_tree_refused"])
                self.assertEqual(value["limits"], {"RLIMIT_CORE": [0, 0], "RLIMIT_CPU": [10, 10],
                    "RLIMIT_AS": [256 << 20, 256 << 20], "RLIMIT_STACK": [8 << 20, 8 << 20]})
                self.assertEqual((root / ".git/config").read_bytes(), config)




    def test_real_worker_observer_entry_checks_mode_and_schema_dependency_before_dispatch(self):
        installed = self.folder / "selected" / "installation-files"
        installed.mkdir(parents=True)
        manifest = installed / policy.MANIFEST_NAME
        raw = b"{}\n"
        manifest.write_bytes(raw)
        manifest.chmod(0o600)
        observer = policy.ROOT / "experiments/hia_compiler_modules_v9_generations/run_worker_qualification.py"
        env = {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C",
               "PYTHONDONTWRITEBYTECODE": "1"}
        def invoke(python, flags, label, extra_env=None):
            output = self.folder / label
            process = subprocess.run([str(python), *flags, str(observer),
                "--manifest", str(manifest), "--manifest-sha256", sha256(raw).hexdigest(),
                "--output", str(output)], cwd=self.folder, env={**env, **(extra_env or {})},
                capture_output=True, text=True, timeout=20)
            self.assertNotEqual(process.returncode, 0)
            return process, output
        # The actual configured dependency is imported before the deliberately
        # invalid installation reaches the ordinary selector. No image or
        # successful Worker observation is fabricated by this entry control.
        process, output = invoke(sys.executable, ["-I", "-B"], "normal-site")
        self.assertIn("closed explicit M3 development installation required", process.stderr)
        self.assertEqual(sorted(p.name for p in output.iterdir()), ["inputs"])
        self.assertEqual(list((output / "inputs").iterdir()), [])
        empty = self.folder / "empty-observer-venv"
        venv.EnvBuilder(with_pip=False, symlinks=True).create(empty)
        cases = (
            (sys.executable, ["-B"], "not-isolated", {}, "isolated normal-site no-bytecode observer"),
            (sys.executable, ["-I", "-S", "-B"], "no-site", {}, "isolated normal-site no-bytecode observer"),
            (sys.executable, ["-I", "-B"], "ambient", {"HIA_OBSERVER_CONTROL": "refuse"},
             "isolated normal-site no-bytecode observer"),
            (empty / "bin/python", ["-I", "-B"], "missing-jsonschema", {},
             "jsonschema Draft202012Validator and its dependencies are required before any worker dispatch"),
        )
        for python, flags, label, extra_env, error in cases:
            with self.subTest(label=label):
                process, output = invoke(python, flags, label, extra_env)
                self.assertIn(error, process.stderr)
                self.assertFalse(output.exists())


class GenerationSourceCaptureTests(unittest.TestCase):
    """Real-file captures with a small, explicit source inventory.

    The inventory and compiler-source pin select the fixture. File reads,
    snapshots, directory traversal, metadata and final rechecks stay real.
    """

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name).resolve()
        self.contents = {
            "examples/hia_bootstrap/selfhost.hepta": b"fixture compiler\n",
            "tools/driver.py": b"value = 'A'\n",
        }
        roles = {}
        for role, (name, _source_sha, image_sha, size) in policy.module.OWNER_ROLES.items():
            raw = ("fixture " + role + "\n").encode()
            self.contents[name] = raw
            roles[role] = (name, sha256(raw).hexdigest(), image_sha, size)
        for name, raw in self.contents.items():
            path = self.folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o600)
        self.names = tuple(sorted(self.contents))
        self.enterContext(mock.patch.object(policy, "ROOT", self.folder))
        self.enterContext(mock.patch.object(policy.module, "ROOT", self.folder))
        self.enterContext(mock.patch.object(policy.module, "SOURCE_SHA",
            sha256(self.contents["examples/hia_bootstrap/selfhost.hepta"]).hexdigest()))
        self.enterContext(mock.patch.object(policy.module, "OWNER_ROLES", roles))
        self.paths = self.enterContext(mock.patch.object(policy.module, "source_paths",
                                                       return_value=self.names))
        self.enterContext(mock.patch.object(policy, "SOURCE_EXTRA", ("tools/driver.py",)))

    def expected_wire(self, contents=None):
        files = self.contents if contents is None else contents
        value = {"schema": policy.SOURCE_SCHEMA, "files": {
            name: {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
            for name, raw in files.items()}}
        return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()

    def after_base_capture(self, action):
        capture = policy.module.capture_sources

        def invoke():
            result = capture()
            action()
            return result

        return mock.patch.object(policy.module, "capture_sources", side_effect=invoke)

    def test_stable_source_map_keeps_exact_original_wire_and_final_full_reads(self):
        original_read = policy.module._read
        with mock.patch.object(policy.module, "_read", wraps=original_read) as reads:
            raw, snapshots = policy.capture_sources()
        self.assertEqual(raw, self.expected_wire())
        self.assertEqual(tuple(item.path.relative_to(self.folder).as_posix()
                               for item in snapshots), self.names)
        self.assertEqual(tuple(item.raw for item in snapshots),
                         tuple(self.contents[name] for name in self.names))
        # The base takes and rechecks each real snapshot. The generation then
        # performs its own final full read, without a redundant middle capture.
        self.assertEqual([call.args[0].relative_to(self.folder).as_posix()
                          for call in reads.call_args_list], list(self.names) * 3)
        self.assertTrue(all(call.args[1] == policy.module.SOURCE_FILE_LIMIT
                            for call in reads.call_args_list))

    def test_true_extra_source_is_captured_and_rechecked_with_the_same_bound(self):
        name = "tools/new-driver.py"
        path = self.folder / name
        raw = b"new source\n"
        path.write_bytes(raw)
        path.chmod(0o600)
        original_read = policy.module._read
        with (mock.patch.object(policy, "SOURCE_EXTRA", ("tools/driver.py", name)),
              mock.patch.object(policy.module, "_read", wraps=original_read) as reads):
            encoded, snapshots = policy.capture_sources()
        self.assertEqual(encoded, self.expected_wire({**self.contents, name: raw}))
        self.assertEqual(tuple(item.path.relative_to(self.folder).as_posix()
                               for item in snapshots), tuple(sorted((*self.names, name))))
        calls = [call.args[0].relative_to(self.folder).as_posix()
                 for call in reads.call_args_list]
        for base in self.names:
            self.assertEqual(calls.count(base), 3)
        self.assertEqual(calls.count(name), 2)
        self.assertTrue(all(call.args[1] == policy.module.SOURCE_FILE_LIMIT
                            for call in reads.call_args_list))

    def test_content_change_after_base_capture_is_refused_even_with_restored_mtime(self):
        path = self.folder / "tools/driver.py"

        def change():
            before = path.stat()
            path.write_bytes(b"value = 'B'\n")
            os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))

        with self.after_base_capture(change):
            with self.assertRaisesRegex(SelfhostBuildRejected, "source changed during capture"):
                policy.capture_sources()

    def test_equal_bytes_inode_replacement_after_base_capture_is_refused(self):
        path = self.folder / "tools/driver.py"

        def change():
            before = path.stat()
            replacement = self.folder / "replacement"
            replacement.write_bytes(path.read_bytes())
            replacement.chmod(0o600)
            os.utime(replacement, ns=(before.st_atime_ns, before.st_mtime_ns))
            os.replace(replacement, path)
            self.assertNotEqual(path.stat().st_ino, before.st_ino)

        with self.after_base_capture(change):
            with self.assertRaisesRegex(SelfhostBuildRejected, "source changed during capture"):
                policy.capture_sources()

    def test_metadata_change_after_base_capture_is_refused(self):
        path = self.folder / "tools/driver.py"
        with self.after_base_capture(lambda: path.chmod(0o400)):
            with self.assertRaisesRegex(SelfhostBuildRejected, "source changed during capture"):
                policy.capture_sources()

    def test_symlink_substitution_after_base_capture_is_refused(self):
        path = self.folder / "tools/driver.py"

        def change():
            target = self.folder / "replacement"
            target.write_bytes(path.read_bytes())
            target.chmod(0o600)
            path.unlink()
            path.symlink_to(target)

        with self.after_base_capture(change):
            with self.assertRaises((SelfhostBuildRejected, OSError)):
                policy.capture_sources()

    def test_final_full_read_refuses_base_content_change_after_map_encoding(self):
        path = self.folder / "tools/driver.py"
        encode = policy.wire

        def change(value):
            raw = encode(value)
            path.write_bytes(b"value = 'B'\n")
            return raw

        with mock.patch.object(policy, "wire", side_effect=change):
            with self.assertRaisesRegex(SelfhostBuildRejected, "source changed during capture"):
                policy.capture_sources()

    def test_final_full_read_refuses_extra_change_after_map_encoding(self):
        name = "tools/new-driver.py"
        path = self.folder / name
        path.write_bytes(b"original extra\n")
        path.chmod(0o600)
        encode = policy.wire

        def change(value):
            raw = encode(value)
            path.write_bytes(b"modified extra\n")
            return raw

        with (mock.patch.object(policy, "SOURCE_EXTRA", (name,)),
              mock.patch.object(policy, "wire", side_effect=change)):
            with self.assertRaisesRegex(SelfhostBuildRejected, "source changed during capture"):
                policy.capture_sources()

    def test_a_later_capture_reads_fresh_physical_bytes(self):
        before, snapshots_before = policy.capture_sources()
        path = self.folder / "tools/driver.py"
        changed = b"value = 'B'\n"
        path.write_bytes(changed)
        after, snapshots_after = policy.capture_sources()
        self.assertEqual(before, self.expected_wire())
        self.assertEqual(after, self.expected_wire({**self.contents, "tools/driver.py": changed}))
        self.assertNotEqual(before, after)
        before_driver = next(item for item in snapshots_before if item.path == path)
        after_driver = next(item for item in snapshots_after if item.path == path)
        self.assertEqual(before_driver.raw, self.contents["tools/driver.py"])
        self.assertEqual(after_driver.raw, changed)
        self.assertIsNot(before_driver, after_driver)

    def test_base_compiler_and_all_owner_source_pins_are_still_enforced(self):
        names = ("examples/hia_bootstrap/selfhost.hepta",
                 *(row[0] for row in policy.module.OWNER_ROLES.values()))
        for name in names:
            path = self.folder / name
            with self.subTest(source=name):
                path.write_bytes(b"different compiler source\n")
                try:
                    with self.assertRaises(SelfhostBuildRejected):
                        policy.capture_sources()
                finally:
                    path.write_bytes(self.contents[name])

    def test_original_module_inventory_change_is_still_refused(self):
        self.paths.side_effect = (self.names, (*self.names, "tools/new-driver.py"))
        with self.assertRaisesRegex(SelfhostBuildRejected, "source inventory changed"):
            policy.capture_sources()

    def test_source_map_size_limit_keeps_its_exact_inclusive_boundary(self):
        expected = self.expected_wire()
        with mock.patch.object(policy, "LIMIT", len(expected)):
            self.assertEqual(policy.capture_sources()[0], expected)
        with mock.patch.object(policy, "LIMIT", len(expected) - 1):
            with self.assertRaisesRegex(SelfhostBuildRejected, "source map exceeds"):
                policy.capture_sources()

    def test_extra_source_size_and_regular_file_policy_are_not_bypassed(self):
        name = "tools/new-driver.py"
        path = self.folder / name
        with (mock.patch.object(policy, "SOURCE_EXTRA", (name,)),
              mock.patch.object(policy.module, "SOURCE_FILE_LIMIT", 64)):
            for data in (b"", b"X" * 65):
                with self.subTest(length=len(data)):
                    path.write_bytes(data)
                    path.chmod(0o600)
                    with self.assertRaisesRegex(SelfhostBuildRejected, "bounded regular file"):
                        policy.capture_sources()
            path.write_bytes(b"safe extra\n")
            path.chmod(0o620)
            with self.assertRaisesRegex(SelfhostBuildRejected, "bounded regular file"):
                policy.capture_sources()



if __name__ == "__main__":
    unittest.main()
