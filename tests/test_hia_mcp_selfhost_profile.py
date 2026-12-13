"""Execute current HIA config, durable preparation and producer result binding.

The retained c379 fixtures keep their original interface. Native component
execution does not by itself qualify the complete native Worker.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
import unittest

from hepta.hia_agent_assembly import assemble_program
from tests.test_hia_elf_linker import reference
from tests.test_hia_mcp_bridge_environment import Compiled as BridgeCompiled, Fixture, Pairs, authors, canonical, get
from tests.test_hia_mcp_service_environment import Compiled as ConfigCompiled, fixture, load_author, wire
from tests.test_hia_mcp_terminal_native import envelope, frame, transition_frame
from tools import generate_hia_mcp_service_config as config
from tools import generate_hia_mcp_terminal as terminal

ROOT = Path(__file__).resolve().parents[1]
SELECTORS = ("selfhost_compiler_manifest", "selfhost_compiler_sha256",
             "selfhost_delivery_profile", "selfhost_execution_profile")
MANIFEST, PIN, DELIVERY, EXECUTION = SELECTORS
SHARED = "selfhost-scalar-shared-v1"
LEAF = "selfhost-scalar-leaf-v1"
SHARED_EXECUTION = "selfhost-scalar-shared-execution-v1"
LEAF_EXECUTION = "selfhost-scalar-leaf-execution-v1"
METHODS = {SHARED: "independent_selfhost_scalar_shared_validation",
           LEAF: "independent_selfhost_scalar_leaf_validation"}


def selection(delivery=None, execution=None):
    value = {MANIFEST: "/srv/hia/install/compiler-manifest.json", PIN: "d" * 64}
    if delivery is not None:
        value[DELIVERY] = delivery
    if execution is not None:
        value[EXECUTION] = execution
    return value


def selected_config(delivery=None, execution=None):
    value = fixture()
    value["configuration"]["hia_worker"].update(selection(delivery, execution))
    return value


def malformed_selections():
    values = []
    for field in (MANIFEST, PIN):
        for absent in ("missing", "null"):
            row = selection()
            if absent == "missing":
                del row[field]
            else:
                row[field] = None
            values.append((field + "-" + absent, row))
    for digest in ("", "d" * 63, "d" * 65, "D" * 64, "g" * 64, 7, True, [], {}):
        values.append(("digest-" + repr(digest), {**selection(), PIN: digest}))
    for path in ("relative", "/srv/hia/install/../compiler.json", "/srv/hia/./compiler.json", "", 7, True):
        values.append(("manifest-" + repr(path), {**selection(), MANIFEST: path}))
    for field in (DELIVERY, EXECUTION):
        for profile in ("", "shared", "SELFHOST-SCALAR-SHARED-V1", SHARED + " ", 1, False, [], {}):
            values.append((field + "-" + repr(profile), {**selection(SHARED), field: profile}))
    values += [
        ("delivery-without-pins", {DELIVERY: SHARED}),
        ("execution-without-pins", {DELIVERY: SHARED, EXECUTION: SHARED_EXECUTION}),
        ("execution-without-delivery", selection(execution=SHARED_EXECUTION)),
        ("null-delivery-with-execution", {**selection(execution=SHARED_EXECUTION), DELIVERY: None}),
        ("shared-leaf-execution", selection(SHARED, LEAF_EXECUTION)),
        ("leaf-shared-execution", selection(LEAF, SHARED_EXECUTION)),
    ]
    return values


class ConfigurationCases:
    def test_normal_runtime_configuration_previously_refused_is_admitted(self):
        value = selected_config(SHARED, SHARED_EXECUTION)
        old, raw = self.old_config.call(value)
        self.assertGreater(old, config.OUTPUT_BYTES)
        self.assertEqual(raw, b"")
        count, raw = self.run_config(wire(value))
        self.assertGreater(count, 0)
        self.assertLessEqual(count, config.OUTPUT_BYTES)
        selected = json.loads(raw)["profile"]
        self.assertEqual({key: selected[key] for key in SELECTORS}, selection(SHARED, SHARED_EXECUTION))

    def test_all_admitted_optional_combinations_preserve_the_selected_values(self):
        for delivery, execution in ((None, None), (SHARED, None), (LEAF, None),
                                    (SHARED, SHARED_EXECUTION), (LEAF, LEAF_EXECUTION)):
            with self.subTest(delivery=delivery, execution=execution):
                value = selected_config(delivery, execution)
                count, raw = self.run_config(wire(value))
                self.assertLessEqual(count, config.OUTPUT_BYTES)
                selected = json.loads(raw)["profile"]
                self.assertEqual({key: selected[key] for key in SELECTORS if key in selected},
                                 selection(delivery, execution))

    def test_absence_and_optional_nulls_leave_the_original_wire_unchanged(self):
        base = fixture()
        absent = self.run_config(wire(base))
        self.assertEqual(absent, self.old_config.call(base))
        base["configuration"]["hia_worker"].update(dict.fromkeys(SELECTORS))
        self.assertEqual(self.run_config(wire(base)), absent)
        base = selected_config()
        selected = self.run_config(wire(base))
        base["configuration"]["hia_worker"].update({DELIVERY: None, EXECUTION: None})
        self.assertEqual(self.run_config(wire(base)), selected)

    def test_bad_pairs_hashes_and_profiles_are_refused(self):
        for name, changed in malformed_selections():
            with self.subTest(case=name):
                value = fixture()
                value["configuration"]["hia_worker"].update(changed)
                count, raw = self.run_config(wire(value))
                self.assertGreater(count, config.OUTPUT_BYTES)
                self.assertEqual(raw, b"")

    def test_manifest_read_state_protected_and_component_boundaries(self):
        for path in ("/unreadable/compiler.json", "/srv/hia/state/compiler.json",
                     "/srv/hia/state", "/srv/hia-sibling/compiler.json"):
            value = selected_config()
            value["configuration"]["hia_worker"][MANIFEST] = path
            with self.subTest(path=path):
                self.assertGreater(self.run_config(wire(value))[0], config.OUTPUT_BYTES)
        value = selected_config()
        host = value["configuration"]["hosts"]["worker"]
        host.update(execution_mode="isolated", allow_job_network=False,
                    protected_path_prefixes=["/srv/hia/install/compiler-manifest.json"])
        self.assertGreater(self.run_config(wire(value))[0], config.OUTPUT_BYTES)
        value = selected_config()
        value["configuration"]["hia_worker"][MANIFEST] = "/srv/hia/state-other/compiler.json"
        self.assertLessEqual(self.run_config(wire(value))[0], config.OUTPUT_BYTES)

    def test_unknown_fields_and_duplicate_escaped_selectors_still_refuse(self):
        value = selected_config(SHARED, SHARED_EXECUTION)
        for key in ("selfhost_profile", "selfhost_compiler", "selfhost_compiler_sha257", "ignored"):
            changed = copy.deepcopy(value)
            changed["configuration"]["hia_worker"][key] = None
            with self.subTest(key=key):
                self.assertGreater(self.run_config(wire(changed))[0], config.OUTPUT_BYTES)
        raw = wire(value)
        for key in SELECTORS:
            exact = json.dumps(key).encode() + b":" + json.dumps(value["configuration"]["hia_worker"][key]).encode()
            self.assertEqual(raw.count(exact), 1)
            escaped = b'"\\u0073' + key[1:].encode() + b'":null'
            for duplicate in (exact, escaped):
                with self.subTest(key=key, duplicate=duplicate):
                    result, output = self.run_config(raw.replace(exact, exact + b"," + duplicate))
                    self.assertGreater(result, config.OUTPUT_BYTES)
                    self.assertEqual(output, b"")


class McpSelfhostConfigurationSourceTests(ConfigurationCases, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        old = load_author("retained_selfhost_config", ROOT / "tests/fixtures/hia_mcp_environment_c379/tools/generate_hia_mcp_service_config.py")
        cls.old_config = ConfigCompiled(old)
        cls.current_config = ConfigCompiled(config)
        if (ROOT / config.SOURCE).read_text() != cls.current_config.assembly:
            raise AssertionError("current HIA configuration source differs")

    def run_config(self, raw):
        return self.current_config.raw(raw)


class McpSelfhostOwnerSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.common, author, _ = authors(ROOT)
        cls.provider = BridgeCompiled(author, "mcp_job_bridge_provider")
        if (ROOT / "examples/hia_bootstrap/mcp_job_bridge_provider.hepta").read_text() != cls.provider.assembly:
            raise AssertionError("current HIA provider source differs")

    def owner(self, selected):
        owner = Fixture(self.common)
        owner.profile.update(selected)
        return owner

    def test_selected_flags_are_real_worker_arguments_in_the_durable_binding(self):
        for delivery, execution in ((None, None), (SHARED, None), (LEAF, None),
                                    (SHARED, SHARED_EXECUTION), (LEAF, LEAF_EXECUTION)):
            with self.subTest(delivery=delivery, execution=execution):
                selected = selection(delivery, execution)
                owner = self.owner(selected)
                self.assertEqual(owner.admission(self.provider), 1)
                binding = json.loads(owner.binding(self.provider))
                args = binding["args"]
                self.assertEqual(args[-1], "--request-json-stdin")
                for field in SELECTORS:
                    flag = "--" + field.replace("_", "-")
                    self.assertEqual(args.count(flag), int(field in selected))
                    if field in selected:
                        self.assertEqual(args[args.index(flag) + 1], selected[field])
                self.assertEqual(binding["executable"], owner.profile["python_executable"])
                self.assertEqual(binding["cwd"], owner.profile["working_directory"])

    def test_pair_profile_and_hash_mutations_are_refused_by_the_owner(self):
        for name, value in malformed_selections():
            with self.subTest(case=name):
                owner = self.owner(value)
                self.assertEqual(owner.admission(self.provider), 0)

    def test_duplicate_selectors_refuse_in_the_last_key_wins_bridge_decoder_domain(self):
        for field in SELECTORS:
            for duplicate in (None, selection(SHARED, SHARED_EXECUTION)[field]):
                owner = self.owner(selection(SHARED, SHARED_EXECUTION))
                values = Pairs([*owner.profile.items(), (field, duplicate)])
                with self.subTest(field=field, duplicate=duplicate):
                    self.assertEqual(owner.admission(self.provider, values), 0)

    def test_absent_and_null_selection_keep_the_same_process_identity(self):
        absent = self.owner({})
        nulls = self.owner(dict.fromkeys(SELECTORS))
        self.assertEqual(absent.admission(self.provider), 1)
        self.assertEqual(nulls.admission(self.provider), 1)
        self.assertEqual(absent.binding(self.provider), nulls.binding(self.provider))

    def test_every_selected_value_is_bound_in_the_prepared_terminal_envelope(self):
        owner = self.owner(selection(SHARED, SHARED_EXECUTION))
        self.assertEqual(owner.admission(self.provider), 1)
        for field, value in (("arguments", b"{}"), ("tool", b'"hia_emit"'),
                             ("profile_digest", b"1" * 64), ("request_digest", b"2" * 64)):
            owner.slot(field, value)
        self.provider.call(owner.w, "expected")
        slot = self.common.SLOT["expected"]
        raw = bytes(owner.w[get(owner.w, slot):get(owner.w, slot) + get(owner.w, slot + 8)])
        value = json.loads(raw)
        self.assertEqual({key: value[key] for key in SELECTORS}, selection(SHARED, SHARED_EXECUTION))


def emission_frame(selected):
    asset = {"id": "candidate", "sha256": "a" * 64, "uri": "hia://artifacts/candidate"}
    backend = {"id": "backend", "sha256": "b" * 64}
    delivery = selected.get(DELIVERY)
    args = {"candidate": asset, "backend_profile": backend,
            "output_kind": "shared" if delivery else "object",
            "codegen": {"kind": "explicit_scalar_leaf" if delivery == LEAF else "canonical"}}
    result = {"candidate": asset, "backend_profile": backend,
              "codegen_backend": "hia-selfhost" if MANIFEST in selected else "hia-direct",
              "linker_used": bool(delivery)}
    if delivery:
        result[DELIVERY] = delivery
    response = canonical({"status": "completed", "result": result})
    expected, report, code = frame(tool="hia_emit", arguments=args, outcome=response)
    expected.update(selected)
    return expected, report, code


def verification_frame(selected, *, status="proved", method=None):
    artifact = {"id": "candidate", "sha256": "a" * 64, "uri": "hia://artifacts/candidate"}
    profile = {"id": "profile", "sha256": "b" * 64}
    subject = {"kind": "native_artifact", "backend_profile": profile,
               "native_artifact": artifact, "build_receipt": artifact}
    args = {"subject": subject, "candidate": artifact, "base_program": None,
            "context": profile, "validation_profile": profile, "claims": ["lowering_refinement"]}
    expected, _, code = frame(tool="hia_verify", arguments=args)
    installation = {key: expected[key] for key in
                    ("worker_sha256", "backend_sha256", "catalog_sha256", "native_helpers_sha256")}
    checker = {"installation": installation, "native_selection_sha256": expected["native_selection_sha256"],
               "method": method or METHODS.get(selected.get(DELIVERY), "independent_direct_validation")}
    scope = dict(subject, candidate=artifact, context=profile, base_core_sha256=None)
    check = {"claim": "lowering_refinement", "status": status, "subject": scope,
             "property": {"id": "lowering_refinement"}, "profile": profile, "validator": profile,
             "checker": checker}
    outcome = canonical({"status": "completed", "result": {"candidate": artifact, "subject": subject, "checks": [check]}})
    _, raw, _ = frame(tool="hia_verify", arguments=args, outcome=outcome)
    expected.update(selected)
    return expected, raw, code


class TerminalCases:
    def admit(self, packet):
        expected, report, code = packet
        count, output = self.run_terminal(envelope(expected, report, code))
        self.assertLess(count, 0xfffffff0)
        self.assertEqual(json.loads(output[:count]), json.loads(report)["response"])

    def refuse(self, packet):
        count, _ = self.run_terminal(envelope(*packet))
        self.assertGreaterEqual(count, 0xfffffff0)

    def test_direct_object_shared_and_leaf_emit_follow_the_selected_producer(self):
        for selected in ({}, selection(), selection(SHARED), selection(LEAF)):
            with self.subTest(selected=selected):
                self.admit(emission_frame(selected))

    def test_emit_cannot_change_backend_delivery_linker_or_codegen(self):
        for selected in ({}, selection(), selection(SHARED), selection(LEAF)):
            expected, raw, code = emission_frame(selected)
            for field, value in (("codegen_backend", "hia-direct" if selected else "hia-selfhost"),
                                 (DELIVERY, LEAF if selected.get(DELIVERY) != LEAF else SHARED),
                                 (DELIVERY, None)):
                report = json.loads(raw)
                report["response"]["result"][field] = value
                with self.subTest(selected=selected, field=field, value=value):
                    self.refuse((expected, canonical(report), code))
            if selected:
                for field, value in (("output_kind", "shared" if not selected.get(DELIVERY) else "object"),
                                     ("codegen", {"kind": "canonical" if selected.get(DELIVERY) == LEAF else "explicit_scalar_leaf"})):
                    changed = copy.deepcopy(expected)
                    changed["arguments"][field] = value
                    self.refuse((changed, raw, code))
                for linker in (None, 1, "true", not bool(selected.get(DELIVERY))):
                    report = json.loads(raw)
                    report["response"]["result"]["linker_used"] = linker
                    self.refuse((expected, canonical(report), code))

    def test_prepared_selection_remains_closed_and_pair_checked(self):
        expected, raw, code = emission_frame(selection(SHARED, SHARED_EXECUTION))
        for name, selected in malformed_selections():
            changed = {key: value for key, value in expected.items() if key not in SELECTORS}
            changed.update(selected)
            with self.subTest(case=name):
                self.refuse((changed, raw, code))
        self.refuse((dict(expected, unknown_selection=None), raw, code))

    def test_proof_method_must_match_shared_or_leaf_delivery(self):
        for selected in ({}, selection(), selection(SHARED), selection(LEAF)):
            self.admit(verification_frame(selected))
            for method in METHODS.values():
                if method != METHODS.get(selected.get(DELIVERY)):
                    self.refuse(verification_frame(selected, method=method))
            if selected.get(DELIVERY):
                self.refuse(verification_frame(selected, method="independent_direct_validation"))
                self.admit(verification_frame(selected, status="unknown", method="independent_direct_validation"))

    def test_evaluate_and_adopt_require_the_separate_execution_capability(self):
        for tool in ("hia_evaluate", "hia_adopt"):
            for delivery, execution in ((SHARED, SHARED_EXECUTION), (LEAF, LEAF_EXECUTION)):
                if tool == "hia_adopt":
                    expected, raw, code = transition_frame(tool)
                else:
                    artifact = {"id": "a", "sha256": "a" * 64, "uri": "hia://artifacts/a"}
                    args = {"baseline_artifact": artifact, "candidate_artifact": artifact}
                    expected, raw, code = frame(tool=tool, arguments=args,
                        outcome=canonical({"status": "completed", "result": args}))
                expected.update(selection(delivery, execution))
                report = json.loads(raw)
                report["response"]["result"][EXECUTION] = execution
                raw = canonical(report)
                self.admit((expected, raw, code))
                for wrong in (None, "", SHARED_EXECUTION if execution == LEAF_EXECUTION else LEAF_EXECUTION):
                    changed = copy.deepcopy(report)
                    changed["response"]["result"][EXECUTION] = wrong
                    self.refuse((expected, canonical(changed), code))
                del report["response"]["result"][EXECUTION]
                self.refuse((expected, canonical(report), code))
                del expected[EXECUTION]
                self.refuse((expected, canonical(report), code))
                del expected[DELIVERY]
                self.admit((expected, canonical(report), code))
                report["response"]["result"][EXECUTION] = None
                self.refuse((expected, canonical(report), code))

    def test_domain_rejection_remains_terminal_without_fake_success_bindings(self):
        expected, raw, code = emission_frame(selection(SHARED))
        report = json.loads(raw)
        report["response"] = {"status": "rejected", "error": {"code": "E_HIA_PROFILE"}}
        self.admit((expected, canonical(report), code))


class McpSelfhostTerminalSourceTests(TerminalCases, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assembly = terminal.render()
        if (ROOT / terminal.SOURCE).read_text() != assembly:
            raise AssertionError("current HIA terminal source differs")
        cls.checked = assemble_program(assembly)

    def run_terminal(self, raw):
        return reference(self.checked, raw, capacity=1 << 15, workspace=1 << 16)


if __name__ == "__main__":
    unittest.main()
