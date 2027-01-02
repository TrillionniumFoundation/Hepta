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




    @staticmethod
    def git_state(root):
        """Complete private fixture Git bytes and native metadata, without atime."""
        fields = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
                  "st_size", "st_mtime_ns", "st_ctime_ns")
        git = root / ".git"
        paths = [git] + sorted(git.rglob("*"))
        result = {}
        for path in paths:
            info = path.lstat()
            result[path.relative_to(git).as_posix()] = {
                "physical": tuple(getattr(info, field) for field in fields),
                "bytes": path.read_bytes() if path.is_file() else None}
        return result

    def test_selector_read_only_git_preserves_complete_fixture_metadata(self):
        root, identity, git = self.checkout()
        git("status", "--porcelain=v1")
        source = root / "source.py"
        info = source.stat()
        os.utime(source, ns=(info.st_atime_ns, info.st_mtime_ns - 2_000_000_000))
        before = self.git_state(root)
        policy.require_checkout(identity, root=root)
        self.assertEqual(self.git_state(root), before)
        self.assertEqual(source.read_bytes(), b"value = 1\n")

    def test_selector_forces_no_optional_locks_without_inheriting_git_overrides(self):
        from unittest.mock import patch
        root, identity, git = self.checkout()
        git("status", "--porcelain=v1")
        before = self.git_state(root)
        real = subprocess.check_output
        calls = []
        foreign = self.folder / "foreign-index"
        def observed(argv, **kwargs):
            calls.append((list(argv), dict(kwargs["env"])))
            return real(argv, **kwargs)
        with (patch.dict(os.environ, {"GIT_OPTIONAL_LOCKS": "1", "GIT_INDEX_FILE": str(foreign)}),
              patch.object(policy.subprocess, "check_output", side_effect=observed)):
            policy.require_checkout(identity, root=root)
        self.assertEqual([argv[5:] for argv, _env in calls],
                         [["rev-parse", "HEAD"], ["rev-parse", "HEAD^{tree}"],
                          ["status", "--porcelain=v1"]])
        self.assertTrue(all(env == {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C",
                                    "GIT_OPTIONAL_LOCKS": "0"} for _argv, env in calls))
        self.assertFalse(foreign.exists())
        self.assertEqual(self.git_state(root), before)

    def test_selector_still_rejects_dirty_source_without_refreshing_git(self):
        root, identity, git = self.checkout()
        git("status", "--porcelain=v1")
        (root / "source.py").write_text("value = 2\n")
        before = self.git_state(root)
        with self.assertRaisesRegex(SelfhostBuildRejected, "HEAD/tree/source"):
            policy.require_checkout(identity, root=root)
        self.assertEqual(self.git_state(root), before)



    def test_generation_driver_read_only_identity_preserves_stale_private_git(self):
        from unittest.mock import patch
        root, identity, git = self.checkout()
        git("status", "--porcelain=v1")
        source = root / "source.py"
        info = source.stat()
        os.utime(source, ns=(info.st_atime_ns, info.st_mtime_ns - 2_000_000_000))
        before = self.git_state(root)
        original_env = dict(generation.CLEAN_ENV)
        self.assertNotIn("GIT_OPTIONAL_LOCKS", original_env)
        real = subprocess.check_output
        calls = []
        foreign = self.folder / "foreign-index"
        def observed(argv, **kwargs):
            calls.append((list(argv), dict(kwargs["env"])))
            return real(argv, **kwargs)
        with (patch.dict(os.environ, {"GIT_OPTIONAL_LOCKS": "1", "GIT_INDEX_FILE": str(foreign)}),
              patch.object(generation.subprocess, "check_output", side_effect=observed)):
            self.assertEqual(generation.git_identity(root, clean=True,
                             expected_head=identity["head"]), identity)
        self.assertEqual([argv for argv, _env in calls],
            [["git", "-c", "core.preloadIndex=false", "-C", str(root), *args]
             for args in (("rev-parse", "HEAD"), ("rev-parse", "HEAD^{tree}"),
                          ("status", "--porcelain=v1"))])
        self.assertTrue(all(env == {**original_env, "GIT_OPTIONAL_LOCKS": "0"}
                            for _argv, env in calls))
        self.assertEqual(generation.CLEAN_ENV, original_env)
        self.assertFalse(foreign.exists())
        self.assertEqual(self.git_state(root), before)
        self.assertEqual(source.read_bytes(), b"value = 1\n")

    def test_generation_driver_ordinary_git_is_local_and_keeps_promisor_refusal(self):
        from unittest.mock import patch
        root, _identity, git = self.checkout()
        original_env = dict(generation.CLEAN_ENV)
        self.assertNotIn("GIT_OPTIONAL_LOCKS", original_env)
        real = subprocess.run
        calls = []
        def observed(argv, **kwargs):
            calls.append((list(argv), dict(kwargs["env"])))
            return real(argv, **kwargs)
        before = self.git_state(root)
        with (patch.dict(os.environ, {"GIT_OPTIONAL_LOCKS": "1",
                                      "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "remote.fake.promisor",
                                      "GIT_CONFIG_VALUE_0": "true"}),
              patch.object(generation.subprocess, "run", side_effect=observed)):
            generation.ordinary_git(root)
        self.assertEqual(self.git_state(root), before)
        git("config", "remote.origin.promisor", "true")
        refused = self.git_state(root)
        with patch.object(generation.subprocess, "run", side_effect=observed):
            with self.assertRaisesRegex(ValueError, "normal non-promisor baseline"):
                generation.ordinary_git(root)
        self.assertEqual(self.git_state(root), refused)
        self.assertEqual([argv for argv, _env in calls],
            [["git", "-C", str(root), "config", "--get-regexp", "remote.*.promisor"]] * 2)
        self.assertTrue(all(env == {**original_env, "GIT_OPTIONAL_LOCKS": "0"}
                            for _argv, env in calls))
        self.assertEqual(generation.CLEAN_ENV, original_env)


class CurrentModuleBundleBoundaryTests(unittest.TestCase):
    """Finite orchestration controls; fixtures never map or execute an image."""

    def setUp(self):
        from unittest import mock
        from tools import build_hia_current_module_bundle as bundle
        self.mock, self.bundle = mock, bundle
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name).resolve()
        self.checkout = {"root": str(bundle.ROOT), "head": "a" * 40,
                         "tree": "b" * 40, "status": ""}
        self.profiles = bundle.current_module_profiles()

    def arguments(self):
        return argparse.Namespace(profile=[], all_profiles=True, expected_head="a" * 40,
            cold_report=self.folder / "cold.json", cold_report_sha256="c" * 64,
            output=self.folder / "bundle")

    def dependencies(self, output):
        values = {}
        names = {"m0": "module-manifest.json", "m3": "module-generation-manifest.json",
                 "m3-core": "module-generation-core-manifest.json"}
        for index, (stage, name) in enumerate(names.items(), 1):
            values[stage] = {"manifest": str(output / "builds" / stage / "installation-files" / name),
                             "manifest_sha256": str(index) * 64}
        values["generations"] = {"inputs_sha256": "4" * 64, "result_sha256": "5" * 64}
        return values

    def selected(self, sha="d" * 64):
        selected = self.mock.Mock()
        selected.sha256 = sha
        selected.proof = {"head": self.checkout["head"], "source_checkout": dict(self.checkout)}
        selected.checkout = dict(self.checkout)
        selected.identity.return_value = {"manifest_sha256": sha, "qualification": "development"}
        return selected

    def manifest_result(self, stage, change=None):
        name, status, _selection = self.bundle._INSTALLATIONS[stage]
        folder = self.folder / stage
        install = folder / "installation-files"
        install.mkdir(parents=True)
        manifest = install / name
        raw = b'{"fixture":"unexecuted outer bytes"}\n'
        manifest.write_bytes(raw)
        value = {"status": status, "manifest": str(manifest), "manifest_sha256": sha256(raw).hexdigest()}
        if change:
            value.update(change)
        (folder / "installation-result.json").write_text(json.dumps(value))
        return folder, manifest, value

    def test_profiles_are_the_exact_existing_five_and_never_default(self):
        expected = (
            "module-built-classic-v9-object-development-v1",
            "module-built-classic-v9-native-core-object-development-v1",
            "module-built-classic-v9-generational-object-development-v1",
            "module-built-classic-v9-generational-native-core-object-development-v1",
            "module-built-classic-v9-generational-native-json-core-object-development-v1",
        )
        rows = self.bundle.requested_profiles([], True)
        self.assertEqual(tuple(row["profile"] for row in rows), expected)
        self.assertTrue(all(row["default_selected"] is False for row in rows))
        for name in expected:
            self.assertEqual([row["profile"] for row in self.bundle.requested_profiles([name], False)], [name])

    def test_unknown_legacy_duplicate_empty_and_ambiguous_profile_choices_refuse(self):
        name = self.profiles[0]["profile"]
        for profiles, all_profiles in (([], False), (["unknown"], False),
                (["module-built-classic-object-development-v1"], False),
                ([name, name], False), ([name], True), ([True], False), ([], 1)):
            with self.subTest(profiles=profiles, all_profiles=all_profiles):
                with self.assertRaises(ValueError):
                    self.bundle.requested_profiles(profiles, all_profiles)

    def test_changed_declared_profile_set_needs_an_explicit_route_review(self):
        for rows in (self.profiles[:-1], list(reversed(self.profiles)),
                     [*self.profiles, {**self.profiles[-1], "key": "extra"}]):
            with self.subTest(rows=len(rows)):
                with self.mock.patch.object(self.bundle, "current_module_profiles", return_value=rows):
                    with self.assertRaisesRegex(ValueError, "explicit source review"):
                        self.bundle.requested_profiles([], True)

    def test_all_profiles_share_one_m0_and_one_original_generation_chain(self):
        self.assertEqual(self.bundle.stage_plan(self.profiles),
                         ("m0", "m0-core", "generations", "m3", "m3-core", "m3-json"))
        self.assertEqual(self.bundle.stage_plan([self.profiles[0]]), ("m0",))
        self.assertEqual(self.bundle.stage_plan([self.profiles[1]]), ("m0", "m0-core"))
        self.assertEqual(self.bundle.stage_plan([self.profiles[-1]]),
                         ("m0", "generations", "m3", "m3-core", "m3-json"))

    def test_original_entry_arguments_keep_controller_and_full_outer_manifest_boundaries(self):
        args = self.arguments()
        admitted = self.dependencies(args.output)
        generation_argv = self.bundle.stage_argv("generations", args, args.output, admitted)
        self.assertEqual(generation_argv[:4], [sys.executable, "-I", "-S", "-B"])
        self.assertEqual(Path(generation_argv[4]).name, "run.py")
        self.assertNotIn("--controller", generation_argv)
        self.assertNotIn("--child", generation_argv)
        self.assertEqual(generation_argv[generation_argv.index("--module-manifest") + 1],
                         admitted["m0"]["manifest"])
        core_argv = self.bundle.stage_argv("m0-core", args, args.output, admitted)
        self.assertEqual(core_argv[core_argv.index("--source-count-contract") + 1],
                         "module-and-cold-source-domains-v3")
        json_argv = self.bundle.stage_argv("m3-json", args, args.output, admitted)
        self.assertEqual(json_argv[json_argv.index("--core-manifest") + 1],
                         admitted["m3-core"]["manifest"])
        self.assertEqual(json_argv[json_argv.index("--core-manifest-sha256") + 1],
                         admitted["m3-core"]["manifest_sha256"])
        self.assertNotIn("compiler-manifest.json", json_argv)
        install_argv = self.bundle.stage_argv("m3", args, args.output, admitted)
        self.assertEqual(install_argv[install_argv.index("--expected-generation-inputs-sha256") + 1], "4" * 64)
        self.assertEqual(install_argv[install_argv.index("--expected-generation-result-sha256") + 1], "5" * 64)

    def test_native_core_cannot_silently_fall_back_to_retained_v1_count(self):
        args = self.arguments()
        changed = [dict(row) for row in self.profiles]
        changed[1]["current_native_core_build_arguments"] = ["--source-count-contract", "cold-source-members-v1"]
        with self.mock.patch.object(self.bundle, "current_module_profiles", return_value=changed):
            with self.assertRaisesRegex(ValueError, "complete-capture"):
                self.bundle.stage_argv("m0-core", args, args.output, self.dependencies(args.output))

    def owner(self):
        return {"status": "OWNED_PROCESS_COMPLETED", "returncode": 0, "supervisor_returncode": 0,
                "timed_out": False, "exit_observed_before_deadline": True,
                "qualification_seconds": 180, "cleanup_seconds": 3, "event_overflow": False,
                "interrupted_signals": [], "cleanup": {"complete": True, "observed_echild": True,
                    "leader_reaped": True, "remaining_direct_children": [], "errors": []}}

    def test_parent_owner_observes_the_complete_original_cli_and_retains_all_streams(self):
        args = self.arguments()
        args.output.mkdir()
        (args.output / "processes").mkdir()
        owner = self.owner()
        def invoke(argv, **kwargs):
            self.assertEqual(kwargs["qualification_seconds"], 180)
            self.assertEqual(kwargs["cleanup_seconds"], 3)
            self.assertEqual(kwargs["env"], generation.CLEAN_ENV)
            self.assertNotIn("--controller", argv)
            request = {key: str(kwargs[key].absolute()) for key in
                       ("cwd", "stdout_path", "stderr_path", "receipt_path")}
            request.update(command=argv, env=kwargs["env"], qualification_seconds=180, cleanup_seconds=3)
            request_raw = self.bundle.wire(request)
            Path(str(kwargs["receipt_path"]) + ".request.json").write_bytes(request_raw)
            receipt = {key: value for key, value in owner.items() if key != "supervisor_returncode"}
            receipt["request_sha256"] = sha256(request_raw).hexdigest()
            receipt_raw = self.bundle.wire(receipt)
            kwargs["receipt_path"].write_bytes(receipt_raw)
            kwargs["stdout_path"].write_bytes(b"original CLI output\n")
            kwargs["stderr_path"].write_bytes(b"")
            return {**receipt, "supervisor_returncode": 0, "receipt_sha256": sha256(receipt_raw).hexdigest()}
        with self.mock.patch.object(self.bundle, "run_owned", side_effect=invoke) as run:
            record, captures = self.bundle.run_stage("m0", args, args.output, {})
        self.assertEqual(run.call_count, 1)
        self.assertEqual((record["observation_seconds"], record["original_generation_seconds"],
                          record["original_native_seconds"], record["original_cleanup_seconds"]), (180, None, 20, 3))
        self.assertEqual(len(captures), 4)
        self.assertEqual(captures[2].raw, b"original CLI output\n")
        self.assertEqual(captures[3].raw, b"")
        for captured in captures:
            self.assertEqual(len(captured.identity), 9)
            captured.recheck()

    def test_original_owner_rejects_excess_budgets_before_any_dispatch_or_output(self):
        from tools.hia_selfhost_process_owner import OwnerFailure, run_owned, QUALIFICATION_SECONDS, CLEANUP_SECONDS
        self.assertEqual((self.bundle.STAGE_OBSERVATION_SECONDS, QUALIFICATION_SECONDS,
                          self.bundle.CLEANUP_SECONDS, CLEANUP_SECONDS), (180, 180, 3, 3))
        for seconds, cleanup in ((300, 3), (181, 3), (180, 4), (True, 3)):
            with self.subTest(seconds=seconds, cleanup=cleanup):
                folder = self.folder / ("reject-%s-%s" % (seconds, cleanup))
                folder.mkdir()
                marker = folder / "dispatched"
                argv = [sys.executable, "-I", "-S", "-B", "-c",
                        "from pathlib import Path; import sys; Path(sys.argv[1]).write_text('ran')",
                        str(marker)]
                with self.assertRaisesRegex(OwnerFailure, "fixed process/cleanup budget exceeded"):
                    run_owned(argv, cwd=folder, env=dict(generation.CLEAN_ENV),
                              stdout_path=folder / "stdout", stderr_path=folder / "stderr",
                              receipt_path=folder / "owner.json",
                              qualification_seconds=seconds, cleanup_seconds=cleanup)
                self.assertEqual(list(folder.iterdir()), [])

    def test_each_stage_accepts_the_real_original_owner_and_exact_persisted_receipt(self):
        from tools.hia_selfhost_process_owner import run_owned
        self.assertIs(self.bundle.run_owned, run_owned)
        for stage in (name for name in self.bundle._STAGE_ORDER if name != "generations"):
            with self.subTest(stage=stage):
                args = self.arguments()
                args.output = self.folder / stage
                args.output.mkdir()
                (args.output / "processes").mkdir()
                argv = [sys.executable, "-I", "-S", "-B", "-c",
                        "import sys; print(sys.argv[1])", stage]
                # Only the lightweight subject replaces the native builder.
                # The process owner, its arguments and all capture admission are real.
                with self.mock.patch.object(self.bundle, "stage_argv", return_value=argv):
                    record, captures = self.bundle.run_stage(stage, args, args.output, {})
                receipt = json.loads(captures[0].raw)
                request = json.loads(captures[1].raw)
                self.assertNotIn("supervisor_returncode", receipt)
                self.assertNotIn("receipt_sha256", receipt)
                self.assertEqual(self.bundle.wire(record["owner"]),
                    self.bundle.wire({**receipt, "supervisor_returncode": 0,
                                      "receipt_sha256": sha256(captures[0].raw).hexdigest()}))
                self.assertEqual(receipt["request_sha256"], sha256(captures[1].raw).hexdigest())
                self.assertEqual(request["command"], argv)
                self.assertEqual((request["qualification_seconds"], request["cleanup_seconds"]), (180, 3))
                self.assertEqual(captures[2].raw, (stage + "\n").encode())
                self.assertEqual(captures[3].raw, b"")
                self.assertEqual(record["owner"]["status"], "OWNED_PROCESS_COMPLETED")
                self.assertEqual(record["owner"]["returncode"], 0)
                self.assertIs(record["owner"]["cleanup"]["observed_echild"], True)
                self.assertEqual(record["owner"]["cleanup"]["remaining_direct_children"], [])
                for captured in captures:
                    captured.recheck()

    def test_real_owner_evidence_drift_refuses_after_the_single_original_execution(self):
        from tools.hia_selfhost_process_owner import run_owned
        for mutation in ("receipt-hash", "returned-field", "persisted-augmentation",
                         "request-hash", "command", "budget-boolean"):
            with self.subTest(mutation=mutation):
                args = self.arguments()
                args.output = self.folder / mutation
                args.output.mkdir()
                (args.output / "processes").mkdir()
                marker = args.output / "dispatched"
                argv = [sys.executable, "-I", "-S", "-B", "-c",
                        "from pathlib import Path; import sys; Path(sys.argv[1]).write_text('once')",
                        str(marker)]
                def invoke(command, **kwargs):
                    value = run_owned(command, **kwargs)
                    self.assertEqual(value["status"], "OWNED_PROCESS_COMPLETED")
                    self.assertTrue(value["cleanup"]["observed_echild"])
                    receipt_path = kwargs["receipt_path"]
                    request_path = Path(str(receipt_path) + ".request.json")
                    if mutation == "receipt-hash":
                        value["receipt_sha256"] = "0" * 64
                    elif mutation == "returned-field":
                        value["foreign_return_field"] = True
                    elif mutation == "request-hash":
                        request_path.write_bytes(request_path.read_bytes() + b" ")
                    else:
                        receipt = json.loads(receipt_path.read_bytes())
                        if mutation == "persisted-augmentation":
                            receipt["supervisor_returncode"] = 0
                        else:
                            request = json.loads(request_path.read_bytes())
                            if mutation == "command":
                                request["command"] = [sys.executable, "-V"]
                            else:
                                request["cleanup_seconds"] = True
                            request_raw = self.bundle.wire(request)
                            request_path.write_bytes(request_raw)
                            receipt["request_sha256"] = sha256(request_raw).hexdigest()
                        receipt_raw = self.bundle.wire(receipt)
                        receipt_path.write_bytes(receipt_raw)
                        value = {**receipt, "supervisor_returncode": 0,
                                 "receipt_sha256": sha256(receipt_raw).hexdigest()}
                    return value
                with self.mock.patch.object(self.bundle, "stage_argv", return_value=argv):
                    with self.mock.patch.object(self.bundle, "run_owned", side_effect=invoke) as observed:
                        with self.assertRaisesRegex(ValueError, "stage (owner receipt|original owner request) differs"):
                            self.bundle.run_stage("m0", args, args.output, {})
                self.assertEqual(observed.call_count, 1)
                self.assertEqual(marker.read_text(), "once")

    def test_generation_main_keeps_default_cli_and_explicit_argv_parsing(self):
        from tools.hia_selfhost_process_owner import run_owned
        script = str(Path(generation.__file__).resolve())
        source = str(self.bundle.ROOT)
        explicit = ("import sys; sys.path.insert(0, " + repr(source) + "); "
                    "from experiments.hia_compiler_modules_v9_generations import run; "
                    "sys.argv=[" + repr(script) + ", '--must-not-be-parsed']; "
                    "raise SystemExit(run.main(['--help']))")
        commands = ([sys.executable, "-I", "-S", "-B", script, "--help"],
                    [sys.executable, "-I", "-S", "-B", "-c", explicit])
        outputs = []
        for index, command in enumerate(commands):
            folder = self.folder / ("help-%d" % index)
            folder.mkdir()
            owner = run_owned(command, cwd=folder, env=dict(generation.CLEAN_ENV),
                              stdout_path=folder / "stdout", stderr_path=folder / "stderr",
                              receipt_path=folder / "owner.json", qualification_seconds=20, cleanup_seconds=3)
            generation.validate_owner(owner, seconds=20)
            outputs.append((folder / "stdout").read_bytes())
            self.assertEqual((folder / "stderr").read_bytes(), b"")
        self.assertEqual(outputs[0], outputs[1])
        self.assertIn(b"--baseline-root", outputs[0])
        self.assertNotIn(b"--must-not-be-parsed", outputs[1])
        with self.mock.patch.dict(os.environ, {"HIA_FOREIGN_SELECTOR": "refuse"}):
            with self.mock.patch.object(generation, "bootstrap") as bootstrap:
                with self.assertRaisesRegex(ValueError, "ambient compiler or runtime selectors refused"):
                    generation.main(["--baseline-root", str(self.bundle.ROOT),
                                     "--output", str(self.folder / "never-created")])
                bootstrap.assert_not_called()
        self.assertFalse((self.folder / "never-created").exists())

    def test_generation_reuses_one_real_inner_owner_without_an_earlier_parent_deadline(self):
        import time
        from tools.hia_selfhost_process_owner import run_owned
        args = self.arguments()
        args.output.mkdir()
        (args.output / "processes").mkdir()
        (args.output / "builds").mkdir()
        source = self.folder / "lightweight-source"
        script = source / self.bundle._BUILDERS["generations"]
        script.parent.mkdir(parents=True)
        script.write_text("print('lightweight controller')\n")
        folder = args.output / "builds" / "generations"
        argv = [sys.executable, "-I", "-S", "-B", str(script),
                "--baseline-root", str(source), "--expected-baseline-head", "a" * 40,
                "--module-manifest", str(self.folder / "fixture-manifest"),
                "--module-manifest-sha256", "b" * 64, "--output", str(folder)]
        prior_path, path_values = sys.path, list(sys.path)
        names = ("HIA_COMPILER_MODULE_V4_OUTPUT", "HIA_COMPILER_MODULE_V5_OUTPUT")
        prior_environment = {name: os.environ.get(name) for name in names}
        prior_stdout, prior_stderr = sys.stdout, sys.stderr
        prepared = []
        def original_entry(arguments):
            self.assertEqual(arguments, argv[5:])
            folder.mkdir()
            for name in names:
                os.environ[name] = str(folder)
            sys.path.insert(0, str(source))
            print("entry setup complete")
            prepared.append(time.monotonic_ns())
            inner = run_owned(argv + ["--controller"], cwd=folder, env=dict(generation.CLEAN_ENV),
                              stdout_path=folder / "controller.stdout.raw",
                              stderr_path=folder / "controller.stderr.raw",
                              receipt_path=folder / "controller-owner.json",
                              qualification_seconds=180, cleanup_seconds=3)
            generation.validate_owner(inner, seconds=180)
            # This fixture contains no native report and cannot pass admit_generation.
            (folder / "result.json").write_bytes(self.bundle.wire(
                {"status": "EXPERIMENT_COMPLETED", "owner": inner}))
            return 0
        with self.mock.patch.object(self.bundle, "ROOT", source):
            with self.mock.patch.object(self.bundle, "stage_argv", return_value=argv):
                with self.mock.patch.object(generation, "main", side_effect=original_entry) as entry:
                    with self.mock.patch.object(self.bundle, "run_owned",
                                                side_effect=AssertionError("duplicate outer owner")) as outer:
                        record, captures = self.bundle.run_stage("generations", args, args.output, {})
                entry.assert_called_once_with(argv[5:])
                outer.assert_not_called()
        request = json.loads(captures[1].raw)
        self.assertGreaterEqual(request["started_ns"], prepared[0])
        self.assertEqual(request["deadline_ns"] - request["started_ns"], 180 * 1_000_000_000)
        self.assertEqual((request["qualification_seconds"], request["cleanup_seconds"]), (180, 3))
        self.assertEqual(request["command"], argv + ["--controller"])
        self.assertEqual(captures[2].raw, b"lightweight controller\n")
        self.assertEqual(captures[3].raw, b"")
        self.assertEqual(captures[5].raw, b"entry setup complete\n")
        self.assertEqual(captures[6].raw, b"")
        self.assertEqual(len(captures), 7)
        self.assertEqual(record["owner_scope"], "original-generation-controller")
        self.assertIs(record["outer_owner_added"], False)
        self.assertIs(record["entry_runtime_restored"], True)
        self.assertIs(sys.path, prior_path)
        self.assertEqual(sys.path, path_values)
        self.assertEqual({name: os.environ.get(name) for name in names}, prior_environment)
        self.assertIs(sys.stdout, prior_stdout)
        self.assertIs(sys.stderr, prior_stderr)
        for captured in captures:
            captured.recheck()

    def test_generation_entry_failure_restores_runtime_and_retains_unqualified_evidence(self):
        for failure in ("exception", "nonzero", "boolean"):
            with self.subTest(failure=failure):
                args = self.arguments()
                args.output = self.folder / failure
                args.output.mkdir()
                (args.output / "processes").mkdir()
                argv = self.bundle.stage_argv("generations", args, args.output,
                                              self.dependencies(args.output))
                prior_path, path_values = sys.path, list(sys.path)
                names = ("HIA_COMPILER_MODULE_V4_OUTPUT", "HIA_COMPILER_MODULE_V5_OUTPUT")
                prior_environment = {name: os.environ.get(name) for name in names}
                prior_stdout, prior_stderr = sys.stdout, sys.stderr
                def fail(arguments):
                    self.assertEqual(arguments, argv[5:])
                    sys.path.insert(0, "discarded-generation-fixture")
                    for name in names:
                        os.environ[name] = "discarded-generation-fixture"
                    print("retained entry output")
                    print("retained entry diagnostic", file=sys.stderr)
                    if failure == "exception":
                        raise RuntimeError("controlled original entry failure")
                    return 1 if failure == "nonzero" else False
                with self.mock.patch.object(generation, "main", side_effect=fail):
                    with self.mock.patch.object(self.bundle, "run_owned") as outer:
                        with self.assertRaises((ValueError, RuntimeError)):
                            self.bundle.run_stage("generations", args, args.output,
                                                  self.dependencies(args.output))
                        outer.assert_not_called()
                self.assertIs(sys.path, prior_path)
                self.assertEqual(sys.path, path_values)
                self.assertEqual({name: os.environ.get(name) for name in names}, prior_environment)
                self.assertIs(sys.stdout, prior_stdout)
                self.assertIs(sys.stderr, prior_stderr)
                process = args.output / "processes" / "generations"
                evidence = json.loads((process / "generation-entry-failure.json").read_bytes())
                self.assertEqual(evidence["status"], "HOLD")
                self.assertIs(evidence["outer_owner_added"], False)
                self.assertIs(evidence["entry_runtime_restored"], True)
                self.assertEqual(evidence["capture_errors"], [])
                self.assertEqual(set(evidence["retained"]),
                                 {str(process / "entry.stdout"), str(process / "entry.stderr")})
                for path, expected in ((process / "entry.stdout", b"retained entry output\n"),
                                       (process / "entry.stderr", b"retained entry diagnostic\n")):
                    self.assertEqual(path.read_bytes(), expected)
                    self.assertEqual(evidence["retained"][str(path)]["sha256"], sha256(expected).hexdigest())
                self.assertFalse((args.output / "bundle-result.json").exists())

    def test_zero_exit_without_original_deadline_or_echild_is_not_admitted(self):
        for field in ("exit_observed_before_deadline", "timed_out", "observed_echild"):
            args = self.arguments()
            args.output = self.folder / field
            args.output.mkdir()
            (args.output / "processes").mkdir()
            owner = self.owner()
            if field == "observed_echild":
                owner["cleanup"][field] = False
            else:
                owner[field] = field == "timed_out"
            with self.subTest(field=field):
                with self.mock.patch.object(self.bundle, "run_owned", return_value=owner):
                    with self.assertRaisesRegex(ValueError, "original process budget"):
                        self.bundle.run_stage("m0", args, args.output, {})

    def test_generation_result_must_bind_its_original_complete_report(self):
        folder = self.folder / "generation"
        folder.mkdir()
        (folder / "inputs.json").write_text("{}\n")
        report = {"status": "PASS", "completed_transitions": 3, "completed_native_calls": 175}
        report_raw = json.dumps(report).encode()
        (folder / "report.json").write_bytes(report_raw)
        result = {"status": "EXPERIMENT_COMPLETED", "report_sha256": sha256(report_raw).hexdigest()}
        (folder / "result.json").write_text(json.dumps(result))
        admitted, captures = self.bundle.admit_generation(folder)
        self.assertEqual(admitted["report_sha256"], sha256(report_raw).hexdigest())
        self.assertEqual(len(captures), 3)
        for key, invalid in (("status", "HOLD"), ("completed_transitions", 2),
                             ("completed_native_calls", 174)):
            with self.subTest(key=key):
                raw = json.dumps({**report, key: invalid}).encode()
                (folder / "report.json").write_bytes(raw)
                (folder / "result.json").write_text(json.dumps({**result, "report_sha256": sha256(raw).hexdigest()}))
                with self.assertRaisesRegex(ValueError, "complete original"):
                    self.bundle.admit_generation(folder)
        (folder / "report.json").write_bytes(report_raw)
        (folder / "result.json").write_text(json.dumps({**result, "report_sha256": "0" * 64}))
        with self.assertRaisesRegex(ValueError, "complete original"):
            self.bundle.admit_generation(folder)

    def test_json_installation_uses_the_full_outer_selector_and_original_core(self):
        folder, manifest, value = self.manifest_result("m3-json")
        admitted = self.dependencies(self.folder)
        selected = self.selected(value["manifest_sha256"])
        selected.module_selection.checkout = dict(self.checkout)
        selected.core_path = Path(admitted["m3-core"]["manifest"])
        selected.core_selection.sha256 = admitted["m3-core"]["manifest_sha256"]
        factory = self.mock.Mock(return_value=selected)
        row = (*self.bundle._INSTALLATIONS["m3-json"][:2], factory)
        with self.mock.patch.dict(self.bundle._INSTALLATIONS, {"m3-json": row}):
            result, actual, captures = self.bundle.admit_installation("m3-json", folder, self.checkout, admitted)
        factory.assert_called_once_with(manifest, value["manifest_sha256"])
        self.assertIs(actual, selected)
        self.assertEqual(result["manifest"], str(manifest))
        self.assertEqual(result["installation"], selected.identity.return_value)
        self.assertEqual(len(captures), 2)
        selected.check.assert_called_once_with()

    def test_inner_classic_result_and_hash_substitution_fail_before_selector(self):
        for change in ({"manifest": str(self.folder / "compiler-manifest.json")},
                       {"manifest_sha256": "0" * 64}):
            with self.subTest(change=change):
                subfolder = self.folder / ("inner" if "manifest" in change else "digest")
                subfolder.mkdir()
                original = self.folder
                self.folder = subfolder
                folder, _manifest, _value = self.manifest_result("m0", change)
                self.folder = original
                factory = self.mock.Mock()
                row = (*self.bundle._INSTALLATIONS["m0"][:2], factory)
                with self.mock.patch.dict(self.bundle._INSTALLATIONS, {"m0": row}):
                    with self.assertRaises(ValueError):
                        self.bundle.admit_installation("m0", folder, self.checkout, {})
                factory.assert_not_called()

    def test_m0_same_manifest_hash_at_another_head_is_refused(self):
        folder, _manifest, value = self.manifest_result("m0")
        selected = self.selected(value["manifest_sha256"])
        selected.proof["source_checkout"]["head"] = "e" * 40
        factory = self.mock.Mock(return_value=selected)
        row = (*self.bundle._INSTALLATIONS["m0"][:2], factory)
        with self.mock.patch.dict(self.bundle._INSTALLATIONS, {"m0": row}):
            with self.assertRaisesRegex(ValueError, "another source HEAD/tree"):
                self.bundle.admit_installation("m0", folder, self.checkout, {})

    def test_m3_original_root_and_original_m0_are_not_interchangeable(self):
        folder, _manifest, value = self.manifest_result("m3")
        admitted = self.dependencies(self.folder)
        selected = self.selected(value["manifest_sha256"])
        selected.baseline.sha256 = admitted["m0"]["manifest_sha256"]
        selected.value = {"baseline_module_manifest": admitted["m0"]["manifest"],
                          "generation_inputs_sha256": "4" * 64, "generation_result_sha256": "5" * 64}
        factory = self.mock.Mock(return_value=selected)
        row = (*self.bundle._INSTALLATIONS["m3"][:2], factory)
        with self.mock.patch.dict(self.bundle._INSTALLATIONS, {"m3": row}):
            self.bundle.admit_installation("m3", folder, self.checkout, admitted)
            selected.checkout = {**self.checkout, "root": str(self.folder)}
            with self.assertRaisesRegex(ValueError, "another original build or source"):
                self.bundle.admit_installation("m3", folder, self.checkout, admitted)
            selected.checkout = dict(self.checkout)
            selected.value["baseline_module_manifest"] = str(self.folder / "copied-module-manifest.json")
            with self.assertRaisesRegex(ValueError, "another original build or source"):
                self.bundle.admit_installation("m3", folder, self.checkout, admitted)

    def test_json_cannot_substitute_another_core_with_the_same_source(self):
        folder, _manifest, value = self.manifest_result("m3-json")
        admitted = self.dependencies(self.folder)
        selected = self.selected(value["manifest_sha256"])
        selected.module_selection.checkout = dict(self.checkout)
        selected.core_path = Path(admitted["m3-core"]["manifest"])
        selected.core_selection.sha256 = "f" * 64
        row = (*self.bundle._INSTALLATIONS["m3-json"][:2], self.mock.Mock(return_value=selected))
        with self.mock.patch.dict(self.bundle._INSTALLATIONS, {"m3-json": row}):
            with self.assertRaisesRegex(ValueError, "this original M3 Core"):
                self.bundle.admit_installation("m3-json", folder, self.checkout, admitted)

    def mock_build(self, args, *, failing_stage=None, closing_error=None):
        from contextlib import ExitStack
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(self.mock.patch.object(self.bundle, "preflight",
            return_value=(tuple(self.profiles), dict(self.checkout), b"{}\n", (), (), "c" * 64)))
        stages = []
        def run(stage, _args, output, admitted):
            stages.append(stage)
            if stage == failing_stage:
                raise ValueError("incomplete original stage")
            return {"stage": stage}, ()
        stack.enter_context(self.mock.patch.object(self.bundle, "run_stage", side_effect=run))
        stack.enter_context(self.mock.patch.object(self.bundle, "admit_generation",
            return_value=({"inputs_sha256": "4" * 64, "result_sha256": "5" * 64}, ())))
        def admit(stage, folder, checkout, admitted):
            name = self.bundle._INSTALLATIONS[stage][0]
            return ({"manifest": str(folder / "installation-files" / name),
                     "manifest_sha256": "d" * 64, "installation": {"qualification": "development"}},
                    self.selected(), ())
        stack.enter_context(self.mock.patch.object(self.bundle, "admit_installation", side_effect=admit))
        close = stack.enter_context(self.mock.patch.object(self.bundle, "close_inputs", side_effect=closing_error))
        return stages, close

    def test_complete_bundle_indexes_five_outer_manifests_only_after_closure(self):
        args = self.arguments()
        stages, close = self.mock_build(args)
        result = self.bundle.build_bundle(args)
        self.assertEqual(stages, ["m0", "m0-core", "generations", "m3", "m3-core", "m3-json"])
        close.assert_called_once()
        self.assertEqual([row["profile"] for row in result["profiles"]],
                         [row["profile"] for row in self.profiles])
        self.assertEqual([Path(row["manifest"]).name for row in result["profiles"]],
            ["module-manifest.json", "module-core-manifest.json", "module-generation-manifest.json",
             "module-generation-core-manifest.json", "module-generation-json-core-manifest.json"])
        self.assertTrue(all(row["backend"] == "current-module" for row in result["profiles"]))
        for key in ("index_is_producer_authority", "physical_custody_restored_by_copy",
                    "default_selected", "worker_qualified", "mcp_qualified", "execution_authority",
                    "release_qualified", "general_refinement_proved"):
            self.assertIs(result["scope"][key], False)
        self.assertEqual(json.loads((args.output / "bundle-result.json").read_bytes()), result)

    def test_failed_stage_does_not_continue_or_publish_a_bundle_index(self):
        args = self.arguments()
        stages, close = self.mock_build(args, failing_stage="generations")
        with self.assertRaisesRegex(ValueError, "incomplete original stage"):
            self.bundle.build_bundle(args)
        self.assertEqual(stages, ["m0", "m0-core", "generations"])
        self.assertFalse((args.output / "bundle-result.json").exists())
        failure = json.loads((args.output / "bundle-failure.json").read_bytes())
        self.assertEqual(failure["status"], "HOLD")
        self.assertIs(failure["bundle_published"], False)
        close.assert_called_once()

    def test_closure_failure_cannot_publish_completed_stage_results(self):
        args = self.arguments()
        _stages, _close = self.mock_build(args, closing_error=ValueError("source changed"))
        with self.assertRaisesRegex(ValueError, "source changed"):
            self.bundle.build_bundle(args)
        self.assertFalse((args.output / "bundle-result.json").exists())
        value = json.loads((args.output / "bundle-failure.json").read_bytes())
        self.assertEqual(value["closure_error"], "ValueError: source changed")

    def test_retained_input_byte_equality_does_not_restore_original_inode(self):
        path = self.folder / "retained.json"
        path.write_bytes(b"{}\n")
        frozen = self.bundle.capture_file(path, 1024)
        replacement = self.folder / "replacement.json"
        replacement.write_bytes(frozen.raw)
        os.replace(replacement, path)
        with self.assertRaisesRegex(ValueError, "retained file changed"):
            self.bundle.close_inputs(self.checkout, b"{}\n", (), [frozen], [])

    def test_argument_and_platform_refusals_happen_before_any_build_output(self):
        args = self.arguments()
        with self.mock.patch.object(self.bundle, "compiler_inputs") as compiler:
            for head in (None, True, "A" * 40, "a" * 39):
                args.expected_head = head
                with self.subTest(head=head):
                    with self.assertRaisesRegex(ValueError, "expected-head"):
                        self.bundle.preflight(args)
                    self.assertFalse(args.output.exists())
            args.expected_head = "a" * 40
            with self.mock.patch.object(self.bundle.sys, "platform", "darwin"):
                with self.assertRaisesRegex(ValueError, "Linux x86_64"):
                    self.bundle.preflight(args)
            compiler.assert_not_called()

    def test_real_cli_unknown_profile_refuses_without_source_or_native_dispatch(self):
        args = self.arguments()
        process = subprocess.run([sys.executable, "-I", "-S", "-B", str(Path(self.bundle.__file__)),
            "--profile", "unknown", "--expected-head", args.expected_head,
            "--cold-report", str(args.cold_report), "--cold-report-sha256", args.cold_report_sha256,
            "--output", str(args.output)], env={"PATH": "/usr/bin:/bin", "LANG": "C",
            "PYTHONDONTWRITEBYTECODE": "1"}, cwd=self.folder, capture_output=True, text=True, timeout=20)
        self.assertEqual(process.returncode, 1, process.stderr)
        self.assertIn("unknown current-module profile", process.stderr)
        self.assertFalse(args.output.exists())

    def test_wrong_cold_pin_is_rejected_before_original_compiler_or_output(self):
        args = self.arguments()
        args.cold_report.write_bytes(b'{"nested_report":"/original/retained.json"}\n')
        with self.mock.patch.object(self.bundle.generation, "ordinary_git"), \
             self.mock.patch.object(self.bundle.generation, "git_identity", return_value=self.checkout), \
             self.mock.patch.object(self.bundle.module, "capture_sources", return_value=(b"{}\n", ())), \
             self.mock.patch.object(self.bundle, "compiler_inputs") as compiler:
            with self.assertRaisesRegex(ValueError, "cold report differs"):
                self.bundle.preflight(args)
        compiler.assert_not_called()
        self.assertFalse(args.output.exists())

    def test_output_inside_the_source_is_rejected_before_creating_any_path(self):
        args = self.arguments()
        args.output = self.bundle.ROOT / ("uncreated-bundle-" + self.folder.name)
        self.assertFalse(args.output.exists())
        with self.mock.patch.object(self.bundle, "compiler_inputs") as compiler:
            with self.assertRaisesRegex(ValueError, "overlap its source"):
                self.bundle.preflight(args)
        compiler.assert_not_called()
        self.assertFalse(args.output.exists())

    def test_final_equal_bytes_with_changed_checkout_identity_are_rejected(self):
        with self.mock.patch.object(self.bundle.module, "capture_sources", return_value=(b"{}\n", ())), \
             self.mock.patch.object(self.bundle.generation, "git_identity",
                                    return_value={**self.checkout, "head": "f" * 40}):
            with self.assertRaisesRegex(ValueError, "source, original checkout"):
                self.bundle.close_inputs(self.checkout, b"{}\n", (), [], [])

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
