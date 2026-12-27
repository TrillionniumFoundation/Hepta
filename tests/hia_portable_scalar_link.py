"""Optional LLD cross-link and Linux x86-64 C ABI controls."""
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
import zipfile

from hepta.hia_arm64_object_format import bind_arm64_scalar_object
from tests.test_hia_portable_scalar import SOURCE
from tools.build_hia_portable_scalar import ANDROID, IOS, LINUX_X86, MAC, build


class PortableLinkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name).resolve()
        cls.lld = os.environ.get("PORTABLE_SCALAR_LLD", "lld")
        path = cls.root / "objects.zip"
        cls.report = build(SOURCE, path, emulate=True)
        with zipfile.ZipFile(path) as bundle:
            for target in cls.report["objects"]:
                bundle.extract(target + ".o", cls.root)
        cls.common = bind_arm64_scalar_object(
            (cls.root / (MAC + ".o")).read_bytes(), "affine", MAC).text

    def _run(self, *args, success=True):
        result = subprocess.run(args, cwd=self.root, capture_output=True, timeout=20)
        self.assertEqual(result.returncode == 0, success, result.stderr.decode(errors="replace"))
        return result

    def test_apple_platform_and_linked_text(self):
        for name, target, platform, version in (("macos", MAC, 1, 13), ("ios", IOS, 2, 16)):
            other = MAC if target == IOS else IOS
            minimum = f"{version}.0"
            args = [self.lld, "-flavor", "darwin", "-dylib", "-arch", "arm64",
                    "-platform_version", name, minimum, minimum, "-no_adhoc_codesign",
                    "-install_name", "@rpath/libaffine.dylib"]
            self._run(*args, "-o", name + ".dylib", target + ".o")
            raw = (self.root / (name + ".dylib")).read_bytes()
            header = struct.unpack_from("<8I", raw)
            self.assertEqual(header[:4], (0xfeedfacf, 0x0100000c, 0, 6))
            cursor, versions, texts = 32, [], []
            for _ in range(header[4]):
                cmd, size = struct.unpack_from("<II", raw, cursor)
                if cmd == 0x32:
                    versions.append(struct.unpack_from("<II", raw, cursor + 8))
                if cmd == 0x19:
                    seg = struct.unpack_from("<II16sQQQQiiII", raw, cursor)
                    if seg[2].rstrip(b"\0") == b"__TEXT":
                        self.assertEqual(seg[7:9], (5, 5))
                        for index in range(seg[9]):
                            sec = struct.unpack_from("<16s16sQQI", raw, cursor + 72 + 80 * index)
                            if sec[0].rstrip(b"\0") == b"__text":
                                texts.append(raw[sec[4]:sec[4] + sec[3]])
                cursor += size
            self.assertEqual(cursor, 32 + header[5])
            self.assertEqual(versions, [(platform, version << 16)])
            self.assertEqual(texts, [self.common])
            result = self._run(*args, "-o", name + "-wrong.dylib", other + ".o", success=False)
            self.assertIn(b"platform", result.stderr.lower())

    def test_android_shared_object_text_and_16k_pages(self):
        from elftools.elf.elffile import ELFFile
        self._run(self.lld, "-flavor", "gnu", "-shared", "-m", "aarch64elf",
                  "--no-undefined", "-z", "max-page-size=16384", "-z", "noexecstack",
                  "-soname", "libaffine.so", "-o", "android.so", ANDROID + ".o")
        with (self.root / "android.so").open("rb") as stream:
            elf = ELFFile(stream)
            self.assertEqual((elf["e_machine"], elf["e_type"]), ("EM_AARCH64", "ET_DYN"))
            text = elf.get_section_by_name(".text")
            self.assertEqual(text.data(), self.common)
            symbols = elf.get_section_by_name(".dynsym").get_symbol_by_name("affine")
            self.assertEqual(len(symbols), 1)
            self.assertEqual(symbols[0]["st_value"], text["sh_addr"])
            self.assertEqual(symbols[0]["st_size"], len(self.common))
            loads = list(elf.iter_segments(type="PT_LOAD"))
            self.assertTrue(loads)
            for seg in loads:
                self.assertGreaterEqual(seg["p_align"], 16384)
                self.assertEqual((seg["p_offset"] - seg["p_vaddr"]) % 16384, 0)
                self.assertIn(seg["p_flags"], (4, 5, 6))
            self.assertEqual([s["p_flags"] for s in elf.iter_segments(type="PT_GNU_STACK")], [6])

    def test_x86_native_c_abi(self):
        rows = self.report["emulation"]["matched_cases"]
        checks = []
        for row in rows:
            args = ",".join(str(arg) + "U" for arg in row["arguments"])
            checks.append(f"if (affine({args}) != {row['result']}U) return 1;")
        (self.root / "caller.c").write_text(
            "#include <stdint.h>\nextern uint32_t affine(uint32_t,uint32_t,uint32_t);\n"
            "int main(void){\n" + "\n".join(checks) + "\nreturn 0;\n}\n", encoding="ascii")
        self.assertEqual(len(checks), 41)
        self._run("cc", "-std=c11", "caller.c", LINUX_X86 + ".o", "-o", "caller")
        self._run("./caller")
