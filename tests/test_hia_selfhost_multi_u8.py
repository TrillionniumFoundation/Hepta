"""Keep the multi-argument proof separate from the unary selfhost interface."""
from hashlib import sha256
from importlib.util import find_spec
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_safe_core import (
    ARTIFACT_OBLIGATIONS, SELFHOST_MULTI_U8_ARTIFACT_PROFILE,
    SafeCoreRejected, validate_safe_core_artifact,
)
from hepta.hia_safe_core_selfhost_elf import SELFHOST_MULTI_U8_LAYOUT, SELFHOST_SCALAR_LAYOUT

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "experiments/hia_assembler_android/sum.hepta").read_bytes()
# The x86-64 object returned by the ARM64 assembler in observation.json.
OBJECT = bytes.fromhex(
    "7f454c4602010100000000000000000001003e0001000000000000000000000000000000000000008001000000000000"
    "00000000400000000000400007000400554889e54881ec80020000488b04244889b5f8ffffff488b8700000000488985"
    "e0ffffff488b8710000000488985d0ffffff488b85e0ffffff488b8dd0ffffff4801c84825ff000000488985c0ffffff"
    "488b95f8ffffff48898200000000c9c3554889e54881ec600000004889f84825ff000000488985a0ffffff4889f04825"
    "ff000000488985b0ffffff488dbda0ffffff488db5c0ffffffe862ffffff488b85c0ffffff4825ff000000c9c3000000"
    "000000000000000000000000000000000000000000000000000000000300010000000000000000000000000000000000"
    "010000001200010060000000000000004d0000000000000000636f6d62696e6500002e74657874002e73796d74616200"
    "2e737472746162002e7368737472746162002e6e6f74652e474e552d737461636b002e72656c612e7465787400000000"
    "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    "000000000000000000000000000000000100000001000000060000000000000000000000000000004000000000000000"
    "ad0000000000000000000000000000001000000000000000000000000000000007000000020000000000000000000000"
    "0000000000000000f0000000000000004800000000000000030000000200000008000000000000001800000000000000"
    "0f0000000300000000000000000000000000000000000000380100000000000009000000000000000000000000000000"
    "010000000000000000000000000000001700000003000000000000000000000000000000000000004101000000000000"
    "3c0000000000000000000000000000000100000000000000000000000000000021000000010000000000000000000000"
    "00000000000000007d010000000000000000000000000000000000000000000001000000000000000000000000000000"
    "310000000400000000000000000000000000000000000000800100000000000000000000000000000200000001000000"
    "08000000000000001800000000000000"
)
OBJECT_PIN = "e8257ed268cdb067a4ba2b2ef21d8773efc581164320361478fc7303c60aecce"
AVAILABLE = (sys.platform == "linux" and platform.machine() == "x86_64"
             and shutil.which("ld") is not None and find_spec("z3") is not None)


@unittest.skipUnless(AVAILABLE, "Linux x86-64, GNU ld and the pinned solver required")
class MultiU8Validation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if sha256(OBJECT).hexdigest() != OBJECT_PIN:
            raise AssertionError("changed device fixture")
        with tempfile.TemporaryDirectory() as work:
            (Path(work) / "sum.o").write_bytes(OBJECT)
            subprocess.run(["ld", "-m", "elf_x86_64", "-shared", "-z", "defs", "-z", "noexecstack",
                            "-z", "relro", "-z", "now", "--build-id=none", "--hash-style=both",
                            "sum.o", "-o", "sum.so"], cwd=work, check=True, timeout=15)
            cls.elf = (Path(work) / "sum.so").read_bytes()

    def validate(self, source=SOURCE, layout=SELFHOST_MULTI_U8_LAYOUT, **kw):
        return validate_safe_core_artifact(assemble_program(source), OBJECT, self.elf,
                                           artifact_layout=layout, **kw)

    def test_device_object_proof(self):
        result = self.validate()
        self.assertTrue(result["ok"] and result["complete"])
        self.assertEqual(result["profile"], SELFHOST_MULTI_U8_ARTIFACT_PROFILE)
        self.assertEqual(result["subject"]["u8_argument_count"], 2)
        self.assertEqual(result["image_binding"]["layout"], SELFHOST_MULTI_U8_LAYOUT)
        self.assertEqual(result["subject"]["object_sha256"], OBJECT_PIN)
        self.assertEqual(tuple((row["name"], row["result"]) for row in result["obligations"]),
                         ARTIFACT_OBLIGATIONS)
        self.assertFalse(result["checker"]["producer_reemission_used"])

    def test_cli_records_exact_proof_without_executing_candidate(self):
        with tempfile.TemporaryDirectory() as work:
            base = Path(work)
            (base / "core.json").write_bytes(assemble_program(SOURCE).canonical_bytes)
            (base / "lib.o").write_bytes(OBJECT)
            (base / "lib.so").write_bytes(self.elf)
            command = [sys.executable, "-IB", str(ROOT / "tools/check_hia_safe_core.py"),
                       "--source", "core.json", "--object", "lib.o", "--image", "lib.so",
                       "--object-sha256", OBJECT_PIN, "--artifact-layout", SELFHOST_MULTI_U8_LAYOUT]
            for label, pin in (("correct", sha256(self.elf).hexdigest()), ("stale", "0" * 64)):
                result = subprocess.run([*command, "--image-sha256", pin, "--output", label],
                                        cwd=work, timeout=30, capture_output=True)
                attempt = json.loads((base / label / "attempt.json").read_bytes())
                self.assertEqual(result.returncode, 0 if label == "correct" else 1, result.stderr)
                self.assertFalse(any(attempt[k] for k in ("compiler_invoked", "linker_invoked",
                                                          "native_execution_observed", "adopted")))
                if label == "correct":
                    self.assertEqual(attempt["status"], "smt_validated_not_executed")
                    self.assertEqual(attempt["validation"]["profile"], SELFHOST_MULTI_U8_ARTIFACT_PROFILE)
                else:
                    self.assertIn("pinned identity", attempt["error"]["message"])
                    self.assertFalse((base / label / "queries").exists())

    def test_mismatched_source_produces_real_counterexample(self):
        with self.assertRaises(SafeCoreRejected) as caught:
            self.validate(SOURCE.replace(b"int.add.wrap", b"int.sub.wrap"))
        exc = caught.exception
        self.assertEqual(exc.validation["status"], "refuted")
        self.assertFalse(exc.validation["complete"] or exc.validation["claims"])
        self.assertEqual(exc.validation["obligations"][-1]["result"], "sat")
        a, b = exc.counterexample["abi_words"]
        self.assertNotEqual((a+b) & 255, (a-b) & 255)

    def test_unary_contract_and_other_options_remain_closed(self):
        with self.assertRaises(SafeCoreRejected):
            self.validate(layout=SELFHOST_SCALAR_LAYOUT)
        unary = SOURCE.replace(b",b:u8", b"").replace(b"(a,b)", b"(a,a)")
        with self.assertRaises(SafeCoreRejected):
            self.validate(unary)
        with self.assertRaises(SafeCoreRejected):
            self.validate(profile_version=2)
        with self.assertRaises(SafeCoreRejected):
            self.validate(foreign_buffer_exports=(("combine", 8),))

    def test_parameter_and_version_limits(self):
        for source in (SOURCE.replace(b",b:u8", b",b:u8,c:u8,d:u8,e:u8,f:u8,g:u8"),
                       SOURCE.replace(b",b:u8", b",b:u8,c:u32"),
                       SOURCE.replace(b"program.v8", b"program.v7")):
            with self.subTest(source=source):
                with self.assertRaises(SafeCoreRejected):
                    self.validate(source)


if __name__ == "__main__":
    unittest.main()
