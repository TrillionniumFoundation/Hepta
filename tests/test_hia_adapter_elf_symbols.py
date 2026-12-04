"""Bounded symbol-table controls for the ordinary assembler authoring profile."""
import struct
import unittest
from tools.build_hia_agent_batch_commit import adapter_text_symbols

def object_fixture():
    strings = b'\0local_label\0_start\0call_hole\0weak_text\0absolute\0text_object\0'
    names = b'\0.text\0.data\0.bss\0.symtab\0.strtab\0.shstrtab\0'
    sym = lambda name, info, section, value, size=0: struct.pack(
        '<IBBHQQ', strings.index(name.encode()) if name else 0, info, 0, section, value, size)
    symbols = bytes(24)
    symbols += sym('local_label', 0, 1, 1)
    symbols += sym('', 3, 1, 0)
    symbols += sym('_start', 0x12, 1, 0, 2)
    symbols += sym('call_hole', 0x10, 1, 3)
    symbols += sym('weak_text', 0x22, 1, 7, 1)
    symbols += sym('absolute', 0x10, 0xfff1, 0x55)
    symbols += sym('text_object', 0x11, 1, 0, 1)
    raw = bytearray(64)
    text_at = len(raw);raw.extend(b'\x90\xc3\xe8\0\0\0\0\xc3')
    sym_at = len(raw);raw.extend(symbols)
    str_at = len(raw);raw.extend(strings)
    names_at = len(raw);raw.extend(names)
    while len(raw) % 8:raw.append(0)
    shoff = len(raw)
    section = lambda name, kind, flags, offset, size, link=0, info=0, align=1, stride=0: struct.pack(
        '<IIQQQQIIQQ', names.index(name.encode()), kind, flags, 0, offset, size, link, info, align, stride)
    raw.extend(bytes(64))
    raw.extend(section('.text', 1, 6, text_at, 8))
    raw.extend(section('.data', 1, 3, sym_at, 0))
    raw.extend(section('.bss', 8, 3, sym_at, 4096, align=16))
    raw.extend(section('.symtab', 2, 0, sym_at, len(symbols), 5, 3, 8, 24))
    raw.extend(section('.strtab', 3, 0, str_at, len(strings)))
    raw.extend(section('.shstrtab', 3, 0, names_at, len(names)))
    struct.pack_into('<16sHHIQQQIHHHHHH', raw, 0, b'\x7fELF\x02\x01\x01'+bytes(9),
                     1,62,1,0,0,shoff,0,64,0,0,64,7,6)
    return bytes(raw), {'sections': shoff, 'symbols': sym_at, 'strings': str_at,
                        'names': names_at, 'strings_size': len(strings)}

class AdapterTextSymbolsTests(unittest.TestCase):
    def setUp(self):
        self.raw, self.at = object_fixture()

    def refused(self, raw):
        with self.assertRaises(ValueError):
            adapter_text_symbols(raw)

    def mutate(self, offset, fmt, value):
        raw = bytearray(self.raw);struct.pack_into(fmt,raw,offset,value);return raw

    def test_labels_functions_objects_and_weak_symbols_match_text_selection(self):
        self.assertEqual(adapter_text_symbols(self.raw),
                         {'local_label':1,'_start':0,'call_hole':3,'text_object':0})

    def test_nobits_has_no_file_payload(self):
        raw=self.mutate(self.at['sections']+3*64+32,'<Q',1<<32)
        self.assertEqual(adapter_text_symbols(raw),adapter_text_symbols(self.raw))

    def test_truncated_and_wrong_header_profile_refuse(self):
        for count in (0,4,16,63,len(self.raw)-1):
            self.refused(self.raw[:count])
        for offset,fmt,value in ((4,'B',1),(5,'B',2),(7,'B',3),(16,'<H',2),
                                 (18,'<H',183),(32,'<Q',64),(52,'<H',63),
                                 (58,'<H',63),(60,'<H',0),(62,'<H',7)):
            self.refused(self.mutate(offset,fmt,value))

    def test_section_extent_overlap_and_executable_domain_refuse(self):
        sh=self.at['sections']
        for offset,fmt,value in ((sh+64+24,'<Q',len(self.raw)),
                                 (sh+64+32,'<Q',1<<63),
                                 (sh+4*64+24,'<Q',64),
                                 (sh+2*64+8,'<Q',6)):
            raw=self.mutate(offset,fmt,value)
            if offset==sh+2*64+8:struct.pack_into('<Q',raw,sh+2*64+32,1)
            self.refused(raw)

    def test_symbol_table_link_count_stride_and_uniqueness_refuse(self):
        sh=self.at['sections']+4*64
        for offset,fmt,value in ((sh+40,'<I',1),(sh+32,'<Q',25),
                                 (sh+56,'<Q',16),(sh+44,'<I',0),
                                 (self.at['sections']+2*64+4,'<I',2)):
            self.refused(self.mutate(offset,fmt,value))

    def test_symbol_name_bounds_termination_and_ascii_refuse(self):
        sym=self.at['symbols']
        self.refused(self.mutate(sym+3*24,'<I',1<<31))
        raw=bytearray(self.raw);raw[self.at['strings']+self.at['strings_size']-1]=65
        self.refused(raw)
        for value in (9,10,32,127,255):
            raw=bytearray(self.raw);raw[self.at['strings']+1]=value
            self.refused(raw)

    def test_text_symbol_extent_and_reserved_index_refuse(self):
        sym=self.at['symbols']+4*24
        for offset,fmt,value in ((sym+8,'<Q',9),(sym+16,'<Q',6),
                                 (sym+6,'<H',0xffff),(sym+6,'<H',8)):
            self.refused(self.mutate(offset,fmt,value))

    def test_entry_binding_and_duplicate_identity_refuse(self):
        sym=self.at['symbols']
        self.refused(self.mutate(sym+3*24+8,'<Q',1))
        self.refused(self.mutate(sym+1*24+4,'B',0x10))
        self.refused(self.mutate(sym+4*24,'<I',struct.unpack_from('<I',self.raw,sym+3*24)[0]))

    def test_null_records_visibility_and_symbol_kind_refuse(self):
        sym=self.at['symbols']
        for offset,fmt,value in ((sym,'<I',1),(self.at['sections'],'<I',1),
                                 (sym+4*24+5,'B',4),(sym+4*24+4,'B',0x1a)):
            self.refused(self.mutate(offset,fmt,value))

if __name__ == '__main__':
    unittest.main()
