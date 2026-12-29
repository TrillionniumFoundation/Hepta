"""Negative checks across every observed HIA command on both targets."""
import copy
from pathlib import Path
import sys
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import check_control as trial


class TestCommands(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=trial.read()
        cls.queue=trial.frozen.read()["phone/schedule.json"]
        cls.count=0

    @classmethod
    def tearDownClass(cls):
        print("rejected changes",cls.count)

    def reject(self,fn,*args):
        with self.assertRaises(ValueError):
            fn(*args)
        type(self).count+=1

    def test_original(self):
        self.assertEqual(trial.validate(self.data)["controller_calls_per_target"],68)

    def test_every_command(self):
        pair=[self.data[key]["control"]["events"] for key in ("phone/results.json","linux/linux.json")]
        for side in (0,1):
            for i in range(68):
                for field in (0,3):
                    bad=copy.deepcopy(pair)
                    bad[side][i][field]="invalid"
                    self.reject(trial.check_events,self.queue,*bad)
                if pair[side][i][0] in trial.DIFFER:
                    continue
                for field in (1,2,4,5):
                    bad=copy.deepcopy(pair)
                    v=bad[side][i][field]
                    bad[side][i][field]=v+1 if type(v) is int else "0"*64
                    self.reject(trial.check_events,self.queue,*bad)

    def test_cross_builds(self):
        for i in range(2,17):
            bad=copy.deepcopy(self.data)
            bad["linux/linux.json"]["builds"][i][5]="0"*64
            self.reject(trial.validate,bad)

    def test_audit(self):
        for i in range(69):
            bad=copy.deepcopy(self.data)
            bad["phone/results.json"]["control"]["samples"][i][0]=0
            digest=trial.pin(bad["phone/results.json"])
            bad["phone/trace.json"]["results_sha256"]=digest
            bad["linux/linux.json"]["android"]=digest
            self.reject(trial.validate,bad)


if __name__=="__main__":
    unittest.main()
