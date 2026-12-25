"""Structural tests only; actual historical native frames and live route in qualification."""
import struct,unittest
from hepta.hia_author_layout_frame import Binding,frame,decode,MAGIC,OUT,TYPES,MAX_OUT
from hepta.hia_author_layout_native import make_layout_author_builder
class LayoutFrameTests(unittest.TestCase):
    def test_neutral_alias_and_order(self):
        binding=Binding();rows=binding.rows({'z':('v7','readbuf'),'a':('v7','readbuf'),'x':('v1','bool')})
        self.assertEqual(rows,[(1,8,6),(2,8,6),(3,2,5)])
        raw=frame(4,9,2,1,rows,[binding.key('x'),binding.key('z'),binding.key('z')])
        self.assertEqual(struct.unpack_from('<8Q',raw),(MAGIC,1,4,9,2,1,3,3))
        self.assertEqual(struct.unpack_from('<3Q',raw,64+3*24),(3,1,1))
        self.assertEqual(binding.name(1),'z')
    def test_decode_geometry(self):
        raw=struct.pack('<10Q',OUT,1,1,2,0,1,0,0,1,TYPES['u64'])
        self.assertEqual(decode(raw,1),(2,0,0,((0,1,1),)))
        for x in (raw[:-1],raw+b'x',b'BROKEN!!'+raw[8:]):
            with self.assertRaises(ValueError):decode(x,1)
        self.assertEqual(MAX_OUT,6200)
    def test_subclass_only_explicit_methods(self):
        class Base:
            def unrelated(self):return 'unchanged'
        C=make_layout_author_builder(Base,object())
        self.assertEqual(set(C.__dict__)-{'__module__','__doc__','__dict__','__weakref__'},{'value','param','fresh','jump'})
        self.assertEqual(C().unrelated(),'unchanged')
