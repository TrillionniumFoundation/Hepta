"""Versioned author AST custody field/position and native owner boundary tests."""
import ast,unittest,json
from hepta.hia_author_canonical_ast import canonical,digest,CanonicalASTError,CanonicalAuthorExpressionImage,SCHEMA
class TestAuthorCanonicalAST(unittest.TestCase):
    def test_explicit_empty_fields(self):
        raw,n=canonical(ast.parse('def f(x): return x'));self.assertEqual(n,7);schema,data=json.loads(raw);self.assertEqual(schema,SCHEMA);self.assertEqual(data[1],'Module');self.assertEqual(data[2][1],['type_ignores',['list',[]]]);fun=data[2][0][1][1][0];self.assertEqual(fun[2][-2],['type_comment',['none']]);self.assertEqual(fun[2][-1],['type_params',['list',[]]])
    def test_order_type_position(self):
        self.assertNotEqual(digest(ast.parse('x=1')),digest(ast.parse('x=True')));self.assertNotEqual(digest(ast.parse('x=1\ny=2')),digest(ast.parse('y=2\nx=1')));a=ast.parse('x=1');b=ast.parse('x=1');b.body[0].value.col_offset+=1;b.body[0].value.end_col_offset+=1;self.assertNotEqual(digest(a),digest(b));self.assertEqual(digest(a),digest(ast.parse('x=1')))
    def test_missing_and_extra(self):
        a=ast.parse('x=1');del a.body[0].type_comment;self.assertRaises(CanonicalASTError,canonical,a);a=ast.parse('x=1');a.extra=1;self.assertRaises(CanonicalASTError,canonical,a)
    def test_unknown_cycle_bounds(self):
        self.assertRaises(CanonicalASTError,canonical,ast.parse('x=-1'));a=ast.parse('x=1');a.body.append(a);self.assertRaises(CanonicalASTError,canonical,a);a=ast.parse('x=1');a.body[0].value.value=1<<64;self.assertRaises(CanonicalASTError,canonical,a)
    def test_original_owner_not_completed(self):
        o=CanonicalAuthorExpressionImage(manifest='missing',manifest_sha256=None);self.assertRaises(ValueError,o.canonical_receipt);self.assertRaises(ValueError,o.receipt)
if __name__=='__main__':unittest.main()
