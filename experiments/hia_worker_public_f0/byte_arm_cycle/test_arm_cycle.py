"""Offline regression tests for job provenance, adoption and data-only outputs."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import json
import unittest


HERE = Path(__file__).resolve().parent
spec = spec_from_file_location('arm_cycle_check', HERE/'check.py')
check = module_from_spec(spec)
spec.loader.exec_module(check)


class Handoff(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pins = check.catalog()[1]
        cls.body = (HERE/'jobs.hepta').read_text()
        cls.pack = (HERE/'pack.hepta').read_text()
        cls.jobs = check.plan(cls.body, cls.pins)
        cls.trace = (HERE/'trace.txt').read_text().splitlines()
        cls.audit = (HERE/'audit.json').read_text()
        cls.layouts = json.loads(cls.audit)['layouts']

    def mutate(self, step, column, replacement):
        records = self.trace.copy()
        row = records[step-1].split()
        self.assertNotEqual(row[column], replacement)
        row[column] = replacement
        records[step-1] = ' '.join(row)
        with self.assertRaises(ValueError):
            check.verify_trace(('\n'.join(records)+'\n').encode(), self.pins, self.jobs, self.layouts)

    def test_intact(self):
        status = check.report()
        self.assertEqual(json.loads((HERE/'qualification.json').read_bytes()), json.loads(json.dumps(status)))
        self.assertEqual(status['compiler_steps'], [92, 148, 204, 312])
        self.assertEqual(sum(status['native_refusals'].values()), 288)
        self.assertEqual(sum(status['audit_refusals'].values()), 326)

    def test_planner_names(self):
        with self.assertRaises(ValueError):
            check.plan(self.body.replace('  approver:u8 = const() {"value":254}',
                                         '  approver:u8 = const() {"value":253}'), self.pins)

    def test_drop_planner_step(self):
        with self.assertRaises(ValueError):
            check.plan(self.body.replace('call(dst,row44,', 'call(dst,row43,'), self.pins)

    def test_planner_operands(self):
        with self.assertRaises(ValueError):
            check.plan(self.body.replace(',arm_pack,arm_map,arm_graph,dual_core,',
                                         ',arm_pack,arm_map,arm_lower,dual_core,'), self.pins)

    def test_source_execution(self):
        self.mutate(93, 1, 'jobs_src')

    def test_older_compiler(self):
        self.mutate(135, 1, 'program7')

    def test_external_codegen(self):
        for i in (93, 94, 97, 100, 103, 104, 105, 112, 117, 135, 136, 137, 138):
            with self.subTest(step=i):
                self.mutate(i, 1, 'dual_backend')

    def test_old_archive(self):
        self.mutate(117, 5, self.pins['archive5_direct'][0])

    def test_unmodified_graph_profile(self):
        self.mutate(135, 6, self.pins['graph_src'][0])

    def test_wrong_handoff(self):
        for i in (91, 147, 203, 311):
            with self.subTest(step=i):
                self.mutate(i, 6, check.APPROVAL['packet7'])

    def test_predecessor_packet(self):
        self.mutate(312, 6, self.pins['packet7'][0])

    def test_handoff_bypass(self):
        self.mutate(147, 1, 'archive6')

    def test_layout_crossing(self):
        self.mutate(140, 6, self.layouts['arm_map'][1])

    def test_unactivated_packer(self):
        self.mutate(140, 1, 'pack6_direct')

    def test_opaque_target(self):
        self.mutate(142, 1, 'a64_identity')

    def test_old_graph_output(self):
        self.mutate(144, 5, self.pins['a64_identity'][0])

    def test_nonempty_refusal(self):
        self.mutate(635, 4, '1')

    def test_no_partial_or_repurposed_audit(self):
        for path, value in [
            (('pairs',), 7168), (('hardware',), True), (('emulated_write_sizes',), [256]),
            (('approvals', 'arm_map'), self.pins['arm_map'][0]),
            (('permutations', 'arm_map'), 23), (('generations', 2, 'arm_map'), self.pins['wire_map'][0]),
            (('direct', 'arm_pack'), list(self.pins['arm_pack_raw'][:2])),
            (('target_hashes', 'identity', 1), self.pins['a64_classify'][0]),
            (('refusals', 'arm_pack'), 59),
        ]:
            with self.subTest(path=path):
                audit = json.loads(self.audit)
                obj = audit
                for key in path[:-1]:
                    obj = obj[key]
                obj[path[-1]] = value
                with self.assertRaises(ValueError):
                    check.verify_audit(audit, self.pins, self.pack)

    def test_sparse_reverse_integrity(self):
        raw = (HERE/'trace.txt').read_bytes()
        delta = json.loads((HERE/'reverse.json').read_bytes())
        for change in ('missing', 'extra', 'wrong', 'unchanged'):
            with self.subTest(change=change):
                altered = dict(delta)
                if change == 'missing':
                    del altered['139']
                elif change == 'extra':
                    altered['001'] = altered['139']
                elif change == 'wrong':
                    altered['139'] = altered['140']
                else:
                    altered['139'] = self.trace[138].split()[-1]
                with self.assertRaises(ValueError):
                    check.reverse_trace(raw, altered, self.jobs)

    def test_standalone_components_never_acquire_execute_role(self):
        for name in ('arm_graph', 'arm_lower', 'arm_emit', 'arm_pack_raw'):
            with self.subTest(slot=name):
                bad = dict(self.pins)
                bad[name] = (*bad[name][:2], 'EXE')
                with self.assertRaises(ValueError):
                    check.verify_audit(json.loads(self.audit), bad, self.pack)


if __name__ == '__main__':
    unittest.main()
