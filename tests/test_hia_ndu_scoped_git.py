"""Exact Git source custody tests; deliberately no native build claims."""
from hashlib import sha1
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools.build_hia_ndu_bridge import _scoped_git_members, _scoped_tree_members


PATHS = ["codex-rs/hepta-ndu", "codex-rs/hepta-contracts", "codex-rs/hepta-types"]
FILES = {"codex-rs/Cargo.toml": b"[workspace]\n",
         **{path + "/Cargo.toml": b"[package]\n" for path in PATHS},
         **{path + "/src/lib.rs": (path + "\n").encode() for path in PATHS},
         PATHS[1] + "/fixtures/raw": b"\xff\x00\n"}


def git(repo, *args):
    return subprocess.check_output(["git", *args], cwd=repo,
                                   env=dict(os.environ, GIT_NO_LAZY_FETCH="1"))


class ScopedGitTests(unittest.TestCase):
    def test_actual_full_and_partial_source_closure_without_unselected_blob(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            git(repo, "init", "-q")
            for name, data in {**FILES, "unselected-metadata": b"unrelated fixture only"}.items():
                dst = repo / name
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(data)
            git(repo, "add", ".")
            git(repo, "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid",
                "commit", "-qm", "fixture")
            commit = git(repo, "rev-parse", "HEAD").decode().strip()
            self.assertEqual(_scoped_git_members(repo, commit, PATHS), FILES)
            # Remove only the actual unrelated loose test-fixture blob.
            # Leave original commit/tree and all selected blobs unchanged.
            oid = git(repo, "rev-parse", "HEAD:unselected-metadata").decode().strip()
            (repo / ".git" / "objects" / oid[:2] / oid[2:]).unlink()
            self.assertNotEqual(subprocess.run(["git", "cat-file", "-e", oid], cwd=repo,
                                               capture_output=True).returncode, 0)
            self.assertEqual(_scoped_git_members(repo, commit, PATHS), FILES)
            # Remove one actual selected fixture blob; never allow lazy fetch
            # or a partially populated successful source inventory.
            oid = git(repo, "rev-parse", "HEAD:" + PATHS[1] + "/fixtures/raw").decode().strip()
            (repo / ".git" / "objects" / oid[:2] / oid[2:]).unlink()
            with self.assertRaises((ValueError, subprocess.CalledProcessError)):
                _scoped_git_members(repo, commit, PATHS)

    def row(self, path, mode=b"100644", kind=b"blob"):
        oid = b"a" * 40
        return mode + b" " + kind + b" " + oid + b"\t" + path.encode() + b"\0"

    def test_tree_enforces_exact_regular_member_scope_and_manifest_set(self):
        tree = b"".join(self.row(path) for path in FILES)
        self.assertEqual(set(_scoped_tree_members(tree, PATHS)), set(FILES))
        controls = [
            tree + self.row("secret-unselected"),
            tree + self.row(PATHS[0] + "/../outside"),
            tree + self.row(PATHS[0] + "/x\\y"),
            tree + self.row(PATHS[0] + "/x", mode=b"120000"),
            tree + self.row(PATHS[0] + "/x", mode=b"160000", kind=b"commit"),
            tree + self.row(PATHS[0] + "/src/lib.rs"),
            tree + self.row(PATHS[0] + "/src"),
            b"".join(self.row(p) for p in FILES if p != "codex-rs/Cargo.toml"),
        ]
        for control in controls:
            with self.subTest(control=controls.index(control)), self.assertRaises(ValueError):
                _scoped_tree_members(control, PATHS)

    def test_batch_byte_hash_missing_trailing_or_over_bound_refused(self):
        data = b"same"
        oid = sha1(b"blob 4\0" + data).hexdigest().encode()
        tree = b"".join(b"100644 blob " + oid + b"\t" + name.encode() + b"\0" for name in FILES)
        header = oid + b" blob 4\n"
        size = header
        frame = header + data + b"\n"
        with patch("tools.build_hia_ndu_bridge.subprocess.check_output",
                   side_effect=[tree, size, frame]):
            self.assertEqual(_scoped_git_members(None, "fixture", PATHS), {name:data for name in FILES})
        for check, blob in ((size, header+b"evil\n"), (size, frame+b"x"), (size, frame[:-1]),
                            (oid+b" missing\n", b""), (oid+b" blob 16777217\n", b""),
                            (oid+b" blob 4\n" + oid+b" blob 4\n", b"")):
            with self.subTest(check=check, blob=blob), self.assertRaises(ValueError), \
                    patch("tools.build_hia_ndu_bridge.subprocess.check_output",
                          side_effect=[tree,check,blob]):
                _scoped_git_members(None, "fixture", PATHS)
