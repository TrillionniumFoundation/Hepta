"""Challenge conventions, publications, handoffs and clock positions without an attached device."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import check_tools as audit


class Delivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data=audit.read()
        cls.phone=data["phone/results.json"]
        cls.plan=data["phone/schedule.json"]
        cls.linux=data["linux/linux.json"]
        cls.seed=json.loads((audit.JOB/"result/seed/results.json").read_bytes())
        cls.rejected=0

    @classmethod
    def tearDownClass(cls):
        print("rejected mutations",cls.rejected)

    def reject(self,plan=None,phone=None,linux=None,jobs=False):
        with self.assertRaises(ValueError):
            if jobs:
                audit.jobs(plan or self.plan,linux or self.linux,self.seed)
            else:
                audit.outputs(plan or self.plan,phone or self.phone,linux or self.linux,self.seed)
        type(self).rejected+=1

    def test_original(self):
        self.assertEqual(audit.validate(audit.read())["matched_pairs"],72)

    def test_identity(self):
        for label,row in self.plan["physical"].items():
            for i in range(len(row)):
                p=deepcopy(self.plan)
                p["physical"][label][i]="changed"
                self.reject(plan=p,jobs=True)
        for i,(name,op,label,code) in enumerate(self.plan["operations"]):
            if code:
                p=deepcopy(self.plan)
                l=deepcopy(self.linux)
                p["operations"][i][-1]=l["operations"][i][-1]=0
                self.reject(plan=p,linux=l,jobs=True)

    def test_outputs(self):
        for key in self.linux["exports"]:
            p=deepcopy(self.phone)
            l=deepcopy(self.linux)
            p["exports"][key][1]=l["exports"][key][1]="0"*64
            self.reject(phone=p,linux=l,jobs=key.startswith("tool-"))
        for i in range(len(self.plan["requests"])):
            for j in (4,5,6,7):
                p=deepcopy(self.plan)
                p["requests"][i][j]=-1
                self.reject(plan=p)
            for target in ("phone","linux"):
                record=deepcopy(getattr(self,target))
                record["pairs"]["samples"][i][1]=0
                self.reject(**{target:record})

    def test_handoffs(self):
        for i in range(len(self.plan["links"])):
            for j in (2,3):
                p=deepcopy(self.plan)
                l=deepcopy(self.linux)
                p["links"][i][j]=l["links"][i][j]=-1
                self.reject(plan=p,linux=l)


if __name__=="__main__":
    unittest.main()
