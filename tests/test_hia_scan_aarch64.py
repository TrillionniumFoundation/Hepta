"""Opt-in AArch64 scan object legality and no-replace publication."""
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_scan_aarch64 import (ANDROID, MACOS, emit_scan_object, publish_scan_object,
                                    verify_body)
from hepta.hia_scan_neon import encode
from hepta.hia_scan_shape import Scan


SOURCE = (Path(__file__).resolve().parents[1] / "benchmarks/hia_source_scan_plan/scan128.hepta").read_text()
EXPORTS = (("count_lf", 1048576), ("count_starts", 1048576))


def source(text=SOURCE):
    return assemble_program(text, source_name="scan.hepta")


class AArch64ScanTests(unittest.TestCase):
    def test_closed_operands_and_every_byte(self):
        for byte in [None, *range(256)]:
            item = Scan("count_custom", 131071, byte)
            verify_body(encode(item), item)
        for extent in (1, 65535, 65536, 1048575, 1048576):
            for byte in (None, 10, 255):
                item = Scan("count_custom", extent, byte)
                raw = encode(item)
                verify_body(raw, item)
                for i in range(len(raw)):
                    with self.assertRaises(ValueError):
                        verify_body(raw[:i] + bytes([raw[i]^1]) + raw[i+1:], item)
                for change in (replace(item, extent=extent+1), replace(item, equal_byte=128)):
                    with self.assertRaises(ValueError):
                        verify_body(raw, change)

    def test_both_targets_and_existing_default(self):
        p = source()
        options = dict(foreign_buffer_exports=EXPORTS)
        with self.assertRaises(ValueError):
            emit_program_aarch64_direct(p, **options)
        images = [emit_scan_object(p, target=t, **options) for t in (ANDROID, MACOS)]
        self.assertEqual(images[0].functions, images[1].functions)
        self.assertNotEqual(images[0].data, images[1].data)
        for t, image in zip((ANDROID, MACOS), images):
            report = json.loads(image.manifest)
            self.assertEqual(report["target"], t)
            self.assertEqual(report["core_sha256"], p.sha256)
            self.assertEqual(report["required_isa"], "ASIMD")
            self.assertFalse(report["native_execution_qualified"])
            self.assertEqual(emit_scan_object(p, target=t, foreign_buffer_exports=EXPORTS[::-1]), image)

    def test_unknown_and_malformed_inputs(self):
        p = source()
        for exports in ([], (), EXPORTS[:1], EXPORTS*2, (("count_lf", True), EXPORTS[1]),
                        (EXPORTS[0], ("count_starts", 1048577))):
            with self.assertRaises(ValueError):
                emit_scan_object(p, target=ANDROID, foreign_buffer_exports=exports)
        for target in (None, "ios", "aarch64-unknown-linux-gnu"):
            with self.assertRaises(ValueError):
                emit_scan_object(p, target=target, foreign_buffer_exports=EXPORTS)
        with patch.dict("os.environ", {"HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST": "unselected"}):
            with self.assertRaises(ValueError):
                emit_scan_object(p, target=ANDROID, foreign_buffer_exports=EXPORTS)
        for old, new in (("compare.ge(remaining,stride)", "compare.gt(remaining,stride)"),
                         ("compare.ne(tag,continuation)", "compare.eq(tag,continuation)"),
                         ("int.add.wrap(w_0,w_0)", "int.add.wrap(w_0,flags)"),
                         ('lf:u8 = const() {"value":10}', 'lf:u8 = const() {"value":11}')):
            self.assertIn(old, SOURCE)
            changed = source(SOURCE.replace(old, new, 1))
            with self.assertRaises(ValueError):
                emit_scan_object(changed, target=MACOS, foreign_buffer_exports=EXPORTS)
        with self.assertRaises(ValueError):
            emit_scan_object(source(SOURCE.replace("count_lf", "JNI_OnLoad")), target=ANDROID,
                             foreign_buffer_exports=(("JNI_OnLoad", 30), EXPORTS[1]))

    def test_no_replace_identity_and_rollback(self):
        p = source()
        opts = dict(target=ANDROID, foreign_buffer_exports=EXPORTS)
        image = emit_scan_object(p, **opts)
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder).resolve() / "scan.o"
            kwargs = dict(program=p, output=out, **opts)
            for changed in (replace(image, data=image.data+b"x"), replace(image, manifest=b"{}"),
                            replace(image, functions=image.functions[::-1])):
                with self.assertRaises(ValueError):
                    publish_scan_object(changed, **kwargs)
                self.assertFalse(out.exists())
            with patch("hepta.hia_scan_aarch64.verify_published", side_effect=ValueError("late")):
                with self.assertRaisesRegex(ValueError, "late"):
                    publish_scan_object(image, **kwargs)
            self.assertFalse(out.exists())
            with self.assertRaises(ValueError):
                publish_scan_object(image, **dict(kwargs, target=MACOS))
            publish_scan_object(image, **kwargs)
            with self.assertRaises(ValueError):
                publish_scan_object(image, **kwargs)
            self.assertEqual(out.read_bytes(), image.data)

    def test_independent_assembler_reference(self):
        """An optional test oracle only. Neither object emitter invokes it."""
        import shutil
        import struct
        import subprocess
        # ROCm may install an AMD-only clang earlier in PATH than the system compiler.
        for name in ("clang", *(f"clang-{v}" for v in range(22, 15, -1))):
            clang = shutil.which(name)
            if clang and b"aarch64 " in subprocess.check_output([clang, "--print-targets"]):
                break
        else:
            self.skipTest("requires Clang's AArch64 integrated assembler")
        for byte, extent in ((10, 1 << 20), (None, 1 << 20), (255, 131071), (None, 65537)):
            compare = ("cmp x1, #256, lsl #12" if extent == 1 << 20 else
                       f"movz x3, #{extent & 65535}\nmovk x3, #{extent >> 16}, lsl #16\ncmp x1,x3")
            test = "cmgt" if byte is None else "cmeq"
            lines = [
                ".text", "hint #34", "mov x2,#0", compare, "b.hi extent", "cbz x1,done",
                "cbz x0,null", "cmn x0,x1", "b.hs overflow", f"movi v24.16b,#{191 if byte is None else byte}",
                "cmp x1,#128", "b.lo tail", "outer:", "mov x4,#255", "lsr x3,x1,#7",
                "cmp x3,x4", "csel x4,x3,x4,lo", "sub x1,x1,x4,lsl #7",
                *(f"movi v{j}.16b,#0" for j in range(16, 24)), "batch:",
                *(f"ldp q{j},q{j+1},[x0,#{16*j}]" for j in range(0, 8, 2)),
                "subs x4,x4,#1",
                *(f"{test} v{j}.16b,v{j}.16b,v24.16b" for j in range(8)),
                "add x0,x0,#128",
                *(f"sub v{j+16}.16b,v{j+16}.16b,v{j}.16b" for j in range(8)),
                "b.ne batch", "uaddlp v0.8h,v16.16b",
                *(f"uadalp v0.8h,v{j}.16b" for j in range(17, 24)),
                "addv h0,v0.8h", "umov w3,v0.h[0]", "add w2,w2,w3", "cmp x1,#128", "b.hs outer",
                "tail:", "cbz x1,done", "mov w5,#192" if byte is None else "", "one:",
                "ldrb w4,[x0]", "and w4,w4,w5" if byte is None else "",
                f"cmp w4,#{128 if byte is None else byte}", "cinc w2,w2," + ("ne" if byte is None else "eq"),
                "add x0,x0,#1", "subs x1,x1,#1", "b.ne one", "done:", "mov w0,w2", "ret",
                "extent:", "movz x0,#1,lsl #32", "ret", "null:", "movz x0,#2,lsl #32", "ret",
                "overflow:", "movz x0,#3,lsl #32", "ret",
            ]
            with tempfile.TemporaryDirectory() as folder:
                obj = Path(folder) / "oracle.o"
                subprocess.run([clang, "--target=aarch64-linux-android26", "-c", "-x", "assembler", "-",
                                "-o", obj], input="\n".join(lines)+"\n", text=True, check=True, timeout=30)
                raw = obj.read_bytes()
            at, = struct.unpack_from("<Q", raw, 40)
            count, = struct.unpack_from("<H", raw, 60)
            rows = [struct.unpack_from("<IIQQQQIIQQ", raw, at+64*i) for i in range(count)]
            text, = [raw[r[4]:r[4]+r[5]] for r in rows if r[2] & 4]
            self.assertEqual(text, encode(Scan("count_test", extent, byte)))
