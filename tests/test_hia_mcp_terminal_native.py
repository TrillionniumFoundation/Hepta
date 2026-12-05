"""The native report gate binds the prepared request without rewriting result bytes."""
from __future__ import annotations

import json
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program
from tests.test_hia_elf_linker import reference
from tools.generate_hia_mcp_terminal import IDENTITIES, SOURCE, render
from tools.qualify_hia_selfhost import build_seed, compile_stage, invoke

ROOT = Path(__file__).resolve().parents[1]
RESULT_SCRATCH = 1 << 15


def frame(*, outcome=b'{"status":"completed","result":{}}', helpers="bound", exit_code=0,
          tool="hia_artifact", arguments=None):
    expected = {name: str(index) * 64 for index, name in enumerate(IDENTITIES)}
    expected["tool"] = tool
    expected["native_helpers_sha256"] = helpers
    report = dict(expected, schema="hia-agent-worker-report-v1", complete=True)
    expected["arguments"] = {} if arguments is None else arguments
    raw = json.dumps(report).encode()[:-1] + b',"response":' + outcome + b'}'
    return expected, raw, exit_code


def envelope(expected, report, exit_code):
    return (b'{"expected":' + json.dumps(expected).encode()
            + b',"exit_code":' + str(exit_code).encode() + b',"report":' + report + b'}')


def selection_hash(helpers):
    raw = json.dumps({"schema": "hepta.hia.agent.proof-native-selection.v1",
                      "native_helpers_sha256": helpers},
                     sort_keys=True, separators=(",", ":")).encode()
    return sha256(raw).hexdigest()


def transition_frame(tool, *, epoch="11", generation="7", next_epoch="12",
                     next_generation=None, retained="3", status="completed"):
    previous = {"epoch": epoch, "generation": generation}
    if next_generation is None:
        next_generation = "8" if tool == "hia_adopt" else retained
    asset = {"id": "native", "sha256": "b" * 64, "uri": "hia://artifacts/native"}
    arguments = {"target_slot": "main", "expected_current": previous}
    result = {"target_slot": "main", "previous": previous,
              "current": {"epoch": next_epoch, "generation": next_generation},
              "active_artifact": asset}
    if tool == "hia_adopt":
        arguments["candidate_artifact"] = asset
    else:
        arguments["retained_generation"] = retained
    outcome = json.dumps({"status": status, "result": result},
                         separators=(",", ":")).encode()
    return frame(tool=tool, arguments=arguments, outcome=outcome)


def scoped_selection_frame(helpers):
    validation = {"id": "profile", "sha256": "d" * 64}
    candidate = {"id": "candidate", "sha256": "b" * 64, "uri": "hia://artifacts/c"}
    subject = {"kind": "core"}
    arguments = {"candidate": candidate, "subject": subject, "base_program": None,
                 "context": validation, "validation_profile": validation,
                 "claims": ["core_admission"]}
    expected, _, code = frame(tool="hia_verify", arguments=arguments, helpers=helpers)
    installation = {name: expected[name] for name in
                    ("worker_sha256", "backend_sha256", "catalog_sha256")}
    if helpers is not None:
        installation["native_helpers_sha256"] = helpers
    check = {"claim": "core_admission", "property": {"id": "core_admission"},
             "subject": dict(subject, candidate=candidate, base_program=None,
                             context=validation, base_core_sha256=None),
             "profile": validation, "validator": validation,
             "checker": {"installation": installation,
                         "native_selection_sha256": selection_hash(helpers)}}
    result = {"candidate": candidate, "subject": subject, "checks": [check]}
    outcome = json.dumps({"status": "completed", "result": result},
                         separators=(",", ":")).encode()
    return frame(tool="hia_verify", arguments=arguments, outcome=outcome, helpers=helpers)


class TerminalCases:
    def check_refused(self, expected, report, exit_code):
        status, _ = self.run_terminal(envelope(expected, report, exit_code))
        self.assertGreaterEqual(status, 0xfffffff0)

    def test_completed_and_rejected_keep_exact_wire_span(self):
        outcomes = (
            rb'{ "n":9007199254740993, "result":{}, "status":"compl\u0065ted", "text":"\ud83d\ude00"}',
            b'{\n "status":"rejected", "tiny":-5E-99, "nested": [null, true] }',
        )
        for outcome in outcomes:
            expected, report, code = frame(outcome=outcome)
            report = report.replace(b'"tool":', rb'"t\u006fol":')
            count, output = self.run_terminal(envelope(expected, report, code))
            self.assertEqual((count, output[:count]), (len(outcome), outcome))

    def test_each_identity_custody_and_optional_helpers(self):
        expected, raw, code = frame()
        report = json.loads(raw)
        for field in IDENTITIES:
            with self.subTest(field=field):
                self.check_refused(expected, json.dumps(dict(report, **{field: "wrong"})).encode(), code)
        del report["native_helpers_sha256"]
        self.check_refused(expected, json.dumps(report).encode(), code)
        expected["native_helpers_sha256"] = None
        for packet in (report, dict(report, native_helpers_sha256=None)):
            count, output = self.run_terminal(envelope(expected, json.dumps(packet).encode(), code))
            self.assertEqual(json.loads(output[:count]), report["response"])

    def test_incomplete_nonterminal_duplicate_and_unknown_reports_fail(self):
        expected, raw, code = frame()
        broken = (
            raw[:-1],
            raw[:-1] + b',"tool":"hia_artifact"}',
            raw[:-1] + b',"unknown":1}',
            raw.replace(b',"response":', b',"unexpected":'),
            raw.replace(b'"complete": true', b'"complete": 1'),
            raw.replace(b'"complete": true', b'"complete": false'),
            raw.replace(b'"completed"', b'"accepted"'),
            raw.replace(b'"status":"completed"', b'"status":"completed","st\\u0061tus":"rejected"'),
            raw.replace(b'"hia-agent-worker-report-v1"', b'"other"'),
        )
        for report in broken:
            with self.subTest(report=report):
                self.check_refused(expected, report, code)
        self.check_refused(expected, raw, 1)

    def test_artifact_profile_and_slot_fields_are_request_bound(self):
        asset = {"id": "a", "sha256": "b" * 64, "uri": "hia://artifacts/c"}
        slot = {"epoch": "2", "generation": "5"}
        cases = (
            ("hia_resource_read", {"uri": asset["uri"]}, {"artifact": asset}, "artifact"),
            ("hia_read", {"artifact": asset}, {"artifact": asset}, "artifact"),
            ("hia_candidate", {"change": {"kind": "patch", "base_program": asset}},
             {"base_program": asset}, "base_program"),
            ("hia_adopt", {"target_slot": "slot", "expected_current": slot, "candidate_artifact": asset},
             {"target_slot": "slot", "previous": slot, "active_artifact": asset,
              "current": {"epoch": "3", "generation": "6"}}, "active_artifact"),
            ("hia_rollback", {"target_slot": "slot", "expected_current": slot, "retained_generation": "3"},
             {"target_slot": "slot", "previous": slot,
              "current": {"epoch": "3", "generation": "3"}}, "previous"),
        )
        for tool, args, result, changed in cases:
            with self.subTest(tool=tool):
                outcome = json.dumps({"status": "completed", "result": result}, sort_keys=True).encode()
                expected, raw, code = frame(tool=tool, arguments=args, outcome=outcome)
                count, output = self.run_terminal(envelope(expected, raw, code))
                self.assertEqual(count, len(outcome))
                self.assertEqual(output[:count], outcome)
                report = json.loads(raw)
                report["response"]["result"][changed] = {"id": "wrong"}
                self.check_refused(expected, json.dumps(report).encode(), code)

    def test_proof_checks_bind_claim_set_subject_profiles_and_installation(self):
        validation = {"id": "profile", "sha256": "d" * 64}
        candidate = {"id": "c", "sha256": "b" * 64, "uri": "hia://artifacts/c"}
        subject = {"kind": "canonical_lowering", "backend_profile": validation,
                   "lowering_profile": validation}
        args = {"subject": subject, "candidate": candidate, "base_program": None,
                "context": validation, "validation_profile": validation,
                "claims": ["core_admission", "lowering_refinement"]}
        expected, _, code = frame(tool="hia_verify", arguments=args, helpers="e" * 64)
        installation = {name: expected[name] for name in
                        ("worker_sha256", "backend_sha256", "catalog_sha256", "native_helpers_sha256")}
        scope = dict(subject, candidate=candidate, context=validation, base_core_sha256=None)
        checks = [{"claim": claim, "subject": scope, "property": {"id": claim},
                   "profile": validation, "validator": validation,
                   "checker": {"installation": installation,
                               "native_selection_sha256": selection_hash("e" * 64)}}
                  for claim in reversed(args["claims"])]
        outcome = {"status": "completed", "result": {"candidate": candidate, "subject": subject,
                                                       "checks": checks}}
        wire = json.dumps(outcome, sort_keys=True).encode()
        _, raw, _ = frame(tool="hia_verify", arguments=args, outcome=wire, helpers="e" * 64)
        count, output = self.run_terminal(envelope(expected, raw, code))
        self.assertEqual(count, len(wire))
        self.assertEqual(output[:count], wire)
        for field, value in (
            ("claim", "core_admission"), ("claim", "encoding_check"), ("subject", subject),
            ("subject", dict(scope, base_core_sha256="e" * 64)), ("profile", {"id": "wrong"}),
            ("validator", {"id": "wrong"}), ("property", {"id": "encoding_check"}),
            ("checker", {"installation": dict(installation, native_helpers_sha256=None),
                         "native_selection_sha256": selection_hash("e" * 64)}),
        ):
            with self.subTest(field=field, value=value):
                report = json.loads(raw)
                report["response"]["result"]["checks"][0][field] = value
                self.check_refused(expected, json.dumps(report).encode(), code)


    def check_admitted(self, expected, report, exit_code):
        count, output = self.run_terminal(envelope(expected, report, exit_code))
        self.assertLess(count, 0xfffffff0)
        self.assertEqual(json.loads(output[:count]), json.loads(report)["response"])

    def test_version_transitions_advance_epoch_exactly_once(self):
        for tool in ("hia_adopt", "hia_rollback"):
            with self.subTest(tool=tool):
                expected, raw, code = transition_frame(tool)
                self.check_admitted(expected, raw, code)
                escaped = raw.replace(b'"epoch":"12"', rb'"epoch":"\u0031\u0032"')
                count, output = self.run_terminal(envelope(expected, escaped, code))
                outcome = escaped[escaped.index(b'"response":') + len(b'"response":'):-1]
                self.assertEqual((count, output[:count]), (len(outcome), outcome))
                for epoch in ("0", "10", "11", "13", "18446744073709551615", "+12", "012", 12, None):
                    with self.subTest(epoch=epoch):
                        self.check_refused(*transition_frame(tool, next_epoch=epoch))

    def test_version_epoch_u64_overflow_and_rejected_boundary(self):
        maximum = (1 << 64) - 1
        for tool in ("hia_adopt", "hia_rollback"):
            with self.subTest(tool=tool):
                self.check_admitted(*transition_frame(tool, epoch=str(maximum - 1),
                                                       next_epoch=str(maximum)))
                self.check_refused(*transition_frame(tool, epoch=str(maximum), next_epoch="0"))
                self.check_admitted(*transition_frame(tool, epoch=str(maximum), next_epoch="0",
                                                       status="rejected"))
                for epoch in ("-1", str(maximum + 1), "", "x", None, 11):
                    with self.subTest(epoch=epoch):
                        self.check_refused(*transition_frame(tool, epoch=epoch))
                # Rust u64 parsing accepts these inputs, while the next epoch
                # must still be the exact canonical decimal to_string result.
                for epoch in ("+11", "00011"):
                    self.check_admitted(*transition_frame(tool, epoch=epoch))

    def test_rollback_binds_retained_generation_including_same_generation(self):
        self.check_admitted(*transition_frame("hia_rollback", retained="3"))
        self.check_admitted(*transition_frame("hia_rollback", retained="7", next_generation="7"))
        for generation in ("0", "4", "7", "18446744073709551615", "03", 3):
            with self.subTest(generation=generation):
                self.check_refused(*transition_frame("hia_rollback", retained="3",
                                                     next_generation=generation))

    def test_adoption_requires_fresh_u64_generation_without_float_rounding(self):
        previous = "9007199254740993"
        self.check_admitted(*transition_frame("hia_adopt", generation=previous,
                                              next_generation="9007199254740995"))
        for generation in ("0", "9007199254740992", previous, "-1",
                           "18446744073709551616", "", "x", 9007199254740995):
            with self.subTest(generation=generation):
                self.check_refused(*transition_frame("hia_adopt", generation=previous,
                                                     next_generation=generation))
        self.check_admitted(*transition_frame("hia_adopt", generation="18446744073709551614",
                                              next_generation="18446744073709551615"))
        self.check_refused(*transition_frame("hia_adopt", generation="18446744073709551615",
                                             next_generation="18446744073709551615"))
        self.check_admitted(*transition_frame("hia_adopt", generation="+0007", next_generation="0009"))

    def test_proof_checker_selection_binds_absent_and_present_native_helpers(self):
        expected_hashes = (
            (None, "6604a2c95cdcabf1c136d786b1d10dea92eacea91e53a930d35507608dc785b6"),
            ("e" * 64, "ef5a5cc010aaf77cc9056e0835e5faeb7edcf0e4b87a3c1b69173ca3308f44c0"),
        )
        for helpers, pinned in expected_hashes:
            with self.subTest(helpers=helpers):
                self.assertEqual(selection_hash(helpers), pinned)
                expected, raw, code = scoped_selection_frame(helpers)
                self.check_admitted(expected, raw, code)
                other = selection_hash("e" * 64 if helpers is None else None)
                for digest in (other, "f" * 64, None, "f" * 63, pinned.upper()):
                    with self.subTest(digest=digest):
                        report = json.loads(raw)
                        report["response"]["result"]["checks"][0]["checker"]["native_selection_sha256"] = digest
                        self.check_refused(expected, json.dumps(report).encode(), code)
                report = json.loads(raw)
                del report["response"]["result"]["checks"][0]["checker"]["native_selection_sha256"]
                self.check_refused(expected, json.dumps(report).encode(), code)
        # A third complete input checks the computed domain beyond the two
        # fixed upstream fixtures.
        self.check_admitted(*scoped_selection_frame("0123456789abcdef" * 4))


class McpTerminalSourceTests(TerminalCases, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = (ROOT / SOURCE).read_text()
        if render() != source:
            raise AssertionError("generated MCP terminal policy drifted")
        cls.checked = assemble_program(source)

    def run_terminal(self, payload):
        return reference(self.checked, payload, capacity=RESULT_SCRATCH, workspace=1 << 15)


class McpTerminalNativeTests(TerminalCases, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(prefix="hia-mcp-terminal-")
        cls.addClassCleanup(temp.cleanup)
        cls.folder = Path(temp.name)
        seed, _ = build_seed(cls.folder)
        compiler, _ = compile_stage(cls.folder, "B1", seed,
                                     (ROOT / "examples/hia_bootstrap/selfhost.hepta").read_bytes(),
                                     image_format="seed-shared")
        cls.image, _ = compile_stage(cls.folder, "terminal", compiler, (ROOT / SOURCE).read_bytes())
        cls.sequence = 0

    def run_terminal(self, payload):
        self.__class__.sequence += 1
        status, output = invoke(self.folder, f"wire-{self.sequence}", self.image, payload,
                                capacity=RESULT_SCRATCH, workspace_size=1 << 15)
        self.assertEqual(status["status"], "returned", status)
        self.assertEqual(status["abi_status"], 0, status)
        return status["core_u32"], output
