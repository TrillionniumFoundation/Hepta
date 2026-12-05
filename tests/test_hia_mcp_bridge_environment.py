"""Actual generated-HIA caller controls; no SSH, native child or model effects."""
from __future__ import annotations
import ast
import copy
import hashlib
import importlib
import importlib.util
import json
import os
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASE = Path(os.environ.get("HEPTA_ENVIRONMENT_CONTROL_SOURCE", str(ROOT))).resolve(strict=True)
sys.path.insert(0, str(BASE))
from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.generate_hia_mcp_job_bridge import document

NONE = (1 << 64) - 1
ARENA = 67108864
RAW = 1048576
PROFILE = "explicit-request-v1"

def put(data, at, value):
    struct.pack_into("<Q", data, at, value)
def get(data, at):
    return struct.unpack_from("<Q", data, at)[0]
def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()

class Pairs(list):
    pass

class Arena:
    """The documented 72-byte decoder layout, including original wire spans."""
    def __init__(self, state, value):
        self.w = state
        self.records = 0
        self.strings = 65536
        self.raw = bytearray()
        self.add(value)
        state[RAW:RAW+len(self.raw)] = self.raw
        put(state,72,RAW)
        put(state,80,len(self.raw))

    def string(self, text):
        raw = text.encode()
        at = self.strings
        self.strings += len(raw) + 1
        self.w[ARENA+at:ARENA+at+len(raw)] = raw
        return at, len(raw)

    def add(self, value, key=None):
        index = self.records
        self.records += 1
        at = ARENA + 64 + index * 72
        put(self.w,at+16,NONE)
        if key is not None:
            pointer, size = self.string(key)
            put(self.w,at+40,pointer)
            put(self.w,at+48,size)
        start = len(self.raw)
        if value is None:
            kind, raw = 0, b"null"
        elif value is False:
            kind, raw = 1, b"false"
        elif value is True:
            kind, raw = 2, b"true"
        elif type(value) is int:
            kind, raw = 3, str(value).encode()
        elif isinstance(value,str):
            kind, raw = 4, canonical(value)
            pointer,size=self.string(value)
            put(self.w,at+24,pointer)
            put(self.w,at+32,size)
        else:
            object_value = isinstance(value,(dict,Pairs))
            kind = 6 if object_value else 5
            children = list(value.items()) if isinstance(value,dict) else (
                list(value) if object_value else [(None,x) for x in value])
            put(self.w,at+24,NONE)
            put(self.w,at+32,len(children))
            self.raw += b"{" if object_value else b"["
            previous = None
            for offset,(child_key,child_value) in enumerate(children):
                if offset:
                    self.raw += b","
                if object_value:
                    self.raw += canonical(child_key)+b":"
                child = self.add(child_value,child_key)
                if previous is None:
                    put(self.w,at+24,child)
                else:
                    put(self.w,ARENA+64+previous*72+16,child)
                previous = child
            self.raw += b"}" if object_value else b"]"
            raw = None
        if raw is not None:
            self.raw += raw
        put(self.w,at,kind)
        put(self.w,at+56,start)
        put(self.w,at+64,len(self.raw)-start)
        if kind <= 3:
            put(self.w,at+24,start)
            put(self.w,at+32,len(self.raw)-start)
        return index

def import_file(name, path):
    spec = importlib.util.spec_from_file_location(name,path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

def authors(directory):
    common = import_file("tools.generate_hia_mcp_job_bridge_common",directory/"tools/generate_hia_mcp_job_bridge_common.py")
    provider = import_file("tools.generate_hia_mcp_job_bridge_provider",directory/"tools/generate_hia_mcp_job_bridge_provider.py")
    process = import_file("tools.generate_hia_mcp_job_bridge_process",directory/"tools/generate_hia_mcp_job_bridge_process.py")
    return common, provider, process

class Compiled:
    def __init__(self, author, label):
        source = author.source()
        self.source = source
        assembly = render_assembly(document(source,label))
        self.checked = assemble_program(assembly)
        self.functions = dict(zip([n.name for n in ast.parse(source).body],self.checked.as_dict()["functions"]))
        self.assembly = assembly

    def call(self, state, name, *tail):
        w = _View(_Owner(-3,state),True)
        output = _View(_Owner(-2,bytearray(128)),True)
        arguments = [output,w] if name == "binding_frame" else [w]
        machine = _Machine(self.checked,100000000,256<<20,None,128)
        return machine.invoke(self.functions[name],arguments+list(tail))[0]

    def advance(self, state):
        output = bytearray(128)
        arguments = [_View(_Owner(-1, bytearray()), False),
                     _View(_Owner(-2, output), True), _View(_Owner(-3, state), True)]
        machine = _Machine(self.checked, 100000000, 256 << 20, None, 128)
        result = machine.invoke(self.functions["advance"], arguments)[0]
        return result, bytes(output)

class Fixture:
    def __init__(self, common):
        self.common = common
        self.w = bytearray(68<<20)
        put(self.w,64,262144)
        for role in range(1,9):
            self.w[4112+(role-1)*64:4144+(role-1)*64] = bytes.fromhex("a"*64)
        self.profile = {
            "host":"worker","python_executable":"/usr/bin/python3",
            "working_directory":"/srv/hepta","state_root":"/srv/hia-state",
            "artifact_roots":["/srv/input"],"worker_sha256":"a"*64,
            "backend_sha256":"b"*64,"catalog_sha256":"c"*64,
            "timeout_seconds":120,"memory_max_bytes":1073741824,
        }
        self.slot("catalog",b"c"*64)

    def slot(self, name, raw):
        start = get(self.w,64)
        self.w[start:start+len(raw)] = raw
        put(self.w,self.common.SLOT[name],start)
        put(self.w,self.common.SLOT[name]+8,len(raw))
        put(self.w,64,start+len(raw)+1)

    def admission(self, compiled, value=None):
        Arena(self.w,self.profile if value is None else value)
        return compiled.call(self.w,"profile")

    def binding(self, compiled):
        self.slot("transport_digest",b"d"*64)
        self.slot("worker",b'{"original":"worker stdin"}\n')
        assert compiled.call(self.w,"binding_frame") == 6
        slot=self.common.SLOT["binding"]
        return bytes(self.w[get(self.w,slot):get(self.w,slot)+get(self.w,slot+8)])

    def metadata(self, compiled):
        for key,value in {
            "job_id":b"original-job","job_directory":b"/state/jobs/original-job",
            "job_digest":b"e"*64,"unit":b"original-unit","entry_path":b"/installed/hia-job-entry",
            "allowed_cwd":b'["/srv/hepta"]',"allow_network":b"false","allow_fallback":b"false"
        }.items():
            self.slot(key,value)
        finish=compiled.call(self.w,"metadata")
        return bytes(self.w[self.common.C["JSON"]:finish])

class CallerEnvironmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_common,old_provider,old_process=authors(ROOT/"tests/fixtures/hia_mcp_environment_c379")
        cls.old_provider=Compiled(old_provider,"mcp_job_bridge_provider")
        cls.old_process=Compiled(old_process,"mcp_job_bridge_process")
        cls.common,provider,process=authors(ROOT)
        cls.provider=Compiled(provider,"mcp_job_bridge_provider")
        cls.process=Compiled(process,"mcp_job_bridge_process")
        destination=ROOT/"examples/hia_bootstrap"
        if (destination/"mcp_job_bridge_provider.hepta").read_text() != cls.provider.assembly:
            raise AssertionError("checked-in provider differs from its author")
        if (destination/"mcp_job_bridge_process.hepta").read_text() != cls.process.assembly:
            raise AssertionError("checked-in process differs from its author")

    def test_all_original_slot_and_field_ordinals_remain_exact(self):
        for name,value in self.old_common.SLOT.items():
            self.assertEqual(self.common.SLOT[name],value)
        for name,value in self.old_common.FIELD.items():
            self.assertEqual(self.common.FIELD[name],value)

    def test_absent_profile_preserves_complete_old_binding_and_metadata(self):
        old=Fixture(self.old_common)
        current=Fixture(self.common)
        self.assertEqual(old.admission(self.old_provider),1)
        self.assertEqual(current.admission(self.provider),1)
        self.assertEqual(old.binding(self.old_provider),current.binding(self.provider))
        self.assertEqual(old.metadata(self.old_process),current.metadata(self.process))

    def test_explicit_profile_is_in_complete_binding_and_start_metadata(self):
        old=Fixture(self.old_common)
        current=Fixture(self.common)
        current.profile["hia_environment_profile"]=PROFILE
        self.assertEqual(old.admission(self.old_provider),1)
        self.assertEqual(current.admission(self.provider),1)
        old_raw=old.binding(self.old_provider)
        selected_raw=current.binding(self.provider)
        expected=json.loads(old_raw)
        expected["hia_environment_profile"]=PROFILE
        self.assertEqual(selected_raw,canonical(expected))
        self.assertNotEqual(hashlib.sha256(selected_raw).digest(),hashlib.sha256(old_raw).digest())
        selected=json.loads(current.metadata(self.process))
        original=json.loads(old.metadata(self.old_process))
        self.assertEqual(selected.pop("hia_environment_profile"),PROFILE)
        self.assertEqual(selected,original)
        self.assertEqual(selected["env"],{"HIA_TRANSPORT_ARGUMENTS_SHA256":"d"*64,"LC_ALL":"C.UTF-8"})

    def test_invalid_and_null_profile_are_rejected_by_actual_hia(self):
        for value in (None,False,True,0,"","inherit-v1","explicit-request-v2",[],{}):
            f=Fixture(self.common)
            f.profile["hia_environment_profile"]=value
            self.assertEqual(f.admission(self.provider),0,repr(value))

    def test_duplicate_selected_profile_is_rejected_by_actual_hia(self):
        for values in ((PROFILE,PROFILE),(None,PROFILE),(PROFILE,None)):
            f=Fixture(self.common)
            pairs=Pairs(list(f.profile.items())+[("hia_environment_profile",x) for x in values])
            self.assertEqual(f.admission(self.provider,pairs),0,repr(values))

    def test_explicit_profile_requires_native_operator_config(self):
        for explicit in (False,True):
            f=Fixture(self.common)
            if explicit:
                f.profile["hia_environment_profile"]=PROFILE
            self.assertEqual(f.admission(self.provider),1)
            host={"platform":"linux","execution_mode":"operator","allow_execute":True,
                  "allow_write":True,"ssh_target":"configured-only","remote_state_dir":"/state",
                  "allowed_cwd_prefixes":["/srv/hepta"],"allow_job_network":False,
                  "allow_detached_fallback":False}
            Arena(f.w,host)
            self.assertEqual(self.provider.call(f.w,"host"),int(not explicit))
            host["native_jobs"]={field:{"executable":"/installed/"+role,"sha256":"a"*64}
                for field,role in (("entry","hia-job-entry"),("submit","hia-job-submit"),
                                   ("observation","hia-job-observation"),("cancel","hia-job-cancel"),
                                   ("launcher","hia-job-launch"))}
            Arena(f.w,host)
            self.assertEqual(self.provider.call(f.w,"host"),1)
            host["execution_mode"]="isolated"
            Arena(f.w,host)
            self.assertEqual(self.provider.call(f.w,"host"),int(not explicit))


class NativeSelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.common, provider, _ = authors(ROOT)
        cls.provider = Compiled(provider, "mcp_job_bridge_provider")
        cls.sha = assemble_program((ROOT / "examples/hia_bootstrap/sha256_stream.hepta").read_bytes())
        cls.terminal = assemble_program((ROOT / "examples/hia_bootstrap/mcp_terminal_admission.hepta").read_bytes())

    def prepared(self, helpers, arguments):
        fixture = Fixture(self.common)
        if helpers is not None:
            fixture.profile.update(native_helpers_manifest="/installed/native-helpers.json",
                                   native_helpers_sha256=helpers)
        self.assertEqual(fixture.admission(self.provider), 1)
        for name, raw in (("arguments", canonical(arguments)), ("tool", b'"hia_verify"'),
                          ("profile_digest", b"d" * 64), ("request_digest", b"e" * 64)):
            fixture.slot(name, raw)
        # Enter the actual continuation after its original binding child.
        # The fixture owns only that child's already-validated identity result.
        put(fixture.w, 0, 11)
        put(fixture.w, 624, 72)
        at = self.common.C["CHILD_OUT"]
        fixture.w[at:at + 72] = b"HIAJDO01" + b"f" * 64
        return fixture

    def selection(self, fixture):
        packets = []
        for _ in range(4):
            result, output = self.provider.advance(fixture.w)
            if result == 6:
                self.assertEqual((get(fixture.w, 16), get(fixture.w, 0)), (2, 0))
                self.assertEqual([packet[0] for packet in packets], [0, 1, 2])
                slot = self.common.SLOT["expected"]
                raw = bytes(fixture.w[get(fixture.w, slot):get(fixture.w, slot) + get(fixture.w, slot + 8)])
                return raw, packets
            self.assertEqual(result, 3)
            size = get(output, 0)
            self.assertGreaterEqual(size, 1)
            self.assertLessEqual(size, 65537)
            source = self.common.C["SHA_INPUT"]
            wire = bytes(fixture.w[source:source + size])
            packets.append(wire)
            work_at = self.common.C["SHA_WORK"]
            state = bytearray(fixture.w[work_at:work_at + 1184])
            digest = bytearray(32)
            machine = _Machine(self.sha, 2000000, 32 << 20, None, 128)
            value = machine.invoke(self.sha.as_dict()["functions"][0], [
                _View(_Owner(-1, bytearray(wire)), False),
                _View(_Owner(-2, digest), True), _View(_Owner(-3, state), True)])[0]
            fixture.w[work_at:work_at + 1184] = state
            target = self.common.C["SHA_OUTPUT"]
            fixture.w[target:target + 32] = digest
            put(fixture.w, 8, value)
        self.fail("provider did not finish its original SHA continuation")

    def test_actual_hia_hashes_the_admitted_selection_and_preserves_original_fields(self):
        for helpers in (None, "1" * 64, "a" * 64):
            with self.subTest(helpers=helpers):
                fixture = self.prepared(helpers, {"claims": ["core_admission"]})
                raw, packets = self.selection(fixture)
                selected = {"schema": "hepta.hia.agent.proof-native-selection.v1",
                            "native_helpers_sha256": helpers}
                self.assertEqual(packets, [b"\0", b"\1" + canonical(selected), b"\2"])
                expected = json.loads(raw)
                self.assertEqual(raw, canonical(expected))
                self.assertEqual(expected.pop("native_selection_sha256"),
                                 hashlib.sha256(canonical(selected)).hexdigest())
                self.assertEqual(expected, {
                    "arguments": {"claims": ["core_admission"]},
                    "backend_sha256": "b" * 64, "catalog_sha256": "c" * 64,
                    "native_helpers_sha256": helpers, "profile_sha256": "d" * 64,
                    "request_sha256": "e" * 64, "tool": "hia_verify", "worker_sha256": "a" * 64})
                self.assertEqual(get(fixture.w, 800), 120)

    def test_failed_hash_transition_never_enters_the_registry_or_publishes_expected(self):
        for phase, value in ((12, 1), (12, 4294967293), (13, 1),
                             (13, 4294967293), (14, 0), (14, 31), (14, 33)):
            with self.subTest(phase=phase, value=value):
                fixture = self.prepared("1" * 64, {})
                put(fixture.w, 0, phase)
                put(fixture.w, 8, value)
                result, _ = self.provider.advance(fixture.w)
                self.assertEqual(result, 0)
                self.assertEqual(get(fixture.w, self.common.SLOT["expected"] + 8), 0)
                self.assertNotEqual(get(fixture.w, 16), 2)

    def test_actual_provider_selection_passes_terminal_and_foreign_or_missing_scope_refuses(self):
        from tests.test_hia_elf_linker import reference
        validation = {"id": "profile", "sha256": "d" * 64}
        candidate = {"id": "candidate", "sha256": "b" * 64, "uri": "hia://artifacts/candidate"}
        subject = {"kind": "canonical_lowering", "backend_profile": validation,
                   "lowering_profile": validation}
        arguments = {"subject": subject, "candidate": candidate, "base_program": None,
                     "context": validation, "validation_profile": validation,
                     "claims": ["core_admission"]}
        for helpers in (None, "1" * 64, "a" * 64):
            fixture = self.prepared(helpers, arguments)
            raw, _ = self.selection(fixture)
            expected = json.loads(raw)
            installation = {name: expected[name] for name in
                            ("worker_sha256", "backend_sha256", "catalog_sha256")}
            if helpers is not None:
                installation["native_helpers_sha256"] = helpers
            check = {"claim": "core_admission", "property": {"id": "core_admission"},
                     "subject": dict(subject, candidate=candidate, context=validation, base_core_sha256=None),
                     "profile": validation, "validator": validation,
                     "checker": {"installation": installation,
                                 "native_selection_sha256": expected["native_selection_sha256"]}}
            response = {"status": "completed", "result": {
                "candidate": candidate, "subject": subject, "checks": [check]}}
            report = {key: value for key, value in expected.items()
                      if key not in ("arguments", "native_selection_sha256")}
            report.update(schema="hia-agent-worker-report-v1", complete=True, response=response)
            envelope = {"expected": expected, "report": report, "exit_code": 0}
            count, output = reference(self.terminal, canonical(envelope), capacity=1 << 15, workspace=1 << 15)
            self.assertEqual((count, output[:count]), (len(canonical(response)), canonical(response)))
            foreign = hashlib.sha256(canonical({"schema": "hepta.hia.agent.proof-native-selection.v1",
                "native_helpers_sha256": "2" * 64})).hexdigest()
            for selected in (None, "0" * 64, foreign):
                changed = copy.deepcopy(envelope)
                checker = changed["report"]["response"]["result"]["checks"][0]["checker"]
                if selected is None:
                    del checker["native_selection_sha256"]
                else:
                    checker["native_selection_sha256"] = selected
                status, _ = reference(self.terminal, canonical(changed), capacity=1 << 15, workspace=1 << 15)
                self.assertGreaterEqual(status, 0xfffffff0)
            del envelope["expected"]["native_selection_sha256"]
            status, _ = reference(self.terminal, canonical(envelope), capacity=1 << 15, workspace=1 << 15)
            self.assertGreaterEqual(status, 0xfffffff0)

if __name__=="__main__":
    unittest.main(verbosity=2)

