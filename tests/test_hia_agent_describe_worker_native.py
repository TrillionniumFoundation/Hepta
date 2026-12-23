"""Matching-source cold builds and actual selected hia_describe worker stdio.

These are component migration observations. The process, SQLite, opcode catalog
and remaining eleven public handlers are still hosted. No NativeRelease or
FrozenOwner qualification is inferred from these helper-bundle tests.
"""
from __future__ import annotations
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from hepta.hia_agent_describe_native import SOURCE, SELECTOR, selected_agent_describe
from hepta.hia_agent_store import wire
from hepta.hia_agent_contract import validate
from hepta.hia_native_helpers import native_helpers_scope
from tests.test_hia_agent_describe_native import service_fixture

ROOT = Path(__file__).resolve().parents[1]
COLD = "HEPTA_HIA_AGENT_DESCRIBE_COLD_REPORT"
EVIDENCE = "HEPTA_HIA_AGENT_DESCRIBE_EVIDENCE"


def checked_describe_arguments(arguments):
    """Use the actual tool schema before preparing any native test child."""
    schema = next(tool["inputSchema"] for tool in json.loads(
        (ROOT / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes())["tools"]
        if tool["name"] == "hia_describe")
    validate(arguments, schema)
    return arguments


class AgentDescribeNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cold = os.environ.get(COLD)
        if not cold:
            raise unittest.SkipTest("requires the explicit matching-source describe cold report")
        cls.cold = Path(cold).resolve(strict=True)
        outer = json.loads(cls.cold.read_bytes())
        nested = json.loads(Path(outer["nested_report"]).read_bytes())
        cls.compiler = Path(nested["generations"][-1]["produced_image"])
        evidence = os.environ.get(EVIDENCE)
        if evidence:
            cls.folder = Path(evidence).absolute()
            cls.folder.mkdir(mode=0o700, parents=True)
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-describe-native-")
            cls.addClassCleanup(temporary.cleanup)
            cls.folder = Path(temporary.name)
        from tools.build_hia_json_preflight import build
        from tools.build_hia_worker_report import build as build_report, bind_worker_bundle
        from hepta import hia_native_helpers as authority
        cls.manifests = {}
        for candidate in ("agent-describe", "worker-request", "agent-journal"):
            cls.manifests[candidate] = build(cls.folder / candidate, cls.compiler, cls.cold,
                                             candidate=candidate)
        report = build_report(cls.folder / "worker-report", cls.compiler, cls.cold)
        helpers = cls.folder / "helpers-v1.json"
        helpers.write_bytes(wire({
            "schema": authority.SCHEMA, "target": authority.TARGET, "abi": authority.ABI,
            "helpers": [{"selector": selector, "manifest_path": str(cls.manifests[candidate]),
                         "manifest_sha256": sha256(cls.manifests[candidate].read_bytes()).hexdigest()}
                        for candidate, selector in (
                            ("worker-request", "HEPTA_HIA_WORKER_REQUEST_MANIFEST"),
                            ("agent-journal", "HEPTA_HIA_AGENT_JOURNAL_MANIFEST"),
                            ("agent-describe", SELECTOR))]}))
        helpers.chmod(0o600)
        cls.bundle, cls.bundle_sha256 = bind_worker_bundle(cls.folder / "worker-v2.json",
                                                          helpers, report)
        cls.image_record = json.loads(cls.manifests["agent-describe"].read_bytes())
        cls.clean_env = {key: value for key, value in os.environ.items()
                         if not (key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST"))}
        # Scheduler metadata stays on the parent, never an HIA authority input.
        cls.clean_env.pop("HEPTA_RUNTIME_JOB_ID", None)
        command = [sys.executable, "-I", "-S", "-B", "-c",
                   "import sys;sys.path.insert(0," + repr(str(ROOT)) + ");"
                   "from hepta.hia_agent_worker import main;"
                   "raise SystemExit(main(sys.argv[1:]))",
                   "--installation-manifest", "--native-helpers-manifest", str(cls.bundle),
                   "--expected-native-helpers-sha256", cls.bundle_sha256]
        discovery = subprocess.run(command, input=b"", capture_output=True, env=cls.clean_env,
                                   cwd=ROOT, timeout=60)
        if discovery.returncode != 0:
            raise AssertionError(discovery.stderr.decode(errors="replace"))
        cls.pins = json.loads(discovery.stdout)
        if cls.pins["native_helpers_sha256"] != cls.bundle_sha256:
            raise AssertionError("the actual worker did not retain its complete v2 binding")
        (cls.folder / "selected-installation-manifest.json").write_bytes(discovery.stdout)
        (cls.folder / "selected-installation-command.json").write_bytes(wire({
            "argv": command, "returncode": discovery.returncode,
            "stdout_sha256": sha256(discovery.stdout).hexdigest(),
            "stderr_sha256": sha256(discovery.stderr).hexdigest()}))

    def setUp(self):
        self.case = self.folder / self._testMethodName
        self.case.mkdir(mode=0o700)
        self.state = self.case / "state"
        self.sequence = 0

    def envelope(self, arguments, *, envelope_catalog=None):
        value = {"schema": "hia-agent-worker-request-v1", "tool": "hia_describe",
                 "arguments": arguments, "profile_sha256": "a" * 64,
                 "catalog_sha256": (self.pins["catalog_sha256"] if envelope_catalog is None
                                    else envelope_catalog)}
        value["request_sha256"] = sha256(wire(value)).hexdigest()
        return value

    def call(self, arguments, *, expected_pin=None, envelope_catalog=None):
        arguments = checked_describe_arguments(arguments)
        self.sequence += 1
        output = self.case / ("call-" + str(self.sequence))
        output.mkdir(mode=0o700)
        script = (
            "import ctypes,json,sys\nfrom hashlib import sha256\nfrom pathlib import Path\n"
            "sys.path.insert(0," + repr(str(ROOT)) + ")\n"
            "from hepta.hia_agent_service import HIAAgentService\n"
            "from hepta import hia_agent_worker as worker\n"
            "from hepta.hia_agent_describe_native import NativeAgentDescribe\n"
            "folder=Path(" + repr(str(output)) + ")\nentries=[]\n"
            "original=NativeAgentDescribe._checked_default_entry\n"
            "def observed(self,source,size,result,result_size,scratch,scratch_size):\n"
            "    before=ctypes.string_at(source,size)\n"
            "    returned=original(self,source,size,result,result_size,scratch,scratch_size)\n"
            "    after=ctypes.string_at(result,returned) if type(returned) is int and 0<returned<=result_size else b''\n"
            "    number=len(entries)\n"
            "    (folder/('entry-'+str(number)+'.input')).write_bytes(before)\n"
            "    (folder/('entry-'+str(number)+'.output')).write_bytes(after)\n"
            "    entries.append({'return_u64':returned,'input_bytes':size,'output_bytes':len(after),"
            "'input_sha256':sha256(before).hexdigest(),'output_sha256':sha256(after).hexdigest(),"
            "'mapped_image_sha256':sha256(bytes(self._mapping)).hexdigest()})\n"
            "    return returned\n"
            "def forbidden(*args,**kwargs): raise AssertionError('retained hosted owner entered')\n"
            "NativeAgentDescribe._checked_default_entry=observed\n"
            "HIAAgentService._reference_hia_describe=forbidden\n"
            "HIAAgentService._reference_call=forbidden\n"
            "worker._reference_run=forbidden\n"
            "try:\n    code=worker.main(sys.argv[1:])\n"
            "finally:\n    (folder/'native-entry-observations.json').write_text(json.dumps(entries,sort_keys=True)+'\\n')\n"
            "raise SystemExit(code)\n"
        )
        request = self.envelope(arguments, envelope_catalog=envelope_catalog)
        command = [sys.executable, "-I", "-S", "-B", "-c", script,
                   "--state-root", str(self.state), "--request-json-stdin",
                   "--native-helpers-manifest", str(self.bundle),
                   "--expected-native-helpers-sha256",
                   self.bundle_sha256 if expected_pin is None else expected_pin,
                   "--expected-worker-sha256", self.pins["worker_sha256"],
                   "--expected-backend-sha256", self.pins["backend_sha256"],
                   "--expected-catalog-sha256", self.pins["catalog_sha256"]]
        raw = wire(request)
        run = subprocess.run(command, input=raw, capture_output=True, cwd=ROOT,
                             env=self.clean_env, timeout=60)
        (output / "stdin").write_bytes(raw)
        (output / "stdout").write_bytes(run.stdout)
        (output / "stderr").write_bytes(run.stderr)
        (output / "command.json").write_bytes(wire({
            "argv": command, "returncode": run.returncode,
            "stdin_sha256": sha256(raw).hexdigest(),
            "stdout_sha256": sha256(run.stdout).hexdigest(),
            "stderr_sha256": sha256(run.stderr).hexdigest()}))
        entries = json.loads((output / "native-entry-observations.json").read_bytes())
        for entry in entries:
            self.assertEqual(entry["mapped_image_sha256"], self.image_record["image_sha256"])
            self.assertEqual(entry["return_u64"], entry["output_bytes"])
        if expected_pin is not None:
            return run, entries
        self.assertEqual(run.returncode, 0, run.stderr.decode(errors="replace"))
        self.assertEqual(run.stderr, b"")
        report = json.loads(run.stdout)
        self.assertIs(report["complete"], True)
        self.assertEqual(report["request_sha256"], request["request_sha256"])
        self.assertEqual(report["native_helpers_sha256"], self.bundle_sha256)
        for key in ("worker_sha256", "backend_sha256"):
            self.assertEqual(report[key], self.pins[key])
        self.assertEqual(report["catalog_sha256"], request["catalog_sha256"])
        return report, entries

    def original_result(self, arguments):
        from hepta.hia_agent_service import HIAAgentService
        with native_helpers_scope(str(self.bundle), self.bundle_sha256):
            service = HIAAgentService(self.state)
            try:
                return HIAAgentService._reference_hia_describe(service, arguments)
            finally:
                service.close()

    def test_actual_stdio_all_sections_use_native_body_request_report_and_journal(self):
        for section in ("manifest", "language", "backend", "examples", "diagnostics", "plans"):
            with self.subTest(section=section):
                arguments = {"section": section,
                             "observation_key": "native-describe/section/" + section}
                expected = self.original_result(arguments)
                report, entries = self.call(arguments)
                self.assertEqual(report["response"]["status"], "completed", report)
                self.assertEqual(wire(report["response"]["result"]), wire(expected))
                self.assertEqual(len(entries), 2)
                first_entry = self.case / ("call-" + str(self.sequence)) / "entry-0.output"
                self.assertEqual(json.loads(first_entry.read_bytes()),
                                 {"language_schema": "hepta.hia.program.v8"})

    def test_fresh_process_replay_keeps_original_result_and_does_not_enter_body(self):
        arguments = {"section": "manifest", "observation_key": "native-describe/restart"}
        first, entries = self.call(arguments)
        self.assertEqual(first["response"]["status"], "completed", first)
        self.assertEqual(len(entries), 2)
        replay, entries = self.call(arguments)
        self.assertEqual(replay["response"], first["response"])
        self.assertEqual(entries, [])
        conflict, entries = self.call({**arguments, "section": "language"})
        self.assertEqual(conflict["response"]["error"]["code"], "E_HIA_REQUEST_CONFLICT")
        self.assertEqual(entries, [])
        with sqlite3.connect(self.state / "state.sqlite3") as db:
            self.assertEqual(db.execute("SELECT count(*) FROM requests").fetchone()[0], 1)

    def test_original_cursor_profile_and_catalog_refusals_remain_distinct(self):
        cases = (
            ({"cursor": "no-next-page"}, "E_HIA_CURSOR", 1, "correct_input"),
            ({"backend_profile": "unavailable"}, "E_HIA_PROFILE", 1, "correct_input"),
            ({"backend_profile": "hia.scalar-module-slots.v1-linux-x86_64"},
             "E_HIA_PROFILE", 1, "choose_supported_profile"),
            ({"language_schema": "unknown"}, "E_HIA_OPCODE", 1, "correct_input"),
            ({"language_schema": "未知"}, "E_HIA_OPCODE", 1, "correct_input"),
        )
        for number, (change, code, count, retry) in enumerate(cases):
            arguments = {"section": "backend",
                         "observation_key": "native-describe/refusal/" + str(number), **change}
            with self.subTest(change=change):
                report, entries = self.call(arguments)
                self.assertEqual(report["response"]["error"]["code"], code, report)
                self.assertEqual(report["response"]["error"]["retry_action"], retry)
                if code == "E_HIA_OPCODE":
                    self.assertEqual(report["response"]["error"]["message"],
                                     "catalog requires an exact primitive schema")
                self.assertEqual(len(entries), count)
        # Catalog identity belongs to the real Worker envelope, not to
        # hia_describe's closed arguments. Keep its original admission error.
        self.state = self.case / "stale-catalog-state"
        report, entries = self.call(
            {"section": "backend", "observation_key": "native-describe/refusal/catalog"},
            envelope_catalog="0" * 64)
        self.assertEqual(report["response"]["error"]["code"], "E_HIA_CATALOG_STALE")
        self.assertEqual(report["response"]["error"]["retry_action"], "correct_input")
        self.assertEqual(entries, [])
        self.assertFalse(self.state.exists())

    def test_wrong_bundle_pin_refuses_before_state_or_any_describe_entry(self):
        run, entries = self.call({"section": "manifest"}, expected_pin="0" * 64)
        self.assertNotEqual(run.returncode, 0)
        self.assertEqual(entries, [])
        self.assertFalse(self.state.exists())

    def test_real_native_bytes_enforce_foreign_result_and_full_output_extent(self):
        from hepta.hia_agent_describe_native import _facts
        from hepta.hia_opcodes import opcode_catalog
        import ctypes
        with native_helpers_scope(str(self.bundle), self.bundle_sha256):
            native = selected_agent_describe()
            service = service_fixture(self.case / "foreign-state")
            try:
                profile, artifact = service.store.profile("hepta.hia.program.v8",
                                                           opcode_catalog("hepta.hia.program.v8"))
                packet = {"phase": 1, "arguments": {"section": "manifest"},
                          "environment": _facts(service), "language_profile": profile,
                          "language_artifact": artifact}
                wrong = json.loads(wire(packet)); wrong["language_artifact"]["sha256"] = "0" * 64
                self.assertEqual(native._run(wire(wrong))["native_error"]["code"],
                                 "E_HIA_DESCRIBE_NATIVE_CUSTODY")
                raw = wire(packet)
                source = ctypes.create_string_buffer(raw)
                output = ctypes.create_string_buffer(128)
                scratch = ctypes.create_string_buffer(128)
                canary = bytes(range(64))
                ctypes.memmove(output, canary, len(canary))
                ctypes.memmove(scratch, canary, len(canary))
                code = native._checked_default_entry(source, len(raw), output, 64, scratch, 64)
                self.assertEqual(code, 0xfffffffd)
                self.assertEqual(output.raw[:64], canary)
                self.assertEqual(scratch.raw[:64], canary)
            finally:
                service.store.db.close()
