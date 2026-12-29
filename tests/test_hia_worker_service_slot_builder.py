"""Source and complete-byte controls for the explicit Service-slot builder.

Inert application byte strings exercise layout checks. No such string is
executed or accepted as a native compilation or an installed Worker.
"""
import copy
from hashlib import sha256
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from tools import build_hia_worker_service_slot as b
from tools import hia_current_worker_producer_prelude as c
from tools.hia_native_adapter_binding import elf_header, read_adapter_binding
from hepta.hia_agent_assembly import assemble_program

ROOT=Path(__file__).resolve().parents[1]

def held_sources():
    return {p:(ROOT/p).read_bytes() for p in (*b.POLICY_INPUTS,*b.ADAPTERS,*b.FLOW_PORTS)}

def source_template(packer, size=489):
    """Independently collect fixed prefix stores from the actual HIA program."""
    limit=size
    functions=assemble_program(packer).as_dict()['functions']
    by_name={fn['name']:fn for fn in functions};stores={}
    def visit(fn,stack):
        if fn['name'] in stack:raise ValueError('recursive source prefix writer')
        constant={}
        for block in fn['blocks']:
            for op in block['ops']:
                if op['op']=='const' and len(op['out'])==1:
                    constant[op['out'][0]['name']]=op['attrs']['value']
                elif op['op']=='call':
                    target=op['attrs'].get('function')
                    if target=='f3' and len(op['args'])==4:
                        _,a,v,n=op['args']
                        if all(x in constant for x in (a,v,n)):
                            at,value,width=(constant[x] for x in (a,v,n))
                            if type(at) is int and type(value) is int and type(width) is int and 0<=at<limit and 1<=width<=8:
                                for i,byte in enumerate(value.to_bytes(8,'little')[:width]):
                                    if at+i in stores and stores[at+i]!=byte:raise ValueError('conflicting fixed prefix store')
                                    stores[at+i]=byte
                    elif target in by_name and len(op['args'])==1 and [p['type'] for p in by_name[target]['params']]==['mutbuf']:
                        visit(by_name[target],(*stack,fn['name']))
                    if set(stores)==set(range(limit)):return
    visit(functions[0],())
    if set(stores)!=set(range(limit)):raise ValueError('incomplete actual packer prefix')
    return bytes(stores[i] for i in range(limit))

def inert_product(name,parts,held):
    spec=b.PRODUCTS[name]
    if 'packer' not in spec:return parts[0]
    if 'adapter' in spec:
        # These controls use the exact fixed adapter bytes embedded by the
        # actual source. The production comparator additionally hashes them.
        binding=read_adapter_binding(held[b.source_path(spec['packer'])],b.adapter_source(spec,held),calls=len(parts))
        declared=source_template(held[b.source_path(spec['packer'])],176+binding[1])
        if declared[:176]!=elf_header():raise ValueError('source-declared ELF header differs')
        code=declared[176:]
        if len(code)!=binding[1] or sha256(code).digest()!=binding[0]:raise ValueError('source-declared adapter differs')
        prefix=elf_header()+code;holes=[176+h for h in binding[2]]
    else:
        prefix,hole=b.filter_layout(spec);holes=[hole]
    out=bytearray(prefix+b''.join(parts));struct.pack_into('<2Q',out,96,len(out),len(out))
    cursor=0
    for hole,raw in zip(holes,parts,strict=True):
        struct.pack_into('<i',out,hole,len(prefix)+cursor-hole-4);cursor+=len(raw)
    return bytes(out)

class ServiceBuilderControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.held=held_sources()
        cls.before={p:sha256(raw).hexdigest() for p,raw in cls.held.items()}
    @classmethod
    def tearDownClass(cls):
        if {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in cls.before}!=cls.before:
            raise AssertionError('complete actual source changed')
    def test_closed_eleven_products_and_flat_entry(self):
        self.assertEqual(len(b.PRODUCTS),11)
        self.assertEqual(list(b.PRODUCTS)[4],'service-slot-lease-entry.image.bin')
        self.assertEqual(sum('packer' in s for s in b.PRODUCTS.values()),10)
        self.assertEqual(b.PRODUCTS['service-slot-lease-entry.image.bin']['mode'],0o400)
    def test_complete_twenty_two_hia_and_six_adapters(self):
        self.assertEqual(len(b.POLICY_INPUTS),22);self.assertEqual(len(b.ADAPTERS),6)
        self.assertEqual(len(b.SOURCE_INPUTS),len(set(b.SOURCE_INPUTS)))
        for raw in self.held.values():self.assertIs(type(raw),bytes);self.assertTrue(raw)
    def test_all_actual_hia_sources_parse(self):
        for name in b.POLICY_INPUTS:
            with self.subTest(name=name):self.assertTrue(assemble_program(self.held[name]).as_dict()['functions'])
    def test_exact_original_adapter_bindings(self):
        for spec in b.PRODUCTS.values():
            if 'adapter' in spec:
                result=read_adapter_binding(self.held[b.source_path(spec['packer'])],b.adapter_source(spec,self.held),calls=len(spec['sources']))
                self.assertEqual(len(result[2]),len(spec['sources']))
        self.assertEqual(len(read_adapter_binding(self.held[b.source_path('entry_packer')],
            self.held['tools/hia_service_slot_lease_entry.S'],calls=3)[2]),3)
    def test_changed_actual_adapter_is_rejected(self):
        spec=b.PRODUCTS['hia-service-slot-lease-call']
        with self.assertRaises(ValueError):read_adapter_binding(self.held[b.source_path(spec['packer'])],
            self.held[spec['adapter']]+b'\n',calls=1)
    def test_service_carrier_binds_complete_original_flow_and_both_ports(self):
        spec=b.PRODUCTS['hia-service-slot-lease-worker-carrier'];source=b.adapter_source(spec,self.held)
        self.assertEqual(len(source),63924)
        self.assertEqual(sha256(source).hexdigest(),'f810a3ea0e3f211ac3b5efdbc9c855481eb183ee546c54ffd9dbd5085aa483cf')
        for name in (spec['adapter'],*b.FLOW_PORTS):
            changed={**self.held,name:self.held[name]+b'\n'}
            with self.subTest(name=name),self.assertRaises(ValueError):
                read_adapter_binding(self.held[b.source_path(spec['packer'])],b.adapter_source(spec,changed),calls=1)
    def test_exact_retained_filter_prefixes_match_actual_hia(self):
        for spec in b.PRODUCTS.values():
            if 'filter' in spec:
                prefix,_=b.filter_layout(spec)
                with self.subTest(spec=spec['sources']):self.assertEqual(prefix,source_template(self.held[b.source_path(spec['packer'])]))
    def test_retained_business_bounds_do_not_change_compile_capacity(self):
        self.assertEqual(b.CAPACITY,1<<20);self.assertEqual(c.LIMITS['cpu_seconds'],10)
        self.assertEqual(c.LIMITS['address_bytes'],256<<20)
        self.assertEqual(b.PRODUCTS['hia-service-slot-lease-buffer-filter']['filter'],(8192,8192,0))
        self.assertEqual(b.PRODUCTS['hia-service-slot-lease-install-bind']['filter'],(64<<20,32<<20,2<<20))
    def test_launcher_frame_preserves_two_independent_lengths_and_order(self):
        spec=b.PRODUCTS['hia-service-slot-lease-launcher'];parts=(b'launcher',b'capsule')
        self.assertEqual(b.product_frame(spec,parts),b'HIASLP01'+struct.pack('<2Q',8,7)+b'launchercapsule')
    def test_all_original_frame_magics(self):
        for name,spec in b.PRODUCTS.items():
            if 'packer' in spec:
                parts=tuple(bytes([i+1])*3 for i in range(len(spec['sources'])))
                wire=b.product_frame(spec,parts)
                self.assertEqual(wire[:8],spec['magic']);self.assertEqual(wire[-sum(map(len,parts)):],b''.join(parts))
    def test_unknown_and_copy_modified_specs_are_rejected(self):
        spec=copy.deepcopy(b.PRODUCTS['hia-service-slot-lease-call']);spec['magic']=b'BADMAGIC'
        with self.assertRaises(ValueError):b.product_frame(spec,(b'x',))
        for stem in ('../entry','other',False):
            with self.assertRaises(ValueError):b.source_path(stem)
    def test_empty_wrong_count_and_large_frames_are_rejected(self):
        spec=b.PRODUCTS['hia-service-slot-lease-call']
        for parts in ((),(b'',),(b'x',b'y'),(b'x'*(1<<20),),('x',)):
            with self.subTest(parts_type=type(parts)),self.assertRaises(ValueError):b.product_frame(spec,parts)
    def test_all_eleven_complete_product_checks(self):
        for name,spec in b.PRODUCTS.items():
            parts=tuple((b'not-executable-'+bytes([i+1]))*2 for i in range(len(spec['sources'])))
            binary=inert_product(name,parts,self.held)
            with self.subTest(name=name):self.assertEqual(b.verify_product(name,binary,parts,self.held)['sha256'],sha256(binary).hexdigest())
    def test_full_filter_prefix_and_tail_tampering_are_rejected(self):
        name='hia-service-slot-lease-buffer-filter';parts=(b'inert',);binary=inert_product(name,parts,self.held)
        for at in (17,96,176,337,len(binary)-1):
            altered=bytearray(binary);altered[at]^=1
            with self.subTest(at=at),self.assertRaises(ValueError):b.verify_product(name,bytes(altered),parts,self.held)
        for changed in (binary+b'x',binary[:-1]):
            with self.assertRaises(ValueError):b.verify_product(name,changed,parts,self.held)
    def test_flat_entry_is_exact_original_compile_output(self):
        name='service-slot-lease-entry.image.bin'
        self.assertEqual(b.verify_product(name,b'raw',(b'raw',),self.held)['kind'],'flat-current-B3-entry')
        with self.assertRaises(ValueError):b.verify_product(name,b'bad',(b'raw',),self.held)
    def test_source_declarations_include_real_reader_and_compiler_transport(self):
        for p in (b.DRIVER,'tools/hia_current_worker_service_products.py','tools/qualify_hia_selfhost.py',
                  'tools/hia_selfhost_child.py','tools/hia_native_adapter_binding.py'):
            self.assertIn(p,b.SOURCE_INPUTS)
    def test_admission_failure_cannot_start_native_compile(self):
        with patch.object(c,'canonical_path',side_effect=ValueError('not current')),\
             patch.object(b.products.compiler_api,'compile_stage',side_effect=AssertionError('no dispatch')):
            with self.assertRaisesRegex(ValueError,'not current'):b.build('/unused','/compiler','/cold')

if __name__=='__main__':unittest.main()
