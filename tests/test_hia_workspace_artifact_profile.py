"""Finite file/protocol controls only: no native image, parent or package qualified."""
import base64
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256 as oracle_sha256
import json
import os
from pathlib import Path
import stat
import struct
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

from hepta import hia_artifact_delivery_protocol as protocol
from tools import hia_workspace_artifact_transport as transport
from tools import hia_workspace_artifact_profile as profile


def fixture_image():
    # Descriptor grammar data, not an executable fixture; it is never launched.
    raw = bytearray(512)
    raw[:16] = b"\x7fELF\x02\x01\x01" + bytes(9)
    struct.pack_into("<HHIQQQIHHHHHH", raw, 16, 2, 62, 1, 0x400000 + 352,
                     64, 0, 0, 64, 56, 3, 0, 0, 0)
    for index, row in enumerate((
        (1, 5, 0, 0x400000, 0x400000, len(raw), len(raw), 4096),
        (0x6474e551, 6, 0, 0, 0, 0, 0, 16),
        (4, 4, 232, 0x400000 + 232, 0x400000 + 232, 120, 120, 4),
    )):
        struct.pack_into("<II6Q", raw, 64 + index * 56, *row)
    struct.pack_into("<III", raw, 232, 9, 96, 1)
    raw[244:256] = b"HIADELIV\0" + bytes(3)
    struct.pack_into("<12Q", raw, 256, protocol.DESCRIPTOR_MAGIC, 1,
                     0x400000 + 352, 0x400000 + 384, 16, 128, 96, 24, 0, 0, 63, 0)
    return bytes(raw)


def ack(nonce, operation, stdout, payload_size, *, status=1, code=0, facts=None):
    if facts is None:
        facts = protocol.PREFIX_COMPLETE
        if status == protocol.RETURNED:
            facts |= protocol.STDOUT_STARTED | protocol.STDOUT_COMPLETE
    values = [protocol.ACK_MAGIC, 1, *struct.unpack("<2Q", nonce), operation,
              status, code, 20, payload_size, len(stdout), facts, 0, 0, 0, 0, protocol.ACK_END]
    raw = bytearray(struct.pack("<16Q", *values))
    raw[104:120] = oracle_sha256(raw[:104]).digest()[:16]
    return bytes(raw)


class FixtureCalls:
    """Ordinary in-memory test oracle. It has no native/capability authority."""
    def __init__(self, change=None):
        self.change, self.calls, self.values = change, [], {}

    def native(self, code, arguments, payload, **kwargs):
        self.calls.append((code, list(arguments), payload))
        operation, root, key = arguments
        nonce, data = payload[:16], payload[16:]
        number = {"store-put": 4, "store-get": 5, "store-hash": 6}[operation]
        if operation == "store-get":
            if key not in self.values:
                raw, rc, state = b"", 15, protocol.REFUSED
                size = 0
            else:
                raw, rc, state = self.values[key], 0, protocol.RETURNED
                size = len(raw)
        else:
            hexdigest = oracle_sha256(data).hexdigest()
            raw = json.dumps({"sha256": hexdigest, "bytes": len(data)}, separators=(",", ":")).encode() + b"\n"
            if operation == "store-put":
                self.values[hexdigest] = data
            rc, state, size = 0, protocol.RETURNED, len(data)
        result = transport.NativeResult(rc, raw, ack(nonce, number, raw, size, status=state, code=rc),
                                        {"fixture_only": True, "index": len(self.calls) - 1})
        return self.change(result, nonce, number, data) if self.change else result


class RealFiles:
    """Small actual ordinary files; this does not emulate parent qualification."""
    def __init__(self):
        self.seen = {}
        self.after_read = None

    def file(self, path, *, maximum=64 << 20, mode=None, raw=False, multiple_links=False):
        path = Path(path)
        before = path.stat(follow_symlinks=False)
        if not stat.S_ISREG(before.st_mode) or before.st_size > maximum:
            raise ValueError("ordinary file shape")
        if mode is not None and stat.S_IMODE(before.st_mode) != mode:
            raise ValueError("ordinary file mode")
        data = path.read_bytes()
        after = path.stat(follow_symlinks=False)
        value = transport.full_stat(after), data
        if transport.full_stat(before) != value[0]:
            raise ValueError("ordinary file changed")
        if str(path) in self.seen and self.seen[str(path)] != value:
            raise ValueError("sticky physical mismatch")
        self.seen[str(path)] = value
        if self.after_read:
            self.after_read(path)
        return data if raw else {**transport.pin(data), "physical": list(value[0])}

    def directory(self, path, names):
        if set(os.listdir(path)) != names:
            raise ValueError("whole directory names changed")


def good_owner_request(start=1000, end=20_000_001_000):
    return {"schema": transport.OWNER_SCHEMA, "started_ns": start, "deadline_ns": end,
            "qualification_seconds": (end - start) / 1e9, "cleanup_seconds": 3,
            "implementation_sha256": transport.OWNER_SHA256}


def good_owner_result(request, raw, code=0):
    return {"schema": transport.OWNER_SCHEMA, "request_sha256": transport.pin(raw)["sha256"],
            "implementation_sha256": transport.OWNER_SHA256, "supervisor_pid": 23,
            "qualification_started": True, "subreaper_enabled": True,
            "exit_observed_before_deadline": True, "timed_out": False, "event_overflow": False,
            "interrupted_signals": [], "returncode": code,
            "status": "OWNED_PROCESS_COMPLETED" if code == 0 else "QUALIFICATION_FAILED",
            "qualification_seconds": request["qualification_seconds"], "cleanup_seconds": 3,
            "events": [{"kind": "qualification_exit_observed", "monotonic_ns": request["started_ns"] + 1}],
            "cleanup": {"complete": True, "observed_echild": True, "leader_reaped": True,
                        "deadline_exceeded": False, "remaining_direct_children": [], "errors": []}}


class ArtifactProtocolControls(unittest.TestCase):
    def store(self, change=None):
        calls = FixtureCalls(change)
        return transport.NativeArtifactStore(fixture_image(), "/neutral-cas", protocol, calls), calls

    def test_native_protocol_shape_put_hash_get_and_explicit_dedup(self):
        store, calls = self.store()
        payload = b"ordinary fixture bytes"
        expected = {"sha256": oracle_sha256(payload).hexdigest(), "bytes": len(payload)}
        self.assertEqual(store.hash(payload), expected)
        self.assertEqual(store.put(payload), expected)
        self.assertEqual(store.put(payload), expected)
        self.assertEqual(store.get(expected["sha256"]), payload)
        self.assertEqual([row["operation"] for row in store.rows],
                         ["store-hash", "store-put", "store-put", "store-get"])
        self.assertEqual(len(calls.calls), 4)
        for code, arguments, wire in calls.calls:
            self.assertEqual(code, protocol.private_executable(fixture_image()))
            self.assertGreaterEqual(len(wire), 16)
            self.assertEqual(arguments[1], "/neutral-cas")
        self.assertTrue(all(row["native"]["fixture_only"] for row in store.rows))

    def test_empty_payload_and_small_boundary_lengths(self):
        for size in (0, 1, 63, 64, 65, 4096):
            with self.subTest(size=size):
                store, calls = self.store()
                raw = bytes((x * 17) % 256 for x in range(size))
                receipt = store.put(raw)
                self.assertEqual(store.get(receipt["sha256"]), raw)

    def test_original_payload_quota_and_exact_types_before_dispatch(self):
        store, calls = self.store()
        for invalid in (bytearray(b"a"), memoryview(b"a"), "a", True, None):
            with self.assertRaises(ValueError):
                store.put(invalid)
        with self.assertRaises(ValueError):
            store.put(bytes((64 << 20) + 1))
        self.assertEqual(calls.calls, [])

    def test_get_digest_exact_input_and_no_payload(self):
        store, calls = self.store()
        for invalid in ("", "0" * 63, "G" * 64, "A" * 64, b"0" * 64, True, None):
            with self.assertRaises(ValueError):
                store.get(invalid)
        with self.assertRaises(ValueError):
            store._call("store-get", b"extra", "0" * 64)
        with self.assertRaises(ValueError):
            store._call("store-put", b"", "0" * 64)
        self.assertEqual(calls.calls, [])

    def test_refusal_is_acknowledged_and_not_automatic_replay(self):
        store, calls = self.store()
        with self.assertRaises(transport.NativeRefusal) as caught:
            store.get("0" * 64)
        self.assertEqual(caught.exception.acknowledgement.outcome, protocol.REFUSED)
        self.assertEqual(store.rows[0]["status"], "REFUSED")
        self.assertFalse(store.unknown)
        self.assertEqual(len(calls.calls), 1)

    def test_missing_ack_after_actual_fixture_mutation_is_sticky_unknown(self):
        def change(result, *unused):
            return transport.NativeResult(result.returncode, result.stdout, b"", result.record)
        store, calls = self.store(change)
        with self.assertRaises(transport.UnknownArtifact):
            store.put(b"possibly stored")
        self.assertEqual(len(calls.values), 1)
        self.assertTrue(store.unknown)
        with self.assertRaises(ValueError):
            store.put(b"possibly stored")
        self.assertEqual(len(calls.calls), 1)
        self.assertEqual(store.rows[0]["status"], "UNKNOWN")

    def test_wrong_nonce_operation_count_or_exit_cannot_close(self):
        def mutated(kind):
            def change(result, nonce, number, data):
                if kind == "nonce":
                    stderr = ack(bytes(16), number, result.stdout, len(data))
                elif kind == "operation":
                    stderr = ack(nonce, 5, result.stdout, len(data))
                elif kind == "count":
                    stderr = ack(nonce, number, result.stdout, len(data) + 1)
                elif kind == "unknown":
                    stderr = ack(nonce, number, result.stdout, len(data), status=protocol.UNCONFIRMED)
                else:
                    return transport.NativeResult(True, result.stdout, result.stderr, result.record)
                return transport.NativeResult(result.returncode, result.stdout, stderr, result.record)
            return change
        for kind in ("nonce", "operation", "count", "unknown", "typed-exit"):
            with self.subTest(kind=kind):
                store, calls = self.store(mutated(kind))
                with self.assertRaises(transport.UnknownArtifact):
                    store.put(b"abc")
                self.assertTrue(store.unknown)
                self.assertEqual(len(calls.calls), 1)

    def test_invalid_public_receipts_never_gain_terminal_from_ack_alone(self):
        bad = [
            b'{"sha256":"' + b"a" * 64 + b'","bytes":true}',
            b'{"sha256":"' + b"a" * 64 + b'","bytes":1,"bytes":1}',
            b'{"sha256":"' + b"a" * 64 + b'","bytes":1,"extra":0}',
            b'{"sha256":"ABC","bytes":1}',
            b'{"sha256":"' + b"a" * 64 + b'","bytes":2}',
            b'{"sha256":"' + b"a" * 64 + b'","bytes":NaN}',
            b'[]',
        ]
        for raw in bad:
            def change(result, nonce, number, data):
                return transport.NativeResult(0, raw, ack(nonce, number, raw, len(data)), result.record)
            with self.subTest(raw=raw):
                store, calls = self.store(change)
                with self.assertRaises(transport.UnknownArtifact):
                    store.put(b"x")
                self.assertTrue(store.unknown)

    def test_bad_native_descriptor_refused_before_any_call(self):
        for offset in (0, 24, 80, 232, 256, 272, 336):
            image = bytearray(fixture_image());image[offset] ^= 1
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                transport.NativeArtifactStore(bytes(image), "/neutral-cas", protocol, FixtureCalls())

    def test_only_metadata_hash_in_adapter_payload_dispatch(self):
        import ast
        tree = ast.parse(Path(transport.__file__).read_text())
        cls = next(row for row in tree.body if isinstance(row, ast.ClassDef) and row.name == "NativeArtifactStore")
        calls = [row for row in ast.walk(cls) if isinstance(row, ast.Call)]
        self.assertFalse(any(isinstance(row.func, ast.Name) and row.func.id in ("sha256", "sha1", "pin") for row in calls))
        self.assertFalse(any(isinstance(row.func, ast.Attribute) and row.func.attr in ("read_bytes", "write_bytes", "copyfile") for row in calls))


class OwnerBoundaryControls(unittest.TestCase):
    def test_registered_20_and_1800_intervals_use_exact_absolute_end(self):
        for seconds in (20, 1800):
            request = good_owner_request(7, 7 + seconds * 1_000_000_000)
            self.assertEqual(transport.owner_interval(transport.encoded(request), now_ns=8,
                             maximum_seconds=seconds), request)

    def test_missing_expired_extended_or_typed_clock_is_rejected(self):
        request = good_owner_request()
        mutations = [
            ("started_ns", True), ("started_ns", 1.0), ("deadline_ns", True),
            ("deadline_ns", request["deadline_ns"] + 1),
            ("qualification_seconds", True), ("qualification_seconds", 21),
            ("cleanup_seconds", 3.0), ("cleanup_seconds", 4),
            ("implementation_sha256", "0" * 64),
        ]
        for key, value in mutations:
            changed = {**request, key: value}
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                transport.owner_interval(transport.encoded(changed), now_ns=1001, maximum_seconds=20)
        for now in (True, 999, request["deadline_ns"], request["deadline_ns"] + 1):
            with self.subTest(now=now), self.assertRaises(ValueError):
                transport.owner_interval(transport.encoded(request), now_ns=now, maximum_seconds=20)

    def test_settled_owner_success_and_refusal_are_distinct(self):
        request = good_owner_request();raw = transport.encoded(request)
        for rc in (0, 15, 65):
            result = good_owner_result(request, raw, rc)
            transport.closed_owner(result, request, raw, 23, 0 if rc == 0 else 1)

    def test_unknown_cleanup_wrong_request_and_late_exit_never_close(self):
        request = good_owner_request();raw = transport.encoded(request)
        base = good_owner_result(request, raw)
        changes = [
            ("cleanup.complete", False), ("cleanup.observed_echild", False),
            ("cleanup.leader_reaped", False), ("cleanup.deadline_exceeded", True),
            ("cleanup.remaining_direct_children", [43]), ("cleanup.errors", ["unreaped"]),
            ("timed_out", True), ("subreaper_enabled", False), ("qualification_started", False),
            ("exit_observed_before_deadline", False), ("event_overflow", True),
            ("interrupted_signals", [15]), ("request_sha256", "0" * 64),
            ("supervisor_pid", True), ("returncode", True), ("status", "UNKNOWN"),
        ]
        for key, value in changes:
            changed = deepcopy(base)
            if "." in key:
                group, member = key.split(".");changed[group][member] = value
            else:
                changed[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                transport.closed_owner(changed, request, raw, 23, 0)
        for endpoint in (request["started_ns"] - 1, request["deadline_ns"], True):
            changed = deepcopy(base);changed["events"][0]["monotonic_ns"] = endpoint
            with self.subTest(endpoint=endpoint), self.assertRaises(ValueError):
                transport.closed_owner(changed, request, raw, 23, 0)

    def test_timeout_has_one_remaining_wait_and_keeps_original_identity(self):
        class Process:
            pid = 23
            args = ["neutral-owner"]
            returncode = None
            def __init__(self):
                self.waits, self.signals = [], []
            def wait(self, timeout):
                self.waits.append(timeout)
                raise subprocess.TimeoutExpired(self.args, timeout)
            def send_signal(self, value):
                self.signals.append(value)
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name)
            process = Process()
            calls = object.__new__(transport.OwnedCalls)
            calls.rows = [];calls.unknown = False;calls.captures = RealFiles()
            calls.live = types.SimpleNamespace(check=lambda: 6_000_000_000,
                request={"deadline_ns": 6_000_000_000}, owner_path=directory / "unused-owner.py")
            with patch.object(transport.subprocess, "Popen", return_value=process), \
                 patch.object(transport.time, "monotonic_ns", return_value=5_000_000_000):
                with self.assertRaises(transport.UnknownArtifact):
                    calls._owned(directory, ["unused"], 4_000_000_000)
            self.assertEqual(len(process.waits), 1)
            self.assertEqual(process.waits, [4.0])
            self.assertEqual(len(process.signals), 1)
            self.assertTrue(calls.unknown)
            self.assertEqual(len(calls.rows), 1)
            self.assertEqual(calls.rows[0]["deadline_ns"], 6_000_000_000)
            self.assertEqual(calls.rows[0]["supervisor_pid"], 23)
            self.assertTrue((directory / "owner.json.request.json").is_file())
            with self.assertRaises(ValueError):
                calls.native(fixture_image(), [], b"")
            self.assertEqual(len(calls.rows), 1)

    def test_post_owner_input_replacement_is_sticky_not_success(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            calls = object.__new__(transport.OwnedCalls)
            calls.rows=[];calls.unknown=False;calls.output=root;calls.captures=RealFiles()
            calls.shim=root/"unused.py"
            calls.live=types.SimpleNamespace(check=lambda:10**30)
            def closed(directory, command, started):
                row={"status":"CLOSED"};calls.rows.append(row)
                path=directory/"stdin";replacement=directory/"replacement"
                replacement.write_bytes(path.read_bytes());replacement.chmod(0o400)
                os.replace(replacement,path)
                return transport.NativeResult(0,b"",b"",row)
            calls._owned=closed
            with self.assertRaises(transport.UnknownArtifact):
                calls.native(fixture_image(), [], b"original")
            self.assertTrue(calls.unknown)
            self.assertEqual(calls.rows[0]["status"], "UNKNOWN")


    def test_actual_trace_text_and_selected_syscall_variants_are_closed(self):
        # The owner is a synthetic closed fixture. The transport really creates
        # and re-reads the ordinary trace file; no native process is dispatched.
        initial = b'41 execve("/proc/self/fd/7", ["native"], 0x0) = 0\n'
        cases = [("original", initial, False)]
        for syscall in ("execveat", "open", "openat", "openat2", "clone", "clone3", "fork", "vfork"):
            cases.append((syscall, initial + (b"41 " + syscall.encode() + b"(...) = -1 EPERM\n"), True))
        cases += [("second_exec", initial + initial, True),
                  ("missing_exec", b"41 +++ exited with 0 +++\n", True)]
        for name, observed, must_refuse in cases:
            with self.subTest(trace=name), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                calls = object.__new__(transport.OwnedCalls)
                calls.rows = [];calls.unknown = False;calls.output = root;calls.captures = RealFiles()
                calls.shim = root / "unused.py"
                calls.live = types.SimpleNamespace(check=lambda: 10**30)
                def closed(directory, command, started):
                    row = {"status": "CLOSED"};calls.rows.append(row)
                    (directory / "trace").write_bytes(observed)
                    return transport.NativeResult(0, b"", b"", row)
                calls._owned = closed
                if must_refuse:
                    with self.assertRaises(transport.UnknownArtifact):
                        calls.native(fixture_image(), [], b"workspace", trace="/neutral/strace")
                    self.assertTrue(calls.unknown)
                    self.assertEqual(calls.rows[0]["status"], "UNKNOWN")
                    with self.assertRaises(ValueError):
                        calls.native(fixture_image(), [], b"workspace", trace="/neutral/strace")
                    self.assertEqual(len(calls.rows), 1)
                else:
                    result = calls.native(fixture_image(), [], b"workspace", trace="/neutral/strace")
                    self.assertFalse(calls.unknown)
                    self.assertEqual(result.record["trace"]["sha256"], oracle_sha256(observed).hexdigest())
        import ast
        selected = [node.value for node in ast.walk(ast.parse(transport.NATIVE_SHIM))
                    if isinstance(node, ast.Constant) and type(node.value) is str
                    and node.value.startswith("trace=")]
        with self.subTest(trace="actual_strace_selection"):
            self.assertEqual(selected, [
                "trace=execve,execveat,open,openat,openat2,clone,clone3,fork,vfork"])



class RoleAndHostPathControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.depot = self.root / "depot";self.depot.mkdir()
        self.members = {}
        for index in range(366):
            name = "neutral-%03d" % index
            path = self.depot / name;path.write_bytes(b"");path.chmod(0o400)
            self.members[name] = {"mode": 0o400, "offset": index, **transport.pin(b"")}
        for index, name in enumerate(profile.ROLE_NAMES):
            raw = fixture_image()
            path=self.depot/name;path.write_bytes(raw);path.chmod(0o500)
            self.members[name]={"mode":0o500,"offset":1000+index,**transport.pin(raw)}
        self.bindings = [{"before_first_native_case":True,"original_setup_body_called_unchanged":True,
            "installed_depot":str(self.depot),"tools":[
                {"attribute":attribute,"installed":str(self.depot/name),"image":transport.pin(fixture_image()),
                 "normal_generated":str(self.root/attribute)}
                for attribute,name in zip(("executable","shared_executable"),profile.ROLE_NAMES[:2])]}]

    def tearDown(self):
        self.temporary.cleanup()

    def test_three_actual_files_bound_before_any_execute(self):
        captures=RealFiles()
        roles=profile.bind_installed_roles(self.depot,self.members,captures,self.bindings)
        self.assertEqual(tuple(roles),profile.ROLE_NAMES)
        self.assertTrue(all(role.code==fixture_image() for role in roles.values()))

    def test_missing_third_role_wrong_pair_or_whole_domain_is_rejected(self):
        for which in ("artifact","domain","pair","mode","typed"):
            members=deepcopy(self.members);bindings=deepcopy(self.bindings)
            if which=="artifact":members.pop("hia-artifact")
            if which=="domain":members.pop("neutral-000")
            if which=="pair":bindings[0]["tools"][1]["installed"]=str(self.depot/"hia-workspace-compile")
            if which=="mode":members["hia-artifact"]["mode"]=0o700
            if which=="typed":members["hia-artifact"]["bytes"]=True
            with self.subTest(which=which),self.assertRaises(ValueError):
                profile.bind_installed_roles(self.depot,members,RealFiles(),bindings)

    def test_third_role_full_tail_change_not_just_elf_header(self):
        path=self.depot/"hia-artifact"
        raw=bytearray(path.read_bytes());raw[-1]^=1;path.chmod(0o700);path.write_bytes(raw);path.chmod(0o500)
        with self.assertRaises(ValueError):
            profile.bind_installed_roles(self.depot,self.members,RealFiles(),self.bindings)

    def test_same_bytes_compiler_replacement_during_third_role_read_refuses(self):
        captures=RealFiles()
        changed=[]
        def hook(path):
            if path.name=="hia-artifact" and not changed:
                changed.append(True)
                target=self.depot/"hia-workspace-compile";other=self.root/"samebytes"
                other.write_bytes(target.read_bytes());other.chmod(0o500);os.replace(other,target)
        captures.after_read=hook
        with self.assertRaises(ValueError):
            profile.bind_installed_roles(self.depot,self.members,captures,self.bindings)

    def test_complete_member_inventory_changed_after_third_role_refuses(self):
        captures=RealFiles();changed=[]
        def hook(path):
            if path.name=="hia-artifact" and not changed:
                changed.append(True);(self.depot/"unlisted").write_bytes(b"")
        captures.after_read=hook
        with self.assertRaises(ValueError):
            profile.bind_installed_roles(self.depot,self.members,captures,self.bindings)

    def _stub_payload_modules(self, stack):
        import hepta
        for name, function in (
            ("hia_core_workspace_json_native","link_workspace"),
            ("hia_core_module_graph_native","link_workspace"),
            ("hia_agent_assembly","render_assembly"),
            ("hia_program","verify_program"),
            ("hia_program_native","emit_program_machine"),
        ):
            module=types.ModuleType("hepta."+name)
            setattr(module,function,lambda *args,**kwargs:None)
            stack.enter_context(patch.dict(sys.modules,{module.__name__:module}))
            stack.enter_context(patch.object(hepta,name,module,create=True))

    def test_replaced_existing_payload_paths_are_actually_uncallable(self):
        cas=self.root/"payloads";cas.mkdir()
        raw=b"\x7fELFordinary-test-payload"
        (cas/"existing").write_bytes(raw)
        original=types.SimpleNamespace(sha256=oracle_sha256)
        wire=b'{"schema":"hepta.hia.core-workspace.v1"}'
        with ExitStack() as stack:
            self._stub_payload_modules(stack)
            guard=profile.DisabledHostPayload(cas,original,[wire])
            with guard:
                guard.prove_selected_barriers(raw)
                with self.assertRaises(AssertionError):json.loads(wire)
                self.assertEqual(json.loads(b'{"owner":"metadata"}'),{"owner":"metadata"})
                self.assertEqual(transport.pin(raw)["sha256"],oracle_sha256(raw).hexdigest())
                for name,function in (("hia_program","verify_program"),("hia_program_native","emit_program_machine")):
                    with self.assertRaises(AssertionError):
                        getattr(sys.modules["hepta."+name],function)({})
            self.assertEqual((cas/"existing").read_bytes(),raw)
            self.assertFalse((cas/"neutral-forbidden").exists())
            self.assertFalse((self.root/"neutral-forbidden.o").exists())
            self.assertIs(original.sha256,oracle_sha256)

    def test_45_original_case_completion_is_not_replaceable_with_summary(self):
        result=unittest.TestResult();result.testsRun=45
        profile._original_suite(result)
        with self.assertRaises(ValueError):
            profile._original_suite({"testsRun":45,"status":"PASS"})
        for field,value in (("testsRun",44),("testsRun",True),("skipped",[("case","missing")]),
                            ("errors",[("case","error")]),("expectedFailures",[("case","failure")])):
            changed=unittest.TestResult();changed.testsRun=45;setattr(changed,field,value)
            with self.subTest(field=field),self.assertRaises(ValueError):
                profile._original_suite(changed)

    def test_original_case_denominators_and_retained_scope_are_fixed(self):
        self.assertEqual(profile.REQUEST_PAIRS,((0,0),(97,3),(255,55),(37,56),(91,64),(8,119),
                         (9,120),(63,127),(64,128),(65,129),(5,1024)))
        self.assertEqual(len(profile.REQUEST_PAIRS),11)
        self.assertEqual(profile.ORIGINAL_PIPELINE_BLOB,"93a0439633e0e034fe8fdb41efb4086a75ec0510")
        self.assertEqual(len(profile.BRIDGE_BLOBS),4)
        compile(profile.REPLAY_CHILD,"<fresh replay>","exec",dont_inherit=True)
        compile(transport.NATIVE_SHIM,"<native stdin/code transport>","exec",dont_inherit=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
