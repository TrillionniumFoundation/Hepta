"""Boundary controls for the current native controller product builder.

These unit fixtures exercise envelopes and complete byte binding. They never
claim a native compiler, a real controller, or an installed Worker was run.
Actual B3/packer acceptance and refusal calls belong to the bounded producer.
"""
import contextlib
import copy
import io
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest import mock

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def suite(m):
    def source_pin(raw=b"explicit source fixture"):
        return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

    def plan():
        result = {"schema": m.PLAN_SCHEMA, "profile": m.PROFILE,
            "core": "1" * 40, "core_tree": "2" * 40, "core_root": "/source",
            "products": {}, "source_pins": {}, "compiler_image_limit": m.MAX_IMAGE,
            **{flag: False for flag in m.QUALIFICATION_FLAGS}}
        for role in m.PRODUCTS:
            roles = m.EXPECTED_ROLES[role]
            prefix = bytearray(1024)
            prefix[:7] = b"\x7fELF\x02\x01\x01"
            struct.pack_into("<HHI", prefix, 16, 2, 62, 1)
            struct.pack_into("<Q", prefix, 24, 0x4000b0)
            holes = {}
            for number, name in enumerate(roles):
                at = 200 + number * 8
                if role == "service" and name in ("bridge", "audit"):
                    prefix[at - 3:at] = b"\x48\x8d\x35"
                else:
                    prefix[at - 1] = 0xe8
                holes[name] = at
            if role == "service":
                holes.update(bridge_size=500, bridge_pin=512,
                             audit_size=548, audit_pin=560)
            paths = {name: m.BOOT + role + "_" + name + ".hepta"
                     for name in roles if role != "service" or name not in ("bridge", "audit")}
            for name in (*paths.values(), m.PACKERS[role], m.ADAPTERS[role]):
                result["source_pins"][name] = source_pin()
            result["products"][role] = {
                "name": m.PRODUCT_NAMES[role], "roles": list(roles),
                "part_sources": paths, "packer": m.PACKERS[role],
                "adapter": m.ADAPTERS[role], "prefix_hex": prefix.hex(),
                "prefix": source_pin(bytes(prefix)), "holes": holes,
                "magic": m.MAGICS[role].decode(), "output_capacity": m.CAPACITIES[role],
                "embedded_products": ["bridge", "audit"] if role == "service" else [],
            }
        return result

    def objects(p, role):
        return {name: bytes((index + 1,)) * (index + 3)
                for index, name in enumerate(p["products"][role]["part_sources"])}

    def receipt(source=b"source", image=b"object"):
        return {
            "status": "returned", "image_sha256": "3" * 64,
            "input_sha256": hashlib.sha256(source).hexdigest(), "input_bytes": len(source),
            "produced_bytes": len(image), "produced_sha256": hashlib.sha256(image).hexdigest(),
            "source_unchanged": True, "forbidden_compiler_modules_loaded": [],
            "wall_elapsed_ns": 1, "limits": {
                "address_bytes": 268435456, "core_dumpable": False,
                "cpu_seconds": 10, "output_capacity": 1 << 20,
                "stack_bytes": 8388608, "workspace_bytes": 1 << 20,
            },
        }

    def embedded_fixture(p, directory, forged=False):
        root = Path(directory).resolve()
        objects_by_source = {}
        for role in ("bridge", "audit"):
            for index, (name, relative) in enumerate(p["products"][role]["part_sources"].items()):
                source = ("source fixture: " + relative).encode()
                path = root / relative; path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(source)
                p["source_pins"][relative] = source_pin(source)
                objects_by_source[source] = bytes((index + 1,)) * (index + 3)
        references = {}
        for role in ("bridge", "audit"):
            images = {name: objects_by_source[(root / relative).read_bytes()]
                      for name, relative in p["products"][role]["part_sources"].items()}
            _, parts = m.frame(p, role, images, {})
            body = m.expected_product(p, role, parts)
            if forged and role == "bridge":
                body = b"\x7fELF\x02\x01\x01not-the-current-controller"
            outputs = m.Outputs()
            product = root / (role + ".elf")
            row = m.write_new(product, body, 0o500, outputs=outputs)
            after = outputs.close()
            record = {"schema": m.SCHEMA, "status": "PASS_CURRENT_NATIVE_CONTROLLER_PRODUCT",
                "complete": True, "role": role, "profile": m.PROFILE,
                "core": p["core"], "core_tree": p["core_tree"],
                "compiler_sha256": "3" * 64, "cold_report_sha256": "4" * 64,
                "closure_errors": [], "outputs_closed": True,
                "outputs_before": dict(outputs.before), "outputs_after": after,
                "product": {key: row[key] for key in ("path", "bytes", "sha256")},
                "plan": copy.deepcopy(p), **{flag: False for flag in m.QUALIFICATION_FLAGS}}
            references[role] = m.json_new(root / (role + ".json"), record)
        class ExplicitSyntheticCompiler:
            def __init__(self):
                self.calls = []
            def compile(self, label, source):
                self.calls.append((label, source))
                image = objects_by_source[source]
                path = root / (label + ".object")
                path.write_bytes(image)
                return path, image, receipt(source, image)
        return root, references, ExplicitSyntheticCompiler()

    class ControllerBoundaryTests(unittest.TestCase):
        def setUp(self):
            self.p = plan()

        def test_01_complete_current_role_order(self):
            for role in m.PRODUCTS:
                self.assertEqual(m.checked_spec(self.p, role)["roles"], list(m.EXPECTED_ROLES[role]))

        def test_02_missing_and_extra_roles_refused(self):
            for role in m.PRODUCTS:
                for kind in ("missing", "extra"):
                    changed = copy.deepcopy(self.p)
                    roles = changed["products"][role]["roles"]
                    roles.pop() if kind == "missing" else roles.append("unregistered")
                    with self.assertRaises(ValueError):
                        m.checked_spec(changed, role)

        def test_03_role_order_is_not_set_equivalence(self):
            changed = copy.deepcopy(self.p)
            changed["products"]["bridge"]["roles"].reverse()
            with self.assertRaises(ValueError):
                m.checked_spec(changed, "bridge")

        def test_04_json_roundtrip_preserves_explicit_role_order(self):
            ordered = m.decode(json.dumps(self.p, sort_keys=True))
            self.assertEqual(m.checked_spec(ordered, "service")["roles"],
                             list(m.EXPECTED_ROLES["service"]))

        def test_05_unknown_profile_and_qualification_refused(self):
            for key, value in (("profile", "legacy"),
                               ("worker_installation_qualified", True),
                               ("default_sealed_memfd_qualified", True)):
                changed = copy.deepcopy(self.p); changed[key] = value
                with self.assertRaises(ValueError):
                    m.checked_spec(changed, "bridge")

        def test_06_capacity_and_protocol_are_fixed(self):
            for key, value in (("output_capacity", 128 << 20), ("magic", "HIAMSP00"),
                               ("name", "hia-mcp-service-jobs-v1")):
                changed = copy.deepcopy(self.p)
                changed["products"]["service"][key] = value
                with self.assertRaises(ValueError):
                    m.checked_spec(changed, "service")

        def test_07_missing_source_pin_refused(self):
            changed = copy.deepcopy(self.p)
            del changed["source_pins"][m.PACKERS["bridge"]]
            with self.assertRaises(ValueError):
                m.checked_spec(changed, "bridge")

        def test_08_extra_spec_field_refused(self):
            self.p["products"]["bridge"]["fallback"] = True
            with self.assertRaises(ValueError):
                m.checked_spec(self.p, "bridge")

        def test_09_prefix_pin_and_canonical_encoding(self):
            for key, value in (("prefix_hex", self.p["products"]["bridge"]["prefix_hex"].upper()),
                               ("prefix", {"bytes": 1024, "sha256": "0" * 64})):
                changed = copy.deepcopy(self.p)
                changed["products"]["bridge"][key] = value
                with self.assertRaises(ValueError):
                    m.checked_spec(changed, "bridge")

        def test_10_call_opcode_is_not_arbitrary_patch_site(self):
            spec = self.p["products"]["bridge"]
            prefix = bytearray.fromhex(spec["prefix_hex"])
            prefix[spec["holes"]["bootstrap"] - 1] = 0xe9
            with self.assertRaises(ValueError):
                m.validate_template(bytes(prefix), spec["holes"], m.EXPECTED_ROLES["bridge"], False)

        def test_11_nonzero_call_displacement_refused(self):
            spec = self.p["products"]["bridge"]
            prefix = bytearray.fromhex(spec["prefix_hex"])
            prefix[spec["holes"]["bootstrap"]] = 1
            with self.assertRaises(ValueError):
                m.validate_template(bytes(prefix), spec["holes"], m.EXPECTED_ROLES["bridge"], False)

        def test_12_call_and_embedded_holes_must_not_overlap(self):
            spec = self.p["products"]["service"]
            holes = dict(spec["holes"])
            holes["bridge_pin"] = holes["audit_pin"]
            with self.assertRaises(ValueError):
                m.validate_template(bytes.fromhex(spec["prefix_hex"]), holes,
                                    m.EXPECTED_ROLES["service"], True)

        def test_13_elf_header_not_permissive(self):
            spec = self.p["products"]["audit"]
            for offset in (0, 16, 18, 24, 96):
                prefix = bytearray.fromhex(spec["prefix_hex"])
                prefix[offset] ^= 1
                with self.assertRaises(ValueError):
                    m.validate_template(bytes(prefix), spec["holes"], m.EXPECTED_ROLES["audit"], False)

        def test_14_base_frame_has_every_size_and_source_order(self):
            items = objects(self.p, "bridge")
            wire, parts = m.frame(self.p, "bridge", items, {})
            self.assertEqual(wire[:8], b"HIAJBP01")
            self.assertEqual(struct.unpack_from("<18Q", wire, 8), tuple(map(len, parts)))
            self.assertEqual(wire[8 + 18 * 8:], b"".join(parts))

        def test_15_service_embeds_both_actual_byte_digests(self):
            embedded = {"bridge": b"bridge ELF fixture", "audit": b"audit ELF fixture"}
            wire, parts = m.frame(self.p, "service", objects(self.p, "service"), embedded)
            begin = 8 + 24 * 8
            self.assertEqual(wire[begin:begin + 64],
                hashlib.sha256(embedded["bridge"]).digest() + hashlib.sha256(embedded["audit"]).digest())
            self.assertEqual(parts[-2:], [embedded["bridge"], embedded["audit"]])

        def test_16_missing_extra_or_empty_objects_refused(self):
            for kind in ("missing", "extra", "empty"):
                items = objects(self.p, "bridge")
                if kind == "missing": items.pop("json")
                elif kind == "extra": items["unregistered"] = b"x"
                else: items["json"] = b""
                with self.assertRaises(ValueError):
                    m.frame(self.p, "bridge", items, {})

        def test_17_no_implicit_embedded_substitution(self):
            for embedded in ({}, {"bridge": b"b"}, {"bridge": b"b", "audit": b"a", "other": b"x"}):
                with self.assertRaises(ValueError):
                    m.frame(self.p, "service", objects(self.p, "service"), embedded)
            with self.assertRaises(ValueError):
                m.frame(self.p, "bridge", objects(self.p, "bridge"), {"audit": b"a"})

        def test_18_individual_compiler_bound_kept(self):
            items = objects(self.p, "bridge")
            items["json"] = b"x" * ((1 << 20) + 1)
            with self.assertRaises(ValueError):
                m.frame(self.p, "bridge", items, {})

        def test_19_complete_elf_and_all_call_targets(self):
            _, parts = m.frame(self.p, "bridge", objects(self.p, "bridge"), {})
            body = m.expected_product(self.p, "bridge", parts)
            locations = m.inspect_product(self.p, "bridge", parts, body)
            self.assertEqual(set(locations), set(m.EXPECTED_ROLES["bridge"]))
            self.assertEqual(struct.unpack_from("<2Q", body, 96), (len(body), len(body)))

        def test_20_first_middle_last_or_trailing_byte_refused(self):
            _, parts = m.frame(self.p, "audit", objects(self.p, "audit"), {})
            body = m.expected_product(self.p, "audit", parts)
            for offset in (0, 96, 200, len(body) - 1):
                changed = bytearray(body); changed[offset] ^= 1
                with self.assertRaises(ValueError):
                    m.inspect_product(self.p, "audit", parts, bytes(changed))
            with self.assertRaises(ValueError):
                m.inspect_product(self.p, "audit", parts, body + b"\0")

        def test_21_service_uses_exact_embedded_extents(self):
            embedded = {"bridge": b"bridge ELF fixture", "audit": b"audit ELF fixture"}
            _, parts = m.frame(self.p, "service", objects(self.p, "service"), embedded)
            body = m.expected_product(self.p, "service", parts)
            holes = self.p["products"]["service"]["holes"]
            for name in ("bridge", "audit"):
                self.assertEqual(struct.unpack_from("<I", body, holes[name + "_size"])[0], len(embedded[name]))
                self.assertEqual(body[holes[name + "_pin"]:holes[name + "_pin"] + 32],
                                 hashlib.sha256(embedded[name]).digest())

        def test_22_negative_frames_cover_every_original_role(self):
            for role in m.PRODUCTS:
                embedded = {"bridge": b"b", "audit": b"a"} if role == "service" else {}
                wire, _ = m.frame(self.p, role, objects(self.p, role), embedded)
                cases = m.malformed_frames(role, wire)
                self.assertEqual(len(cases), len(m.EXPECTED_ROLES[role]) + 4)
                self.assertEqual({name for name, _ in cases[4:]},
                                 {"empty-" + x for x in m.EXPECTED_ROLES[role]})
                self.assertEqual(len(set(name for name, _ in cases)), len(cases))

        def test_23_duplicate_fields_and_nonfinite_refused(self):
            for raw in ('{"schema":"a","schema":"b"}', '{"source":{"x":1,"x":2}}',
                        '{"limit":NaN}', '{"limit":Infinity}', '{"limit":-Infinity}'):
                with self.assertRaises(ValueError):
                    m.decode(raw)

        def test_24_pins_reject_booleans_extra_fields_and_relative_paths(self):
            good = {"path": "/input", "bytes": 1, "sha256": "a" * 64}
            for changed in ({**good, "bytes": True}, {**good, "path": "input"},
                            {**good, "sha256": "x" * 64}, {**good, "extra": False}):
                with self.assertRaises(ValueError):
                    m.checked_pin(changed)

        def test_25_actual_compile_receipt_fields_required(self):
            m.validate_compile_receipt(receipt(), b"source", "3" * 64, b"object")
            for key, value in (
                    ("status", "timed_out"), ("source_unchanged", False),
                    ("image_sha256", "4" * 64), ("input_sha256", "4" * 64),
                    ("produced_sha256", "4" * 64), ("produced_bytes", 5),
                    ("forbidden_compiler_modules_loaded", ["compiler"]),
                    ("wall_elapsed_ns", 20_000_000_000), ("wall_elapsed_ns", True)):
                changed = receipt(); changed[key] = value
                with self.assertRaises(ValueError):
                    m.validate_compile_receipt(changed, b"source", "3" * 64, b"object")

        def test_26_original_compile_limits_not_widened(self):
            for key in receipt()["limits"]:
                changed = receipt()
                changed["limits"][key] = True if key == "core_dumpable" else changed["limits"][key] + 1
                with self.assertRaises(ValueError):
                    m.validate_compile_receipt(changed, b"source", "3" * 64, b"object")

        def test_27_capture_keeps_original_bound_and_rejects_change(self):
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory).resolve() / "input"
                path.write_bytes(b"original")
                capture = m.Capture()
                self.assertEqual(capture.read(path), b"original")
                with self.assertRaises(ValueError):
                    capture.read(path, limit=16 << 20)
                path.write_bytes(b"replaced")
                with self.assertRaises(ValueError):
                    capture.close()

        def test_28_outputs_close_even_after_replacement(self):
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory).resolve() / "product"
                outputs = m.Outputs()
                m.write_new(path, b"same", 0o500, outputs=outputs)
                alternate = path.with_name("alternate")
                alternate.write_bytes(b"same"); alternate.chmod(0o500)
                os.replace(alternate, path)
                with self.assertRaises(ValueError):
                    outputs.close()
                self.assertEqual(outputs.held, {})

        def test_29_outputs_reject_later_inplace_corruption(self):
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory).resolve() / "product"
                outputs = m.Outputs()
                m.write_new(path, b"before", 0o500, outputs=outputs)
                path.chmod(0o700); path.write_bytes(b"after!"); path.chmod(0o500)
                with self.assertRaises(ValueError):
                    outputs.close()
                self.assertEqual(outputs.held, {})

        def test_30_closed_output_positive(self):
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory).resolve() / "product"
                outputs = m.Outputs()
                row = m.write_new(path, b"whole bytes", 0o500, outputs=outputs)
                self.assertEqual(outputs.close(), {str(path): row})

        def test_31_dependency_reopens_exact_producer_closed_output(self):
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory).resolve() / "bridge"
                outputs = m.Outputs()
                row = m.write_new(path, b"\x7fELF\x02\x01\x01explicit-fixture", 0o500, outputs=outputs)
                after = outputs.close()
                record = {"product": {key: row[key] for key in ("path", "bytes", "sha256")},
                          "outputs_before": dict(outputs.before), "outputs_after": after}
                capture = m.Capture()
                self.assertEqual(m.retained_embedded_product(capture, record),
                                 b"\x7fELF\x02\x01\x01explicit-fixture")
                capture.close()

        def test_32_dependency_missing_extra_or_changed_output_map_refused(self):
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory).resolve() / "bridge"
                outputs = m.Outputs()
                row = m.write_new(path, b"\x7fELF\x02\x01\x01explicit-fixture", 0o500, outputs=outputs)
                after = outputs.close()
                base = {"product": {key: row[key] for key in ("path", "bytes", "sha256")},
                        "outputs_before": dict(outputs.before), "outputs_after": after}
                for kind in ("missing", "extra", "not-closed", "mode", "pin", "physical-extra"):
                    record = copy.deepcopy(base)
                    if kind == "missing":
                        record["outputs_before"] = record["outputs_after"] = {}
                    elif kind == "extra":
                        record["outputs_before"]["/extra"] = copy.deepcopy(row)
                        record["outputs_after"]["/extra"] = copy.deepcopy(row)
                    elif kind == "not-closed":
                        record["outputs_after"][str(path)]["sha256"] = "0" * 64
                    else:
                        for key in ("outputs_before", "outputs_after"):
                            item = record[key][str(path)]
                            if kind == "mode": item["mode"] = 0o700
                            elif kind == "pin": item["sha256"] = "0" * 64
                            else: item["physical"]["invented"] = 1
                    with self.assertRaises(ValueError):
                        m.retained_embedded_product(m.Capture(), record)

        def test_33_dependency_same_bytes_path_replacement_refused(self):
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory).resolve() / "bridge"
                raw = b"\x7fELF\x02\x01\x01explicit-fixture"
                outputs = m.Outputs()
                row = m.write_new(path, raw, 0o500, outputs=outputs)
                after = outputs.close()
                record = {"product": {key: row[key] for key in ("path", "bytes", "sha256")},
                          "outputs_before": dict(outputs.before), "outputs_after": after}
                replacement = path.with_name("replacement")
                replacement.write_bytes(raw); replacement.chmod(0o500)
                os.replace(replacement, path)
                with self.assertRaises(ValueError):
                    m.retained_embedded_product(m.Capture(), record)

        def test_34_compile_receipt_cannot_replace_boolean_with_integer(self):
            changed = receipt()
            changed["limits"]["core_dumpable"] = 0
            with self.assertRaises(ValueError):
                m.validate_compile_receipt(changed, b"source", "3" * 64, b"object")
            for name in ("input_bytes", "produced_bytes"):
                changed = receipt(b"x", b"x")
                changed[name] = True
                with self.assertRaises(ValueError):
                    m.validate_compile_receipt(changed, b"x", "3" * 64, b"x")

        def test_35_embedded_objects_recompiled_before_complete_elf_admission(self):
            with tempfile.TemporaryDirectory() as directory:
                root, references, compiler = embedded_fixture(self.p, directory)
                capture, evidence = m.Capture(), {}
                references = json.loads(json.dumps(references, sort_keys=True))
                self.assertEqual(list(references), ["audit", "bridge"])
                images = m._embedded(capture, references, self.p, "3" * 64, "4" * 64,
                                     compiler, root, evidence)
                self.assertEqual(set(images), {"bridge", "audit"})
                self.assertEqual(len(compiler.calls),
                    len(m.EXPECTED_ROLES["bridge"]) + len(m.EXPECTED_ROLES["audit"]))
                self.assertEqual(list(evidence["dependency_recompilations"]), ["bridge", "audit"])
                self.assertEqual([label.split("-")[1] for label, _ in compiler.calls],
                    ["bridge"] * len(m.EXPECTED_ROLES["bridge"])
                    + ["audit"] * len(m.EXPECTED_ROLES["audit"]))
                for role in ("bridge", "audit"):
                    observed = evidence["dependency_recompilations"][role]
                    self.assertEqual(observed["construction_evidence"],
                        "fresh-original-B3-compilation-and-whole-byte-comparison")
                    self.assertNotIn("source_proof", observed)
                    self.assertFalse(observed["receipt_alone_admits_source_to_bytes"])
                    self.assertEqual(observed["complete_expected_elf"], source_pin(images[role]))
                capture.close()

        def test_36_self_consistent_forged_build_receipt_and_elf_are_rejected(self):
            with tempfile.TemporaryDirectory() as directory:
                root, references, compiler = embedded_fixture(self.p, directory, forged=True)
                capture = m.Capture()
                with self.assertRaisesRegex(ValueError, "independent whole-byte construction"):
                    m._embedded(capture, references, self.p, "3" * 64, "4" * 64,
                                compiler, root, {})
                self.assertEqual(len(compiler.calls), len(m.EXPECTED_ROLES["bridge"]))
                capture.close()

        def test_37_request_closure_failure_cannot_publish_success(self):
            from tools import build_hia_current_worker_controller_products as cli
            request = {"schema": "hepta.hia.current-native-worker-controller-build-request.v1",
                "output": "/explicit/new/product", "context": {},
                "compiler": {"path": "/explicit/compiler", **source_pin(b"compiler")},
                "cold_report": {"path": "/explicit/cold", **source_pin(b"cold")},
                "role": "bridge", "dependencies": {}}
            raw = json.dumps(request, sort_keys=True).encode()
            error = RuntimeError("injected request closure failure")
            class RequestCapture:
                def read(self, path):
                    return raw
                def close(self):
                    raise error
            result = {"status": "PASS_CURRENT_NATIVE_CONTROLLER_PRODUCT", "role": "bridge"}
            stream = io.StringIO()
            with mock.patch.object(cli, "Capture", return_value=RequestCapture()), \
                    mock.patch.object(cli, "build", return_value=(result, {"path": "/receipt"})) as build, \
                    contextlib.redirect_stdout(stream):
                with self.assertRaises(RuntimeError) as raised:
                    cli.main(["--input", "/explicit/request.json",
                              "--input-sha256", hashlib.sha256(raw).hexdigest()])
            self.assertIs(raised.exception, error)
            build.assert_called_once()
            self.assertEqual(stream.getvalue(), "")

        def test_38_service_embedded_images_are_exact_rsi_relative_addresses(self):
            spec = self.p["products"]["service"]
            prefix = bytes.fromhex(spec["prefix_hex"])
            m.validate_template(prefix, spec["holes"], m.EXPECTED_ROLES["service"], True)
            for name in spec["roles"]:
                at = spec["holes"][name]
                if name in ("bridge", "audit"):
                    self.assertEqual(prefix[at - 3:at], b"\x48\x8d\x35")
                else:
                    self.assertEqual(prefix[at - 1], 0xe8)
                self.assertEqual(prefix[at:at + 4], bytes(4))

        def test_39_embedded_call_instruction_is_not_a_pointer_hole(self):
            spec = self.p["products"]["service"]
            for name in ("bridge", "audit"):
                prefix = bytearray.fromhex(spec["prefix_hex"])
                at = spec["holes"][name]
                prefix[at - 3:at] = b"\x00\x00\xe8"
                with self.assertRaisesRegex(ValueError, "unresolved LEA rsi"):
                    m.validate_template(bytes(prefix), spec["holes"],
                                        m.EXPECTED_ROLES["service"], True)

        def test_40_embedded_opcode_register_and_rex_are_fixed(self):
            spec = self.p["products"]["service"]
            for name in ("bridge", "audit"):
                for instruction in (b"\x49\x8d\x35", b"\x48\x8b\x35",
                                    b"\x48\x8d\x3d", b"\x48\x8d\x15"):
                    prefix = bytearray.fromhex(spec["prefix_hex"])
                    at = spec["holes"][name]
                    prefix[at - 3:at] = instruction
                    with self.assertRaisesRegex(ValueError, "unresolved LEA rsi"):
                        m.validate_template(bytes(prefix), spec["holes"],
                                            m.EXPECTED_ROLES["service"], True)

        def test_41_embedded_displacement_and_address_bounds_are_strict(self):
            spec = self.p["products"]["service"]
            for name in ("bridge", "audit"):
                for offset in range(4):
                    prefix = bytearray.fromhex(spec["prefix_hex"])
                    prefix[spec["holes"][name] + offset] = 1
                    with self.assertRaisesRegex(ValueError, "unresolved LEA rsi"):
                        m.validate_template(bytes(prefix), spec["holes"],
                                            m.EXPECTED_ROLES["service"], True)
                for at in (True, -1, 0, 178, 1021, 1024):
                    holes = dict(spec["holes"])
                    holes[name] = at
                    with self.assertRaises(ValueError):
                        m.validate_template(bytes.fromhex(spec["prefix_hex"]), holes,
                                            m.EXPECTED_ROLES["service"], True)

        def test_42_ordinary_roles_keep_exact_call_instruction(self):
            for role in m.PRODUCTS:
                spec = self.p["products"][role]
                for name in spec["part_sources"]:
                    prefix = bytearray.fromhex(spec["prefix_hex"])
                    at = spec["holes"][name]
                    prefix[at - 3:at] = b"\x48\x8d\x35"
                    with self.assertRaisesRegex(ValueError, "unresolved CALL rel32"):
                        m.validate_template(bytes(prefix), spec["holes"],
                                            m.EXPECTED_ROLES[role], role == "service")

        def test_43_embedded_and_ordinary_hole_domains_cannot_be_relabelled(self):
            for role in m.PRODUCTS:
                spec = self.p["products"][role]
                with self.assertRaisesRegex(ValueError, "missing or extra"):
                    m.validate_template(bytes.fromhex(spec["prefix_hex"]), spec["holes"],
                                        m.EXPECTED_ROLES[role], role != "service")
            spec = self.p["products"]["service"]
            for name in ("bridge", "audit"):
                holes = dict(spec["holes"])
                holes[name] = holes["json"]
                with self.assertRaises(ValueError):
                    m.validate_template(bytes.fromhex(spec["prefix_hex"]), holes,
                                        m.EXPECTED_ROLES["service"], True)

        def test_44_complete_service_elf_binds_both_pointer_targets_and_extents(self):
            embedded = {"bridge": b"bridge ELF fixture", "audit": b"audit ELF fixture"}
            _, parts = m.frame(self.p, "service", objects(self.p, "service"), embedded)
            body = m.expected_product(self.p, "service", parts)
            locations = m.inspect_product(self.p, "service", parts, body)
            spec = self.p["products"]["service"]
            offset = len(bytes.fromhex(spec["prefix_hex"]))
            for name, raw in zip(spec["roles"], parts, strict=True):
                at = spec["holes"][name]
                self.assertEqual(at + 4 + struct.unpack_from("<i", body, at)[0], offset)
                self.assertEqual(body[offset:offset + len(raw)], raw)
                self.assertEqual(locations[name], {"offset": offset, **source_pin(raw)})
                if name in embedded:
                    self.assertEqual(body[at - 3:at], b"\x48\x8d\x35")
                    self.assertEqual(struct.unpack_from("<I", body, spec["holes"][name + "_size"])[0],
                                     len(raw))
                    pin_at = spec["holes"][name + "_pin"]
                    self.assertEqual(body[pin_at:pin_at + 32], hashlib.sha256(raw).digest())
                else:
                    self.assertEqual(body[at - 1], 0xe8)
                offset += len(raw)
            self.assertEqual(offset, len(body))
            self.assertEqual(struct.unpack_from("<2Q", body, 96), (len(body), len(body)))

        def test_45_service_pointer_or_embedded_byte_corruption_refused(self):
            embedded = {"bridge": b"bridge ELF fixture", "audit": b"audit ELF fixture"}
            _, parts = m.frame(self.p, "service", objects(self.p, "service"), embedded)
            body = m.expected_product(self.p, "service", parts)
            locations = m.inspect_product(self.p, "service", parts, body)
            spec = self.p["products"]["service"]
            for name in ("bridge", "audit"):
                for offset in (spec["holes"][name], spec["holes"][name + "_size"],
                               spec["holes"][name + "_pin"], locations[name]["offset"]):
                    changed = bytearray(body)
                    changed[offset] ^= 1
                    with self.assertRaisesRegex(ValueError, "whole-byte construction"):
                        m.inspect_product(self.p, "service", parts, bytes(changed))

    return unittest.defaultTestLoader.loadTestsFromTestCase(ControllerBoundaryTests)


def load_tests(loader, tests, pattern):
    from tools import hia_current_worker_controller_products
    return suite(hia_current_worker_controller_products)


if __name__ == "__main__":
    unittest.main()
