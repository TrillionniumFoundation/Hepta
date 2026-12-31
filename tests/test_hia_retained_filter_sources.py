"""Complete retained Service wrapper bytes against the original emitter."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import struct
import unittest

from tools import generate_hia_native_filter as current

BASELINE_ROOT = None
FIXTURE = Path(__file__).resolve().parent / 'fixtures/hia_retained_filter_original_templates.json'


def original(wire, output, workspace):
    raw_fixture = FIXTURE.read_bytes()
    if sha256(raw_fixture).hexdigest() != '7e03ca507c25398276c3b5787b72aca76676a7ec0bb7c69d64d9253e4622281c':
        raise ValueError('complete original template fixture differs')
    fixture = json.loads(raw_fixture)
    matches = [row for row in fixture['templates'].values()
               if (row['wire_bytes'], row['output_bytes'], row['workspace_bytes']) == (wire, output, workspace)]
    if len(matches) != 1:
        raise ValueError('one explicit original resource profile required')
    row = matches[0]; expected = bytes.fromhex(row['prefix_hex']), row['call_hole']
    if sha256(expected[0]).hexdigest() != row['prefix_sha256']:
        raise ValueError('complete original template digest differs')
    if BASELINE_ROOT is None:
        return expected
    if not isinstance(BASELINE_ROOT, Path):
        raise ValueError('explicit admitted baseline root required')
    raw = (BASELINE_ROOT / 'tools/generate_hia_native_filter.py').read_bytes()
    if sha256(raw).hexdigest() != fixture['source_sha256']:
        raise ValueError('complete original emitter source differs')
    nodes = [node for node in ast.parse(raw).body if isinstance(node, ast.FunctionDef) and node.name == 'template']
    if len(nodes) != 1:
        raise ValueError('one complete original mechanical emitter required')
    namespace = {'struct': struct, 'WIRE_BYTES': wire, 'OUTPUT_OFFSET': wire + 4096,
                 'OUTPUT_BYTES': 8 << 20, 'WORKSPACE_BYTES': 16 << 20}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), '<original-native-filter-template>', 'exec'), namespace)
    actual = namespace['template'](output_bytes=output, workspace_bytes=workspace)
    if actual != expected:
        raise ValueError('original emitter and complete fixed fixture differ')
    return actual


class RetainedFilterControls(unittest.TestCase):
    def compare(self, profile, bounds):
        self.assertEqual(current.RETAINED_FILTER_BOUNDS[profile], bounds)
        self.assertEqual(current.retained_template(profile), original(*bounds))

    def test_original_default_complete_bytes(self):
        self.assertEqual(current.template(), original(8 << 20, 8 << 20, 16 << 20))

    def test_exact_buffer_wrapper(self):
        self.compare('service-buffer-v1', (8192, 8192, 0))

    def test_exact_invoke_wrapper(self):
        self.compare('service-invoke-v1', (16781312, 8192, 67108864))

    def test_exact_install_bind_wrapper(self):
        self.compare('service-install-bind-v1', (67108864, 33554432, 2097152))

    def test_exact_capsule_check_wrapper(self):
        self.compare('service-capsule-check-v1', (8388672, 128, 2097152))

    def test_unknown_retained_profile_rejected(self):
        for value in (None, True, 8192, {}, 'buffer', 'service-buffer-v2'):
            with self.subTest(value=value), self.assertRaises(ValueError): current.retained_template(value)

    def test_ordinary_wire_contract_and_wide_profile_retained(self):
        for value in (True, 8192, (8 << 20) - 1, (64 << 20) + 1):
            with self.subTest(value=value), self.assertRaises(ValueError): current.template(wire_bytes=value)
        self.assertEqual(current.template(wire_bytes=64 << 20), original(64 << 20, 8 << 20, 16 << 20))


if __name__ == '__main__': unittest.main()
