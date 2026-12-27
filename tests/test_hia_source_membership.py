"""Check the snapshot member spellings against the original pathlib rule."""
from pathlib import Path, PurePosixPath, PureWindowsPath
import unittest

from tools import hia_selfhost_contract as contract


class SourceMembership(unittest.TestCase):
    def test_inventory_names_match_pathlib_across_root_spellings(self):
        for root in (Path("."), Path(".."), PurePosixPath("/"), PurePosixPath("//"),
                     PurePosixPath("checkout/a/../b"), PurePosixPath("/tmp/seed 仓/深目录"),
                     PureWindowsPath("C:/"), PureWindowsPath("C:/Work/checkout"),
                     PureWindowsPath("//server/share/source")):
            paths = [root / suffix for suffix in
                     ("hepta/data.py", ".hidden/test.py", "数据/a.py", "../other/main.py")]
            expected = [path.relative_to(root).as_posix() for path in paths]
            with self.subTest(root=str(root)):
                self.assertEqual(list(contract._relative_names(root, iter(paths))), expected)

    def test_prefix_collision_and_distinct_anchor_use_pathlib_refusal(self):
        for root, path in (("/source", "/source2/seed.py"), ("/", "//shared/seed.py"),
                           ("work", "elsewhere/seed.py")):
            parent, other = PurePosixPath(root), PurePosixPath(path)
            with self.subTest(root=root, path=path), self.assertRaises(ValueError):
                list(contract._relative_names(parent, [other]))

    def test_full_repository_membership_matches_independent_relative_paths(self):
        root = contract.ROOT
        shadow = root / "rust/hia-core-shadow"
        expected = set(contract.SOURCE_FILES) | set(contract.CURRENT_MODULE_FILES)
        for directory in (*contract.CURRENT_MODULE_DIRECTORIES, "hepta"):
            expected.update(p.relative_to(root).as_posix() for p in (root / directory).rglob("*.py"))
        expected.update(p.relative_to(root).as_posix() for p in shadow.glob("*.rs"))
        for directory in ("src", "tests", "benches", "examples"):
            expected.update(p.relative_to(root).as_posix() for p in (shadow / directory).rglob("*.rs"))
        expected.update(("rust/hia-core-shadow/Cargo.toml", "rust/hia-core-shadow/Cargo.lock"))
        self.assertEqual(contract._source_paths(root), sorted(expected))
