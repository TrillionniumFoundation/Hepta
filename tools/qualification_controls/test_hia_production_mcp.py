"""Actual pipe controls only; these never claim an installed-parent admission."""
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import types
import unittest
import shutil
from unittest import mock

ROOT = Path(__file__).resolve().parent


def load(name, path):
    module = types.ModuleType(name)
    module.__file__ = str(path)
    exec(compile(path.read_bytes(), str(path), 'exec', dont_inherit=True), module.__dict__)
    return module


ADAPTER_PATH = Path(os.environ.get('HIA_PRODUCTION_ADAPTER_SOURCE', str(ROOT / 'hia_production_mcp.py'))).resolve(strict=True)
RUNTIME_PATH = Path(os.environ.get('HIA_PRODUCTION_TEST_RUNTIME', str(ROOT / 'frozen-r7'))).resolve(strict=True)
ADAPTER = load('production_mcp_component_under_test', ADAPTER_PATH)
AGENT_PATH = RUNTIME_PATH / 'tests/hia_current_native_agent.py'
assert hashlib.sha256(AGENT_PATH.read_bytes()).hexdigest() == ADAPTER.AGENT_SHA
AGENT = load('exact_original_r7_agent', AGENT_PATH)
assert hashlib.sha256((RUNTIME_PATH / 'tests/hia_current_native_acceptance.py').read_bytes()).hexdigest() == '2eff41f7c61786df0eeee62233c4c5302eb1c30ec098031b3d02fa38b27254fa'
assert hashlib.sha256((RUNTIME_PATH / 'tests/hia_current_native_installation.py').read_bytes()).hexdigest() == 'd475d830e06f683f5dafe0c34bd3379864d8e6098400bc2a099b283cc91965b3'
CONSUMER = load('exact_original_r7_consumer', RUNTIME_PATH / 'tests/hia_current_native_acceptance.py')
MODE8 = load('exact_original_r7_mode8', RUNTIME_PATH / 'tests/hia_current_native_installation.py')
PYTHON = str(Path(sys.executable).resolve(strict=True))
CATALOG = 'a' * 64
TOOLS = sorted(AGENT.TOOLS)
FIXTURE = r'''
import json,sys,time,os
mode=sys.argv[1]; calls=0
for raw in sys.stdin.buffer:
    request=json.loads(raw)
    if 'id' not in request: continue
    if mode=='stall': time.sleep(2)
    if mode=='fork-exit':
        if os.fork()==0:
            os.setsid()
            while True: time.sleep(1)
        os._exit(0)
    ident=request['id'];method=request['method']
    if method=='initialize': result={'protocolVersion':'2025-03-26','capabilities':{},'serverInfo':{'name':'component-fixture','version':'1'}}
    elif method=='tools/list':
        names=json.loads(sys.argv[2]);names=names+['foreign_tool'] if mode=='extra-tool' else names
        result={'tools':[{'name':name,'inputSchema':{'type':'array' if mode=='wrong-schema' else 'object'},'outputSchema':{'type':'object'}} for name in names]}
    else:
        calls+=1
        if mode=='bool-id':
            sys.stdout.buffer.write(b'{"jsonrpc":"2.0","id":true,"result":{}}\n');sys.stdout.buffer.flush();continue
        status='accepted' if mode=='always-accepted' or (mode=='accepted-twice' and calls<3) else 'completed'
        envelope={'contract_version':'1','status':status,'fixture':True}
        result={'content':[{'type':'text','text':json.dumps(envelope)}],'structuredContent':envelope}
    print(json.dumps({'jsonrpc':'2.0','id':ident,'result':result}),flush=True)
'''


class OwnedFixture:
    def __init__(self, mode='complete', seconds=2, max_calls=192, start=True):
        self.temp = tempfile.TemporaryDirectory(prefix='hia-production-pipe-control-')
        self.path = Path(self.temp.name)
        self.fixture = self.path / 'fixture.py'
        self.fixture.write_text(FIXTURE)
        self.fixture.chmod(0o600)
        self.records = []
        self.descriptor = {
            'schema': 'hepta.runtime.fresh-agent-proxy.v1',
            'command': [PYTHON, '-I', '-B', str(self.fixture), mode, json.dumps(TOOLS)],
            'cwd': str(self.path), 'output': str(self.path / 'proxy'),
            'service': AGENT.pin(Path(PYTHON).read_bytes()),
            'bound_inputs': {str(self.fixture): AGENT.pin(self.fixture.read_bytes())},
            'catalog_sha256': CATALOG, 'request_prefix': 'component/', 'target_slot': 'component-slot',
            'environment': {'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C'},
        }
        self.descriptor_path = self.path / 'descriptor.json'
        AGENT.save(self.descriptor_path, self.descriptor)
        self.descriptor_path.chmod(0o600)
        self.deadline = time.monotonic_ns() + int(seconds * 1e9)
        command = [PYTHON, '-I', '-B', str(AGENT_PATH), '--stdio-proxy', str(self.descriptor_path),
                   AGENT.pin(self.descriptor_path.read_bytes())['sha256']]
        self.command, self.max_calls = command, max_calls
        if start:
            self.start()

    def start(self):
        self.pipe = ADAPTER._RPCPipe(AGENT, self.command, cwd=self.path, env=self.descriptor['environment'],
            descriptor=self.descriptor, output=self.path, deadline_ns=self.deadline,
            max_calls=self.max_calls, persist=self.persist, owner_program=CONSUMER._OWNED_COMMAND_PROGRAM)

    def persist(self, rows):
        self.records = copy.deepcopy(rows)
        AGENT.save(self.path / 'protocol.json', self.records)

    def initialize(self):
        self.pipe.initialize()
        return self

    def cell(self):
        from jsonschema import Draft202012Validator
        cell = ADAPTER._Cell.__new__(ADAPTER._Cell)
        cell.agent = AGENT
        cell.closed = False
        cell.transport = self.pipe
        cell.parent = types.SimpleNamespace(validator=Draft202012Validator,
            mode8=MODE8, tools={name: {'inputSchema': {'type': 'object'}, 'outputSchema': {'type': 'object'}} for name in TOOLS})
        cell.output, cell.started_ns = self.path, time.monotonic_ns()
        cell.report = {'protocol_records': [], 'commands': [], 'cleanup_errors': []}
        return cell

    def close(self):
        code = self.pipe.close(time.monotonic_ns() + ADAPTER.CLEANUP_NS)
        self.assert_reaped = self.pipe.process.poll() is not None
        path = self.path / 'proxy/proxy.json'
        observation = json.loads(path.read_bytes()) if path.exists() else None
        return code, observation

    def remove(self):
        retain = os.environ.get('HIA_PRODUCTION_COMPONENT_RECORDS')
        if retain:
            shutil.copytree(self.path, Path(retain) / self.path.name)
        self.temp.cleanup()


class PipeControls(unittest.TestCase):
    def fixture(self, *args, **kwargs):
        fixture = OwnedFixture(*args, **kwargs)
        self.addCleanup(fixture.remove)
        self.addCleanup(lambda: fixture.pipe.close(time.monotonic_ns() + ADAPTER.CLEANUP_NS))
        return fixture

    def test_actual_eleven_tool_discovery_and_complete_original_raw_capture(self):
        f = self.fixture().initialize()
        self.assertEqual({row['name'] for row in f.cell().list_tools()}, set(TOOLS))
        code, receipt = f.close()
        self.assertEqual(code, 0)
        self.assertEqual(receipt['status'], 'PASS')
        self.assertTrue(receipt['read_capture_complete'])
        self.assertEqual(receipt['forwarded_bytes'], receipt['read_bytes'])
        self.assertEqual(receipt['pending_request_count'], 0)
        self.assertTrue(f.assert_reaped)
        self.assertTrue(f.pipe.close_report['owner_terminal_proved'])
        self.assertEqual(f.pipe.close_report['owner']['closure_proof'], 'waitpid_echild')

    def test_accepted_observes_identical_original_body_three_actual_calls(self):
        f = self.fixture('accepted-twice').initialize()
        args = {'catalog_sha256': CATALOG, 'request_key': 'component/original'}
        result = f.cell().call('hia_verify', args)
        self.assertEqual(result['status'], 'completed')
        calls = [row['request'] for row in f.pipe.protocol_records if row['request']['method'] == 'tools/call']
        self.assertEqual(len(calls), 3)
        self.assertTrue(all(row['params'] == {'name': 'hia_verify', 'arguments': args} for row in calls))
        self.assertEqual(f.pipe.state['tool_calls'], 3)
        self.assertEqual(f.close()[1]['tool_calls'], 3)

    def test_original_absolute_deadline_is_not_renewed_by_accepted(self):
        f = self.fixture('always-accepted', seconds=0.20).initialize()
        started = time.monotonic_ns()
        cell = f.cell()
        with self.assertRaises(TimeoutError):
            cell.call('hia_verify', {'catalog_sha256': CATALOG, 'request_key': 'component/deadline'})
        self.assertEqual(f.pipe.deadline_ns, f.deadline)
        self.assertLess(time.monotonic_ns() - started, 600_000_000)
        self.assertEqual(cell.report['status'], 'FAIL_OR_UNKNOWN')
        self.assertEqual(cell.report['last_tool_response']['response']['status'], 'accepted')
        self.assertTrue(all(row['request']['params']['arguments']['request_key'] == 'component/deadline'
            for row in f.pipe.protocol_records if row['request']['method'] == 'tools/call'))

    def test_call_bound_counts_accepted_observations(self):
        f = self.fixture('always-accepted', max_calls=2).initialize()
        cell = f.cell()
        with self.assertRaisesRegex(ValueError, 'tool-call allowance'):
            cell.call('hia_verify', {'catalog_sha256': CATALOG, 'request_key': 'component/call-cap'})
        self.assertEqual(f.pipe.state['tool_calls'], 2)
        self.assertEqual(f.close()[1]['tool_calls'], 2)
        self.assertEqual(cell.report['last_tool_response']['response']['status'], 'accepted')

    def test_changed_same_key_body_is_rejected_before_dispatch(self):
        f = self.fixture().initialize()
        cell = f.cell()
        args = {'catalog_sha256': CATALOG, 'request_key': 'component/fixed'}
        cell.call('hia_verify', args)
        with self.assertRaisesRegex(ValueError, 'same-key replay changed'):
            cell.call('hia_verify', {**args, 'altered': True})
        self.assertEqual(f.pipe.state['tool_calls'], 1)
        self.assertEqual(f.pipe.protocol_records[-1]['outcome'], 'NOT_DISPATCHED')
        self.assertEqual(f.close()[1]['tool_calls'], 1)

    def test_foreign_catalog_prefix_slot_and_tool_never_reach_original_proxy(self):
        f = self.fixture().initialize()
        requests = [
            {'name': 'hia_verify', 'arguments': {'catalog_sha256': 'b' * 64, 'request_key': 'component/a'}},
            {'name': 'hia_verify', 'arguments': {'catalog_sha256': CATALOG, 'request_key': 'elsewhere/a'}},
            {'name': 'hia_adopt', 'arguments': {'catalog_sha256': CATALOG, 'request_key': 'component/a', 'target_slot': 'elsewhere'}},
            {'name': 'process_start', 'arguments': {}},
        ]
        for request in requests:
            with self.subTest(tool=request['name'], args=request['arguments']), self.assertRaises(ValueError):
                f.pipe.rpc('tools/call', request)
        self.assertEqual(f.pipe.state['tool_calls'], 0)
        code, receipt = f.close()
        self.assertEqual(code, 0)
        self.assertEqual(receipt['tool_calls'], 0)
        self.assertNotIn(b'tools/call', (f.path / 'proxy/client.raw').read_bytes())

    def test_bool_response_id_is_preserved_and_refused_by_actual_original_proxy(self):
        f = self.fixture('bool-id').initialize()
        with self.assertRaises(ValueError):
            f.cell().call('hia_verify', {'catalog_sha256': CATALOG, 'request_key': 'component/bool'})
        code, receipt = f.close()
        self.assertEqual(code, 1)
        self.assertEqual(receipt['status'], 'HOLD')
        self.assertIn('error', receipt)
        self.assertTrue(receipt['read_capture_complete'])
        self.assertIn(b'"id":true', (f.path / 'proxy/native.raw').read_bytes())
        count = f.pipe.counter
        with self.assertRaisesRegex(ValueError, 'poisoned'):
            f.pipe.rpc('tools/list', {})
        self.assertEqual(f.pipe.counter, count)

    def test_initialization_timeout_retains_owned_handle_for_cleanup(self):
        f = self.fixture('stall', seconds=0.08)
        with self.assertRaises(TimeoutError):
            f.initialize()
        self.assertIsNotNone(f.pipe.process)
        code, receipt = f.close()
        self.assertTrue(f.assert_reaped)
        self.assertNotEqual(code, 0)
        # The absolute 80 ms limit may cancel before the proxy interpreter has
        # produced a receipt. The original independent owner must still close.
        self.assertTrue(receipt is None or 'error' in receipt)
        self.assertTrue(f.pipe.close_report['owner_terminal_proved'])
        self.assertEqual(f.pipe.close_report['owner']['closure_proof'], 'waitpid_echild')

    def test_extra_advertised_tool_is_not_an_eleven_tool_success(self):
        f = self.fixture('extra-tool').initialize()
        with self.assertRaisesRegex(ValueError, 'eleven-tool'):
            f.cell().list_tools()

    def test_changed_advertised_schema_poisoned_before_any_further_dispatch(self):
        f = self.fixture('wrong-schema').initialize()
        with self.assertRaisesRegex(ValueError, 'schema differs'):
            f.cell().list_tools()
        count = f.pipe.counter
        with self.assertRaisesRegex(ValueError, 'poisoned'):
            f.pipe.rpc('tools/list', {})
        self.assertEqual(f.pipe.counter, count)

    def test_constructor_post_spawn_failure_closes_the_original_owned_subtree(self):
        f = OwnedFixture(start=False)
        self.addCleanup(f.remove)
        with mock.patch.object(ADAPTER.os, 'set_blocking', side_effect=OSError('injected post-spawn set_blocking failure')):
            with self.assertRaisesRegex(OSError, 'post-spawn'):
                f.start()
        receipt = json.loads((f.path / 'transport-owner.json').read_bytes())
        self.assertTrue(receipt['process_started'])
        self.assertTrue(receipt['owner_terminal_proved'])
        self.assertFalse(receipt['outer_owner_proof_required'])
        self.assertEqual(receipt['owner']['closure_proof'], 'waitpid_echild')
        self.assertEqual(receipt['owner_exit_code'], 0)
        self.assertTrue(receipt['original_cleanup_budget_met'])

    def test_partial_request_write_poisons_cell_and_preserves_original_fragment(self):
        f = self.fixture().initialize()
        original = ADAPTER.os.write
        writes = []
        def partial(fd, raw):
            writes.append(len(raw))
            if len(writes)==1:
                return original(fd, raw[:17])
            raise BrokenPipeError('injected after actual partial write')
        with mock.patch.object(ADAPTER.os, 'write', side_effect=partial):
            with self.assertRaises(BrokenPipeError):
                f.pipe.rpc('tools/call', {'name':'hia_verify','arguments':{'catalog_sha256':CATALOG,'request_key':'component/partial'}})
        self.assertTrue(f.pipe.poisoned)
        self.assertEqual(f.pipe.protocol_records[-1]['request_bytes_written'], 17)
        count=f.pipe.counter
        with self.assertRaisesRegex(ValueError, 'poisoned'):
            f.pipe.rpc('tools/list', {})
        self.assertEqual(f.pipe.counter, count)
        f.close()
        self.assertTrue(f.pipe.close_report['owner_terminal_proved'])

    def test_asynchronous_native_exit_with_setsid_child_has_original_echild_proof(self):
        f = self.fixture('fork-exit')
        # The detached child retains its stdout, so the original response is
        # unknown at the original deadline even after the native parent exits.
        with self.assertRaises(TimeoutError):
            f.initialize()
        f.close()
        receipt=f.pipe.close_report
        self.assertTrue(receipt['owner_terminal_proved'])
        self.assertEqual(receipt['owner']['closure_proof'], 'waitpid_echild')
        self.assertGreaterEqual(receipt['owner']['reaped_descendants'], 1)
        self.assertTrue(receipt['original_cleanup_budget_met'])


class BoundaryControls(unittest.TestCase):
    def test_only_state_dir_changes_and_original_config_is_unchanged(self):
        original = {'state_dir': '/original', 'hia_worker': {'timeout_seconds': 120, 'threads': 1},
                    'hosts': {'same': {'ssh_target': 'original', 'native_jobs': {'read': '/original/image'}}}}
        snapshot = copy.deepcopy(original)
        selected = ADAPTER._state_config(original, Path('/private-cell'))
        self.assertEqual(original, snapshot)
        self.assertEqual(selected['state_dir'], '/private-cell/controller-state')
        self.assertEqual({k: v for k, v in selected.items() if k != 'state_dir'},
                         {k: v for k, v in original.items() if k != 'state_dir'})

    def test_original_worker_timeout_rejects_changed_or_bool_values(self):
        for value in (True, 119, 121, 120.0, '120'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                ADAPTER._state_config({'hia_worker': {'timeout_seconds': value}}, Path('/private-cell'))

    def test_exact_tuple_refusal_precedes_any_parent_or_command_use(self):
        for runtime, hepta in [('0' * 40, ADAPTER.HEPTA), (ADAPTER.RUNTIME, '0' * 40)]:
            with self.subTest(runtime=runtime, hepta=hepta), self.assertRaisesRegex(ValueError, 'R7/D411'):
                ADAPTER.admit_parent('/absent', '/absent', '/absent', '0' * 64, '/absent/output',
                    expected_runtime_source=runtime, expected_hepta_source=hepta)

    def test_boolean_or_renewed_cell_allowance_is_rejected(self):
        for deadline, calls in [(True, 1), (time.monotonic_ns() - 1, 1),
            (time.monotonic_ns() + 181_000_000_000, 1), (time.monotonic_ns() + 1_000_000_000, True),
            (time.monotonic_ns() + 1_000_000_000, 193)]:
            with self.subTest(deadline=deadline, calls=calls), self.assertRaises(ValueError):
                ADAPTER._deadline(deadline, calls)


if __name__ == '__main__':
    os.umask(0o077)
    unittest.main(verbosity=2)
