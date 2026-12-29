"""Exercise the evidence checks against deliberate substitutions and inconsistent observations."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import check_link as audit


class Execution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data=audit.read()
        cls.plan=data["phone/schedule.json"]
        cls.phone=data["phone/results.json"]
        cls.linux=data["linux/linux.json"]
        cls.base=audit.prior.read()["phone/schedule.json"]
        cls.rejected=0

    @classmethod
    def tearDownClass(cls):
        print("rejected mutations",cls.rejected)

    def reject(self,plan=None,phone=None,linux=None):
        with self.assertRaises(ValueError):
            audit.scalar(plan or self.plan,phone or self.phone,linux or self.linux,self.base)
        type(self).rejected+=1

    def test_original(self):
        self.assertEqual(audit.validate(audit.read())["cases"],868)

    def test_products(self):
        for name in self.phone["exports"]:
            p=deepcopy(self.phone)
            p["exports"][name][1]="0"*64
            self.reject(phone=p)

    def test_scalar(self):
        for i in range(11):
            for j in (2,3,4,6,7,8,9,10,11):
                plan=deepcopy(self.plan)
                row=plan["cases"][i]
                row[j]=0 if type(row[j]) is int else "0"*64
                self.reject(plan=plan)
        for i in range(3):
            plan=deepcopy(self.plan)
            plan["slot"][i]+=4
            self.reject(plan=plan)

    def test_controls(self):
        for i,event in enumerate(self.plan["observations"]):
            if event[0].startswith("build-"):
                continue
            for j in (6,7,8):
                plan=deepcopy(self.plan)
                plan["observations"][i][j]=-1
                self.reject(plan=plan)
        for i,row in enumerate(self.linux["link"]["records"]):
            if row[0]=="linux-linker" or row[1].startswith("run-"):
                linux=deepcopy(self.linux)
                linux["link"]["records"][i][6]="0"*64
                self.reject(linux=linux)


if __name__=="__main__":
    unittest.main()
