"""Full Core owner closure and independent original VM comparison controls."""
from __future__ import annotations
import copy,json,unittest
from hepta.hia_program import verify_program
from hepta.hia_program_runtime import _View,HIAProgramTrap
from tools.test_hia_front_bulk_strings import DirectCore
from tools.test_hia_front_ascii_scalar import cases
from tools import hia_front_ascii_core as profile

def run(checked,role,source,output,arena):
    m=DirectCore(checked,300000,1<<20,None,256)
    s=m.new_owner(bytearray(source));o=m.new_owner(bytearray(output));w=m.new_owner(bytearray(arena))
    result=trap=None
    try:
        args=[_View(s,False),_View(w,True)] if role=="scan" else [_View(s,False),_View(o,True),_View(w,True)]
        result=m.invoke(m.functions["f35" if role=="scan" else "f30"],args)
    except HIAProgramTrap as error:trap=error.code
    return result,trap,bytes(s.data),bytes(o.data),bytes(w.data)

class CoreAsciiSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=(profile.ROOT/profile.PARENT).read_bytes()
        cls.before,cls.after=profile.pair()
        cls.old=profile.parent_document()
        cls.new=profile.compose_from_pair(cls.raw,cls.before,cls.after)
        cls.checked={name:verify_program(value) for name,value in (("old",cls.old),("new",cls.new))}

    def test_complete_original_inverse(self):
        self.assertEqual(profile.restore_from_pair(self.new,self.raw,self.before,self.after),self.old)

    def test_all_other_94_complete_functions_unchanged(self):
        self.assertEqual(len(self.new["functions"]),96)
        self.assertEqual([i for i,(a,b) in enumerate(zip(self.old["functions"],self.new["functions"],strict=True)) if a!=b],[30,35])

    def test_six_function_closure_complete(self):
        self.assertEqual(profile.MAPPING,{"f10":"f30","f11":"f31","f15":"f35","f18":"f38","f19":"f39","f21":"f41"})
        for source,target in profile.MAPPING.items():
            profile.scalar.restore_private_names(self.old["functions"][int(target[1:])],
                                                 profile.mapped(self.before["functions"][int(source[1:])]))

    def test_original_full_capacity_limits(self):
        self.assertEqual(sum(len(f["blocks"]) for f in self.new["functions"]),1517)
        self.assertEqual(sum(len(b["ops"]) for f in self.new["functions"] for b in f["blocks"]),7730)
        self.assertLessEqual(len(profile.render_assembly(self.new).encode()),1<<20)

    def test_changed_complete_core_rejected(self):
        bad=copy.deepcopy(self.new);bad["functions"][30]["entry"]="wrong"
        with self.assertRaises(ValueError):
            profile.restore_from_pair(bad,self.raw,self.before,self.after)

    def test_different_canonical_function_source_rejected(self):
        bad=copy.deepcopy(self.after);bad["functions"][15]["name"]="wrong"
        with self.assertRaises(ValueError):
            profile.compose_from_pair(self.raw,self.before,bad)

    def test_all_original_vm_cases_complete_bytes_and_results(self):
        rows=cases();self.assertEqual(len(rows),652)
        for index,(role,s,o,w) in enumerate(rows):
            self.assertEqual(run(self.checked["old"],role,s,o,w),run(self.checked["new"],role,s,o,w),
                             (index,role,s,len(o),len(w)))

if __name__=="__main__":unittest.main()
