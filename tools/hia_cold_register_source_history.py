"""Execute all twelve unchanged direct-backend source tests in their predecessor.

The explicit projection contains every native input and complete source support
input. Each current physical source and each reconstructed predecessor has its
full digest and mode checked. Current source tests run separately.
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

FIXTURE = "tests/fixtures/hia_cold_register_source_history_v1.json"
FIXTURE_SHA256 = '1dc9cc1cb296444aaa3ac660ced9f173fcb6d2724eb19796d9c1916d21c32ee7'
BASE = "bea7102fe59d58ba9c6e8102c3c2af69a0199b11"
TEST = "tests/test_hia_seed_cold_direct_backend.py"
AUTHOR = "tools/generate_hia_seed_cold_direct_backend.py"
EXTRA_PATHS = ('.github/workflows/hia-native-source-derivation.yml', 'MANIFEST.in', 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json', 'examples/hia_bootstrap/cold_build_plans/build-plan.json', 'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json', 'tests/fixtures/hia_cold_direct_profile_history_v1.json', 'tests/fixtures/hia_cold_toolchain_profile_cache_history_v1.json', 'tests/test_hia_agent_installed_resources.py', 'tests/test_hia_native_source_manifest.py', 'tests/test_hia_seed_cold_direct_backend.py', 'tests/test_hia_seed_cold_sha_backend.py', 'tools/capture_hia_native_source_manifest.py', 'tools/construct_hia_native_distribution_frontend.py', 'tools/generate_hia_cold_source_bootstrap.py', 'tools/generate_hia_cold_toolchain_build.py', 'tools/generate_hia_release_owner.py', 'tools/generate_hia_seed_cold_direct_backend.py', 'tools/hia_cold_direct_profile_history.py', 'tools/hia_native_cold_preseed.py', 'tools/hia_selfhost_contract.py')
NATIVE_PATHS_SHA256 = "eb315f3274a10b399dac6c96c9430f7c5f254d25643091f94976c80102d87749"
PREDECESSOR_PINS = {
    TEST: (11340, "644434a357de63fabdf9e925289613d357ee0eb1b8abb9a8f87d441e0b8ce36d"),
    AUTHOR: (22915, "e3c38f2e0a1998113d61481f20c30dc2d80e96a73cd6069eb32490e1f2071298"),
    "examples/hia_bootstrap/seed_cold_direct_backend.hepta":
        (229829, "27debb2e6068bc4b23b03c78b340c27deede4ace7aa203a638665aee4168e10e"),
}

def pin(raw):
    return len(raw), sha256(raw).hexdigest()

def original_bytes(root, row):
    name = row["path"]
    if not name or name.startswith("/") or any(p in ("", ".", "..") for p in name.split("/")):
        raise ValueError("unsafe predecessor source path")
    path = Path(root) / name
    if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
        raise ValueError("physical predecessor input is not an independent regular file")
    physical = path.read_bytes()
    expected = row.get("current", row)
    if pin(physical) != (expected["bytes"], expected["sha256"]):
        raise ValueError("complete physical successor differs: " + name)
    if path.stat().st_mode & 0o777 != int(row.get("current_mode", row["mode"]), 8):
        raise ValueError("physical successor mode differs: " + name)
    raw = (zlib.decompress(base64.b64decode(row["zlib_base64"], validate=True))
           if "zlib_base64" in row else physical)
    if pin(raw) != (row["bytes"], row["sha256"]):
        raise ValueError("complete predecessor bytes differ: " + name)
    return raw

def load_history(root):
    raw = (Path(root) / FIXTURE).read_bytes()
    if sha256(raw).hexdigest() != FIXTURE_SHA256:
        raise ValueError("complete register source history differs")
    data = json.loads(raw)
    if (data["schema"] != "hepta.hia.cold-register-source-history.v1"
            or data["base"] != BASE or data["original_test_count"] != 12):
        raise ValueError("register source history scope differs")
    rows = data["files"]
    names = [r["path"] for r in rows]
    native = data["native_paths"]
    if (names != sorted(set(names)) or len(native) != 1901
            or native != sorted(set(native))
            or sha256("".join(n + "\n" for n in native).encode()).hexdigest() != NATIVE_PATHS_SHA256
            or tuple(data["extra_paths"]) != EXTRA_PATHS
            or set(names) != set(native) | set(EXTRA_PATHS)):
        raise ValueError("complete register predecessor source domain differs")
    by_name = {r["path"]: r for r in rows}
    for name, expected in PREDECESSOR_PINS.items():
        if pin(original_bytes(root, by_name[name])) != expected:
            raise ValueError("fixed complete register predecessor differs")
    return data

class PredecessorSuite(unittest.TestSuite):
    def __init__(self, loader, root):
        self.current = Path(root)
        self.history = load_history(self.current)
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-cold-register-predecessor-")
        self.root = Path(self.temporary.name)
        try:
            for row in self.history["files"]:
                raw = original_bytes(self.current, row)
                path = self.root / row["path"]
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
                path.chmod(int(row["mode"], 8))
                if path.stat().st_nlink != 1 or path.read_bytes() != raw:
                    raise ValueError("complete predecessor projection write differs")
            self.author = self.module(AUTHOR, "_hia_cold_register_original_author")
            with self.domain():
                module = self.module(TEST, "_hia_cold_register_original_tests")
                suite = loader.loadTestsFromModule(module)
            if suite.countTestCases() != 12:
                raise ValueError("the complete original twelve source tests are required")
            super().__init__([suite])
        except BaseException:
            self.temporary.cleanup()
            raise

    def module(self, name, identity):
        module = types.ModuleType(identity)
        module.__file__ = str(self.root / name)
        exec(compile((self.root / name).read_bytes(), module.__file__, "exec"), module.__dict__)
        return module

    @contextlib.contextmanager
    def domain(self):
        import tools
        name = "tools.generate_hia_seed_cold_direct_backend"
        missing = object()
        previous = sys.modules.get(name, missing)
        sys.modules[name] = self.author
        try:
            with mock.patch.object(tools, "generate_hia_seed_cold_direct_backend", self.author, create=True):
                yield
        finally:
            if previous is missing:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = previous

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
    return cold_predecessor_suite(loader, root, 'cold-direct')

predecessor_suite = _current_source_predecessor_suite
