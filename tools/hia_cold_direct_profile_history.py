"""Run the entire retained cold-SHA source suite in its explicit predecessor.

Every copied native input has its complete bytes and mode checked. Changed
inputs are reconstructed from the fixture's full predecessor bytes; unchanged
inputs are read from the current source. The ten original tests and assertions
execute unchanged. Current direct-profile controls are a separate test module.
"""
import base64
import contextlib
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest import mock
import zlib

FIXTURE = "tests/fixtures/hia_cold_direct_profile_history_v1.json"
TEST = "tests/test_hia_seed_cold_sha_backend.py"
BUILD = "tools/generate_hia_cold_toolchain_build.py"
POST = "tools/generate_hia_cold_source_bootstrap.py"
EXTRA_PATHS = ('.github/workflows/hia-native-source-derivation.yml', 'MANIFEST.in', 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json', 'examples/hia_bootstrap/cold_build_plans/build-plan.json', 'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json', 'tools/generate_hia_cold_toolchain_build.py', 'tools/generate_hia_cold_source_bootstrap.py', 'tools/generate_hia_release_owner.py', 'tools/hia_native_cold_preseed.py', 'tools/capture_hia_native_source_manifest.py', 'tools/construct_hia_native_distribution_frontend.py', 'tools/hia_selfhost_contract.py', 'tests/test_hia_agent_installed_resources.py', 'tests/test_hia_native_source_manifest.py', 'tests/test_hia_seed_cold_sha_backend.py', 'tests/fixtures/hia_cold_toolchain_profile_cache_history_v1.json')
PREDECESSOR_PINS = {
    TEST: (8841, "b3447b9c634660e0bb7d4295a4dba482f5be981716be357b0fb21da015371cdd"),
    BUILD: (62637, "239131ef25d89a30a44be049aa531e8f7a446ef6e8ace5a406ba3e9621228860"),
    POST: (15194, "76931971e84e60e473c17e5ad28c57e60fa6a7dfc0e6945b62c3c9cb1eedba9b"),
}


def pin(raw):
    return len(raw), sha256(raw).hexdigest()


def original_bytes(root, row):
    name = row["path"]
    parts = name.split("/")
    if not parts or any(p in ("", ".", "..") for p in parts):
        raise ValueError("unsafe historical source path")
    if "zlib_base64" in row:
        raw = zlib.decompress(base64.b64decode(row["zlib_base64"], validate=True))
    else:
        raw = (root / name).read_bytes()
    if pin(raw) != (row["bytes"], row["sha256"]):
        raise ValueError("complete predecessor input differs: " + name)
    return raw


def load_history(root):
    data = json.loads((root / FIXTURE).read_bytes())
    rows = data["files"]
    names = [row["path"] for row in rows]
    if names != sorted(set(names)):
        raise ValueError("historical source set differs")
    native = data["native_paths"]
    if len(native) != 1900 or sha256("".join(n + "\n" for n in native).encode()).hexdigest() != \
            "65a7ed98a25ebb4e05682535227452d38715841341968a0058302e3fe97788b5":
        raise ValueError("complete predecessor native path authority differs")
    if tuple(data["extra_paths"]) != EXTRA_PATHS or set(names) != set(native) | set(EXTRA_PATHS):
        raise ValueError("complete historical source projection differs")
    by_name = {row["path"]: row for row in rows}
    for name, expected in PREDECESSOR_PINS.items():
        if pin(original_bytes(root, by_name[name])) != expected:
            raise ValueError("fixed complete source predecessor differs")
    return data


class PredecessorSuite(unittest.TestSuite):
    def __init__(self, loader, root):
        self.current = Path(root)
        self.history = load_history(self.current)
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-cold-direct-predecessor-")
        self.root = Path(self.temporary.name)
        try:
            for row in self.history["files"]:
                raw = original_bytes(self.current, row)
                path = self.root / row["path"]
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
                path.chmod(int(row["mode"], 8) & 0o777)
                if path.stat().st_nlink != 1 or path.read_bytes() != raw:
                    raise ValueError("historical projection write differs")
            self.build = self._module(BUILD, "_hia_cold_direct_original_build")
            with self.domain(include_post=False):
                self.post = self._module(POST, "_hia_cold_direct_original_post")
            with self.domain():
                module = self._module(TEST, "_hia_cold_direct_original_tests")
                suite = loader.loadTestsFromModule(module)
            if suite.countTestCases() != 10:
                raise ValueError("complete retained source-test domain differs")
            super().__init__([suite])
        except BaseException:
            self.temporary.cleanup()
            raise

    def _module(self, name, identity):
        module = types.ModuleType(identity)
        module.__file__ = str(self.root / name)
        exec(compile((self.root / name).read_bytes(), module.__file__, "exec"), module.__dict__)
        return module

    @contextlib.contextmanager
    def domain(self, include_post=True):
        import tools
        modules = {"tools.generate_hia_cold_toolchain_build": self.build}
        attributes = {"generate_hia_cold_toolchain_build": self.build}
        if include_post:
            modules["tools.generate_hia_cold_source_bootstrap"] = self.post
            attributes["generate_hia_cold_source_bootstrap"] = self.post
        with contextlib.ExitStack() as stack:
            stack.enter_context(mock.patch.dict(sys.modules, modules))
            for name, value in attributes.items():
                stack.enter_context(mock.patch.object(tools, name, value, create=True))
            yield

    def run(self, result, debug=False):
        try:
            with self.domain():
                return super().run(result, debug=debug)
        finally:
            self.temporary.cleanup()


def predecessor_suite(loader, root):
    return PredecessorSuite(loader, root)


# Preserve the complete original reader above. Current sources enter an
# explicit, fully bound source view before that original reader runs.
def _current_source_predecessor_suite(loader, root):
    from tools.hia_current_source_generation import cold_predecessor_suite
    return cold_predecessor_suite(loader, root, 'cold-sha')

predecessor_suite = _current_source_predecessor_suite
