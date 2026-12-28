"""Mutation tests for the retained mixed-architecture results without needing a phone."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
from verify_payloads import read,verify


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs=read()

    def test_corpus(self):
        self.assertEqual(verify(self.docs)["role_processes"],496)

    def refuse(self,file,path,value):
        doc=dict(self.docs)
        current=doc[file]=deepcopy(doc[file])
        for k in path[:-1]:
            current=current[k]
        self.assertNotEqual(current[path[-1]],value)
        current[path[-1]]=value
        with self.assertRaises((ValueError,KeyError,StopIteration)):
            verify(doc)

    def test_receipts(self):
        for file,path,value in (
            ("binding.json",["changed_fields"],["device.binding_sha256"]),
            ("phone/results.json",["device","pin_rechecked"],False),
            ("phone/trace.json",["transfer_order"],["push","full"]),
            ("phone/trace.json",["counts","adb"],84),
            ("linux/cross.json",["calls","x86-cross"],80),
            ("linux/cross.json",["samples",152],0),
            ("full/results.json",["device","cleanup_confirmed"],False),
            ("full/results.json",["suite","stream_bytes"],83105185),
            ("full/results.json",["suite","controls","badchild"],91),
            ("full/results.json",["measurements","vectors",0,0],0),
            ("full/inventory.json",["roles",0,7],"0"*64),
            ("full/inventory.json",["vectors",0,3],0),
            ("full/inventory.json",["support","scalar.o"],"0"*64),
            ("roles/roles.json",["images","role-mcp_service_setup",2],0),
            ("roles/roles.json",["calls",0,2],0),
            ("roles/roles.json",["calls",0,4],"0"*64),
            ("aligned/aligned.json",["chain","seed"],"0"*64),
            ("aligned/aligned.json",["chain","wide2"],"0"*64),
            ("aligned/aligned.json",["links","role-mcp_sdk_request",0],"ordinary"),
            ("aligned/aligned.json",["observer"],"0"*64),
            ("aligned/aligned.json",["clean"],False),
        ):
            with self.subTest(file=file,path=path):
                self.refuse(file,path,value)

    def test_every_aligned_role(self):
        name="aligned/aligned.json"
        for index,row in enumerate(self.docs[name]["samples"]):
            with self.subTest(row=index):
                self.refuse(name,["samples",index,7],"0"*64)

    def test_return_and_trap(self):
        name="aligned/aligned.json"
        rows=self.docs[name]["samples"]
        for index in (0,next(i for i,v in enumerate(rows) if v[2]==-4)):
            self.refuse(name,["samples",index,2],-11)
            self.refuse(name,["samples",index,5],1-rows[index][5])
            self.refuse(name,["samples",index,3],9000001)
            self.refuse(name,["samples",index,1],"input8")
        self.refuse(name,["samples"],rows[:-1])
        self.refuse(name,["samples"],rows+[rows[-1]])


if __name__=="__main__":
    unittest.main()
