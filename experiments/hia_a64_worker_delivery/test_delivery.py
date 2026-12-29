"""Refuse altered tool choices, releases, readbacks and native observations."""
from pathlib import Path
from copy import deepcopy
import sys
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import check_delivery as audit


class Delivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records=audit.read()
        cls.changes=0

    @classmethod
    def tearDownClass(cls):
        print("rejected changes",cls.changes)

    def reject(self,fn,*args):
        with self.assertRaises(ValueError):
            fn(*args)
        type(self).changes+=1

    def test_original(self):
        self.assertEqual(audit.validate(self.records)["delivered_bytes"],196608)

    def test_decisions(self):
        plan=self.records["phone/schedule.json"]
        phone=self.records["phone/results.json"]
        linux=self.records["linux/linux.json"]
        for record,rows,journal,rc in ((phone,plan["tasks"][4:],plan["journal"],75),
                                       (linux,linux["tasks"],linux["journal"],2)):
            actual=record["control"]["events"]
            for i in range(101):
                for j in (0,3,4,5):
                    events=list(actual)
                    events[i]=list(events[i])
                    events[i][j]=events[i][j]+1 if j==4 else "changed"
                    self.reject(audit.timeline,plan,rows,events,journal,rc)
            for i in range(48):
                altered=list(journal)
                altered[i]+=" "
                self.reject(audit.timeline,plan,rows,actual,altered,rc)

    def test_builds_and_products(self):
        for i in range(2,18):
            data=deepcopy(self.records)
            data["linux/linux.json"]["builds"][i][5]="0"*64
            self.reject(audit.validate,data)
        for name in ("partition-arm64","bytesum-arm64"):
            for field in (0,1):
                data=deepcopy(self.records)
                data["linux/linux.json"]["delivered"][name][field]=0
                self.reject(audit.validate,data)

    def test_timing(self):
        for key,n in (("main",92),("controller",101)):
            for i in range(n):
                data=deepcopy(self.records)
                doc=data["phone/results.json"]
                sample=doc if key=="main" else doc["control"]
                sample["samples"][i][0]=0
                digest=audit.pin(doc)
                data["linux/linux.json"]["android"]=digest
                data["phone/trace.json"]["results_sha256"]=digest
                self.reject(audit.validate,data)


if __name__=="__main__":
    unittest.main()
