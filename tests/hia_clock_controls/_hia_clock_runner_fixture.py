"""Exact function AST with fixed clock/Popen/signal substitutes, never a real child."""
import ast
import builtins
import copy
from hashlib import sha256
import json
import math
from pathlib import Path
import stat
import tempfile
import types

ROOT = Path(__file__).resolve().parents[2]
ARTIFACT = b'FIXED TEST DATA ONLY; NOT AN EXECUTABLE IMAGE\n'
BUFFER = b'fixed owned byte observation\n'

class ExecutionResultRejected(Exception):
    pass

class FixedTimeoutExpired(Exception):
    def __init__(self, args, timeout):
        self.cmd, self.timeout = args, timeout

def reject(*args, **kwargs):
    raise AssertionError(('unexpected fixture rejection', args, kwargs))

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()

def observation(argument, kind, data):
    return {'argument': argument, 'kind': kind, 'byte_length': len(data),
            'sha256': sha256(data).hexdigest()}

class Fixture:
    def __init__(self, mode, options):
        self.mode, self.options = mode, options
        self.now = 0
        self.events, self.imports, self.popen_calls, self.communicates, self.signal_calls = [], [], [], [], []
        self.validations, self.snapshots, self.temp_entries = 0, 0, 0
        self.temp_path, self.request = None, None
        self.cleaned = False
        self.signatures = {'fixed_case': {'params': ['fixture_buffer']}}
        self.cases = [{'function': 'fixed_case', 'arguments': [{'fixture_bytes': list(BUFFER)}]}]
        row = {'buffers': [observation(0, 'fixture_buffer', BUFFER)] if mode == 'native' else []}
        report = {'schema': 'hepta.hia.agent.' + mode + '-observation.v1',
            'artifact_sha256': sha256(ARTIFACT).hexdigest(), 'planned_cases': 1,
            'repetitions': 1, 'warmup': 0, 'complete': True, 'observations': [row]}
        self.stdout = b'{' if options.get('invalid_report') else canonical(report)

    def monotonic_ns(self):
        self.events.append({'event': 'clock_read', 'ns': self.now})
        return self.now

    def advance(self, phase, ns):
        if ns is not None:
            assert type(ns) is int and ns >= self.now
            self.now = ns
            self.events.append({'event': phase, 'ns': ns})

    def importer(self, name, globals=None, locals=None, fromlist=(), level=0):
        self.imports.append({'name': name, 'fromlist': list(fromlist), 'level': level})
        assert name == 'hia_agent_selfhost_execution' and level == 1
        assert tuple(fromlist) == ('ExecutionResultRejected',)
        return types.SimpleNamespace(ExecutionResultRejected=ExecutionResultRejected)

    def temporary(self, **kwargs):
        assert kwargs == {'prefix': 'hia-agent-run-', 'dir': None}
        owner = self
        class FixedDataDirectory:
            def __enter__(self):
                owner.temp_entries += 1
                self.real = tempfile.TemporaryDirectory(prefix='hia-fixed-clock-data-')
                owner.temp_path = Path(self.real.__enter__())
                return str(owner.temp_path)
            def __exit__(self, kind, value, traceback):
                # Real files are fixed data, never executable or loaded.
                for path in owner.temp_path.iterdir():
                    assert path.is_file() and not path.is_symlink()
                    assert stat.S_IMODE(path.stat().st_mode) & 0o111 == 0
                    assert path.read_bytes() in (ARTIFACT, BUFFER)
                result = self.real.__exit__(kind, value, traceback)
                assert not owner.temp_path.exists()
                owner.cleaned = True
                owner.advance('fixed_temp_cleanup_consumption', owner.options.get('cleanup_at_ns'))
                return result
        return FixedDataDirectory()

    def wire(self, value):
        result = canonical(value)
        if type(value) is dict and 'artifact' in value:
            self.request = value
            self.advance('fixed_pre_spawn_serialization', self.options.get('admission_at_ns'))
        return result

    def loads(self, raw):
        assert raw == self.stdout
        self.advance('fixed_report_consumption', self.options.get('report_at_ns'))
        return json.loads(raw)

    def stable_read(self, path, size):
        assert self.mode == 'native' and Path(path) == self.temp_path / 'buffer-0-0'
        assert size == len(BUFFER)
        self.snapshots += 1
        raw = Path(path).read_bytes()
        assert raw == BUFFER
        self.advance('fixed_snapshot_consumption', self.options.get('snapshot_at_ns'))
        return raw

    def validate_cases(self, signatures, cases):
        assert signatures == self.signatures and cases == self.cases
        self.validations += 1

    def killpg(self, pid, number):
        assert pid == 4242 and number in (0, 9)
        self.signal_calls.append({'pid': pid, 'number': number, 'substitute_only': True})
        if number == 0:
            raise ProcessLookupError('fixed absent process group')

    def popen(self, argv, **kwargs):
        assert argv == ['/never-executed/fixed-python', '-B', '-E', '-s', '-m',
            'hepta.hia_agent_runner', '4241', str(256 << 20), '1']
        assert kwargs == {'cwd': ROOT, 'stdin': -1, 'stdout': -1, 'stderr': -1,
                          'start_new_session': True}
        self.popen_calls.append({'argv': argv, 'kwargs': {k: str(v) if isinstance(v, Path) else v
                                                       for k, v in kwargs.items()}, 'substitute_only': True})
        owner = self
        class FixedProcess:
            args = argv
            pid = 4242
            returncode = owner.options.get('returncode', 0)
            def communicate(self, data=None, *, timeout):
                owner.communicates.append({'input_present': data is not None, 'timeout': timeout})
                if len(owner.communicates) == 1:
                    assert data == canonical(owner.request) and timeout == 0.1
                    assert Path(owner.request['artifact']).read_bytes() == ARTIFACT
                    owner.advance('fixed_communicate_completion', owner.options.get('communicate_at_ns', 50_000_000))
                    if owner.options.get('timeout_exception'):
                        raise FixedTimeoutExpired(argv, timeout)
                else:
                    assert owner.options.get('timeout_exception') and data is None and timeout == 5
                return owner.stdout, b''
        return FixedProcess()

    def run(self):
        path = ROOT / 'hepta/hia_agent_runner.py'
        raw = path.read_bytes()
        tree = ast.parse(raw)
        nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'run_native_batch']
        assert len(nodes) == 1
        # Only the exact one function definition is compiled. Imports inside it
        # are intercepted; no project module is imported or executed.
        module = ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(nodes[0])], type_ignores=[]))
        safe_builtins = dict(vars(builtins), __import__=self.importer)
        namespace = {'__builtins__': safe_builtins, '__file__': str(path),
            'sys': types.SimpleNamespace(platform='linux', executable='/never-executed/fixed-python'),
            'time': types.SimpleNamespace(monotonic_ns=self.monotonic_ns),
            'os': types.SimpleNamespace(getpid=lambda: 4241, killpg=self.killpg),
            'subprocess': types.SimpleNamespace(Popen=self.popen, PIPE=-1, TimeoutExpired=FixedTimeoutExpired),
            'signal': types.SimpleNamespace(SIGKILL=9, SIGXCPU=24, SIGABRT=6),
            'tempfile': types.SimpleNamespace(TemporaryDirectory=self.temporary),
            'json': types.SimpleNamespace(loads=self.loads), 'Path': Path, 'sha256': sha256, 'math': math,
            'reject': reject, 'wire': self.wire, 'validate_cases': self.validate_cases,
            '_execution_module': lambda mode: None, '_execution_temporary_root': lambda root: None,
            'LOANS': {'fixture_buffer'}, 'buffer_bytes': lambda value: bytes(value['fixture_bytes']),
            'buffer_observation': observation, 'stable_read': self.stable_read}
        exec(compile(module, str(path), 'exec'), namespace)
        result = namespace['run_native_batch'](ARTIFACT, self.signatures, self.cases,
            timeout_ms=self.options.get('timeout_ms', 100), memory_bytes=256 << 20, _mode=self.mode)
        assert result['termination_confirmed'] is True
        if result['started']:
            assert len(self.popen_calls) == 1 and self.cleaned and self.temp_entries == 1
            assert self.validations == int(self.mode == 'native')
        return {'result': result, 'clock_events': self.events, 'popen_calls': self.popen_calls,
            'communicates': self.communicates, 'substitute_signal_calls': self.signal_calls,
            'imports_intercepted': self.imports, 'snapshot_reads': self.snapshots,
            'temporary_data_entries': self.temp_entries, 'temporary_data_cleaned': self.cleaned,
            'real_subprocesses_started': 0, 'real_os_signals_sent': 0,
            'project_modules_imported': 0, 'vm_or_native_or_elf_executed': False}

