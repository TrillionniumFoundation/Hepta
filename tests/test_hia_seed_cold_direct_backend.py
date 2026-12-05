"""Current direct-register source, history, construction and descriptor controls."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class DirectBackendSourceTests(unittest.TestCase):
    def test_exact_qualified_source_and_entire_parent_inverse(self):
        from tools.generate_hia_seed_cold_sha_backend import program as parent
        from tools.generate_hia_seed_cold_direct_backend import program, render, restore_parent, SOURCE
        self.assertEqual(restore_parent(program(), parent()), parent())
        raw = render()
        self.assertEqual((len(raw), sha256(raw).hexdigest()),
                         (229829, "27debb2e6068bc4b23b03c78b340c27deede4ace7aa203a638665aee4168e10e"))
        self.assertEqual((ROOT / SOURCE).read_bytes(), raw)

    def test_original_admission_and_every_unmodified_function(self):
        from tools.generate_hia_seed_cold_sha_backend import program as parent
        from tools.generate_hia_seed_cold_direct_backend import program, CHANGED, REMOVED
        before = {n.name: n for n in ast.parse(parent()).body}
        after = {n.name: n for n in ast.parse(program()).body}
        self.assertEqual(len(after), 64)
        for name in before.keys() - set(CHANGED) - set(REMOVED):
            self.assertEqual(ast.dump(before[name]), ast.dump(after[name]), name)
        self.assertEqual(ast.dump(before["seed_cold_sha_backend"]),
                         ast.dump(after["seed_cold_sha_backend"]))

    def test_unknown_parent_and_successor_are_rejected(self):
        from tools.generate_hia_seed_cold_sha_backend import program as parent
        from tools.generate_hia_seed_cold_direct_backend import program, specialize, restore_parent
        for raw in (parent() + "\n", parent().replace("1048576", "1048577", 1)):
            with self.assertRaises(ValueError):
                specialize(raw)
        with self.assertRaises(ValueError):
            restore_parent(program() + "\n", parent())

    def test_actual_native_author_stays_inside_original_budgets(self):
        from tools.generate_hia_seed_cold_direct_backend import program
        from tools.generate_hia_worker_config_json import document
        doc = document(program(), "seed_cold_sha_direct_backend")
        self.assertEqual(len(doc["functions"]), 64)
        self.assertLessEqual(max(len(b["params"]) for f in doc["functions"] for b in f["blocks"]), 16)
        self.assertLessEqual(834000 + 9 * 32, 835000)
        self.assertLess(835080, 900000)
        maximum = (1048576 - 64 - 8) // 64
        self.assertLessEqual(900000 + maximum * 8, 1048576)

    def test_complete_original_qualifier_is_recovered_without_losing_cases(self):
        from tools.qualify_hia_seed_cold_direct_backend import qualified_source, EDITS, PREDECESSOR_SHA256
        original, current = qualified_source()
        for before, after in reversed(EDITS):
            self.assertEqual(current.count(after), 1)
            current = current.replace(after, before)
        self.assertEqual(current.encode(), original)
        self.assertEqual(sha256(original).hexdigest(), PREDECESSOR_SHA256)
        self.assertIn(b"for extent in(0,1,7,8,23)", original)
        self.assertIn(b'qualify(old_path,new_path,out/"complete-original-sha")', original)


class DirectConstructionTests(unittest.TestCase):
    def test_all_three_compiler_profiles_execute_and_the_current_image_is_selected(self):
        from tools import generate_hia_cold_toolchain_build as build
        b = build.Build(ROOT)
        build.stage_semantic(b)
        build.stage_orchestration(b)
        stage = b.stages[1]
        rows = stage.p.describe()
        handles = []
        for profile in ("cold-endian-shift", "cold-sha", "cold-direct"):
            matches = [r for r in rows if r["operation"] == 5 and r["label"] ==
                       "cold_sha256_nonalias_rolling:independent-" + profile + "-machine-emission"]
            self.assertEqual(len(matches), 1, profile)
            self.assertEqual(matches[0]["args"][0], stage.seeds[profile])
            handles.append(stage.flats[("cold_sha256_nonalias_rolling", profile)])
        self.assertEqual(len(set(handles)), 3)
        packing = [r for r in rows if r["label"] ==
                   "cold-SHA-exact-alias-dispatch-and-independent-policies:actual-lengths"]
        self.assertEqual(len(packing), 1)
        self.assertEqual(packing[0]["args"][-2:],
                         [stage.flats[("cold_sha256_stream", "word")], handles[-1]])
        self.assertLessEqual(max(len(s.bindings) for s in b.stages), 64)

    def test_post_cold_build_constructs_the_current_backend_from_original_roots(self):
        from tools import generate_hia_cold_toolchain_build as build
        from tools import generate_hia_cold_source_bootstrap as post
        b = build.Build(ROOT, plan_prefix=post.PLANS)
        stage = post.independent_roots(b.stage("source-bootstrap"))
        build.cold_sha(stage)
        self.assertFalse(any(r["kind"] == 2 for r in stage.bindings))
        rows = stage.p.describe()
        matches = [r for r in rows if r["operation"] == 5 and r["label"] ==
                   "seed_cold_direct_backend:independent-v1-machine-emission"]
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["args"][0], stage.bound[(0, 2)])
        self.assertIn("cold-direct", stage.seeds)
        self.assertLessEqual(len(stage.bindings), 64)

    def test_exact_preseed_source_and_both_complete_earlier_domains_remain_admitted(self):
        from tools import construct_hia_native_distribution_frontend as frontend
        current = (ROOT / "tools/hia_native_cold_preseed.py").read_bytes()
        previous = frontend.cold_sha_predecessor(current)
        original = previous
        for after, before in frontend.COLD_SHA_PRESEED_INVERSE:
            self.assertEqual(original.count(after), 1)
            original = original.replace(after, before)
        expected = (frontend.COLD_DIRECT_PRESEED_PIN, frontend.COLD_SHA_PRESEED_PIN,
                    frontend.PRESEED_PIN)
        for raw, expected_pin in zip((current, previous, original), expected):
            self.assertEqual((len(raw), sha256(raw).hexdigest()), expected_pin)
            with tempfile.TemporaryDirectory() as area:
                root = Path(area)
                (root / "tools").mkdir()
                (root / "tools/hia_native_cold_preseed.py").write_bytes(raw)
                capture = frontend.Capture()
                actual = frontend.load_actual_preseed(root, capture)
                self.assertEqual(tuple(actual.ROOT_NAMES), frontend.ROOT_NAMES)
                capture.verify()
        for raw in (current + b"\n", current.replace(b"timeout=30", b"timeout=31", 1)):
            with self.assertRaises(ValueError):
                frontend.cold_sha_predecessor(raw)


class DirectSourceAuthorityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.capture_hia_native_source_manifest import WORKER_BOOTSTRAP_SOURCE_PATHS
        # All original 1901-path assertions execute in their complete predecessor domain.
        cls.paths = [name for name in json.loads((ROOT / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes())["paths"]
                     if name not in WORKER_BOOTSTRAP_SOURCE_PATHS]

    def test_exact_current_domain_extends_the_complete_1900_path_predecessor(self):
        from tools.capture_hia_native_source_manifest import validate_source_paths, DIRECT_COLD_SHA_SOURCE_PATHS
        self.assertEqual(DIRECT_COLD_SHA_SOURCE_PATHS,
                         ("examples/hia_bootstrap/seed_cold_direct_backend.hepta",))
        old = [n for n in self.paths if n not in DIRECT_COLD_SHA_SOURCE_PATHS]
        self.assertEqual(len(self.paths), 1901)
        self.assertEqual(len(old), 1900)
        self.assertEqual(sha256("".join(n + "\n" for n in old).encode()).hexdigest(),
                         "65a7ed98a25ebb4e05682535227452d38715841341968a0058302e3fe97788b5")
        validate_source_paths(self.paths)
        validate_source_paths(old)

    def test_every_predecessor_path_is_required_at_the_same_current_count(self):
        from tools.capture_hia_native_source_manifest import validate_source_paths, DIRECT_COLD_SHA_SOURCE_PATHS
        old = [n for n in self.paths if n not in DIRECT_COLD_SHA_SOURCE_PATHS]
        for i, name in enumerate(old):
            changed = sorted([n for n in self.paths if n != name] +
                             ["unreviewed/direct-replacement-" + str(i) + ".hepta"])
            with self.subTest(path=name), self.assertRaises(ValueError):
                validate_source_paths(changed)
        for changed in (list(reversed(self.paths)), self.paths + [self.paths[0]],
                        sorted(n + ".unreviewed" if n in DIRECT_COLD_SHA_SOURCE_PATHS else n for n in self.paths)):
            with self.assertRaises(ValueError):
                validate_source_paths(changed)

    def test_complete_current_git_and_descriptor_capture(self):
        from tools.capture_hia_native_source_manifest import capture
        import struct
        import subprocess
        from unittest import mock
        with tempfile.TemporaryDirectory() as area:
            root = Path(area).resolve()
            source = root / "source"
            source.mkdir()
            for name in self.paths:
                p = source / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(("complete direct domain fixture: " + name + "\n").encode())
                p.chmod(0o644)
            (source / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json").write_text(json.dumps({
                "schema": "hepta.hia.native-source-authority.v1", "paths": self.paths}) + "\n")
            def git(*args):
                return subprocess.check_output(["/usr/bin/git", "--no-replace-objects", "-C", str(source), *args],
                                               stderr=subprocess.STDOUT)
            git("init", "-q")
            git("add", "--all")
            git("-c", "user.name=Direct source test", "-c", "user.email=source-test@example.invalid",
                "-c", "commit.gpgsign=false", "commit", "-qm", "complete direct source domain")
            with mock.patch("builtins.print"):
                report = capture(source, git("rev-parse", "HEAD").decode().strip(),
                                 git("rev-parse", "HEAD^{tree}").decode().strip(), root / "capture")
            self.assertEqual([row["path"] for row in report["files"]], self.paths)
            self.assertTrue(report["all_git_blob_and_descriptor_bytes_verified"])
            self.assertEqual(report["source_before"], report["source_after"])
            self.assertEqual(struct.unpack_from("<Q", (root / "capture/source-manifest.hiasxm").read_bytes(), 8)[0],
                             1901)
            self.assertEqual(git("status", "--porcelain=v1"), b"")

    def test_complete_original_source_suite_has_an_explicit_historical_domain(self):
        from tools.hia_cold_direct_profile_history import load_history, PREDECESSOR_PINS
        history = load_history(ROOT)
        self.assertEqual(history["original_test_count"], 10)
        self.assertEqual(history["base"], "cf5b0fa1d1e966bb6d3fd453c4a28075ee1b0843")
        rows = {r["path"]: r for r in history["files"]}
        for name, expected in PREDECESSOR_PINS.items():
            self.assertEqual((rows[name]["bytes"], rows[name]["sha256"]), expected)


def load_tests(loader, tests, pattern):
    from tools.hia_cold_register_source_history import predecessor_suite
    from tests import test_hia_seed_cold_register_backend as current
    return unittest.TestSuite([
        predecessor_suite(loader, ROOT),
        loader.loadTestsFromTestCase(DirectConstructionTests),
        loader.loadTestsFromTestCase(DirectSourceAuthorityTests),
        loader.loadTestsFromModule(current),
    ])


if __name__ == "__main__":
    unittest.main()
