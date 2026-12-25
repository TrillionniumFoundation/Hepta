"""Neutral expression frame and explicit developer owner controls."""
import ast,struct,unittest
from hepta import hia_author_expression_plan_native as native
from hepta.hia_author_expression_plan_frame import frame,decode,MAGIC,INPUT,OUTPUT
class TestNativeAuthorExpressionPlan(unittest.TestCase):
    def test_exact_frame_layout(self):
        p=frame(ast.parse('a+b',mode='eval').body,[('v0','u64'),('v1','u64')],{});self.assertEqual(len(p),INPUT);self.assertEqual(struct.unpack_from('<9Q',p),(MAGIC,1,1,2,0,0,0,0,0));self.assertEqual(struct.unpack_from('<2Q',p,136),(1,1))
    def test_raw_call_signature(self):
        p=frame(ast.parse('callee(a)',mode='eval').body,[('v0','u32')],{'callee':(['u64'],'u8')});self.assertEqual(struct.unpack_from('<9Q',p),(MAGIC,3,0,1,1,1,4,6,0));self.assertEqual(p[72:78],b'callee');self.assertEqual(struct.unpack_from('<Q',p,264),(1,))
    def test_output_geometry(self):
        p=struct.pack('<23Q',MAGIC,1,1,0,2,*([0]*18));self.assertEqual(len(p),OUTPUT);self.assertEqual(decode(p),('int.add.wrap','u64',None,(None,None)));self.assertRaises(ValueError,decode,p[:-1]);self.assertRaises(ValueError,decode,p[:-1]+b'\1')
    def test_owner_before_entry(self):
        o=native.AuthorExpressionImage(manifest='missing',manifest_sha256=None);self.assertRaises(ValueError,o.receipt);self.assertRaises(ValueError,o.plan,ast.parse('a+b',mode='eval').body,[],{},'f');self.assertRaises(ValueError,o.__enter__)
    def test_bounds(self):
        self.assertRaises(ValueError,frame,ast.parse('f()',mode='eval').body,[('v0','u64')]*17,{})
        self.assertRaises(ValueError,frame,ast.parse('a',mode='eval').body,[],{})
if __name__=='__main__':unittest.main()
