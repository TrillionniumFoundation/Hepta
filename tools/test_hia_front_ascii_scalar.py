"""Complete source and independent Core VM controls for the ASCII scan profile."""
from __future__ import annotations
import ast,copy,json,random,struct,unittest
from hepta.hia_program import verify_program
from hepta.hia_program_runtime import _View,HIAProgramTrap
from tools.test_hia_front_bulk_strings import DirectCore
from tools import hia_front_ascii_scalar as profile

def run(checked,role,source,output,arena):
    m=DirectCore(checked,300000,1<<20,None,256)
    s=m.new_owner(bytearray(source));o=m.new_owner(bytearray(output));w=m.new_owner(bytearray(arena))
    result=trap=None
    try:
        args=[_View(s,False),_View(w,True)] if role=='scan' else [_View(s,False),_View(o,True),_View(w,True)]
        result=m.invoke(m.functions['f15' if role=='scan' else 'f10'],args)
    except HIAProgramTrap as error:trap=error.code
    return result,trap,bytes(s.data),bytes(o.data),bytes(w.data)

def cases():
    # Decoder input is admitted JSON, exactly as at every original whole
    # module call. Scanner cases separately cover every malformed path.
    valid=[b'""',b'"a"',b'"abcdefg"',b'"abcdefgh"',b'"abcdefghi"',b'"0123456789abcdefghijklmnopqrstuv"',
           b'"abcdefg\\\"tail"',b'"abcdefgh\\\\tail"',b'"\\b\\f\\n\\r\\t\\/"',
           b'"abc\\u0000defghijklmnop"',b'"abc\\u007fdefghijklmnop"',b'"abc\\u20acdefghijklmnop"',
           b'"abc\\ud83d\\ude00defghijklmnop"','"abcdefg€😀中"'.encode(),b'"abc\x7fdefghijk"']
    invalid=[b'',b'"',b'"abcdefgh',b'"abcd\x01efgh"',b'"abcdefgh\\"',b'"abcdefgh\\x"',
             b'"abcdefgh\\u0"',b'"abcdefgh\\uZZZZ"',b'"abcdefgh\\ud800"',b'"abcdefgh\\ud800x"',
             b'"abcdefgh\\ud800\\u0041"',b'"abcdefgh\\udc00"',b'"abcdefgh\xc0\xaf"',
             b'"abcdefgh\xe2\x82"',b'"abcdefgh\xed\xa0\x80"',b'"abcdefgh\xf4\x90\x80\x80"',
             b'"abcdefgh\xff"',b'"abcdefgh\\u\xe4\xb8\xad"']
    rows=[]
    for source in valid+invalid:
        for extent in (0,7,8,31,32,39,40,47,48,80,96):
            w=bytearray(b'W'*extent)
            if extent>=8:struct.pack_into('<Q',w,0,0)
            rows.append(('scan',source,b'O'*24,bytes(w)))
    for source in valid:
        for cap in (0,1,7,8,9,15,16,31,64):
            for cursor in (0,3):
                w=bytearray(b'W'*96);struct.pack_into('<Q',w,0,0);struct.pack_into('<Q',w,72,cursor)
                rows.append(('decode',source,b'O'*cap,bytes(w)))
    for extent in (0,7,8,71,72,73,79,80,87,88,95,96):
        w=bytearray(b'W'*extent)
        if extent>=8:struct.pack_into('<Q',w,0,0)
        if extent>=80:struct.pack_into('<Q',w,72,0)
        rows.append(('decode',b'"abcdefghijklmnop"',b'O'*32,bytes(w)))
    for cursor in (1,7,8,15,16,19,(1<<64)-1):
        w=bytearray(b'W'*96);struct.pack_into('<Q',w,0,cursor)
        rows.append(('scan',b'"abcdefghijklmnop"',b'O'*24,bytes(w)))
    return rows

class AsciiScalarSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=profile.parent_document();cls.new=profile.compose()
        cls.checked={name:verify_program(value) for name,value in (('old',cls.old),('new',cls.new))}

    def test_complete_inverse(self):
        self.assertEqual(profile.restore(self.new),self.old)

    def test_only_two_full_functions(self):
        self.assertEqual(len(self.new['functions']),22)
        self.assertEqual([i for i,(a,b) in enumerate(zip(self.old['functions'],self.new['functions'])) if a!=b],[10,15])

    def test_original_full_fallback_bodies(self):
        before={n.name:n for n in profile.parent.changed_nodes()};after={n.name:n for n in profile.changed_nodes()}
        for name in ('decode_string','string_token'):
            a=next(n for n in before[name].body if isinstance(n,ast.While))
            b=next(n for n in after[name].body if isinstance(n,ast.While))
            self.assertEqual(ast.dump(ast.Module(body=a.body,type_ignores=[]),include_attributes=False),
                             ast.dump(ast.Module(body=b.body[-1].body,type_ignores=[]),include_attributes=False))



    def test_original_checked_store_and_cursor_order(self):
        node=next(n for n in profile.changed_nodes() if n.name=='decode_string')
        selected=next(n for n in node.body if isinstance(n,ast.While)).body[1].body[-1].orelse[0]
        self.assertEqual([ast.unparse(n) for n in selected.body[:3]],
            ['position = get(w, 72)','store(o, position, ch)','put(w, 72, position + 1)'])

    def test_terminator_and_plain_domain_share_original_index_normalization(self):
        for name in ('decode_string','string_token'):
            node=next(n for n in profile.changed_nodes() if n.name==name)
            outer=next(n for n in node.body if isinstance(n,ast.While)).body[1]
            self.assertEqual(ast.unparse(outer.test),'index < length(s)')
            quote=outer.body[-1]
            self.assertEqual(ast.unparse(quote.test),'ch == 34')
            self.assertEqual(ast.dump(quote.orelse[0].test, include_attributes=False),
                             ast.dump(ast.parse('ch >= 32 and ch < 128 and ch != 92',mode='eval').body,include_attributes=False))
            assignments=[n for n in ast.walk(quote) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='index' for t in n.targets)]
            self.assertEqual(len(assignments),2)
            self.assertTrue(all(ast.unparse(n.value)=='index + 1 & 4294967295' for n in assignments))

    def test_mutated_source_rejected(self):
        bad=copy.deepcopy(self.new);bad['functions'][15]['entry']='wrong'
        with self.assertRaises(ValueError):profile.restore(bad)

    def test_all_actual_core_bytes_and_results(self):
        rows=cases();self.assertEqual(len(rows),652)
        for index,(role,s,o,w) in enumerate(rows):
            self.assertEqual(run(self.checked['old'],role,s,o,w),run(self.checked['new'],role,s,o,w),
                             (index,role,s,len(o),len(w)))

if __name__=='__main__':unittest.main()
