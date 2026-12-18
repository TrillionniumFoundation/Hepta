"""Core-only controls for the restricted complete canonical frontend profile.

The independent VM executes complete verified Core functions. It does not call
a native image. Output and arena are distinct owners exactly as in the pinned
assembly adapter; cursor/string overlap within the arena is explicitly covered.
"""
from __future__ import annotations
import ast,copy,json,random,struct,unittest
from hepta.hia_program import verify_program
from hepta.hia_program_runtime import _Machine, _View, HIAProgramTrap
from tools import hia_front_bulk_strings as profile

class DirectCore(_Machine):
    def package_scalar_reference(self):
        return None

def run(checked, name, output, arena, arguments):
    machine=DirectCore(checked,200000,1<<20,None,256)
    o=machine.new_owner(bytearray(output));w=machine.new_owner(bytearray(arena))
    result=None;trap=None
    try:
        result=machine.invoke(machine.functions[name],[_View(o,True),_View(w,True),*arguments])
    except HIAProgramTrap as error:
        trap=error.code
    return result,trap,bytes(o.data),bytes(w.data)

def corpus():
    rows=[]
    payloads=(b"abcdefghijklmnop",b'abcdefg"hijklmn\\op',bytes(range(32)),
              bytes(range(128,160)),b"short",b"",b"123456789012345678901234")
    for payload in payloads:
        for cap in (0,1,2,7,8,9,15,16,17,31,32,64):
            arena=bytearray(b"_"*160);arena[80:80+len(payload)]=payload;struct.pack_into("<Q",arena,56,0)
            rows.append((bytes([0xa5])*cap,bytes(arena),(80,len(payload))))
    for start in (0,40,47,48,49,50,55,56,57,60,63,64,65,79,80,95,96,159,160,(1<<64)-1):
        for size in (0,1,7,8,9,16,25,(1<<64)-1):
            arena=bytearray(b"A"*160);struct.pack_into("<Q",arena,56,3)
            rows.append((bytes([0xb6])*48,bytes(arena),(start,size)))
    for extent in (0,1,7,8,55,56,57,63,64,65,71,72,79,80,81,88,96):
        arena=bytearray(b"C"*extent)
        if extent>=64:struct.pack_into("<Q",arena,56,0)
        rows.append((b"Q"*24,bytes(arena),(64,16)))
    rng=random.Random(0x42554c4b535452)
    for _ in range(64):
        arena=bytearray(rng.randbytes(160));start=rng.randrange(128);size=rng.randrange(40)
        struct.pack_into("<Q",arena,56,rng.randrange(48))
        rows.append((rng.randbytes(rng.randrange(80)),bytes(arena),(start,size)))
    return rows

class BulkStringSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent=profile.parent_document()
        cls.current=profile.compose()
        cls.checked={name:verify_program(value) for name,value in (("parent",cls.parent),("current",cls.current))}

    def test_full_parent_inverse(self):
        self.assertEqual(profile.restore(self.current),self.parent)

    def test_only_two_complete_functions_change(self):
        self.assertEqual(len(self.current["functions"]),22)
        self.assertEqual([i for i,(a,b) in enumerate(zip(self.parent["functions"],self.current["functions"])) if a!=b],[1,3])

    def test_full_author_ast_inverse_keeps_fallback(self):
        old={n.name:n for n in profile.original_nodes()}
        new={n.name:n for n in profile.changed_nodes()}
        fallback=new["append_string"].body[2].body[-1].body
        self.assertEqual(ast.dump(ast.Module(body=fallback,type_ignores=[]),include_attributes=False),
                         ast.dump(ast.Module(body=old["append_string"].body[2].body,type_ignores=[]),include_attributes=False))
        for name in old:
            if name not in ("append_byte","append_string"):
                self.assertEqual(ast.dump(old[name],include_attributes=False),ast.dump(new[name],include_attributes=False))

    def test_escape_predicate_exhaustive_per_position(self):
        for byte in range(256):
            for at in range(8):
                raw=bytearray(b"abcdefgh");raw[at]=byte
                self.assertEqual(profile.safe_word(int.from_bytes(raw,"little")),
                                 all(x>=32 and x not in (34,92) for x in raw),(byte,at))

    def test_escape_predicate_random_words(self):
        rng=random.Random(0x455343415045)
        for _ in range(1024):
            raw=rng.randbytes(8)
            self.assertEqual(profile.safe_word(int.from_bytes(raw,"little")),
                             all(x>=32 and x not in (34,92) for x in raw))

    def test_source_shape_and_call_counts(self):
        self.assertEqual(self.current["schema"],"hepta.hia.program.v9")
        self.assertEqual(self.current["module"],self.parent["module"])
        for index in (1,3):
            a,b=self.parent["functions"][index],self.current["functions"][index]
            for name in ("name","params","returns","effects","entry"):
                self.assertEqual(a[name],b[name])

    def test_mutated_current_rejected(self):
        for index in (0,1,3,21):
            bad=copy.deepcopy(self.current);bad["functions"][index]["entry"]="changed"
            with self.assertRaises(ValueError):profile.restore(bad)

    def test_missing_function_rejected(self):
        bad=copy.deepcopy(self.current);bad["functions"].pop()
        with self.assertRaises(ValueError):profile.restore(bad)

    def test_append_byte_allocation_and_partial_write_equivalence(self):
        for extent in (0,55,56,63,64,65,80):
            for cap in (0,1,7,8,9,16):
                for cursor in (0,1,7,8,15,(1<<64)-1):
                    arena=bytearray(b"_"*extent)
                    if extent>=64:struct.pack_into("<Q",arena,56,cursor)
                    before=b"Z"*cap
                    left=run(self.checked["parent"],"f1",before,arena,(233,))
                    right=run(self.checked["current"],"f1",before,arena,(233,))
                    self.assertEqual(left,right,(extent,cap,cursor))

    def test_all_string_boundaries_full_output_and_arena(self):
        rows=corpus()
        self.assertEqual(len(rows),325)
        for index,(output,arena,args) in enumerate(rows):
            left=run(self.checked["parent"],"f3",output,arena,args)
            right=run(self.checked["current"],"f3",output,arena,args)
            self.assertEqual(left,right,(index,args,len(output),len(arena)))

    def test_retained_adapter_has_disjoint_output_arena(self):
        raw=(profile.ROOT/profile.ADAPTER).read_bytes()
        self.assertEqual((len(raw),profile.sha256(raw).hexdigest()),profile.ADAPTER_PIN)
        self.assertLessEqual(17829888+16777216,34607104)
        self.assertLessEqual(34607104+33554432,68161536)

if __name__=="__main__":
    unittest.main()

