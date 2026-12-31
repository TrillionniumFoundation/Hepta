"""Actual request-role controls and the unchanged original terminal function.

Python constructs independent fixtures and retains process evidence. Native
images own admission, projection, schema and terminal decisions. This is not
a public Worker provider or installed Worker qualification.
"""
from __future__ import annotations
import ast
import builtins
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import time
import types

from experiments.hia_native_worker_release_recovery_v1 import source_admission as admission
from experiments.hia_native_worker_read_recovery_v1 import current_profile as profile

require = profile.require
MAX_FRAME = (16 << 20) + 4096


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False, allow_nan=False).encode()


def response_recipe(version, request_id, completed):
    def field(key, value=None):
        name = key.encode('ascii')
        if value is None:
            return bytes((1, len(name), 0)) + name
        text = value.encode('ascii')
        return bytes((0, len(name), len(text))) + name + text
    require(len(request_id) == 66 and request_id.startswith('r-')
            and all(c in '0123456789abcdef' for c in request_id[2:]),
            'response fixture request identity differs')
    raw = field('contract_version', version) + field('request_id', request_id)
    raw += field('status', 'completed' if completed else 'rejected')
    raw += field('result' if completed else 'error')
    require(len(raw) <= 192, 'response recipe exceeds the original fixed header')
    return struct.pack('<Q8sQQ192s', 4300, b'HIAWRC01', len(raw), 0, raw)


def rejected_response(version, request_id):
    """Complete current error envelope; every error field is catalog-required."""
    return {'contract_version': version, 'request_id': request_id, 'status': 'rejected',
            'error': {'code': 'E_HIA_REQUEST_CONFLICT', 'phase': 'request',
                      'message': 'existing request', 'retry_action': 'observe_original',
                      'details_artifact': None}}


def terminal_modules(controls):
    """Load both complete historical modules without ambient legacy imports.

    The original adapter's late sealed-transport import resolves only to its
    captured peer. Current JSON materialization and source resource helpers
    remain current Core imports and are separately bound by the preflight.
    """
    names = ('hepta/hia_scalar_reference_native.py', 'hepta/hia_worker_request_native.py')
    require(set(controls) == set(names) | {'tests/test_hia_worker_terminal_runtime.py'}
            and all(type(controls[name]) is bytes for name in controls),
            'complete original terminal dependency inventory differs')
    original_import = builtins.__import__
    scalar = types.ModuleType('_retained_terminal_scalar_controls')
    scalar.__package__ = 'hepta'
    scalar.__file__ = 'captured-original:' + names[0]
    exec(compile(controls[names[0]], scalar.__file__, 'exec'), scalar.__dict__)

    def importer(name, globals=None, locals=None, fromlist=(), level=0):
        if ((level == 1 and name == 'hia_scalar_reference_native'
                and globals is not None and globals.get('__package__') == 'hepta')
                or (level == 0 and name == 'hepta.hia_scalar_reference_native')):
            require(tuple(fromlist) == ('sealed_reference_bytes',),
                    'original terminal sealed import boundary differs')
            return scalar
        return original_import(name, globals, locals, fromlist, level)

    adapter = types.ModuleType('_retained_request_terminal_controls')
    adapter.__package__ = 'hepta'
    adapter.__file__ = 'captured-original:' + names[1]
    adapter.__dict__['__builtins__'] = {**vars(builtins), '__import__': importer}
    exec(compile(controls[names[1]], adapter.__file__, 'exec'), adapter.__dict__)
    require(importer('hia_scalar_reference_native', adapter.__dict__, None,
                     ('sealed_reference_bytes',), 1) is scalar,
            'original terminal sealed peer was not loaded')
    return adapter, scalar


def role_controls(executables, log, catalog):
    from hepta.hia_agent_contract import VERSION
    from experiments.hia_native_worker_read_recovery_v1.build_stdio import process_call
    records = []

    def invoke(role, payload, expected, *, status=0, sealed_input=True, arguments=()):
        item = executables[role]
        result, row = process_call(Path(item['path']), item['image'], payload, log,
                                  sealed_input=sealed_input, arguments=arguments)
        require((result.returncode, result.stdout, result.stderr) == (status, expected, b''),
                'actual request role differs: ' + role + ' return=' + str(result.returncode)
                + ' output=' + repr(result.stdout[:96]))
        records.append({**row, 'comparison_passed': True})
        return result.stdout

    pin = catalog['sha256']
    reference = {'id': 'a-123', 'sha256': 'b' * 64, 'uri': 'hia://artifacts/a-123'}
    arguments = {'artifact': reference, 'catalog_sha256': pin, 'max_bytes': 512}
    request = {'schema': 'hia-agent-worker-request-v1', 'tool': 'hia_read',
               'arguments': arguments, 'profile_sha256': '1' * 64, 'catalog_sha256': pin}
    admitted = wire(request)
    original = {**request, 'request_sha256': sha256(admitted).hexdigest()}
    packet = struct.pack('<8sQ64s', b'HIAWRA01', 4300, pin.encode()) + wire(original)
    actual = invoke('hia-worker-admit', packet, admitted)
    # Both projections consume the actual five-field admitted native output.
    invoke('hia-agent-worker-arguments', struct.pack('<Q8s', 4300, b'HIAWAP01') + actual,
           struct.pack('<Q', len(wire(arguments))) + wire(arguments))
    journal = wire({'arguments': arguments, 'tool': 'hia_read'})
    invoke('hia-worker-journal-call', struct.pack('<Q8s', 4300, b'HIAWJP01') + actual,
           struct.pack('<Q', len(journal)) + journal)
    invoke('hia-worker-admit', struct.pack('<8sQ64s', b'HIAWRA01', 4300, pin.encode())
           + wire({**original, 'request_sha256': '0' * 64}), b'', status=2)
    invoke('hia-worker-admit', packet, b'', arguments=('unexpected',), status=64)
    invoke('hia-worker-admit', struct.pack('<8sQ64s', b'HIAWRA01', 639, pin.encode())
           + wire(original), b'', status=2)

    invoke('hia-worker-data', struct.pack('<Q8s', 4300, b'HIAWDV01')
           + wire({'unicode': '葡萄', 'array': [None, True, -0.0]}), struct.pack('<Q', 1))
    invoke('hia-worker-data', struct.pack('<Q8s', 4300, b'HIAWDV01') + b'{',
           struct.pack('<Q', 0xffffffff))
    invoke('hia-worker-data', struct.pack('<Q8s', 4300, b'HIAWDV01') + b'{"a":1,"a":2}',
           struct.pack('<Q', 0xfffffffc))

    def schema(role, ordinal, value, status, *, identity=pin):
        invoke(role, struct.pack('<Q', ordinal) + identity.encode() + wire(value),
               struct.pack('<Q', status))

    schema('hia-agent-mcp-input-schema', 3, arguments, 0)
    schema('hia-agent-mcp-input-schema', 3, {**arguments, 'max_bytes': 65536}, 0)
    for size in (511, 65537, True):
        schema('hia-agent-mcp-input-schema', 3, {**arguments, 'max_bytes': size}, 1)
    schema('hia-agent-mcp-input-schema', 3, arguments, 0xfffffffd,
           identity='28673df88e8a1af7403b68c200f6c39df3f63bc9b3b491e349db07326395be2f')
    for format_name in ('hia-asm.v1', 'hia-asm.v2', 'core-json', 'core-workspace-json.v1',
                        'module-workspace-json.v1'):
        candidate = {'catalog_sha256': pin, 'context': {'id': 'c-1', 'sha256': 'c' * 64},
                     'request_key': 'current-schema-format',
                     'change': {'kind': 'import', 'format': format_name, 'source': reference}}
        schema('hia-agent-mcp-input-schema', 6, candidate, 0)
    schema('hia-agent-mcp-input-schema', 6,
           {**candidate, 'change': {**candidate['change'], 'format': 'unsupported-v99'}}, 1)

    request_id = 'r-' + 'a' * 64
    result = {'artifact': reference, 'encoding': 'utf8', 'content': 'abc', 'next_cursor': None}
    response = {'contract_version': VERSION, 'request_id': request_id,
                'status': 'completed', 'result': result}
    invoke('hia-worker-response', response_recipe(VERSION, request_id, True) + wire(result),
           struct.pack('<Q', len(wire(response))) + wire(response))
    rejected = rejected_response(VERSION, request_id)
    error = rejected['error']
    invoke('hia-worker-response', response_recipe(VERSION, request_id, False) + wire(error),
           struct.pack('<Q', len(wire(rejected))) + wire(rejected))
    schema('hia-agent-mcp-response-schema', 3, response, 0)
    schema('hia-agent-mcp-response-schema', 3, {**response, 'result': []}, 1)
    schema('hia-agent-mcp-response-schema', 3, rejected, 0)
    # Retain the original incomplete response as an explicit negative. Each
    # newly supplied field must also be independently required by native HIA.
    incomplete = {key: error[key] for key in ('code', 'message')}
    schema('hia-agent-mcp-response-schema', 3, {**rejected, 'error': incomplete}, 1)
    for missing in ('phase', 'retry_action', 'details_artifact'):
        schema('hia-agent-mcp-response-schema', 3,
               {**rejected, 'error': {key: value for key, value in error.items() if key != missing}}, 1)
    require({row['role'] for row in records} == set(executables) - {'hia-worker-terminal'},
            'not every nonterminal current role was exercised')
    return {'calls': len(records), 'records': records, 'current_module_format_schema_passed': True,
            'module_business_execution_qualified': False, 'ordinary_mcp_worker_qualified': False}


def original_terminal_controls(executable, controls, output):
    """Execute the complete original check with its original process budgets."""
    output = Path(output)
    output.mkdir(mode=0o700)
    objects = output / 'objects'
    objects.mkdir(mode=0o700)
    target = Path(executable['path'])
    image = admission.read_regular(target)
    require(admission.pin(image) == executable['image'], 'terminal executable differs')
    records = []

    def keep(raw):
        require(type(raw) is bytes and len(raw) <= MAX_FRAME, 'original process evidence exceeds bound')
        pin = admission.pin(raw)
        path = objects / pin['sha256']
        if path.exists():
            require(admission.read_regular(path, max_bytes=MAX_FRAME) == raw, 'process evidence changed')
        else:
            with path.open('xb') as stream:
                stream.write(raw)
        return pin

    class CapturedExecutable:
        def __fspath__(self):
            require(admission.read_regular(target) == image, 'original terminal path changed')
            return str(target)

        def read_bytes(self):
            raw = admission.read_regular(target)
            require(raw == image, 'original terminal image changed')
            return raw

    class Recorder:
        @staticmethod
        def run(args, **kwargs):
            require(kwargs.get('capture_output') is True and kwargs.get('env') == {'PATH': ''}
                    and kwargs.get('check', False) is False, 'original terminal process contract differs')
            first = os.fspath(args[0])
            descriptors = {}
            if first == str(target):
                require(kwargs.get('timeout') == 30 and type(kwargs.get('input')) is bytes,
                        'original terminal test budget changed')
                payload = kwargs['input']
                require(admission.read_regular(target) == image, 'terminal image changed before launch')
            else:
                require(first.startswith('/proc/self/fd/') and 'timeout' not in kwargs
                        and type(kwargs.get('stdin')) is int, 'original standalone admission route changed')
                fd = int(first.removeprefix('/proc/self/fd/'))
                require(kwargs.get('pass_fds') == (fd,) and os.pread(fd, len(image) + 1, 0) == image,
                        'standalone admission is not the original captured terminal image')
                source_fd = kwargs['stdin']
                size = os.fstat(source_fd).st_size
                require(0 <= size <= MAX_FRAME, 'standalone admission frame exceeds bound')
                payload = os.pread(source_fd, size + 1, 0)
                require(len(payload) == size, 'standalone admission frame extent differs')
                descriptors = {fd: image, source_fd: payload}
            row = {'index': len(records), 'args': [os.fspath(arg) for arg in args],
                   'original_timeout_seconds': kwargs.get('timeout'), 'input': keep(payload),
                   'completed': False, 'timed_out': False, 'sealed_route': bool(descriptors)}
            records.append(row)
            started = time.monotonic_ns()
            try:
                result = subprocess.run(args, **kwargs)
                row.update(completed=True, returncode=result.returncode,
                           stdout=keep(result.stdout), stderr=keep(result.stderr))
                return result
            except BaseException as exc:
                row.update(error=repr(exc), timed_out=isinstance(exc, subprocess.TimeoutExpired))
                if isinstance(exc, subprocess.TimeoutExpired):
                    row.update(stdout=keep(exc.stdout or b''), stderr=keep(exc.stderr or b''))
                raise
            finally:
                row['elapsed_ns'] = time.monotonic_ns() - started
                row['retained_descriptors_unchanged'] = all(
                    os.pread(fd, len(raw) + 1, 0) == raw for fd, raw in descriptors.items())
                row['executable_after'] = admission.read_regular(target) == image
                with (output / ('call-' + str(row['index']) + '.json')).open('xb') as stream:
                    stream.write(profile.canonical(row))
                require(row['retained_descriptors_unchanged'] and row['executable_after'],
                        'original terminal process input or image changed')

    adapter, _scalar = terminal_modules(controls)
    adapter.subprocess = Recorder
    original_import = builtins.__import__

    def importer(name, globals=None, locals=None, fromlist=(), level=0):
        if name == 'hepta.hia_worker_request_native' and level == 0:
            require(tuple(fromlist) == ('_standalone_admit', '_materialize_request'),
                    'original terminal import boundary differs')
            return adapter
        return original_import(name, globals, locals, fromlist, level)

    source = controls['tests/test_hia_worker_terminal_runtime.py']
    tree = ast.parse(source)
    functions = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'check']
    require(len(functions) == 1, 'original terminal check is absent or ambiguous')
    namespace = {'__name__': '_retained_original_terminal_check',
                 '__file__': 'captured-original:tests/test_hia_worker_terminal_runtime.py',
                 '__builtins__': {**vars(builtins), '__import__': importer}}
    exec(compile(source, namespace['__file__'], 'exec'), namespace)
    namespace['subprocess'] = Recorder
    stdout = io.StringIO()
    report = {'original_function_ast': admission.pin(ast.dump(functions[0], include_attributes=False).encode()),
              'original_source': admission.pin(source), 'passed': False,
              'installed_worker_qualified': False, 'ordinary_mcp_worker_qualified': False}
    try:
        with redirect_stdout(stdout):
            namespace['check'](CapturedExecutable())
        require(len(records) == 42 and all(row['completed'] for row in records)
                and sum(row['sealed_route'] for row in records) == 3,
                'original terminal test inventory was not completely executed')
        report['passed'] = True
    finally:
        report['process_calls'] = len(records)
        report['process_records'] = records
        (output / 'original-stdout.log').write_bytes(stdout.getvalue().encode())
        (output / 'REPORT.json').write_bytes(profile.canonical(report))
    return report
