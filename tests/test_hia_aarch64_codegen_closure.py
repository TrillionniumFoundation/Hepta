"""Admission tests for physical codegen and its independent ABI observer."""
from __future__ import annotations

import copy
from pathlib import Path
import struct
import unittest

from tools import qualify_hia_aarch64_android_selfbootstrap as base
from tools import qualify_hia_aarch64_target_codegen_closure as closure
from tools import qualify_hia_aarch64_codegen_abi as abi


class AArch64CodegenClosureTests(unittest.TestCase):
    def predecessor(self):
        identity = {"commit": "a" * 40, "tree": "b" * 40, "worktree_clean": True}
        report = {"passed": True, "unknown_effect": False, "serial": "physical-device",
                  "scope": "ACTUAL_ANDROID_BOUNDED_NATIVE_SELFBOOTSTRAP_ONLY",
                  "source_identity_before": copy.deepcopy(identity), "source_identity_after": copy.deepcopy(identity),
                  "target_compiler_selfcompile": True, "target_hia_packer_selfcompile": True,
                  "source_manifest": {name: {"bytes": 1, "sha256": "0" * 64} for name in base.SOURCE_FILES},
                  "profile": copy.deepcopy(base.EXPECTED_PROFILE),
                  "execution_profile": copy.deepcopy(base.EXPECTED_EXECUTION_PROFILE)}
        return report, identity

    def test_predecessor_rejects_other_source_target_unknown_and_type_alias(self):
        original, identity = self.predecessor()
        self.assertEqual(closure.admit_predecessor(original, identity, "physical-device", base), original["source_manifest"])
        for field, value in (("passed", 1), ("unknown_effect", True), ("serial", "another-device"),
                             ("scope", "other"), ("target_compiler_selfcompile", False)):
            report = copy.deepcopy(original)
            report[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                closure.admit_predecessor(report, identity, "physical-device", base)
        for change in ({"commit": "c" * 40}, {"worktree_clean": 1}):
            report = copy.deepcopy(original)
            report["source_identity_before"].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                closure.admit_predecessor(report, identity, "physical-device", base)

    def test_predecessor_rejects_deleted_authority_and_relaxed_profile(self):
        original, identity = self.predecessor()
        variants = [copy.deepcopy(original) for _ in range(4)]
        variants[0]["source_manifest"].pop("tools/hia_selfhost_aarch64_codegen.py")
        next(iter(variants[1]["source_manifest"].values()))["bytes"] = True
        variants[2]["profile"]["original_one_mib_profile_qualified"] = 0
        variants[3]["execution_profile"]["wall_seconds"] = 21
        for report in variants:
            with self.assertRaises(ValueError):
                closure.admit_predecessor(report, identity, "physical-device", base)

    def test_mutation_is_unique_and_stays_in_retained_wrapper_author(self):
        source = (Path(__file__).resolve().parents[1] / "examples/hia_bootstrap/selfhost_aarch64_host4.hepta").read_bytes()
        changed = closure.mutated_codegen(source)
        self.assertNotEqual(changed, source)
        self.assertEqual(len(changed), len(source))
        self.assertEqual(changed.replace(b'{"value":3506521087}', b'{"value":3506504703}'), source)
        variants = (source + b'{"value":3506504703}', source.replace(b"fn f13(", b"fn f999(", 1), changed)
        for raw in variants:
            with self.assertRaises(ValueError):
                closure.mutated_codegen(raw)

    def cli(self):
        from tools.generate_hia_core_json_cli_aarch64_host4 import template
        prefix, holes, _ = template()
        self.assertEqual(holes, closure.CLI_HOLES)
        frontend, compiler = b"front000", b"compiler"
        raw = bytearray(prefix + frontend + compiler)
        struct.pack_into("<QQ", raw, 96, len(raw), len(raw))
        struct.pack_into("<I", raw, holes["profile"], 0x52800026)
        for name, target in (("frontend", len(prefix)), ("compiler", len(prefix) + len(frontend))):
            struct.pack_into("<I", raw, holes[name], 0x94000000 | ((target - holes[name]) // 4))
        return bytes(raw), frontend, compiler

    def test_complete_cli_prefix_and_payload_are_checked(self):
        raw, frontend, compiler = self.cli()
        closure.inspect_cli(raw, frontend, compiler)
        for index in range(len(raw)):
            altered = bytearray(raw)
            altered[index] ^= 1
            with self.subTest(byte=index), self.assertRaises(ValueError):
                closure.inspect_cli(altered, frontend, compiler)
        for f, c in ((b"", compiler), (frontend[:-1], compiler), (frontend, compiler + b"1234")):
            with self.assertRaises(ValueError):
                closure.inspect_cli(raw, f, c)

    def test_new_core_json_and_direct_assembly_have_same_verified_program(self):
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program import verify_program
        program, assembly = closure.new_program()
        self.assertEqual(verify_program(program).as_dict(), assemble_program(assembly).as_dict())

    def test_wrapper_requires_frame_pointer_restore_and_aligned_reservation(self):
        for count in (64, 80):
            raw = struct.pack("<6I", 0xA9BF7BFD, 0x910003FD, 0xD10003FF | (count << 10),
                              0x910003BF, 0xA8C17BFD, 0xD65F03C0)
            self.assertEqual(abi.wrapper(raw, count), raw)
            altered = bytearray(raw)
            struct.pack_into("<I", altered, 12, 0x910103FF)  # ADD SP,SP,#64 is not the retained restore.
            with self.assertRaises(ValueError):
                abi.wrapper(altered, count)
        with self.assertRaises(ValueError):
            abi.wrapper(b"", 64)
        with self.assertRaises(ValueError):
            abi.wrapper(raw, 72)

    def oracle_object(self):
        images = [struct.pack("<6I", 0xA9BF7BFD, 0x910003FD, 0xD10003FF | (n << 10),
                              0x910003BF, 0xA8C17BFD, 0xD65F03C0) for n in (64, 80)]
        text = struct.pack("<4I", *([0xD503201F] * 4)) + b"".join(images)
        strings = b"\0_start\0actual_original\0actual_changed\0"
        symbols = bytes(24)
        for name, at, size in ((b"_start", 0, 16), (b"actual_original", 16, 24), (b"actual_changed", 40, 24)):
            symbols += struct.pack("<IBBHQQ", strings.index(name), 0x12, 0, 1, at, size)
        names = b"\0.text\0.symtab\0.strtab\0.shstrtab\0"
        raw = bytearray(bytes(64) + text)
        symbol_at = len(raw)
        raw += symbols
        string_at = len(raw)
        raw += strings
        names_at = len(raw)
        raw += names
        raw += bytes((-len(raw)) % 8)
        table = len(raw)
        rows = [(0,) * 10,
                (names.index(b".text"), 1, 6, 0, 64, len(text), 0, 0, 4, 0),
                (names.index(b".symtab"), 2, 0, 0, symbol_at, len(symbols), 3, 1, 8, 24),
                (names.index(b".strtab"), 3, 0, 0, string_at, len(strings), 0, 0, 1, 0),
                (names.index(b".shstrtab"), 3, 0, 0, names_at, len(names), 0, 0, 1, 0)]
        for row in rows:
            raw += struct.pack("<IIQQQQIIQQ", *row)
        raw[:64] = b"\x7fELF\x02\x01\x01" + bytes(9) + struct.pack("<HHIQQQIHHHHHH", 1, 183, 1, 0, 0, table, 0, 64, 0, 0, 64, 5, 4)
        return raw, text, images, table, symbol_at

    def test_oracle_retains_complete_images_and_rejects_relocations_or_undefined_symbols(self):
        raw, text, images, table, symbol_at = self.oracle_object()
        observed, symbols = abi.object_text(raw, images)
        self.assertEqual(observed, text)
        self.assertEqual(symbols["actual_changed"], {"offset": 40, "bytes": 24})
        variants = [bytearray(raw) for _ in range(3)]
        variants[0][64 + 16] ^= 1
        struct.pack_into("<I", variants[1], table + 3 * 64 + 4, 4)
        struct.pack_into("<H", variants[2], symbol_at + 2 * 24 + 6, 0)
        for altered in variants:
            with self.assertRaises(ValueError):
                abi.object_text(altered, images)

    def test_test_only_elf_keeps_code_rx_data_rw_and_stack_nonexecutable(self):
        text = struct.pack("<I", 0xD65F03C0)
        raw = abi.oracle_elf(text)
        self.assertEqual(raw[4096:4100], text)
        rows = [struct.unpack_from("<IIQQQQQQ", raw, 64 + 56 * i) for i in range(3)]
        self.assertEqual([row[:2] for row in rows], [(1, 5), (1, 6), (0x6474E551, 6)])
        self.assertEqual(len(raw), rows[1][2] + rows[1][5])
        self.assertEqual(raw[rows[1][2]:], bytes(131072))


if __name__ == "__main__":
    unittest.main()
