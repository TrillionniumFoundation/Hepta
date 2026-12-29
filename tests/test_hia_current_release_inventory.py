"""Finite full-frame/source controls and actual owned-buffer Core VM calls."""
from __future__ import annotations
import ast
import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import unittest
from tools import generate_hia_current_release_inventory as g

PATHS = ('a/source.hepta', g.CONTRACT, 'z/source.py')

def rows(paths=PATHS):
    return [(p, sha256(p.encode()).digest()) for p in paths]

def pins(items):
    return b'HIASPI01' + struct.pack('<Q', len(items)) + b''.join(
        struct.pack('<Q', len(p.encode())) + d + p.encode() for p,d in items)

def frame(items, cold=b'{"original":"cold"}', support=None):
    if support is None:
        selected=dict(rows());selected.update(dict(items))
        support=json.dumps({'original':'support','source_identity':{'files':{
            p:selected[p].hex() for p in PATHS if p!=g.CONTRACT}}},sort_keys=True).encode()
    wire=pins(items)
    return b'HIACLD01'+struct.pack('<3Q',len(cold),len(wire),len(support))+bytes(range(32))+cold+wire+support

def expected(raw, selected):
    cold,old,contract=struct.unpack_from('<3Q',raw,8); wire=pins(selected)
    assert len(raw)==64+cold+old+contract
    return raw[:16]+struct.pack('<Q',len(wire))+raw[24:64+cold]+wire+raw[64+cold+old:]

def source_run(raw, paths=PATHS, output_size=None, phase=1, mode=1):
    def store(b,at,value):
        if not 0<=at<len(b) or not 0<=value<=255: raise IndexError('checked byte store')
        b[at]=value
    def load_word(b,at):
        if not 0<=at<=len(b)-8: raise IndexError('checked word load')
        return struct.unpack_from('<Q',b,at)[0]
    def store_word(b,at,value):
        if not 0<=at<=len(b)-8: raise IndexError('checked word store')
        struct.pack_into('<Q',b,at,value)
    ns=dict(readbuf=bytes,mutbuf=bytearray,u64=int,u32=int,length=len,
            byte=lambda b,at:b[at],store=store,load_word=load_word,word_load=load_word,store_word=store_word,
            choose=lambda condition,left,right:left if condition else right)
    exec(compile(g.source_program(paths),'<actual-projector-source>','exec'),ns)
    work=bytearray(g.WORK_BYTES);struct.pack_into('<Q',work,0,phase);struct.pack_into('<Q',work,16,mode)
    out=bytearray([205])*(max(33554432,len(raw))+16 if output_size is None else output_size)
    code=ns['entry'](raw,out,work); size=struct.unpack_from('<Q',work,88)[0]
    return code,bytes(out[:size]),bytes(out[-16:]),work

class PathDomainControls(unittest.TestCase):
    def test_complete_support_and_original_path_table(self):
        value={'source_identity':{'files':{p:d.hex() for p,d in rows() if p!=g.CONTRACT}}}
        self.assertEqual(g.support_paths(json.dumps(value).encode()),PATHS)
        self.assertEqual(g.path_table(PATHS),b''.join(struct.pack('<Q',len(p))+p.encode() for p in PATHS))

    def test_explicit_sorted_unique_complete_tuple(self):
        for value in (list(PATHS),(),('a',),tuple(reversed(PATHS)),(PATHS[0],*PATHS)):
            with self.subTest(value=value),self.assertRaises(ValueError):g.checked_paths(value)

    def test_all_relative_path_constraints(self):
        for path in ('/a','a//b','a/../b','a/./b','.git/a','a/"b','a\\b','a b','é','x'*4096):
            with self.subTest(path=path),self.assertRaises(ValueError):
                g.checked_paths(tuple(sorted((path,g.CONTRACT))))

    def test_strict_support_objects_and_source_hashes(self):
        for raw in (b'[]',b'{"source_identity":NaN}',b'{"source_identity":{"files":{},"files":{}}}'):
            with self.subTest(raw=raw),self.assertRaises(ValueError):g.support_paths(raw)
        for files in ({'a':'f'*63},{'a':'A'*64},{g.CONTRACT:'0'*64},{'a':True}):
            with self.subTest(files=files),self.assertRaises(ValueError):
                g.support_paths(json.dumps({'source_identity':{'files':files}}).encode())

    def test_original_count_and_byte_bounds(self):
        accepted=tuple(sorted((g.CONTRACT,*(f'x/{i:04d}' for i in range(4095)))))
        self.assertEqual(g.checked_paths(accepted),accepted)
        for paths in (tuple(sorted((*accepted,'z/4096'))),
                      tuple(sorted((g.CONTRACT,*(f'x/{i:04d}/'+'a'*4000 for i in range(300)))))):
            with self.subTest(count=len(paths)),self.assertRaises(ValueError):g.checked_paths(paths)

    def test_compact_policy_constants_bind_whole_domain(self):
        source=g.source_program(PATHS)
        self.assertIn('selected != 3',source)
        self.assertLess(len(source),100000)
        for index,value in enumerate(sha256(g.path_table(PATHS)).digest()):
            self.assertIn(f'store(w, {1008192+index}, {value})',source)

class FullFrameSourceControls(unittest.TestCase):
    def reject(self,raw):
        code,result,tail,_=source_run(raw)
        self.assertEqual((code,result),(16,b''));self.assertEqual(tail,bytes([205])*16)

    def test_exact_core_frame_and_output_canary(self):
        raw=frame(rows());code,result,tail,_=source_run(raw)
        self.assertEqual((code,result),(0,raw));self.assertEqual(tail,bytes([205])*16)

    def test_union_subset_copies_every_original_field(self):
        selected=[(p,bytes([i])*32) for i,(p,_) in enumerate(rows())]
        raw=frame(sorted(selected+[('0/dynamic',b'a'*32),('prepared_products/item',b'b'*32),('zz/end',b'c'*32)]))
        self.assertEqual(source_run(raw)[:2],(0,expected(raw,selected)))

    def test_opaque_cold_encodings_and_support_preserved(self):
        for cold in (b'\xef\xbb\xbf{"x":1}','{"x":1}'.encode('utf-16'),b'\x00\xff\x02\x81'):
            with self.subTest(cold=cold):
                support=frame(rows());old_cold,old_inventory,_=struct.unpack_from('<3Q',support,8)
                raw=frame(sorted(rows()+[('extra',bytes(32))]),cold,b' \n'+support[64+old_cold+old_inventory:]+b'\n')
                self.assertEqual(source_run(raw)[1],expected(raw,rows()))

    def test_missing_first_middle_last_core_rows(self):
        for absent in PATHS:
            with self.subTest(absent=absent):
                self.reject(frame(sorted([(p,d) for p,d in rows() if p!=absent]+[('extra',bytes(32))])))

    def test_duplicate_and_unsorted_extra_rows(self):
        self.reject(frame(sorted(rows()+[rows()[1]])))
        self.reject(frame(rows()+[('zz/2',bytes(32)),('zz/1',bytes(32))]))
        self.reject(frame(rows()+[('zz/2',bytes(32)),('zz/2',bytes(32))]))

    def test_invalid_extra_paths_are_checked(self):
        for path in ('a//b','a/../b','.git/config','z bad','z/"bad','zz\\bad','a/'):
            with self.subTest(path=path):self.reject(frame(sorted(rows()+[(path,bytes(32))])))

    def test_outer_and_inventory_eof(self):
        raw=frame(rows());self.reject(raw+b'x');self.reject(raw[:-1])
        cold=struct.unpack_from('<Q',raw,8)[0];changed=bytearray(raw)
        struct.pack_into('<Q',changed,64+cold+8,2);self.reject(bytes(changed))

    def test_header_magnitudes_cannot_wrap(self):
        for at in (8,16,24):
            with self.subTest(at=at):
                changed=bytearray(frame(rows()));struct.pack_into('<Q',changed,at,(1<<64)-1);self.reject(bytes(changed))

    def test_original_inventory_limits_and_magic(self):
        raw=frame(rows());cold=struct.unpack_from('<Q',raw,8)[0]
        for at,value in ((64+cold+8,4097),(16,(1<<20)+1),(64+cold+16,0),(64+cold+16,4096),(64+cold+16,(1<<64)-1)):
            with self.subTest(at=at,value=value):
                changed=bytearray(raw);struct.pack_into('<Q',changed,at,value);self.reject(bytes(changed))
        for at in (0,64+cold):
            changed=bytearray(raw);changed[at]^=1;self.reject(bytes(changed))

    def test_original_output_scratch_extent_required(self):
        raw=frame(rows());code,result,tail,_=source_run(raw,output_size=len(raw)-1)
        self.assertEqual((code,result),(17,b''));self.assertEqual(tail,bytes([205])*16)

    def test_original_filter_entry_protocol(self):
        code,result,_,work=source_run(struct.pack('<2Q',1,5)+b'build',phase=0,mode=0)
        self.assertEqual((code,result,struct.unpack_from('<Q',work,16)[0]),(0,b'',1))
        self.assertEqual(source_run(b'',phase=2,mode=3)[0],3)
        self.assertEqual(source_run(frame(rows()),phase=1,mode=0)[0],16)

    def test_support_missing_duplicate_and_changed_paths_rejected(self):
        data={'source_identity':{'files':{p:d.hex() for p,d in rows() if p!=g.CONTRACT}}}
        for support in (b'{}',b'{"source_identity":{"files":{},"files":{}}}'):
            with self.subTest(support=support):self.reject(frame(rows(),support=support))
        data['source_identity']['files']['a/source.hepta']='0'*64
        self.reject(frame(rows(),support=json.dumps(data).encode()))

    def test_same_count_wrong_domain_rejected_by_fixed_path_digest(self):
        items=sorted([(p,d) for p,d in rows() if p!='z/source.py']+[('y/other.py',b'x'*32)])
        data={'source_identity':{'files':{p:d.hex() for p,d in items if p!=g.CONTRACT}}}
        self.reject(frame(items,support=json.dumps(data).encode()))

def vm_document(base,wire,wanted,expected_code):
    from tools.generate_hia_direct_load_plan import LinkerBuilder
    from tools.generate_hia_selfhost import total_scalar_functions
    helper='''def validate_result(e:readbuf, o:mutbuf, w:mutbuf, code:u32, expected:u32) -> u64:
    if code != expected:
        return 1
    if get(w, 88) != length(e):
        return 2
    i = 0
    while i < length(e):
        if byte(e, i) != byte(o, i):
            return 3
        i = i + 1
    i = length(o) - 16
    while i < length(o):
        if byte(o, i) != 205:
            return 4
        i = i + 1
    return 0
'''
    nodes=ast.parse(g.source_program(PATHS)+'\n'+helper).body
    names={n.name:f'f{i}' for i,n in enumerate(nodes)};names['validate_result']='validate_projector_result'
    signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    builder=LinkerBuilder(nodes[-1],names,signatures,total_scalar_functions(nodes));builder.statements(nodes[-1].body)
    result=copy.deepcopy(base)
    result['functions'].append({'name':'validate_projector_result','params':[builder.param(p) for p in builder.params],
      'returns':[builder.returns],'effects':['read','write','trap'],'entry':'b0','blocks':builder.blocks})
    return append_scalar_adapter(result,wire,wanted,expected_code)

def append_scalar_adapter(result,wire,wanted,expected_code):
    operations=[];serial=0;owners=[];loans=[]
    def op(name,args=(),out=(),**attrs):
        operations.append({'op':name,'args':list(args),'out':[{'name':n,'type':t} for n,t in out],'attrs':attrs})
    def const(value,typ='usize'):
        nonlocal serial
        name='v'+str(serial);serial+=1;op('const',out=[(name,typ)],value=value);return name
    def buffer(label,size,contents=None,fill=None,readonly=False):
        owner,view=label+'_owner',label+'_mut'
        op('buffer.new',[const(size)],[(owner,'buffer')]);owners.append(owner)
        op('borrow.mut',[owner],[(view,'mutbuf')])
        if fill is not None:op('buffer.fill_range',[view,const(0),const(size),const(fill,'u8')])
        if contents is not None:
            for offset in range(0,len(contents),8):
                block=contents[offset:offset+8]
                if len(block)==8:op('buffer.store.u64.le',[view,const(offset),const(int.from_bytes(block,'little'),'u64')])
                else:
                    for j,value in enumerate(block):op('buffer.store',[view,const(offset+j),const(value,'u8')])
        if readonly:
            op('loan.end',[view]);view=label+'_read';op('borrow.read',[owner],[(view,'readbuf')])
        loans.append(view);return view
    s=buffer('input',len(wire),wire,readonly=True)
    o=buffer('output',max(33554432,len(wanted))+16,fill=205)
    w=buffer('work',g.WORK_BYTES)
    for offset in (0,16):op('buffer.store.u64.le',[w,const(offset),const(1,'u64')])
    e=buffer('expected',len(wanted),wanted,readonly=True)
    op('call',[s,o,w],[('policy_code','u32')],function='f0')
    op('call',[e,o,w,'policy_code',const(expected_code,'u32')],[('answer','u64')],function='validate_projector_result')
    for loan in loans:op('loan.end',[loan])
    for owner in owners:op('owner.drop',[owner])
    result['functions'].append({'name':'exercise_projector','params':[],'returns':['u64'],
      'effects':['alloc','read','write','trap'],'entry':'b0','blocks':[{'id':'b0','params':[],
      'ops':operations,'term':{'op':'ret','values':['answer']}}]})
    result['exports']=['exercise_projector'];return result

class ActualCoreVMControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from hepta.hia_agent_assembly import assemble_program,render_assembly
        cls.base=g.document(PATHS);cls.source=render_assembly(cls.base).encode()
        cls.canonical=assemble_program(cls.source)

    def observe(self,raw,wanted,code=0):
        from hepta.hia_program_runtime import execute_program
        actual=execute_program(vm_document(self.base,raw,wanted,code),'exercise_projector',[],
          max_steps=10_000_000,max_heap_bytes=64<<20)
        self.assertEqual(actual['status'],'returned');self.assertEqual(actual['result'],0)
        if os.environ.get('PROJECTOR_CONTROL_OUTPUT'):
            value={'schema':'hepta.audit.current-inventory-projector-vm-control.v1','method':self.id(),
              'actual_vm':actual,'input_bytes':len(raw),'input_sha256':sha256(raw).hexdigest(),
              'expected_bytes':len(wanted),'expected_sha256':sha256(wanted).hexdigest(),
              'policy_status':code,'product_native_calls':0}
            path=Path(os.environ['PROJECTOR_CONTROL_OUTPUT'])/(self._testMethodName+'.json')
            with path.open('x') as target:json.dump(value,target,sort_keys=True,indent=2);target.write('\n')

    def test_actual_vm_complete_identity(self):
        raw=frame(rows());self.observe(raw,raw)

    def test_actual_vm_full_union_projection(self):
        raw=frame(sorted(rows()+[('extra',bytes(32)),('prepared_products/fresh',b'p'*32)]))
        self.observe(raw,expected(raw,rows()))

    def test_actual_vm_missing_core_rejected(self):
        self.observe(frame(sorted(rows()[1:]+[('extra',bytes(32))])),b'',16)

    def test_actual_vm_duplicate_core_rejected(self):
        self.observe(frame(sorted(rows()+[rows()[1]])),b'',16)

    def test_actual_vm_unsorted_extra_suffix_rejected(self):
        self.observe(frame(rows()+[('zz/2',bytes(32)),('zz/1',bytes(32))]),b'',16)

    def test_actual_vm_truncated_frame_rejected(self):
        self.observe(frame(rows())[:-1],b'',16)

    def test_actual_vm_reserved_git_component_rejected(self):
        self.observe(frame(sorted(rows()+[('nested/.git/config',bytes(32))])),b'',16)

    def test_actual_hia_roundtrip_and_original_compiler_bounds(self):
        from hepta.hia_agent_assembly import render_assembly
        self.assertEqual(render_assembly(self.canonical).encode(),self.source)
        self.assertEqual(g.generate(PATHS),self.source)
        self.assertLessEqual(len(self.base['functions']),128)
        self.assertLessEqual(sum(len(f['blocks']) for f in self.base['functions']),1536)
        self.assertLessEqual(sum(len(b['ops']) for f in self.base['functions'] for b in f['blocks']),8192)
        self.assertLessEqual(len(self.source),1<<20)

    def test_actual_observed_core_domain_generates_with_same_bounds(self):
        from tools import hia_selfhost_contract as contract
        from hepta.hia_agent_assembly import assemble_program
        paths=g.checked_paths(tuple(sorted((*contract._source_paths(contract.ROOT),g.CONTRACT))))
        raw=g.generate(paths);program=assemble_program(raw)
        self.assertEqual(g.support_paths((contract.ROOT/g.CONTRACT).read_bytes()),paths)
        self.assertLessEqual(len(raw),1<<20)
        if os.environ.get('PROJECTOR_CONTROL_OUTPUT'):
            out=Path(os.environ['PROJECTOR_CONTROL_OUTPUT'])
            with (out/'OBSERVED_DBE_DOMAIN.hepta').open('xb') as target:target.write(raw)
            with (out/'OBSERVED_DBE_DOMAIN.json').open('x') as target:
                json.dump({'observed_core_root':str(contract.ROOT),'count':len(paths),
                  'path_set_sha256':sha256(g.path_table(paths)).hexdigest(),'source_bytes':len(raw),
                  'source_sha256':sha256(raw).hexdigest(),'canonical_sha256':sha256(program.canonical_bytes).hexdigest(),
                  'final_candidate_domain':False,'native_calls':0},target,sort_keys=True,indent=2)

class CurrentColdCompatibilityControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import generate_hia_source_release_cold_admit as cold
        from tools import hia_selfhost_contract as contract
        from hepta.hia_agent_assembly import assemble_program
        cls.cold=cold;cls.root=contract.ROOT
        cls.raw,cls.record=cold.render(contract.ROOT)
        cls.program=assemble_program(cls.raw).as_dict()
        cls.get_name='f'+str([n.name for n in ast.parse(cold.SOURCE).body].index('get'))
        if os.environ.get('PROJECTOR_CONTROL_OUTPUT'):
            out=Path(os.environ['PROJECTOR_CONTROL_OUTPUT'])
            with (out/'CURRENT_COLD_RENDER.hepta').open('xb') as target:target.write(cls.raw.encode())
            with (out/'CURRENT_COLD_RECORD.json').open('x') as target:
                json.dump(cls.record,target,sort_keys=True,indent=2);target.write('\n')

    def test_exact_original_inverse_and_all_relocation_spellings(self):
        raw=Path(self.cold.__file__).read_bytes();text=raw.decode()
        self.assertEqual(text.count('return load_word(w, at)'),1)
        self.assertEqual(text.count("('byte', 'store', 'word_load', 'load_word')"),2)
        original=text.replace('return load_word(w, at)','return word_load(w, at)',1)
        original=original.replace("('byte', 'store', 'word_load', 'load_word')","('byte', 'store', 'word_load')")
        self.assertEqual(len(original.encode()),48168)
        self.assertEqual(sha256(original.encode()).hexdigest(),'565d2d4206c10b1259b7ec0d967af9cddf4ee072aa5cd03b2206e1b9f49bf349')

    def test_actual_render_keeps_full_current_domain_and_original_limits(self):
        self.assertEqual(self.record['source_count'],len(g.support_paths((self.root/g.CONTRACT).read_bytes())))
        self.assertEqual(self.record['source_bytes'],len(self.raw.encode()))
        self.assertLessEqual(len(self.raw.encode()),1<<20)
        self.assertLessEqual(self.record['functions'],128)
        self.assertLessEqual(self.record['blocks'],1536)
        self.assertLessEqual(self.record['instructions'],8192)

    def test_actual_rendered_get_uses_current_word_operation_and_traps(self):
        from hepta.hia_program_runtime import execute_program,HIAProgramTrap
        def build(size):
            doc=copy.deepcopy(self.program);ops=[]
            def op(name,args=(),out=(),**attrs):
                ops.append({'op':name,'args':list(args),'out':[{'name':n,'type':t} for n,t in out],'attrs':attrs})
            op('const',out=[('extent','usize')],value=size)
            op('buffer.new',['extent'],[('owner','buffer')]);op('borrow.mut',['owner'],[('view','mutbuf')])
            for i,value in enumerate(bytes.fromhex('efcdab8967452301')[:size]):
                op('const',out=[('at'+str(i),'usize')],value=i);op('const',out=[('byte'+str(i),'u8')],value=value)
                op('buffer.store',['view','at'+str(i),'byte'+str(i)])
            op('const',out=[('zero','u64')],value=0)
            op('call',['view','zero'],[('result','u64')],function=self.get_name)
            op('loan.end',['view']);op('owner.drop',['owner'])
            doc['functions'].append({'name':'word_control','params':[],'returns':['u64'],
              'effects':['alloc','read','write','trap'],'entry':'b0','blocks':[{'id':'b0','params':[],
              'ops':ops,'term':{'op':'ret','values':['result']}}]});doc['exports']=['word_control'];return doc
        actual=execute_program(build(8),'word_control',[])
        self.assertEqual(actual['result'],0x0123456789abcdef)
        with self.assertRaises(HIAProgramTrap) as caught:execute_program(build(7),'word_control',[])
        self.assertEqual(caught.exception.code,'bounds')
        if os.environ.get('PROJECTOR_CONTROL_OUTPUT'):
            with (Path(os.environ['PROJECTOR_CONTROL_OUTPUT'])/'CURRENT_COLD_GET_VM.json').open('x') as target:
                json.dump({'accepted':actual,'rejected':caught.exception.report,'native_calls':0},target,sort_keys=True,indent=2)

if __name__=='__main__':unittest.main(verbosity=2)
