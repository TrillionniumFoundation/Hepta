"""Independent B3-object layout controls; actual native SHA replay is separate."""
from pathlib import Path
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_machine_elf import write_elf_object
from tests.test_hia_elf_linker import reference, sections
from tools.generate_hia_shared_linker import document
from tools.qualify_hia_selfhost import INVALID, NO_SPACE

ROOT=Path(__file__).resolve().parents[1]


def selfhost_object(imports=()):
    """Hand-authored object policy witness, never a compiler/ABI pass claim."""
    text=b'\xe8\0\0\0\0'*len(imports)+b'\xb8\x17\0\0\0\xc3'
    strings=bytearray(b'\0entry\0');name_offsets=[]
    for name in imports:
        name_offsets.append(len(strings));strings.extend(name.encode('ascii')+b'\0')
    symbols=bytes(24)+struct.pack('<IBBHQQ',0,3,0,1,0,0)
    symbols+=struct.pack('<IBBHQQ',1,18,0,1,0,len(text))
    symbols+=b''.join(struct.pack('<IBBHQQ',name,18,0,0,0,0) for name in name_offsets)
    names=b'\0.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0.rela.text\0'
    raw=bytearray(64);raw.extend(text)
    raw.extend(bytes((-len(raw))%8));symbol_at=len(raw);raw.extend(symbols)
    string_at=len(raw);raw.extend(strings);names_at=len(raw);raw.extend(names)
    raw.extend(bytes((-len(raw))%8));relocation_at=len(raw)
    raw.extend(b''.join(struct.pack('<QQq',5*index+1,((index+3)<<32)|4,-4) for index in range(len(imports))))
    headers=len(raw)
    def section(name,kind,flags,offset,size,link=0,info=0,alignment=1,item=0):
        return struct.pack('<IIQQQQIIQQ',name,kind,flags,0,offset,size,link,info,alignment,item)
    raw.extend(bytes(64))
    raw.extend(section(1,1,6,64,len(text),alignment=16))
    raw.extend(section(7,2,0,symbol_at,len(symbols),3,2,8,24))
    raw.extend(section(15,3,0,string_at,len(strings)))
    raw.extend(section(23,3,0,names_at,len(names)))
    raw.extend(section(33,1,0,names_at+len(names),0))
    raw.extend(section(49,4,0,relocation_at,len(imports)*24,2,1,8,24))
    raw[:64]=b'\x7fELF\x02\x01\x01'+bytes(9)+struct.pack(
        '<HHIQQQIHHHHHH',1,62,1,0,0,headers,0,64,0,0,64,7,4)
    return bytes(raw)


def replaced(raw,offset,value,width=8):
    result=bytearray(raw);result[offset:offset+width]=value.to_bytes(width,'little')
    return bytes(result)


def selfhost_refusals():
    original=selfhost_object(('calloc','free'))
    h=struct.unpack_from('<Q',original,40)[0]
    rows=[row for _,row in sections(original)]
    sym=rows[2][4];strings=rows[3][4];names=rows[4][4];rela=rows[6][4]
    # Every fixed ELF header byte belongs to the selected closed profile.
    for offset in range(64):
        yield 'header-byte-'+str(offset),replaced(original,offset,original[offset]^1,1)
    for offset in range(60):
        yield 'section-name-byte-'+str(offset),replaced(original,names+offset,original[names+offset]^1,1)
    for label,offset,value,width in (
        ('null-section',h,1,8),('text-offset',h+64+24,65,8),
        ('text-wrap-size',h+64+32,(1<<64)-1,8),('text-address',h+64+16,1,8),
        ('symbol-links',h+128+40,(2<<32)|4,8),('symbol-first-global',h+128+44,3,4),
        ('symbol-size-wrap',h+128+32,(1<<64)-1,8),('strings-size-wrap',h+192+32,(1<<64)-1,8),
        ('stack-executable',h+320+8,4,8),('relocation-link',h+384+40,3,4),
        ('relocation-size-wrap',h+384+32,(1<<64)-1,8),('null-symbol',sym,1,8),
        ('section-symbol',sym+24+4,0,4),('undefined-direct-tag',sym+3*24+4,16,4),
        ('undefined-value',sym+3*24+8,1,8),('undefined-size',sym+3*24+16,1,8),
        ('relocation-export',rela+12,2,4),('relocation-type',rela+8,2,4),
        ('relocation-addend',rela+16,0,8),('relocation-overlap',rela+24,1,8),
        ('call-opcode',64,233,1),('unterminated-import',strings+18,ord('x'),1)):
        yield label,replaced(original,offset,value,width)
    yield 'trailing-data',original+b'\0'
    yield 'only-calloc',selfhost_object(('calloc',))
    yield 'only-free',selfhost_object(('free',))
    yield 'reversed-imports',selfhost_object(('free','calloc'))
    yield 'foreign-import',selfhost_object(('malloc','free'))
    yield 'duplicate-import',selfhost_object(('calloc','calloc'))
    yield 'third-import',selfhost_object(('calloc','free','malloc'))


class SelfhostSharedLinkerSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=assemble_program(render_assembly(document()))

    def test_generated_sources_and_retained_verified_linker_binding(self):
        self.assertEqual((ROOT/'examples/hia_bootstrap/elf_shared_linker.hepta').read_text(),
                         render_assembly(document()))
        from tools.generate_hia_elf_verified_linker import source_program
        self.assertEqual((ROOT/'examples/hia_bootstrap/elf_verified_linker.hepta').read_text(),
                         render_assembly(document(source_program(),'elf_verified_linker')))

    def test_independent_VM_accepts_separate_direct_and_B3_profiles(self):
        from hepta.elf_shared_abi import inspect_owned_shared_elf
        direct=write_elf_object(b'\xb8\x17\0\0\0\xc3',
            [{'name':'entry','offset':0,'size':6,'global':True}],[])
        for raw,imports in ((direct,[]),(selfhost_object(),[]),
                            (selfhost_object(('calloc','free')),['calloc','free'])):
            status,output=reference(self.program,raw,capacity=16384,workspace=1<<20)
            self.assertTrue(64<=status<=16384)
            inspected=inspect_owned_shared_elf(output[:status],('entry',))
            self.assertEqual(inspected['dynamic_exports'],['entry'])
            self.assertEqual(inspected['unresolved_imports'],imports)
            self.assertEqual(output[status:],b'\xa5'*(16384-status))
            self.assertEqual(reference(self.program,raw,capacity=status-1,workspace=1<<20),
                             (NO_SPACE,b'\xa5'*(status-1)))

    def test_B3_profile_metadata_imports_and_relocations_refuse_before_writes(self):
        for name,raw in selfhost_refusals():
            with self.subTest(name=name):
                self.assertEqual(reference(self.program,raw,capacity=64,workspace=1<<20),
                                 (INVALID,b'\xa5'*64))

    def test_direct_profile_does_not_borrow_B3_undefined_function_tags(self):
        direct=write_elf_object(b'\xe8\0\0\0\0\xc3',
            [{'name':'entry','offset':0,'size':6,'global':True}],
            [{'offset':1,'symbol':'calloc','type':4,'addend':-4}])
        sym=next(row[4] for _,row in sections(direct) if row[1]==2)
        # Direct remains STT_NOTYPE for an undefined import. The alternate
        # B3 STT_FUNC rule may only apply after its separate complete envelope.
        altered=replaced(direct,sym+3*24+4,18,4)
        self.assertEqual(reference(self.program,altered,capacity=64,workspace=1<<20),
                         (INVALID,b'\xa5'*64))


if __name__=='__main__':unittest.main()
