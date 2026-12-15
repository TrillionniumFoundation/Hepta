"""Negative controls for the complete native sidecar successor relation."""
from copy import deepcopy
import json
import unittest
from tools import hia_current_generation_sidecar_binding as binding


class CurrentGenerationSidecarBinding(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = binding.load_profile()
        cls.physical = binding.previous.before_inventory(
            binding.read(binding.GRAPH), binding.STAGE, profile=binding.previous.load_profile())
        cls.current = binding.selected_graph(cls.physical, profile=cls.profile)
        cls.previous = binding.predecessor(cls.current, profile=cls.profile)
        cls.observed = json.loads(binding.read(binding.OBSERVATION))

    def reject_observation(self, mutate):
        observed = deepcopy(self.observed)
        mutate(observed)
        raw = binding.canonical(observed)
        profile = deepcopy(self.profile)
        profile['observation'] = binding.pin(raw)
        def read(name):
            return raw if name == binding.OBSERVATION else binding.read(name)
        with self.assertRaises(ValueError):
            binding.checked_observation(read, profile)

    def test_complete_git_inverse_and_idempotent_selection(self):
        retained = binding.git_predecessor(self.current, profile=self.profile)
        self.assertEqual(retained, binding.original.git('show', binding.BASE + ':' + binding.GRAPH))
        for source in (retained, self.previous, self.current):
            self.assertEqual(binding.selected_graph(source, profile=self.profile), self.current)
        self.assertEqual(binding.forward(self.previous, profile=self.profile), self.current)
        count, before = binding.original.parse_graph(self.previous)
        _, after = binding.original.parse_graph(self.current)
        changed = [index for index, (a, b) in enumerate(zip(before, after, strict=True)) if a != b]
        self.assertEqual(changed, [1022, 1029, 1218, 1225, 1234])
        self.assertEqual(sum(row[0] == 8 for row in before), 392)
        self.assertEqual(count, 1)

    def test_unrelated_graph_byte_rejected(self):
        raw = bytearray(self.previous)
        raw[-1] ^= 1
        with self.assertRaises(ValueError):
            binding.selected_graph(bytes(raw), profile=self.profile)

    def test_missing_original_comparison_rejected(self):
        self.reject_observation(lambda report: report['strict_replays'][1]['comparisons'].pop())

    def test_changed_actual_native_packet_rejected(self):
        def mutate(report):
            row = next(row for row in report['native_calls']
                       if row['label'] == 'sidecar:strict-2:node-1223:run')
            row['stdin'] = binding.pin(b'changed sidecar packet')
        self.reject_observation(mutate)

    def test_wrong_compiler_shared_comparison_rejected(self):
        self.reject_observation(lambda report: report['compiler_equality']['unchanged_comparison_nodes'].pop())

    def test_missing_actual_execution_identity_rejected(self):
        self.reject_observation(lambda report: report['executed_sources'].pop(binding.OBSERVER))

    def test_whole_delivery_qualification_not_transferred(self):
        self.reject_observation(lambda report: report.update(whole_cold_qualified=True))


if __name__ == '__main__':
    unittest.main()
