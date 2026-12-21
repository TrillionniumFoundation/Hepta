"""Rebuild and execute the seven non-schema controller filters from HIA.

The original fixed compiler limits and child budgets are retained. The three
complete schema filters require the separately admitted G3 producer. This
component qualification does not install a controller or admit its complete
cold chain, G3 producer, or other eight stateful members.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import time
import traceback
import unittest

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

ROLES = {'mcp-request': 'mcp_request_route', 'mcp-reply': 'mcp_reply_wire',
         'mcp-terminal': 'mcp_terminal_admission', 'mcp-negotiation': 'mcp_negotiation',
         'mcp-catalog': 'mcp_catalog_wire', 'mcp-uri': 'mcp_resource_uri',
         'job-terminal-receipt': 'job_terminal_receipt'}
SCHEMAS = ('agent_schema', 'agent_response_schema', 'agent_verify_response_schema')
AUTHORS = (('generate_hia_mcp_request', 'mcp_request_route'),
           ('generate_hia_mcp_reply', 'mcp_reply_wire'),
           ('generate_hia_mcp_terminal', 'mcp_terminal_admission'),
           ('generate_hia_mcp_negotiation', 'mcp_negotiation'),
           ('generate_hia_mcp_catalog', 'mcp_catalog_wire'),
           ('generate_hia_mcp_uri', 'mcp_resource_uri'),
           ('generate_hia_job_terminal_receipt', 'job_terminal_receipt'),
           ('generate_hia_controller_stdio_packer', 'controller_stdio_packer'))


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def require(value, reason):
    if not value:
        raise ValueError(reason)


def snapshot(path):
    before = path.stat()
    raw = path.read_bytes()
    after = path.stat()
    fields = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
    identity = tuple(getattr(before, field) for field in fields)
    require(identity == tuple(getattr(after, field) for field in fields)
            and len(raw) == before.st_size, 'source changed during capture: ' + str(path))
    return raw, identity


def qualify(directory):
    captures = {}
    for package in ('hepta', 'tools', 'tests'):
        for path in sorted((ROOT / package).rglob('*.py')):
            captures[path] = snapshot(path)
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    from tools.generate_hia_agent_schema import document
    from tools.generate_hia_controller_stdio_packer import MAGIC, MODES, template
    from tools.qualify_hia_selfhost import build_seed, compile_stage, invoke
    from tools.qualify_hia_selfhost_cli import inspect_executable

    source_root = ROOT / 'examples/hia_bootstrap'
    started = time.monotonic()
    sources = {}
    for name in (*ROLES.values(), *SCHEMAS, 'controller_stdio_packer', 'selfhost'):
        path = source_root / (name + '.hepta')
        captures[path] = snapshot(path)
        sources[name] = captures[path][0]
    for relative in ('docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json', 'docs/HIA_SELFHOST_CORE_SUPPORT.json'):
        path = ROOT / relative
        captures[path] = snapshot(path)
    for module, name in AUTHORS:
        author = importlib.import_module('tools.' + module)
        captures[Path(author.__file__)] = snapshot(Path(author.__file__))
        require(author.render().encode() == sources[name], 'HIA author replay differs: ' + name)
    for profile, name in zip(('input', 'response', 'verify'), SCHEMAS):
        require(render_assembly(document(profile=profile)).encode() == sources[name],
                'complete current schema replay differs: ' + name)
    counts = {}
    for name, raw in sources.items():
        checked = assemble_program(raw).as_dict()
        counts[name] = {'functions': len(checked['functions']),
            'blocks_total': sum(len(fn['blocks']) for fn in checked['functions']),
            'instructions': sum(len(block['ops']) for fn in checked['functions'] for block in fn['blocks'])}
    compilation = directory / 'compiled'
    compilation.mkdir()
    seed, seed_receipt = build_seed(compilation)
    first, first_receipt = compile_stage(compilation, 'B1', seed, sources['selfhost'], image_format='seed-shared')
    second, second_receipt = compile_stage(compilation, 'B2', first, sources['selfhost'])
    require(first.read_bytes() == second.read_bytes(), 'functional compiler fixed point differs')
    images, compilation_receipts = {}, {}
    for name in ('controller_stdio_packer', *ROLES.values()):
        image, receipt = compile_stage(compilation, name, second, sources[name])
        images[name], compilation_receipts[name] = image, receipt
    packed = directory / 'packed'
    packed.mkdir()
    products = {}
    for role, name in ROLES.items():
        payload = images[name].read_bytes()
        wire = struct.pack('<2Q', MAGIC, MODES[role]) + payload
        result, output = invoke(packed, 'pack-' + role, images['controller_stdio_packer'], wire,
                                capacity=1 << 20, workspace_size=0)
        require(result.get('status') == 'returned' and result.get('abi_status') == 0
                and result.get('source_unchanged') is True
                and result.get('forbidden_compiler_modules_loaded') == [],
                'native HIA controller packing did not complete: ' + role)
        size = result['core_u32']
        prefix, call = template(MODES[role])
        require(type(size) is int and size == len(prefix) + len(payload) and size <= 1 << 20,
                'controller packed image extent differs: ' + role)
        # Independent expectation only. The actual HIA output supplies the ELF.
        expected = bytearray(prefix + payload)
        struct.pack_into('<QQ', expected, 96, size, size)
        struct.pack_into('<i', expected, call, len(prefix) - call - 4)
        require(output[:size] == expected, 'original controller transport bytes differ: ' + role)
        inventory = inspect_executable(output[:size])
        path = packed / ('hia-agent-' + role)
        with path.open('xb') as stream:
            stream.write(output[:size])
        path.chmod(0o700)
        products[role] = {'path': str(path), **pin(path.read_bytes()), 'mode': MODES[role],
                         'source': name, 'packing_receipt': result, 'elf_inventory': inventory,
                         'flat_image': str(images[name]), 'flat_image_pin': pin(payload)}
    cases = directory / 'cases'
    cases.mkdir()
    result, calls = qualify_packed(products, cases)
    for name, module in tuple(sys.modules.items()):
        if name.startswith(('hepta.', 'tools.', 'tests.')) and getattr(module, '__file__', None):
            path = Path(module.__file__).resolve()
            if path.is_relative_to(ROOT):
                require(path in captures, 'loaded source was absent from initial capture: ' + str(path))
    for path, value in captures.items():
        require(snapshot(path) == value, 'captured source changed: ' + str(path))
    for value in products.values():
        require(pin(Path(value['path']).read_bytes()) == {key: value[key] for key in ('bytes', 'sha256')},
                'produced controller image changed')
        require(pin(Path(value['flat_image']).read_bytes()) == value['flat_image_pin'],
                'compiled controller input changed')
    report = {'schema': 'hepta.hia.controller-stdio-functional.v1',
        'complete': (result.wasSuccessful() and result.testsRun == 26 and not result.skipped
                     and not result.expectedFailures and not result.unexpectedSuccesses),
        'tests': result.testsRun, 'skipped': result.skipped,
        'errors': [(str(test), error) for test, error in result.errors],
        'failures': [(str(test), error) for test, error in result.failures],
        'expected_failures': [(str(test), error) for test, error in result.expectedFailures],
        'unexpected_successes': [str(test) for test in result.unexpectedSuccesses],
        'source_root': str(ROOT),
        'source_inputs': {str(path.relative_to(ROOT)): pin(raw) for path, (raw, _) in captures.items()},
        'source_counts': counts, 'compiler': pin(second.read_bytes()),
        'compiler_generations': [seed_receipt, first_receipt, second_receipt],
        'compilation_receipts': compilation_receipts, 'products': products,
        'native_calls': len(calls), 'calls': calls, 'python': sys.version,
        'uri_private_buffer_native_calls': len(list((cases / 'uri-private').glob('*.receipt.json'))),
        'seconds': time.monotonic() - started,
        'qualified_scope': 'seven non-schema controller filters; exact current sources and original cases',
        'pending_complete_schema_filters': list(SCHEMAS), 'full_cold_chain_qualified': False,
        'g3_qualified': False, 'whole_controller_qualified': False, 'production_activated': False}
    (directory / 'REPORT.json').write_text(json.dumps(report, indent=2) + '\n')
    require(report['complete'], 'controller component test suite did not complete')
    return report


def qualify_packed(products, area):
    from tests.hia_controller_stdio_fixture import sealed_reference_bytes
    from tests.test_hia_mcp_request_native import RoutingCases
    from tests.test_hia_mcp_reply_native import ReplyCases
    from tests.test_hia_mcp_negotiation_native import NegotiationCases
    from tests.test_hia_mcp_catalog_native import CatalogCases, McpCatalogNativeTests
    from tests.test_hia_mcp_terminal_native import TerminalCases
    from tests.test_hia_mcp_uri_native import (
        UriCases, McpUriNativeTests, ALLOWED, DESCRIPTOR_BYTES, MAGIC, PREFIX, INVALID_ENVELOPE)
    from tests.test_hia_job_terminal_receipt import JobTerminalReceiptTests

    calls = []

    def run(role, wire):
        name = role + '-' + str(len(calls) + 1)
        started = time.monotonic()
        with sealed_reference_bytes(wire) as fd:
            os.lseek(fd, 0, os.SEEK_SET)
            result = subprocess.run([products[role]['path']], stdin=fd, capture_output=True,
                                    timeout=3, check=False, env={'PATH': ''})
        frame_refusal = role == 'mcp-uri' and len(wire) < 2
        if frame_refusal:
            require(result.returncode == 2 and not result.stdout and not result.stderr,
                    'original short-frame refusal differs')
            status = None
        else:
            require(result.returncode == 0 and result.stderr == b'', 'controller process failed: ' + role)
            require(8 <= len(result.stdout) <= 8 + (8 << 20) + 32, 'controller result extent differs')
            status = struct.unpack_from('<Q', result.stdout)[0]
        (area / (name + '.input.bin')).write_bytes(wire)
        (area / (name + '.output.bin')).write_bytes(result.stdout)
        calls.append({'role': role, 'case': name, 'input': pin(wire), 'output': pin(result.stdout),
                      'seconds': time.monotonic() - started, 'exit_code': result.returncode, 'status': status})
        return status, result.stdout[8:]

    def method(role):
        def call(self, wire):
            return run(role, wire)
        return call

    def check_uri_public(self, wire):
        status, output = self.run_wire(wire)
        if len(wire) < 2:
            self.assertIsNone(status)
            self.assertEqual(output, b'')
        elif ALLOWED.fullmatch(wire):
            self.assertEqual(status, DESCRIPTOR_BYTES)
            self.assertEqual(struct.unpack('<8s2Q', output), (MAGIC, len(wire), len(wire) - len(PREFIX)))
        else:
            self.assertEqual(status, INVALID_ENVELOPE)
            self.assertEqual(output, b'')

    classes = []
    for name, cases, operation, role in (
        ('Request', RoutingCases, 'run_route', 'mcp-request'),
        ('Reply', ReplyCases, 'run_reply', 'mcp-reply'),
        ('Negotiation', NegotiationCases, 'run_wire', 'mcp-negotiation'),
        ('Catalog', CatalogCases, 'run_wire', 'mcp-catalog'),
        ('Terminal', TerminalCases, 'run_terminal', 'mcp-terminal'),
        ('Uri', UriCases, 'run_wire', 'mcp-uri'),
    ):
        methods = {operation: method(role)}
        if name == 'Catalog':
            methods['test_current_installed_catalog'] = McpCatalogNativeTests.test_current_installed_catalog
        if name == 'Uri':
            # The sealed executable publishes no body on refusal. The private
            # mutable buffer is tested separately by the original native cases.
            methods['check'] = check_uri_public
        classes.append(type('Packed' + name, (cases, unittest.TestCase), methods))

    class OriginalUriPrivate(McpUriNativeTests):
        @classmethod
        def setUpClass(cls):
            cls.folder = area / 'uri-private'
            cls.folder.mkdir()
            cls.image = Path(products['mcp-uri']['flat_image'])
            cls.sequence = 0

    classes.append(OriginalUriPrivate)

    class PackedReceipt(JobTerminalReceiptTests):
        @classmethod
        def setUpClass(cls):
            cls.program = Path(products['job-terminal-receipt']['path'])

        def classify(self, payload):
            status, body = run('job-terminal-receipt', payload)
            if not body:
                return status, None
            magic, state = struct.unpack('<8sQ', body)
            self.assertEqual((status, magic), (16, b'HIAJTV01'))
            return status, state

    classes.append(PackedReceipt)
    suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(cls) for cls in classes)
    require(suite.countTestCases() == 26, 'complete original controller case domain differs')
    with (area / 'tests.log').open('x') as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    return result, calls


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, required=True)
    args = parser.parse_args()
    directory = args.directory.absolute()
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    try:
        report = qualify(directory)
    except BaseException:
        (directory / 'FAILURE.txt').write_text(traceback.format_exc())
        raise
    print(json.dumps({key: report[key] for key in
        ('complete', 'tests', 'native_calls', 'seconds', 'qualified_scope', 'whole_controller_qualified')},
        indent=2))


if __name__ == '__main__':
    main()
