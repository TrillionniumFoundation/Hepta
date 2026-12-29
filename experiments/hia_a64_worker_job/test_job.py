"""Tamper with runtime data, command responses and journal entries after loading the bundle."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import check_job as job


class Trial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=job.read()
        cls.count=0

    @classmethod
    def tearDownClass(cls):
        print("rejected mutations",cls.count)

    def reject(self,fn,*args):
        with self.assertRaises(ValueError):
            fn(*args)
        type(self).count+=1

    def test_baseline(self):
        self.assertEqual(job.validate(self.data)["calls_per_target"],60)

    def test_files(self):
        for name in job.PINS:
            with tempfile.TemporaryDirectory() as d:
                for key in job.PINS:
                    path=Path(d)/key
                    path.parent.mkdir(exist_ok=True)
                    with path.open("xb") as f:
                        f.write((HERE/"result"/key).read_bytes()+(b" " if name==key else b""))
                self.reject(job.read,Path(d))

    def test_journal(self):
        schedule=self.data["phone/schedule.json"]
        host=self.data["linux/linux.json"]
        for queue,skip,code in ((schedule,4,75),(host,0,2)):
            lines=queue["journal"]
            rows=queue["tasks"][skip:]
            for i,line in enumerate(lines):
                forged=lines.copy()
                forged[i]=line+" "
                self.reject(job.timeline,schedule,rows,forged,code)
            for i,op in enumerate(schedule["operations"]):
                altered=deepcopy(schedule)
                altered["operations"][i][3]+=1
                self.reject(job.timeline,altered,rows,lines,code)

    def test_linux_calls(self):
        for i in range(60):
            for column in (1,5,6,7,8):
                d=deepcopy(self.data)
                row=d["linux/linux.json"]["tasks"][i]
                row[column]=row[column]+1 if type(row[column]) is int else "other"
                self.reject(job.validate,d)

    def test_handovers(self):
        for group,key in (("phone/trace.json","results_sha256"),("seed/trace.json","results_sha256"),
                          ("linux/linux.json","prior"),("linux/linux.json","android"),
                          ("seed/cross.json","trial"),("linux/linux.json","schedule")):
            d=deepcopy(self.data)
            d[group][key]="0"*64
            self.reject(job.validate,d)
        for key in ("cleanup_confirmed","pin_rechecked"):
            for artifact,linked in (("phone/results.json","linux/linux.json"),("seed/results.json","seed/cross.json")):
                d=deepcopy(self.data)
                d[artifact]["device"][key]=False
                digest=job.pin(d[artifact])
                d[artifact.replace("results","trace")]["results_sha256"]=digest
                if artifact.startswith("phone"):
                    d[linked]["android"]=digest
                else:
                    d[linked]["trial"]=d["linux/linux.json"]["prior"]=digest
                self.reject(job.validate,d)


if __name__=="__main__":
    unittest.main()
