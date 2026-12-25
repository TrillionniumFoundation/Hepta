import copy
import pathlib
import tempfile
import unittest

import audit_perf_stability as audit

ROOT=pathlib.Path(__file__).parent/"compact"

class ReadbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report=audit.read(ROOT,"output-report.json.gz")
        cls.samples=audit.read(ROOT,"output-samples.json.gz")

    def test_integrity(self):
        with tempfile.TemporaryDirectory() as directory:
            path=pathlib.Path(directory)/"output-report.json.gz"
            data=(ROOT/path.name).read_bytes()
            path.write_bytes(data+b"\x00")
            with self.assertRaisesRegex(ValueError,"identity mismatch"):
                audit.read(path.parent,path.name)

    def test_count(self):
        with self.assertRaisesRegex(ValueError,"sample count"):
            audit.campaign(self.report,self.samples[:-1])

    def test_duplicate(self):
        changed=list(self.samples)
        changed[1]=changed[0]
        with self.assertRaisesRegex(ValueError,"order"):
            audit.campaign(self.report,changed)

    def test_timing_mismatch(self):
        changed=copy.deepcopy(self.samples)
        changed[0]["cpu_ns"]+=1
        with self.assertRaisesRegex(ValueError,"original ratio mismatch"):
            audit.campaign(self.report,changed)

    def test_unchecked(self):
        changed=copy.deepcopy(self.samples)
        changed[0]["every_return_checked"]=False
        with self.assertRaisesRegex(ValueError,"arm or return flag"):
            audit.campaign(self.report,changed)

    def test_complete(self):
        result=audit.main(ROOT)
        self.assertEqual(result["n_samples"],4104)
        self.assertEqual(result["n_timed_calls_original"],537919488)
        self.assertEqual(len(result["graph_rows"]),57)
        for metric in audit.METRICS:
            groups=result[metric]["both_references_both_runs"]
            self.assertEqual({key:len(value) for key,value in groups.items()},
                             {"wins":2,"losses":29,"mixed_or_tied":26})
            self.assertEqual(sum(item["count"] for item in result[metric]["families"].values()),57)

if __name__=="__main__":
    unittest.main()
