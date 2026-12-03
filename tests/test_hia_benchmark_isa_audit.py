"""Real ELF/IFUNC controls for the independent v8 ISA observer."""
from hashlib import sha256
import ctypes
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from tools.hia_benchmark_isa_audit import audit_loaded_symbols, check_v3, decode


@unittest.skipUnless(sys.platform == "linux" and shutil.which("gcc") and shutil.which("as")
                     and shutil.which("objdump"), "Linux GNU native toolchain required")
class LoadedIsaTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-isa-control-")
        self.directory = Path(self.temporary.name)
        self.addCleanup(self.temporary.cleanup)

    def assembly(self, name, body, *, extra=()):
        source = self.directory / (name + ".S")
        source.write_text(".intel_syntax noprefix\n.text\n" + body +
                          '\n.section .note.GNU-stack,"",@progbits\n')
        target = source.with_suffix(".so")
        subprocess.run(["gcc", "-shared", "-fPIC", "-nostdlib", str(source), *extra,
                        "-o", str(target)], check=True, capture_output=True)
        return target

    def test_real_avx2_closure_and_backward_branch(self):
        path = self.assembly("avx2", ".global kernel\n.type kernel,@function\nkernel:\n"
            "vpxor ymm0,ymm0,ymm0\nxor eax,eax\nmov ecx,3\n1:\nadd eax,ecx\n"
            "dec ecx\njne 1b\nvzeroupper\nret\n.size kernel,.-kernel")
        report = audit_loaded_symbols(path, ["kernel"])
        self.assertTrue(report["ok"])
        self.assertEqual(report["feature_check"]["profile"], "x86-64-v3")
        self.assertEqual(report["instruction_count"], 8)
        self.assertEqual(report["images"][0]["sha256"], sha256(path.read_bytes()).hexdigest())
        self.assertTrue(report["images"][0]["actual_file_bytes_match"])

    def test_actual_evex_sha_and_unknown_indirect_are_refused(self):
        for name, instruction, reason in (
                ("evex", "vmovdqu64 zmm0,ZMMWORD PTR [rdi]", "EVEX"),
                ("sha", "sha256rnds2 xmm0,xmm1,xmm0", "declared ISA"),
                ("rtm", "xtest", "declared ISA"),
                ("indirect", "jmp rax", "indirect control")):
            with self.subTest(instruction=instruction):
                path = self.assembly(name, ".global kernel\n.type kernel,@function\nkernel:\n"
                                     + instruction + "\nret\n.size kernel,.-kernel")
                with self.assertRaisesRegex(ValueError, reason):
                    audit_loaded_symbols(path, ["kernel"])

    def test_real_versioned_ifunc_uses_loaded_got_target(self):
        # A versioned test provider keeps libc's already-loaded public memcpy
        # from interposing. Its resolver actually selects the AVX2 entry; the
        # unselected AVX512 entry remains present to defeat whole-file guessing.
        versions = self.directory / "versions.map"
        versions.write_text("HIA_ISA_CONTROL_1 { global: memcpy; local: *; };\n")
        provider = self.assembly("provider", ".global memcpy\n.type memcpy,@gnu_indirect_function\n"
            "memcpy:\nlea rax,[rip+selected]\nret\n.size memcpy,.-memcpy\n"
            "selected:\nvpxor ymm0,ymm0,ymm0\nvzeroupper\nmov rax,rdi\nret\n"
            "unselected:\nvmovdqu64 zmm0,ZMMWORD PTR [rdi]\nret",
            extra=("-Wl,--version-script=" + str(versions), "-Wl,-soname,provider.so"))
        path = self.assembly("consumer", ".global kernel\n.type kernel,@function\nkernel:\n"
            "jmp memcpy@PLT\n.size kernel,.-kernel",
            extra=(str(provider), "-Wl,-rpath," + str(self.directory)))
        report = audit_loaded_symbols(path, ["kernel"])
        bindings = [row for image in report["images"] for row in image["imports"]]
        self.assertEqual(len(bindings), 1)
        self.assertEqual(bindings[0]["name"], "memcpy")
        self.assertEqual(bindings[0]["provider"], str(provider))
        self.assertEqual(bindings[0]["observation"], "actual RTLD_NOW GOT slot")
        observed = [row["assembly"] for image in report["images"] for row in image["instructions"]]
        self.assertTrue(any("vpxor" in row for row in observed))
        self.assertFalse(any("zmm" in row for row in observed))

    def test_actual_out_of_profile_ifunc_is_refused(self):
        versions = self.directory / "versions.map"
        versions.write_text("HIA_ISA_CONTROL_2 { global: memcpy; local: *; };\n")
        provider = self.assembly("bad-provider", ".global memcpy\n.type memcpy,@gnu_indirect_function\n"
            "memcpy:\nlea rax,[rip+selected]\nret\n.size memcpy,.-memcpy\n"
            "selected:\nvmovdqu64 zmm0,ZMMWORD PTR [rdi]\nret",
            extra=("-Wl,--version-script=" + str(versions), "-Wl,-soname,bad-provider.so"))
        path = self.assembly("bad-consumer", ".global kernel\n.type kernel,@function\nkernel:\n"
            "jmp memcpy@PLT\n.size kernel,.-kernel",
            extra=(str(provider), "-Wl,-rpath," + str(self.directory)))
        with self.assertRaisesRegex(ValueError, "EVEX"):
            audit_loaded_symbols(path, ["kernel"])

    def test_unregistered_import_and_export_are_refused(self):
        path = self.assembly("other", ".global kernel\n.type kernel,@function\nkernel:\n"
            "jmp puts@PLT\n.size kernel,.-kernel", extra=("-lc",))
        with self.assertRaisesRegex(ValueError, "unregistered imported kernel call"):
            audit_loaded_symbols(path, ["kernel"])
        with self.assertRaises(AttributeError):
            audit_loaded_symbols(path, ["foreign_export"])

    def test_exact_compatible_landing_pad_is_recorded(self):
        path = self.assembly("landing", ".global kernel\n.type kernel,@function\nkernel:\n"
                             "endbr64\nret\n.size kernel,.-kernel")
        report = audit_loaded_symbols(path, ["kernel"])
        self.assertEqual(report["feature_check"]["exact_compatible_endbr64_nops"], 1)

    def test_legacy_prefix_does_not_hide_return_or_indirect_jump(self):
        path = self.assembly("rep-return", ".global kernel\n.type kernel,@function\nkernel:\n"
                             "rep ret\n.size kernel,.-kernel\nvmovdqu64 zmm0,ZMMWORD PTR [rdi]")
        report = audit_loaded_symbols(path, ["kernel"])
        self.assertEqual(report["instruction_count"], 1)
        path = self.assembly("prefixed-indirect", ".global kernel\n.type kernel,@function\nkernel:\n"
                             ".byte 0x3e,0xff,0xe0\n.size kernel,.-kernel")
        with self.assertRaisesRegex(ValueError, "indirect control"):
            audit_loaded_symbols(path, ["kernel"])

    def test_actual_abort_plt_has_no_fallthrough_but_returning_calls_do(self):
        path = self.assembly("abort-boundary", ".global kernel\n.type kernel,@function\nkernel:\n"
            "call abort@PLT\n.size kernel,.-kernel\n"
            "vmovdqu64 zmm0,ZMMWORD PTR [rdi]\njmp rax", extra=("-lc",))
        report = audit_loaded_symbols(path, ["kernel"])
        self.assertTrue(report["ok"])
        self.assertEqual([row["name"] for row in report["explicit_terminal_boundaries"]], ["abort"])
        self.assertFalse(any("zmm" in row["assembly"] for image in report["images"]
                             for row in image["instructions"]))
        path = self.assembly("returning-call", ".global kernel\n.type kernel,@function\nkernel:\n"
            "call returning\nvmovdqu64 zmm0,ZMMWORD PTR [rdi]\nret\n.size kernel,.-kernel\n"
            "returning:\nret")
        with self.assertRaisesRegex(ValueError, "EVEX"):
            audit_loaded_symbols(path, ["kernel"])

    def test_declared_relative_pointer_is_followed_and_mutation_is_refused(self):
        path = self.assembly("relative", ".global kernel\n.type kernel,@function\nkernel:\n"
            "jmp QWORD PTR [rip+pointer_slot]\n.size kernel,.-kernel\n"
            "local_target:\nvpxor ymm0,ymm0,ymm0\nvzeroupper\nret\n"
            '.section .data.rel.ro,"aw",@progbits\n.global pointer_slot\n'
            ".protected pointer_slot\n.type pointer_slot,@object\npointer_slot:\n"
            ".quad local_target\n.size pointer_slot,8")
        report = audit_loaded_symbols(path, ["kernel"])
        transfers = [row for image in report["images"] for row in image["local_relative_transfers"]]
        self.assertEqual(len(transfers), 1)
        self.assertEqual(transfers[0]["relocation_kind"], 8)
        self.assertTrue(any("vpxor" in row["assembly"] for image in report["images"]
                            for row in image["instructions"]))
        library = ctypes.CDLL(str(path))
        slot = ctypes.c_void_p.in_dll(library, "pointer_slot")
        old = slot.value
        page = ctypes.addressof(slot) & -4096
        libc = ctypes.CDLL(None)
        libc.mprotect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
        self.assertEqual(libc.mprotect(page, 4096, 3), 0)
        slot.value = old + 1
        self.assertEqual(libc.mprotect(page, 4096, 1), 0)
        try:
            with self.assertRaisesRegex(ValueError, "relative pointer differs"):
                audit_loaded_symbols(path, ["kernel"])
        finally:
            self.assertEqual(libc.mprotect(page, 4096, 3), 0)
            slot.value = old
            self.assertEqual(libc.mprotect(page, 4096, 1), 0)
        path = self.assembly("relative-evex", ".global kernel\n.type kernel,@function\nkernel:\n"
            "jmp QWORD PTR [rip+slot]\n.size kernel,.-kernel\n"
            "local_target:\nvmovdqu64 zmm0,ZMMWORD PTR [rdi]\nret\n"
            '.section .data.rel.ro,"aw",@progbits\nslot:\n.quad local_target')
        with self.assertRaisesRegex(ValueError, "EVEX"):
            audit_loaded_symbols(path, ["kernel"])
        path = self.assembly("undeclared-pointer", ".global kernel\n.type kernel,@function\nkernel:\n"
            "jmp QWORD PTR [rip+slot]\n.size kernel,.-kernel\n"
            '.section .data.rel.ro,"aw",@progbits\nslot:\n.quad 0')
        with self.assertRaisesRegex(ValueError, "not a declared ELF relocation"):
            audit_loaded_symbols(path, ["kernel"])

    def test_nested_abort_frames_do_not_imply_conditional_callees_are_terminal(self):
        path = self.assembly("nested-abort", ".global kernel\n.type kernel,@function\nkernel:\n"
            "call QWORD PTR [rip+slot]\n.size kernel,.-kernel\n"
            "vmovdqu64 zmm0,ZMMWORD PTR [rdi]\n"
            "wrapper:\npush rbp\nmov rbp,rsp\ncall inner\n"
            "jmp rax\ninner:\npush rbp\nmov rbp,rsp\ncall abort@PLT\n"
            '.section .data.rel.ro,"aw",@progbits\nslot:\n.quad wrapper', extra=("-lc",))
        report = audit_loaded_symbols(path, ["kernel"])
        self.assertTrue(report["ok"])
        self.assertEqual([row["name"] for row in report["explicit_terminal_boundaries"]], ["abort"])
        path = self.assembly("conditional-abort", ".global kernel\n.type kernel,@function\nkernel:\n"
            "call wrapper\nvmovdqu64 zmm0,ZMMWORD PTR [rdi]\nret\n.size kernel,.-kernel\n"
            "wrapper:\ntest edi,edi\nje returning\ncall abort@PLT\nreturning:\nret",
            extra=("-lc",))
        with self.assertRaisesRegex(ValueError, "EVEX"):
            audit_loaded_symbols(path, ["kernel"])

    def test_actual_loaded_byte_change_is_refused(self):
        path = self.assembly("changed", ".global kernel\n.type kernel,@function\nkernel:\n"
                             "xor eax,eax\nret\n.size kernel,.-kernel")
        library = ctypes.CDLL(str(path))
        address = ctypes.cast(library.kernel, ctypes.c_void_p).value
        libc = ctypes.CDLL(None)
        libc.mprotect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
        page = address & -4096
        self.assertEqual(libc.mprotect(page, 4096, 3), 0)
        original = ctypes.string_at(address, 1)
        ctypes.memmove(address, b"\x90", 1)
        self.assertEqual(libc.mprotect(page, 4096, 5), 0)
        try:
            with self.assertRaisesRegex(ValueError, "actual executable bytes differ"):
                audit_loaded_symbols(path, ["kernel"])
        finally:
            self.assertEqual(libc.mprotect(page, 4096, 3), 0)
            ctypes.memmove(address, original, 1)
            self.assertEqual(libc.mprotect(page, 4096, 5), 0)


if __name__ == "__main__":
    unittest.main()
