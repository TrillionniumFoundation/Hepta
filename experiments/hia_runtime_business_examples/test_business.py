"""Offline checks of the committed data, without starting any HIA program."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
API=runpy.run_path(str(HERE/'review.py'))


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=API['read'](HERE/'events.jsonl',API['OBSERVED'])
        cls.by={r['index']:r for r in cls.rows}
        cls.summary=json.loads((HERE/'summary.json').read_bytes())

    def test_coverage(self):
        pending=[json.loads(s) for s in (HERE/'remaining.jsonl').read_bytes().splitlines()]
        left={r['index'] for r in pending}
        self.assertEqual(len(pending),len(left))
        self.assertEqual(len(self.rows),len(self.by))
        self.assertFalse(left & self.by.keys())
        self.assertEqual(len(left)+len(self.by),667)
        self.assertEqual(self.summary['remaining'],len(left))
        self.assertEqual(self.summary['paths'],len(self.rows))

    def test_budget_reproduction(self):
        for i,cap in [(238,3),(242,2)]:
            r=self.by[i]
            stop=r['baseline']
            self.assertEqual(stop['vm'],'E_HIA_BUDGET_HEAP')
            self.assertFalse(stop['native'])
            ok=r['checks'][0]
            self.assertEqual(stop['request'],ok['initial'])
            self.assertEqual(ok['result'],0)
            self.assertGreater(ok['vm_resources']['peak_bytes'],1<<20)
            self.assertEqual(ok['heap_limit'],cap<<20)
            self.assertTrue(r['checks'][-1]['denied'])
        self.assertNotIn('baseline',self.by[247])
        self.assertEqual(self.by[247]['checks'][0]['heap_limit'],1<<20)

    def test_source_positions(self):
        expected=None
        for i in (229,230,245,247):
            output=self.by[i]['checks'][0]
            self.assertEqual((output['source'],output['line'],output['column']),('in.ts',1,0))
            self.assertEqual(output['indexed'],i!=229)
            if i!=229:
                if expected is None:
                    expected=output['report']
                self.assertEqual(output['report'],expected)
        self.assertEqual(self.by[242]['checks'][1]['frame'],self.by[247]['checks'][0]['initial'])

    def test_configuration_request(self):
        requests={self.by[i]['checks'][0]['next_packet'] for i in (27,220,286,288,292,305,316,632)}
        replies={self.by[i]['checks'][0]['packet'] for i in (289,291)}
        self.assertEqual(len(requests),1)
        self.assertEqual(requests,replies)

    def test_status_and_observation(self):
        for i in (278,423,629,634,639,645,721,728,747,759):
            a,b,c=self.by[i]['checks']
            self.assertEqual(a['output'],b['prior_output'])
            self.assertEqual(a['state'],b['prior_state'])
            self.assertNotEqual(a['state'],b['state'])
            self.assertTrue(c['denied'])

    def test_tampered_archive(self):
        original=(HERE/'events.jsonl').read_bytes()
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'modified.jsonl'
            for raw in (original[1:],original+b'\n',original.replace(b'"denied":true',b'"denied":false')):
                path.write_bytes(raw)
                with self.assertRaises(ValueError):
                    API['read'](path,API['OBSERVED'])


if __name__=='__main__':
    unittest.main()
