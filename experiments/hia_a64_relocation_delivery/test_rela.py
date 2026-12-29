"""Reject changed relocation fields, vectors, links, build receipts and negative controls."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import check_rela as audit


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

    def test_caller(self):
        for table in ("symbols","relocations"):
            for i,row in enumerate(self.plan[table]):
                for key in row:
                    p=deepcopy(self.plan)
                    p[table][i][key]=None
                    self.reject(plan=p)

    def test_products(self):
        for name in self.phone["exports"]:
            if name.startswith("rela-"):
                p=deepcopy(self.phone)
                p["exports"][name][1]="0"*64
                self.reject(phone=p)
        for i in range(11):
            for j in (2,3,4,5,6,7):
                p=deepcopy(self.plan)
                p["cases"][i][j]=0 if type(p["cases"][i][j]) is int else "0"*64
                self.reject(plan=p)
            for j in (0,1,2,4,5):
                host=deepcopy(self.linux)
                host["relocation"]["linked"][i][j]=None
                self.reject(linux=host)

    def test_faults(self):
        for name in self.plan["controls"]:
            p=deepcopy(self.plan)
            next(r for r in p["observations"] if r[0]==name)[8]=0
            self.reject(plan=p)
        for i in range(len(self.linux["relocation"]["records"])):
            host=deepcopy(self.linux)
            host["relocation"]["records"][i][6]="0"*64
            self.reject(linux=host)


if __name__=="__main__":
    unittest.main()
