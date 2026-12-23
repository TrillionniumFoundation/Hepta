"""Independent Core VM semantics and custody controls for the selected describe body.

Source controls execute the checked HIA program in the existing Core VM. They
are not native qualification. The separate native class requires a matching
source-complete cold report and uses the real worker stdin/stdout entry.
"""
from __future__ import annotations

from copy import deepcopy
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta.hia_agent_describe_native import (
    NativeAgentDescribe, SOURCE, SCHEMA, SELECTOR, REQUIRES, _facts,
    selected_agent_describe,
)
from hepta.hia_agent_store import AgentRejected, AgentStore, wire, decode_data
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_journal_native import buffer_sizes

ROOT = Path(__file__).resolve().parents[1]
RESOURCE_NAMES = (
    "tool_catalog", "schema_registry", "assembly_grammar", "core_language",
    "language_registry", "language_registry_guide", "module_interfaces_guide",
    "module_packages_guide", "scalar_cfg_optimization_guide",
    "resource_cfg_optimization_guide", "byte_bootstrap_guide",
    "self_hosting_core_guide", "self_hosting_core_support",
    "machine_validation_guide", "proof_contract_guide", "scalar_call_validation",
    "scalar_call_validation_guide", "scalar_call_execution_guide",
    "buffer_lifecycle_guide", "typed_scalar_modules_guide", "examples",
    "verification_examples", "diagnostics", "plan_schema", "machine_plan_guide",
    "macro_policy", "macro_policy_guide", "hosted_arm64_object_guide",
    "checked_release", "checked_release_objective", "hosted_arm64_object_proof_guide",
)


def service_fixture(root):
    """Real original artifact/profile/SQLite operations; fixed foreign facts."""
    store = AgentStore(root)
    resource = lambda name: store.json({"resource": name}, "discovery")
    service = SimpleNamespace(
        store=store,
        catalog_sha256=sha256((ROOT / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes()).hexdigest(),
        manifest=resource("manifest"),
        profiles={name: store.profile("test-" + name, {"profile": name})[0]
                  for name in ("backend", "artifact")},
        profile_artifacts={name: resource("profile-" + name)
                           for name in ("backend", "lowering", "target", "validation", "plan")},
        resources={name: resource(name) for name in RESOURCE_NAMES},
        hosted_scalar=None, checked=False, hosted_proof=False,
    )
    service._checked_execution = lambda: service.checked
    service._hosted_scalar_proof = lambda: service.hosted_proof
    return service


class VMDescribe(NativeAgentDescribe):
    """Test-only six-argument bridge to the actual independent Core interpreter."""
    def __init__(self, checked):
        self.checked = checked
        self.entry = next(fn for fn in checked.as_dict()["functions"] if fn["name"] == "f0")
        self.entries = 0

    def _observation_identity(self):
        return ("independent-core-vm-not-native", sha256(SOURCE.read_bytes()).hexdigest())

    def _checked_default_entry(self, source, size, output, output_size, scratch, scratch_size):
        from hepta.hia_program_runtime import _Machine, _Owner, _View
        raw = ctypes.string_at(source, size)
        owners = [_Owner(-1, bytearray(raw)), _Owner(-2, bytearray(output_size)),
                  _Owner(-3, bytearray(scratch_size))]
        machine = _Machine(self.checked, 12000000, 64 << 20, None, 256)
        status = machine.invoke(self.entry, [
            _View(owners[0], False), _View(owners[1], True), _View(owners[2], True)])[0]
        self.entries += 1
        if bytes(owners[0].data) != raw:
            raise AssertionError("Core VM wrote the read-only input")
        if 0 < status <= output_size:
            ctypes.memmove(output, bytes(owners[1].data[:status]), status)
        ctypes.memmove(scratch, bytes(owners[2].data), scratch_size)
        return status


class AgentDescribeSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from hepta.hia_agent_assembly import assemble_program
        cls.checked = assemble_program(SOURCE.read_bytes())

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-describe-source-")
        self.addCleanup(temporary.cleanup)
        self.service = service_fixture(Path(temporary.name) / "state")
        self.addCleanup(self.service.store.db.close)
        self.owner = VMDescribe(self.checked)

    def packet(self, arguments, *, phase=0):
        return {"phase": phase, "arguments": arguments, "environment": _facts(self.service),
                "language_profile": None, "language_artifact": None}

    def test_complete_author_reproduces_the_checked_in_program(self):
        from tools.generate_hia_agent_describe import render
        self.assertEqual(SOURCE.read_bytes(), render())
        self.assertEqual(self.checked.as_dict()["functions"][0]["name"], "f0")

    def test_complete_author_cli_runs_isolated_without_ambient_python_path(self):
        import subprocess
        import sys
        with tempfile.TemporaryDirectory(prefix="hia-describe-author-cli-") as tmp:
            run = subprocess.run([sys.executable, "-I", "-S", "-B",
                                  str(ROOT / "tools/generate_hia_agent_describe.py"), "--check"],
                                 cwd=tmp, capture_output=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr.decode(errors="replace"))
        self.assertEqual(run.stderr, b"")

    def test_checked_program_fits_original_native_compiler_record_limits(self):
        from tools.hia_selfhost_limits import MAX_FUNCTIONS, MAX_BLOCKS, MAX_INSTRUCTIONS
        self.assertEqual((MAX_FUNCTIONS, MAX_BLOCKS, MAX_INSTRUCTIONS), (128, 1536, 8192))
        functions = self.checked.as_dict()["functions"]
        blocks = [block for function in functions for block in function["blocks"]]
        # The native author's instruction() increments word112 for each op.
        # Its block parser consumes ret/jump/branch afterwards, outside that
        # loop. Terminators belong to the separate bounded block records.
        self.assertLessEqual(len(functions), MAX_FUNCTIONS)
        self.assertLessEqual(len(blocks), MAX_BLOCKS)
        self.assertLessEqual(sum(len(block["ops"]) for block in blocks), MAX_INSTRUCTIONS)
        self.assertLessEqual(max(len(function["blocks"]) for function in functions), 256)
        self.assertLessEqual(len(SOURCE.read_bytes()), 1 << 20)

    def test_language_matcher_keeps_every_prefix_byte_and_the_closed_version_domain(self):
        import ast
        from hepta.hia_program_runtime import _Machine, _Owner, _View
        from tools.generate_hia_agent_describe import source_program
        names = [node.name for node in ast.parse(source_program()).body]
        position = names.index("language_code")
        entry = self.checked.as_dict()["functions"][position]
        self.assertEqual(entry["name"], "f" + str(position))
        accepted = [(("hepta.hia.program.v" + str(i)).encode(), i) for i in range(1, 10)]
        original = b"hepta.hia.program.v8"
        rejected = [b"", b"hepta.hia.program.v", b"hepta.hia.program.v0",
                    b"hepta.hia.program.v10", b"hepta.hia.program.v08",
                    b"hepta.hia.program.v/", b"hepta.hia.program.v:",
                    b"hepta.hia.program.v8 ", b"hepta.hia.program.v8\0",
                    "hepta.hia.program.v８".encode()]
        for index in range(len(b"hepta.hia.program.v")):
            changed = bytearray(original); changed[index] ^= 1
            rejected.append(bytes(changed))
        for raw, expected in [*accepted, *((value, 0) for value in rejected)]:
            with self.subTest(raw=raw):
                before = b"pad" + raw + b"tail"
                owner = _Owner(-1, bytearray(before))
                machine = _Machine(self.checked, 100000, 1 << 20, None, 256)
                self.assertEqual(tuple(machine.invoke(entry, [_View(owner, True), 3, len(raw)])), (expected,))
                self.assertEqual(bytes(owner.data), before)

    def test_all_six_complete_sections_match_the_original_handler(self):
        for section in ("manifest", "language", "backend", "examples", "diagnostics", "plans"):
            with self.subTest(section=section):
                arguments = {"section": section, "observation_key": "describe/section/" + section}
                actual = self.owner.describe(self.service, arguments)
                expected = HIAAgentService._reference_hia_describe(self.service, arguments)
                self.assertEqual(wire(actual), wire(expected))
        self.assertEqual(self.owner.entries, 12)

    def test_all_nine_language_selections_and_default_are_actual_HIA_decisions(self):
        for version in range(1, 10):
            arguments = {"section": "manifest", "language_schema": "hepta.hia.program.v" + str(version)}
            with self.subTest(version=version):
                instruction = self.owner._run(wire(self.packet(arguments)))
                self.assertEqual(instruction, {"language_schema": arguments["language_schema"]})
        self.assertEqual(self.owner._run(wire(self.packet({"section": "manifest"}))),
                         {"language_schema": "hepta.hia.program.v8"})

    def test_language_argument_domain_preserves_original_foreign_semantics(self):
        from hepta.hia_agent_contract import validate
        from hepta.hia_opcodes import OpcodeRejected, opcode_catalog
        schema = next(tool["inputSchema"] for tool in json.loads(
            (ROOT / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes())["tools"]
            if tool["name"] == "hia_describe")
        for language in (None, *("hepta.hia.program.v" + str(i) for i in range(1, 10))):
            arguments = {"section": "manifest"}
            if language is not None:
                arguments["language_schema"] = language
            validate(arguments, schema)
            with self.subTest(valid_language=language):
                before = self.owner.entries
                expected = HIAAgentService._reference_hia_describe(self.service, arguments)
                actual = self.owner.describe(self.service, arguments)
                self.assertEqual(wire(actual), wire(expected))
                self.assertEqual(self.owner.entries, before + 2)
        for language in ("unknown", "hepta.hia.program.v0", "hepta.hia.program.v10",
                         "hepta.hia.program.v8 ", "未知", "🙂", "x\0y", "🙂" * 128):
            arguments = {"section": "manifest", "language_schema": language}
            validate(arguments, schema)
            with self.subTest(unknown_language=language):
                instruction = self.owner._run(wire(self.packet(arguments)))
                self.assertEqual(instruction, {"language_schema": language})
                with patch.object(self.service.store, "profile",
                                  side_effect=AssertionError("unknown language wrote a profile")):
                    with self.assertRaises(OpcodeRejected) as original:
                        HIAAgentService._reference_hia_describe(self.service, arguments)
                    before = self.owner.entries
                    with patch("hepta.hia_opcodes.opcode_catalog", wraps=opcode_catalog) as foreign:
                        with self.assertRaises(OpcodeRejected) as selected:
                            self.owner.describe(self.service, arguments)
                    foreign.assert_called_once_with(language)
                    self.assertEqual(self.owner.entries, before + 1)
                self.assertEqual((selected.exception.code, str(selected.exception)),
                                 (original.exception.code, str(original.exception)))
        for language in ("", None, False, 8, [], {}, "x" * 129):
            arguments = {"section": "manifest", "language_schema": language}
            before = self.owner.entries
            failures = []
            with self.subTest(schema_rejected_language=language):
                with patch("hepta.hia_opcodes.opcode_catalog",
                           side_effect=AssertionError("invalid argument entered foreign owner")):
                    for handler in (lambda: HIAAgentService._reference_hia_describe(self.service, arguments),
                                    lambda: self.owner.describe(self.service, arguments)):
                        with self.assertRaises(AgentRejected) as refused:
                            validate(arguments, schema)
                            handler()
                        failures.append((refused.exception.code, str(refused.exception),
                                         refused.exception.retry_action))
                self.assertEqual(failures[0], failures[1])
                self.assertEqual(self.owner.entries, before)

    def test_selected_profile_resource_extensions_match_the_original_order(self):
        self.service.hosted_scalar = object()
        self.service.checked = True
        self.service.hosted_proof = True
        self.service.profile_artifacts["validation_scalar_calls"] = self.service.store.json(
            {"profile": "scalar-calls"}, "discovery")
        for section in ("backend", "examples", "plans"):
            with self.subTest(section=section):
                arguments = {"section": section, "backend_profile": self.service.profiles["backend"]["id"]}
                self.assertEqual(
                    wire(self.owner.describe(self.service, arguments)),
                    wire(HIAAgentService._reference_hia_describe(self.service, arguments)))

    def test_cursor_and_backend_refusals_preserve_error_and_foreign_call_order(self):
        cases = (
            {"section": "manifest", "cursor": "past-the-only-page"},
            {"section": "backend", "backend_profile": "unavailable"},
            {"section": "backend", "backend_profile": "hia.scalar-module-slots.v1-linux-x86_64"},
        )
        for arguments in cases:
            with self.subTest(arguments=arguments):
                with self.assertRaises(AgentRejected) as old:
                    HIAAgentService._reference_hia_describe(self.service, arguments)
                with patch.object(self.service.store, "profile",
                                  side_effect=AssertionError("rejected discovery wrote a profile")):
                    with self.assertRaises(AgentRejected) as new:
                        self.owner.describe(self.service, arguments)
                self.assertEqual((new.exception.code, str(new.exception), new.exception.retry_action),
                                 (old.exception.code, str(old.exception), old.exception.retry_action))

    def test_wrong_catalog_and_foreign_profile_binding_refuse_in_HIA(self):
        from hepta.hia_opcodes import opcode_catalog
        packet = self.packet({"section": "manifest"}, phase=1)
        profile, artifact = self.service.store.profile("hepta.hia.program.v8",
                                                       opcode_catalog("hepta.hia.program.v8"))
        packet.update(language_profile=profile, language_artifact=artifact)
        cases = []
        wrong = deepcopy(packet); wrong["environment"]["catalog_sha256"] = "0" * 64; cases.append(wrong)
        wrong = deepcopy(packet); wrong["language_profile"]["id"] = "hepta.hia.program.v7"; cases.append(wrong)
        wrong = deepcopy(packet); wrong["language_artifact"]["sha256"] = "0" * 64; cases.append(wrong)
        wrong = deepcopy(packet); wrong["language_profile"]["extra"] = True; cases.append(wrong)
        for unknown in ("unknown", "未知"):
            wrong = deepcopy(packet)
            wrong["arguments"]["language_schema"] = unknown
            wrong["language_profile"]["id"] = unknown
            cases.append(wrong)
        wrong = deepcopy(packet); wrong["environment"]["checked_execution"] = 1; cases.append(wrong)
        for value in cases:
            with self.subTest(value=value):
                result = self.owner._run(wire(value))
                self.assertEqual(result["native_error"]["code"], "E_HIA_DESCRIBE_NATIVE_CUSTODY")

    def test_exact_phase_fields_and_duplicate_input_keys_fail_closed(self):
        packet = self.packet({"section": "manifest"})
        for change in ("extra", "missing", "phase", "key"):
            wrong = deepcopy(packet)
            if change == "extra": wrong["extra"] = 1
            elif change == "missing": del wrong["language_profile"]
            elif change == "phase": wrong["phase"] = 2
            else: wrong["arguments"]["observation_key"] = 1
            with self.subTest(change=change):
                self.assertEqual(self.owner._run(wire(wrong))["native_error"]["code"],
                                 "E_HIA_DESCRIBE_NATIVE_CUSTODY")
        duplicate = b'{"phase":0,' + wire(packet)[1:]
        with self.assertRaisesRegex(AgentRejected, "full-width"):
            self.owner._run(duplicate)


class AgentDescribeCustodyTests(unittest.TestCase):
    def setUp(self):
        clean = {key: value for key, value in os.environ.items()
                 if not (key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST"))}
        environment = patch.dict(os.environ, clean, clear=True)
        environment.start()
        self.addCleanup(environment.stop)

    def test_unselected_path_does_not_admit_or_map_an_image(self):
        with patch("hepta.hia_agent_describe_native._installed_json_image",
                   side_effect=AssertionError("default mapped a describe image")):
            self.assertIsNone(selected_agent_describe())

    def test_required_owners_are_checked_before_any_describe_image_mapping(self):
        for missing in (SELECTOR, *REQUIRES):
            values = {key: "/explicit/" + key for key in (SELECTOR, *REQUIRES)}
            values[missing] = ""
            with self.subTest(missing=missing), patch.dict(os.environ, values):
                with patch("hepta.hia_agent_describe_native._installed_json_image",
                           side_effect=AssertionError("incomplete selection mapped an image")):
                    with self.assertRaisesRegex(ValueError, "request, report and journal"):
                        selected_agent_describe()

    def test_incomplete_native_helper_dependencies_refuse_before_import_or_mapping(self):
        from hepta import hia_native_helpers as authority
        for provided in ((), (REQUIRES[0],), (REQUIRES[2],)):
            with self.subTest(provided=provided), tempfile.TemporaryDirectory(prefix="hia-describe-deps-") as tmp:
                bundle = Path(tmp) / "bundle.json"
                bundle.write_bytes(wire({
                    "schema": authority.SCHEMA, "target": authority.TARGET, "abi": authority.ABI,
                    "helpers": [{"selector": key, "manifest_path": "not-loaded.json", "manifest_sha256": "a" * 64}
                                for key in (SELECTOR, *provided)]}))
                with patch.object(authority.importlib, "import_module",
                                  side_effect=AssertionError("incomplete dependency imported a factory")):
                    with self.assertRaisesRegex(ValueError, "native describe requires"):
                        authority.NativeHelpersBinding(str(bundle), sha256(bundle.read_bytes()).hexdigest())

    def fake(self, payload, returned=None, corrupt=None):
        native = object.__new__(NativeAgentDescribe)
        def entry(source, size, output, output_size, scratch, scratch_size):
            ctypes.memmove(output, payload, len(payload))
            if corrupt == "source": ctypes.memset(source, 1, 1)
            elif corrupt == "output": ctypes.memset(ctypes.addressof(output) + output_size, 1, 1)
            elif corrupt == "scratch": ctypes.memset(ctypes.addressof(scratch) + scratch_size, 1, 1)
            return len(payload) if returned is None else returned
        native._checked_default_entry = entry
        return native

    def test_full_width_status_and_all_three_extent_canaries_are_enforced(self):
        for returned in (True, 0, -1, 1 << 32, (1 << 32) + 2, (1 << 64) - 1):
            with self.subTest(returned=returned), self.assertRaises(AgentRejected):
                self.fake(b"{}", returned=returned)._run(b"{}")
        for corrupt in ("source", "output", "scratch"):
            with self.subTest(corrupt=corrupt), self.assertRaisesRegex(AgentRejected, "extent"):
                self.fake(b"{}", corrupt=corrupt)._run(b"{}")

    def test_noncanonical_and_duplicate_result_bytes_are_not_accepted(self):
        for raw in (b'{ "x":1}', b'{"x":1,"x":2}', b'[]', b"null", b'{"x":NaN}', b'{"x":"\xff"}'):
            with self.subTest(raw=raw), self.assertRaises((AgentRejected, RuntimeError, ValueError)):
                self.fake(raw)._run(b"{}")

    def test_unknown_native_error_codes_cannot_cross_the_adapter(self):
        from hepta.hia_agent_describe_native import _native_error
        for error in (
                {"code": "E_UNKNOWN", "message": "x", "retry_action": "stop"},
                {"code": "E_HIA_CURSOR", "message": "x", "retry_action": "retry"},
                {"code": "E_HIA_CURSOR", "message": "", "retry_action": "correct_input"}):
            with self.subTest(error=error), self.assertRaisesRegex(AgentRejected, "error transport"):
                _native_error({"native_error": error})

    def test_foreign_profile_result_does_not_authorize_changed_original_facts(self):
        for kind in ("arguments", "resources", "profiles", "store", "db", "identity"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory(prefix="hia-describe-custody-") as tmp:
                service = service_fixture(Path(tmp) / "state")
                original_store, original_db = service.store, service.store.db
                self.addCleanup(original_db.close)
                arguments = {"section": "manifest"}
                native = object.__new__(NativeAgentDescribe)
                identity = ["original"]
                native._observation_identity = lambda: tuple(identity)
                calls = []
                def run(raw):
                    calls.append(raw)
                    if len(calls) != 1: raise AssertionError("changed facts entered the second native phase")
                    return {"language_schema": "hepta.hia.program.v8"}
                native._run = run
                profile = original_store.profile
                def foreign(identifier, value):
                    result = profile(identifier, value)
                    if kind == "arguments": arguments["section"] = "plans"
                    elif kind == "resources": service.resources["tool_catalog"] = service.manifest
                    elif kind == "profiles": service.profiles = deepcopy(service.profiles)
                    elif kind == "store": service.store = SimpleNamespace(db=original_db)
                    elif kind == "db": service.store.db = object()
                    else: identity[:] = ["changed"]
                    return result
                with patch.object(original_store, "profile", side_effect=foreign):
                    with self.assertRaisesRegex(AgentRejected, "original service"):
                        native.describe(service, arguments)
                original_store.db = original_db
                self.assertEqual(len(calls), 1)

    def test_issued_profile_bytes_stay_immutable_through_the_result_entry(self):
        for changed in (0, 1):
            with self.subTest(changed=changed), tempfile.TemporaryDirectory(prefix="hia-describe-issued-") as tmp:
                service = service_fixture(Path(tmp) / "state")
                self.addCleanup(service.store.db.close)
                arguments = {"section": "manifest"}
                native = object.__new__(NativeAgentDescribe)
                native._observation_identity = lambda: ("same-owned-image",)
                captured = []
                profile = service.store.profile
                def foreign(identifier, value):
                    result = profile(identifier, value)
                    captured[:] = result
                    return result
                calls = []
                def run(raw):
                    calls.append(raw)
                    if len(calls) == 1:
                        return {"language_schema": "hepta.hia.program.v8"}
                    captured[changed]["sha256"] = "0" * 64
                    return {"complete": True}
                native._run = run
                with patch.object(service.store, "profile", side_effect=foreign):
                    with self.assertRaisesRegex(AgentRejected, "issued profile"):
                        native.describe(service, arguments)
                self.assertEqual(len(calls), 2)

    def test_selected_service_failure_never_calls_the_reference_handler(self):
        owner = SimpleNamespace(describe=lambda *_: (_ for _ in ()).throw(
            AgentRejected("E_HIA_DESCRIBE_NATIVE_CUSTODY", "selected refusal")))
        service = SimpleNamespace(_agent_describe=owner,
                                  _reference_hia_describe=lambda *_: (_ for _ in ()).throw(
                                      AssertionError("selected failure fell back")))
        with patch("hepta.hia_agent_describe_native.selected_agent_describe", return_value=owner):
            with self.assertRaisesRegex(AgentRejected, "selected refusal"):
                HIAAgentService._hia_describe(service, {"section": "manifest"})
        with patch("hepta.hia_agent_describe_native.selected_agent_describe", return_value=object()):
            with self.assertRaisesRegex(AgentRejected, "owner changed"):
                HIAAgentService._hia_describe(service, {"section": "manifest"})

    def test_native_stdio_cases_use_the_actual_closed_tool_argument_schema(self):
        from tests.test_hia_agent_describe_worker_native import checked_describe_arguments
        for section in ("manifest", "language", "backend", "examples", "diagnostics", "plans"):
            arguments = {"section": section, "observation_key": "native-describe/" + section}
            self.assertEqual(checked_describe_arguments(arguments), arguments)
        for arguments in (
                {"section": "backend", "cursor": "no-next-page"},
                {"section": "backend", "backend_profile": "unavailable"},
                {"section": "backend", "backend_profile": "hia.scalar-module-slots.v1-linux-x86_64"},
                {"section": "language", "language_schema": "hepta.hia.program.v9"}):
            self.assertEqual(checked_describe_arguments(arguments), arguments)
        for arguments in (
                {"section": "manifest", "catalog_sha256": "a" * 64},
                {}, {"section": "manifest", "cursor": None},
                {"section": "unknown"}, {"section": "manifest", "observation_key": "has space"},
                {"section": "manifest", "unexpected": True}):
            with self.subTest(arguments=arguments), self.assertRaises(AgentRejected):
                checked_describe_arguments(arguments)

    def test_native_stdio_catalog_refusal_uses_original_correlated_worker_envelope(self):
        from tests.test_hia_agent_describe_worker_native import AgentDescribeNativeTests
        from hepta.hia_agent_worker import _reference_admission
        catalog = sha256((ROOT / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes()).hexdigest()
        case = AgentDescribeNativeTests("test_original_cursor_profile_and_catalog_refusals_remain_distinct")
        case.pins = {"catalog_sha256": catalog}
        arguments = {"section": "backend", "observation_key": "native-describe/refusal/catalog"}
        original = case.envelope(arguments)
        stale = case.envelope(arguments, envelope_catalog="0" * 64)
        self.assertEqual(original["arguments"], arguments)
        self.assertEqual(stale["arguments"], arguments)
        self.assertNotIn("catalog_sha256", stale["arguments"])
        self.assertNotEqual(original["request_sha256"], stale["request_sha256"])
        assigned = []
        self.assertEqual(_reference_admission(wire(original), {"catalog_sha256": catalog},
                                              assigned.append), original)
        self.assertEqual(assigned, [original])
        assigned = []
        with self.assertRaises(AgentRejected) as refused:
            _reference_admission(wire(stale), {"catalog_sha256": catalog}, assigned.append)
        self.assertEqual(refused.exception.code, "E_HIA_CATALOG_STALE")
        self.assertEqual(assigned, [stale])

    def test_unqualified_cold_refuses_before_creating_any_build_output(self):
        from tools.build_hia_json_preflight import build
        with tempfile.TemporaryDirectory(prefix="hia-describe-invalid-cold-") as tmp:
            root = Path(tmp); compiler = root / "compiler.bin"; cold = root / "cold.json"
            compiler.write_bytes(b"unqualified"); cold.write_bytes(b"{}"); output = root / "output"
            with patch("tools.qualify_hia_selfhost.compile_stage",
                       side_effect=AssertionError("unqualified cold launched a compiler")):
                with self.assertRaisesRegex(ValueError, "completed matching native cold"):
                    build(output, compiler, cold, candidate="agent-describe")
            self.assertFalse(output.exists())
