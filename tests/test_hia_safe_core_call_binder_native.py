"""Actual HIA ELF binder controls; hosted parsing is disabled during binding.

Reference parsing locates mutations and compares independently produced fixtures
before the guarded native call. Corrupt ELF bytes are never loaded or executed.
Structural binding and semantic equivalence are separate tested obligations.
"""
from __future__ import annotations

from copy import deepcopy
import ctypes
from hashlib import sha256
import os
import struct
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_safe_core_call_binder_native import (
    SOURCE, SELECTOR, REQUEST, REQUEST_HEAD, OUTPUT, WORKSPACE, selected_call_binder,
)
from hepta.hia_safe_core_calls import CallProofRejected
from hepta.hia_safe_core_calls_elf import CallELF, bind_call_artifact
from hepta.hia_safe_core_calls_native import validate_native_call_artifact
from tests.test_hia_safe_core_calls import call_program, build, patch_text
from tests.test_hia_safe_core_calls_native import disabled_hosted_semantics, save, branch_program
from tools.generate_hia_safe_core_call_binder import document


def change(raw, at, value, fmt="<Q"):
    result = bytearray(raw)
    struct.pack_into(fmt, result, at, value)
    return bytes(result)


def chain_program(count):
    result = call_program()
    entry, leaf = deepcopy(result["functions"][0]), deepcopy(result["functions"][1])
    functions = []
    for index in range(count - 1):
        current = deepcopy(entry)
        current["name"] = "transform" if index == 0 else "step_" + str(index)
        target = "calculate" if index + 2 == count else "step_" + str(index + 1)
        for block in current["blocks"]:
            for operation in block["ops"]:
                if operation["op"] == "call":
                    operation["attrs"]["function"] = target
        functions.append(current)
    result["functions"] = functions + [leaf]
    return result


class NativeCallELFBinderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.binder = selected_call_binder()
        if cls.binder is None:
            raise RuntimeError("actual source-bound native ELF binder is mandatory; no skips")
        cls.program = call_program()
        cls.obj, cls.final = build(cls.program)
        cls.left, cls.right = CallELF(cls.obj, 1), CallELF(cls.final, 3)
        cls.expected = bind_call_artifact(cls.obj, cls.final, ("transform", "calculate"), "transform")
        cls.object_shoff = struct.unpack_from("<Q", cls.obj, 40)[0]
        cls.final_shoff = struct.unpack_from("<Q", cls.final, 40)[0]

    def bind(self, obj=None, final=None, names=("transform", "calculate"), label=None, export="transform"):
        obj = self.obj if obj is None else obj
        final = self.final if final is None else final
        with disabled_hosted_semantics() as guard:
            result = self.binder.bind(obj, final, names, export)
        self.assertEqual(guard["trips"], [])
        self.assertGreater(guard["native_adapter_entries"][0], 0)
        save(label or self._testMethodName, {
            "object_sha256": sha256(obj).hexdigest(), "final_sha256": sha256(final).hexdigest(),
            "object_bytes": len(obj), "final_bytes": len(final), "accepted": result is not None,
            "binding": None if result is None else result["binding"],
            "disabled_hosted_entries": guard["trips"],
            "native_adapter_entries": guard["native_adapter_entries"][0],
            "mutated_product_code_executed": False,
        })
        return result

    def refuse_cases(self, cases):
        for label, obj, final in cases:
            with self.subTest(case=label):
                self.assertIsNone(self.bind(obj, final, label=label))

    def test_source_matches_reviewed_independent_HIA_byte_checker(self):
        self.assertEqual(SOURCE.read_text(), render_assembly(document()))

    def test_actual_complete_ELF_inventory_matches_for_bounded_closures(self):
        programs = [("base", self.program), ("repeat", call_program(repeated=True)),
                    ("nested", call_program(nested=True)), ("u16", call_program(typ="u16")),
                    ("u32", call_program(typ="u32")), ("u64", call_program(typ="u64")),
                    ("branch-trap", branch_program()), ("eight-Core-functions", chain_program(8))]
        for label, program in programs:
            with self.subTest(case=label):
                obj, final = build(program)
                names = tuple(row["name"] for row in program["functions"])
                expected = bind_call_artifact(obj, final, names, "transform")
                actual = self.bind(obj, final, names, "actual-native-bind-" + label)
                self.assertIsNotNone(actual)
                for key in expected:
                    if key != "binding":
                        self.assertEqual(actual[key], expected[key])
                for key in expected["binding"]:
                    if key != "profile":
                        self.assertEqual(actual["binding"][key], expected["binding"][key])
                self.assertFalse(actual["binding"]["hosted_ELF_parser_used"])
                self.assertTrue(actual["binding"]["native_canonical_section_and_symbol_order_required"])

    def test_complete_header_and_extent_authorities_refuse(self):
        cases = []
        for name, raw in (("object", self.obj), ("final", self.final)):
            specs = [("magic", 0, 0, "<I"), ("endianness", 5, 2, "<B"),
                     ("OSABI", 7, 3, "<B"), ("ABI-padding", 15, 1, "<B"),
                     ("kind", 16, 2, "<H"), ("ISA", 18, 183, "<H"),
                     ("version", 20, 2, "<I"), ("entry", 24, 1, "<Q"),
                     ("phoff", 32, 128, "<Q"), ("shoff-overflow", 40, (1 << 64) - 1, "<Q"),
                     ("flags", 48, 1, "<I"), ("ehsize", 52, 63, "<H"),
                     ("phsize", 54, 64, "<H"), ("phcount", 56, 7, "<H"),
                     ("shsize", 58, 63, "<H"), ("shcount", 60, 65535, "<H"),
                     ("shnames", 62, 65535, "<H")]
            for label, at, value, fmt in specs:
                changed = change(raw, at, value, fmt)
                cases.append((name + "-header-" + label, changed if name == "object" else self.obj,
                              changed if name == "final" else self.final))
            cases += [(name + "-truncated", raw[:-1] if name == "object" else self.obj,
                       raw[:-1] if name == "final" else self.final),
                      (name + "-unowned-trailing-byte", raw + b"\0" if name == "object" else self.obj,
                       raw + b"\0" if name == "final" else self.final)]
        self.refuse_cases(cases)

    def test_section_alignment_alias_and_closed_metadata_refuse(self):
        cases = []
        for label, raw, shoff, section in (
            ("object-text", self.obj, self.object_shoff, self.left.section(".text")),
            ("object-rela", self.obj, self.object_shoff, self.left.section(".rela.text")),
            ("final-text", self.final, self.final_shoff, self.right.section(".text")),
            ("final-dynsym", self.final, self.final_shoff, self.right.section(".dynsym")),
            ("final-dynamic", self.final, self.final_shoff, self.right.section(".dynamic"))):
            row = shoff + section["index"] * 64
            specs = [("type", 4, section["type"] ^ 1, "<I"),
                     ("flags", 8, section["flags"] ^ 1, "<Q"),
                     ("name-outside", 0, (1 << 32) - 1, "<I"),
                     ("offset-outside", 24, (1 << 64) - 1, "<Q"),
                     ("size-outside", 32, (1 << 64) - 1, "<Q"),
                     ("link", 40, section["link"] ^ 1, "<I"),
                     ("info", 44, section["info"] ^ 1, "<I"),
                     ("alignment", 48, section["align"] * 2, "<Q"),
                     ("entry-size", 56, section["entsize"] ^ 1, "<Q")]
            if section["align"] > 1:
                specs.append(("misaligned-payload", 24, section["offset"] + 1, "<Q"))
            for field, at, value, fmt in specs:
                changed = change(raw, row + at, value, fmt)
                cases.append((label + "-" + field, changed if label.startswith("object") else self.obj,
                              changed if label.startswith("final") else self.final))
        # Keep actual bytes and valid alignment while aliasing string authorities.
        alias = bytearray(self.obj)
        strings, names = self.left.section(".strtab"), self.left.section(".shstrtab")
        struct.pack_into("<Q", alias, self.object_shoff + names["index"] * 64 + 24, strings["offset"])
        cases.append(("object-aliased-section-authority", bytes(alias), self.final))
        self.refuse_cases(cases)

    def test_all_function_extent_symbol_and_wrapper_bindings_refuse(self):
        symbols = self.left.section(".symtab")
        dynsym = self.right.section(".dynsym")
        cases = []
        for index in range(2, 5):
            at = symbols["offset"] + index * 24
            for field, delta, fmt, value in (
                ("visibility", 5, "<B", self.obj[at + 5] ^ 2),
                ("binding", 4, "<B", self.obj[at + 4] ^ 16),
                ("section", 6, "<H", 0), ("zero-size", 16, "<Q", 0),
                ("extent-overlap", 8, "<Q", 1), ("name", 0, "<I", 0)):
                cases.append(("object-function-" + str(index) + "-" + field,
                              change(self.obj, at + delta, value, fmt), self.final))
        abort = symbols["offset"] + 5 * 24
        cases.append(("defined-abort-import", change(self.obj, abort + 6, 1, "<H"), self.final))
        cases.append(("nonempty-null-symbol", change(self.obj, symbols["offset"], 1), self.final))
        cases.append(("nonempty-section-symbol", change(self.obj, symbols["offset"] + 32, 1), self.final))
        export = dynsym["offset"] + 48
        for label, at, value, fmt in (
            ("entry-address", 8, 4096, "<Q"), ("entry-size", 16, 1, "<Q"),
            ("visibility", 5, 2, "<B"), ("section", 6, 0, "<H"), ("symbol-name", 0, 0, "<I")):
            cases.append(("final-wrapper-" + label, self.obj, change(self.final, export + at, value, fmt)))
        cases.append(("final-null-symbol", self.obj, change(self.final, dynsym["offset"], 1)))
        cases.append(("final-abort-value", self.obj, change(self.final, dynsym["offset"] + 32, 1)))
        self.refuse_cases(cases)

    def test_loader_authorities_hash_GOT_PLT_and_dynamic_hooks_refuse(self):
        cases = []
        for label, section, delta, value, fmt in (
            ("sysv-bucket", ".hash", 8, 1, "<I"), ("sysv-chain", ".hash", 16, 1, "<Q"),
            ("gnu-export-hash", ".gnu.hash", 28, 0, "<I"), ("gnu-bloom", ".gnu.hash", 16, 0, "<Q"),
            ("GOT-initial-value", ".got", 0, 1, "<Q"),
            ("rela-target", ".rela.dyn", 0, 8192, "<Q"),
            ("rela-kind", ".rela.dyn", 8, (1 << 32) | 7, "<Q"),
            ("rela-addend", ".rela.dyn", 16, 1, "<Q"),
            ("PLT-opcode", ".plt", 0, 0x25FE, "<H"),
            ("PLT-target", ".plt", 2, 0, "<I"), ("PLT-hidden-code", ".plt", 6, 0x90, "<B")):
            at = self.right.section(section)["offset"] + delta
            cases.append((label, self.obj, change(self.final, at, value, fmt)))
        dynamic = self.right.section(".dynamic")
        tags = {struct.unpack_from("<Q", self.final, at)[0]: at
                for at in range(dynamic["offset"], dynamic["offset"] + dynamic["size"], 16)}
        for label, old, new in (("DT_INIT-hook", 1, 12), ("DT_NEEDED-duplicate", 4, 1),
                                ("DT_FLAGS-unknown", 30, 0x6FFFFFFB), ("nonterminal-null", 5, 0)):
            cases.append((label, self.obj, change(self.final, tags[old], new)))
        cases.append(("lazy-binding", self.obj, change(self.final, tags[30] + 8, 0)))
        strings = self.right.section(".dynstr")
        libc = self.final.index(b"libc.so.6\0", strings["offset"], strings["offset"] + strings["size"])
        cases.append(("unreviewed-dependency", self.obj, change(self.final, libc, ord("x"), "<B")))
        gap = self.expected["text_vaddr"] + len(self.expected["text"])
        self.assertLess(gap, self.right.section(".plt")["offset"])
        cases.append(("executable-gap-byte", self.obj, change(self.final, gap, 0x90, "<B")))
        self.refuse_cases(cases)

    def test_complete_program_header_memory_authorities_refuse(self):
        cases = []
        for index, segment in enumerate(self.right.segments):
            start = 64 + index * 56
            for label, at, value, fmt in (
                ("type", 0, segment["type"] ^ 1, "<I"),
                ("permissions", 4, segment["flags"] ^ 1, "<I"),
                ("file-offset", 8, segment["offset"] + 8, "<Q"),
                ("vaddr", 16, segment["addr"] + 8, "<Q"),
                ("paddr", 24, segment["addr"] + 8, "<Q"),
                ("filesz", 32, segment["filesz"] + 1, "<Q"),
                ("memsz", 40, segment["memsz"] + 1, "<Q"),
                ("alignment", 48, segment["align"] + 1, "<Q")):
                cases.append(("segment-" + str(index) + "-" + label,
                              self.obj, change(self.final, start + at, value, fmt)))
        self.refuse_cases(cases)

    def test_every_relocation_and_entire_nonrelocated_text_is_bound(self):
        rela, text = self.left.section(".rela.text"), self.left.section(".text")
        records = self.expected["binding"]["relocations"]
        cases = []
        for index, record in enumerate(records):
            at = rela["offset"] + index * 24
            for label, delta, value in (("offset-zero", 0, 0), ("offset-overflow", 0, (1 << 64) - 1),
                                       ("unknown-symbol", 8, (100 << 32) | 4),
                                       ("wrong-kind", 8, (5 << 32) | 1),
                                       ("wrong-addend", 16, (1 << 64) - 5)):
                cases.append(("relocation-" + str(index) + "-" + label,
                              change(self.obj, at + delta, value), self.final))
            cases.append(("object-resolved-call-" + str(index),
                          change(self.obj, text["offset"] + record["offset"], 1, "<I"), self.final))
            cases.append(("object-wrong-call-opcode-" + str(index),
                          change(self.obj, text["offset"] + record["offset"] - 1, 0xE9, "<B"), self.final))
            cases.append(("wrong-final-call-target-" + str(index), self.obj,
                          change(self.final, self.expected["text_vaddr"] + record["offset"],
                                 record["displacement"] + 1, "<i")))
        duplicate = bytearray(self.obj)
        duplicate[rela["offset"] + 24:rela["offset"] + 48] = duplicate[rela["offset"]:rela["offset"] + 24]
        cases.append(("duplicate-relocation", bytes(duplicate), self.final))
        cases.append(("nonrelocated-final-byte", self.obj,
                      change(self.final, self.expected["text_vaddr"], self.expected["text"][0] ^ 1, "<B")))
        self.refuse_cases(cases)
        # Binding is not semantic equivalence. A consistently changed callee
        # remains byte-bound; the semantic suite must (and does) refute its proof.
        pc = self.expected["functions"]["__hia_native_fn_1"]["value"]
        source = self.expected["text"][pc:]
        constant = source.index(b"\x48\xb8\x07\x00\x00\x00\x00\x00\x00\x00")
        pair = patch_text(self.obj, self.final, pc + constant + 2, (7).to_bytes(8, "little"), (8).to_bytes(8, "little"))
        self.assertIsNotNone(self.bind(pair[0], pair[1], label="consistent-wrong-callee-is-only-byte-bound"))

    def test_native_request_bounds_and_missing_native_selector_refuse(self):
        name = b"transform"
        frame = REQUEST_HEAD.pack(REQUEST, len(self.obj), len(self.final), 2, len(name), 0, 0, 0, name) + self.obj + self.final
        cases = [("magic", change(frame, 0, 0)), ("wrong-object-extent", change(frame, 8, len(self.obj) + 1)),
                 ("oversized-ELF", change(frame, 8, (8 << 20) + 1)), ("one-Core-function", change(frame, 24, 1)),
                 ("nine-Core-functions", change(frame, 24, 9)), ("reserved", change(frame, 40, 1)),
                 ("non-ASCII-export", change(frame, 64, 128, "<B")),
                 ("nonzero-name-padding", change(frame, 64 + len(name), 1, "<B")),
                 ("truncated-frame", frame[:-1]), ("unowned-frame-tail", frame + b"\0")]
        for label, raw in cases:
            with self.subTest(case=label), disabled_hosted_semantics() as guard:
                source = ctypes.create_string_buffer(raw, len(raw))
                output, workspace = ctypes.create_string_buffer(OUTPUT), ctypes.create_string_buffer(WORKSPACE)
                result = self.binder._checked_default_entry(source, len(source), output, len(output),
                                                            workspace, len(workspace))
                self.assertEqual(result, 0)
                self.assertEqual(source.raw, raw)
                self.assertEqual(guard["trips"], [])
            save("raw-native-binder-request-" + label, {"accepted": False,
                 "request_sha256": sha256(raw).hexdigest(), "disabled_hosted_entries": guard["trips"]})
        for export in ("abort", "__hia_native_fn_0"):
            self.assertIsNone(self.bind(names=(export, "calculate"), export=export,
                                        label="export-collision-" + export))
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop(SELECTOR, None)
            with disabled_hosted_semantics(), self.assertRaisesRegex(CallProofRejected, "native ELF binder is required"):
                validate_native_call_artifact(self.program, self.obj, self.final, export="transform")
        save("missing-native-binder-fails-closed", {"hosted_fallback_used": False, "accepted": False,
             "disabled_hosted_entries": []})


if __name__ == "__main__":
    unittest.main()
