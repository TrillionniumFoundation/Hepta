"""Independent checks on each profile binding, refusal, convention pair and timing record."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import check_profile as audit


class Delivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=audit.read()
        cls.old=audit.prior.read()["phone/schedule.json"]
        cls.legacy=audit.prior.prior.read()["phone/schedule.json"]
        cls.plan=cls.data["phone/schedule.json"]
        cls.native=cls.data["linux/linux.json"]["profile"]
        cls.phone=cls.data["phone/results.json"]["published"]
        cls.rejected=0

    @classmethod
    def tearDownClass(cls):
        print("rejected mutations",cls.rejected)

    def reject(self,plan=None,phone=None,native=None):
        with self.assertRaises(ValueError):
            audit.matrix(plan or self.plan,phone or self.phone,native or self.native,self.old,self.legacy)
        type(self).rejected+=1

    def test_clean(self):
        self.assertEqual(audit.validate(self.data)["products"],4)

    def test_profiles(self):
        for key in "abcd":
            for i in range(7):
                plan=deepcopy(self.plan)
                plan["deliveries"][key][i]="invalid"
                self.reject(plan)
            for other in "abcd":
                if other==key:
                    continue
                phone=deepcopy(self.phone)
                native=deepcopy(self.native)
                phone[key]=native["delivered"][key]=self.phone[other]
                self.reject(phone=phone,native=native)

    def test_refusals(self):
        for i,(name,command,status) in enumerate(self.plan["operations"]):
            if not status:
                continue
            plan=deepcopy(self.plan)
            linux=deepcopy(self.native)
            plan["operations"][i][2]=linux["operations"][i][2]=0
            self.reject(plan,native=linux)

    def test_routing(self):
        for i,row in enumerate(self.plan["events"]):
            name=row[0]
            if name.startswith("pair-") or (name.startswith(("submit-","deliver-")) and
               name.endswith(("-build","-admit","-D","-R","-terminal"))) or row[5] in {
                 audit.sha(f"!{code}".encode()) for code in (46,47,50,52,57,58)}:
                plan=deepcopy(self.plan)
                linux=deepcopy(self.native)
                plan["events"][i][5]=linux["events"][i-2][5]="0"*64
                self.reject(plan,native=linux)

    def test_times(self):
        for i in range(178):
            data=deepcopy(self.data)
            record=data["phone/results.json"]
            record["profile"]["samples"][i][1]=0
            digest=audit.pin(record)
            data["linux/linux.json"]["android"]=digest
            data["phone/trace.json"]["results_sha256"]=digest
            with self.assertRaises(ValueError):
                audit.validate(data)
            type(self).rejected+=1


if __name__=="__main__":
    unittest.main()
