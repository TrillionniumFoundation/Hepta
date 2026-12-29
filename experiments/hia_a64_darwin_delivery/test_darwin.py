"""Reject handoff, link-reference, integer vector and native runtime mismatches."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import check_darwin as audit


class CrossDevice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data=audit.read()
        cls.plan=data["phone/schedule.json"]
        cls.phone=data["phone/results.json"]
        cls.linux=data["linux/linux.json"]
        cls.mac=data["mac/mac.json"]
        cls.base=audit.prior.read()["phone/schedule.json"]
        cls.rejected=0

    @classmethod
    def tearDownClass(cls):
        print("rejected mutations",cls.rejected)

    def reject(self,plan=None,mac=None,linux=None):
        with self.assertRaises(ValueError):
            audit.targets(plan or self.plan,self.phone,linux or self.linux,mac or self.mac,self.base)
        type(self).rejected+=1

    def test_original(self):
        self.assertEqual(audit.validate(audit.read())["mac_cases"],1736)

    def test_publications(self):
        for i,row in enumerate(self.plan["entries"]):
            for j in range(7):
                p=deepcopy(self.plan)
                p["entries"][i][j]=0 if type(row[j]) is int else "changed"
                self.reject(plan=p)
            linux=deepcopy(self.linux)
            linux["machos"]["macho-"+row[0]][1]="0"*64
            self.reject(linux=linux)

    def test_observer(self):
        for name in self.mac["observer"]["c"]["relocations"]["references"]:
            m=deepcopy(self.mac)
            m["observer"]["c"]["relocations"]["references"][name]=0
            self.reject(mac=m)
        for key in ("c","S"):
            m=deepcopy(self.mac)
            m["observer"][key]["relocations"]["total"]+=1
            self.reject(mac=m)
        for i,row in enumerate(self.mac["trials"]):
            for key in ("cases","exit","programs","rx","mapping_phases","checked","stable"):
                m=deepcopy(self.mac)
                m["trials"][i][key]=None
                self.reject(mac=m)
            for name in row["results"]:
                for j in (0,1):
                    m=deepcopy(self.mac)
                    m["trials"][i]["results"][name][j]=0
                    self.reject(mac=m)


if __name__=="__main__":
    unittest.main()
