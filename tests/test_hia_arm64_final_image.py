"""Supplied retained ELF relation controls; no target machine code is executed."""
import base64
from dataclasses import FrozenInstanceError
import gzip
from hashlib import sha256
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from hepta.hia_arm64_final_image import (
    Arm64FinalImageUnsupported, MAX_FINAL_BYTES, TARGET, bind_arm64_scalar_final_image,
)
from hepta.hia_arm64_object_format import Arm64ObjectUnsupported, bind_arm64_scalar_object

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_SHA256 = "5c5401fdab95d7e2940fe2792f7c7b587c294b19ce78fce54fb59791daf8b77f"


def retained():
    raw = (ROOT / "tests/fixtures/hia_arm64_linked_retained.json.gz").read_bytes()
    if sha256(raw).hexdigest() != FIXTURE_SHA256:
        raise AssertionError("retained test input capsule changed")
    value = json.loads(gzip.decompress(raw))
    if value["schema"] != "hepta.hia.arm64-linked-retained-fixtures.v1":
        raise AssertionError("retained test input schema differs")

    def decode(row):
        result = base64.b64decode(row["base64"], validate=True)
        if len(result) != row["bytes"] or sha256(result).hexdigest() != row["sha256"]:
            raise AssertionError("retained input full bytes differ from its original identity")
        return result

    manifest = json.loads(decode(value["subjects_manifest"]))
    final = decode(value["final_image"])
    subjects = [(row["name"], decode(row["core"]), decode(row["object"])) for row in value["subjects"]]
    if len(subjects) != 11 or len({name for name, _, _ in subjects}) != 11:
        raise AssertionError("all eleven retained subjects required")
    for row, (name, core, obj) in zip(value["subjects"], subjects):
        actual = [entry for entry in manifest["subjects"] if entry["name"] == name and entry["target"] == TARGET]
        if len(actual) != 1 or actual[0]["object"]["sha256"] != sha256(obj).hexdigest() or (
                actual[0]["canonical_core"]["sha256"] != sha256(core).hexdigest()):
            raise AssertionError("fixture input does not match its retained producer subject")
    return value, final, subjects


def metadata(image, name):
    header = struct.unpack_from("<16sHHIQQQIHHHHHH", image)
    sections = [struct.unpack_from("<IIQQQQIIQQ", image, header[6] + index * 64)
                for index in range(header[12])]
    symbols = next(row for row in sections if row[1] == 2)
    strings = sections[symbols[6]]
    table = image[strings[4]:strings[4] + strings[5]]
    found = []
    for position in range(symbols[4], symbols[4] + symbols[5], 24):
        row = struct.unpack_from("<IBBHQQ", image, position)
        if table[row[0]:table.find(b"\0", row[0])] == name.encode():
            found.append((position, row))
    if len(found) != 1:
        raise AssertionError("fixture symbol is ambiguous")
    return header, sections, symbols, found[0]


def changed(image, offset, pattern, *values):
    result = bytearray(image)
    struct.pack_into(pattern, result, offset, *values)
    return bytes(result)


class Arm64FinalFunctionBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture, cls.final, cls.subjects = retained()

    def setUp(self):
        self.name, self.core, self.obj = self.subjects[0]
        self.header, self.sections, self.symbols, self.symbol = metadata(self.final, self.name)

    def bind(self, final=None, obj=None, name=None, target=TARGET):
        return bind_arm64_scalar_final_image(
            self.obj if obj is None else obj, self.final if final is None else final,
            self.name if name is None else name, target)

    def refuse(self, data):
        with self.assertRaises(Arm64FinalImageUnsupported):
            self.bind(data)

    def test_all_eleven_actual_retained_objects_bind_complete_unique_final_functions(self):
        self.assertTrue(self.fixture["historical_results_are_input_provenance_only"])
        self.assertEqual(self.fixture["producer_source"]["commit"], "7e9761f656f1ebb271f60927faa6514afbc70fcd")
        self.assertEqual(sha256(self.final).hexdigest(), "e2cf8d682faafc47c78f1e8b69435a431e6131e2e5f6fdfdedad7a87a97b6310")
        for name, core, obj in self.subjects:
            with self.subTest(name=name):
                bound = self.bind(obj=obj, name=name)
                original = bind_arm64_scalar_object(obj, name, TARGET)
                self.assertEqual(bound.text, original.text)
                self.assertEqual(bound.object_binding, original.binding)
                row = bound.binding
                self.assertEqual(self.final[row["function_file_offset"]:
                    row["function_file_offset"] + row["function_bytes"]], original.text)
                self.assertEqual(row["function_file_offset"] - row["load_file_offset"],
                                 row["function_virtual_address"] - row["load_virtual_address"])
                self.assertEqual(row["declared_segment_permissions"], "RX")
                self.assertTrue(row["final_function_bytes_bound"])
                for field in ("whole_final_executable_semantics_proved", "loaded_image_checked",
                              "execution_authority_granted", "runtime_mapping_permissions_checked",
                              "whole_abi_proved"):
                    self.assertIs(row[field], False)
                self.assertIs(original.binding["final_image_checked"], False)
                self.assertIs(original.binding["loaded_image_checked"], False)

    def test_bound_bytes_and_record_are_immutable_and_no_emitter_is_used(self):
        with patch("hepta.hia_android_arm64_scalar.emit_android_arm64_scalar_object",
                   side_effect=AssertionError("producer used")), patch(
                   "hepta.hia_machine_aarch64_elf.write_elf_object",
                   side_effect=AssertionError("writer used")):
            bound = self.bind()
        with self.assertRaises(FrozenInstanceError):
            bound.text = b""
        copy = bound.binding
        copy["function_bytes"] = 0
        self.assertNotEqual(bound.binding["function_bytes"], 0)
        with self.assertRaises(Arm64FinalImageUnsupported):
            self.bind(bytearray(self.final))
        with self.assertRaises(Arm64ObjectUnsupported):
            self.bind(obj=bytearray(self.obj))

    def test_header_format_unknown_target_and_complete_file_extent_refuse(self):
        cases = [b"", self.final[:63], self.final[:-1], self.final + b"\0",
                 changed(self.final, 16, "<H", 1), changed(self.final, 18, "<H", 62),
                 changed(self.final, 4, "<B", 1), changed(self.final, 5, "<B", 2),
                 changed(self.final, 48, "<I", 1), changed(self.final, 56, "<H", 0),
                 changed(self.final, 60, "<H", 0), bytes(MAX_FINAL_BYTES + 1)]
        for data in cases:
            with self.subTest(size=len(data)):
                self.refuse(data)
        for target in ("arm64-apple-macos13", "aarch64-linux-gnu", None, 1):
            with self.subTest(target=target), self.assertRaises(Arm64FinalImageUnsupported):
                self.bind(target=target)

    def test_exact_export_extent_visibility_and_symbol_uniqueness_refuse(self):
        position, row = self.symbol
        cases = [
            changed(self.final, position + 16, "<Q", row[5] - 4),
            changed(self.final, position + 8, "<Q", row[4] + 4),
            changed(self.final, position + 4, "<B", 2),
            changed(self.final, position + 5, "<B", 2),
            changed(self.final, position + 6, "<H", 0),
        ]
        # Harmless metadata-only duplicate of the existing symbol.
        other = self.symbols[4] + 24
        duplicate = bytearray(self.final)
        duplicate[other:other + 24] = duplicate[position:position + 24]
        cases.append(bytes(duplicate))
        for data in cases:
            self.refuse(data)
        with self.assertRaises((Arm64FinalImageUnsupported, Arm64ObjectUnsupported)):
            self.bind(name=self.name + "_absent")

    def test_complete_file_virtual_rx_mapping_and_aliases_refuse(self):
        bound = self.bind().binding
        ph = self.header[5] + bound["load_segment_index"] * 56
        rx = struct.unpack_from("<IIQQQQQQ", self.final, ph)
        rw = self.header[5] + 56
        cases = [changed(self.final, ph + 4, "<I", flags) for flags in (4, 6, 7)]
        cases += [
            changed(self.final, ph + 8, "<Q", rx[2] + 4),
            changed(self.final, ph + 16, "<Q", rx[3] + rx[7]),
            changed(self.final, ph + 32, "<Q", bound["function_file_offset"] - rx[2] + bound["function_bytes"] - 4),
            changed(self.final, ph + 48, "<Q", 4096),
            changed(self.final, 24, "<Q", 0),
            changed(self.final, self.header[5] + 2 * 56 + 4, "<I", 7),
        ]
        overlapping = bytearray(self.final)
        overlapping[rw:rw + 56] = overlapping[ph:ph + 56]
        cases.append(bytes(overlapping))
        for data in cases:
            self.refuse(data)

    def test_section_range_bss_dynamic_relocations_and_symbol_alias_refuse(self):
        position, symbol = self.symbol
        section_position = self.header[6] + symbol[3] * 64
        section = self.sections[symbol[3]]
        cases = [
            changed(self.final, section_position + 4, "<I", 8),
            changed(self.final, section_position + 8, "<Q", 7),
            changed(self.final, section_position + 24, "<Q", section[4] + 16),
            changed(self.final, section_position + 32, "<Q", symbol[4] - section[3] + symbol[5] - 4),
            changed(self.final, self.header[5] + 56, "<I", 2),
            changed(self.final, self.header[5] + 56, "<I", 3),
        ]
        # Reinterpret ordinary retained read-only data as nonempty RELA.
        cases.append(changed(self.final, self.header[6] + 2 * 64 + 4, "<I", 4))
        other_functions = []
        for offset in range(self.symbols[4], self.symbols[4] + self.symbols[5], 24):
            other = struct.unpack_from("<IBBHQQ", self.final, offset)
            if offset != position and other[1] & 15 == 2 and other[3] != 0 and other[5] != 0:
                other_functions.append(offset)
        self.assertTrue(other_functions)
        alias = bytearray(self.final)
        struct.pack_into("<QQ", alias, other_functions[0] + 8, symbol[4], symbol[5])
        cases.append(bytes(alias))
        for data in cases:
            self.refuse(data)

    def test_every_function_byte_binds_but_other_data_is_not_a_semantic_claim(self):
        bound = self.bind()
        start = bound.binding["function_file_offset"]
        for offset in (start, start + len(bound.text) - 1):
            altered = bytearray(self.final)
            altered[offset] ^= 1
            self.refuse(bytes(altered))
        # An unrelated opaque rodata byte can differ: it changes whole-file
        # identity, while the admitted function bytes stay exactly the same.
        data_section = self.sections[2]
        self.assertEqual(data_section[2], 0x32)
        altered = bytearray(self.final)
        altered[data_section[4]] ^= 1
        another = self.bind(bytes(altered))
        self.assertEqual(another.text, bound.text)
        self.assertNotEqual(another.binding["final_image_sha256"], bound.binding["final_image_sha256"])
        self.assertIs(another.binding["whole_final_executable_semantics_proved"], False)
        self.assertIs(another.binding["execution_authority_granted"], False)

    def test_truncated_tables_strings_and_undefined_externals_refuse(self):
        cases = [
            changed(self.final, 32, "<Q", len(self.final) - 16),
            changed(self.final, 40, "<Q", len(self.final) - 16),
            changed(self.final, self.header[6] + 4 * 64 + 56, "<Q", 16),
            changed(self.final, self.symbol[0], "<I", (1 << 32) - 1),
        ]
        # A distinct existing named definition cannot become an unresolved import.
        other = self.symbols[4] + (self.symbols[7] * 24)
        if other == self.symbol[0]:
            other += 24
        self.assertLess(other, self.symbols[4] + self.symbols[5])
        row = struct.unpack_from("<IBBHQQ", self.final, other)
        self.assertNotEqual(row[0], 0)
        altered = bytearray(self.final)
        struct.pack_into("<BBH", altered, other + 4, 0x12, 0, 0)
        cases.append(bytes(altered))
        for data in cases:
            self.refuse(data)


if __name__ == "__main__":
    unittest.main()
