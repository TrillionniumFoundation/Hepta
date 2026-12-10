"""Independent Core/ld controls, native resolution and real linked execution."""
from __future__ import annotations
import ctypes
from hashlib import sha256
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program import execute_program
from hepta.hia_program_runtime import _Machine,_Owner,_View
from tools.generate_hia_elf_linker import MAGIC,WORKSPACE_BYTES,document
from tools.generate_hia_native_filter import MAGIC as FILTER_MAGIC,document as filter_document
from tools.qualify_hia_selfhost import build_seed,compile_stage,INVALID,NO_SPACE
ROOT=Path(__file__).resolve().parents[1]


def frame(objects,entry=b'entry'):
    return struct.pack('<4Q',MAGIC,len(objects),len(entry),0)+entry+b''.join(struct.pack('<Q',len(v))+v for v in objects)


def reference(checked,payload,capacity=65536,workspace=WORKSPACE_BYTES):
    machine=_Machine(checked,50000000,64<<20,None,256)
    roots=[_Owner(-1,bytearray(payload)),_Owner(-2,bytearray(b'\xa5'*capacity)),_Owner(-3,bytearray(b'\xa5'*workspace))]
    value=machine.invoke(checked.as_dict()['functions'][0],[_View(roots[0],False),_View(roots[1],True),_View(roots[2],True)])
    return value[0],bytes(roots[1].data)


def sections(obj):
    start=struct.unpack_from('<Q',obj,40)[0];n=struct.unpack_from('<H',obj,60)[0]
    return [(start+i*64,struct.unpack_from('<IIQQQQIIQQ',obj,start+i*64)) for i in range(n)]


class ElfLinkerSourceTests(unittest.TestCase):
    def test_common_data_support_has_an_explicit_bounded_contract(self):
        from tools.generate_hia_elf_linker import PROFILE, WIRE_LIMIT, OUTPUT_LIMIT
        from tools.hia_selfhost_contract import support_contract
        contract = support_contract()
        linker = contract['native_static_elf_linker']
        self.assertEqual(linker['profile'], PROFILE)
        self.assertEqual((linker['input_bytes'], linker['output_bytes'], linker['workspace_bytes']),
                         (WIRE_LIMIT, OUTPUT_LIMIT, WORKSPACE_BYTES))
        self.assertEqual(linker['common_data']['types'], ['STT_NOTYPE', 'STT_OBJECT', 'STT_COMMON'])
        self.assertFalse(linker['compiler_limits_changed'])
        self.assertFalse(linker['general_linker_complete'])
        self.assertFalse(contract['claims']['whole_HIA_language_self_hosted'])

    def test_checked_in_linker_and_filter_are_exact_ordinary_Core(self):
        for name,doc in (('elf_static_linker',document()),('native_filter_packer',filter_document())):
            source=render_assembly(doc)
            self.assertEqual((ROOT/f'examples/hia_bootstrap/{name}.hepta').read_text(),source)
            assemble_program(source)
            self.assertLessEqual(len(doc['functions']),128)
            self.assertLessEqual(sum(len(f['blocks']) for f in doc['functions']),1536)
            for f in doc['functions']:
                self.assertLessEqual(len(f['blocks']),256)
                for b in f['blocks']:self.assertLessEqual(len(b['params']),16)


class ElfLinkerNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix='hia-elf-linker-tests-');cls.folder=Path(cls.tmp.name);cls.serial=0
        cls.checked=assemble_program(render_assembly(document()));cls.packer_checked=assemble_program(render_assembly(filter_document()))
        cls.c_main=cls.c_object('caller','extern unsigned long long answer(void); volatile int data=7; unsigned long long zeros[4]; int entry(void){ if(zeros[0]!=0) return 91; zeros[1]=answer(); return (int)(zeros[1]+data); }')
        cls.c_answer=cls.c_object('answer','unsigned long long answer(void){return 30;}')
        wire=frame([cls.c_main,cls.c_answer]);cls.basic_wire=wire
        cls.reference_value,cls.reference_output=reference(cls.checked,wire)
        assert 0<cls.reference_value<65536
        cls.run_elf(cls.reference_output[:cls.reference_value],37,'independent-Core')
        # Foreign linker and independently executed Core controls precede B0.
        start=cls.folder/'start.S';start.write_text('.global _start\n.text\n_start:\n andq $-16,%rsp\n call entry\n movq %rax,%rdi\n movq $60,%rax\n syscall\n.section .note.GNU-stack,"",@progbits\n')
        subprocess.run(['cc','-c',str(start),'-o',str(cls.folder/'start.o')],check=True,capture_output=True)
        subprocess.run(['ld','-e','_start',str(cls.folder/'start.o'),str(cls.folder/'caller.o'),str(cls.folder/'answer.o'),'-o',str(cls.folder/'foreign-reference')],check=True,capture_output=True)
        assert subprocess.run([str(cls.folder/'foreign-reference')],timeout=2).returncode==37
        # The independent packer control uses ordinary arbitrary image bytes;
        # it does not execute those bytes or substitute a generated successor.
        pack_wire=struct.pack('<2Q',FILTER_MAGIC,3)+b'\x31\xc0\xc3'
        value,packed=reference(cls.packer_checked,pack_wire,capacity=4096,workspace=1)
        assert packed[:4]==b'\x7fELF' and 176<value<4096
        seed,_=build_seed(cls.folder)
        source=(ROOT/'examples/hia_bootstrap/selfhost.hepta').read_bytes()
        first,_=compile_stage(cls.folder,'B1',seed,source,image_format='seed-shared')
        cls.compiler,_=compile_stage(cls.folder,'B2',first,source)
        assert first.read_bytes()==cls.compiler.read_bytes()
        cls.image,_=compile_stage(cls.folder,'linker',cls.compiler,render_assembly(document()).encode())
        cls.packer,_=compile_stage(cls.folder,'packer',cls.compiler,render_assembly(filter_document()).encode())
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        cls.code=NativeHiaJsonImage(cls.image.read_bytes(),sha256(cls.image.read_bytes()).hexdigest())
        cls.pack_code=NativeHiaJsonImage(cls.packer.read_bytes(),sha256(cls.packer.read_bytes()).hexdigest())
        wire=struct.pack('<2Q',FILTER_MAGIC,len(cls.image.read_bytes()))+cls.image.read_bytes()
        expected,output=reference(cls.packer_checked,wire,capacity=1<<20,workspace=1)
        actual,packed=cls.invoke(cls.pack_code,wire,capacity=1<<20,workspace=1)
        assert actual==expected and packed==output
        cls.executable=cls.folder/'hia-elf-link';cls.executable.write_bytes(output[:expected]);cls.executable.chmod(0o700)

    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()

    @classmethod
    def c_object(cls,name,source):
        path=cls.folder/(name+'.c');path.write_text(source+'\n')
        subprocess.run(['cc','-O0','-fno-pie','-fno-stack-protector','-fno-asynchronous-unwind-tables','-fno-unwind-tables','-c',str(path),'-o',str(cls.folder/(name+'.o'))],check=True,capture_output=True)
        return (cls.folder/(name+'.o')).read_bytes()

    @classmethod
    def invoke(cls,code,payload,capacity=65536,workspace=WORKSPACE_BYTES):
        s=ctypes.create_string_buffer(payload);o=ctypes.create_string_buffer(b'\xa5'*capacity,capacity)
        w=ctypes.create_string_buffer(b'\xa5'*workspace,workspace)
        value=code._entry(s,len(payload),o,capacity,w,workspace)
        return value,o.raw

    @classmethod
    def run_elf(cls,raw,expected,label='linked'):
        cls.serial+=1;p=cls.folder/(label+'-'+str(cls.serial));p.write_bytes(raw);p.chmod(0o700)
        result=subprocess.run([str(p)],capture_output=True,timeout=2)
        assert result.returncode==expected and result.stdout==b'' and result.stderr==b'',result
        return p

    def linked(self,objects,expected,entry=b'entry'):
        wire=frame(objects,entry);value,output=self.invoke(self.code,wire)
        self.assertLess(value,65536)
        vm,reference_output=reference(self.checked,wire)
        self.assertEqual((value,output),(vm,reference_output))
        return self.run_elf(output[:value],expected)

    def test_independent_Core_and_native_full_output_data_bss_and_real_execution(self):
        actual,output=self.invoke(self.code,self.basic_wire)
        self.assertEqual((actual,output),(self.reference_value,self.reference_output))
        p=self.run_elf(output[:actual],37)
        raw=p.read_bytes();self.assertEqual(struct.unpack_from('<HH',raw,16),(2,62))
        self.assertEqual(struct.unpack_from('<H',raw,56)[0],3)
        segments=[struct.unpack_from('<IIQQQQQQ',raw,64+i*56) for i in range(3)]
        self.assertEqual([(r[0],r[1]) for r in segments],[(1,5),(1,6),(0x6474e551,6)])
        for row in segments:self.assertNotEqual(row[1]&3,3) # never writable+executable

    def test_two_HIA_objects_private_collisions_exact_names_and_foreign_C_calls(self):
        objects=[]
        for prefix,value in (('left_',30),('right_',7)):
            doc={'schema':'hepta.hia.program.v8','module':prefix+'module','exports':[prefix+'answer'],
                'functions':[{'name':prefix+'answer','params':[],'returns':['u64'],'effects':[],'entry':'b0',
                    'blocks':[{'id':'b0','params':[],'ops':[{'op':'call','args':[],'out':[{'name':'v0','type':'u64'}],'attrs':{'function':'private_value'}}],'term':{'op':'ret','values':['v0']}}]},
                {'name':'private_value','params':[],'returns':['u64'],'effects':[],'entry':'b0',
                    'blocks':[{'id':'b0','params':[],'ops':[{'op':'const','args':[],'out':[{'name':'v0','type':'u64'}],'attrs':{'value':value}}],'term':{'op':'ret','values':['v0']}}]}]}
            checked=assemble_program(render_assembly(doc));self.assertEqual(execute_program(checked,prefix+'answer',[])['values'],[value])
            image,_=compile_stage(self.folder,prefix+'HIA-object',self.compiler,render_assembly(doc).encode());objects.append(image.read_bytes())
        caller=self.c_object('two-HIA-caller','extern unsigned long long left_answer(void),right_answer(void); int entry(void){return left_answer()+right_answer();}')
        self.linked([caller,*objects],37)
        self.linked(objects,30,entry=b'left_answer')
        self.linked(objects[::-1],7,entry=b'right_answer')

    def test_strong_and_weak_resolution_and_undefined_weak_address(self):
        weak=self.c_object('weak','__attribute__((weak)) unsigned long long answer(void){return 88;}')
        self.linked([self.c_main,weak,self.c_answer],37)
        self.linked([self.c_main,self.c_answer,weak],37)
        caller=self.c_object('weak-undefined','extern int optional(void) __attribute__((weak)); int entry(void){if(optional) return optional(); return 11;}')
        self.linked([caller],11)

    def test_absolute_64bit_and_32bit_relocations_and_nonzero_addends(self):
        answer=self.c_object('absolute','unsigned long long values[3]={1,30,2}; unsigned long long *p=values+1; unsigned long long answer(void){return *p;}')
        self.linked([self.c_main,answer],37)

    def test_invalid_object_tables_symbols_properties_relocations_no_output(self):
        rows=[('empty',b''),('bad-magic',b'\0'+self.basic_wire[1:]),('truncated',self.basic_wire[:-1]),('trailing',self.basic_wire+b'\0'),
            ('duplicate-strong',frame([self.c_main,self.c_answer,self.c_answer])),('unresolved',frame([self.c_main])),('absent-entry',frame([self.c_main,self.c_answer],b'not-there')),('nonfunction-entry',frame([self.c_main,self.c_answer],b'data'))]
        for label,offset,value,fmt in (('bad-elf-class',4,1,'B'),('bad-machine',18,3,'H'),('table-overflow',40,2**64-1,'Q'),('no-sections',60,0,'H')):
            obj=bytearray(self.c_main);struct.pack_into('<'+fmt,obj,offset,value);rows.append((label,frame([bytes(obj),self.c_answer])))
        allocated=next((at,h) for at,h in sections(self.c_main) if h[1]==1 and h[2]&4)
        for label,delta,value in (('writable-code',8,7),('non-power-alignment',48,3),('extent-overflow',32,2**64-1)):
            obj=bytearray(self.c_main);struct.pack_into('<Q',obj,allocated[0]+delta,value);rows.append((label,frame([bytes(obj),self.c_answer])))
        rela=next((at,h) for at,h in sections(self.c_main) if h[1]==4)
        for label,delta,value,fmt in (('unknown-relocation',8,42,'I'),('symbol-index-overflow',12,2**32-1,'I'),('target-overflow',0,2**64-1,'Q'),('signed-relocation-overflow',16,1<<62,'Q')):
            obj=bytearray(self.c_main);struct.pack_into('<'+fmt,obj,rela[1][4]+delta,value);rows.append((label,frame([bytes(obj),self.c_answer])))
        obj=bytearray(self.c_main);base=rela[1][4];obj[base+24:base+48]=obj[base:base+24];rows.append(('overlapping-relocations',frame([bytes(obj),self.c_answer])))
        for at,h in sections(self.c_main):
            if h[1]==7 and h[2]&2:
                obj=bytearray(self.c_main);struct.pack_into('<I',obj,h[4]+16,0xc0008002);rows.append(('unknown-needed-property',frame([bytes(obj),self.c_answer])))
        for label,wire in rows:
            with self.subTest(case=label):
                result,output=reference(self.checked,wire);self.assertEqual(result,INVALID)
                self.assertEqual(output,b'\xa5'*65536)
                self.assertEqual(self.invoke(self.code,wire),(result,output))

    def test_capacity_refusals_are_not_partial_publication(self):
        for cap,workspace in ((4095,WORKSPACE_BYTES),(65536,WORKSPACE_BYTES-1)):
            with self.subTest(capacity=cap,workspace=workspace):
                self.assertEqual(self.invoke(self.code,self.basic_wire,capacity=cap,workspace=workspace),(NO_SPACE,b'\xa5'*cap))

    def test_standalone_filter_no_Python_linker_and_real_EINTR(self):
        before=self.executable.read_bytes()
        for trace,interrupt in ((False,False),(True,False),(True,True)):
            command=[str(self.executable)]
            path=self.folder/('trace-'+str(interrupt))
            if trace:
                options=['-e','inject=read:error=EINTR:when=1','-e','inject=write:error=EINTR:when=1'] if interrupt else []
                command=['/usr/bin/strace','-qq','-o',str(path),*options,*command]
            r=subprocess.run(command,input=self.basic_wire,capture_output=True,timeout=5,env={'PATH':'/nonexistent','LANG':'C'})
            self.assertEqual((r.returncode,r.stderr),(0,b''));self.assertEqual(r.stdout,self.reference_output[:self.reference_value])
            if trace:
                import re
                calls=re.findall(rb'^([a-z0-9_]+)\(',path.read_bytes(),re.MULTILINE)
                self.assertEqual(set(calls),{b'execve',b'mmap',b'read',b'write',b'exit'})
                self.assertEqual(calls.count(b'execve'),1)
                if interrupt:self.assertEqual(path.read_bytes().count(b'(INJECTED)'),2)
            self.run_elf(r.stdout,37)
        self.assertEqual(self.executable.read_bytes(),before)
        for command,payload,status in (([str(self.executable),'extra'],b'',64),([str(self.executable)],b'bad',2),([str(self.executable)],b'x'*(8*1024*1024+1),3)):
            r=subprocess.run(command,input=payload,capture_output=True,timeout=5)
            self.assertEqual((r.returncode,r.stdout,r.stderr),(status,b'',b''))

    def test_filter_packer_refuses_invalid_and_short_output_without_publication(self):
        wire=struct.pack('<2Q',FILTER_MAGIC,len(self.image.read_bytes()))+self.image.read_bytes()
        for payload,status,cap in ((b'',INVALID,4096),(b'bad',INVALID,4096),
                (b'\0'+wire[1:],INVALID,65536),(wire+b'\0',INVALID,65536),
                (wire,NO_SPACE,64)):
            with self.subTest(input_bytes=len(payload),capacity=cap):
                expected=reference(self.packer_checked,payload,capacity=cap,workspace=1)
                actual=self.invoke(self.pack_code,payload,capacity=cap,workspace=1)
                self.assertEqual(actual,expected)
                self.assertEqual(actual,(status,b'\xa5'*cap))

    def test_standalone_real_partial_write_terminates_as_IO_failure(self):
        import fcntl,os
        read_fd,write_fd=os.pipe()
        try:
            # Reduce this actual pipe to one page so the 4160-byte ELF cannot
            # fit. No mocked write or product buffer/limit change is involved.
            fcntl.fcntl(write_fd,fcntl.F_SETPIPE_SZ,4096)
            fcntl.fcntl(write_fd,fcntl.F_SETFL,fcntl.fcntl(write_fd,fcntl.F_GETFL)|os.O_NONBLOCK)
            r=subprocess.run([str(self.executable)],input=self.basic_wire,stdout=write_fd,
                stderr=subprocess.PIPE,timeout=5,env={'PATH':'/nonexistent','LANG':'C'})
            os.close(write_fd);write_fd=-1
            parts=[]
            while True:
                part=os.read(read_fd,65536)
                if not part:break
                parts.append(part)
            prefix=b''.join(parts)
            self.assertEqual((r.returncode,r.stderr),(4,b''))
            self.assertGreater(len(prefix),0);self.assertLess(len(prefix),self.reference_value)
            self.assertEqual(prefix,self.reference_output[:len(prefix)])
        finally:
            os.close(read_fd)
            if write_fd!=-1:os.close(write_fd)

    @staticmethod
    def symbol_record(obj, name):
        rows = sections(obj)
        symtab = next(h for _, h in rows if h[1] == 2)
        strings = rows[symtab[6]][1]
        for at in range(symtab[4], symtab[4] + symtab[5], 24):
            offset = struct.unpack_from('<I', obj, at)[0]
            start = strings[4] + offset
            if obj[start:obj.index(b'\0', start)] == name:
                return at
        raise AssertionError('missing fixture symbol: ' + repr(name))

    def common_object(self, label, size=16, alignment=8, kind=1, symbol='shared'):
        source = self.folder / (label + '.S')
        source.write_text(f'.comm {symbol},{size},{alignment}\n.section .note.GNU-stack,"",@progbits\n')
        output = source.with_suffix('.o')
        subprocess.run(['cc', '-c', str(source), '-o', str(output)], check=True, capture_output=True)
        raw = bytearray(output.read_bytes())
        at = self.symbol_record(raw, symbol.encode('ascii'))
        self.assertEqual(struct.unpack_from('<H', raw, at + 6)[0], 0xfff2)
        raw[at + 4] = 0x10 | kind
        return bytes(raw)

    def foreign_common_control(self, objects, expected):
        # GNU ld is an independent semantic control, never a product fallback.
        type(self).serial += 1
        prefix = f'common-foreign-{self.serial}'
        paths = []
        for index, obj in enumerate(objects):
            path = self.folder / f'{prefix}-{index}.o'
            path.write_bytes(obj)
            paths.append(str(path))
        output = self.folder / prefix
        subprocess.run(['ld', '-e', '_start', str(self.folder / 'start.o'), *paths,
                        '-o', str(output)], check=True, capture_output=True)
        result = subprocess.run([str(output)], capture_output=True, timeout=2)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (expected, b'', b''))

    def test_common_merges_size_and_alignment_with_zero_storage_and_real_relocations(self):
        caller = self.c_object('common-caller', '''
            extern unsigned char shared[97];
            unsigned char *last = shared + 96;
            int entry(void) {
                if (((unsigned long long)shared & 63) || last != shared + 96) return 91;
                for (int i = 0; i < 97; ++i) if (shared[i]) return 92;
                shared[0] = 20; *last = 17;
                return shared[0] + shared[96];
            }''')
        small = self.common_object('common-small', 9, 64)
        large = self.common_object('common-large', 97, 8)
        for first, second in ((small, large), (large, small)):
            with self.subTest(first_size=struct.unpack_from('<Q', first, self.symbol_record(first, b'shared') + 16)[0]):
                objects = [caller, first, second]
                self.foreign_common_control(objects, 37)
                raw = self.linked(objects, 37).read_bytes()
                data, data_bytes = struct.unpack_from('<Q', raw, 128)[0], struct.unpack_from('<Q', raw, 152)[0]
                common = struct.unpack_from('<Q', raw, data)[0] - 96 - 0x400000
                self.assertEqual(common % 64, 0)
                self.assertGreaterEqual(common, data)
                self.assertLessEqual(common + 97, data + data_bytes)
                self.assertEqual(raw[common:common + 97], b'\0' * 97)
        caller = self.c_object('common-multiple-caller', '''
            extern unsigned char alpha[17], beta[41];
            unsigned char initialized[3] = {7, 8, 9};
            unsigned char zeros[7];
            unsigned char *alpha_last = alpha + 16, *beta_last = beta + 40;
            unsigned char *zeros_last = zeros + 6, *initialized_last = initialized + 2;
            int entry(void) {
                if (((unsigned long long)alpha & 63) || ((unsigned long long)beta & 15)) return 90;
                for (int i = 0; i < 17; ++i) if (alpha[i]) return 91;
                for (int i = 0; i < 41; ++i) if (beta[i]) return 92;
                for (int i = 0; i < 7; ++i) if (zeros[i]) return 93;
                alpha[0] = 5; *alpha_last = 11; beta[0] = 7; *beta_last = 14;
                zeros[3] = 1;
                if (initialized[0] != 7 || initialized[1] != 8 || initialized[2] != 9) return 94;
                return alpha[0] + alpha[16] + beta[0] + beta[40];
            }''')
        alpha = self.common_object('common-alpha', 17, 64, symbol='alpha')
        beta = self.common_object('common-beta', 41, 16, symbol='beta')
        for definitions in ((alpha, beta), (beta, alpha)):
            objects = [caller, *definitions]
            self.foreign_common_control(objects, 37)
            raw = self.linked(objects, 37).read_bytes()
            data, data_bytes = struct.unpack_from('<Q', raw, 128)[0], struct.unpack_from('<Q', raw, 152)[0]
            intervals = []
            for name, size, alignment in ((b'alpha', 17, 64), (b'beta', 41, 16),
                                           (b'zeros', 7, 1), (b'initialized', 3, 1)):
                alias = self.symbol_record(caller, name + b'_last')
                pointer_offset = struct.unpack_from('<Q', caller, alias + 8)[0]
                common = struct.unpack_from('<Q', raw, data + pointer_offset)[0] - (size-1) - 0x400000
                self.assertEqual(common % alignment, 0)
                self.assertGreaterEqual(common, data)
                self.assertLessEqual(common + size, data + data_bytes)
                expected = b'\x07\x08\x09' if name == b'initialized' else b'\0' * size
                self.assertEqual(raw[common:common + size], expected)
                intervals.append((common, common + size))
            intervals.sort()
            for left, right in zip(intervals, intervals[1:]):
                self.assertLessEqual(left[1], right[0])

    def test_common_precedence_is_strong_then_common_then_weak_in_every_order(self):
        from itertools import permutations
        caller = self.c_object('common-value-caller', 'extern unsigned long long shared; int entry(void){return shared;}')
        weak = self.c_object('common-weak', '__attribute__((weak)) unsigned long long shared=88;')
        strong = self.c_object('common-strong', 'unsigned long long shared=37;')
        common = self.common_object('common-zero')
        for pair in ((common, weak), (weak, common)):
            objects = [caller, *pair]
            self.foreign_common_control(objects, 0)
            self.linked(objects, 0)
        # Larger than this caller's output capacity: a selected strong symbol
        # must suppress the common allocation, including a later definition.
        large = self.common_object('common-overridden', 1 << 20, 64)
        for definitions in permutations((large, weak, strong)):
            objects = [caller, *definitions]
            self.foreign_common_control(objects, 37)
            self.linked(objects, 37)
        wire = frame([caller, strong, common, strong])
        self.assertEqual(reference(self.checked, wire), (INVALID, b'\xa5' * 65536))
        self.assertEqual(self.invoke(self.code, wire), (INVALID, b'\xa5' * 65536))

    def test_common_data_types_zero_size_and_maximum_alignment(self):
        caller = self.c_object('common-type-caller', 'extern unsigned char shared[]; int entry(void){return shared[0]+37;}')
        for kind in (0, 1, 5):
            with self.subTest(kind=kind):
                objects = [caller, self.common_object(f'common-type-{kind}', 1, 1, kind)]
                self.foreign_common_control(objects, 37)
                self.linked(objects, 37)
        address = self.c_object('common-address-caller', 'extern unsigned char shared[]; int entry(void){return ((unsigned long long)shared & 4095)?91:37;}')
        objects = [address, self.common_object('common-empty', 0, 4096)]
        self.foreign_common_control(objects, 37)
        self.linked(objects, 37)

    def test_common_invalid_metadata_and_relocations_leave_output_unchanged(self):
        caller = self.c_object('common-negative-caller', 'extern unsigned char shared[]; unsigned char *last=shared+3; int entry(void){return *last;}')
        common = self.common_object('common-negative')
        at = self.symbol_record(common, b'shared')
        rows = []
        for label, offset, fmt, value in (
                ('zero-alignment', 8, 'Q', 0), ('non-power-alignment', 8, 'Q', 3),
                ('over-alignment', 8, 'Q', 8192), ('alignment-overflow', 8, 'Q', 2**64-1),
                ('weak-common', 4, 'B', 0x21), ('local-common', 4, 'B', 0x01),
                ('function-common', 4, 'B', 0x12), ('section-common', 4, 'B', 0x13),
                ('file-common', 4, 'B', 0x14), ('tls-common', 4, 'B', 0x16),
                ('target-type-common', 4, 'B', 0x1a), ('reserved-visibility', 5, 'B', 4),
                ('nameless-common', 0, 'I', 0)):
            raw = bytearray(common)
            struct.pack_into('<' + fmt, raw, at + offset, value)
            rows.append((label, frame([caller, bytes(raw)])))
        for section in (0, 1, 0xfff1):
            raw = bytearray(common)
            raw[at + 4] = 0x15
            struct.pack_into('<H', raw, at + 6, section)
            rows.append((f'STT_COMMON-without-SHN_COMMON-{section}', frame([caller, bytes(raw)])))
        symtab = next(h for _, h in sections(caller) if h[1] == 2)
        shared_index = (self.symbol_record(caller, b'shared') - symtab[4]) // 24
        relocation = next(at for _, h in sections(caller) if h[1] == 4
                          for at in range(h[4], h[4] + h[5], 24)
                          if struct.unpack_from('<I', caller, at + 12)[0] == shared_index)
        for label, kind, addend in (('unknown-relocation', 42, 0),
                                    ('unsigned-overflow', 10, 1 << 32),
                                    ('signed-overflow', 11, 1 << 62)):
            raw = bytearray(caller)
            struct.pack_into('<I', raw, relocation + 8, kind)
            struct.pack_into('<Q', raw, relocation + 16, addend)
            rows.append((label, frame([bytes(raw), common])))
        rows.append(('common-is-not-function-entry', frame([caller, common], b'shared')))
        for label, wire in rows:
            with self.subTest(case=label):
                self.assertEqual(reference(self.checked, wire), (INVALID, b'\xa5' * 65536))
                self.assertEqual(self.invoke(self.code, wire), (INVALID, b'\xa5' * 65536))

    def test_common_storage_and_capacity_bounds_do_not_publish_partial_output(self):
        caller = self.c_object('common-capacity-caller', 'int entry(void){return 37;}')
        common = self.common_object('common-capacity', 16, 64)
        wire = frame([caller, common])
        result, output = self.invoke(self.code, wire)
        self.assertLess(result, 65536)
        for capacity, workspace in ((result-1, WORKSPACE_BYTES), (65536, WORKSPACE_BYTES-1)):
            with self.subTest(capacity=capacity, workspace=workspace):
                expected = (NO_SPACE, b'\xa5' * capacity)
                self.assertEqual(reference(self.checked, wire, capacity, workspace), expected)
                self.assertEqual(self.invoke(self.code, wire, capacity, workspace), expected)
        self.assertEqual(self.invoke(self.code, wire, result), (result, output[:result]))
        at = self.symbol_record(common, b'shared')
        # The last byte of the unchanged application output limit is usable;
        # the next byte is not. There is no writable input section in caller.
        raw = bytearray(common)
        struct.pack_into('<Q', raw, at + 16, (8 << 20) - 4096)
        full = frame([caller, bytes(raw)])
        expected = reference(self.checked, full, 8 << 20)
        self.assertEqual(expected[0], 8 << 20)
        self.assertEqual(expected[1][4096:], b'\0' * ((8 << 20) - 4096))
        self.assertEqual(self.invoke(self.code, full, 8 << 20), expected)
        struct.pack_into('<Q', raw, at + 16, (8 << 20) - 4096 + 1)
        overflow = frame([caller, bytes(raw)])
        self.assertEqual(reference(self.checked, overflow), (NO_SPACE, b'\xa5' * 65536))
        self.assertEqual(self.invoke(self.code, overflow), (NO_SPACE, b'\xa5' * 65536))
        for size in ((8 << 20), 2**64-1):
            raw = bytearray(common)
            struct.pack_into('<Q', raw, at + 16, size)
            wire = frame([caller, bytes(raw)])
            self.assertEqual(reference(self.checked, wire), (NO_SPACE, b'\xa5' * 65536))
            self.assertEqual(self.invoke(self.code, wire), (NO_SPACE, b'\xa5' * 65536))
