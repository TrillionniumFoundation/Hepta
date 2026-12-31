"""Independent runtime JSON, HIA digest, admission and rejection checks."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.build_hia_source_build import build
from tools.generate_hia_runtime_manifest import DIGEST, OUTPUT, generate, generate_digest
from tools.hia_runtime_manifest import ORIGINAL, ROOT, verify


class RuntimeManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.render = assemble_program(OUTPUT.read_bytes())
        cls.digest = assemble_program(DIGEST.read_bytes())

    def invoke(self, program, data, expected=None, capacity=512, status=0xffffffff):
        before = b'\xa5' * capacity
        owners = [_Owner(-1, bytearray(data)), _Owner(-2, bytearray(before)), _Owner(-3, bytearray(1088))]
        machine = _Machine(program, 2_000_000, 64 << 20, None, 128)
        count, = machine.invoke(program.as_dict()['functions'][0],
                                [_View(item, i != 0) for i, item in enumerate(owners)])
        self.assertEqual(owners[0].data, data)
        self.assertEqual(count, status if expected is None else len(expected))
        value = expected or b''
        self.assertEqual(owners[1].data, value + before[len(value):])

    def test_regenerate_and_hash_with_original_body(self):
        self.assertEqual(OUTPUT.read_bytes(), generate())
        self.assertEqual(DIGEST.read_bytes(), generate_digest())
        self.assertEqual(DIGEST.read_bytes().split(b'\n', 1)[1], (ROOT / ORIGINAL).read_bytes().split(b'\n', 1)[1])
        for data in (b'a', bytes(range(55)), bytes(range(56)), bytes(range(64)), bytes(range(65))):
            self.invoke(self.digest, data, sha256(data).digest(), capacity=32)

    def test_four_wire_oracles_and_short_buffer_refusals(self):
        first, second, third = bytes(range(32)), bytes(range(224, 256)), bytes(reversed(range(32)))
        cases = []
        for tag, name, schema in ((b'C', 'cli-control', 'hepta.hia.cli-control-native.v1'),
                                  (b'F', 'cli-format', 'hepta.hia.cli-format-native.v1'),
                                  (b'E', 'machine-encoding', 'hepta.hia.machine-encoding-native.v2')):
            cases.append((tag + first + second + third, {
                'schema': schema, 'image_path': name + '.image.bin', 'source_sha256': third.hex(),
                'compiler_sha256': first.hex(), 'image_sha256': second.hex()}))
        cases.append((b'B' + second + first, {
            'schema': 'hepta.hia.cli-native-bundle.v1', 'control_manifest': 'control/manifest.json',
            'format_manifest': 'format/manifest.json', 'control_manifest_sha256': second.hex(),
            'format_manifest_sha256': first.hex()}))
        for request, fields in cases:
            wire = (json.dumps(fields, sort_keys=True, indent=2) + '\n').encode()
            self.invoke(self.render, request, wire, capacity=len(wire))
            self.invoke(self.render, request, capacity=len(wire) - 1, status=0xfffffffe)
            self.invoke(self.render, request[:-1])
            self.invoke(self.render, request + b'!')
            verify(wire, fields)
            for bad in (wire[:-1], wire + b'\n', wire.replace(b': ', b':', 1),
                        wire.replace(b'hepta', b'Hepta'), wire.replace(b'/', b'//', 1)
                        if b'/' in wire else wire.replace(b'bin', b'BIN'),
                        (json.dumps(fields, indent=2) + '\n').encode()):
                with self.assertRaises(ValueError):
                    verify(bad, fields)

    def test_bad_operation_types_and_incomplete_selection(self):
        for raw in (b'', b'!', b'C', b'X' + bytes(96), b'B' + bytes(96)):
            self.invoke(self.render, raw)
        for option in (True, 1, None):
            with self.assertRaisesRegex(ValueError, 'native source envelopes'):
                build(None, None, None, native_runtime_manifest=option)

    def modern_case(self):
        from hepta.hia_optimization import native_optimization_cli_profile
        profile = native_optimization_cli_profile()
        routes = sorted(profile['route_source_files'])
        keys = [bytes((i * 37 + j) % 256 for j in range(32))
                for i in range(2 + len(routes))]
        expected = {
            'schema': profile['bundle_schema'], 'profile': profile,
            'control_manifest': 'control/manifest.json',
            'control_manifest_sha256': keys[0].hex(),
            'format_manifest': 'format/manifest.json',
            'format_manifest_sha256': keys[1].hex(),
            'route_sources': {name: key.hex()
                              for name, key in zip(routes, keys[2:], strict=True)},
        }
        return b'b' + b''.join(keys), expected

    def vm_result(self, program, data, capacity):
        owners = [_Owner(-1, bytearray(data)), _Owner(-2, bytearray(b'\xa5' * capacity)),
                  _Owner(-3, bytearray(1088))]
        machine = _Machine(program, 2_000_000, 64 << 20, None, 128)
        count, = machine.invoke(program.as_dict()['functions'][0],
                                [_View(item, i != 0) for i, item in enumerate(owners)])
        self.assertEqual(owners[0].data, data)
        self.assertLessEqual(count, capacity)
        self.assertEqual(owners[1].data[count:], b'\xa5' * (capacity - count))
        return bytes(owners[1].data[:count])

    def test_modern_wire_oracles_and_exact_short_buffer_refusals(self):
        from hepta.hia_optimization import native_optimization_cli_profile
        from tools.hia_runtime_manifest import modern_manifest_output_limit, verify_modern_bundle
        profile = native_optimization_cli_profile()
        keys = (bytes(range(32)), bytes(range(224, 256)), bytes(reversed(range(32))))
        for tag, name in ((b'c', 'control'), (b'f', 'format')):
            expected = {
                'schema': profile[name + '_schema'], 'image_path': 'cli-' + name + '.image.bin',
                'compiler_sha256': keys[0].hex(), 'image_sha256': keys[1].hex(),
                'source_sha256': keys[2].hex(),
            }
            request = tag + b''.join(keys)
            wire = (json.dumps(expected, sort_keys=True, indent=2) + '\n').encode()
            self.invoke(self.render, request, wire, capacity=len(wire))
            self.invoke(self.render, request, capacity=len(wire) - 1, status=0xfffffffe)
            self.invoke(self.render, request[:-1])
            self.invoke(self.render, request + b'!')
            verify(wire, expected)
        request, expected = self.modern_case()
        wire = (json.dumps(expected, sort_keys=True, indent=2) + '\n').encode()
        self.assertGreater(len(wire), 1024)
        self.assertEqual(modern_manifest_output_limit(), len(wire))
        self.invoke(self.render, request, wire, capacity=len(wire))
        self.invoke(self.render, request, capacity=len(wire) - 1, status=0xfffffffe)
        self.invoke(self.render, request[:-1])
        self.invoke(self.render, request + b'!')
        verify_modern_bundle(wire, expected)

    def test_modern_reader_rejects_token_profile_and_route_drift(self):
        from tools.hia_runtime_manifest import verify_modern_bundle
        _, expected = self.modern_case()
        wire = (json.dumps(expected, sort_keys=True, indent=2) + '\n').encode()
        malformed = (
            wire[:-1], wire + b'\n', wire.replace(b': ', b':', 1),
            wire.replace(b'hepta', b'Hepta', 1),
            wire.replace(b'"control_manifest":', b'"control_manifest": null,\n  "control_manifest":', 1),
            wire.replace(b'false', b'0', 1),
            (json.dumps(expected, sort_keys=False, indent=2) + '\n').encode(),
        )
        for raw in malformed:
            with self.subTest(raw=raw[:80]), self.assertRaises(ValueError):
                verify_modern_bundle(raw, expected)
        changed = []
        item = deepcopy(expected)
        item['profile']['namespace_field_count'] += 1
        changed.append(item)
        item = deepcopy(expected)
        flag = next(key for key, value in item['profile'].items() if value is False)
        item['profile'][flag] = 0
        changed.append(item)
        item = deepcopy(expected)
        item['profile'][flag] = True
        changed.append(item)
        item = deepcopy(expected)
        item['profile']['route_source_files'].reverse()
        changed.append(item)
        item = deepcopy(expected)
        item['route_sources'].pop(next(iter(item['route_sources'])))
        changed.append(item)
        item = deepcopy(expected)
        item['route_sources']['unexpected.py'] = '0' * 64
        changed.append(item)
        item = deepcopy(expected)
        item['route_sources'][next(iter(item['route_sources']))] = 'A' * 64
        changed.append(item)
        item = deepcopy(expected)
        item['unreviewed_authority'] = False
        changed.append(item)
        for item in changed:
            raw = (json.dumps(item, sort_keys=True, indent=2) + '\n').encode()
            with self.subTest(expected=item), self.assertRaises(ValueError):
                verify_modern_bundle(raw, item)
        item = deepcopy(expected)
        key = next(iter(item['route_sources']))
        item['route_sources'][key] = '0' * 64
        raw = (json.dumps(item, sort_keys=True, indent=2) + '\n').encode()
        self.assertNotEqual(raw, wire)
        with self.assertRaises(ValueError):
            verify_modern_bundle(raw, expected)

    def test_modern_bundle_consumes_all_original_bytes_through_native_protocol(self):
        from tools.hia_runtime_manifest import RuntimeManifest, modern_manifest_output_limit
        _, expected = self.modern_case()
        control, formatter = b'actual control manifest', b'actual formatter manifest'
        route_sources = {name: ('actual source:' + name).encode()
                         for name in expected['route_sources']}
        expected['control_manifest_sha256'] = sha256(control).hexdigest()
        expected['format_manifest_sha256'] = sha256(formatter).hexdigest()
        expected['route_sources'] = {name: sha256(raw).hexdigest()
                                    for name, raw in route_sources.items()}
        runtime = object.__new__(RuntimeManifest)
        calls = []

        def run(label, role, data):
            calls.append((label, role, data))
            program = self.digest if role == 'digest' else self.render
            capacity = 32 if role == 'digest' else modern_manifest_output_limit()
            return self.vm_result(program, data, capacity)

        runtime._run = run
        wire = runtime.bundle(control, formatter, expected, route_sources=route_sources)
        self.assertEqual(wire, (json.dumps(expected, sort_keys=True, indent=2) + '\n').encode())
        self.assertEqual([(label, role) for label, role, _ in calls],
                         [('control-manifest', 'digest'), ('format-manifest', 'digest')]
                         + [('route-' + name, 'digest') for name in sorted(route_sources)]
                         + [('bundle', 'manifest')])
        self.assertEqual([data for _, _, data in calls[:-1]],
                         [control, formatter] + [route_sources[name] for name in sorted(route_sources)])
        self.assertEqual(calls[-1][2],
                         b'b' + b''.join(sha256(raw).digest() for _, _, raw in calls[:-1]))
        legacy = {
            'schema': 'hepta.hia.cli-native-bundle.v1',
            'control_manifest': 'control/manifest.json',
            'control_manifest_sha256': sha256(control).hexdigest(),
            'format_manifest': 'format/manifest.json',
            'format_manifest_sha256': sha256(formatter).hexdigest(),
        }
        calls.clear()
        self.assertEqual(runtime.bundle(control, formatter, legacy),
                         (json.dumps(legacy, sort_keys=True, indent=2) + '\n').encode())
        self.assertEqual(len(calls), 3)
        self.assertEqual(calls[-1][2], b'B' + sha256(control).digest() + sha256(formatter).digest())

    def test_modern_bundle_rejects_missing_bytes_and_changed_native_digest(self):
        from tools.hia_runtime_manifest import LIMIT, RuntimeManifest
        _, expected = self.modern_case()
        routes = {name: name.encode() for name in expected['route_sources']}
        expected['route_sources'] = {name: sha256(raw).hexdigest() for name, raw in routes.items()}
        runtime = object.__new__(RuntimeManifest)
        runtime._run = Mock(side_effect=AssertionError('unexpected native operation'))
        variants = [None, {}, {**routes, 'unexpected.py': b'x'}]
        for value in (b'', 'not bytes', b'x' * (LIMIT + 1)):
            item = dict(routes)
            item[next(iter(item))] = value
            variants.append(item)
        for supplied in variants:
            with self.subTest(supplied=type(supplied).__name__), self.assertRaises(ValueError):
                runtime.bundle(b'control', b'format', expected, route_sources=supplied)
        runtime._run.assert_not_called()
        calls = []

        def changed(label, role, data):
            calls.append((label, role))
            if label.startswith('route-'):
                return b'\x00' * 32
            return sha256(data).digest()

        runtime._run = changed
        with self.assertRaisesRegex(ValueError, 'runtime digest differs'):
            runtime.bundle(b'control', b'format', expected, route_sources=routes)
        self.assertEqual(calls, [('control-manifest', 'digest'), ('format-manifest', 'digest'),
                                 ('route-' + sorted(routes)[0], 'digest')])
        legacy = {'schema': 'hepta.hia.cli-native-bundle.v1'}
        runtime._run = Mock(side_effect=AssertionError('unexpected native operation'))
        with self.assertRaises(ValueError):
            runtime.bundle(b'control', b'format', legacy, route_sources=routes)
        runtime._run.assert_not_called()

    def test_modern_extent_keeps_original_native_time_and_other_operation_bounds(self):
        from tools import hia_runtime_manifest as module
        request, expected = self.modern_case()
        wire = (json.dumps(expected, sort_keys=True, indent=2) + '\n').encode()
        executable = b'explicit mocked executable for process-boundary control'
        selection = {'manifest': b'explicit selection',
                     'runtime_manifest': {'manifest': executable, 'digest': executable}}
        for index, (role, data, allowed) in enumerate((
                ('manifest', request, True), ('manifest', b'B' + bytes(64), False),
                ('manifest', b'c' + bytes(96), False), ('manifest', b'f' + bytes(96), False),
                ('digest', b'bytes to digest', False))):
            with self.subTest(role=role, data=data[:1]), tempfile.TemporaryDirectory() as tmp:
                runtime = module.RuntimeManifest(Path(tmp), selection)
                fd = os.open('/dev/null', os.O_RDONLY | os.O_CLOEXEC)
                with patch.dict(module.PROGRAMS, {role: sha256(executable).hexdigest()}), \
                        patch('tools.build_hia_cli_native._recheck_native_selection') as recheck, \
                        patch.object(module, '_sealed_executable', return_value=(fd, {})), \
                        patch.object(module.subprocess, 'run',
                                     return_value=SimpleNamespace(returncode=0, stdout=wire, stderr=b'')) as run:
                    if allowed:
                        self.assertEqual(runtime._run(str(index), role, data), wire)
                        self.assertEqual(recheck.call_count, 2)
                    else:
                        with self.assertRaisesRegex(ValueError, 'command failed'):
                            runtime._run(str(index), role, data)
                    self.assertEqual(run.call_args.kwargs['timeout'], 20)
                    self.assertEqual(run.call_args.kwargs['env'], {'PATH': ''})
                    self.assertEqual(runtime.commands[0]['wall_limit_seconds'], 20)
                    self.assertIs(runtime.receipt['hosted_manifest_fallback'], False)
                with self.assertRaises(OSError):
                    os.fstat(fd)

    def test_modern_runtime_render_rejects_native_drift_without_fallback(self):
        from tools.hia_runtime_manifest import RuntimeManifest
        request, expected = self.modern_case()
        wire = (json.dumps(expected, sort_keys=True, indent=2) + '\n').encode()
        runtime = object.__new__(RuntimeManifest)
        for raw in (wire.replace(b'hepta', b'Hepta', 1), wire[:-1], wire + b'\n'):
            runtime._run = Mock(return_value=raw)
            with self.assertRaises(ValueError):
                runtime.render('bundle', request, expected)
            runtime._run.assert_called_once_with('bundle', 'manifest', request)
