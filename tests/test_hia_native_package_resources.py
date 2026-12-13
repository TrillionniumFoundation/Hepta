"""Exercise the actual setup data hook against native package capture."""
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch
from setuptools.dist import Distribution
from tools.hia_native_package_custody import _inventory

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_RESOURCES = (
    "docs/HIA_NATIVE_SOURCE_AUTHORITY.json",
    "examples/hia_bootstrap/native_controller_filter_packer.hepta",
    "examples/hia_bootstrap/source_native_filter_pack.hepta",
)

class AgentPackageResourceCaptureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-agent-data-", dir=ROOT.parent)
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.work = Path(cls.temporary.name)
        cls.stage = cls.work / "captured-source"
        cls.names, captured = _inventory(ROOT)
        for name in cls.names:
            target = cls.stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(captured[name])
        # Do not dispatch setuptools commands; run the real resource hook below.
        with patch("setuptools.setup"):
            namespace = runpy.run_path(str(cls.stage / "setup.py"))
        cls.builder = namespace["AgentResourceBuild"]

    def copy_resources(self, suffix):
        output = self.work / suffix
        builder = self.builder(Distribution())
        builder.build_lib = str(output)
        # Only unrelated Python module copying is suppressed.
        with patch("setuptools.command.build_py.build_py.run"):
            builder.run()
        return output, tuple(Path(name) for name in builder._agent_outputs)

    def test_complete_capture_runs_actual_resource_hook(self):
        output, produced = self.copy_resources("complete")
        self.assertTrue(produced)
        self.assertEqual(len(produced), len(set(produced)))
        data = output / "hepta" / "_data"
        names = {path.relative_to(data).as_posix() for path in produced}
        self.assertTrue(set(REQUIRED_RESOURCES).issubset(names))
        self.assertTrue(names.issubset(set(self.names)))
        for path in produced:
            name = path.relative_to(data).as_posix()
            with self.subTest(resource=name):
                self.assertEqual(path.read_bytes(), (ROOT / name).read_bytes())
                self.assertEqual(path.read_bytes(), (self.stage / name).read_bytes())

    def test_missing_capture_still_fails_actual_resource_hook(self):
        for index, name in enumerate(REQUIRED_RESOURCES):
            with self.subTest(resource=name):
                path = self.stage / name
                self.assertTrue(path.is_file(), "declared resource was not captured")
                raw = path.read_bytes()
                path.unlink()
                try:
                    with self.assertRaisesRegex(ValueError, "^missing Agent package resource: " + name + "$"):
                        self.copy_resources("missing-" + str(index))
                finally:
                    path.write_bytes(raw)

if __name__ == "__main__":
    unittest.main()
