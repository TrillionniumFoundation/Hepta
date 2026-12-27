"""In-memory consistency controls. No subprocesses, assemblers or payloads."""
import copy
import json
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
m=runpy.run_path(str(HERE/"matrix.py"))


class MatrixControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records,cls.archives,cls.cases=m["inputs"]()

    def report(self,records):
        return m["summarize"](records,self.archives,self.cases)

    def alter(self,keys,value,why):
        records=copy.deepcopy(self.records)
        node=records
        for k in keys[:-1]:
            node=node[k]
        node[keys[-1]]=value
        with self.assertRaisesRegex(ValueError,why):
            self.report(records)

    def test_counts_and_distinct_images(self):
        current=self.report(self.records)
        self.assertEqual(current,json.loads((HERE/"observed.json").read_bytes()))
        self.assertEqual(current["current_images_run"],0)
        self.assertEqual(current["linked_file_count"],9)
        self.assertEqual(len(current["targets"]),7)
        self.assertEqual(sum(t["older_native_slots"] for t in current["targets"].values()),7)
        self.assertFalse(current["historical_native"]["distinct_physical_hosts_verified"])

    def test_signatures_of_proof_queries(self):
        self.alter((m["WIN"],"linked_proof","obligations","result","z3"),"sat","disagreement")

    def test_apple_platform(self):
        self.alter((m["APPLE"],"targets","ios-simulator","platform"),2,"platform")

    def test_resolver_premises(self):
        self.alter((m["LINUX"],"targets",m["A"],"linked","imports"),[],"Linux wrapper")
        self.alter((m["DROID"],"layouts","plt","dynamic_relocations"),0,"Android binding")
        self.alter((m["WIN"],"pair","client","imports"),[],"PE import")

    def test_different_final_image_is_not_historical(self):
        old=self.report(self.records)["historical_native"]["contents"][0]["historical_image_sha256"]
        self.alter((m["LINUX"],"targets",m["X"],"linked","sha256"),old,"old image")

    def test_historical_subject(self):
        self.alter((m["Q"],"matrix",m["M"],"sha256"),"0"*64,"historical receipt")

    def test_no_artificial_image_duplication(self):
        other=self.records[m["APPLE"]]["targets"]["ios"]["dylib_sha256"]
        self.alter((m["APPLE"],"targets","ios-simulator","dylib_sha256"),other,"complete matrix")

    def test_pinned_receipt(self):
        with self.assertRaisesRegex(ValueError,"digest mismatch"):
            m["fixed"](HERE/"historical"/"linux-1.json","0"*64)


if __name__=="__main__":
    unittest.main()
