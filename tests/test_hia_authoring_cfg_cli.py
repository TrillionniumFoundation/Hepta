"""File and manifest behavior of the explicit authoring-only command."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from hepta.hia_agent_assembly import MAX_SOURCE_BYTES, assemble_program
from hepta.hia_program import execute_program
from tests.test_hia_authoring_cfg import PARALLEL
from tools.thread_hia_authoring_cfg import generate

ROOT = Path(__file__).resolve().parents[1]


class AuthoringCommandTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-authoring-source-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = self.root / "original.hepta"
        self.original = PARALLEL.encode()
        self.source.write_bytes(self.original)

    def test_new_directory_has_exact_source_and_truthful_manifest(self):
        output = self.root / "candidate"
        result = generate(self.source, output)
        self.assertEqual(self.source.read_bytes(), self.original)
        self.assertEqual({p.name for p in output.iterdir()}, {"threaded.hepta", "manifest.json"})
        wire = (output / "threaded.hepta").read_bytes()
        manifest_bytes = (output / "manifest.json").read_bytes()
        manifest = json.loads(manifest_bytes)
        self.assertEqual(result["manifest_sha256"], sha256(manifest_bytes).hexdigest())
        self.assertEqual(manifest["input_source_sha256"], sha256(self.original).hexdigest())
        self.assertEqual(manifest["output_source_sha256"], sha256(wire).hexdigest())
        self.assertEqual(manifest["before"]["blocks"], 4)
        self.assertEqual(manifest["after"]["blocks"], 3)
        self.assertEqual(manifest["before"]["opcodes"], manifest["after"]["opcodes"])
        for claim in ("semantic_equivalence_formally_proved", "generated_code_executed",
                      "native_cold_qualification_performed", "default_generator_changed",
                      "resource_limits_changed", "whole_product_qualified"):
            self.assertIs(manifest[claim], False)
        self.assertEqual(manifest["output_core_sha256"], assemble_program(wire).sha256)
        self.assertEqual(execute_program(assemble_program(wire), "f0", [True, 17, 73])["values"], [7317])

    def test_existing_files_directories_and_symlinks_are_not_replaced(self):
        directory = self.root / "directory"
        directory.mkdir()
        sentinel = directory / "sentinel"
        sentinel.write_bytes(b"preserve")
        file = self.root / "file"
        file.write_bytes(b"existing")
        link = self.root / "link"
        link.symlink_to(directory, target_is_directory=True)
        dangling = self.root / "dangling"
        dangling.symlink_to(self.root / "absent", target_is_directory=True)
        for output in (directory, file, link, dangling):
            with self.subTest(output=output.name), self.assertRaises(FileExistsError):
                generate(self.source, output)
        self.assertEqual(sentinel.read_bytes(), b"preserve")
        self.assertEqual(file.read_bytes(), b"existing")
        self.assertTrue(link.is_symlink())
        self.assertTrue(dangling.is_symlink())
        self.assertEqual(self.source.read_bytes(), self.original)

    def test_invalid_and_oversize_source_create_no_output(self):
        for number, source in enumerate((b"malformed", b" " * (MAX_SOURCE_BYTES + 1))):
            self.source.write_bytes(source)
            output = self.root / ("bad-" + str(number))
            with self.assertRaises(ValueError):
                generate(self.source, output)
            self.assertFalse(output.exists())
            self.assertEqual(self.source.read_bytes(), source)

    def test_cli_publishes_one_new_output_and_refuses_replay(self):
        output = self.root / "cli-result"
        command = [sys.executable, "-B", str(ROOT / "tools/thread_hia_authoring_cfg.py"),
                   "--source", str(self.source), "--output", str(output)]
        first = subprocess.run(command, text=True, capture_output=True, check=False)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(json.loads(first.stdout)["status"], "SOURCE_AUTHORING_EXPERIMENT")
        pinned = (output / "manifest.json").read_bytes()
        second = subprocess.run(command, text=True, capture_output=True, check=False)
        self.assertEqual(second.returncode, 2)
        self.assertEqual(second.stdout, "")
        self.assertEqual(json.loads(second.stderr)["status"], "AUTHORING_REFUSED")
        self.assertEqual((output / "manifest.json").read_bytes(), pinned)
        self.assertEqual(self.source.read_bytes(), self.original)


if __name__ == "__main__":
    unittest.main()
