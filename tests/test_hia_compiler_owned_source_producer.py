"""Source contracts for the fixed source-export compiler producer.

The whole original f0 constructor and current_sources are real. Explicit
controlled owner/graph/representation boundaries test Python dispatch and raw
receipt joins only: they neither admit native images nor prove native results.
No target, native owner, mmap, compiler build or cold replay runs in this suite.
"""
from __future__ import annotations

from contextlib import ExitStack, contextmanager
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    import sys
    sys.path.insert(0, str(ROOT))

from hepta import hia_compiler_owned_source_producer as producer
from hepta import hia_compiler_owned_profile as policy
from hepta.hia_native_helpers import _decode, _read
from hepta.hia_program import verify_program
from hepta.hia_program_tools import bounded_json_wire
from tools import build_hia_json_preflight as source_authority
from tools import hia_compiler_resource_workspace_v2 as compiler_fixture
from tools.hia_compiler_resource_workspace_v2 import compiler_resource_workspace


def wire(value):
    return bounded_json_wire(value, 8 << 20)


def write_owned(path, raw):
    with path.open("xb") as stream:
        stream.write(raw)
    path.chmod(0o600)


class CompilerOwnedSourceProducerSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # SUPPORT/coverage must have been generated from these actual new files.
        # This is deliberately not replaced by a synthetic source manifest.
        cls.source_raw = producer._sources()
        cls.workspace, cls.provenance = compiler_resource_workspace(entry="f0")
        cls.workspace_raw = wire(cls.workspace)
        cls.provenance_raw = wire(cls.provenance)
        cls.core = json.loads(json.dumps(cls.workspace["modules"][0]["core"]))
        cls.core["module"] = "borrowed_internal_workspace"
        cls.program = verify_program(cls.core)
        cls.original_sources = source_authority.current_sources()

    def tearDown(self):
        self.assertIsNone(producer.selected_compiler_owned_source_producer())
        self.assertFalse(producer.native_helpers_scope_active())

    @contextmanager
    def selection(self):
        """Actual immutable files/source hashes; owner mappings alone are replaced."""
        from hepta import hia_scalar_module_object_native as graph_module
        from hepta import hia_resource_module_native_v2 as resource_module
        specs = (
            (graph_module.GRAPH_SOURCE, graph_module.GRAPH_SCHEMA),
            (resource_module.SOURCE, resource_module.SCHEMA),
            (resource_module.LINK_SOURCE, resource_module.LINK_SCHEMA),
            (resource_module.FRONTEND_SOURCE, resource_module.FRONTEND_SCHEMA),
        )
        with tempfile.TemporaryDirectory(prefix="hia-compiler-source-controls-") as folder:
            directory = Path(folder).resolve()
            fields = []
            for index, (source, schema) in enumerate(specs):
                image_path = directory / ("owner-" + str(index) + ".bin")
                image = ("controlled nonexecutable owner bytes " + str(index) + "\n").encode()
                write_owned(image_path, image)
                value = {
                    "schema": schema, "source_sha256": sha256(source.read_bytes()).hexdigest(),
                    "image_path": str(image_path), "image_sha256": sha256(image).hexdigest(),
                    "compiler_sha256": "9" * 64,
                }
                manifest_raw = wire(value)
                path = directory / ("owner-" + str(index) + ".json")
                write_owned(path, manifest_raw)
                fields.extend((str(path), sha256(manifest_raw).hexdigest()))
            values = (producer.PROFILE, *fields)
            owners_raw, snapshots = producer._capture_owners(values)
            rows = {row["role"]: row for row in _decode(owners_raw)}
            selected_objects = []

            class ControlledSelection:
                def __init__(self, role, path, expected):
                    row = rows[role]
                    if (path, expected) != (row["manifest_path"], row["manifest_sha256"]):
                        raise AssertionError("controlled selection received another actual input")
                    self.identity = tuple(sorted(row.items()))
                    self.native = SimpleNamespace(image_sha256=row["image_sha256"])
                    selected_objects.append(self)

                def check(self):
                    for original, maximum in snapshots:
                        if _read(original.path, maximum) != original:
                            raise ValueError("controlled selected file changed")

            kwargs = dict(zip((
                "graph_manifest", "graph_manifest_sha256", "object_manifest", "object_manifest_sha256",
                "linker_manifest", "linker_manifest_sha256", "frontend_manifest", "frontend_manifest_sha256",
            ), fields, strict=True))
            with ExitStack() as stack:
                stack.enter_context(patch.object(graph_module, "ModuleImageSelection", ControlledSelection))
                stack.enter_context(patch.object(resource_module, "ResourceModuleImageSelection",
                                                ControlledSelection))
                selected = stack.enter_context(
                    producer.compiler_owned_source_producer_scope(producer.PROFILE, **kwargs))
                yield selected, kwargs, directory, selected_objects

    def controlled_graph(self, selected):
        """A full verified Core value at a controlled graph-call boundary, not a native result."""
        return {
            "schema": "hepta.hia.borrowed-workspace-internal-core.v1",
            "status": "VERIFIED_INTERNAL_UNPUBLISHED",
            "workspace_sha256": sha256(self.workspace_raw).hexdigest(),
            "linked_core_sha256": self.program.sha256, "module_order": [0],
            "entry_module_index": 0,
            "native_image_sha256": _decode(selected._owners_raw)[0]["image_sha256"],
            "function_names": [{"module_index": 0, "source_name": fn["name"],
                                "linked_name": fn["name"]} for fn in self.core["functions"]],
            "logical_entry_export_names": ["f0"], "core_scalar_exports": [],
            "core_scalar_export_eligibility_claimed": False,
            "external_borrowed_ABI_issued": False,
            "original_logical_entry_names_preserved": True,
            "whole_native_workspace_qualified": False, "production_activated": False,
        }

    def admission(self, selected):
        graph = self.controlled_graph(selected)
        return producer.CompilerWorkspaceAdmission(
            self.workspace_raw, self.provenance_raw, self.program.canonical_bytes,
            wire(graph), wire(selected.source_binding()))

    def payload(self, admission, selected):
        """Complete controlled receipt bytes; binary consumers are separately patched."""
        from hepta.hia_resource_module_native_v2 import INPUT_SCHEMA, public_entry_symbol
        module = self.workspace["modules"][0]
        graph = _decode(admission.graph_receipt_raw)
        exports = [{"local": "f0", "symbol": "f0"}]
        packet_json = wire({
            "schema": INPUT_SCHEMA, "imports": [], "exports": exports,
            "core": {"schema": self.core["schema"], "module": module["core"]["module"],
                     "functions": self.core["functions"], "exports": ["f0"]},
        })
        files = {
            "workspace.json": self.workspace_raw, "linked-core.json": self.program.canonical_bytes,
            "compiler-provenance.json": self.provenance_raw,
            "module-0.hepta": b"controlled full assembly representation\n",
            "module-0.packet.bin": b"controlled packet representation",
            "module-0.packet.json": packet_json, "module-0.o": b"controlled object representation",
            "linked.elf": b"controlled unexecuted image representation",
            "linked.resource.bin": b"controlled linked representation",
            "entry-abi.bin": b"\0" * 256,
        }
        abi = {
            "schema": "hepta.hia.resource-slot-entry.v2", "profile": policy.CODE_PROFILE,
            "parameters": list(policy.PARAMETERS), "returns": ["u32"],
            "effects": ["read", "write", "trap"], "logical_slot_bytes": 16,
            "descriptor_bytes": 256, "pointer_ownership_established": False,
            "memory_authority_required": policy.CODE_AUTHORITY,
            "image_sha256": sha256(files["linked.elf"]).hexdigest(),
            "descriptor_sha256": sha256(files["entry-abi.bin"]).hexdigest(), "object_index": 0,
        }
        row = {
            "module_index": 0, "module": module["core"]["module"], "imports": [], "exports": exports,
            "source_sha256": sha256(files["module-0.hepta"]).hexdigest(),
            "packet_sha256": sha256(files["module-0.packet.bin"]).hexdigest(),
            "object_path": "module-0.o", "object_bytes": len(files["module-0.o"]),
            "object_sha256": sha256(files["module-0.o"]).hexdigest(),
            "native_module_frontend_input": {
                "path": "module-0.packet.json", "bytes": len(packet_json),
                "sha256": sha256(packet_json).hexdigest(), "output_profile": "elf",
                "output_assembly_sha256": sha256(files["module-0.hepta"]).hexdigest(),
                "output_packet_sha256": sha256(files["module-0.packet.bin"]).hexdigest(),
            },
        }
        record = {
            "schema": "hepta.hia.resource-module-build.v2", "profile": policy.CODE_BUILD_PROFILE,
            "module_object_profile": policy.CODE_PROFILE, "kernel_policy": policy.CODE_KERNEL_POLICY,
            "status": "NATIVE_RESOURCE_MODULES_LINKED_UNEXECUTED",
            "logical_entry_source_name": "f0", "entry": "f0",
            "entry_symbol": public_entry_symbol("f0", policy.PARAMETERS, "u32", 14).decode(),
            "workspace_sha256": sha256(self.workspace_raw).hexdigest(),
            "core_sha256": self.program.sha256,
            "executable_sha256": sha256(files["linked.elf"]).hexdigest(),
            "memory_authority_requested": policy.CODE_AUTHORITY,
            "memory_authority_established_by_build": False,
            "resource_pointer_ownership_established": False, "target_executed": False,
            "source_manifest": _decode(selected._source_raw),
            "native_images": _decode(selected._owners_raw), "compiler_sha256": "9" * 64,
            "core_scope": "complete-internal-resource-core-without-scalar-exports",
            "host_JSON_Core_admission_module_slicing_and_filesystem_custody": True,
            "host_assembly_or_packet_rendering": False,
            "host_instruction_or_relocation_emission": False,
            "frontend_grants_semantic_admission": False,
            "mutation_semantics": "ordered-byte-stores-prefix-visible-on-trap",
            "os_entry_is_borrowed_C_ABI": False, "os_entry_action": "trap",
            "all_input_refinement_proved": False, "intraprocedural_backedges_admitted": True,
            "general_call_recursion_admitted": False,
            "checked_direct_self_tail_source_shape_admitted": True,
            "native_recursive_stack_growth_admitted": False,
            "allocation_or_returned_loan_admitted": False,
            "general_Core_or_selfhost_compiler_closed": False,
            "ordinary_SysV_ELF_object_compatibility": False,
            "default_MCP_or_compiler_activated": False,
            "entry_abi": abi, "native_graph_receipt": graph,
            "logical_entry_export_names": ["f0"], "modules": [row],
            "native_entries": {"graph": 1, "module_frontend": 1,
                               "module_object": 1, "resource_linker": 1},
        }
        for key, name in (("linked_payload", "linked.resource.bin"),
                          ("entry_descriptor", "entry-abi.bin")):
            record[key] = {"path": name, "bytes": len(files[name]),
                           "sha256": sha256(files[name]).hexdigest()}
        files["build.json"] = wire(record)
        files["compiler-owned-policy.json"] = wire(policy.make_policy_record(
            record, sha256(files["build.json"]).hexdigest(), self.provenance,
            sha256(self.provenance_raw).hexdigest()))
        return files, record, abi

    def test_actual_complete_fixed_constructor_and_registered_source_authority(self):
        provenance_raw, sources = producer.fixed_candidate(self.workspace_raw, entry="f0")
        self.assertEqual(provenance_raw, self.provenance_raw)
        self.assertEqual(_decode(sources), self.original_sources)
        self.assertIn("tests/test_hia_compiler_owned_source_producer.py", self.original_sources)
        self.assertIn("hepta/hia_compiler_owned_source_producer.py", self.original_sources)
        self.assertEqual(self.workspace["modules"][0]["exports"], ["f0"])
        self.assertEqual(len(self.workspace["modules"][0]["core"]["functions"]), 125)
        self.assertEqual(
            sha256((ROOT / producer.SELFHOST_PATH).read_bytes()).hexdigest(),
            policy.COMPILER_SOURCE_SHA256)
        self.assertEqual(producer.SELFHOST_PATH,
                         "tests/fixtures/hia_selfhost_original_afe63724.hepta")
        self.assertEqual(producer.ACTIVE_SELFHOST_PATH,
                         "examples/hia_bootstrap/selfhost.hepta")
        self.assertEqual(self.provenance["compiler_source_path"], producer.SELFHOST_PATH)
        self.assertEqual(self.provenance["compiler_origin_path"], producer.ACTIVE_SELFHOST_PATH)
        self.assertEqual(self.provenance["compiler_origin_revision"],
                         "1f42d962952a9ab76ac9d09be453d074e587b7fb")
        self.assertEqual(self.original_sources[producer.ACTIVE_SELFHOST_PATH],
                         sha256((ROOT / producer.ACTIVE_SELFHOST_PATH).read_bytes()).hexdigest())
        missing_fixture = dict(self.original_sources)
        missing_fixture.pop(producer.SELFHOST_PATH)
        with patch.object(source_authority, "current_sources", return_value=missing_fixture), \
                patch.object(compiler_fixture, "compiler_resource_workspace",
                             side_effect=AssertionError("constructor entered without fixture authority")):
            with self.assertRaisesRegex(ValueError, "original-f0 source authority"):
                producer.fixed_candidate(self.workspace_raw, entry="f0")
        with patch.object(compiler_fixture, "COMPILER_SOURCE", ROOT / producer.ACTIVE_SELFHOST_PATH), \
                patch.object(compiler_fixture, "compiler_resource_workspace",
                             side_effect=AssertionError("constructor entered through active-source alias")):
            with self.assertRaisesRegex(ValueError, "same explicit source export"):
                producer.fixed_candidate(self.workspace_raw, entry="f0")
        # Main29ce's changed compiler cannot be relabelled by the same profile.
        different = {**self.original_sources, producer.SELFHOST_PATH:
            "febb0febdf63ce77b03af05b3f7c2ad37548dcb15c7417f522cab22b5b2a00f5"}
        # Actual main29ce selfhost blob d22564984262efe1c0ce3fe8a3a2843bd4d5db7f:
        # 469104 bytes, read in full before this negative observation was fixed.
        with patch.object(source_authority, "current_sources", return_value=different), \
                patch("tools.hia_compiler_resource_workspace_v2.compiler_resource_workspace",
                      side_effect=AssertionError("constructor entered after wrong source")):
            with self.assertRaisesRegex(ValueError, "original-f0 source authority"):
                producer.fixed_candidate(self.workspace_raw, entry="f0")

    def test_actual_owner_file_capture_and_description_without_native_entries(self):
        # A changed original file also fails the scope's final custody check.
        with self.assertRaisesRegex(ValueError, "owner file changed"):
            with self.selection() as (selected, kwargs, _directory, owner_objects), \
                    patch("hepta.hia_borrowed_modules._link_borrowed_internal_core",
                          side_effect=AssertionError("graph called by description")), \
                    patch("hepta.hia_compiler_owned_modules.build_compiler_workspace",
                          side_effect=AssertionError("builder called by description")):
                description = selected.description()
                self.assertEqual([row["role"] for row in description["native_images"]],
                                 list(producer.ROLES))
                self.assertEqual(len(owner_objects), 4)
                for name in ("evaluate_supported", "adopt_supported", "rollback_supported",
                             "live_resource_inputs_accepted", "target_executed",
                             "cold_qualification_inferred_from_manifest", "default_or_MCP_activated"):
                    self.assertIs(description[name], False)
                first = selected.backend_identity("a" * 64)
                self.assertNotEqual(first, selected.backend_identity("b" * 64))
                path = Path(kwargs["object_manifest"])
                path.write_bytes(path.read_bytes() + b" ")
                with self.assertRaisesRegex(ValueError, "owner file changed"):
                    selected.description()
                # No rewrite is treated as restoring the original stat identity.
        self.assertIsNone(producer.selected_compiler_owned_source_producer())

    def test_manifest_roles_and_ambient_selection_refuse_before_mapping(self):
        from hepta import hia_scalar_module_object_native as graph_module
        with patch.object(graph_module, "ModuleImageSelection",
                          side_effect=AssertionError("mapping before field refusal")):
            with self.assertRaises(ValueError):
                producer.CompilerOwnedSourceProducer(
                    "unselected", *("/missing", "1" * 64) * 4)
            with self.assertRaises(ValueError):
                with producer.compiler_owned_source_producer_scope(graph_manifest="/missing"):
                    self.fail("partial selection admitted")
            with patch.dict(os.environ, {"HEPTA_HIA_SOURCE_CONTROL_MANIFEST": ""}):
                with self.assertRaisesRegex(ValueError, "exclusive explicit"):
                    producer.CompilerOwnedSourceProducer(
                        producer.PROFILE, *("/missing", "1" * 64) * 4)
        with self.selection() as (selected, kwargs, _directory, _objects):
            with patch.object(producer.threading, "get_ident", return_value=-1):
                with self.assertRaisesRegex(ValueError, "process/thread"):
                    selected.check_selection()
            bad = dict(kwargs)
            bad["object_manifest"] = kwargs["graph_manifest"]
            bad["object_manifest_sha256"] = kwargs["graph_manifest_sha256"]
            values = (producer.PROFILE, *(bad[name] for name in kwargs))
            with self.assertRaises(ValueError):
                producer._capture_owners(values)
            changed_sources = {**self.original_sources, "hepta/hia_compiler_owned_profile.py": "0" * 64}
            with patch.object(source_authority, "current_sources", return_value=changed_sources):
                with self.assertRaisesRegex(ValueError, "source or original"):
                    selected.check_selection()

    def test_scope_restores_original_context_after_body_exception(self):
        class BodyFailure(Exception):
            pass
        with self.assertRaises(BodyFailure):
            with self.selection() as (selected, _kwargs, _directory, _objects):
                self.assertIs(producer.selected_compiler_owned_source_producer(), selected)
                with self.assertRaises(ValueError):
                    with producer.compiler_owned_source_producer_scope():
                        self.fail("nested selected scope was admitted")
                raise BodyFailure("keep original failure")
        self.assertIsNone(producer.selected_compiler_owned_source_producer())
        with producer.compiler_owned_source_producer_scope() as absent:
            self.assertIsNone(absent)

        from contextvars import copy_context
        from hepta import hia_program as programs
        from tools import hia_compiler_resource_workspace_v2 as constructor
        rebuilt = constructor.compiler_resource_workspace
        verified = programs.verify_program
        with self.selection() as (selected, _kwargs, _directory, _objects):
            with patch.object(constructor, "compiler_resource_workspace", wraps=rebuilt) as builds, \
                    patch.object(producer, "_sources", wraps=producer._sources) as sources:
                with producer.compiler_owned_source_request_scope(selected):
                    first = producer.fixed_candidate(self.workspace_raw, entry="f0")
                    self.assertEqual(producer.fixed_candidate(self.workspace_raw, entry="f0"), first)
                    self.assertEqual(builds.call_count, 1)
                    self.assertEqual(sources.call_count, 4)
                    with self.assertRaisesRegex(ValueError, "complete caller"):
                        producer.fixed_candidate(self.workspace_raw + b" ", entry="f0")
                    self.assertEqual(builds.call_count, 1)
                    # A new request in a copied context still starts empty.
                    def concurrent_request():
                        with producer.compiler_owned_source_request_scope(selected):
                            self.assertEqual(producer.fixed_candidate(
                                self.workspace_raw, entry="f0"), first)
                    copy_context().run(concurrent_request)
                    self.assertEqual(builds.call_count, 2)
                    error = BodyFailure("nested request failure")
                    with self.assertRaises(BodyFailure) as caught:
                        with producer.compiler_owned_source_request_scope(selected):
                            self.assertEqual(producer.fixed_candidate(
                                self.workspace_raw, entry="f0"), first)
                            failed_request = copy_context()
                            raise error
                    self.assertIs(caught.exception, error)
                    self.assertIsNone(failed_request.run(producer._request_values))
                    self.assertEqual(builds.call_count, 3)
                    self.assertEqual(producer.fixed_candidate(self.workspace_raw, entry="f0"), first)
                    self.assertEqual(builds.call_count, 3)
                    with patch.object(source_authority, "current_sources",
                                      return_value={**self.original_sources,
                                          producer.SELFHOST_PATH: "0" * 64}):
                        with self.assertRaisesRegex(ValueError, "original-f0 source authority"):
                            producer.fixed_candidate(self.workspace_raw, entry="f0")
                    self.assertEqual(builds.call_count, 3)
                    with patch.object(programs, "verify_program", wraps=verified) as verify:
                        one = producer._verify_core_for_request(self.program.canonical_bytes)
                        mutable = one.as_dict()
                        mutable["module"] = "caller-private-change"
                        two = producer._verify_core_for_request(self.program.canonical_bytes)
                        self.assertEqual(two.as_dict()["module"], self.core["module"])
                        self.assertIsNot(one, two)
                        self.assertEqual(verify.call_count, 1)
                        with self.assertRaises(ValueError):
                            producer._verify_core_for_request(b"{}")
                        self.assertEqual(verify.call_count, 2)
                    completed_request = copy_context()
                self.assertIsNone(producer._request_values())
                self.assertIsNone(completed_request.run(producer._request_values))
                # A saved context cannot use either value after its request exits.
                self.assertEqual(completed_request.run(
                    producer.fixed_candidate, self.workspace_raw, entry="f0"), first)
                self.assertEqual(builds.call_count, 4)
                with patch.object(programs, "verify_program", wraps=verified) as verify:
                    checked = completed_request.run(
                        producer._verify_core_for_request, self.program.canonical_bytes)
                    self.assertEqual(checked.canonical_bytes, self.program.canonical_bytes)
                    self.assertEqual(verify.call_count, 1)
                # A separate next call must rebuild despite equal caller bytes.
                with producer.compiler_owned_source_request_scope(selected):
                    self.assertEqual(producer.fixed_candidate(self.workspace_raw, entry="f0"), first)
                self.assertEqual(builds.call_count, 5)
                self.assertIsNone(producer._request_values())

    def test_complete_caller_and_fresh_admission_precede_public_builder(self):
        with self.selection() as (selected, _kwargs, _directory, _objects):
            graph = self.controlled_graph(selected)
            with patch("hepta.hia_borrowed_modules._link_borrowed_internal_core",
                       return_value=(self.program, graph)) as graph_call, \
                    patch("hepta.hia_compiler_owned_modules.build_compiler_workspace",
                          side_effect=AssertionError("byte builder entered")) as builder:
                with self.assertRaisesRegex(ValueError, "complete original"):
                    selected.admit_workspace(self.workspace_raw, entry="f1")
                graph_call.assert_not_called()
                with self.assertRaisesRegex(ValueError, "complete caller"):
                    selected.admit_workspace(self.workspace_raw + b" ", entry="f0")
                graph_call.assert_not_called()
                admission = selected.admit_workspace(self.workspace_raw, entry="f0")
                self.assertEqual(admission.provenance_raw, self.provenance_raw)
                self.assertEqual(admission.canonical_core, self.program.canonical_bytes)
                with self.assertRaisesRegex(ValueError, "fresh complete"):
                    selected.build_workspace(
                        self.workspace_raw, ROOT / "unused-source-control-output", entry="f0",
                        expected_admission=replace(admission, provenance_raw=admission.provenance_raw + b" "))
                builder.assert_not_called()

    def test_public_builder_exact_arguments_and_after_source_custody(self):
        with self.selection() as (selected, kwargs, directory, _objects):
            graph = self.controlled_graph(selected)
            expected = self.admission(selected)
            destination = directory / "new-build"
            def controlled_builder(output, **observed):
                self.assertFalse(producer.native_helpers_scope_active())
                self.assertEqual(output, destination)
                self.assertEqual(observed, {"memory_authority": policy.MEMORY_AUTHORITY, **kwargs})
                return output / "linked.elf"
            with patch("hepta.hia_borrowed_modules._link_borrowed_internal_core",
                       return_value=(self.program, graph)), \
                    patch("hepta.hia_compiler_owned_modules.build_compiler_workspace",
                          side_effect=controlled_builder) as builder, \
                    patch.object(producer.CompilerOwnedSourceProducer, "read_retained_build",
                                 return_value=({}, {})) as retained:
                result = selected.build_workspace(
                    self.workspace_raw, destination, entry="f0", expected_admission=expected)
                self.assertEqual(result, destination / "linked.elf")
                builder.assert_called_once()
                retained.assert_called_once_with(destination, expected_admission=expected)
            # The preceding controlled callback returned no real artifact. It
            # demonstrates dispatch only, never a successful native build.

    def test_complete_retained_originals_and_separate_policy_join(self):
        from hepta import hia_resource_module_native_v2 as representation
        with self.selection() as (selected, _kwargs, directory, _objects):
            admission = self.admission(selected)
            files, record, abi = self.payload(admission, selected)
            output = directory / "retained-source-controls"
            output.mkdir(mode=0o700)
            for name, raw in files.items():
                write_owned(output / name, raw)
            with patch.object(representation, "packet_assembly", return_value=files["module-0.hepta"]), \
                    patch.object(representation, "unpack_linked",
                                 return_value=(files["linked.elf"], files["entry-abi.bin"], abi)):
                actual, observed = selected.read_retained_build(output, expected_admission=admission)
                self.assertEqual(actual, files)
                self.assertEqual(observed, record)
                self.assertEqual(observed["memory_authority_requested"], policy.CODE_AUTHORITY)
                separate = _decode(actual["compiler-owned-policy.json"])
                self.assertEqual(separate["memory_authority_requested"], policy.MEMORY_AUTHORITY)
                self.assertFalse(separate["target_executed"])
                self.assertFalse(separate["memory_authority_established_by_build"])
                for name in ("workspace.json", "linked-core.json", "compiler-provenance.json"):
                    changed = dict(files)
                    changed[name] += b" "
                    with self.subTest(raw=name), self.assertRaises(ValueError):
                        producer._validate_retained(
                            changed, admission, _decode(selected._owners_raw), self.original_sources)
                changed = dict(files)
                altered = _decode(changed["compiler-owned-policy.json"])
                altered["target_executed"] = True
                changed["compiler-owned-policy.json"] = wire(altered)
                with self.assertRaisesRegex(ValueError, "closed compiler-owned policy"):
                    producer._validate_retained(
                        changed, admission, _decode(selected._owners_raw), self.original_sources)
                (output / "compiler-provenance.json").unlink()
                with self.assertRaisesRegex(ValueError, "all twelve"):
                    selected.read_retained_build(output, expected_admission=admission)


if __name__ == "__main__":
    unittest.main()
