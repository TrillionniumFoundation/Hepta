"""The exact service-entry successor and all 32 retained catalog/V3 controls."""
import ast
import copy
import json
from pathlib import Path
import subprocess
import stat
import sys
import tempfile
import types
import unittest

from tools import hia_native_service_entry_binding as binding
from tests import test_hia_native_generation_catalog_binding as catalog_tests

ROOT = Path(__file__).resolve().parents[1]


def graph(stage=binding.STAGE, root=ROOT):
    return (root/binding.BOOT/("release_stage_"+stage+".hiastd")).read_bytes()


def inputs(root):
    catalog_tests.inputs(root)
    paths = set(binding.LEGACY_FILES) | set(binding.load_profile(ROOT)["source_files"])
    paths.update((binding.PROFILE_PATH, binding.HISTORY_PATH,
                  "tools/hia_native_service_entry_binding.py",
                  "tools/qualify_hia_native_service_entry_binding.py"))
    for relative in paths:
        path = root/relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((ROOT/relative).read_bytes())


def catalog_support(root):
    """Copy the current author's full Python import closure, not historical code.

    The exact original graph/profile/control projection remains separate. The
    original isolated CLI executes these unmodified physical support sources;
    each source and each copied file is reread after the complete old suite.
    """
    pending = ["tools/generate_hia_generation_identity_catalog.py"]
    captured = {}
    while pending:
        relative = pending.pop()
        if relative in captured:
            continue
        source = ROOT/relative
        before = source.lstat()
        binding.require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
                        "ordinary complete catalog support source required")
        raw = source.read_bytes()
        binding.require(source.lstat().st_ino == before.st_ino
                        and source.lstat().st_size == before.st_size
                        and source.lstat().st_mtime_ns == before.st_mtime_ns
                        and source.lstat().st_ctime_ns == before.st_ctime_ns,
                        "catalog support source changed during capture")
        captured[relative] = (raw, stat.S_IMODE(before.st_mode))
        target = root/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            binding.require(target.read_bytes() == raw,
                            "catalog support overlaps another original projection")
        else:
            target.write_bytes(raw)
            target.chmod(stat.S_IMODE(before.st_mode))
        parts = relative[:-3].split("/")
        package = parts[:-1]
        for count in range(1, len(parts)):
            initializer = "/".join(parts[:count])+"/__init__.py"
            if (ROOT/initializer).is_file() and initializer not in captured:
                pending.append(initializer)
        for node in ast.walk(ast.parse(raw, filename=relative)):
            prefixes = []
            if isinstance(node, ast.Import):
                prefixes = [alias.name.split(".") for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                base = package[:len(package)-node.level+1] if node.level else []
                module = base+(node.module.split(".") if node.module else [])
                prefixes = [module]+[module+[alias.name] for alias in node.names if alias.name != "*"]
            for prefix in prefixes:
                if not prefix or prefix[0] not in ("hepta", "tools"):
                    continue
                for candidate in ("/".join(prefix)+".py", "/".join(prefix)+"/__init__.py"):
                    if candidate not in captured and (ROOT/candidate).is_file():
                        pending.append(candidate)
    return captured


class ServiceEntryBindingTests(unittest.TestCase):
    def test_complete_current_preparation_is_idempotent(self):
        report = binding.prepare(ROOT)
        self.assertEqual((report["graphs"], report["entry_edited_nodes"],
                          report["entry_identity_literals"]), (14, 14, 12))
        self.assertEqual((report["entry_identity_bindings"], report["entry_comparison_sites"],
                          report["entry_prefix_comparisons"], report["entry_body_comparisons"]),
                         (18, 21, 4, 5))
        self.assertIs(report["all_current"], True)
        for field in ("native_execution_claimed", "whole_release_qualified", "same_installation_qualified"):
            self.assertIs(report[field], False)
        self.assertEqual(binding.prepare(ROOT, write=True), report)

    def test_isolated_source_author_cli(self):
        result = subprocess.run([sys.executable, "-I", "-B",
            ROOT/"tools/hia_native_service_entry_binding.py", "--root", ROOT],
            capture_output=True, check=True, timeout=10)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(json.loads(result.stdout), binding.prepare(ROOT))

    def test_complete_forward_inverse_preserves_every_unselected_node(self):
        current = graph()
        previous = binding.inverse_graph(current, root=ROOT)
        self.assertEqual(binding.bind_graph(previous, root=ROOT), current)
        self.assertEqual(binding.bind_graph(current, root=ROOT), current)
        row = binding.load_profile(ROOT)["graph"]
        self.assertEqual(binding.pin(previous), row["previous"])
        self.assertEqual(binding.pin(current), row["current"])
        self.assertEqual(binding.toolchain.bind_graph(previous, binding.STAGE,
            profile=binding.toolchain.load_profile(ROOT)), previous)
        old_count, old = binding.toolchain.parse_graph(previous)
        new_count, new = binding.toolchain.parse_graph(current)
        self.assertEqual((len(old), old_count, len(previous)), (371, 5, 30307))
        self.assertEqual((len(new), new_count, len(current)), (371, 5, 30307))
        selected = {edit["node"] for edit in row["edits"]}
        self.assertEqual(len(selected), 14)
        self.assertEqual(sum(edit["operation"] == 12 for edit in row["edits"]), 13)
        for index, (before, after) in enumerate(zip(old, new, strict=True)):
            self.assertEqual(before[:2], after[:2])
            self.assertEqual(len(before[3]), len(after[3]))
            if index in selected:
                self.assertNotEqual(before, after)
                self.assertIn(before[0], (12, 15))
            else:
                self.assertEqual(before, after)

    def test_complete_source_image_and_publication_identity_chain(self):
        profile = binding.load_profile(ROOT)
        subjects = profile["graph"]["subjects"]
        self.assertEqual(set(subjects), set(binding.ROLE_HANDLES))
        self.assertEqual((len(profile["source_files"]), len(profile["compiled"]),
                          len(profile["products"])), (14, 12, 5))
        for role, subject in subjects.items():
            section = {"source": "source_files", "flat": "compiled", "product": "products"}[subject["kind"]]
            path = subject["name"] if subject["kind"] == "product" else subject["path"]
            self.assertEqual(subject["current"], profile[section][path])
        old = binding.history(ROOT)
        self.assertEqual(profile["native_packers"], {
            row["name"]: row["native_packer"] for row in old["products"] if row["kind"] == "custom_pack"})
        self.assertEqual(profile["construction"]["source_builder"], binding.builder.CURRENT)
        self.assertEqual(profile["construction"]["compiler"],
            binding.toolchain.load_profile(ROOT)["current"]["selfhost_flat"])
        self.assertEqual(len(profile["construction"]["calls"]), 11)
        for call in profile["construction"]["calls"]:
            self.assertEqual(call["returncode"], 0)
            self.assertEqual(call["stderr"], binding.pin(b""))

    def test_all_three_original_sources_recover_exact_complete_git_objects(self):
        profile = binding.load_profile(ROOT)
        self.assertEqual(set(profile["source_transitions"]), set(binding.SOURCE_BLOBS))
        self.assertEqual(sum(len(row["hunks"]) for row in profile["source_transitions"].values()), 9)
        for path, row in profile["source_transitions"].items():
            current = (ROOT/path).read_bytes()
            original = binding.original_source(current, path, profile=profile)
            self.assertEqual(binding.pin(original), binding.history(ROOT)["source_files"][path])
            self.assertEqual(binding._git_blob(original), binding.SOURCE_BLOBS[path])
            self.assertEqual(binding._source_rewrite(original, row), current)
            self.assertEqual(row["original_commit"], binding.SOURCE_COMMIT)

    def test_original_source_inverse_rejects_other_paths_bytes_and_false_hunks(self):
        profile = binding.load_profile(ROOT)
        for path, row in profile["source_transitions"].items():
            current = (ROOT/path).read_bytes()
            original = binding.original_source(current, path, profile=profile)
            for raw in (current+b"\n", original, current[:-1]+bytes([current[-1]^1])):
                with self.subTest(path=path, size=len(raw)), self.assertRaises(ValueError):
                    binding.original_source(raw, path, profile=profile)
            wrong = copy.deepcopy(profile)
            wrong["source_transitions"][path]["hunks"][0]["after_offset"] += 1
            with self.assertRaises(ValueError):
                binding.original_source(current, path, profile=wrong)
            wrong = copy.deepcopy(profile)
            wrong["source_transitions"][path]["original_blob"] = "0"*40
            with self.assertRaises(ValueError):
                binding.original_source(current, path, profile=wrong)
        with self.assertRaises(ValueError):
            binding.original_source((ROOT/binding.toolchain.SELFHOST).read_bytes(),
                                    binding.toolchain.SELFHOST, profile=profile)

    def test_original_source_inverse_requires_every_ordered_edit(self):
        profile = binding.load_profile(ROOT)
        path = binding.BOOT+"service_slot_lease_install_bind.hepta"
        raw = (ROOT/path).read_bytes()
        for transform in (lambda rows: rows[:-1], lambda rows: rows+[rows[0]],
                          lambda rows: list(reversed(rows))):
            altered = copy.deepcopy(profile)
            row = altered["source_transitions"][path]
            row["hunks"] = transform(row["hunks"])
            with self.assertRaises(ValueError):
                binding.original_source(raw, path, profile=altered)

    def test_complete_binder_layout_changes_only_derived_extents(self):
        profile = binding.load_profile(ROOT)
        old = next(row for row in binding.history(ROOT)["products"]
                   if row["name"] == "hia-service-slot-lease-install-bind")
        layout = binding.product_layout(old, profile["compiled"])
        before = bytes.fromhex(old["layout"]["prefix_hex"])
        after = bytes.fromhex(layout["prefix_hex"])
        self.assertEqual(len(before), 489)
        self.assertEqual(before[:96]+before[112:], after[:96]+after[112:])
        self.assertNotEqual(before[96:112], after[96:112])
        self.assertEqual(layout["bodies"][0]["bytes"] - old["layout"]["bodies"][0]["bytes"], 2467)
        self.assertEqual(layout["bodies"][0]["offset"], 489)
        self.assertEqual(layout["rel32_holes"], [338])
        prefix = next(row for row in profile["graph"]["prefix_bindings"] if row["changed"])
        body = next(row for row in profile["graph"]["body_bindings"] if row["changed"])
        self.assertEqual((prefix["node"], body["node"]), (323, 325))
        self.assertEqual(body["before_args"], [216, 489, 172376])
        self.assertEqual(body["after_args"], [216, 489, 174843])

    def test_partial_source_only_transition_is_rejected(self):
        profile = binding.load_profile(ROOT)
        published, nodes = binding.toolchain.parse_graph(graph())
        for edit in profile["graph"]["edits"]:
            if edit["role"].endswith("_product") or edit["field"] in ("complete_prefix", "complete_body_slice"):
                index = edit["node"]
                operation, handle, args, payload = nodes[index]
                if operation == 12:
                    nodes[index] = (operation, handle, args, bytes.fromhex(edit["before_hex"]))
                else:
                    nodes[index] = (operation, handle, tuple(edit["before_args"]), payload)
        partial = binding.toolchain.encode_graph(published, nodes)
        with self.assertRaises(ValueError):
            binding.bind_graph(partial, root=ROOT)
        with self.assertRaises(ValueError):
            binding.rewrite(partial, profile, binding.history(ROOT), inverse=True)

    def test_every_identity_retains_only_its_original_typed_consumers(self):
        profile = binding.load_profile(ROOT)
        previous = binding.inverse_graph(graph(), root=ROOT)
        published, nodes = binding.toolchain.parse_graph(previous)
        for identity in profile["graph"]["identity_bindings"]:
            changed = list(nodes)
            index = identity["consumers"][0]
            changed[index] = (16, 2048, (identity["handle"],), b"")
            with self.subTest(role=identity["role"], field=identity["field"]), self.assertRaises(ValueError):
                binding.rewrite(binding.toolchain.encode_graph(published, changed), profile, binding.history(ROOT))
        # Adding an extra consumer also fails when the original comparisons remain.
        identity = profile["graph"]["identity_bindings"][0]
        changed = list(nodes)
        changed[0] = (12, 1, (), b"")
        index = next(i for i, node in enumerate(changed)
                     if node[0] == 16 and i > identity["node"])
        op, handle, args, payload = changed[index]
        changed[index] = (op, handle, args+(identity["handle"],), payload)
        with self.assertRaises(ValueError):
            binding.rewrite(binding.toolchain.encode_graph(published, changed), profile, binding.history(ROOT))

    def test_all_prefix_and_body_comparisons_remain_complete_and_exclusive(self):
        profile = binding.load_profile(ROOT)
        previous = binding.inverse_graph(graph(), root=ROOT)
        published, nodes = binding.toolchain.parse_graph(previous)
        for key in ("prefix_bindings", "body_bindings"):
            for row in profile["graph"][key]:
                changed = list(nodes)
                changed[row["consumers"][0]] = (16, 2048, (row["handle"],), b"")
                with self.subTest(kind=key, name=row["name"]), self.assertRaises(ValueError):
                    binding.rewrite(binding.toolchain.encode_graph(published, changed), profile, binding.history(ROOT))
        for index in (323, 325):
            changed = list(nodes)
            op, handle, args, payload = changed[index]
            changed[index] = (op, handle, (args[0], args[1], args[2]-1), payload) if op == 15 else (
                op, handle, args, payload[:128]+bytes([payload[128]^1])+payload[129:])
            with self.subTest(node=index), self.assertRaises(ValueError):
                binding.rewrite(binding.toolchain.encode_graph(published, changed), profile, binding.history(ROOT))

    def test_named_source_and_compilation_roles_are_resolved(self):
        profile = binding.load_profile(ROOT)
        previous = binding.inverse_graph(graph(), root=ROOT)
        published, nodes = binding.toolchain.parse_graph(previous)
        for handle in (6, 7, 11, 18, 19, 23):
            changed = list(nodes)
            index = next(i for i, node in enumerate(changed) if node[1] == handle)
            op, out, args, payload = changed[index]
            changed[index] = (op, out, (args[0], (args[1]+1)%12, args[2]), payload)
            with self.subTest(handle=handle), self.assertRaises(ValueError):
                binding.rewrite(binding.toolchain.encode_graph(published, changed), profile, binding.history(ROOT))
        changed = list(nodes)
        op, handle, args, payload = changed[1]
        changed[1] = (op, handle, args, payload.replace(
            b"service_slot_lease_capsule.hepta", b"service_slot_lease_capsule.other"))
        with self.assertRaises(ValueError):
            binding.rewrite(binding.toolchain.encode_graph(published, changed), profile, binding.history(ROOT))

    def test_second_capture_compilation_and_original_byte_comparisons_are_pinned(self):
        profile = binding.load_profile(ROOT)
        previous = binding.inverse_graph(graph(), root=ROOT)
        published, nodes = binding.toolchain.parse_graph(previous)
        for index in (27, 28, *range(53, 77)):
            changed = list(nodes)
            op, handle, args, payload = changed[index]
            if index == 27:
                changed[index] = (op, handle, args, payload.replace(b"unit-2.hepta", b"unit-X.hepta"))
            elif index == 28:
                changed[index] = (op, handle, (2,), payload)
            else:
                changed[index] = (op, handle, (args[0], args[0]), payload)
            with self.subTest(node=index), self.assertRaises(ValueError):
                binding.bind_graph(binding.toolchain.encode_graph(published, changed), root=ROOT)

    def test_full_graph_authentication_rejects_other_domains_and_unreviewed_bytes(self):
        current = graph()
        previous = binding.inverse_graph(current, root=ROOT)
        for raw in (current+b" ", current[:-1], previous+b"\0",
                    bytes([current[0]^1])+current[1:], graph("service_slot_lease")):
            with self.subTest(size=len(raw)), self.assertRaises(ValueError):
                binding.bind_graph(raw, root=ROOT)
        with self.assertRaises(ValueError):
            binding.inverse_graph(previous, root=ROOT)
        with self.assertRaises(ValueError):
            binding.toolchain.bind_graph(current, binding.STAGE,
                profile=binding.toolchain.load_profile(ROOT))

    def test_missing_duplicate_false_or_unreviewed_relation_fields_are_rejected(self):
        profile = binding.load_profile(ROOT)
        previous = binding.inverse_graph(graph(), root=ROOT)
        for key in ("identity_bindings", "prefix_bindings", "body_bindings", "edits"):
            for duplicate in (False, True):
                changed = copy.deepcopy(profile)
                rows = changed["graph"][key]
                changed["graph"][key] = rows+[rows[0]] if duplicate else rows[:-1]
                with self.subTest(key=key, duplicate=duplicate), self.assertRaises(ValueError):
                    binding.rewrite(previous, changed, binding.history(ROOT))
        for key, value in (("subject", 19), ("after_hex", "00"*32), ("changed", False)):
            changed = copy.deepcopy(profile)
            # The first relation is a changed digest; False cannot describe it.
            row = next(row for row in changed["graph"]["identity_bindings"] if row["changed"])
            row[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                binding.rewrite(previous, changed, binding.history(ROOT))

    def test_full_profile_historical_authors_and_every_physical_source_are_pinned(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            inputs(root)
            for relative in (binding.PROFILE_PATH, binding.HISTORY_PATH,
                             *binding.LEGACY_FILES, *binding.load_profile(ROOT)["source_files"]):
                path = root/relative
                original = path.read_bytes()
                path.write_bytes(original+b"\n")
                with self.subTest(path=relative), self.assertRaises(ValueError):
                    binding.load_profile(root)
                path.write_bytes(original)

    def test_all_inputs_are_admitted_before_any_graph_is_written(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            inputs(root)
            for stage in binding.toolchain.STAGES:
                raw = graph(stage)
                if stage == binding.STAGE:
                    raw = binding.inverse_graph(raw, root=ROOT)
                path = root/binding.BOOT/("release_stage_"+stage+".hiastd")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            with self.assertRaisesRegex(ValueError, "require explicit"):
                binding.prepare(root)
            before = graph(root=root)
            broken = root/binding.BOOT/"release_stage_generation_root.hiastd"
            original = broken.read_bytes()
            broken.write_bytes(original+b" ")
            with self.assertRaises(ValueError):
                binding.prepare(root, write=True)
            self.assertEqual(graph(root=root), before)
            broken.write_bytes(original)
            report = binding.prepare(root, write=True)
            self.assertEqual(binding.prepare(root), report)
            for stage in binding.toolchain.STAGES:
                self.assertEqual(graph(stage, root), graph(stage))


class OriginalCatalogSuite(unittest.TestSuite):
    """Execute the exact 32 prior tests on their complete inverse graph domain."""
    def countTestCases(self):
        return 32

    def run(self, result, debug=False):
        binding.load_profile(ROOT)
        original_path = ROOT/"tests/test_hia_native_generation_catalog_binding.py"
        original = original_path.read_bytes()
        binding.require(binding.pin(original) == binding.LEGACY_FILES[
            "tests/test_hia_native_generation_catalog_binding.py"],
            "complete original catalog controls changed")
        with tempfile.TemporaryDirectory(prefix="hia-service-entry-prior-") as folder:
            root = Path(folder)
            inputs(root)
            support = catalog_support(root)
            for stage in binding.toolchain.STAGES:
                raw = graph(stage)
                if stage == binding.STAGE:
                    raw = binding.inverse_graph(raw, root=ROOT)
                else:
                    binding.require(binding.retained_graph(raw, stage, root=ROOT) == raw,
                                    "retained catalog graph domain differs")
                path = root/binding.BOOT/("release_stage_"+stage+".hiastd")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            module = types.ModuleType("original_catalog_service_entry_tests")
            module.__file__ = str(root/"tests/test_hia_native_generation_catalog_binding.py")
            exec(compile(original, str(original_path), "exec"), module.__dict__)
            module.ROOT = root
            suite = unittest.defaultTestLoader.loadTestsFromModule(module)
            binding.require(suite.countTestCases() == 32,
                            "complete original catalog control inventory changed")
            suite.run(result, debug=debug)
            for relative, (raw, mode) in support.items():
                binding.require((ROOT/relative).read_bytes() == raw
                                and (root/relative).read_bytes() == raw
                                and stat.S_IMODE((ROOT/relative).stat().st_mode) == mode,
                                "complete catalog support changed before terminal readback")
        return result


def load_tests(loader, tests, pattern):
    tests.addTest(OriginalCatalogSuite())
    return tests


if __name__ == "__main__":
    unittest.main()
