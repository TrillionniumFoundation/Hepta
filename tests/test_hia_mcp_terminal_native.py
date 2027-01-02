"""The native report gate binds the prepared request without rewriting result bytes."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program
from tests.test_hia_elf_linker import reference
from tools.generate_hia_mcp_terminal import IDENTITIES, SOURCE, render
from tools.qualify_hia_selfhost import build_seed, compile_stage, invoke

ROOT = Path(__file__).resolve().parents[1]
RESULT_SCRATCH = 1 << 15


def native_selection(helpers):
    document = {"schema": "hepta.hia.agent.proof-native-selection.v1",
                "native_helpers_sha256": helpers}
    return hashlib.sha256(json.dumps(document, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


def provider_expected(identities, arguments):
    # Exercise the current provider's actual authored expected() serializer.
    # Only this pure function runs; no owner or Worker is launched.
    import struct
    from tools.generate_hia_mcp_job_bridge_common import C, SLOT, STATE_BYTES
    from tools.generate_hia_mcp_job_bridge_provider import TEXT, source as provider_source
    namespace = {
        "u64": int, "u32": int, "mutbuf": bytearray, "readbuf": bytes,
        "word_load": lambda w, at: struct.unpack_from("<Q", w, at)[0],
        "word_store": lambda w, at, value: struct.pack_into("<Q", w, at, value),
        "byte": lambda w, at: w[at], "store": lambda w, at, value: w.__setitem__(at, value),
        "choose": lambda condition, yes, no: yes if condition else no,
        "length": len, "widen": int,
    }
    exec(compile(provider_source(), "current-provider-expected", "exec"), namespace)
    workspace = bytearray(STATE_BYTES)
    cursor = C["CACHE"]
    slots = {
        "arguments": json.dumps(arguments, sort_keys=True, separators=(",", ":")).encode(),
        "backend_pin": identities["backend_sha256"].encode(),
        "catalog": identities["catalog_sha256"].encode(),
        "profile_digest": identities["profile_sha256"].encode(),
        "request_digest": identities["request_sha256"].encode(),
        "tool": json.dumps(identities["tool"]).encode(),
        "worker_pin": identities["worker_sha256"].encode(),
    }
    helpers = identities["native_helpers_sha256"]
    if helpers is not None:
        slots["native_pin"] = helpers.encode()
    for key, raw in slots.items():
        struct.pack_into("<QQ", workspace, SLOT[key], cursor, len(raw))
        workspace[cursor:cursor + len(raw)] = raw
        cursor += len(raw)
    selection = (TEXT["selection_open"] + json.dumps(helpers)
                 + TEXT["selection_close"]).encode()
    workspace[C["SHA_OUTPUT"]:C["SHA_OUTPUT"] + 32] = hashlib.sha256(selection).digest()
    namespace["expected"](workspace)
    start, size = struct.unpack_from("<QQ", workspace, SLOT["expected"])
    return json.loads(bytes(workspace[start:start + size]))


def proof_checker(installation, claim):
    # Current checker wire fixture; constructing it performs no proof.
    core = claim == "core_admission"
    return {
        "name": ("hepta.hia_program.verify_program" if core else
                 "hepta.hia_agent_service.HIAAgentService._hia_verify"),
        "method": "core_admission" if core else "canonical_lowering_unsupported",
        "installation": dict(installation),
        "native_selection_sha256": native_selection(installation.get("native_helpers_sha256")),
        "python": {"implementation": "CPython", "version": "3.14.0"},
        "auxiliary_checker_sha256": None,
        "solver": None,
    }


def frame(*, outcome=b'{"status":"completed","result":{}}', helpers="e" * 64, exit_code=0,
          tool="hia_artifact", arguments=None):
    expected = {name: str(index) * 64 for index, name in enumerate(IDENTITIES)}
    expected["tool"] = tool
    expected["native_helpers_sha256"] = helpers
    report = dict(expected, schema="hia-agent-worker-report-v1", complete=True)
    expected["native_selection_sha256"] = native_selection(helpers)
    expected["arguments"] = {} if arguments is None else arguments
    raw = json.dumps(report).encode()[:-1] + b',"response":' + outcome + b'}'
    return expected, raw, exit_code


def envelope(expected, report, exit_code):
    return (b'{"expected":' + json.dumps(expected).encode()
            + b',"exit_code":' + str(exit_code).encode() + b',"report":' + report + b'}')


class TerminalCases:
    def check_refused(self, expected, report, exit_code):
        status, _ = self.run_terminal(envelope(expected, report, exit_code))
        self.assertGreaterEqual(status, 0xfffffff0)

    def test_current_slot_observations_preserve_the_exact_result_wire(self):
        arguments = {'request_key': 'observe-1', 'target_slot': 'target-1'}
        expected, _, code = frame(tool='hia_slot_status', arguments=arguments)
        for present in (False, True):
            with self.subTest(present=present):
                result = {
                    'catalog_sha256': expected['catalog_sha256'],
                    **arguments, 'present': present,
                    'current': {'generation': '7' if present else '0',
                                'epoch': '9' if present else '0'},
                    'active_artifact': ({'id': 'artifact-1', 'sha256': 'a' * 64,
                                         'uri': 'hia://artifacts/artifact-1'} if present else None),
                    'context': 'context-1' if present else None,
                    'in_flight_leases': 0,
                    'snapshot_is_adoption_authority': False,
                    'native_observation': {
                        'observation_scope': 'original_request', 'journal': None,
                        'slot_ledger': None, 'is_formal_proof': False,
                        'execution_authority_granted': False,
                    },
                }
                outcome = json.dumps({'status': 'completed', 'result': result},
                                     indent=2).encode()
                _, raw, _ = frame(tool='hia_slot_status', arguments=arguments, outcome=outcome)
                count, output = self.run_terminal(envelope(expected, raw, code))
                self.assertEqual((count, output[:count]), (len(outcome), outcome))

    def test_slot_observation_binds_catalog_request_key_and_target_slot(self):
        arguments = {'request_key': 'observe-1', 'target_slot': 'target-1'}
        expected, _, code = frame(tool='hia_slot_status', arguments=arguments)
        result = {'catalog_sha256': expected['catalog_sha256'], **arguments}
        outcome = json.dumps({'status': 'completed', 'result': result}).encode()
        _, raw, _ = frame(tool='hia_slot_status', arguments=arguments, outcome=outcome)
        for field in ('catalog_sha256', 'request_key', 'target_slot'):
            for missing in (False, True):
                with self.subTest(field=field, missing=missing):
                    report = json.loads(raw)
                    if missing:
                        del report['response']['result'][field]
                    else:
                        report['response']['result'][field] = 'wrong'
                    self.check_refused(expected, json.dumps(report).encode(), code)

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
        # These are the existing current Rust consumer's two exact vectors.
        self.assertEqual(native_selection(None),
                         "6604a2c95cdcabf1c136d786b1d10dea92eacea91e53a930d35507608dc785b6")
        self.assertEqual(native_selection("e" * 64),
                         "ef5a5cc010aaf77cc9056e0835e5faeb7edcf0e4b87a3c1b69173ca3308f44c0")
        for helpers in (None, "e" * 64):
            expected, raw, code = frame(helpers=helpers)
            actual_expected = provider_expected(expected, expected["arguments"])
            self.assertEqual(actual_expected, expected)
            count, output = self.run_terminal(envelope(actual_expected, raw, code))
            self.assertEqual(json.loads(output[:count]), json.loads(raw)["response"])
        expected, raw, code = frame()
        report = json.loads(raw)
        for field in IDENTITIES:
            with self.subTest(field=field):
                self.check_refused(expected, json.dumps(dict(report, **{field: "wrong"})).encode(), code)
        del report["native_helpers_sha256"]
        self.check_refused(expected, json.dumps(report).encode(), code)
        expected["native_helpers_sha256"] = None
        expected["native_selection_sha256"] = native_selection(None)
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
        # Current admission never falls back to the retained eight-field shape.
        missing = dict(expected)
        del missing["native_selection_sha256"]
        self.check_refused(missing, raw, code)
        for value in (None, True, 0, {}, [], "", "a" * 63, "a" * 65, "A" * 64, "g" * 64):
            with self.subTest(expected_selection=value):
                self.check_refused(dict(expected, native_selection_sha256=value), raw, code)
        self.check_refused(dict(expected, unexpected=None), raw, code)
        duplicate = envelope(expected, raw, code).replace(
            b'{"expected":{', b'{"expected":{"native_selection_sha256":"'
            + expected["native_selection_sha256"].encode() + b'",', 1)
        status, _ = self.run_terminal(duplicate)
        self.assertGreaterEqual(status, 0xfffffff0)
        # Selection belongs to expected and proof checker, never WorkerReport.
        misplaced = dict(json.loads(raw),
                         native_selection_sha256=expected["native_selection_sha256"])
        self.check_refused(expected, json.dumps(misplaced).encode(), code)

    def test_artifact_profile_and_slot_fields_are_request_bound(self):
        asset = {"id": "a", "sha256": "b" * 64, "uri": "hia://artifacts/c"}
        slot = {"epoch": "2", "generation": "5"}
        cases = (
            ("hia_resource_read", {"uri": asset["uri"]}, {"artifact": asset}, "artifact"),
            ("hia_read", {"artifact": asset}, {"artifact": asset}, "artifact"),
            ("hia_candidate", {"change": {"kind": "patch", "base_program": asset}},
             {"base_program": asset}, "base_program"),
            ("hia_adopt", {"target_slot": "slot", "expected_current": slot, "candidate_artifact": asset},
             {"target_slot": "slot", "previous": slot, "active_artifact": asset}, "active_artifact"),
            ("hia_rollback", {"target_slot": "slot", "expected_current": slot},
             {"target_slot": "slot", "previous": slot}, "previous"),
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
        def refusal_wire(report):
            # Keep complete checker metadata in the positive and selection-mismatch
            # wires. Other mutations retain every consumed field without repeating
            # informational checker metadata in the reference-VM parser.
            compact = json.loads(json.dumps(report))
            for check in compact["response"]["result"]["checks"]:
                checker = check["checker"]
                self.assertEqual(set(checker), {
                    "name", "method", "installation", "native_selection_sha256",
                    "python", "auxiliary_checker_sha256", "solver",
                })
                for name in ("name", "method", "python", "auxiliary_checker_sha256", "solver"):
                    del checker[name]
            return json.dumps(compact, separators=(",", ":")).encode()

        validation = {"id": "profile", "sha256": "d" * 64}
        candidate = {"id": "c", "sha256": "b" * 64, "uri": "hia://artifacts/c"}
        subject = {"kind": "canonical_lowering", "backend_profile": validation,
                   "lowering_profile": validation}
        args = {"subject": subject, "candidate": candidate, "base_program": None,
                "context": validation, "validation_profile": validation,
                "claims": ["core_admission", "lowering_refinement"]}
        expected, _, code = frame(tool="hia_verify", arguments=args)
        installation = {name: expected[name] for name in
                        ("worker_sha256", "backend_sha256", "catalog_sha256", "native_helpers_sha256")}
        scope = dict(subject, candidate=candidate, context=validation, base_core_sha256=None)
        checks = [{"claim": claim, "subject": scope, "property": {"id": claim},
                   "profile": validation, "validator": validation,
                   "checker": proof_checker(installation, claim)} for claim in reversed(args["claims"])]
        outcome = {"status": "completed", "result": {"candidate": candidate, "subject": subject,
                                                       "checks": checks}}
        wire = json.dumps(outcome, sort_keys=True).encode()
        _, raw, _ = frame(tool="hia_verify", arguments=args, outcome=wire)
        count, output = self.run_terminal(envelope(expected, raw, code))
        self.assertEqual(count, len(wire))
        self.assertEqual(output[:count], wire)
        for field, value in (
            ("claim", "core_admission"), ("claim", "encoding_check"), ("subject", subject),
            ("subject", dict(scope, base_core_sha256="e" * 64)), ("profile", {"id": "wrong"}),
            ("validator", {"id": "wrong"}), ("property", {"id": "encoding_check"}),
            ("checker", dict(checks[0]["checker"],
                             installation=dict(installation, native_helpers_sha256=None))),
        ):
            with self.subTest(field=field, value=value):
                report = json.loads(raw)
                report["response"]["result"]["checks"][0][field] = value
                self.check_refused(expected, refusal_wire(report), code)
        for value in (None, "", "a" * 63, "A" * 64, "0" * 64, native_selection(None)):
            with self.subTest(checker_selection=value):
                report = json.loads(raw)
                report["response"]["result"]["checks"][0]["checker"]["native_selection_sha256"] = value
                mutated = json.dumps(report).encode() if value == "0" * 64 else refusal_wire(report)
                self.check_refused(expected, mutated, code)
        report = json.loads(raw)
        del report["response"]["result"]["checks"][0]["checker"]["native_selection_sha256"]
        self.check_refused(expected, json.dumps(report).encode(), code)
        for added in ({"native_selection_sha256": expected["native_selection_sha256"]},
                      {"unexpected": None}):
            with self.subTest(installation_extra=added):
                report = json.loads(raw)
                report["response"]["result"]["checks"][0]["checker"]["installation"].update(added)
                self.check_refused(expected, refusal_wire(report), code)
        # A no-helper current proof still binds the explicit null selection domain.
        absent = dict(expected, native_helpers_sha256=None,
                      native_selection_sha256=native_selection(None))
        for present in (False, True):
            report = json.loads(raw)
            if present:
                report["native_helpers_sha256"] = None
            else:
                del report["native_helpers_sha256"]
            for check in report["response"]["result"]["checks"]:
                del check["checker"]["installation"]["native_helpers_sha256"]
                check["checker"]["native_selection_sha256"] = native_selection(None)
            body = json.dumps(report["response"], separators=(",", ":")).encode()
            packet = json.dumps({k: v for k, v in report.items() if k != "response"}).encode()
            packet = packet[:-1] + b',"response":' + body + b'}'
            count, output = self.run_terminal(envelope(absent, packet, code))
            self.assertEqual((count, output[:count]), (len(body), body))
            report["response"]["result"]["checks"][0]["checker"]["native_selection_sha256"] = expected["native_selection_sha256"]
            self.check_refused(absent, json.dumps(report).encode(), code)
            report["response"]["result"]["checks"][0]["checker"]["native_selection_sha256"] = native_selection(None)
            report["response"]["result"]["checks"][0]["checker"]["installation"]["native_helpers_sha256"] = None
            self.check_refused(absent, refusal_wire(report), code)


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
