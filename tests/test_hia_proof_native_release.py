"""Data-only controls for proof recipe source custody and exact compiler capsules."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import os
import json
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import generate_hia_proof_native_release as proof
from tools.generate_hia_native_controller_release import current_source_compiler


HISTORICAL = {
    "bytes": 813129,
    "sha256": "494833999e25ac74ea6ad1de41235c01bfa036951f212604026cb8be686c78af",
}
CURRENT = {
    "bytes": 814475,
    "sha256": "d3f6ad17b19c179fa799e80d0220e2c20cfe17af2a007b40dd04c16219818073",
}
COLD_FLAT = {
    "bytes": 641344,
    "sha256": "acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9",
}


class CompilerCapsuleTests(unittest.TestCase):
    def test_only_the_two_exact_capsule_declarations_map_to_current(self):
        for value in (HISTORICAL, CURRENT):
            before = deepcopy(value)
            self.assertEqual(current_source_compiler(value), CURRENT)
            self.assertEqual(value, before)

    def test_cold_flat_and_unknown_or_partial_capsules_are_not_admitted(self):
        for value in (
            COLD_FLAT, None, {}, {"bytes": CURRENT["bytes"]},
            {**CURRENT, "bytes": CURRENT["bytes"] + 1},
            {**CURRENT, "sha256": "0" * 64},
            {**CURRENT, "path": "unreviewed-capsule"},
        ):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "unqualified source-compiler"):
                    current_source_compiler(value)


class RetainedKitViewTests(unittest.TestCase):
    @staticmethod
    def evaluate(nodes, capsule):
        values = {}
        for operation, identity, args, payload in nodes:
            if operation == 11:
                value = capsule
            elif operation == 12:
                value = payload
            elif operation == 17:
                value = len(values[args[0]]).to_bytes(8, "little")
            elif operation == 13:
                value = sha256(values[args[0]]).digest()
            elif operation == 15:
                value = values[args[0]][args[1]:args[1] + args[2]]
            elif operation == 8:
                if values[args[0]] != values[args[1]]:
                    return False
                continue
            else:
                raise AssertionError("unexpected operation in independent kit guard control")
            values[identity] = value
        return True

    def test_full_extent_and_original_body_digest_are_both_retained(self):
        body = b"original executable body"
        capsule = body + b"metadata" * 8
        wanted = {"bytes": len(body), "sha256": sha256(body).hexdigest()}
        recipe = proof.ControllerRecipe()
        view = recipe.import_product("test-kit")
        proof.pin(recipe, view, wanted)
        recipe.literal(b"later unrelated data")
        original_handles = {node[1] for node in recipe.nodes if node[1]}
        original_checks = sum(node[0] == 8 for node in recipe.nodes)
        proof.retain_kit_image_checks(recipe, ((view, wanted),))
        self.assertTrue(self.evaluate(recipe.nodes, capsule))
        self.assertTrue(original_handles <= {node[1] for node in recipe.nodes if node[1]})
        self.assertEqual(sum(node[0] == 8 for node in recipe.nodes), original_checks + 1)
        for changed in (capsule[:-1], capsule + b"x", b"X" + capsule[1:]):
            with self.subTest(bytes=len(changed)):
                self.assertFalse(self.evaluate(recipe.nodes, changed))

    def test_missing_original_body_checks_cannot_be_silently_rewritten(self):
        wanted = {"bytes": 8, "sha256": sha256(b"original").hexdigest()}
        recipe = proof.ControllerRecipe()
        view = recipe.import_product("test-kit")
        proof.pin(recipe, view, wanted)
        recipe.nodes.pop()
        before = list(recipe.nodes)
        with self.assertRaisesRegex(ValueError, "retained proof kit body checks differ"):
            proof.retain_kit_image_checks(recipe, ((view, wanted),))
        self.assertEqual(recipe.nodes, before)


class ProofSourceCustodyTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.record = {"compiler": deepcopy(HISTORICAL), "source_files": {}, "modules": []}
        for index in range(40):
            name = (f"examples/hia_bootstrap/test_unit_{index:02}.hepta" if index < 37
                    else f"tools/test_adapter_{index:02}.S")
            raw = ("retained source " + str(index) + "\n").encode()
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            pin = {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
            self.record["source_files"][name] = pin
            if index < 37:
                self.record["modules"].append({"path": name, "source": deepcopy(pin)})
        self.first_name = self.record["modules"][0]["path"]
        self.first_path = self.root / self.first_name

    def test_complete_source_map_has_full_physical_identities(self):
        captured = proof.source_snapshot(self.record, self.root)
        self.assertEqual(set(captured), set(self.record["source_files"]))
        self.assertEqual(len(captured), 40)
        for name, row in captured.items():
            self.assertEqual(row["pin"], self.record["source_files"][name])
            self.assertEqual(len(row["identity"]), 9)

    def test_byte_drift_reports_both_full_pins(self):
        previous = self.record["source_files"][self.first_name]
        raw = b"changed complete source\n"
        self.first_path.write_bytes(raw)
        with self.assertRaises(ValueError) as caught:
            proof.source_snapshot(self.record, self.root)
        message = str(caught.exception)
        self.assertIn(self.first_name, message)
        self.assertIn(previous["sha256"], message)
        self.assertIn(sha256(raw).hexdigest(), message)

    def test_same_bytes_with_changed_metadata_are_visible_to_the_bookend(self):
        before = proof.source_snapshot(self.record, self.root)
        info = self.first_path.stat()
        os.utime(self.first_path, ns=(info.st_atime_ns, info.st_mtime_ns + 1))
        after = proof.source_snapshot(self.record, self.root)
        self.assertEqual(before[self.first_name]["pin"], after[self.first_name]["pin"])
        self.assertNotEqual(before, after)

    def test_missing_source_and_incomplete_domains_are_rejected(self):
        self.first_path.unlink()
        with self.assertRaisesRegex(ValueError, "cannot be captured"):
            proof.source_snapshot(self.record, self.root)
        incomplete = deepcopy(self.record)
        incomplete["source_files"].pop(next(reversed(incomplete["source_files"])))
        with self.assertRaisesRegex(ValueError, "40 sources and 37 modules"):
            proof.source_snapshot(incomplete, self.root)

    def test_module_source_pin_cannot_disagree_with_the_source_map(self):
        changed = deepcopy(self.record)
        changed["modules"][0]["source"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "module source differs"):
            proof.source_snapshot(changed, self.root)

    def test_resource_path_escape_and_nonstring_path_are_rejected(self):
        for bad_name in ("../outside.S", "/outside.S", "tools/../outside.S", None):
            changed = deepcopy(self.record)
            last = next(reversed(changed["source_files"]))
            changed["source_files"][bad_name] = changed["source_files"].pop(last)
            with self.subTest(name=bad_name):
                with self.assertRaisesRegex(ValueError, "canonical relative path"):
                    proof.source_snapshot(changed, self.root)

    def test_symlink_and_hard_link_sources_are_rejected(self):
        saved = self.root / "saved-source"
        self.first_path.rename(saved)
        self.first_path.symlink_to(saved)
        with self.assertRaisesRegex(ValueError, "symlink component"):
            proof.source_snapshot(self.record, self.root)
        self.first_path.unlink()
        os.link(saved, self.first_path)
        with self.assertRaisesRegex(ValueError, "single-link regular"):
            proof.source_snapshot(self.record, self.root)

    def test_source_drift_refuses_before_builder_or_recipe_publication(self):
        target = self.root / proof.RECIPE
        target.write_bytes(b"original recipe must remain unchanged")
        self.first_path.write_bytes(b"source drift\n")
        with patch.object(proof, "ROOT", self.root), \
                patch.object(proof, "declaration", return_value=(b"{}", self.record)), \
                patch.object(proof, "ControllerRecipe") as builder:
            with self.assertRaisesRegex(ValueError, "proof source pin differs"):
                proof.main()
            builder.assert_not_called()
        self.assertEqual(target.read_bytes(), b"original recipe must remain unchanged")


class SeparateProofDeclarationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.raw = (proof.ROOT / proof.RECEIPT).read_bytes()
        self.record = json.loads(self.raw)
        self.name = "docs/current-proof-qualified.json"
        self.path = self.root / self.name
        self.path.parent.mkdir()
        self.path.write_bytes(self.raw)

    def test_selected_declaration_uses_its_explicit_root_and_complete_bytes(self):
        with patch.object(proof, "ROOT", self.root / "unused"):
            raw, record = proof.declaration(root=self.root, receipt=self.name)
        self.assertEqual(raw, self.raw)
        self.assertEqual(record, self.record)

    def test_pending_unbound_or_reordered_original_groups_cannot_author_a_recipe(self):
        changed = []
        pending = deepcopy(self.record)
        pending["component_qualified"] = False
        changed.append(pending)
        unbound = deepcopy(self.record)
        unbound["original_groups"][0]["current_products_bound"] = False
        changed.append(unbound)
        reordered = deepcopy(self.record)
        reordered["original_groups"].reverse()
        changed.append(reordered)
        for record in changed:
            self.path.write_text(json.dumps(record))
            with self.subTest(record=record["original_groups"][0]["script"]):
                with patch.object(proof, "ControllerRecipe") as builder:
                    with self.assertRaises(AssertionError):
                        proof.build_recipe(root=self.root, receipt=self.name)
                    builder.assert_not_called()

    def test_separate_declaration_cannot_overwrite_the_retained_recipe_by_default(self):
        retained = self.root / proof.RECIPE
        retained.parent.mkdir(parents=True)
        retained.write_bytes(b"retained recipe remains")
        with patch.object(proof, "build_recipe") as build:
            with self.assertRaisesRegex(ValueError, "separate recipe output"):
                proof.main(["--source", str(self.root), "--declaration", self.name])
            build.assert_not_called()
        self.assertEqual(retained.read_bytes(), b"retained recipe remains")

    def test_alternate_receipt_cannot_escape_the_source_or_follow_a_symlink(self):
        with self.assertRaisesRegex(ValueError, "canonical relative path"):
            proof.declaration(root=self.root, receipt="../outside.json")
        link = self.root / "docs/linked.json"
        link.symlink_to(self.path)
        with self.assertRaisesRegex(ValueError, "symlink component"):
            proof.declaration(root=self.root, receipt="docs/linked.json")


class CurrentProofSourceProfileTests(unittest.TestCase):
    def test_real_git_profile_stays_unqualified_and_refuses_changed_source(self):
        from tools.generate_hia_proof_source_profile import current_source_profile
        original_raw = (proof.ROOT / proof.RECEIPT).read_bytes()
        original = json.loads(original_raw)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in (*original["source_files"], proof.RECEIPT):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(proof.ROOT / name, target)
            env = {
                **os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null",
                "GIT_AUTHOR_NAME": "Proof source control", "GIT_AUTHOR_EMAIL": "proof@example.invalid",
                "GIT_COMMITTER_NAME": "Proof source control", "GIT_COMMITTER_EMAIL": "proof@example.invalid",
            }

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(root), *args], env=env,
                    capture_output=True, check=True, timeout=30,
                ).stdout.decode().strip()

            git("init", "-q")
            git("add", "--", *original["source_files"], proof.RECEIPT)
            git("-c", "commit.gpgsign=false", "commit", "-q", "-m", "Current proof input fixture")
            head, tree = git("rev-parse", "HEAD"), git("rev-parse", "HEAD^{tree}")
            profile = current_source_profile(root, expected_head=head, expected_tree=tree)
            self.assertEqual(profile["source_file_count"], 40)
            self.assertEqual(profile["module_count"], 37)
            self.assertEqual(set(profile["source_files"]), set(original["source_files"]))
            self.assertTrue(profile["source_bytes_git_objects_modes_and_identities_checked"])
            self.assertEqual([row["script"] for row in profile["original_script_authority"]],
                             list(proof.ORIGINAL_GROUPS))
            for key in ("native_executed", "current_proof_native_construction_passed",
                        "original_twenty_groups_qualified", "recipe_generation_allowed_by_this_profile",
                        "whole_native_delivery_qualified"):
                self.assertIs(profile[key], False)
            candidate = root / "docs/source-input-profile.json"
            candidate.write_text(json.dumps(profile))
            with patch.object(proof, "ControllerRecipe") as builder:
                with self.assertRaises(AssertionError):
                    proof.build_recipe(root=root, receipt="docs/source-input-profile.json")
                builder.assert_not_called()
            first = root / next(iter(original["source_files"]))
            first.write_bytes(first.read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "proof source pin differs"):
                current_source_profile(root, expected_head=head, expected_tree=tree)
            self.assertEqual((root / proof.RECEIPT).read_bytes(), original_raw)


if __name__ == "__main__":
    unittest.main()
