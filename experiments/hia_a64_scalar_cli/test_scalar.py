"""Reject substitutions in status, stdout, source identity and comparator data."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import check_scalar as audit


class Typed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=audit.read()
        cls.common=audit.prior.read()["phone/schedule.json"]
        cls.rejected=0

    @classmethod
    def tearDownClass(cls):
        print("rejected mutations",cls.rejected)

    def reject(self,fn,*args):
        with self.assertRaises(ValueError):
            fn(*args)
        type(self).rejected+=1

    def test_original(self):
        self.assertEqual(audit.validate(self.data)["plain_zero_exit_scalars"],22)

    def test_stdout(self):
        plan=self.data["phone/schedule.json"]
        plain=self.data["phone/results.json"]["scalar"]["plain"]
        linux=self.data["linux/linux.json"]["scalar"]["executions"]
        for i in range(len(plain)):
            for column in (0,1,2):
                bad=deepcopy(plain)
                bad[i][column]=17 if column==1 else "changed"
                self.reject(audit.outputs,plan,self.common,bad,linux)
        for i in range(len(linux)):
            for column in range(7):
                bad=deepcopy(linux)
                bad[i][column]=-1 if type(bad[i][column]) is int else "changed"
                self.reject(audit.outputs,plan,self.common,plain,bad)
        for i in range(22):
            forged=deepcopy(plan)
            forged["tests"][i][4]="12345678"
            bad=deepcopy(plain)
            bad[i][2]="12345678"
            forged_host=deepcopy(linux)
            forged_host[i][5]="12345678"
            self.reject(audit.outputs,forged,self.common,bad,forged_host)

    def test_builds(self):
        for i in range(12):
            d=deepcopy(self.data)
            d["linux/linux.json"]["scalar"]["builds"][i][5]="0"*64
            self.reject(audit.validate,d)

    def test_clocks(self):
        for i in range(38):
            d=deepcopy(self.data)
            record=d["phone/results.json"]
            record["scalar"]["samples"][i][1]=0
            digest=audit.pin(record)
            d["linux/linux.json"]["android"]=digest
            d["phone/trace.json"]["results_sha256"]=digest
            self.reject(audit.validate,d)


if __name__=="__main__":
    unittest.main()
