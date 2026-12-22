"""Execute v9 word memory through both current native compiler layouts.

The keyword compiler's table and schema-state word must coexist. These tests
build fresh native images, execute their generated code and retain the existing
full-width borrowed ABI; they do not widen any compiler resource limit.
"""
import json
import os
from pathlib import Path
import platform
import shutil
import tempfile
import unittest

from tools.build_hia_selfhost_keyword_bundle import (
    ROOT, SOURCE_PATHS, compile_components, pack_components,
)
from tools.qualify_hia_selfhost import SOURCE, build_seed, compile_stage, digest, invoke
from tools.qualify_hia_word_memory import qualify_raw, qualify_refusals


@unittest.skipUnless(platform.system() == "Linux" and
                     platform.machine().lower() in {"x86_64", "amd64"} and
                     shutil.which("ld"), "Linux x86-64 native compiler required")
class WordMemorySelfhostTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        destination = os.environ.get("HEPTA_HIA_WORD_MEMORY_SELFHOST_EVIDENCE")
        if destination:
            cls.directory = Path(destination).absolute()
            cls.directory.mkdir(parents=True, exist_ok=False)
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-v9-layouts-")
            cls.addClassCleanup(temporary.cleanup)
            cls.directory = Path(temporary.name)
        seed, _ = build_seed(cls.directory)
        cls.source = SOURCE.read_bytes()
        cls.classic, _ = compile_stage(cls.directory, "B1", seed, cls.source,
                                      image_format="seed-shared")
        sources = {key: (ROOT / path).read_bytes() for key, path in SOURCE_PATHS.items()}
        images, _ = compile_components(cls.directory, "keyword", cls.classic, sources)
        cls.keyword, _, _, _ = pack_components(cls.directory, "keyword", images)

    def test_both_compilers_execute_word_semantics_and_full_width_borrowed_abi(self):
        for label, compiler in (("classic", self.classic), ("keyword", self.keyword)):
            with self.subTest(layout=label):
                output = self.directory / label
                output.mkdir()
                report = {"source_hashes": {}, "compiler_sha256": digest(compiler.read_bytes()),
                          "scope": "direct x86-64 and native selfhost borrowed-buffer ABI",
                          "llvm_or_rust_execution_qualified": False}
                original = qualify_raw(output, compiler, report)
                report["refusals"] = qualify_refusals(output, compiler, original)
                self.assertEqual(len(report["refusals"]), 9)
                self.assertEqual(report["raw"]["high_offset_calls"], 4)
                self.assertGreater(report["raw"]["high_offset"], 1 << 32)
                for row in report["raw"]["backends"]:
                    self.assertGreater(row["valid_calls"], 400)
                    self.assertGreater(row["trap_cases"], 60)
                    self.assertTrue(row["trap_store_output_unchanged"])
                report["passed"] = True
                (output / "report.json").write_text(json.dumps(report, indent=2) + "\n")

    def test_keyword_compiler_reproduces_current_v9_selfhost_image(self):
        # The compiler now uses word operations itself. Both native layouts
        # must reproduce its complete current source, not an obsolete v8 tag.
        self.assertTrue(self.source.startswith(b"hia-asm.v1 hepta.hia.program.v9 "))
        image, _ = compile_stage(self.directory, "classic-from-keyword", self.keyword, self.source)
        self.assertEqual(image.read_bytes(), self.classic.read_bytes())

    def test_both_v9_compilers_preserve_v8_byte_program_behavior(self):
        source = (ROOT / "examples/hia_bootstrap/bytesum.hepta").read_bytes()
        self.assertTrue(source.startswith(b"hia-asm.v1 hepta.hia.program.v8 "))
        images = []
        data = bytes(range(256))
        expected = 5381
        for byte in data:
            expected = ((expected * 33) & 0xffffffff) ^ byte
        for label, compiler in (("classic", self.classic), ("keyword", self.keyword)):
            with self.subTest(layout=label):
                image, _ = compile_stage(self.directory, label + "-v8-bytesum", compiler, source)
                images.append(image.read_bytes())
                result, output = invoke(self.directory, label + "-v8-execution", image, data,
                                        capacity=1, workspace_size=1)
                self.assertEqual(result.get("status"), "returned", result)
                self.assertEqual(result.get("abi_status"), 0, result)
                self.assertEqual(result.get("core_u32"), expected, result)
                self.assertIs(result.get("source_unchanged"), True)
                self.assertEqual(output, bytes([expected & 0xff]))
        self.assertEqual(images[0], images[1])


if __name__ == "__main__":
    unittest.main()
