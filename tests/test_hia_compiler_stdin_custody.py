"""Original-stdin custody controls with real files and a lazy process fixture.

No HIA, machine code, compiler, solver, subprocess or network is executed.
The Popen/pipe fixture is deliberately not a compiler qualification receipt.
"""
from __future__ import annotations

import ast
from contextlib import contextmanager, ExitStack
from copy import deepcopy
from hashlib import sha256
import os
from pathlib import Path
import shutil
import tempfile
import time
from types import SimpleNamespace, ModuleType
import unittest
from unittest.mock import patch

from hepta import hia_program_selfhost as native
from hepta import hia_compiler_stdin as custody
from hepta.hia_agent_store import AgentStore, reject, wire

ROOT = Path(__file__).resolve().parents[1]


def selection_fixture():
    selected = object.__new__(native._Selection)
    selected.sha256 = "1" * 64
    selected.value = {"schema": native.SCHEMA, "executable_sha256": "2" * 64,
        "source_sha256": {name: "3" * 64 for name in native.SOURCE_FILES},
        "cold_report_sha256": None, "compiler_sha256": "4" * 64,
        "frontend_sha256": "5" * 64, "packer_sha256": "6" * 64}
    return selected


@contextmanager
def lazy_process(*, output=b"fixture object; never executable", returncode=0, launch=None,
                 observe=None):
    """Drive actual _run control flow without creating a process or OS pipe."""
    class Stream:
        def __init__(self, fd):
            self.fd, self.closed = fd, False
        def fileno(self):
            return self.fd
        def close(self):
            self.closed = True
    proc = SimpleNamespace(stdin=Stream(90001), stdout=Stream(90002), stderr=Stream(90003),
                           pid=4321, returncode=None)
    writes, reads = [], {90002: [output, b""], 90003: [b""]}
    class Selector:
        def __init__(self):
            self.keys = {}
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass
        def register(self, stream, event, name):
            self.keys[stream.fileno()] = SimpleNamespace(fileobj=stream, data=name)
        def unregister(self, stream):
            del self.keys[stream.fileno()]
        def get_map(self):
            return self.keys
        def select(self, seconds):
            return [(key, 1) for key in list(self.keys.values())]
    def popen(*args, **kwargs):
        if launch is not None:
            launch(*args, **kwargs)
        return proc
    def observed(process):
        if observe is not None:
            observe(process)
        process.returncode = returncode
        return returncode
    def write(fd, data):
        if fd != 90001:
            raise AssertionError("fixture received an unrelated write")
        writes.append(data)
        return len(data)
    with (patch.object(native.subprocess, "Popen", side_effect=popen) as started,
          patch.object(native, "_require_posix_ownership"),
          patch.object(native, "_posix_observe", side_effect=observed),
          patch.object(native, "_terminate", side_effect=lambda p: setattr(p, "returncode", returncode)),
          patch.object(native.selectors, "DefaultSelector", Selector),
          patch.object(native.os, "set_blocking"),
          patch.object(native.os, "write", side_effect=write),
          patch.object(native.os, "read", side_effect=lambda fd, size: reads[fd].pop(0))):
        yield SimpleNamespace(proc=proc, started=started, writes=writes)


def service_method(name):
    tree = ast.parse((ROOT / "hepta/hia_agent_service.py").read_text())
    owner = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "HIAAgentService")
    method = next(n for n in owner.body if isinstance(n, ast.FunctionDef) and n.name == name)
    namespace = {"__name__": "hepta.hia_agent_service", "__package__": "hepta",
                 "time": time, "tempfile": tempfile, "Path": Path, "reject": reject, "wire": wire}
    exec(compile(ast.Module(body=[method], type_ignores=[]), str(ROOT / "hepta/hia_agent_service.py"), "exec"), namespace)
    return namespace[name]


class CompilerStdinCustodyTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="hia-compiler-stdin-fixture-")
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.store = AgentStore(self.root / "state")
        self.addCleanup(self.store.close)
        self.program = SimpleNamespace(sha256="a" * 64, input_sha256="b" * 64)
        self.installation = {"backend_sha256": "c" * 64, "worker_sha256": "d" * 64}
        self.request = {"tool": "hia_emit", "arguments": {"request_key": "fixture-key",
                        "context": {"id": "fixture-context"}, "candidate": {"id": "fixture-candidate"}},
                        "current_v9_module_backend": "c" * 64}
        self.selected = selection_fixture()
        self.deadline = time.monotonic() + 30

    def owner(self, request=None, *, deadline=None):
        result = custody.CompilerStdinCustody(self.store,
            self.request if request is None else request, self.installation,
            deadline=self.deadline if deadline is None else deadline)
        result.bind(self.program, self.selected)
        return result

    def run_fixture(self, raw, owner=None, **kwargs):
        owner = self.owner() if owner is None else owner
        with lazy_process(**kwargs) as process:
            output, capture = native._run(98765, raw, 30, self.root,
                deadline=self.deadline, stdin_custody=owner)
        self.assertEqual(b"".join(process.writes), raw)
        self.assertEqual(process.started.call_count, 1)
        receipt = {**deepcopy(owner.bound), "capture": capture,
                   "compiler_wire_sha256": sha256(raw).hexdigest()}
        return owner, receipt

    def test_expiry_after_complete_retention_prevents_popen_and_keeps_original(self):
        clock = [1000.0]
        original = custody.CompilerStdinCustody._put_exact
        def delayed(instance, raw, kind, metadata, deadline, directories):
            result = original(instance, raw, kind, metadata, deadline, directories)
            if kind == custody.RECORD_KIND:
                clock[0] = 1002.0
            return result
        with patch.object(native.time, "monotonic", side_effect=lambda: clock[0]):
            owner = self.owner(deadline=1001.0)
            with patch.object(custody.CompilerStdinCustody, "_put_exact", delayed), lazy_process() as process:
                with self.assertRaises(native.SelfhostBuildRejected) as caught:
                    native._run(98765, b"expiry original", 1, self.root, deadline=1001.0, stdin_custody=owner)
        self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_TIMEOUT")
        self.assertEqual(process.started.call_count, 0)
        self.assertEqual(caught.exception.details_artifact, owner.reference)
        record, _ = self.store.get_json(owner.reference, kind=custody.RECORD_KIND)
        self.assertEqual(self.store.get(record["stdin"], kind=custody.STDIN_KIND)[0], b"expiry original")

    def test_readback_corruption_refuses_before_launch_and_preserves_issued_attempt(self):
        owner = self.owner()
        get = self.store.get
        def changed(ref, *, kind=None):
            raw, metadata = get(ref, kind=kind)
            return (b"wrong bytes", metadata) if kind == custody.STDIN_KIND else (raw, metadata)
        with patch.object(self.store, "get", side_effect=changed), lazy_process() as process:
            with self.assertRaises(native.SelfhostBuildRejected) as caught:
                native._run(98765, b"unchanged disk original", 30, self.root,
                            deadline=self.deadline, stdin_custody=owner)
        self.assertEqual(process.started.call_count, 0)
        self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_STDIN_CUSTODY")
        self.assertEqual(caught.exception.details_artifact, owner.attempt_reference)
        row = self.store.db.execute("SELECT * FROM artifacts WHERE kind=?", (custody.STDIN_KIND,)).fetchone()
        self.assertEqual(get(self.store._ref(row), kind=custody.STDIN_KIND)[0], b"unchanged disk original")

    def test_fsync_error_refuses_launch_without_removing_original_bytes(self):
        raw, owner = b"fsync failure original", self.owner()
        expected = sha256(raw).hexdigest()
        fsync = os.fsync
        def fail_selected(fd):
            if Path(os.readlink('/proc/self/fd/' + str(fd))).name == expected:
                raise OSError("fixture selected file fsync refusal")
            return fsync(fd)
        with patch.object(custody.os, "fsync", side_effect=fail_selected), lazy_process() as process:
            with self.assertRaises(OSError) as caught:
                native._run(98765, raw, 30, self.root, deadline=self.deadline, stdin_custody=owner)
        self.assertEqual(process.started.call_count, 0)
        self.assertEqual((self.store.artifacts / expected).read_bytes(), raw)
        self.assertEqual(caught.exception.details_artifact, owner.attempt_reference)

    def test_replaced_directory_with_identical_bytes_is_refused(self):
        owner, put = self.owner(), self.store.put
        def replace(raw, kind, metadata=None):
            ref = put(raw, kind, metadata)
            if kind == custody.STDIN_KIND:
                old = self.store.root / "old-artifacts"
                self.store.artifacts.rename(old)
                shutil.copytree(old, self.store.artifacts)
            return ref
        with patch.object(self.store, "put", side_effect=replace), lazy_process() as process:
            with self.assertRaises(native.SelfhostBuildRejected):
                native._run(98765, b"directory original", 30, self.root,
                            deadline=self.deadline, stdin_custody=owner)
        self.assertEqual(process.started.call_count, 0)

    def test_original_hardlink_is_refused_even_when_bytes_match(self):
        owner, put = self.owner(), self.store.put
        def link(raw, kind, metadata=None):
            ref = put(raw, kind, metadata)
            if kind == custody.STDIN_KIND:
                os.link(self.store.artifacts / ref['sha256'], self.root / 'unexpected-link')
            return ref
        with patch.object(self.store, "put", side_effect=link), lazy_process() as process:
            with self.assertRaises(native.SelfhostBuildRejected):
                native._run(98765, b"linked original", 30, self.root,
                            deadline=self.deadline, stdin_custody=owner)
        self.assertEqual(process.started.call_count, 0)

    def test_existing_effect_transaction_is_never_committed_or_used(self):
        owner = self.owner()
        with self.store.transaction():
            with lazy_process() as process, self.assertRaises(native.SelfhostBuildRejected):
                native._run(98765, b"transaction", 30, self.root,
                            deadline=self.deadline, stdin_custody=owner)
            self.assertTrue(self.store.db.in_transaction)
            self.assertEqual(self.store.db.execute("SELECT count(*) FROM artifacts").fetchone()[0], 0)
        self.assertEqual(process.started.call_count, 0)

    def test_owner_cross_thread_and_reuse_cannot_launch(self):
        owner = self.owner()
        with patch.object(custody.threading, 'get_ident', return_value=owner.owner['thread_id'] + 1):
            with lazy_process() as process, self.assertRaises(native.SelfhostBuildRejected):
                native._run(98765, b"cross owner", 30, self.root,
                            deadline=self.deadline, stdin_custody=owner)
        self.assertEqual(process.started.call_count, 0)
        self.run_fixture(b"one original", owner)
        with lazy_process() as process, self.assertRaises(native.SelfhostBuildRejected):
            native._run(98765, b"one original", 30, self.root,
                        deadline=self.deadline, stdin_custody=owner)
        self.assertEqual(process.started.call_count, 0)

    def test_arbitrary_callback_and_unbound_owner_cannot_launch(self):
        unbound = custody.CompilerStdinCustody(self.store, self.request, self.installation, deadline=self.deadline)
        for wrong in (lambda *a, **k: None, object(), unbound):
            with self.subTest(value=type(wrong).__name__), lazy_process() as process:
                with self.assertRaises(native.SelfhostBuildRejected):
                    native._run(98765, b"not admitted", 30, self.root,
                                deadline=self.deadline, stdin_custody=wrong)
            self.assertEqual(process.started.call_count, 0)

    def test_existing_eight_mib_limit_preserved_and_larger_input_cannot_publish(self):
        self.assertEqual(native.MAX_INPUT_BYTES, 8 << 20)
        self.assertEqual(native.MAX_OBJECT_BYTES, 1 << 20)
        owner = self.owner()
        ref = owner.retain(b"z" * (8 << 20), deadline=self.deadline)
        record, _ = self.store.get_json(ref, kind=custody.RECORD_KIND)
        self.assertEqual(record['stdin_bytes'], 8 << 20)
        before = self.store.db.execute("SELECT count(*) FROM artifacts").fetchone()[0]
        for raw in (b"z" * ((8 << 20) + 1), bytearray(b"mutable"), b""):
            with self.subTest(type=type(raw).__name__, size=len(raw)), self.assertRaises(native.SelfhostBuildRejected):
                self.owner().retain(raw, deadline=self.deadline)
        self.assertEqual(self.store.db.execute("SELECT count(*) FROM artifacts").fetchone()[0], before)

    def test_exact_request_and_encoding_claims_remain_distinct(self):
        request = {"tool": "hia_verify", "arguments": {"request_key": "encoding", "claims": ["encoding_check"]}}
        _, receipt = self.run_fixture(b"encoding original", self.owner(request))
        custody.check_retained_stdin(self.store, receipt, self.program, self.installation, request=request)
        with self.assertRaises(native.SelfhostBuildRejected):
            custody.check_retained_stdin(self.store, receipt, self.program, self.installation, request=self.request)
        for invalid in ({"tool": "hia_eval", "arguments": {}},
                        {"tool": "hia_verify", "arguments": {"claims": ["core_admission"]}}):
            with self.subTest(request=invalid), self.assertRaises(native.SelfhostBuildRejected):
                self.owner(invalid)

    def test_large_actual_stream_is_retained_before_launch_and_response_has_only_refs(self):
        raw = b"w" * 1170974  # Size observation only; not historical d251 bytes.
        owner = self.owner()
        supplied = []
        retain = custody.CompilerStdinCustody.retain
        def observe_retain(instance, value, **kwargs):
            supplied.append(value)
            return retain(instance, value, **kwargs)
        def before_launch(*args, **kwargs):
            record, _ = self.store.get_json(owner.reference, kind=custody.RECORD_KIND)
            self.assertEqual(self.store.get(record["stdin"], kind=custody.STDIN_KIND)[0], raw)
            self.assertEqual(record["request_id"], "r-" + sha256(wire(self.request)).hexdigest())
            self.assertFalse(record["execution_observed"])
            self.assertTrue(record["retained_before_launch"])
        with patch.object(custody.CompilerStdinCustody, "retain", observe_retain):
            _, receipt = self.run_fixture(raw, owner, launch=before_launch)
        self.assertIs(supplied[0], raw)
        self.assertLess(len(wire(receipt)), 8192)
        record = custody.check_retained_stdin(self.store, receipt, self.program,
            self.installation, request=self.request, deadline=self.deadline)
        self.assertEqual(record["stdin_bytes"], len(raw))

    def test_compiler_refusal_retains_original_and_fresh_store_can_read_it(self):
        raw, owner = b"exact failed compiler input", self.owner()
        with lazy_process(returncode=1) as process, self.assertRaises(native.SelfhostBuildRejected) as caught:
            native._run(98765, raw, 30, self.root, deadline=self.deadline, stdin_custody=owner)
        self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_COMPILE")
        self.assertEqual(caught.exception.details_artifact, owner.reference)
        self.assertEqual(caught.exception.capture["stdin_sha256"], sha256(raw).hexdigest())
        self.assertEqual(process.started.call_count, 1)
        fresh = AgentStore(self.store.root)
        try:
            record, _ = fresh.get_json(owner.reference, kind=custody.RECORD_KIND)
            self.assertEqual(fresh.get(record["stdin"], kind=custody.STDIN_KIND)[0], raw)
        finally:
            fresh.close()

    def test_failed_popen_preserves_completed_prelaunch_original(self):
        owner, raw = self.owner(), b"original before failed launch"
        def failed(*args, **kwargs):
            raise OSError("fixture launch refusal")
        with lazy_process(launch=failed) as process, self.assertRaises(OSError) as caught:
            native._run(98765, raw, 30, self.root, deadline=self.deadline, stdin_custody=owner)
        self.assertEqual(process.started.call_count, 1)
        self.assertEqual(caught.exception.details_artifact, owner.reference)
        record, _ = self.store.get_json(owner.reference, kind=custody.RECORD_KIND)
        self.assertEqual(self.store.get(record["stdin"], kind=custody.STDIN_KIND)[0], raw)

    def test_compiler_timeout_retains_original_without_claiming_complete_write(self):
        clock = [1000.0]
        with patch.object(native.time, "monotonic", side_effect=lambda: clock[0]):
            owner = self.owner(deadline=1001.0)
            with lazy_process(observe=lambda p: clock.__setitem__(0, 1002.0)) as process:
                with self.assertRaises(native.SelfhostBuildRejected) as caught:
                    native._run(98765, b"t" * 100000, 1, self.root, deadline=1001.0, stdin_custody=owner)
        self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_TIMEOUT")
        self.assertEqual(caught.exception.details_artifact, owner.reference)
        self.assertLess(caught.exception.capture["stdin_written_bytes"], 100000)
        record, _ = self.store.get_json(owner.reference, kind=custody.RECORD_KIND)
        self.assertEqual(len(self.store.get(record["stdin"], kind=custody.STDIN_KIND)[0]), 100000)
        self.assertEqual(process.started.call_count, 1)

    def test_replay_rejects_different_compiler_owner_source_and_stream_observations(self):
        _, receipt = self.run_fixture(b"replay original")
        cases = []
        for key in custody.COMPILER_FIELDS:
            changed = deepcopy(receipt)
            changed[key] = "wrong selected source"
            cases.append(changed)
        for key, value in (("stdin_bytes", 1), ("stdin_written_bytes", 1),
                           ("stdin_sha256", "0" * 64)):
            changed = deepcopy(receipt)
            changed['capture'][key] = value
            cases.append(changed)
        changed = deepcopy(receipt)
        changed['capture']['stdin_owner']['parent_pid'] += 1
        cases.append(changed)
        _, other = self.run_fixture(b"replay original")
        changed = deepcopy(receipt)
        changed['capture']['stdin_original'] = other['capture']['stdin_original']
        cases.append(changed)
        for index, changed in enumerate(cases):
            with self.subTest(change=index), self.assertRaises(native.SelfhostBuildRejected):
                custody.check_retained_stdin(self.store, changed, self.program, self.installation)

    def test_replay_reads_actual_original_and_rejects_later_mutation(self):
        _, receipt = self.run_fixture(b"immutable compiler stream")
        record = custody.check_retained_stdin(self.store, receipt, self.program, self.installation)
        original = self.store.artifacts / record['stdin']['sha256']
        original.chmod(0o600)
        original.write_bytes(b"modified compiler stream!")
        with self.assertRaises(ValueError):
            custody.check_retained_stdin(self.store, receipt, self.program, self.installation)

    def test_replay_requires_actual_emit_request_context_and_candidate(self):
        _, receipt = self.run_fixture(b"context-bound")
        fields = deepcopy(self.request['arguments'])
        custody.check_retained_stdin(self.store, receipt, self.program, self.installation, request_fields=fields)
        for name in ('context', 'candidate', 'request_key'):
            changed = deepcopy(fields)
            changed[name] = "another request"
            with self.subTest(field=name), self.assertRaises(native.SelfhostBuildRejected):
                custody.check_retained_stdin(self.store, receipt, self.program,
                                             self.installation, request_fields=changed)

    def test_request_and_source_dictionaries_are_snapshots_not_mutable_aliases(self):
        request, installation = deepcopy(self.request), deepcopy(self.installation)
        owner = custody.CompilerStdinCustody(self.store, request, installation, deadline=self.deadline)
        owner.bind(self.program, self.selected)
        request['arguments']['request_key'] = 'changed caller dictionary'
        installation['backend_sha256'] = 'changed caller dictionary'
        self.selected.value['source_sha256'][native.SOURCE_FILES[0]] = 'changed caller dictionary'
        _, receipt = self.run_fixture(b"captured binding", owner)
        custody.check_retained_stdin(self.store, receipt, self.program, self.installation, request=self.request)

    def test_namespace_replacement_and_non_store_object_are_refused(self):
        with self.assertRaises(native.SelfhostBuildRejected):
            custody.CompilerStdinCustody(SimpleNamespace(root=self.store.root), self.request,
                                         self.installation, deadline=self.deadline)
        owner = self.owner()
        original = self.store.artifacts
        self.store.artifacts = self.store.root / 'different-artifacts'
        try:
            with lazy_process() as process, self.assertRaises(native.SelfhostBuildRejected):
                native._run(98765, b"different namespace", 30, self.root,
                            deadline=self.deadline, stdin_custody=owner)
            self.assertEqual(process.started.call_count, 0)
        finally:
            self.store.artifacts = original

    def test_original_profile_refusal_method_runs_without_any_launch(self):
        tree = ast.parse((ROOT / 'tests/test_hia_program_selfhost.py').read_text())
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'SelfhostBuildSourceTests')
        method = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and
            n.name == 'test_profiles_and_nonfinite_budgets_refuse_without_execution')
        scope = {'native': native, 'fixture': lambda: None, 'patch': patch}
        exec(compile(ast.Module(body=[method], type_ignores=[]), 'original-source-control', 'exec'), scope)
        scope[method.name](self)

    def test_source_emit_and_encoding_calls_forward_their_actual_request(self):
        tree = ast.parse((ROOT / 'hepta/hia_agent_service.py').read_text())
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'HIAAgentService')
        for method, tool in (('_hia_emit', 'hia_emit'), ('_hia_verify', 'hia_verify')):
            node = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == method)
            calls = [n for n in ast.walk(node) if isinstance(n, ast.Call) and
                     isinstance(n.func, ast.Attribute) and n.func.attr == '_compile']
            self.assertEqual(len(calls), 1)
            actual = []
            service = SimpleNamespace(producer=object(), _scalar_delivery=lambda: False,
                _remaining_ms=lambda context: 20000,
                _journal_request_binding=lambda name, args: {'tool': name, 'arguments': args},
                _compile=lambda *args, **kwargs: actual.append((args, kwargs)))
            args = {'output_kind': 'object', 'request_key': 'exact-' + tool}
            scope = {'self': service, 'args': args, 'program': self.program, 'context': {},
                     'exports': (), 'plan': None, 'built': {'output_kind': 'object', 'machine_plan': None}}
            eval(compile(ast.Expression(calls[0]), 'original-service-call-expression', 'eval'), scope)
            self.assertEqual(actual[0][1]['compiler_request'], {'tool': tool, 'arguments': args})
            self.assertIs(actual[0][1]['compiler_request']['arguments'], args)

    def test_producer_forwards_custody_without_replacing_original_budget(self):
        from hepta.hia_compiler_producer import SelfhostProducer
        producer = object.__new__(SelfhostProducer)
        producer.require_core = lambda value: value
        producer.selection = SimpleNamespace(check=lambda: None, sha256='f' * 64)
        producer.manifest = self.root / 'fixture-manifest'
        owner = self.owner()
        with patch('hepta.hia_compiler_producer.build_program_selfhost', return_value={}) as build:
            producer.build(self.program, self.root/'output', kind='object', machine_plan=None,
                           timeout_seconds=20, stdin_custody=owner)
        self.assertIs(build.call_args.kwargs['stdin_custody'], owner)
        self.assertGreater(build.call_args.kwargs['timeout_seconds'], 0)
        self.assertLessEqual(build.call_args.kwargs['timeout_seconds'], 20)

    def service_fixture(self, *, fail_after_build=False):
        program, selected = self.program, self.selected
        def build(value, output, *, stdin_custody, timeout_seconds, **kwargs):
            self.assertIs(value, program)
            stdin_custody.bind(value, selected)
            data, capture = native._run(98765, b"service actual input fixture", timeout_seconds,
                output.parent, deadline=stdin_custody.deadline, stdin_custody=stdin_custody)
            output.write_bytes(data)
            return {**deepcopy(stdin_custody.bound), 'capture': capture,
                'compiler_wire_sha256': sha256(b"service actual input fixture").hexdigest(),
                'object_sha256': sha256(data).hexdigest(), 'artifact_sha256': sha256(data).hexdigest()}
        def check(*args):
            if fail_after_build:
                raise ValueError('fixture post-build refusal')
        producer = SimpleNamespace(require_core=lambda p: p, build=build,
                                   check_receipt=check, description=lambda: {'fixture': True})
        return SimpleNamespace(producer=producer, store=self.store, identities=self.installation)

    def test_service_build_returns_bounded_original_reference_and_no_transport_bytes(self):
        service = self.service_fixture()
        with lazy_process() as process:
            data, build = service_method('_compile_selfhost')(service, self.program, 'object', None,
                20000, compiler_request=self.request)
        self.assertEqual(process.started.call_count, 1)
        self.assertLess(len(wire(build)), 8192)
        custody.check_retained_stdin(self.store, build['producer_receipt'], self.program,
                                     self.installation, request=self.request)

    def test_service_post_build_rejection_retains_original_after_temp_cleanup(self):
        service = self.service_fixture(fail_after_build=True)
        with lazy_process(), self.assertRaisesRegex(ValueError, 'fixture post-build refusal') as caught:
            service_method('_compile_selfhost')(service, self.program, 'object', None,
                20000, compiler_request=self.request)
        self.assertFalse(list(self.store.root.glob('selfhost-build-*')))
        record, _ = self.store.get_json(caught.exception.details_artifact, kind=custody.RECORD_KIND)
        self.assertEqual(self.store.get(record['stdin'], kind=custody.STDIN_KIND)[0], b"service actual input fixture")

    def test_actual_builder_call_site_retains_its_single_serialized_wire(self):
        """Only verifier/object/code process effects are explicit lazy fixtures."""
        import sys
        value = {'schema': 'hepta.hia.program.v9', 'functions': [
            {'name': 'fixture_entry', 'params': [], 'returns': ['u32']}],
            'fixture_text': 'Unicode retained exactly: 甲'}
        program = SimpleNamespace(sha256=self.program.sha256, input_sha256=self.program.input_sha256,
            structured_bytes=None, scalar_entrypoints={'fixture_entry'}, as_dict=lambda: deepcopy(value))
        core = ModuleType('hepta.hia_program')
        core.verify_program, core.SCALARS = lambda document: program, {'u32', 'unit'}
        selected = self.selected
        def select(instance, *args, **kwargs):
            instance.sha256 = selected.sha256
            instance.value = deepcopy(selected.value)
            instance.executable = b'fixture executable identity; never run'
        owner = custody.CompilerStdinCustody(self.store, self.request, self.installation, deadline=self.deadline)
        actual = []
        retain = custody.CompilerStdinCustody.retain
        def retained(instance, raw, **kwargs):
            actual.append(raw)
            return retain(instance, raw, **kwargs)
        with (patch.dict(sys.modules, {'hepta.hia_program': core}),
              patch.object(native._Selection, '__init__', select),
              patch.object(native._Selection, 'check'),
              patch.object(native, '_sealed_executable', side_effect=lambda raw: (os.open(os.devnull, os.O_RDONLY), 0)),
              patch.object(native, 'inspect_object_symbols', return_value={'defined': frozenset({'fixture_entry'}), 'undefined': frozenset()}),
              patch.object(custody.CompilerStdinCustody, 'retain', retained), lazy_process() as process):
            receipt = native.build_program_selfhost({}, self.root/'fixture.o', manifest=self.root/'fixture.json',
                manifest_sha256=selected.sha256, timeout_seconds=20, stdin_custody=owner)
        expected = {**value, 'exports': ['fixture_entry']}
        self.assertEqual(len(actual), 1)
        self.assertEqual(actual[0], wire(expected))
        self.assertEqual(b''.join(process.writes), actual[0])
        self.assertEqual(process.started.call_count, 1)
        custody.check_retained_stdin(self.store, receipt, program, self.installation, request=self.request)

    def test_source_dispatch_reaches_object_custody_and_preserves_other_routes(self):
        actual = []
        service = SimpleNamespace(word64_workspace=None, complete_pipeline_source=None, typed_workspace=None, hosted_scalar=None,
            producer=object(), _selfhost_leaf=lambda: False, _selfhost_shared=lambda: False,
            _compile_selfhost=lambda *args, **kwargs: actual.append((args, kwargs)))
        service_method('_compile')(service, self.program, 'object', None, 20000, compiler_request=self.request)
        self.assertIs(actual[0][1]['compiler_request'], self.request)
        service._selfhost_shared = lambda: True
        service._compile_selfhost_shared = lambda *args, **kwargs: actual.append((args, kwargs))
        service_method('_compile')(service, self.program, 'shared', None, 20000, compiler_request=self.request)
        self.assertNotIn('compiler_request', actual[1][1])

    def test_replay_does_not_accept_missing_original_reference(self):
        _, receipt = self.run_fixture(b"bounded original")
        del receipt['capture']['stdin_original']
        with self.assertRaises(native.SelfhostBuildRejected):
            custody.check_retained_stdin(self.store, receipt, self.program, self.installation)

    def test_nested_installation_literals_are_not_python_numeric_equality(self):
        self.installation['fixture_limits'] = {'count': 1}
        _, receipt = self.run_fixture(b"installation literals")
        for different in (True, 1.0):
            changed = deepcopy(self.installation)
            changed['fixture_limits']['count'] = different
            with self.subTest(literal=different), self.assertRaises(native.SelfhostBuildRejected):
                custody.check_retained_stdin(self.store, receipt, self.program, changed)

    def test_nested_compiler_literals_are_not_python_numeric_equality(self):
        owner = self.owner()
        # Inert provenance-shape fixture, not an admitted keyword compiler.
        owner.bound['compiler_provenance']['fixture_counts'] = {'bytes': 1}
        _, receipt = self.run_fixture(b"compiler literals", owner)
        for different in (True, 1.0):
            changed = deepcopy(receipt)
            changed['compiler_provenance']['fixture_counts']['bytes'] = different
            with self.subTest(literal=different), self.assertRaises(native.SelfhostBuildRejected):
                custody.check_retained_stdin(self.store, changed, self.program, self.installation)

    def test_nested_artifact_metadata_literals_are_not_python_numeric_equality(self):
        _, receipt = self.run_fixture(b"metadata literals")
        row = self.store.db.execute("SELECT * FROM artifacts WHERE kind=?", (custody.STDIN_KIND,)).fetchone()
        original = row['metadata']
        from hepta.hia_agent_store import decode_data
        for different in (0, 0.0):
            changed = decode_data(original)
            changed['binding']['execution_observed'] = different
            self.store.db.execute("UPDATE artifacts SET metadata=? WHERE id=?", (wire(changed).decode(), row['id']))
            with self.subTest(literal=different), self.assertRaises(native.SelfhostBuildRejected):
                custody.check_retained_stdin(self.store, receipt, self.program, self.installation)
        self.store.db.execute("UPDATE artifacts SET metadata=? WHERE id=?", (original, row['id']))

    def test_request_field_literals_and_missing_null_are_distinct(self):
        self.request['arguments']['context']['fixture_epoch'] = 1
        _, receipt = self.run_fixture(b"request literals")
        for different in (True, 1.0):
            fields = deepcopy(self.request['arguments'])
            fields['context']['fixture_epoch'] = different
            with self.subTest(literal=different), self.assertRaises(native.SelfhostBuildRejected):
                custody.check_retained_stdin(self.store, receipt, self.program,
                                             self.installation, request_fields=fields)
        with self.assertRaises(native.SelfhostBuildRejected):
            custody.check_retained_stdin(self.store, receipt, self.program,
                                         self.installation, request_fields={'missing': None})

    def test_capture_byte_counts_require_exact_integers(self):
        _, receipt = self.run_fixture(b"x")
        for field in ('stdin_bytes', 'stdin_written_bytes'):
            for different in (True, 1.0):
                changed = deepcopy(receipt)
                changed['capture'][field] = different
                with self.subTest(field=field, literal=different), self.assertRaises(native.SelfhostBuildRejected):
                    custody.check_retained_stdin(self.store, changed, self.program, self.installation)

    def test_unselected_timeout_keeps_original_failure_capture_shape(self):
        clock = [1000.0]
        with patch.object(native.time, 'monotonic', side_effect=lambda: clock[0]):
            with lazy_process(observe=lambda p: clock.__setitem__(0, 1002.0)):
                with self.assertRaises(native.SelfhostBuildRejected) as caught:
                    native._run(98765, b'old unselected path', 1, self.root, deadline=1001.0)
        self.assertEqual(set(caught.exception.capture), {
            'returncode', 'wall_seconds', 'stdin_bytes', 'stdin_written_bytes',
            'stdout_bytes_retained', 'stderr_bytes_retained', 'stdout_sha256', 'stderr_sha256',
            'stdout_complete', 'stderr_complete', 'leader_reaped', 'execution'})
        self.assertIsNone(getattr(caught.exception, 'details_artifact', None))
        self.assertEqual(self.store.db.execute('SELECT count(*) FROM artifacts').fetchone()[0], 0)


if __name__ == '__main__':
    unittest.main()
