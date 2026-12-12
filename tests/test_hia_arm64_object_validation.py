"""Pure object-byte/model controls; no producer or machine execution."""
import ast
import base64
import json
from dataclasses import FrozenInstanceError
import hashlib
import inspect
from pathlib import Path
import struct
import unittest

import hepta.hia_arm64_object_validation as module
from hepta.hia_arm64_object_validation import (
    Arm64ObjectRejected, ELF_PROFILE, MACHO_PROFILE,
    validate_elf_scalar_object, validate_macho_scalar_object,
)
from tests.test_hia_arm64_text_validation import core, raw

# Hand-assembled format records around the same six literal u64-identity words.
# These constants are test data, not output from either production object writer.
MACHO = bytes.fromhex(
    "cffaedfe0c000001000000000100000004000000180100000000000000000000"
    "1900000098000000000000000000000000000000000000000000000000000000"
    "1800000000000000400100000000000018000000000000000700000007000000"
    "01000000000000005f5f74657874000000000000000000005f5f544558540000"
    "0000000000000000000000000000000018000000000000004001000004000000"
    "5801000000000000000400800000000000000000000000003200000018000000"
    "0100000000000d00000000000000000002000000180000005801000001000000"
    "68010000090000000b0000005000000000000000000000000000000001000000"
    "0100000000000000000000000000000000000000000000000000000000000000"
    "0000000000000000000000000000000000000000000000000000000000000000"
    "fd7bbfa9fd030091ff4300d1bf030091fd7bc1a8c0035fd6010000000f010000"
    "0000000000000000005f7363616c617200"
)
ELF = bytes.fromhex(
    "7f454c460201010000000000000000000100b700010000000000000000000000"
    "0000000000000000000100000000000000000000400000000000400007000500"
    "fd7bbfa9fd030091ff4300d1bf030091fd7bc1a8c0035fd60000000000000000"
    "0000000000000000000000000000000000000000030001000000000000000000"
    "0000000000000000010000000000010000000000000000000000000000000000"
    "040000001200010000000000000000001800000000000000002478007363616c"
    "617200002e74657874002e72656c612e74657874002e73796d746162002e7374"
    "72746162002e7368737472746162002e6e6f74652e474e552d737461636b0000"
    "0000000000000000000000000000000000000000000000000000000000000000"
    "0000000000000000000000000000000000000000000000000000000000000000"
    "0100000001000000060000000000000000000000000000004000000000000000"
    "1800000000000000000000000000000010000000000000000000000000000000"
    "0700000004000000000000000000000000000000000000005800000000000000"
    "0000000000000000030000000100000008000000000000001800000000000000"
    "1200000002000000000000000000000000000000000000005800000000000000"
    "6000000000000000040000000300000008000000000000001800000000000000"
    "1a0000000300000000000000000000000000000000000000b800000000000000"
    "0b00000000000000000000000000000001000000000000000000000000000000"
    "220000000300000000000000000000000000000000000000c300000000000000"
    "3c00000000000000000000000000000001000000000000000000000000000000"
    "2c0000000100000000000000000000000000000000000000ff00000000000000"
    "0000000000000000000000000000000001000000000000000000000000000000"
)


def changed(data, offset, fmt, value):
    result = bytearray(data)
    struct.pack_into(fmt, result, offset, value)
    return bytes(result)


class Arm64ObjectValidationTests(unittest.TestCase):
    def reject(self, function, data, program=None, phrase=None):
        with self.assertRaises(Arm64ObjectRejected) as caught:
            function(raw(core() if program is None else program), data)
        if phrase is not None:
            self.assertIn(phrase, str(caught.exception))

    def fields_rejected(self, function, data, rows):
        for offset, fmt, value in rows:
            with self.subTest(offset=offset, value=value):
                self.reject(function, changed(data, offset, fmt, value))

    def test_both_handcrafted_containers_bind_actual_complete_text_and_export(self):
        for function, data, profile, text_at, symbol_at, symbol in (
                (validate_macho_scalar_object, MACHO, MACHO_PROFILE, 320, 344, "_scalar"),
                (validate_elf_scalar_object, ELF, ELF_PROFILE, 64, 160, "scalar")):
            with self.subTest(profile=profile):
                observation = function(raw(core()), data)
                self.assertEqual(observation.profile, profile)
                self.assertEqual(observation.object_sha256, hashlib.sha256(data).hexdigest())
                self.assertEqual(observation.object_bytes, len(data))
                self.assertEqual(observation.text_file_offset, text_at)
                self.assertEqual(observation.text_bytes, 24)
                self.assertEqual(observation.symbol_file_offset, symbol_at)
                self.assertEqual(observation.object_symbol, symbol)
                self.assertEqual(observation.text_model.export, "scalar")
                self.assertEqual(observation.text_model.written_slots, 0)
                self.assertEqual(observation.text_model.text_sha256,
                                 hashlib.sha256(data[text_at:text_at + 24]).hexdigest())
                self.assertTrue(observation.evidence()["object_binding"])

    def test_valid_container_does_not_establish_wrong_core_semantics(self):
        for function, data in ((validate_macho_scalar_object, MACHO),
                               (validate_elf_scalar_object, ELF)):
            self.reject(function, data, core(8), "not established")

    def test_real_symbol_name_must_match_core_and_is_not_a_static_fixture_name(self):
        program = core()
        program["functions"][0]["name"] = "custom"
        for function, data, offset in ((validate_macho_scalar_object, MACHO, 362),
                                       (validate_elf_scalar_object, ELF, 188)):
            self.reject(function, data, program, "actual sole object export")
            modified = data[:offset] + b"custom" + data[offset + 6:]
            result = function(raw(program), modified)
            self.assertEqual(result.text_model.export, "custom")
            self.assertNotEqual(result.object_sha256, hashlib.sha256(data).hexdigest())

    def test_object_formats_are_not_interchangeable(self):
        self.reject(validate_macho_scalar_object, ELF)
        self.reject(validate_elf_scalar_object, MACHO)

    def test_only_bounded_immutable_plain_object_bytes_are_accepted(self):
        class BytesSubclass(bytes):
            pass
        for function, data in ((validate_macho_scalar_object, MACHO),
                               (validate_elf_scalar_object, ELF)):
            for bad in (None, "", 1, True, bytearray(data), memoryview(data),
                        BytesSubclass(data), b"", b"\0" * 8193):
                with self.subTest(function=function.__name__, kind=type(bad).__name__):
                    self.reject(function, bad)

    def test_every_truncated_prefix_is_rejected(self):
        for function, data in ((validate_macho_scalar_object, MACHO),
                               (validate_elf_scalar_object, ELF)):
            for size in range(len(data)):
                with self.subTest(function=function.__name__, size=size):
                    self.reject(function, data[:size])


    def test_macho_header_is_closed_to_other_architectures_flags_and_kinds(self):
        self.fields_rejected(validate_macho_scalar_object, MACHO, (
            (0, "<I", 0xCAFEBABE), (4, "<I", 0x01000007), (8, "<I", 2),
            (12, "<I", 6), (16, "<I", 5), (20, "<I", 288),
            (24, "<I", 0x2000), (28, "<I", 1)))

    def test_macho_load_commands_have_exact_inventory_order_and_sizes(self):
        rows = []
        for offset, kind, size in ((32, 0x19, 152), (184, 0x32, 24),
                                   (208, 2, 24), (232, 0x0B, 80)):
            rows.extend(((offset, "<I", kind + 1), (offset + 4, "<I", size - 8),
                         (offset + 4, "<I", size + 8)))
        self.fields_rejected(validate_macho_scalar_object, MACHO, rows)
        data = MACHO[:184] + MACHO[208:232] + MACHO[184:208] + MACHO[232:]
        self.reject(validate_macho_scalar_object, data)

    def test_macho_segment_keeps_original_object_permissions_without_rx_claim(self):
        self.fields_rejected(validate_macho_scalar_object, MACHO, (
            (40, "<B", 1), (56, "<Q", 4), (64, "<Q", 28),
            (72, "<Q", 312), (80, "<Q", 20), (88, "<I", 5),
            (92, "<I", 5), (96, "<I", 2), (100, "<I", 1)))
        evidence = validate_macho_scalar_object(raw(core()), MACHO).evidence()
        self.assertEqual(evidence["encoded_platform"]["segment_maxprot"], 7)
        self.assertEqual(evidence["encoded_platform"]["segment_initprot"], 7)
        self.assertFalse(evidence["loaded_rx_observed"])

    def test_macho_section_has_no_relocations_reservations_or_other_attributes(self):
        self.fields_rejected(validate_macho_scalar_object, MACHO, (
            (104, "<B", ord("x")), (120, "<B", ord("x")), (136, "<Q", 4),
            (144, "<Q", 0), (144, "<Q", 25), (152, "<I", 316),
            (156, "<I", 3), (160, "<I", 352), (164, "<I", 1),
            (168, "<I", 0x80000401), (172, "<I", 1),
            (176, "<I", 1), (180, "<I", 1)))

    def test_macho_build_declaration_is_exact_but_not_runtime_qualification(self):
        self.fields_rejected(validate_macho_scalar_object, MACHO, (
            (192, "<I", 2), (196, "<I", 14 << 16),
            (200, "<I", 13 << 16), (204, "<I", 1)))
        evidence = validate_macho_scalar_object(raw(core()), MACHO).evidence()
        self.assertEqual(evidence["encoded_platform"]["platform"], "macos")
        self.assertFalse(evidence["platform_runtime_qualified"])

    def test_macho_symbol_and_string_ranges_are_complete_nonoverlapping(self):
        self.fields_rejected(validate_macho_scalar_object, MACHO, (
            (216, "<I", 336), (216, "<I", 352), (220, "<I", 0),
            (220, "<I", 2), (224, "<I", 344), (228, "<I", 8),
            (228, "<I", 10)))

    def test_macho_symbol_is_one_strong_definition_at_whole_text_entry(self):
        self.fields_rejected(validate_macho_scalar_object, MACHO, (
            (344, "<I", 0), (344, "<I", 2), (348, "<B", 1),
            (348, "<B", 0x1F), (348, "<B", 0x0B), (349, "<B", 0),
            (349, "<B", 2), (350, "<H", 0x80), (352, "<Q", 4)))
        result = validate_macho_scalar_object(raw(core()), MACHO)
        self.assertIsNone(result.declared_symbol_size)
        self.assertEqual(result.text_bytes, 24)

    def test_macho_dysymtab_disallows_extra_or_indirect_linker_inputs(self):
        original = struct.unpack_from("<20I", MACHO, 232)
        for field in range(2, 20):
            with self.subTest(field=field):
                self.reject(validate_macho_scalar_object,
                            changed(MACHO, 232 + field * 4, "<I", original[field] + 1))

    def test_macho_strings_are_fully_consumed_and_only_ordinary_symbols(self):
        self.fields_rejected(validate_macho_scalar_object, MACHO, (
            (360, "<B", 1), (362, "<B", 0xFF), (362, "<B", ord("1")),
            (368, "<B", ord("x"))))
        self.reject(validate_macho_scalar_object,
                    changed(MACHO + b"extra\0", 228, "<I", 15))
        shortened = changed(MACHO[:360] + b"\0_\0", 228, "<I", 3)
        self.reject(validate_macho_scalar_object, shortened)

    def test_macho_padding_and_trailing_payload_are_checked(self):
        self.reject(validate_macho_scalar_object, changed(MACHO, 312, "<B", 1))
        self.reject(validate_macho_scalar_object, MACHO + b"\0")
        self.reject(validate_macho_scalar_object, MACHO + ELF)


    def test_elf_header_rejects_other_architectures_abis_and_executable_views(self):
        self.fields_rejected(validate_elf_scalar_object, ELF, (
            (0, "<B", 0), (4, "<B", 1), (5, "<B", 2), (6, "<B", 2),
            (7, "<B", 3), (8, "<B", 1), (9, "<B", 1),
            (16, "<H", 3), (18, "<H", 62), (20, "<I", 2),
            (24, "<Q", 64), (32, "<Q", 64), (48, "<I", 1),
            (52, "<H", 63), (54, "<H", 56), (56, "<H", 1)))

    def test_elf_table_counts_positions_and_extended_indexes_are_closed(self):
        self.fields_rejected(validate_elf_scalar_object, ELF, (
            (40, "<Q", 248), (40, "<Q", 257), (58, "<H", 56),
            (60, "<H", 0), (60, "<H", 8), (62, "<H", 0xFFFF),
            (62, "<H", 4)))

    def test_elf_null_section_and_each_record_declaration_are_exact(self):
        for byte_offset in range(64):
            self.reject(validate_elf_scalar_object,
                        changed(ELF, 256 + byte_offset, "<B", 1))
        for index in range(1, 7):
            start = 256 + index * 64
            for field, fmt in ((4, "<I"), (8, "<Q"), (16, "<Q"),
                               (40, "<I"), (44, "<I"), (48, "<Q"), (56, "<Q")):
                original = struct.unpack_from(fmt, ELF, start + field)[0]
                with self.subTest(index=index, field=field):
                    self.reject(validate_elf_scalar_object,
                                changed(ELF, start + field, fmt, original + 1))

    def test_elf_sections_cannot_overlap_alias_or_hide_payload(self):
        for index in range(1, 7):
            start = 256 + index * 64
            original = struct.unpack_from("<Q", ELF, start + 24)[0]
            for offset in (0, original + 1, 256):
                with self.subTest(index=index, offset=offset):
                    self.reject(validate_elf_scalar_object,
                                changed(ELF, start + 24, "<Q", offset))
        self.fields_rejected(validate_elf_scalar_object, ELF, (
            (320 + 32, "<Q", 0), (320 + 32, "<Q", 25),
            (448 + 32, "<Q", 72), (448 + 32, "<Q", 120)))

    def test_elf_relocation_and_stack_metadata_cannot_add_link_or_execution_inputs(self):
        self.fields_rejected(validate_elf_scalar_object, ELF, (
            (384 + 32, "<Q", 24), (640 + 32, "<Q", 1),
            (640 + 8, "<Q", 4), (384 + 4, "<I", 9)))
        evidence = validate_elf_scalar_object(raw(core()), ELF).evidence()
        self.assertEqual(evidence["encoded_platform"]["osabi"], 0)
        self.assertTrue(evidence["encoded_platform"]["empty_nonexec_stack_note"])
        self.assertFalse(evidence["platform_runtime_qualified"])
        self.assertFalse(evidence["abi_execution_qualified"])
        self.assertNotIn("android", str(evidence["encoded_platform"]).lower())

    def test_elf_null_section_symbol_and_mapping_symbol_are_exact_locals(self):
        for position in range(88, 112):
            self.reject(validate_elf_scalar_object, changed(ELF, position, "<B", 1))
        self.fields_rejected(validate_elf_scalar_object, ELF, (
            (112, "<I", 1), (116, "<B", 0x13), (117, "<B", 2),
            (118, "<H", 0), (120, "<Q", 4), (128, "<Q", 24),
            (136, "<I", 2), (140, "<B", 0x10), (141, "<B", 0x80),
            (142, "<H", 0), (144, "<Q", 4), (152, "<Q", 24)))

    def test_elf_export_rejects_weak_alias_ifunc_variant_pcs_and_partial_ranges(self):
        self.fields_rejected(validate_elf_scalar_object, ELF, (
            (160, "<I", 0), (160, "<I", 5), (164, "<B", 0x22),
            (164, "<B", 0x1A), (164, "<B", 0x10), (164, "<B", 2),
            (165, "<B", 2), (165, "<B", 0x80), (166, "<H", 0),
            (166, "<H", 0xFFF1), (168, "<Q", 4), (176, "<Q", 0),
            (176, "<Q", 20), (176, "<Q", 28)))
        self.assertEqual(validate_elf_scalar_object(raw(core()), ELF).declared_symbol_size, 24)

    def test_elf_symbol_strings_and_mapping_name_are_complete_and_unambiguous(self):
        self.fields_rejected(validate_elf_scalar_object, ELF, (
            (184, "<B", 1), (185, "<B", ord("_")), (186, "<B", ord("d")),
            (187, "<B", ord("a")), (188, "<B", ord("1")),
            (188, "<B", 0xFF), (194, "<B", ord("x"))))
        self.reject(validate_elf_scalar_object, changed(ELF, 544, "<Q", 12))

    def test_elf_section_name_strings_have_no_suffix_alias_or_extra_inventory(self):
        for index in range(1, 7):
            position = 256 + index * 64
            original = struct.unpack_from("<I", ELF, position)[0]
            self.reject(validate_elf_scalar_object, changed(ELF, position, "<I", original + 1))
        self.fields_rejected(validate_elf_scalar_object, ELF, (
            (195, "<B", 1), (196, "<B", ord("_")), (254, "<B", ord("x")),
            (576 + 32, "<Q", 61)))

    def test_elf_padding_and_eof_are_fully_checked(self):
        self.reject(validate_elf_scalar_object, changed(ELF, 255, "<B", 1))
        self.reject(validate_elf_scalar_object, ELF + b"\0")
        self.reject(validate_elf_scalar_object, ELF + MACHO)

    def test_huge_declared_ranges_are_bounded_before_slicing(self):
        self.fields_rejected(validate_macho_scalar_object, MACHO, (
            (64, "<Q", 2**64 - 1), (144, "<Q", 2**64 - 1),
            (152, "<I", 2**32 - 1), (216, "<I", 2**32 - 1),
            (228, "<I", 2**32 - 1)))
        self.fields_rejected(validate_elf_scalar_object, ELF, (
            (40, "<Q", 2**64 - 1), (320 + 24, "<Q", 2**64 - 1),
            (320 + 32, "<Q", 2**64 - 1)))

    def test_whole_text_is_decoded_instead_of_only_hashed(self):
        for function, data, last_word in ((validate_macho_scalar_object, MACHO, 340),
                                          (validate_elf_scalar_object, ELF, 84)):
            self.reject(function, changed(data, last_word, "<I", 0xD503201F),
                        phrase="text model did not establish object")

    def test_evidence_is_immutable_observation_with_no_execution_authority(self):
        false_keys = (
            "platform_runtime_qualified", "abi_execution_qualified",
            "final_image_binding", "loaded_bytes_binding", "loaded_rx_observed",
            "producer_reemission_used", "solver_used", "native_execution_observed",
            "formal_model_proof_checked", "execution_authority", "global_safety_claim")
        for function, data in ((validate_macho_scalar_object, MACHO),
                               (validate_elf_scalar_object, ELF)):
            observation = function(raw(core()), data)
            first = observation.evidence()
            self.assertEqual(first["status"], "matched_object_text_under_explicit_model")
            for name in false_keys:
                self.assertIs(first[name], False)
            self.assertIs(first["whole_text_model"]["object_binding"], False)
            first["whole_text_model"]["execution_authority"] = True
            first["encoded_platform"]["injected"] = True
            self.assertFalse(observation.evidence()["whole_text_model"]["execution_authority"])
            self.assertNotIn("injected", observation.evidence()["encoded_platform"])
            with self.assertRaises(FrozenInstanceError):
                observation.object_sha256 = "0" * 64

    def test_two_entrypoints_have_only_core_and_object_bytes_and_independent_imports(self):
        for function in (validate_macho_scalar_object, validate_elf_scalar_object):
            self.assertEqual(tuple(inspect.signature(function).parameters),
                             ("core_bytes", "object_bytes"))
        tree = ast.parse(Path(module.__file__).read_text())
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                imports.append(node.module)
        self.assertEqual(set(imports), {
            "__future__", "dataclasses", "hashlib", "re", "struct",
            "hia_arm64_text_decode", "hia_arm64_text_validation"})

    def test_archived_e81_objects_bind_both_actual_containers(self):
        fixture = Path(__file__).resolve().parent / "fixtures" / "hia_arm64_object_validation" / "e81_objects.json"
        contents = fixture.read_bytes()
        self.assertLessEqual(len(contents), 96 * 1024)
        corpus = json.loads(contents)
        self.assertEqual(corpus["schema"], "hepta.hia.arm64.archived-object-corpus.v1")
        self.assertEqual(corpus["original_public_commit"],
                         "e81c1a784dd4d42b44790c0273a07006d0181bcf")
        self.assertEqual(corpus["original_tree"],
                         "5f25e2a1656f522a0c01fe7529444a2bed735052")
        self.assertEqual(corpus["original_archive_sha256"], {
            "macos": "3763614b732c8a78b21de1168e30daec968a5490014f6094abd6728a3039a8d7",
            "android": "cc55e0f609ef83a84e863a6156b9d82791e643649cc9b38d470b5b3f6de183b3"})
        names = {
            "hia_audit_transform", "hia_portable_constant_u64", "hia_portable_six_u64",
            "hia_portable_u8_added", "hia_portable_u8_multiplied", "hia_portable_u8_subtracted",
            "hia_portable_u32_added", "hia_portable_u32_multiplied", "hia_portable_u32_subtracted",
            "hia_portable_u64_added", "hia_portable_u64_multiplied", "hia_portable_u64_subtracted"}
        samples = corpus["samples"]
        self.assertEqual(len(samples), 24)
        self.assertEqual({(row["platform"], row["name"]) for row in samples},
                         {(platform, name) for platform in ("macos", "android") for name in names})
        functions = {"macos": validate_macho_scalar_object, "android": validate_elf_scalar_object}
        core_maps = {"macos": {}, "android": {}}
        observations = []
        for row in samples:
            with self.subTest(platform=row["platform"], program=row["name"]):
                core_bytes = base64.b64decode(row["core"]["base64"], validate=True)
                object_bytes = base64.b64decode(row["object"]["base64"], validate=True)
                for kind, data in (("core", core_bytes), ("object", object_bytes)):
                    self.assertEqual(len(data), row[kind]["bytes"])
                    self.assertEqual(hashlib.sha256(data).hexdigest(), row[kind]["sha256"])
                    self.assertEqual(base64.b64encode(data).decode(), row[kind]["base64"])
                result = functions[row["platform"]](core_bytes, object_bytes)
                evidence = result.evidence()
                self.assertEqual(result.text_model.export, row["name"])
                self.assertEqual(result.object_sha256, row["object"]["sha256"])
                self.assertEqual(result.text_model.core_sha256, row["core"]["sha256"])
                self.assertTrue(evidence["object_binding"])
                for field in ("platform_runtime_qualified", "abi_execution_qualified",
                              "final_image_binding", "loaded_bytes_binding", "loaded_rx_observed",
                              "producer_reemission_used", "solver_used", "native_execution_observed",
                              "formal_model_proof_checked", "execution_authority", "global_safety_claim"):
                    self.assertIs(evidence[field], False)
                core_maps[row["platform"]][row["name"]] = row["core"]["sha256"]
                observations.append({
                    "platform_of_original_archive": row["platform"], "program": row["name"],
                    "profile": result.profile, "core_sha256": result.text_model.core_sha256,
                    "object_sha256": result.object_sha256,
                    "text_sha256": result.text_model.text_sha256,
                    "text_file_offset": result.text_file_offset, "text_bytes": result.text_bytes,
                    "object_symbol": result.object_symbol, "symbol_file_offset": result.symbol_file_offset,
                    "declared_symbol_size": result.declared_symbol_size,
                    "result_expression_sha256": result.text_model.result_expression_sha256,
                    "symbolic_nodes": result.text_model.symbolic_nodes,
                    "object_binding": evidence["object_binding"],
                    "status": evidence["status"], "execution_authority": False,
                    "native_execution_observed": False, "formal_model_proof_checked": False})
        print(json.dumps({"schema": "hepta.hia.arm64.archived-object-model-observations.v1",
                          "expected_pairs": 24, "matched_pairs": len(observations),
                          "observations": observations}, sort_keys=True))
        self.assertEqual(len(observations), 24)
        self.assertEqual(core_maps["macos"], core_maps["android"])



if __name__ == "__main__":
    unittest.main()
