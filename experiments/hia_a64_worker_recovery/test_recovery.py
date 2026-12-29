"""Reject altered state, marker ordering, image identities, scalar returns and measured clocks."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import check_recovery as audit


class TestRollback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=audit.read()
        cls.plan=cls.data["phone/schedule.json"]
        cls.count=0

    @classmethod
    def tearDownClass(cls):
        print("rejected mutations",cls.count)

    def reject(self,fn,*args):
        with self.assertRaises(ValueError):
            fn(*args)
        type(self).count+=1

    def test_original(self):
        self.assertEqual(audit.validate(self.data)["final"],"A")

    def test_state(self):
        for index in range(46):
            for offset in (1,2,3,67,130):
                rows=deepcopy(self.plan["rows"])
                wire=rows[index][1]
                rows[index][1]=wire[:offset]+"?"+wire[offset+1:]
                self.reject(audit.timeline,rows,self.plan["inputs"])
            for field in (2,3,5):
                rows=deepcopy(self.plan["rows"])
                rows[index][field]="wrong" if field==2 else -1
                self.reject(audit.timeline,rows,self.plan["inputs"])

    def test_observations(self):
        for key,expected in (("phone/results.json",70),("linux/linux.json",22)):
            for i in range(expected):
                d=deepcopy(self.data)
                d[key]["recovery"]["samples"][i][1]=0
                digest=audit.pin(d["phone/results.json"])
                d["linux/linux.json"]["android"]=digest
                d["phone/trace.json"]["results_sha256"]=digest
                self.reject(audit.validate,d)

    def test_toolchains(self):
        for i in range(13):
            d=deepcopy(self.data)
            d["linux/linux.json"]["recovery"]["builds"][i][4]="0"*64
            self.reject(audit.validate,d)


if __name__=="__main__":
    unittest.main()
