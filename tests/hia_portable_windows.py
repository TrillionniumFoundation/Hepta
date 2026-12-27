"""Optional Windows COFF integration with z3-solver 4.15.4.0, Unicorn and pyelftools."""
from hashlib import sha256
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from hepta import hia_windows_x64_scalar_validation as validator
from hepta.hia_agent_assembly import assemble_program
from tools import build_hia_portable_scalar as builder, hia_portable_scalar_emulation as emulation

EXAMPLES = Path(__file__).resolve().parents[1] / "examples/hia_program"
WEIGHTED = EXAMPLES / "portable_weighted.hepta"
WIN = "x86_64-pc-windows-msvc"
CORE = "e080725cd1576eb145cf579792ee882f61c906b85884b05f908c20f61cdc476d"
COFF = "788807824f24576ba52e645ce58807fb802a021758f41b759b147bab83b950ed"


class WindowsPortableTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.out = self.root / "result.zip"

    def test_one_core_and_four_modes(self):
        observed = {}
        for win, sim, schema in [(False, False, 1), (False, True, 2),
                                 (True, False, 3), (True, True, 3)]:
            dest = self.root / f"set-{win}-{sim}.zip"
            with patch("subprocess.Popen", side_effect=AssertionError("external tool")), \
                    patch.object(builder, "assemble_program", wraps=assemble_program) as parse:
                report = builder.build(WEIGHTED, dest, windows_x64=win, ios_simulator=sim)
            parse.assert_called_once_with(WEIGHTED.read_bytes())
            self.assertEqual(report["core_sha256"], CORE)
            self.assertEqual(report["schema"], f"hepta.hia.portable-scalar-object-set.v{schema}")
            self.assertEqual(len(report["objects"]), 5+win+sim)
            self.assertEqual(WIN in report["objects"], win)
            self.assertEqual(builder.IOS_SIM in report["objects"], sim)
            with ZipFile(dest) as z:
                self.assertEqual(len(z.namelist()), 8+win+sim)
                for name in set(z.namelist()) - {"manifest.json"}:
                    self.assertEqual(observed.setdefault(name, z.read(name)), z.read(name))
                if win:
                    row = report["objects"][WIN]
                    self.assertEqual(sha256(z.read(row["path"])).hexdigest(), COFF)
                    self.assertFalse(row["native_execution"] or row["registered_backend"])
                    self.assertEqual(row["validation"]["core_sha256"], CORE)
                    self.assertEqual(len(row["validation"]["unsat"]), 2)
        builder.build(WEIGHTED, self.out, windows_x64=True, ios_simulator=True)
        self.assertEqual(dest.read_bytes(), self.out.read_bytes())

    def test_profile_refusals_and_unavailable_solver(self):
        for value in (None, "false", 1, [], {}):
            with self.assertRaisesRegex(ValueError, "boolean"):
                builder.build(WEIGHTED, self.out, windows_x64=value)
        with patch.dict(sys.modules, {"z3": None}):
            with self.assertRaisesRegex(ValueError, "validation failed"):
                builder.build(WEIGHTED, self.out, windows_x64=True)
        raw = WEIGHTED.read_bytes()
        for data in (raw.replace(b"u64", b"u32"),
                     raw.replace(b"charge:u64", b"charge:u64,extra:u64"),
                     raw.replace(b"  ret(", b"  four:u64 = const 4\n  ret("),
                     raw.replace(b"fn weighted(", b"fn DllMain(")):
            src = self.root / "bad.hepta"
            src.write_bytes(data)
            with self.assertRaisesRegex(ValueError, "E_HIA_WINDOWS_X64_SCALAR"):
                builder.build(src, self.out, windows_x64=True)
            src.unlink()
        self.assertEqual(list(self.root.iterdir()), [])

    def test_invalid_or_detached_proof_cannot_publish(self):
        validate = validator.validate_windows_x64_scalar_object
        for mutation in ("object_sha256", "input_sha256", "query", "sat", "target"):
            def corrupt(*args, **kwargs):
                report = validate(*args, **kwargs)
                if mutation == "query":
                    report["obligations"][0]["smt2"] += " "
                elif mutation == "sat":
                    report["obligations"][0]["result"] = "sat"
                elif mutation == "target":
                    report["object_binding"]["target"] = builder.LINUX_X86
                else:
                    report[mutation] = "0"*64
                return report
            with patch.object(validator, "validate_windows_x64_scalar_object", corrupt), \
                    self.assertRaisesRegex(ValueError, "inconsistent Windows"):
                builder.build(WEIGHTED, self.out, windows_x64=True)
            self.assertEqual(list(self.root.iterdir()), [])

    def test_four_instruction_images_and_wrong_windows_abi(self):
        emu = builder.build(WEIGHTED, self.root/"ok.zip", windows_x64=True, emulate=True)["emulation"]
        self.assertEqual(len(emu["instruction_images"]), 4)
        self.assertEqual(emu["calls"], 172)
        for row in emu["matched_cases"]:
            x, gain, bias, charge = row["arguments"]
            self.assertEqual(row["result"], (x*gain+bias-charge) & ((1 << 64)-1))
        call = emulation._call
        def swapped(code, entry, x86, args, *, windows=False):
            if windows:
                args = [args[0], args[1], args[3], args[2]]
            return call(code, entry, x86, args, windows=windows)
        with patch.object(emulation, "_call", swapped), \
                self.assertRaisesRegex(ValueError, "windows_x64 differs"):
            builder.build(WEIGHTED, self.out, windows_x64=True, emulate=True)
        self.assertFalse(self.out.exists())
