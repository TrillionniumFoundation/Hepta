"""Execute the complete generated configuration decoder and profile policy."""
from __future__ import annotations

import copy
import importlib.util
import json
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASE = Path(os.environ.get('HEPTA_ENVIRONMENT_CONTROL_SOURCE', str(ROOT))).resolve(strict=True)
sys.path.insert(0, str(BASE))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View

PROFILE = 'explicit-request-v1'
FIELD = 'hia_environment_profile'


def load_author(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fixture():
    roles = {'entry': 'hia-job-entry', 'submit': 'hia-job-submit',
             'observation': 'hia-job-observation', 'cancel': 'hia-job-cancel',
             'launcher': 'hia-job-launch'}
    host = {'ssh_target': 'worker-test', 'remote_state_dir': '/srv/jobs',
            'platform': 'linux', 'execution_mode': 'operator', 'allow_execute': True,
            'allow_write': True, 'allow_job_network': True,
            'allowed_read_path_prefixes': ['/srv/hia', '/srv/artifacts'],
            'allowed_write_path_prefixes': ['/srv/hia/state'],
            'native_jobs': {key: {'executable': '/srv/controller/' + role, 'sha256': 'e' * 64}
                            for key, role in roles.items()}}
    profile = {'host': 'worker', 'python_executable': '/srv/hia/install/hia-subprocess',
               'working_directory': '/srv/hia/install', 'state_root': '/srv/hia/state',
               'worker_sha256': 'a' * 64, 'backend_sha256': 'b' * 64,
               'catalog_sha256': 'c' * 64, 'artifact_roots': ['/srv/artifacts'],
               'native_helpers_manifest': '/srv/hia/install/native.json',
               'native_helpers_sha256': 'd' * 64}
    return {'configuration': {'hosts': {'worker': host}, 'hia_worker': profile},
            'default_state_dir': '/tmp/mcp-private', 'catalog_sha256': 'c' * 64}


def wire(value):
    return json.dumps(value, ensure_ascii=True, separators=(',', ':')).encode()


class Compiled:
    def __init__(self, author):
        self.author = author
        self.assembly = author.render()
        self.program = assemble_program(self.assembly)
        self.entry = self.program.as_dict()['functions'][0]

    def raw(self, raw):
        output = bytearray(self.author.OUTPUT_BYTES)
        workspace = bytearray(self.author.WORKSPACE_BYTES)
        args = [_View(_Owner(-1, bytearray(raw)), False),
                _View(_Owner(-2, output), True), _View(_Owner(-3, workspace), True)]
        machine = _Machine(self.program, 50000000, 128 << 20, None, 128)
        result = machine.invoke(self.entry, args)[0]
        return result, bytes(output[:result]) if result <= len(output) else b''

    def call(self, value):
        return self.raw(wire(value))


class ServiceEnvironmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_author = load_author('original_service_config_author', ROOT / 'tests/fixtures/hia_mcp_environment_c379/tools/generate_hia_mcp_service_config.py')
        cls.author = load_author('explicit_service_config_author', ROOT / 'tools/generate_hia_mcp_service_config.py')
        cls.old = Compiled(cls.old_author)
        cls.current = Compiled(cls.author)

    def test_original_key_ordinals_and_normal_authored_source(self):
        self.assertEqual({key: self.author.FIELD[key] for key in self.old_author.FIELD}, self.old_author.FIELD)
        # The retained fixture keeps its original keys. Current Runtime
        # producer selections have their own executed control family.
        self.assertEqual(set(self.author.FIELD) - set(self.old_author.FIELD),
                         {FIELD, 'selfhost_compiler_manifest', 'selfhost_compiler_sha256',
                          'selfhost_delivery_profile', 'selfhost_execution_profile'})
        self.assertEqual((ROOT / self.author.SOURCE).read_text(), self.current.assembly)

    def test_absence_preserves_complete_original_wire_and_modes(self):
        base = fixture()
        values = [base]
        for mode in ('no-native', 'null-native', 'isolated', 'optional-null'):
            value = copy.deepcopy(base)
            host = value['configuration']['hosts']['worker']
            if mode == 'no-native':
                del host['native_jobs']
            elif mode == 'null-native':
                host['native_jobs'] = None
            elif mode == 'isolated':
                host.update(execution_mode='isolated', allow_job_network=False)
            else:
                value['configuration']['hia_worker'].update(native_helpers_manifest=None, native_helpers_sha256=None)
            values.append(value)
        for value in values:
            with self.subTest(value=value):
                original = self.old.call(value)
                self.assertGreater(original[0], 0)
                self.assertLessEqual(original[0], self.author.OUTPUT_BYTES)
                self.assertEqual(self.current.call(value), original)

    def test_explicit_selection_is_preserved_in_normalized_profile(self):
        value = fixture()
        old_result, original = self.old.call(value)
        self.assertLess(old_result, self.author.OUTPUT_BYTES)
        value['configuration']['hia_worker'][FIELD] = PROFILE
        result, raw = self.current.call(value)
        self.assertGreater(result, 0)
        self.assertLessEqual(result, self.author.OUTPUT_BYTES)
        marker = b'"native_helpers_sha256":"' + b'd' * 64 + b'"}'
        self.assertEqual(original.count(marker), 1)
        expected = original.replace(marker, marker[:-1] + b',"hia_environment_profile":"explicit-request-v1"}')
        self.assertEqual(raw, expected)
        decoded = json.loads(raw)
        self.assertEqual(decoded['profile'].pop(FIELD), PROFILE)
        self.assertEqual(decoded, json.loads(original))

    def test_present_null_unknown_or_wrong_type_is_refused(self):
        for selection in (None, True, False, 0, 1.0, {}, [], '', 'inherit-v1', 'EXPLICIT-REQUEST-V1', PROFILE + ' '):
            with self.subTest(selection=selection):
                value = fixture()
                value['configuration']['hia_worker'][FIELD] = selection
                result, raw = self.current.call(value)
                self.assertGreater(result, self.author.OUTPUT_BYTES)
                self.assertEqual(raw, b'')

    def test_actual_decoder_refuses_duplicate_selection_including_escaped_key(self):
        value = fixture()
        value['configuration']['hia_worker'][FIELD] = PROFILE
        raw = wire(value)
        field = b'"hia_environment_profile":"explicit-request-v1"'
        self.assertEqual(raw.count(field), 1)
        for first, second in ((field, field), (field, b'"hia_environment_profile":null'),
                              (b'"hia_environment_\\u0070rofile":"explicit-request-v1"', field)):
            with self.subTest(first=first, second=second):
                result, result_raw = self.current.raw(raw.replace(field, first + b',' + second))
                self.assertGreater(result, self.author.OUTPUT_BYTES)
                self.assertEqual(result_raw, b'')

    def test_explicit_selection_requires_native_operator(self):
        for mode in ('isolated', 'missing-mode', 'no-native', 'null-native', 'empty-native', 'wrong-platform'):
            with self.subTest(mode=mode):
                value = fixture()
                value['configuration']['hia_worker'][FIELD] = PROFILE
                host = value['configuration']['hosts']['worker']
                if mode == 'isolated':
                    host.update(execution_mode='isolated', allow_job_network=False)
                elif mode == 'missing-mode':
                    del host['execution_mode']
                elif mode == 'no-native':
                    del host['native_jobs']
                elif mode == 'null-native':
                    host['native_jobs'] = None
                elif mode == 'empty-native':
                    host['native_jobs'] = {}
                else:
                    host['platform'] = 'macos'
                result, raw = self.current.call(value)
                self.assertGreater(result, self.author.OUTPUT_BYTES)
                self.assertEqual(raw, b'')


if __name__ == '__main__':
    unittest.main()
