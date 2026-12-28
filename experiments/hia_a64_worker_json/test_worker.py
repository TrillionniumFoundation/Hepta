"""Mutations of the physical observations and native Linux outputs."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_worker import read,validate


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=read()

    def fail_at(self,name,path,value):
        data=dict(self.data)
        item=data[name]=deepcopy(data[name])
        for key in path[:-1]:
            item=item[key]
        self.assertNotEqual(item[path[-1]],value)
        item[path[-1]]=value
        with self.assertRaises((ValueError,KeyError,IndexError)):
            validate(data)

    def test_read(self):
        self.assertEqual(validate(self.data)["local_handoffs"],60)

    def test_each_call(self):
        name="linux/linux.json"
        for i,row in enumerate(self.data[name]["calls"]):
            self.fail_at(name,["calls",i,6],"0"*64)
            self.fail_at(name,["calls",i,7],0)
            self.fail_at(name,["calls",i,4],74)

    def test_each_command(self):
        for i in range(120):
            self.fail_at("phone/schedule.json",["tasks",i,3],"0"*64)
            self.fail_at("phone/results.json",["samples",i,0],0)

    def test_control_flow(self):
        for k,v in self.data["phone/schedule.json"]["invocations"].items():
            if v[1]:
                self.fail_at("phone/schedule.json",["invocations",k,1],None)

    def test_receipts(self):
        for file,path,value in (
            ("phone/trace.json",["counts","adb"],0),
            ("phone/trace.json",["manifest_keys"],["adb"]),
            ("phone/trace.json",["transfer_order"],["push","full"]),
            ("phone/trace.json",["results_sha256"],"0"*64),
            ("phone/results.json",["device","pin_rechecked"],False),
            ("phone/results.json",["device","cleanup_confirmed"],False),
            ("phone/results.json",["suite","controls","badchild"],91),
            ("linux/linux.json",["trial"],"0"*64),
            ("linux/linux.json",["clean"],False),
            ("linux/linux.json",["images","x86-cross"],"0"*64),
            ("linux/linux.json",["streams",1],0),
            ("linux/linux.json",["driver"],"0"*64),
        ):
            self.fail_at(file,path,value)


if __name__=="__main__":
    unittest.main()
