"""Mutate slot members, decisions, execution records and recovery transitions after loading."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import check_install as audit


class Execution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data=audit.read()
        cls.plan=data["phone/schedule.json"]
        cls.phone=data["phone/results.json"]
        cls.linux=data["linux/linux.json"]
        cls.rejected=0

    @classmethod
    def tearDownClass(cls):
        print("rejected mutations",cls.rejected)

    def reject(self,plan=None,phone=None,linux=None):
        with self.assertRaises(ValueError):
            audit.observe(plan or self.plan,phone or self.phone,linux or self.linux)
        type(self).rejected+=1

    def test_original(self):
        self.assertEqual(audit.validate(audit.read())["commands"],45)

    def test_slots(self):
        for v in ("A","B"):
            for i in range(18):
                for j in (0,1,2,3,4,5):
                    plan=deepcopy(self.plan)
                    plan["slots"][v][i][j]=None
                    self.reject(plan=plan)
        for k,rows in self.plan["probes"].items():
            for i in range(len(rows)):
                for j in (3,5):
                    plan=deepcopy(self.plan)
                    plan["probes"][k][i][j]="0"*64
                    self.reject(plan=plan)

    def test_transitions(self):
        for i in range(len(self.plan["actions"])):
            for j in (2,3,4,5,7,8):
                plan=deepcopy(self.plan)
                plan["actions"][i][j]=None
                self.reject(plan=plan)
        for i in range(len(self.plan["writes"])):
            plan=deepcopy(self.plan)
            plan["writes"][i][3]=None
            self.reject(plan=plan)

    def test_execution(self):
        for name in self.phone["exports"]:
            if name.startswith("slot-"):
                p=deepcopy(self.phone)
                p["exports"][name][1]="0"*64
                self.reject(phone=p)
        for i in range(36):
            linux=deepcopy(self.linux)
            linux["installation"]["probes"][i][2]="0"*64
            self.reject(linux=linux)
        for key in ("observed","matrix","challenge"):
            linux=deepcopy(self.linux)
            linux["installation"][key]=None
            self.reject(linux=linux)


if __name__=="__main__":
    unittest.main()
