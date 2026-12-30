"""Data-only checks; these tests never assemble or invoke machine code."""
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest

HERE=Path(__file__).resolve().parent
CHECK=runpy.run_path(str(HERE/'report.py'))


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.shards=[CHECK['read'](HERE/f'controls-{j}.jsonl',h) for j,h in enumerate(CHECK['SHARDS'])]
        cls.work=CHECK['read'](HERE/'semantic.jsonl',CHECK['SEM'])
        cls.fp,=CHECK['read'](HERE/'research.jsonl',CHECK['FP64'])
        cls.summary=json.loads((HERE/'summary.json').read_bytes())

    def test_control_counts(self):
        rows=[r for part in self.shards for r in part]
        self.assertEqual(len(rows),len({r['index'] for r in rows}))
        self.assertEqual(CHECK['tally'](rows),self.summary['controls_with_state'])
        self.assertEqual({r['index'] for r in rows if 'linked' in r},{238,242,247,564})
        self.assertEqual(sum(r['header']=='48425231' for r in rows),7)

    def test_controls_are_not_successes(self):
        missing=[json.loads(x) for x in (HERE/'remaining.jsonl').read_bytes().splitlines()]
        self.assertEqual(len(missing),667)
        self.assertEqual(len(missing),self.summary['nonempty_unknown_ordinary'])
        self.assertEqual([x['index'] for x in missing if x['group']=='structured-refusal'],[238,242,247])
        self.assertEqual(sum(x['group']=='control-only' for x in missing),575)
        self.assertEqual(len({r['index'] for r in self.work}-set(x['index'] for x in missing)),46)
        self.assertEqual(CHECK['tally'](self.work),self.summary['semantic'])

    def test_state_and_aliases(self):
        by_id={r['index']:r for p in self.shards for r in p}
        for i in (111,435):
            rows=by_id[i]['checks']
            self.assertEqual([r['phase'] for r in rows],[13,14,13,14])
            for k in (0,2):
                self.assertEqual(rows[k]['state'],rows[k+1]['prior_state'])
                self.assertEqual(rows[k]['output'],rows[k+1]['prior_output'])
            self.assertNotEqual(rows[0]['selection'],rows[2]['selection'])
        for i,j in [(111,435),(145,438),(150,442)]:
            self.assertNotEqual(by_id[i]['source'],by_id[j]['source'])

    def test_allocated(self):
        active={r['index']:r for r in self.work}
        for index in (238,242):
            stop=active[index]['blocked']
            self.assertEqual(stop['vm'],'E_HIA_BUDGET_HEAP')
            self.assertIs(stop['native'],False)
        for row in active[564]['checks']:
            facts=row['vm_resources']
            self.assertGreater(facts['allocations'],0)
            self.assertEqual(facts['allocations'],facts['frees'])
            self.assertEqual(facts['owners_created'],facts['owners_dropped'])
            self.assertFalse(any(v for k,v in facts.items() if k.startswith('live_')))

    def test_experimental_scope(self):
        self.assertIsNone(self.fp['core'])
        self.assertEqual(self.fp['category'],'experimental-fp64')
        self.assertEqual(sum(x['status']==0 for x in self.fp['checks']),7)
        self.assertEqual(sum(x['status']>0 for x in self.fp['checks']),13)
        self.assertEqual([x['case'] for x in self.fp['checks'] if x['steps']>3_000_000],['full_512'])

    def test_archive_must_not_drift(self):
        raw=(HERE/'research.jsonl').read_bytes()
        with TemporaryDirectory() as td:
            p=Path(td)/'changed.jsonl'
            for altered in (raw+b'\n',raw[:-1],raw.replace(b'"index":13',b'"index":14')):
                p.write_bytes(altered)
                with self.assertRaises(ValueError):
                    CHECK['read'](p,CHECK['FP64'])


if __name__=='__main__':
    unittest.main()
