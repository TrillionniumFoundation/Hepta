"""Source controls only for the finite hosted Android scalar object route.

No test here runs A64, ADB or a phone. The Mac byte receipts below are frozen
from reviewed commit 316ce4a6979d32a068a16358718b86fafc66a90b / tree c52450fb,
native summary SHA256 043f28b41a95cc8d6039bea53c31a22422c67ae02838216fac02ca93ecfcccba.
They protect the original producer while its lowering is shared.
"""
from copy import deepcopy
from hashlib import sha256
import importlib
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

from hepta.hia_android_arm64_scalar import (
    PROFILE, TARGET, AndroidArm64ScalarRejected, android_arm64_scalar_object_profile,
    build_android_arm64_scalar_object, emit_android_arm64_scalar_object,
)
from hepta.hia_arm64_scalar import emit_macos_arm64_scalar_object
from hepta.hia_program import HIAProgramRejected, execute_program, verify_program
from hepta.hia_routes import route_inventory
from hepta.object_symbols import inspect_object_symbols
from tests.test_hia_arm64_scalar import scalar_document
from tools.qualify_hia_android_arm64_scalar import (
    REQUIRED_SOURCE, complete_source_snapshot, elf_function,
    require_shell_v2_feature, validate_android_observer,
)
from tools.qualify_hia_macos_arm64_scalar import canonical, fixture_files, fixtures


FROZEN_MAC = {
    "hia_portable_u8_added": ("642a72114998f6a89043618c2867fe963c7259d4909eaaadc9cb05164446bbc5", "b4c4f7c087d7bbd0531ff4cf6c34dee55eb0e801176b4971eba9ab1fca388c2c"),
    "hia_portable_u8_multiplied": ("f73b090a5fe8b164464910c87b166826605c571ae739f12906bc211916b52a35", "84b32e1b71814abbd289b5339c3e3e3f7b3f790cb3da03d760ae2e5c74ce2926"),
    "hia_portable_u8_subtracted": ("19c07dac71b7838ce53bc46015377e7563d8c72628f93e0c541b91a91ab478e8", "a62a06856ebafa48bb38e3e50a62692333b134ac2762da19f4c937f4d99c3636"),
    "hia_portable_u32_added": ("1195afc1b41597b898a59b5b234b4089e461b4e3136d91178477f3a9e6f17af9", "8a5ae1e7cd1aafe623b450cdc3a9dae382fc1a5135f7b7cd1b60e7c877f2db57"),
    "hia_portable_u32_multiplied": ("9af63cd641541c343f337402c4496f1af336d9c0d8bacb204dd1a294e6b7c552", "37fe6d95c2e3bc3de3bf61372654397a1d69f3585af2cb05ea6fa85de7884a49"),
    "hia_portable_u32_subtracted": ("fc88500c164dd81c081636a916830c101a8fff3126ffc8f053044c510716210a", "cc0cfe9bffa1599e7b7aa882c17cb97950ab87137fae8918af293e3ae434e280"),
    "hia_portable_u64_added": ("8974eac2ab5ca869ef397d369894d1c0cec983fa49965082be27f7e3ced6cbef", "1bfba3049a6cfab8d5a5c5c0fbb6f2a868b949aab1f98408e2d50e0f66302b6f"),
    "hia_portable_u64_multiplied": ("84127bd975df2105d8f418962de83212310e684ec05c0069f74c9f3489df8ef0", "291f0b98783fd8e9b6f734e8027a4957c6553fd103b260a16cbb11da39c0f835"),
    "hia_portable_u64_subtracted": ("4f797dac51f262decb23d80242d8bed9514d5da57b55e27cbdcd56e652bae202", "aaa7aecd8ea0d2648400848b7d4932e6f80e839b00f2df63d7008b139c877c95"),
    "hia_portable_six_u64": ("0b46eaf01d1bf01ce01760565c27e26231caf48c488dfe788f5ddb994bd570a7", "1318dd7368c174881bf23df82d178693599ad8db77ec5b111b8ae6c3ce3caffc"),
    "hia_portable_constant_u64": ("5fb168c757beed5beaae9517e81be78a61dfa7ea2ba92c7a445bb8565badbb01", "cb9a06008dfbd32a4040c4538544219c3ae9291ebd720c322a5cea4afbbaed1c"),
}


class AndroidArm64ScalarSourceTests(unittest.TestCase):
    def setUp(self):
        self.environment = patch.dict(os.environ, {
            k: v for k, v in os.environ.items()
            if not (k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST"))
        }, clear=True)
        self.environment.start()
        self.addCleanup(self.environment.stop)
        temporary = tempfile.TemporaryDirectory(prefix="android-scalar-source-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def test_public_discovery_builds_actual_android_elf_without_host_tools(self):
        entries = {row["backend"]: row for row in route_inventory()["backends"]}
        row = entries["android-arm64-scalar-object-hosted"]
        module, name = row["entry"].rsplit(".", 1)
        builder = getattr(importlib.import_module(module), name)
        self.assertEqual((row["target"], row["profile"], row["producer"]), (TARGET, PROFILE, "hosted-python"))
        self.assertFalse(row["self_hosted"])
        self.assertTrue(row["mcp_producer_available"])
        self.assertEqual(row["mcp_selection"], "administrator --hosted-scalar-object-profile")
        self.assertFalse(row["mcp_default_selected"])
        self.assertFalse(row["mcp_evaluate_adopt_supported"])
        self.assertEqual(entries["direct-machine"]["entry"], "hepta.hia_program_native.build_program_machine")
        for typ in ("u8", "u32", "u64"):
            with self.subTest(typ=typ), patch.object(subprocess, "Popen", side_effect=AssertionError("unexpected host tool")):
                output = self.root / (typ + ".o")
                result = builder(scalar_document(typ), output)
                self.assertTrue(result["ok"])
                self.assertEqual(result["format"], "ELF64")
                self.assertEqual(result["machine"], 183)
                self.assertFalse(result["native_execution_established"])
                self.assertFalse(result["loaded_python_correspondence_proved"])
                self.assertEqual(inspect_object_symbols(output.read_bytes(), "ELF64", 183),
                                 {"defined": frozenset({"macos_scalar"}), "undefined": frozenset()})

    def test_current_core_and_finite_frame_boundaries(self):
        for typ in ("u8", "u32", "u64"):
            for count in (0, 1, 6):
                with self.subTest(typ=typ, count=count):
                    checked = verify_program(scalar_document(typ, count=count, operations=64))
                    image = emit_android_arm64_scalar_object(checked)
                    self.assertEqual(image, emit_android_arm64_scalar_object(checked))
                    self.assertEqual(image.core_sha256, checked.sha256)
                    self.assertEqual(image.input_sha256, checked.input_sha256)
                    self.assertLessEqual(image.frame_bytes, 560)
                    self.assertEqual(image.frame_bytes % 16, 0)
                    self.assertLessEqual(len(image.object_bytes), 65536)
                    self.assertEqual(elf_function(image.object_bytes, "macos_scalar", len(image.text_bytes)), image.text_bytes)

    def test_invalid_current_core_never_publishes(self):
        for name, change in (("range", lambda d: d["functions"][0]["blocks"][0]["ops"][0]["attrs"].update(value=256)),
                             ("name", lambda d: d["functions"][0]["blocks"][0]["ops"][1].update(args=["undefined", "p0"]))):
            document = scalar_document()
            change(document)
            output = self.root / (name + ".o")
            with self.subTest(name=name), self.assertRaises(HIAProgramRejected):
                build_android_arm64_scalar_object(document, output)
            self.assertFalse(output.exists())

    def test_valid_core_outside_profile_retains_refusals(self):
        old = scalar_document()
        old["schema"] = "hepta.hia.program.v1"
        multiple = scalar_document()
        extra = deepcopy(multiple["functions"][0])
        extra["name"] = "extra"
        multiple["functions"].append(extra)
        for document in (old, scalar_document(count=7), scalar_document(operations=65), multiple):
            checked = verify_program(document)
            with self.subTest(document=document), self.assertRaises(AndroidArm64ScalarRejected):
                emit_android_arm64_scalar_object(checked)

    def test_explicit_target_and_hosted_selection_are_required(self):
        checked = verify_program(scalar_document())
        for target in ("arm64-apple-macos13", "aarch64-unknown-linux-gnu", "x86_64-unknown-linux-gnu", None):
            with self.subTest(target=target), self.assertRaises(AndroidArm64ScalarRejected):
                emit_android_arm64_scalar_object(checked, target=target)
        for keyword in ({"machine_plan": {}}, {"foreign_buffer_exports": []}):
            with self.assertRaises(AndroidArm64ScalarRejected):
                emit_android_arm64_scalar_object(checked, **keyword)
        with self.assertRaises(AndroidArm64ScalarRejected):
            emit_android_arm64_scalar_object(scalar_document())
        with patch.dict(os.environ, {"HEPTA_HIA_CORE_ADMISSION_MANIFEST": "/unused/selection.json"}):
            with self.assertRaises(AndroidArm64ScalarRejected):
                emit_android_arm64_scalar_object(checked)

    def test_source_change_and_publication_keep_original_refusals(self):
        checked = verify_program(scalar_document())
        with patch("hepta.hia_android_arm64_scalar._source_snapshot", side_effect=["before", "after"]):
            with self.assertRaises(AndroidArm64ScalarRejected):
                emit_android_arm64_scalar_object(checked)
        present = self.root / "present.o"
        present.write_bytes(b"retain original")
        with self.assertRaises(AndroidArm64ScalarRejected):
            build_android_arm64_scalar_object(checked, present)
        self.assertEqual(present.read_bytes(), b"retain original")
        output = self.root / "withdraw.o"
        with patch("hepta.hia_android_arm64_scalar._source_snapshot", side_effect=["before", "before", "before", "after"]):
            with self.assertRaises(AndroidArm64ScalarRejected):
                build_android_arm64_scalar_object(checked, output)
        self.assertFalse(output.exists())

    def test_profile_is_detached_and_has_no_unearned_qualification(self):
        first = android_arm64_scalar_object_profile()
        first["core_schemas"].clear()
        second = android_arm64_scalar_object_profile()
        self.assertEqual(second["core_schemas"], ["hepta.hia.program.v8"])
        for field in ("self_hosted", "mcp_producer_available", "backend_refinement_proved",
                      "native_execution_established", "bionic_jni_or_app_delivery_qualified",
                      "whole_native_delivery_qualified", "external_assembler_used", "external_linker_used"):
            self.assertIs(second[field], False)
        self.assertEqual(second["relocations"], 0)

    def test_mac_frozen_object_and_text_bytes_survive_shared_lowering(self):
        workload = fixtures()
        self.assertEqual(set(FROZEN_MAC), {row["name"] for row in workload})
        for fixture in workload:
            checked = verify_program(fixture["document"])
            mac = emit_macos_arm64_scalar_object(checked)
            android = emit_android_arm64_scalar_object(checked)
            with self.subTest(name=fixture["name"]):
                self.assertEqual((sha256(mac.object_bytes).hexdigest(), sha256(mac.text_bytes).hexdigest()),
                                 FROZEN_MAC[fixture["name"]])
                self.assertEqual(android.text_bytes, mac.text_bytes)
                self.assertEqual(elf_function(android.object_bytes, fixture["name"], len(android.text_bytes)), android.text_bytes)

    def test_every_step_width_normalization_and_portable_core_results(self):
        workload = fixtures()
        self.assertEqual(len(fixture_files()), 22)
        identities = {name: sha256(raw).hexdigest() for name, raw in fixture_files().items()}
        self.assertEqual(sha256(canonical(identities)).hexdigest(),
                         "7daf9dff3dfe8728d45de51a3f2c89cf018c959606ebf46096a909ea25071e16")
        self.assertEqual(sum(len(row["cases"]) for row in workload), 868)
        self.assertEqual({len(row["document"]["functions"][0]["params"]) for row in workload}, {0, 1, 6})
        for typ in ("u8", "u32", "u64"):
            image = emit_android_arm64_scalar_object(verify_program(scalar_document(typ, count=6, operations=64)))
            words = struct.unpack("<" + "I" * (len(image.text_bytes) // 4), image.text_bytes)
            self.assertEqual(sum(word & 0xffc00000 == 0xd3400000 for word in words), 0 if typ == "u64" else 142)
        for fixture in workload:
            checked = verify_program(fixture["document"])
            for case in fixture["cases"]:
                result = execute_program(checked, fixture["name"], case["arguments"], max_steps=128)
                self.assertEqual((result["status"], result["values"]), ("returned", [case["expected"]]))

    def test_observation_parser_rejects_incomplete_ordinary_records(self):
        # Synthetic parser controls are never counted as execution evidence.
        workload = [{"cases": [{"expected": 7}]}]
        observation = [7, 4096, 4096, *[0x13579bdf24680000 | i for i in range(19, 30)], 0, 0]
        case = "case 0 0000000000000007 " + " ".join(format(value, "016x") for value in observation)
        before = ("mapping 0 before 0000000000001000 0000000000000004 "
                  "0000000000001000 0000000000002000 r-xp\n")
        after = before.replace(" before ", " after ")
        correct = before + "text 0 before c0035fd6\n" + case + "\n" + after + "text 0 after c0035fd6\n"
        parsed = validate_android_observer(correct, workload, [bytes.fromhex("c0035fd6")])
        self.assertTrue(parsed["loaded_mapping_permissions_observed"])
        self.assertEqual(parsed["mapping_records_per_phase"], 1)
        self.assertFalse(parsed["fp_simd_registers_observed"])
        self.assertFalse(parsed["whole_abi_formally_proved"])
        for incomplete in (correct.replace(case + "\n", ""), correct.replace("case 0 0000000000000007", "case 0 0000000000000008"),
                           correct + "extra\n", correct.replace("text 0 after c0035fd6\n", ""),
                           case + "\ntext 0 before c0035fd6\ntext 0 after c0035fd6\n",
                           correct.replace("case 0 0000000000000007", "case 0 7")):
            with self.assertRaises(ValueError):
                validate_android_observer(incomplete, workload, [bytes.fromhex("c0035fd6")])

    def test_mapping_records_require_whole_stable_rx_private_extents(self):
        # Altered transcripts are parser controls, never device evidence.
        workload = [{"cases": [{"expected": 7}]}]
        observation = [7, 4096, 4096, *[0x13579bdf24680000 | i for i in range(19, 30)], 0, 0]
        case = "case 0 0000000000000007 " + " ".join(format(value, "016x") for value in observation)
        before = ("mapping 0 before 0000000000001000 0000000000000004 "
                  "0000000000001000 0000000000002000 r-xp\n")
        after = before.replace(" before ", " after ")
        correct = before + "text 0 before c0035fd6\n" + case + "\n" + after + "text 0 after c0035fd6\n"
        texts = [bytes.fromhex("c0035fd6")]
        for permissions in ("rwxp", "rw-p", "r-xs", "--xp", "r--p", "r-xz"):
            with self.subTest(permissions=permissions), self.assertRaises(ValueError):
                validate_android_observer(correct.replace("r-xp", permissions), workload, texts)
        changes = (
            correct.replace(before, ""),
            correct.replace(after, ""),
            correct + before,
            correct.replace("mapping 0 after ", "mapping 1 after "),
            correct.replace("mapping 0 before 0000000000001000", "mapping 0 before 1000"),
            correct.replace("0000000000000004", "0000000000000008"),
            correct.replace("0000000000002000", "0000000000001003"),
            correct.replace(after, after.replace("after 0000000000001000", "after 0000000000001004")),
            correct.replace(after, after.replace("0000000000002000", "0000000000003000")),
            correct.replace("0000000000001000 0000000000000004 0000000000001000 0000000000002000",
                            "fffffffffffffffe 0000000000000004 fffffffffffffff0 ffffffffffffffff"),
        )
        for altered in changes:
            with self.subTest(altered=altered), self.assertRaises(ValueError):
                validate_android_observer(altered, workload, texts)

    def test_old_text_only_transcript_cannot_acquire_mapping_qualification(self):
        observation = [7, 4096, 4096, *[0x13579bdf24680000 | i for i in range(19, 30)], 0, 0]
        case = "case 0 0000000000000007 " + " ".join(format(value, "016x") for value in observation)
        old = "text 0 before c0035fd6\n" + case + "\ntext 0 after c0035fd6\n"
        with self.assertRaises(ValueError):
            validate_android_observer(old, [{"cases": [{"expected": 7}]}], [bytes.fromhex("c0035fd6")])
        with self.assertRaises(ValueError):
            validate_android_observer("", [], [])

    def test_original_adb_cli_feature_lines_are_recognized_without_widening(self):
        # Exact 220-byte original operator capture; no device execution here.
        original = ("shell_v2\ncmd\nstat_v2\nls_v2\nfixed_push_mkdir\napex\nabb\n"
                    "fixed_push_symlink_timestamp\nabb_exec\nremount_shell\ntrack_app\n"
                    "sendrecv_v2\nsendrecv_v2_brotli\nsendrecv_v2_lz4\nsendrecv_v2_zstd\n"
                    "sendrecv_v2_dry_run_send\nopenscreen_mdns\n")
        self.assertEqual(sha256(original.encode()).hexdigest(),
                         "983d32f92fb7c66b6a5cc1a97371de9d691e8d08cf1a52ffb29ed3fd862b70f2")
        self.assertIn("shell_v2", require_shell_v2_feature(original))
        for unavailable in ("", "cmd\nstat_v2\n", "shell_v2,cmd\n", "shell_v2_extra\n"):
            with self.assertRaises(ValueError):
                require_shell_v2_feature(unavailable)


class AndroidCompleteSourceIdentityTests(unittest.TestCase):
    """Compare qualification source identities with Git's independent tree writer."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="android-source-identity-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        for relative in (*REQUIRED_SOURCE, "scripts/run.sh"):
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("source fixture: " + relative + "\n")
            path.chmod(0o644)
        self.script = self.root / "scripts/run.sh"
        self.script.chmod(0o755)
        self.manifest = {
            path.relative_to(self.root).as_posix(): sha256(path.read_bytes()).hexdigest()
            for path in self.root.rglob("*") if path.is_file()
        }
        subprocess.run(["git", "init", "-q", str(self.root)], check=True,
                       capture_output=True, timeout=10)
        subprocess.run(["git", "-C", str(self.root), "-c", "core.filemode=true", "add", "--all"],
                       check=True, capture_output=True, timeout=10)
        self.tree = subprocess.check_output(
            ["git", "-C", str(self.root), "write-tree"], text=True, timeout=10).strip()

    def snapshot(self):
        return complete_source_snapshot(self.root, self.manifest, self.tree, time.monotonic() + 10)

    def test_complete_tree_accepts_committed_executable_source(self):
        result = self.snapshot()
        self.assertEqual(result["git_tree"], self.tree)
        self.assertEqual(result["files"], self.manifest)
        self.assertEqual(result["scope"], "complete-tracked-tree")

    def assert_git_tree_for_mode(self, mode):
        self.script.chmod(mode)
        subprocess.run(
            ["git", "-C", str(self.root), "-c", "core.filemode=true", "add", "--", "scripts/run.sh"],
            check=True, capture_output=True, timeout=10,
        )
        self.tree = subprocess.check_output(
            ["git", "-C", str(self.root), "write-tree"], text=True, timeout=10).strip()
        self.assertEqual(self.snapshot()["git_tree"], self.tree)

    def test_group_execute_only_matches_git_tree(self):
        self.assert_git_tree_for_mode(0o654)

    def test_other_execute_only_matches_git_tree(self):
        self.assert_git_tree_for_mode(0o645)

    def test_owner_execute_only_matches_git_tree(self):
        self.assert_git_tree_for_mode(0o744)

    def test_executable_bit_drift_is_not_hidden_by_unchanged_byte_hashes(self):
        self.script.chmod(0o644)
        self.assertEqual(sha256(self.script.read_bytes()).hexdigest(), self.manifest["scripts/run.sh"])
        with self.assertRaisesRegex(ValueError, "source Git tree differs"):
            self.snapshot()

    def test_content_drift_and_extra_files_still_refuse(self):
        original = self.script.read_bytes()
        self.script.write_bytes(original + b"changed\n")
        with self.assertRaisesRegex(ValueError, "source hash differs"):
            self.snapshot()
        self.script.write_bytes(original)
        (self.root / "untracked.txt").write_text("not in the complete manifest")
        with self.assertRaisesRegex(ValueError, "exact complete source file inventory"):
            self.snapshot()

    def test_symlink_cannot_replace_an_identical_source_file(self):
        target = self.root / "script-copy"
        target.write_bytes(self.script.read_bytes())
        self.script.unlink()
        self.script.symlink_to(target)
        with self.assertRaisesRegex(ValueError, "ordinary source members only"):
            self.snapshot()


class ArmCompleteSourceModeTests(unittest.TestCase):
    """Git is an independent oracle for both consumers; no ADB or A64 runs."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="arm-source-modes-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def _git(self, root, *args):
        environment = {name: value for name, value in os.environ.items()
                       if not name.startswith("GIT_")}
        environment.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                           GIT_TERMINAL_PROMPT="0")
        return subprocess.check_output(
            ["git", "-c", "core.filemode=true", "-c", "core.autocrlf=false",
             "-c", "core.safecrlf=false", "-C", str(root), *args],
            env=environment, stderr=subprocess.STDOUT, timeout=30,
        ).decode().strip()

    def _fixture(self, name, mode):
        from tools.qualify_hia_android_arm64_scalar import REQUIRED_SOURCE

        root = self.root / name
        root.mkdir()
        manifest = {}
        for relative in (*REQUIRED_SOURCE, "hepta/hia_program_native.py",
                         "bin/retained-source.sh"):
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            raw = (relative + "\n").encode()
            path.write_bytes(raw)
            path.chmod(mode if relative == "bin/retained-source.sh" else 0o644)
            manifest[relative] = sha256(raw).hexdigest()
        self._git(root, "init", "--quiet")
        self._git(root, "add", "--", ".")
        return root, manifest, self._git(root, "write-tree")

    def _snapshot(self, root, manifest, tree, consumer):
        from tools.qualify_hia_android_arm64_scalar import complete_source_snapshot
        from tools.qualify_hia_macos_arm64_scalar import source_snapshot
        import time

        with patch.object(subprocess, "Popen",
                          side_effect=AssertionError("source observation must not invoke a tool")):
            if consumer == "android":
                return complete_source_snapshot(root, manifest, tree, time.monotonic() + 30)
            self.assertEqual(consumer, "macos")
            return source_snapshot(root, manifest, expected_tree=tree)

    def test_complete_source_matches_actual_git_for_both_tracked_modes(self):
        observations = {}
        git_trees = {}
        for mode, git_executable in ((0o644, False), (0o755, True),
                                     (0o645, False), (0o654, False),
                                     (0o700, True), (0o744, True)):
            root, manifest, tree = self._fixture(format(mode, "04o"), mode)
            if git_executable in git_trees:
                self.assertEqual(tree, git_trees[git_executable])
            else:
                git_trees[git_executable] = tree
            for consumer in ("android", "macos"):
                with self.subTest(mode=oct(mode), consumer=consumer):
                    result = self._snapshot(root, manifest, tree, consumer)
                    self.assertEqual(result, {
                        "files": manifest,
                        "sha256": sha256(canonical(manifest)).hexdigest(),
                        "git_tree": tree,
                        "scope": "complete-tracked-tree",
                    })
                    observations[consumer, mode] = result
        self.assertNotEqual(git_trees[False], git_trees[True])
        self.assertEqual(observations["android", 0o644]["files"],
                         observations["macos", 0o755]["files"])

    def test_actual_mode_change_is_rejected_against_the_declared_tree(self):
        for executable in (False, True):
            root, manifest, tree = self._fixture(str(executable), 0o755 if executable else 0o644)
            (root / "bin/retained-source.sh").chmod(0o644 if executable else 0o755)
            for consumer in ("android", "macos"):
                with self.subTest(executable=executable, consumer=consumer):
                    with self.assertRaisesRegex(ValueError, "tree differs"):
                        self._snapshot(root, manifest, tree, consumer)
            self._git(root, "add", "--", ".")
            changed_tree = self._git(root, "write-tree")
            self.assertNotEqual(changed_tree, tree)
            for consumer in ("android", "macos"):
                self.assertEqual(self._snapshot(root, manifest, changed_tree, consumer)["git_tree"],
                                 changed_tree)

    def test_correct_modes_and_hashes_do_not_accept_a_wrong_tree(self):
        root, manifest, tree = self._fixture("correct", 0o755)
        different_tree = ("0" if tree[0] != "0" else "1") + tree[1:]
        for consumer in ("android", "macos"):
            with self.subTest(consumer=consumer):
                with self.assertRaisesRegex(ValueError, "tree differs"):
                    self._snapshot(root, manifest, different_tree, consumer)
                self.assertEqual(self._snapshot(root, manifest, tree, consumer)["files"], manifest)

    def test_executable_support_keeps_source_inventory_hash_and_symlink_refusals(self):
        root, manifest, tree = self._fixture("refusals", 0o755)
        missing = dict(manifest)
        del missing["hepta/hia_program.py"]
        for consumer, reason in (
                ("android", "complete producer/observer source closure"),
                ("macos", "exact complete consumer source inventory")):
            with self.subTest(consumer=consumer, case="missing"), self.assertRaisesRegex(ValueError, reason):
                self._snapshot(root, missing, tree, consumer)
        changed = dict(manifest, **{"bin/retained-source.sh": "0" * 64})
        for consumer in ("android", "macos"):
            with self.subTest(consumer=consumer, case="hash"), self.assertRaisesRegex(ValueError, "source hash differs"):
                self._snapshot(root, changed, tree, consumer)
        extra = root / "unlisted.txt"
        extra.write_bytes(b"unlisted")
        for consumer, reason in (
                ("android", "exact complete source file inventory"),
                ("macos", "exact complete consumer source inventory")):
            with self.subTest(consumer=consumer, case="inventory"), self.assertRaisesRegex(ValueError, reason):
                self._snapshot(root, manifest, tree, consumer)
        extra.unlink()
        alias = root / "unexpected-link"
        alias.symlink_to("bin/retained-source.sh")
        for consumer, reason in (
                ("android", "ordinary source members only"),
                ("macos", "ordinary complete consumer source")):
            with self.subTest(consumer=consumer, case="symlink"), self.assertRaisesRegex(ValueError, reason):
                self._snapshot(root, manifest, tree, consumer)
        alias.unlink()
        for consumer in ("android", "macos"):
            self.assertEqual(self._snapshot(root, manifest, tree, consumer)["git_tree"], tree)


class AndroidSourceTreeIdentityTests(unittest.TestCase):
    def source_fixture(self, *, executable=True, permissions=None):
        temporary = tempfile.TemporaryDirectory(prefix="android-source-tree-")
        self.addCleanup(temporary.cleanup)
        source = Path(temporary.name).resolve() / "source"
        source.mkdir()
        for index, name in enumerate(REQUIRED_SOURCE):
            path = source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(f"source identity control {index}\n".encode())
            path.chmod(0o644)
        entry = source / "scripts/entry.sh"
        entry.parent.mkdir()
        entry.write_bytes(b"#!/bin/sh\nexit 0\n")
        entry.chmod(permissions if permissions is not None else (0o755 if executable else 0o644))
        manifest = {path.relative_to(source).as_posix(): sha256(path.read_bytes()).hexdigest()
                    for path in source.rglob("*") if path.is_file()}
        # The expected tree comes from Git independently of the snapshot encoder.
        subprocess.run(["git", "init", "-q", str(source)], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(source), "-c", "core.filemode=true",
                        "add", "-f", "--", "."], check=True, capture_output=True)
        expected = subprocess.check_output(["git", "-C", str(source), "write-tree"],
                                           text=True).strip()
        return source, manifest, expected

    def test_complete_source_matches_independent_git_tree_with_execute_bits(self):
        source, manifest, expected = self.source_fixture()
        result = complete_source_snapshot(source, manifest, expected, time.monotonic() + 10)
        self.assertEqual(result["git_tree"], expected)
        self.assertEqual(result["files"], manifest)
        self.assertEqual(result["scope"], "complete-tracked-tree")

    def test_original_all_nonexecutable_source_tree_is_preserved(self):
        source, manifest, expected = self.source_fixture(executable=False)
        result = complete_source_snapshot(source, manifest, expected, time.monotonic() + 10)
        self.assertEqual(result["git_tree"], expected)
        self.assertEqual(result["files"], manifest)

    def test_git_owner_execute_bit_matches_independent_asymmetric_file_modes(self):
        for permissions in (0o645, 0o654, 0o655, 0o744, 0o754, 0o764, 0o755):
            with self.subTest(permissions=oct(permissions)):
                source, manifest, expected = self.source_fixture(permissions=permissions)
                result = complete_source_snapshot(source, manifest, expected, time.monotonic() + 10)
                self.assertEqual(result["git_tree"], expected)

    def test_source_execute_bit_changes_in_both_directions_are_refused(self):
        source, manifest, expected = self.source_fixture()
        entry = source / "scripts/entry.sh"
        entry.chmod(0o644)
        with self.assertRaisesRegex(ValueError, "source Git tree differs"):
            complete_source_snapshot(source, manifest, expected, time.monotonic() + 10)
        entry.chmod(0o755)
        (source / REQUIRED_SOURCE[0]).chmod(0o755)
        with self.assertRaisesRegex(ValueError, "source Git tree differs"):
            complete_source_snapshot(source, manifest, expected, time.monotonic() + 10)

    def test_source_inventory_bytes_and_symlink_refusals_are_preserved(self):
        source, manifest, expected = self.source_fixture()
        omitted = dict(manifest)
        omitted.pop(REQUIRED_SOURCE[-1])
        with self.assertRaises(ValueError):
            complete_source_snapshot(source, omitted, expected, time.monotonic() + 10)
        extra = source / "unlisted"
        extra.write_bytes(b"extra source")
        with self.assertRaisesRegex(ValueError, "source file inventory"):
            complete_source_snapshot(source, manifest, expected, time.monotonic() + 10)
        extra.unlink()
        original = source / REQUIRED_SOURCE[0]
        raw = original.read_bytes()
        original.write_bytes(raw + b"changed")
        with self.assertRaisesRegex(ValueError, "source hash differs"):
            complete_source_snapshot(source, manifest, expected, time.monotonic() + 10)
        original.unlink()
        outside = source.parent / "outside"
        outside.write_bytes(raw)
        original.symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "ordinary source members"):
            complete_source_snapshot(source, manifest, expected, time.monotonic() + 10)

    def test_original_whole_deadline_still_refuses_source_capture(self):
        source, manifest, expected = self.source_fixture()
        with self.assertRaisesRegex(ValueError, "whole qualification deadline expired"):
            complete_source_snapshot(source, manifest, expected, 0)


if __name__ == "__main__":
    unittest.main()
