"""Closed-source and dependency controls for the current job-control variant.

The compiler and packer below are explicit synthetic fixtures. These tests
exercise production binding and failure handling, not native execution.
"""
from __future__ import annotations
import contextlib
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import hia_current_worker_job_products as m

base, author = m.base, m.author


def synthetic_image(source):
    return b"\x90" + hashlib.sha256(source).digest()


def compile_receipt(source, image, seed_hash):
    return {
        "status": "returned", "image_sha256": seed_hash,
        "input_sha256": hashlib.sha256(source).hexdigest(), "input_bytes": len(source),
        "produced_bytes": len(image), "produced_sha256": hashlib.sha256(image).hexdigest(),
        "source_unchanged": True, "forbidden_compiler_modules_loaded": [],
        "wall_elapsed_ns": 1, "limits": {
            "address_bytes": 268435456, "core_dumpable": False,
            "cpu_seconds": 10, "output_capacity": 1 << 20,
            "stack_bytes": 8388608, "workspace_bytes": 1 << 20,
        },
    }


class SyntheticCompiler:
    def __init__(self, output, seed_hash="3" * 64, result=None):
        self.output, self.seed_hash, self.result = Path(output), seed_hash, result
        self.calls = []
    def compile(self, label, source):
        self.calls.append((label, source))
        image = synthetic_image(source)
        path = self.output / (label + ".object")
        path.write_bytes(image)
        path.chmod(0o400)
        if self.result is not None:
            self.result["native_invocations"].append({"synthetic_label": label})
        return path, image, compile_receipt(source, image, self.seed_hash)


def fixture(directory):
    root = Path(directory).resolve() / "Core"
    root.mkdir()
    geometry = {
        "schema": base.PLAN_SCHEMA, "profile": base.PROFILE,
        "core": "1" * 40, "core_tree": "2" * 40, "core_root": str(root),
        "products": {}, "source_pins": {}, "compiler_image_limit": base.MAX_IMAGE,
        **{flag: False for flag in base.QUALIFICATION_FLAGS},
    }
    raw_sources = {}
    for role in base.PRODUCTS:
        roles = base.EXPECTED_ROLES[role]
        prefix = bytearray(1024)
        prefix[:7] = b"\x7fELF\x02\x01\x01"
        struct.pack_into("<HHI", prefix, 16, 2, 62, 1)
        struct.pack_into("<Q", prefix, 24, 0x4000b0)
        holes = {}
        for index, name in enumerate(roles):
            at = 200 + index * 8
            if role == "service" and name in ("bridge", "audit"):
                prefix[at - 3:at] = b"\x48\x8d\x35"
            else:
                prefix[at - 1] = 0xe8
            holes[name] = at
        if role == "service":
            holes.update(bridge_size=500, bridge_pin=512, audit_size=548, audit_pin=560)
        paths = {}
        for name in roles:
            if role == "service" and name in ("bridge", "audit"):
                continue
            paths[name] = (author.BASE_FILES[m.OVERRIDES[role][name]]
                           if name in m.OVERRIDES[role]
                           else base.BOOT + role + "_" + name + ".hepta")
        for relative in (*paths.values(), base.PACKERS[role], base.ADAPTERS[role]):
            raw = ("synthetic current source: " + relative).encode()
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            geometry["source_pins"][relative] = base.pin(raw)
            raw_sources[relative] = raw
        geometry["products"][role] = {
            "name": base.PRODUCT_NAMES[role], "roles": list(roles), "part_sources": paths,
            "packer": base.PACKERS[role], "adapter": base.ADAPTERS[role],
            "prefix_hex": prefix.hex(), "prefix": base.pin(bytes(prefix)), "holes": holes,
            "magic": base.MAGICS[role].decode(), "output_capacity": base.CAPACITIES[role],
            "embedded_products": ["bridge", "audit"] if role == "service" else [],
        }
    generated = {m.generated_name(role): ("synthetic generated policy: " + role).encode()
                 for role in author.ROLE_NAMES}
    generated["docs/HIA_JOB_CONTROL_V1_CATALOG_EXTENSION.json"] = b'{"synthetic":true}\n'
    checked = {role: {"path": author.BASE_FILES[role],
                     "source": geometry["source_pins"][author.BASE_FILES[role]],
                     "dsl": base.pin(("original dsl: " + role).encode())}
               for role in author.ROLE_NAMES}
    current = SimpleNamespace(
        root=root, rows={name: {} for name in raw_sources}, head=geometry["core"],
        tree=geometry["core_tree"], checked_roles=checked,
        pins=dict(geometry["source_pins"]), close_loaded_sources=lambda: None,
        route_map=lambda: {name: {"sdk": (i + 1 if i < 11 else 15),
                                 "service": (i + 1 if i < 11 else 16)}
                           for i, name in enumerate(author.PUBLIC_TOOLS)},
    )
    with mock.patch.object(base, "current_plan", return_value=geometry), \
            mock.patch.object(author, "CurrentAuthority", return_value=current), \
            mock.patch.object(author, "outputs", return_value=generated):
        capture = m.Capture()
        try:
            variant, actual, _ = m.current_variant(capture, {})
        finally:
            capture.close()
    assert actual == generated
    return root, geometry, variant, generated, current


def role_parts(geometry, variant, generated, root, role):
    values = {}
    for name in geometry["products"][role]["part_sources"]:
        chosen = variant["selected_parts"][role][name]
        raw = (generated[chosen["source"]] if chosen["kind"] == "current-generated-job-policy"
               else (root / chosen["source"]).read_bytes())
        values[name] = synthetic_image(raw)
    return values


def dependency_fixture(directory, *, forged=False):
    root, geometry, variant, generated, current = fixture(directory)
    implementations = {name: base.pin(name.encode()) for name in m.IMPLEMENTATIONS}
    references, documents = {}, {}
    for role in m.PRODUCTS[:2]:
        role_root = Path(directory).resolve() / role
        role_root.mkdir()
        source_outputs = m.Outputs()
        authored = {}
        for name, raw in sorted(generated.items()):
            path = role_root / "authored" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            authored[name] = m.write_new(path, raw, 0o400, outputs=source_outputs)
        source_after = source_outputs.close()
        objects = role_parts(geometry, variant, generated, root, role)
        _, parts = base.frame(geometry, role, objects, {})
        raw = base.expected_product(geometry, role, parts)
        if forged and role == "bridge":
            raw = b"\x7fELF\x02\x01\x01arbitrary-not-current-job-product"
        products = m.Outputs()
        product = m.write_new(role_root / m.PRODUCT_NAMES[role], raw, 0o500, outputs=products)
        product_after = products.close()
        report = {
            "schema": m.SCHEMA, "profile": m.PROFILE, "role": role,
            "status": "PASS_CURRENT_NATIVE_JOB_CONTROL_PRODUCT", "complete": True,
            "core": variant["core"], "core_tree": variant["core_tree"],
            "compiler_sha256": "3" * 64, "cold_report_sha256": "4" * 64,
            "inputs_closed": True, "outputs_closed": True, "closure_errors": [],
            "outputs_before": dict(products.before), "outputs_after": product_after,
            "authored_sources_closed": True, "authored_sources_before": dict(source_outputs.before),
            "authored_sources_after": source_after, "generated_sources": authored,
            "implementation_pins": implementations, "variant": copy.deepcopy(variant),
            "product": {key: product[key] for key in ("path", "bytes", "sha256")},
            **{flag: False for flag in m.QUALIFICATION_FLAGS},
        }
        documents[role] = report
        references[role] = m.json_new(role_root / "BUILD.json", report)
    native = SyntheticCompiler(directory)
    return root, geometry, variant, generated, references, documents, native, implementations


def reissue(directory, references, documents, role, mutate):
    document = copy.deepcopy(documents[role])
    mutate(document)
    changed = dict(references)
    changed[role] = m.json_new(Path(directory).resolve() / (role + "-mutated.json"), document)
    return changed


def call_dependencies(variant, generated, references, native, implementations):
    capture, result = m.Capture(), {"implementation_pins": implementations}
    try:
        value = m.dependencies(capture, references, variant, generated,
                               "3" * 64, "4" * 64, native, result)
    finally:
        capture.close()
    return value, result


def synthetic_build(directory, *, mutation=None, accept_malformed=False):
    root, geometry, variant, generated, current = fixture(directory)
    parent = Path(directory).resolve()
    target = parent / "build"
    seed, cold = b"explicit synthetic B3 fixture", b"explicit synthetic cold fixture"
    seed_path, cold_path = parent / "seed.bin", parent / "cold.json"
    seed_path.write_bytes(seed)
    cold_path.write_bytes(cold)
    compiler = {"path": str(seed_path), **base.pin(seed)}
    cold_report = {"path": str(cold_path), **base.pin(cold)}
    one_name = next(iter(geometry["source_pins"]))
    admitted = {one_name: hashlib.sha256((root / one_name).read_bytes()).hexdigest()}
    objects = role_parts(geometry, variant, generated, root, "bridge")
    accepted_wire, parts = base.frame(geometry, "bridge", objects, {})
    complete_elf = base.expected_product(geometry, "bridge", parts)
    packer_calls = []

    def native_factory(output, compiler_path, compiler_image, sources, report):
        native = SyntheticCompiler(output, hashlib.sha256(compiler_image).hexdigest(), report)
        original = native.compile
        def compiling(label, source):
            result = original(label, source)
            if len(native.calls) == 2:
                if mutation == "authored":
                    relative = sorted(generated)[0]
                    path = target / "authored" / relative
                    replacement = path.with_name(path.name + ".replacement")
                    replacement.write_bytes(path.read_bytes())
                    replacement.chmod(0o400)
                    os.replace(replacement, path)
                elif mutation == "seed":
                    seed_path.write_bytes(seed + b"changed")
            return result
        native.compile = compiling
        return native

    def packing(image, wire, capacity):
        packer_calls.append(wire)
        if len(packer_calls) == 2 and mutation == "product":
            path = target / m.PRODUCT_NAMES["bridge"]
            raw = path.read_bytes()
            path.chmod(0o600)
            path.write_bytes(bytes((raw[0] ^ 1,)) + raw[1:])
            path.chmod(0o500)
        if wire == accepted_wire:
            return len(complete_elf), complete_elf
        return (0, b"") if accept_malformed else (0xffffffff, b"")

    with mock.patch.object(m, "admit_cold_build", return_value=admitted), \
            mock.patch.object(m.compiler_api, "ROOT", root), \
            mock.patch.object(m.compiler_api, "source_manifest", return_value=admitted), \
            mock.patch.object(m, "current_variant", return_value=(variant, generated, current)), \
            mock.patch.object(m, "NativeBuild", side_effect=native_factory), \
            mock.patch.object(base, "native_pack", side_effect=packing):
        return m.build(target, {"core": {"root": str(root)}}, compiler, cold_report, "bridge")


class CurrentJobProductBoundaryTests(unittest.TestCase):
    def test_01_complete_variant_keeps_explicit_profile_and_original_geometry(self):
        with tempfile.TemporaryDirectory() as directory:
            _, geometry, variant, _, _ = fixture(directory)
            self.assertEqual(m.checked_variant(variant), geometry)
            self.assertNotEqual(variant["profile"], geometry["profile"])
            self.assertFalse(variant["base_geometry_qualifies_variant"])
            self.assertTrue(all(variant[name] is False for name in m.QUALIFICATION_FLAGS))

    def test_02_unknown_profile_or_worker_qualification_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            _, _, variant, _, _ = fixture(directory)
            for key, value in (("profile", base.PROFILE), ("worker_release_qualified", True),
                               ("default_sealed_memfd_qualified", True),
                               ("base_geometry_qualifies_variant", True)):
                changed = copy.deepcopy(variant)
                changed[key] = value
                with self.subTest(key=key), self.assertRaises(ValueError):
                    m.checked_variant(changed)

    def test_03_all_ten_generated_policies_and_extension_are_required(self):
        with tempfile.TemporaryDirectory() as directory:
            _, _, variant, _, _ = fixture(directory)
            for kind in ("missing", "extra"):
                changed = copy.deepcopy(variant)
                table = changed["generated_sources"]
                table.pop(next(iter(table))) if kind == "missing" else table.update({"extra": base.pin(b"extra")})
                with self.subTest(kind=kind), self.assertRaises(ValueError):
                    m.checked_variant(changed)

    def test_04_slot_and_private_ordinals_cannot_be_reused_for_new_controls(self):
        with tempfile.TemporaryDirectory() as directory:
            _, _, variant, _, _ = fixture(directory)
            self.assertEqual(variant["public_tool_ordinals"]["hia_slot_status"], {"sdk": 15, "service": 16})
            for section, key, value in (
                ("additional_service_ordinals", author.NAMES[0], 16),
                ("additional_sdk_ordinals", author.NAMES[0], 15),
                ("public_tool_ordinals", "hia_describe", {"sdk": True, "service": 1}),
            ):
                changed = copy.deepcopy(variant)
                changed[section][key] = value
                with self.subTest(section=section), self.assertRaises(ValueError):
                    m.checked_variant(changed)

    def test_05_original_generated_role_input_must_match_current_controller(self):
        with tempfile.TemporaryDirectory() as directory:
            _, _, variant, _, _ = fixture(directory)
            changed = copy.deepcopy(variant)
            changed["original_role_sources"]["bridge_bootstrap"]["path"] = author.BASE_FILES["bridge_registry"]
            with self.assertRaises(ValueError):
                m.checked_variant(changed)

    def test_06_unchanged_roles_cannot_be_silently_replaced(self):
        with tempfile.TemporaryDirectory() as directory:
            _, _, variant, _, _ = fixture(directory)
            changed = copy.deepcopy(variant)
            changed["selected_parts"]["bridge"]["provider"]["kind"] = "current-generated-job-policy"
            with self.assertRaises(ValueError):
                m.checked_variant(changed)

    def test_07_generated_source_pins_reject_boolean_size_and_unknown_fields(self):
        for pin in ({"bytes": True, "sha256": "a" * 64},
                    {"bytes": 1, "sha256": "a" * 64, "accepted": True},
                    {"bytes": 1, "sha256": "A" * 64}):
            with self.subTest(pin=pin), self.assertRaises(ValueError):
                m.source_pin(pin)

    def test_08_generated_bytes_are_bound_before_compilation(self):
        with tempfile.TemporaryDirectory() as directory:
            _, _, variant, generated, _ = fixture(directory)
            generated[m.generated_name("bridge_bootstrap")] += b"changed"
            capture = m.Capture()
            try:
                with self.assertRaises(ValueError):
                    m.selected_source(capture, variant, generated, "bridge", "bootstrap")
            finally:
                capture.close()

    def test_09_unchanged_current_source_drift_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root, _, variant, generated, _ = fixture(directory)
            relative = variant["selected_parts"]["bridge"]["provider"]["source"]
            (root / relative).write_bytes(b"changed-current-source")
            capture = m.Capture()
            try:
                with self.assertRaises(ValueError):
                    m.selected_source(capture, variant, generated, "bridge", "provider")
            finally:
                capture.close()

    def test_10_actual_compile_receipt_cannot_lie_about_input_or_capacity(self):
        with tempfile.TemporaryDirectory() as directory:
            raw = b"explicit synthetic source"
            for index, change in enumerate((
                lambda value: value.update(input_sha256="0" * 64),
                lambda value: value.update(wall_elapsed_ns=20_000_000_000),
                lambda value: value["limits"].update(output_capacity=2 << 20),
            )):
                native = SyntheticCompiler(directory)
                original = native.compile
                def modified(label, source):
                    path, image, receipt = original(label, source)
                    change(receipt)
                    return path, image, receipt
                native.compile = modified
                capture = m.Capture()
                try:
                    with self.subTest(index=index), self.assertRaises(ValueError):
                        m.compile_part(capture, native, "wrong-%s" % index, raw, "3" * 64)
                finally:
                    capture.close()

    def test_11_service_requires_exactly_both_controller_dependencies(self):
        with tempfile.TemporaryDirectory() as directory:
            _, _, variant, generated, _ = fixture(directory)
            for references in (None, {}, {"bridge": {}}, {"bridge": {}, "audit": {}, "extra": {}}):
                with self.subTest(references=references), self.assertRaises(ValueError):
                    call_dependencies(variant, generated, references,
                                      SyntheticCompiler(directory), {})

    def test_12_self_consistent_arbitrary_elf_is_rejected_after_fresh_compilation(self):
        with tempfile.TemporaryDirectory() as directory:
            _, _, variant, generated, refs, _, native, implementations = dependency_fixture(directory, forged=True)
            with self.assertRaises(ValueError):
                call_dependencies(variant, generated, refs, native, implementations)
            self.assertEqual(len(native.calls), 18)

    def test_13_all_thirty_nine_dependency_objects_are_rebuilt_in_fixed_order(self):
        with tempfile.TemporaryDirectory() as directory:
            _, _, variant, generated, refs, _, native, implementations = dependency_fixture(directory)
            refs = json.loads(json.dumps(refs, sort_keys=True))
            self.assertEqual(list(refs), ["audit", "bridge"])
            values, result = call_dependencies(variant, generated, refs, native, implementations)
            self.assertEqual(set(values), {"bridge", "audit"})
            self.assertEqual(len(native.calls), 39)
            self.assertTrue(all(name.startswith("dependency-bridge-") for name, _ in native.calls[:18]))
            self.assertTrue(all(name.startswith("dependency-audit-") for name, _ in native.calls[18:]))
            for row in result["dependency_recompilations"].values():
                self.assertFalse(row["receipt_alone_admits_source_to_bytes"])
                self.assertFalse(row["base_geometry_qualifies_variant"])
                self.assertEqual(row["selected_variant"], m.PROFILE)

    def test_14_dependency_scope_and_actual_implementation_are_bound(self):
        with tempfile.TemporaryDirectory() as directory:
            _, _, variant, generated, refs, docs, _, implementations = dependency_fixture(directory)
            changes = (
                lambda value: value.update(profile=base.PROFILE),
                lambda value: value.update(core="f" * 40),
                lambda value: value.update(compiler_sha256="0" * 64),
                lambda value: value.update(inputs_closed=False),
                lambda value: value.update(authored_sources_closed=False),
                lambda value: value["implementation_pins"].update({m.IMPLEMENTATIONS[0]: base.pin(b"changed")}),
            )
            for index, change in enumerate(changes):
                sub = Path(directory) / str(index)
                sub.mkdir()
                changed = reissue(sub, refs, docs, "bridge", change)
                native = SyntheticCompiler(sub)
                with self.subTest(index=index), self.assertRaises(ValueError):
                    call_dependencies(variant, generated, changed, native, implementations)
                self.assertEqual(native.calls, [])

    def test_15_missing_retained_authored_source_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            _, _, variant, generated, refs, docs, native, implementations = dependency_fixture(directory)
            changed = reissue(directory, refs, docs, "bridge",
                lambda value: value["generated_sources"].pop(next(iter(value["generated_sources"]))))
            with self.assertRaises(ValueError):
                call_dependencies(variant, generated, changed, native, implementations)
            self.assertEqual(native.calls, [])

    def _authored_mutation(self, kind):
        with tempfile.TemporaryDirectory() as directory:
            _, _, variant, generated, refs, docs, native, implementations = dependency_fixture(directory)
            row = next(iter(docs["bridge"]["generated_sources"].values()))
            path = Path(row["path"])
            raw = path.read_bytes()
            if kind == "replace":
                replacement = path.with_name(path.name + ".replacement")
                replacement.write_bytes(raw)
                replacement.chmod(0o400)
                os.replace(replacement, path)
            else:
                path.chmod(0o600)
                path.write_bytes(bytes((raw[0] ^ 1,)) + raw[1:])
                path.chmod(0o400)
            with self.assertRaises(ValueError):
                call_dependencies(variant, generated, refs, native, implementations)
            self.assertEqual(native.calls, [])

    def test_16_same_byte_authored_file_replacement_is_rejected(self):
        self._authored_mutation("replace")

    def test_17_authored_file_byte_change_is_rejected(self):
        self._authored_mutation("bytes")

    def test_18_same_byte_elf_replacement_breaks_producer_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            _, _, variant, generated, refs, docs, native, implementations = dependency_fixture(directory)
            path = Path(docs["bridge"]["product"]["path"])
            replacement = path.with_name(path.name + ".replacement")
            replacement.write_bytes(path.read_bytes())
            replacement.chmod(0o500)
            os.replace(replacement, path)
            with self.assertRaises(ValueError):
                call_dependencies(variant, generated, refs, native, implementations)
            self.assertEqual(native.calls, [])

    def test_19_dependency_declaration_comparison_does_not_equate_bool_and_int(self):
        with tempfile.TemporaryDirectory() as directory:
            _, _, variant, generated, refs, docs, native, implementations = dependency_fixture(directory)
            changed = reissue(directory, refs, docs, "bridge",
                lambda value: value["variant"]["public_tool_ordinals"]["hia_describe"].update(sdk=True))
            with self.assertRaises(ValueError):
                call_dependencies(variant, generated, changed, native, implementations)
            self.assertEqual(native.calls, [])

    def test_20_cli_request_closure_failure_cannot_publish_success(self):
        from tools import build_hia_current_worker_job_products as cli
        request = {"context": {}, "compiler": {}, "cold_report": {}, "role": "bridge", "dependencies": None}
        raw, error = json.dumps(request).encode(), RuntimeError("injected held request closure failure")
        class RequestCapture:
            def read(self, path):
                return raw
            def close(self):
                raise error
        stream = io.StringIO()
        with mock.patch.object(cli, "Capture", return_value=RequestCapture()), \
                mock.patch.object(cli, "build", return_value=(
                    {"status": "PASS_CURRENT_NATIVE_JOB_CONTROL_PRODUCT", "profile": m.PROFILE, "role": "bridge"},
                    {"path": "/explicit/receipt"})) as built, contextlib.redirect_stdout(stream):
            with self.assertRaises(RuntimeError) as observed:
                cli.main(["--input", "/explicit/input", "--input-sha256",
                          hashlib.sha256(raw).hexdigest(), "--output", "/explicit/output"])
        self.assertIs(observed.exception, error)
        self.assertEqual(stream.getvalue(), "")
        built.assert_called_once()

    def test_21_changed_compiler_object_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            native = SyntheticCompiler(directory)
            original = native.compile
            def altered(label, source):
                path, image, receipt = original(label, source)
                path.chmod(0o600)
                path.write_bytes(b"changed-compiler-object")
                path.chmod(0o400)
                return path, image, receipt
            native.compile = altered
            capture = m.Capture()
            try:
                with self.assertRaises(ValueError):
                    m.compile_part(capture, native, "changed-object", b"synthetic input", "3" * 64)
            finally:
                capture.close()

    def test_22_complete_synthetic_composition_closes_both_output_sets(self):
        with tempfile.TemporaryDirectory() as directory:
            report, _ = synthetic_build(directory)
            self.assertEqual(report["status"], "PASS_CURRENT_NATIVE_JOB_CONTROL_PRODUCT")
            self.assertEqual(report["native_object_compilations"], 19)
            self.assertEqual(len(report["generated_sources"]), 11)
            self.assertEqual(report["authored_sources_before"], report["authored_sources_after"])
            self.assertEqual(report["outputs_before"], report["outputs_after"])
            self.assertTrue(report["inputs_closed"])
            self.assertEqual(report["closure_errors"], [])
            self.assertTrue(all(report[flag] is False for flag in m.QUALIFICATION_FLAGS))

    def test_23_product_change_during_later_negative_call_prevents_success(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                synthetic_build(directory, mutation="product")
            report = json.loads((Path(directory) / "build" / "BUILD.json").read_bytes())
            self.assertEqual(report["status"], "FAIL")
            self.assertFalse(report["outputs_closed"])
            self.assertTrue(any(item["scope"] == "outputs" for item in report["closure_errors"]))

    def test_24_authored_source_replacement_during_compilation_prevents_success(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                synthetic_build(directory, mutation="authored")
            report = json.loads((Path(directory) / "build" / "BUILD.json").read_bytes())
            self.assertEqual(report["status"], "FAIL")
            self.assertFalse(report["authored_sources_closed"])
            self.assertTrue(any(item["scope"] == "authored_sources" for item in report["closure_errors"]))

    def test_25_compiler_seed_change_is_retained_as_input_closure_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                synthetic_build(directory, mutation="seed")
            report = json.loads((Path(directory) / "build" / "BUILD.json").read_bytes())
            self.assertEqual(report["status"], "FAIL")
            self.assertFalse(report["inputs_closed"])
            self.assertTrue(any(item["scope"] == "inputs" for item in report["closure_errors"]))

    def test_26_native_packer_wrong_rejection_code_prevents_success(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                synthetic_build(directory, accept_malformed=True)
            report = json.loads((Path(directory) / "build" / "BUILD.json").read_bytes())
            self.assertEqual(report["status"], "FAIL")
            self.assertIn("accepted malformed", report["error"]["message"])


    def test_27_fixture_distinguishes_embedded_images_from_callable_roles(self):
        with tempfile.TemporaryDirectory() as directory:
            _, geometry, _, _, _ = fixture(directory)
            for role in base.PRODUCTS:
                spec = base.checked_spec(geometry, role)
                prefix = bytes.fromhex(spec["prefix_hex"])
                for name in spec["roles"]:
                    at = spec["holes"][name]
                    with self.subTest(role=role, name=name):
                        if role == "service" and name in ("bridge", "audit"):
                            self.assertEqual(prefix[at - 3:at], b"\x48\x8d\x35")
                        else:
                            self.assertEqual(prefix[at - 1], 0xe8)
                        self.assertEqual(prefix[at:at + 4], bytes(4))

    def test_28_embedded_sites_reject_old_calls_wrong_register_and_resolved_offsets(self):
        with tempfile.TemporaryDirectory() as directory:
            _, geometry, _, _, _ = fixture(directory)
            spec = geometry["products"]["service"]
            for name in ("bridge", "audit"):
                for opcode, displacement in (
                    (b"\x00\x00\xe8", bytes(4)),
                    (b"\x48\x8d\x3d", bytes(4)),
                    (b"\x48\x8b\x35", bytes(4)),
                    (b"\x48\x8d\x35", b"\x01\x00\x00\x00"),
                    (b"\x48\x8d\x35", b"\xff" * 4),
                ):
                    changed = copy.deepcopy(geometry)
                    prefix = bytearray.fromhex(spec["prefix_hex"])
                    at = spec["holes"][name]
                    prefix[at - 3:at + 4] = opcode + displacement
                    changed["products"]["service"].update(
                        prefix_hex=prefix.hex(), prefix=base.pin(bytes(prefix)))
                    with self.subTest(name=name, opcode=opcode.hex(), displacement=displacement.hex()), \
                            self.assertRaisesRegex(ValueError, "unresolved LEA rsi RIP-relative disp32"):
                        base.checked_spec(changed, "service")

    def test_29_function_sites_still_reject_loads_jumps_and_resolved_calls(self):
        with tempfile.TemporaryDirectory() as directory:
            _, geometry, _, _, _ = fixture(directory)
            for role in base.PRODUCTS:
                spec = geometry["products"][role]
                name = next(name for name in spec["roles"]
                            if role != "service" or name not in ("bridge", "audit"))
                for opcode, displacement in (
                    (b"\x48\x8d\x35", bytes(4)),
                    (b"\x00\x00\xe9", bytes(4)),
                    (b"\x00\x00\xe8", b"\x01\x00\x00\x00"),
                ):
                    changed = copy.deepcopy(geometry)
                    prefix = bytearray.fromhex(spec["prefix_hex"])
                    at = spec["holes"][name]
                    prefix[at - 3:at + 4] = opcode + displacement
                    changed["products"][role].update(
                        prefix_hex=prefix.hex(), prefix=base.pin(bytes(prefix)))
                    with self.subTest(role=role, opcode=opcode.hex(), displacement=displacement.hex()), \
                            self.assertRaisesRegex(ValueError, "unresolved CALL rel32"):
                        base.checked_spec(changed, role)


class ProducerSourceObservationBoundaryTests(unittest.TestCase):
    def test_actual_synthetic_builder_writes_and_closes_the_source_observation(self):
        with tempfile.TemporaryDirectory() as directory:
            report, _ = synthetic_build(directory)
            ref = report["loaded_source_observation"]
            self.assertEqual(Path(ref["path"]).name, m.SOURCE_OBSERVATION_NAME)
            raw = Path(ref["path"]).read_bytes()
            self.assertEqual(base.pin(raw), {k: ref[k] for k in ("bytes", "sha256")})
            self.assertEqual(json.loads(raw), m.source_observation_document(report["variant"], "bridge",
                report["compiler_sha256"], report["cold_report_sha256"], report["loaded_current_source_pins"]))
            self.assertTrue(report["loaded_source_observation_closed"])
            self.assertEqual(report["loaded_source_observation_before"], report["loaded_source_observation_after"])
            self.assertEqual(report["loaded_source_observation_after"][ref["path"]]["mode"], 0o400)
            self.assertFalse(json.loads(raw)["independent_semantic_refinement_proof"])

    def test_producer_observation_requires_all_original_early_source_pins(self):
        with tempfile.TemporaryDirectory() as directory:
            _, _, variant, _, current = fixture(directory)
            for bad in ({}, {k: v for k, v in current.pins.items() if k != next(iter(current.pins))}):
                with self.subTest(count=len(bad)), self.assertRaises(ValueError):
                    m.source_observation_document(variant, "bridge", "3" * 64, "4" * 64, bad)

    def test_producer_observation_rejects_noncanonical_names_and_scalar_pins(self):
        with tempfile.TemporaryDirectory() as directory:
            _, _, variant, _, current = fixture(directory)
            for name, pin in (("../outside.py", {"bytes": 1, "sha256": "0" * 64}),
                              ("tools/extra.py", {"bytes": True, "sha256": "0" * 64}),
                              ("tools/extra.py", {"bytes": 1, "sha256": "0" * 64, "extra": 1})):
                with self.subTest(name=name, pin=pin), self.assertRaises(ValueError):
                    m.source_observation_document(variant, "bridge", "3" * 64, "4" * 64,
                                                  {**current.pins, name: pin})

    def mutate_snapshot(self, kind):
        with tempfile.TemporaryDirectory() as directory:
            original = m.write_new
            def replace(path, raw, mode=0o400, *, outputs=None):
                result = original(path, raw, mode, outputs=outputs)
                if Path(path).name == m.SOURCE_OBSERVATION_NAME:
                    path = Path(path)
                    if kind == "replacement":
                        other = path.with_name("replacement")
                        other.write_bytes(raw); other.chmod(mode); os.replace(other, path)
                    elif kind == "mode":
                        path.chmod(0o600)
                    else:
                        path.chmod(0o600); path.write_bytes(raw[:-1] + b"X"); path.chmod(mode)
                return result
            with mock.patch.object(m, "write_new", side_effect=replace), self.assertRaises(ValueError):
                synthetic_build(directory)
            report = json.loads((Path(directory) / "build/BUILD.json").read_bytes())
            self.assertEqual(report["status"], "FAIL")
            self.assertFalse(report["loaded_source_observation_closed"])
            self.assertTrue(any(row["scope"] == "loaded_source_observation"
                                for row in report["closure_errors"]))

    def test_same_byte_snapshot_replacement_prevents_success(self):
        self.mutate_snapshot("replacement")

    def test_snapshot_mode_change_prevents_success(self):
        self.mutate_snapshot("mode")

    def test_snapshot_byte_change_prevents_success(self):
        self.mutate_snapshot("bytes")


if __name__ == "__main__":
    unittest.main()
