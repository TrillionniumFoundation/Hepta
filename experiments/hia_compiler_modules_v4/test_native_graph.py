"""Whole-Core and result-boundary controls for native graph materialization."""
from copy import deepcopy
import struct
import unittest

from closure_fixture import closure, reference_run
from native_graph import admit_graph_result
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_module_graph_native import encode_workspace
from hepta.hia_core_module_graph_image import SOURCE
from hepta.hia_program import HIAProgramRejected


class CompilerNativeGraphControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checked, cls.workspace, _provenance = closure()
        cls.normalized = encode_workspace(cls.workspace)
        wire = cls.normalized[0]
        _magic, nm, _nf, ni, nc, nx, *_ = struct.unpack_from('<10Q', wire)
        size = 64 + 8 * (nm + ni + nc + nx)
        status, roots = reference_run(assemble_program(SOURCE.read_bytes()),
                                      [wire, bytes(size), bytes(8192)])
        if status['status'] != 'returned' or status['values'] != [size]:
            raise AssertionError('independent original HIA graph reference failed')
        cls.result = roots[1]

    def test_resolved_admission_retains_every_original_function_body(self):
        checked, record = admit_graph_result(self.normalized, self.result)
        self.assertEqual(checked.as_dict()['functions'], self.checked.as_dict()['functions'])
        self.assertTrue(record['whole_Core_admitted_before_module_framing'])
        self.assertFalse(record['reference_graph_fallback'])

    def test_malformed_result_rejected_before_indexing_or_Core_publication(self):
        changes = {0: 0, 8: 5, 48: 2, 56: 1,
                   64: struct.unpack_from('<Q', self.result, 72)[0],
                   96: 10, 144: 10, 400: 10}
        for offset, value in changes.items():
            changed = bytearray(self.result)
            struct.pack_into('<Q', changed, offset, value)
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                admit_graph_result(self.normalized, bytes(changed))
        for value in (self.result[:-1], self.result + b'0', bytearray(self.result)):
            with self.subTest(size=len(value)), self.assertRaises(ValueError):
                admit_graph_result(self.normalized, value)

    def test_in_range_wrong_original_call_target_rejected(self):
        changed = bytearray(self.result)
        original = struct.unpack_from('<Q', changed, 64 + 8 * (4 + 6))[0]
        struct.pack_into('<Q', changed, 64 + 8 * (4 + 6), (original + 1) % 10)
        with self.assertRaisesRegex(ValueError, 'different original body'):
            admit_graph_result(self.normalized, bytes(changed))

    def test_graph_success_cannot_bypass_complete_Core_type_admission(self):
        invalid = deepcopy(self.workspace)
        invalid['modules'][0]['core']['functions'][0]['returns'] = ['bool']
        normalized = encode_workspace(invalid)
        self.assertEqual(normalized[0], self.normalized[0])
        with self.assertRaises(HIAProgramRejected):
            admit_graph_result(normalized, self.result)


if __name__ == '__main__':
    unittest.main()
