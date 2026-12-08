"""Rebuild optional AArch64 development sources from the real source archive."""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

REGENERATE = r"""
from hashlib import sha256
import importlib, json, pathlib, sys
root = pathlib.Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root))
from hepta.hia_agent_assembly import render_assembly
authors = (
    ("tools.generate_hia_selfhost_aarch64", "selfhost_aarch64.hepta", True),
    ("tools.generate_hia_selfhost_aarch64_host4", "selfhost_aarch64_host4.hepta", True),
    ("tools.generate_hia_selfhost_aarch64_compact", "selfhost_aarch64_compact.hepta", True),
    ("tools.generate_hia_flat_cli_aarch64_host4", "flat_cli_aarch64_host4_packer.hepta", False),
    ("tools.generate_hia_flat_cli_aarch64_compact", "flat_cli_aarch64_compact_packer.hepta", False),
    ("tools.generate_hia_core_json_cli_aarch64_host4", "core_json_cli_aarch64_host4_packer.hepta", False),
)
rebuilt = {}
for module, name, has_proof in authors:
    value = importlib.import_module(module).document()
    raw = render_assembly(value[0] if has_proof else value).encode()
    expected = (root / "examples/hia_bootstrap" / name).read_bytes()
    if raw != expected:
        raise AssertionError("complete generated source differs: " + name)
    rebuilt[name] = {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
builders = {}
for name in ("tools.build_hia_aarch64_compact_selfbootstrap",
             "tools.build_hia_aarch64_target_selfbootstrap"):
    module = importlib.import_module(name)
    builders[name] = {source: sha256((root / source).read_bytes()).hexdigest()
                      for source in module.SOURCE_FILES}
from tools.hia_aarch64_compact_profile import profile_value
from tools.hia_aarch64_host_child import profile_value as host4_profile
profiles = {"compact": profile_value(), "host4": host4_profile()}
for name, module in list(sys.modules.items()):
    if name.split(".")[0] in ("hepta", "tools") and getattr(module, "__file__", None):
        pathlib.Path(module.__file__).resolve().relative_to(root)
print(json.dumps({"rebuilt": rebuilt, "builders": builders, "profiles": profiles},
                 sort_keys=True))
"""

MATERIALIZE = r"""
import json, pathlib, subprocess, sys
root = pathlib.Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root))
from tools.hia_native_sdist import materialized_source
with materialized_source(root) as (source, identity):
    result = subprocess.run([sys.executable, "-I", "-B", "-c", sys.argv[2], str(source)],
                            cwd=source, text=True, capture_output=True)
    if result.returncode:
        raise AssertionError(result.stdout + result.stderr)
    print(json.dumps({"identity": identity, "regenerated": json.loads(result.stdout)},
                     sort_keys=True))
"""


class AArch64SourceDistributionTests(unittest.TestCase):
    def test_real_source_archive_regenerates_complete_target_sources_after_materialization(self):
        expected = {}
        for directory in ("docs", "examples", "hepta", "tests", "tools", ".github/workflows"):
            for path in (ROOT / directory).rglob("*"):
                if path.is_file() and "aarch64" in path.name.lower() and path.suffix in (
                        ".py", ".hepta", ".S", ".c", ".md", ".yml"):
                    expected[path.relative_to(ROOT).as_posix()] = path.read_bytes()
        self.assertTrue(expected)
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        environment.pop("PYTHONPATH", None)
        environment.pop("PYTHONHOME", None)
        with tempfile.TemporaryDirectory(prefix="hia-aarch64-sdist-") as temporary:
            output = Path(temporary)
            dist = output / "dist"
            dist.mkdir()
            build = ("import sys;sys.path.insert(0,sys.argv[1]);"
                     "from tools.hia_wheel_backend import build_sdist;"
                     "print(build_sdist(sys.argv[2]))")
            result = subprocess.run(
                [sys.executable, "-I", "-B", "-c", build, str(ROOT), str(dist)],
                cwd=ROOT, env=environment, text=True, capture_output=True, timeout=600)
            self.assertEqual(result.returncode, 0, (result.stdout + result.stderr)[-12000:])
            archives = tuple(dist.glob("*.tar.gz"))
            self.assertEqual(len(archives), 1)
            with tarfile.open(archives[0], "r:gz") as archive:
                members = archive.getmembers()
                roots = {PurePosixPath(member.name).parts[0] for member in members}
                self.assertEqual(len(roots), 1)
                for member in members:
                    name = PurePosixPath(member.name)
                    self.assertFalse(name.is_absolute())
                    self.assertNotIn("..", name.parts)
                    self.assertTrue(member.isdir() or member.isfile())
                unpacked = output / "unpacked"
                archive.extractall(unpacked)
            source = unpacked / roots.pop()
            marker = json.loads((source / "HIA_SOURCE_DISTRIBUTION.json").read_bytes())
            self.assertTrue(marker["origin_head_is_not_a_reconstructed_build_identity"])
            for name, raw in expected.items():
                with self.subTest(source=name):
                    self.assertEqual((source / name).read_bytes(), raw)
                    self.assertEqual(marker["files"][name]["sha256"], sha256(raw).hexdigest())
                    self.assertEqual(marker["files"][name]["bytes"], len(raw))
            direct = subprocess.run(
                [sys.executable, "-I", "-B", "-c", REGENERATE, str(source)],
                cwd=source, env=environment, text=True, capture_output=True, timeout=120)
            self.assertEqual(direct.returncode, 0, direct.stdout + direct.stderr)
            rebuilt = json.loads(direct.stdout)
            self.assertEqual(len(rebuilt["rebuilt"]), 6)
            portable = subprocess.run(
                [sys.executable, "-I", "-B", "-c", MATERIALIZE, str(source), REGENERATE],
                cwd=source, env=environment, text=True, capture_output=True, timeout=180)
            self.assertEqual(portable.returncode, 0, portable.stdout + portable.stderr)
            materialized = json.loads(portable.stdout)
            self.assertEqual(materialized["regenerated"], rebuilt)
            self.assertFalse(materialized["identity"]["historical_commit_recovered"])
            self.assertNotEqual(materialized["identity"]["new_build_source_head"],
                                materialized["identity"]["origin_head"])
            self.assertEqual(materialized["identity"]["origin_head"], marker["origin_head"])


if __name__ == "__main__":
    unittest.main()
