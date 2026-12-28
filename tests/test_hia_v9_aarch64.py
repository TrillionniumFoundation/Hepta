"""Opt-in v9 A64 word operations, branch targets and publication boundaries."""
from dataclasses import replace
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct, TARGET
from hepta.hia_v9_aarch64 import ANDROID, emit_v9_object, publish_v9_object

ROOT = Path(__file__).resolve().parents[1] / "experiments"
WORD = (ROOT / "hia_v9_arm64/word.hepta").read_text()
PLANNER = (ROOT / "hia_native_partition/partition.hepta").read_text()
LOANS = (("transfer", 1 << 20),)


def lower(source=WORD, target=ANDROID, loans=LOANS):
    return emit_v9_object(assemble_program(source), target=target, foreign_buffer_exports=loans)


class WordTests(unittest.TestCase):
    def test_default_gate_and_planner(self):
        pg = assemble_program(PLANNER)
        args = dict(foreign_buffer_exports=(("f0", 1 << 20),))
        for _ in range(2):
            with self.assertRaisesRegex(ValueError, "E_HIA_PROGRAM_PROFILE"):
                emit_program_aarch64_direct(pg, **args)
            image = emit_v9_object(pg, target=ANDROID, **args)
            record = json.loads(image.manifest)
            self.assertEqual([r["name"] for r in record["symbols"] if r["global"]], ["f0"])
            self.assertEqual(record["imports"], ["abort", "memset"])
            self.assertEqual((len(record["frames"]), len(record["calls"])), (8, 18))
            self.assertEqual(record["opcodes"]["buffer.load.u64.le"], 29)
            self.assertEqual(record["opcodes"]["buffer.store.u64.le"], 27)
            self.assertFalse(record["native_execution_qualified"])
            self.assertFalse(record["backend_refinement_proved"])

    def test_trap_guards_before_address(self):
        image = lower()
        data = json.loads(image.manifest)
        function = data["symbols"][0]
        code = struct.unpack("<"+"I"*(function["size"]//4), image.text_bytes[:function["size"]])
        trap, = [c["offset"]//4 for c in data["calls"] if c["symbol"] == "abort"]
        # CMP x10,x2, B.LS +8, B trap, SUBS x2,x2,x10, MOVZ x12,#8,
        # CMP x2,x12, B.HS +8, B trap. Independently read both destinations.
        guards = [i for i, word in enumerate(code) if word == 0xeb02015f and code[i+1] == 0x54000049]
        self.assertEqual(len(guards), 5)
        for at in guards:
            self.assertEqual(code[at+3:at+7], (0xeb0a0042, 0xd280010c, 0xeb0c005f, 0x54000042))
            for i in (at+2, at+7):
                self.assertEqual(code[i] >> 26, 5)
                self.assertEqual(i+(code[i] & 0x3ffffff), trap)
            self.assertEqual(code[at+10], 0xab0a0129)  # ADDS x9,x9,x10 after the two guards.

    def test_all_endian_forms_and_target_receipts(self):
        for order in ("le", "be"):
            text = WORD.replace(".u64.le(", ".u64."+order+"(").replace(".u64.be(", ".u64."+order+"(")
            image = lower(text)
            code = struct.unpack("<"+"I"*(len(image.text_bytes)//4), image.text_bytes)
            self.assertEqual(code.count(0xdac00d29), 3 if order == "be" else 0)  # REV x9,x9
            self.assertEqual(code.count(0xdac00d4a), 2 if order == "be" else 0)  # REV x10,x10
            other = lower(text, TARGET)
            self.assertEqual(image.object_bytes, other.object_bytes)
            self.assertNotEqual(image.manifest, other.manifest)

    def test_profile_rejections(self):
        for bad in ((), [], LOANS*2, (("missing", 1),), (("transfer", True),), (("transfer", 1048577),)):
            with self.assertRaises(ValueError):
                lower(loans=bad)
        for bad in ("arm64", None, "aarch64-linux-android26"):
            with self.assertRaises(ValueError):
                lower(target=bad)
        for name in ("JNI_OnLoad", "Java_example_F", "_init", "abort"):
            with self.assertRaises(ValueError):
                lower(WORD.replace("transfer", name), loans=((name, 4096),))
        with patch.dict("os.environ", {"HEPTA_HIA_CORE_EMITTER_MANIFEST": "unselected"}):
            with self.assertRaises(ValueError):
                lower()
        with self.assertRaises(ValueError):
            emit_v9_object(WORD, target=ANDROID, foreign_buffer_exports=LOANS)

    def test_unreviewed_operation_and_schema(self):
        with self.assertRaisesRegex(ValueError, "unreviewed operation"):
            lower(WORD.replace("  low:u32", "  z:u64 = int.div.checked(value,i)\n  low:u32"))
        byte = WORD.split("  eight:")[0] + '  ok:u32 = const() {"value":0}\n  ret(ok)\nend\n'
        self.assertTrue(lower(byte).text_bytes)
        with self.assertRaisesRegex(ValueError, "Core v9"):
            lower(byte.replace("program.v9", "program.v8"))

    def test_object_revalidation_rollback_and_no_replace(self):
        image = lower()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp).resolve() / "probe.o"
            opts = dict(program=assemble_program(WORD), target=ANDROID, foreign_buffer_exports=LOANS, output=out)
            for bad in (replace(image, text_bytes=b""), replace(image, object_bytes=image.object_bytes+b"X"),
                        replace(image, manifest=b"{}"), lower(target=TARGET), lower(loans=(("transfer", 10),))):
                with self.assertRaises(ValueError):
                    publish_v9_object(bad, **opts)
                self.assertFalse(out.exists())
            with patch("hepta.hia_v9_aarch64.verify_published", side_effect=ValueError("late")):
                with self.assertRaisesRegex(ValueError, "late"):
                    publish_v9_object(image, **opts)
            self.assertFalse(out.exists())
            publish_v9_object(image, **opts)
            before = out.stat().st_ino
            with self.assertRaises(ValueError):
                publish_v9_object(image, **opts)
            self.assertEqual((out.stat().st_ino, out.read_bytes()), (before, image.object_bytes))
