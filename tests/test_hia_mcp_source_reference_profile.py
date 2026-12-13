"""Source controls for the explicit rebuilt reference; no protocol run here."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from tools import qualify_hia_mcp_service_protocol_source_reference as selected

ROOT = Path(__file__).resolve().parents[1]


class SourceReferenceProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.originals = selected.checked_originals(ROOT)
        cls.projected = selected.select_sources(cls.originals)

    def test_historical_sources_and_two_corpora_remain_exact(self):
        self.assertEqual(selected.checked_originals(ROOT), self.originals)
        for path in (selected.CASES, selected.STREAM):
            self.assertEqual(self.projected[path], self.originals[path])
        self.assertEqual(len(json.loads(self.projected[selected.CASES])), 1050)
        self.assertFalse(selected.PROFILE["historical_binary_identity"])

    def test_complete_qualifier_has_only_two_identity_and_one_scope_edits(self):
        restored = self.projected[selected.QUALIFIER]
        restored = restored.replace(selected.PROFILE["reference_sha256"].encode(),
                                    selected.PROFILE["historical_reference_sha256"].encode())
        restored = restored.replace(sha256(self.projected[selected.PROFILES]).hexdigest().encode(),
                                    selected.ORIGINALS[selected.PROFILES].encode())
        restored = restored.replace(b"HIA_MCP_SERVICE_PROTOCOL_SOURCE_REFERENCE_V1",
                                    b"HIA_MCP_SERVICE_PROTOCOL_V1")
        self.assertEqual(restored, self.originals[selected.QUALIFIER])
        # Exact source equality includes all comparisons, timeouts, and workers.
        self.assertEqual(ast.dump(ast.parse(restored)),
                         ast.dump(ast.parse(self.originals[selected.QUALIFIER])))

    def test_independent_reader_only_changes_its_report_scope(self):
        restored = self.projected[selected.READER].replace(
            b"hepta.hia.mcp-protocol-source-reference-independent-readback.v1",
            b"hepta.hia.mcp-protocol-independent-readback.v1")
        self.assertEqual(restored, self.originals[selected.READER])

    def test_frozen_expected_wire_values_do_not_change(self):
        original = json.loads(self.originals[selected.PROFILES])
        projected = json.loads(self.projected[selected.PROFILES])
        self.assertEqual(projected.pop("reference_runtime_sha256"),
                         selected.PROFILE["reference_sha256"])
        self.assertEqual(original.pop("reference_runtime_sha256"),
                         selected.PROFILE["historical_reference_sha256"])
        self.assertEqual(projected, original)

    def test_complete_original_corpus_still_has_1146_cases(self):
        gate = {"__name__": "frozen_protocol_gate_source_control",
                "__file__": str(ROOT / selected.QUALIFIER)}
        stream = {"__name__": "frozen_stream_source_control"}
        exec(compile(self.originals[selected.QUALIFIER], str(ROOT / selected.QUALIFIER), "exec"), gate)
        exec(compile(self.originals[selected.STREAM], str(ROOT / selected.STREAM), "exec"), stream)
        count = (1050 + sum(1 for _ in gate["framing_cases"]())
                 + sum(1 for _ in gate["control_cases"]())
                 + sum(1 for _ in stream["cases"]()))
        self.assertEqual(count, 1146)

    def test_modified_comparison_fixture_and_corpus_each_refuse(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name, raw in self.originals.items():
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
            for name in (selected.QUALIFIER, selected.PROFILES, selected.CASES, selected.STREAM):
                with self.subTest(name=name):
                    target = root / name
                    target.write_bytes(self.originals[name] + b"\n")
                    with self.assertRaisesRegex(ValueError, "original source or fixture changed"):
                        selected.checked_originals(root)
                    target.write_bytes(self.originals[name])

    def test_unknown_reference_bytes_are_not_an_admitted_successor(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "other-runtime"
            path.write_bytes(b"unqualified reference")
            with self.assertRaisesRegex(ValueError, "reference bytes differ"):
                selected.admit_reference(path)

    def test_missing_or_ambiguous_source_edit_is_refused(self):
        for original, before, after in [(b"a", b"b", b"c"),
                                        (b"aa", b"a", b"b"),
                                        (b"ab", b"a", b"b")]:
            with self.subTest(original=original):
                with self.assertRaisesRegex(ValueError, "nonunique"):
                    selected.exact_edits(original, [(before, after)])

    def test_child_is_fresh_and_uses_the_selected_qualified_source(self):
        root = Path("/explicit-selection")
        command = selected.child_command(root, selected.READER, ["--evidence", "/evidence"])
        self.assertEqual(command[1:4], ["-I", "-B", "-c"])
        self.assertEqual(command[5:], [str(root), str(root / selected.READER),
                                       "--evidence", "/evidence"])


    def test_preflight_requires_successful_expected_initialization_and_ping(self):
        gate = {"__name__": "preflight_control", "__file__": str(ROOT / selected.QUALIFIER)}
        exec(compile(self.projected[selected.QUALIFIER], str(ROOT / selected.QUALIFIER), "exec"), gate)
        profiles = json.loads(self.projected[selected.PROFILES])
        def valid(kind):
            return {"returncode": 0, "messages": [
                {"jsonrpc": "2.0", "id": "init", "result": profiles[kind + "_initialization_profile"]},
                {"jsonrpc": "2.0", "id": "ping", "result": {}}]}
        left, right = valid("reference"), valid("native")
        check = lambda a, b: selected.successful_preflight(a, b, gate, profiles, ["init", "ping"])
        self.assertTrue(check(left, right))
        for broken in ({"returncode": 0, "messages": []},
                       {"returncode": 1, "messages": left["messages"]},
                       {"timeout": True}, {"returncode": 0, "parse_error": "invalid JSON"}):
            with self.subTest(broken=broken):
                self.assertFalse(check(broken, broken))
        wrong_id = json.loads(json.dumps(right))
        wrong_id["messages"][1]["id"] = "wrong"
        self.assertFalse(check(left, wrong_id))
        wrong_identity = json.loads(json.dumps(left))
        wrong_identity["messages"][0]["result"]["serverInfo"]["version"] = "unqualified"
        self.assertFalse(check(wrong_identity, right))
        wrong_capability = json.loads(json.dumps(right))
        wrong_capability["messages"][0]["result"]["capabilities"]["unexpected"] = {}
        self.assertFalse(check(left, wrong_capability))
        # A general equivalence gate also compares matching error responses.
        # Startup admission requires successful initialization and a successful ping.
        for broken_init in ({"jsonrpc": "2.0", "id": "init", "result": {}},
                            {"jsonrpc": "2.0", "id": "init",
                             "error": {"code": -32603, "message": "same failure"}},
                            {"jsonrpc": "2.0", "id": "init"}):
            with self.subTest(broken_init=broken_init):
                a, b = json.loads(json.dumps(left)), json.loads(json.dumps(right))
                a["messages"][0] = b["messages"][0] = broken_init
                self.assertFalse(check(a, b))
        for broken_ping in ({"jsonrpc": "2.0", "id": "ping", "result": {"unexpected": True}},
                            {"jsonrpc": "2.0", "id": "ping",
                             "error": {"code": -32603, "message": "same failure"}}):
            with self.subTest(broken_ping=broken_ping):
                a, b = json.loads(json.dumps(left)), json.loads(json.dumps(right))
                a["messages"][1] = b["messages"][1] = broken_ping
                self.assertFalse(check(a, b))
        wrong_version = json.loads(json.dumps(left))
        wrong_version["messages"][0]["result"]["protocolVersion"] = "2026-07-28"
        self.assertFalse(check(wrong_version, right))

    def test_preflight_retains_real_child_bytes_and_refuses_empty_and_failed_children(self):
        profiles = json.loads(self.projected[selected.PROFILES])
        messages = {kind: [
            {"jsonrpc": "2.0", "id": "init", "result": profiles[kind + "_initialization_profile"]},
            {"jsonrpc": "2.0", "id": "ping", "result": {}}]
            for kind in ("reference", "native")}
        for mode, expected in (("valid", True), ("empty", False),
                               ("nonzero", False), ("invalid-json", False)):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                selection = root / "selection"
                selection.mkdir()
                config, manifest, executable = root / "config.json", root / "manifest.json", root / "fixture"
                config.write_text(json.dumps({"state_dir": "/original-state",
                    "controller_workspace_roots": ["/original-root"]}))
                manifest.write_text("{}\n")
                program = "\n".join((
                    "#!/usr/bin/python3",
                    "import json,sys",
                    "data=sys.stdin.buffer.read()",
                    "assert b'initialize' in data and b'ping' in data",
                    "kind='reference' if sys.argv[1]=='mcp' else 'native'",
                    "messages=" + repr(messages),
                    "mode=" + repr(mode),
                    "if mode=='invalid-json':",
                    " print('not-json')",
                    "elif mode!='empty':",
                    " for message in messages[kind]: print(json.dumps(message))",
                    "sys.stderr.write('fixture diagnostic\\n')",
                    "raise SystemExit(7 if mode=='nonzero' else 0)",
                    "",
                ))
                executable.write_text(program)
                executable.chmod(0o700)
                image_pin = selected.pin(executable.read_bytes())
                manifest_hash = sha256(manifest.read_bytes()).hexdigest()
                config_before = config.read_bytes()
                result = selected.startup_preflight(selection, self.projected,
                    service=executable, service_sha256=image_pin["sha256"],
                    reference=executable, reference_pin=image_pin,
                    config=config, manifest=manifest, manifest_sha256=manifest_hash)
                self.assertEqual(result["passed"], expected)
                self.assertTrue(result["inputs_unchanged"])
                self.assertFalse(result["full_protocol_qualified"])
                self.assertFalse(result["business_calls_requested"])
                self.assertEqual(config.read_bytes(), config_before)
                evidence = selection / "STARTUP_PREFLIGHT"
                self.assertEqual(json.loads((evidence / "RESULT.json").read_bytes()), result)
                raw = (evidence / "input.bin").read_bytes()
                self.assertEqual(selected.pin(raw), result["input"])
                self.assertEqual(len(raw.splitlines()), 3)
                for kind, row in result["results"].items():
                    self.assertEqual(selected.pin((evidence / (kind + ".stdout")).read_bytes()), row["stdout"])
                    self.assertEqual(selected.pin((evidence / (kind + ".stderr")).read_bytes()), row["stderr"])
                    derived = json.loads((evidence / (kind + "-config.json")).read_bytes())
                    self.assertEqual(derived["state_dir"], str(evidence / (kind + "-state")))
                    self.assertEqual(derived["controller_workspace_roots"], [str(evidence)])
                    self.assertEqual(row["returncode"], 7 if mode == "nonzero" else 0)
                with self.assertRaisesRegex(ValueError, "preflight service identity differs"):
                    selected.startup_preflight(selection, self.projected,
                        service=executable, service_sha256="0" * 64,
                        reference=executable, reference_pin=image_pin,
                        config=config, manifest=manifest, manifest_sha256=manifest_hash)



    def test_reference_profile_selection_is_closed_and_does_not_admit_caller_objects(self):
        self.assertIs(selected.selected_profile(selected.PROFILE["id"]), selected.PROFILE)
        with self.assertRaisesRegex(ValueError, "unknown fixed reference profile"):
            selected.selected_profile("caller-supplied-successor")
        copied = dict(selected.PROFILE)
        with self.assertRaisesRegex(ValueError, "unregistered reference profile object"):
            selected.select_sources(self.originals, copied)
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(ValueError, "unregistered reference profile object"):
                selected.admit_reference(Path(temp) / "not-opened", copied)

    def test_every_registered_reference_preserves_all_frozen_wire_values_and_gate_logic(self):
        original_profile = json.loads(self.originals[selected.PROFILES])
        for identifier, profile in selected.PROFILES_BY_ID.items():
            with self.subTest(profile=identifier):
                self.assertEqual(profile["id"], identifier)
                projected = selected.select_sources(self.originals, profile)
                comparison = json.loads(projected[selected.PROFILES])
                self.assertEqual(comparison["reference_runtime_sha256"], profile["reference_sha256"])
                self.assertEqual(comparison["reference_source_commit"], profile["source_commit"])
                comparison["reference_runtime_sha256"] = original_profile["reference_runtime_sha256"]
                comparison["reference_source_commit"] = original_profile["reference_source_commit"]
                self.assertEqual(comparison, original_profile)
                restored = projected[selected.QUALIFIER].replace(
                    profile["reference_sha256"].encode(),
                    profile["historical_reference_sha256"].encode())
                restored = restored.replace(sha256(projected[selected.PROFILES]).hexdigest().encode(),
                                            selected.ORIGINALS[selected.PROFILES].encode())
                restored = restored.replace(b"HIA_MCP_SERVICE_PROTOCOL_SOURCE_REFERENCE_V1",
                                            b"HIA_MCP_SERVICE_PROTOCOL_V1")
                self.assertEqual(restored, self.originals[selected.QUALIFIER])
                for name in (selected.CASES, selected.STREAM):
                    self.assertEqual(projected[name], self.originals[name])
                self.assertFalse(profile["historical_binary_identity"])
                self.assertFalse(profile["compiler_correctness_proved"])




    def test_framing_profiles_are_explicit_closed_and_keep_the_original_default(self):
        self.assertIs(selected.selected_framing_profile(
            "historical-frozen-framing-v1"), selected.HISTORICAL_FRAMING)
        self.assertEqual(selected.select_sources(self.originals, selected.A041_PROFILE),
            selected.select_sources(self.originals, selected.A041_PROFILE,
                                    selected.HISTORICAL_FRAMING))
        with self.assertRaisesRegex(ValueError, "unknown fixed framing profile"):
            selected.selected_framing_profile("caller-selected-framing")
        with self.assertRaisesRegex(ValueError, "unregistered framing profile object"):
            selected.select_sources(self.originals, selected.A041_PROFILE,
                                    dict(selected.BOM_FRAMING))
        for profile in (selected.PROFILE, selected.C703_PROFILE):
            with self.subTest(profile=profile["id"]), self.assertRaisesRegex(
                    ValueError, "requires the fixed a041 reference"):
                selected.select_sources(self.originals, profile, selected.BOM_FRAMING)

    def test_bom_profile_has_a_complete_two_edit_inverse_and_keeps_all_other_sources(self):
        before = selected.select_sources(self.originals, selected.A041_PROFILE)
        after = selected.select_sources(self.originals, selected.A041_PROFILE,
                                        selected.BOM_FRAMING)
        restored = selected.exact_edits(after[selected.QUALIFIER], [
            (selected.BOM_COMPARE_AFTER, selected.BOM_COMPARE_BEFORE),
            (selected.BOM_CASE_AFTER, selected.BOM_CASE_BEFORE)])
        self.assertEqual(restored, before[selected.QUALIFIER])
        for name in before:
            if name != selected.QUALIFIER:
                self.assertEqual(after[name], before[name])
        self.assertEqual(selected.checked_originals(ROOT), self.originals)
        self.assertEqual(selected.BOM_FRAMING["implementation_commit"],
                         "00861c39a8605743ecf26ff1420f57a519d64dc4")
        self.assertFalse(selected.BOM_FRAMING["historical_failed_gate_qualified"])

    def test_bom_profile_keeps_every_original_input_and_changes_one_positive_case(self):
        cases = []
        for framing in (selected.HISTORICAL_FRAMING, selected.BOM_FRAMING):
            raw = selected.select_sources(self.originals, selected.A041_PROFILE,
                                          framing)[selected.QUALIFIER]
            gate = {"__name__": "framing_source_control",
                    "__file__": str(ROOT / selected.QUALIFIER)}
            exec(compile(raw, str(ROOT / selected.QUALIFIER), "exec"), gate)
            cases.append(list(gate["framing_cases"]()))
        self.assertEqual(len(cases[0]), len(cases[1]))
        changed = []
        for index, (old, new) in enumerate(zip(*cases, strict=True)):
            self.assertEqual(old[1], new[1])
            if old != new:
                changed.append(index)
                self.assertEqual(old[0], "initial-utf8-bom-negotiation-refused")
                self.assertEqual(old[2], ["init"])
                self.assertEqual(new[0], "initial-utf8-bom-negotiation-accepted")
                self.assertEqual(new[2], ["init", "ping"])
                self.assertTrue(new[1].startswith(bytes.fromhex("efbbbf")))
        self.assertEqual(changed, [6])
        self.assertEqual(1050 + changed[0], selected.BOM_FRAMING["case_index"])

    def test_bom_profile_requires_exact_successful_envelopes_not_matching_errors(self):
        projected = selected.select_sources(self.originals, selected.A041_PROFILE,
                                            selected.BOM_FRAMING)
        gate = {"__name__": "positive_bom_source_control",
                "__file__": str(ROOT / selected.QUALIFIER)}
        exec(compile(projected[selected.QUALIFIER], str(ROOT / selected.QUALIFIER), "exec"), gate)
        profiles = json.loads(projected[selected.PROFILES])
        def valid(kind):
            return {"returncode": 0, "messages": [
                {"jsonrpc": "2.0", "id": "init", "result": profiles[kind+"_initialization_profile"]},
                {"jsonrpc": "2.0", "id": "ping", "result": {}}]}
        left, right = valid("reference"), valid("native")
        check = lambda a, b: gate["compare_case"](
            "initial-utf8-bom-negotiation-accepted", a, b, profiles, ["init", "ping"])
        self.assertTrue(check(left, right))
        for broken in ({"returncode": 0, "messages": []},
                       {"returncode": 1, "messages": left["messages"]},
                       {"returncode": 0, "messages": [
                           {"jsonrpc": "2.0", "id": "init", "error": {"code": -32602}},
                           {"jsonrpc": "2.0", "id": "ping", "error": {"code": -32602}}]}):
            with self.subTest(broken=broken):
                self.assertFalse(check(broken, broken))
        for mutate in ("missing", "duplicate", "wrong-id", "wrong-version", "extra-value"):
            altered = json.loads(json.dumps(right))
            if mutate == "missing":
                altered["messages"].pop()
            elif mutate == "duplicate":
                altered["messages"].append(altered["messages"][-1])
            elif mutate == "wrong-id":
                altered["messages"][-1]["id"] = "other"
            elif mutate == "wrong-version":
                altered["messages"][0]["result"]["protocolVersion"] = "2026-07-28"
            else:
                altered["messages"][-1]["result"]["extra"] = True
            with self.subTest(mutate=mutate):
                self.assertFalse(check(left, altered))


if __name__ == "__main__":
    unittest.main(verbosity=2)
