"""Finite source/Core controls for the two explicit input diagnostic domains."""
from __future__ import annotations
import ast
import copy
import gzip
import hashlib
import json
import os
from pathlib import Path
import struct
import unittest

HERE=Path(__file__).resolve().parent
ROOT=Path(os.environ['ROLE_SOURCE'])
OUT=Path(os.environ['ROLE_OUTPUT'])
LEGACY=('hia_describe','hia_artifact','hia_read','hia_context','hia_inspect',
        'hia_candidate','hia_verify','hia_emit','hia_evaluate','hia_adopt','hia_rollback')

def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
                git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

def wire(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()

def save(name,value):
    raw=(json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
    (OUT/name).write_bytes(raw)

class InputDiagnosticSlotControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import generate_hia_mcp_input_diagnostic as current
        from hepta.hia_agent_assembly import render_assembly,assemble_program
        cls.current=current;cls.render=staticmethod(render_assembly);cls.assemble=staticmethod(assemble_program)
        path=HERE/'input-diagnostic-slot-v1/before/tools/generate_hia_mcp_input_diagnostic.py'
        raw=path.read_bytes()
        assert pin(raw)['git_blob']=='81a877dfc9ea797c6a60d759990299e63f60a0ed'
        assert pin(Path(current.__file__).read_bytes())['git_blob']=='70e7c4000e3aa034d104d9493b80f046f4ee7f55'
        ns={'__name__':'retained_input_diagnostic_author','__file__':str(ROOT/'tools/generate_hia_mcp_input_diagnostic.py')}
        exec(compile(raw,str(path),'exec'),ns)
        cls.old=ns
        previous=HERE/'input-diagnostic-paired-seed-v1/before/tools/generate_hia_mcp_input_diagnostic.py'
        previous_raw=previous.read_bytes()
        assert pin(previous_raw)['git_blob']=='1069abfb656c5a83ab2b7680b082d0e15a6b3181'
        prior={'__name__':'unpaired_input_diagnostic_author','__file__':str(ROOT/'tools/generate_hia_mcp_input_diagnostic.py')}
        exec(compile(previous_raw,str(previous),'exec'),prior)
        cls.unpaired=prior
        cls.catalogues={
            'old-c703':(HERE/'mcp-role-closure-v1/inputs/retained_native.json').read_bytes(),
            'old-extended':(HERE/'mcp-role-closure-v1/inputs/retained_extended.json').read_bytes(),
            'slot-c703':(ROOT/'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes(),
            'slot-extended':(HERE/'artifacts/generation-v4-extended/members/original/outputs/docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes(),
        }
        cls.generated={};cls.programs={};cls.calls=[]

    @classmethod
    def make(cls,label):
        if label in cls.programs:return
        raw=cls.catalogues[label]
        source=cls.current.source_program(raw)
        doc=cls.current.document(source,'mcp_input_diagnostic')
        result=cls.render(doc).encode()
        functions=doc['functions']
        counts=dict(functions=len(functions),blocks=sum(len(f['blocks']) for f in functions),
            operations=sum(len(b['ops']) for f in functions for b in f['blocks']),
            max_ssa=max(len(f['params'])+sum(len(b['params'])+sum(len(o['out']) for o in b['ops']) for b in f['blocks']) for f in functions))
        cls.generated[label]=dict(catalogue=pin(raw),source=pin(source.encode()),hia=pin(result),
            table_bytes=len(cls.current.Tables(raw).data),schema_rules=len(cls.current.Tables(raw).rules),counts=counts)
        (OUT/(label+'.hepta.gz')).write_bytes(gzip.compress(result,mtime=0))
        cls.programs[label]=cls.assemble(result)

    @classmethod
    def tearDownClass(cls):
        save('GENERATED.json',cls.generated)
        save('VM.json',dict(calls=cls.calls,native_execution=False,installed_worker_qualification=False))

    def test_complete_legacy_bytes_and_closed_ordered_domains(self):
        for label in ('old-c703','old-extended'):
            raw=self.catalogues[label]
            previous=self.old['source_program'](raw)
            source=self.current.source_program(raw)
            self.assertEqual(source,previous,label)
            old_hia=self.render(self.current.document(previous,'mcp_input_diagnostic')).encode()
            self.make(label)
            new_hia=gzip.decompress((OUT/(label+'.hepta.gz')).read_bytes())
            self.assertEqual(new_hia,old_hia,label)
            self.generated[label]['complete_original_source_and_hia_equal']=True
            if label=='old-c703':
                prior=json.loads((HERE/'normal-catalog-derivatives-v1/PREIMAGES.json').read_bytes())
                row,=(r for r in prior if r['path']=='examples/hia_bootstrap/mcp_input_diagnostic.hepta')
                retained=gzip.decompress((HERE/'normal-catalog-derivatives-v1'/row['retained']).read_bytes())
                self.assertEqual(pin(retained)['git_blob'],row['git_blob'])
                self.assertEqual(new_hia,retained)
        base=json.loads(self.catalogues['slot-c703'])
        mutations=[]
        for change in ('missing','duplicate','reordered','renamed','extra','inserted'):
            value=copy.deepcopy(base)
            if change=='missing':value['tools'].pop(0)
            elif change=='duplicate':value['tools'][-1]=copy.deepcopy(value['tools'][0])
            elif change=='reordered':value['tools'][0],value['tools'][1]=value['tools'][1],value['tools'][0]
            elif change=='renamed':value['tools'][-1]['name']='hia_unknown'
            elif change=='extra':value['tools'].append(copy.deepcopy(value['tools'][-1]))
            elif change=='inserted':value['tools'].insert(0,value['tools'].pop())
            with self.assertRaisesRegex(ValueError,'reviewed eleven or slot'):self.current.Tables(wire(value))
            mutations.append(change)
        save('CLOSED_DOMAINS.json',dict(rejected=mutations,legacy_tool_names=LEGACY,current_tool_names=(*LEGACY,'hia_slot_status')))

    def test_both_current_complete_documents_keep_original_capacity(self):
        for label in ('slot-c703','slot-extended'):
            self.make(label);row=self.generated[label];c=row['counts']
            self.assertLessEqual(c['functions'],128)
            self.assertLessEqual(c['blocks'],1536)
            self.assertLessEqual(c['operations'],8192)
            self.assertLessEqual(c['max_ssa'],2047)
            self.assertLessEqual(row['hia']['bytes'],1048576)
            self.assertLessEqual(row['table_bytes'],65000)
            self.assertEqual(self.current.Tables(self.catalogues[label]).tool_count,12)
        self.compare_actual_seed_banks()

    def compare_actual_seed_banks(self):
        from hepta.hia_program_runtime import _Machine,_Owner,_View,HIAProgramTrap
        class TraceMachine(_Machine):
            def __init__(self,*args,**kwargs):
                super().__init__(*args,**kwargs);self.stores=[]
            def operation(self,ins,env,depth):
                if ins['op']=='buffer.store.u64.le':
                    args=[env[name] for name in ins['args']]
                    self.stores.append([args[1],args[2]])
                return super().operation(ins,env,depth)
        records=[];traces=[]
        for label in ('slot-c703','slot-extended'):
            raw=self.catalogues[label]
            old=self.unpaired['Tables'](raw);new=self.current.Tables(raw)
            self.assertEqual(old.data,new.data,label)
            built=[]
            for table in (old,new):
                source=table.source()+'\ndef database(w:mutbuf) -> u64:\n    return 0\n'
                names={n.name:'f'+str(i) for i,n in enumerate(ast.parse(source).body)}
                doc=self.current.document(source,'input_diagnostic_seed_bank')
                built.append((self.assemble(self.render(doc)),names))
            stores=[(at,int.from_bytes(old.data[at:at+8],'little'))
                    for at in range(0,len(old.data),8) if any(old.data[at:at+8])]
            cases=[('initialize',65536,0)]
            for bank,start in enumerate(range(0,len(stores),256)):
                rows=stores[start:start+256];name='table_'+str(bank)
                cases.extend([(name,65536,0),(name,65568,32)])
                first=next((at for (at,_),(nxt,_) in zip(rows,rows[1:]) if nxt==at+8),None)
                if first is not None:
                    cases.extend((name,first+delta,0) for delta in (7,8,15,16))
            for name,extent,base in cases:
                observations=[]
                for program,names in built:
                    work=bytearray(b'\xa5'*extent)
                    machine=TraceMachine(program,10000000,1<<20,None,128)
                    args=[_View(_Owner(-9,work),True)]
                    if name!='initialize':args.append(base)
                    try:result=machine.invoke(machine.functions[names[name]],args);fault=None
                    except HIAProgramTrap as e:result=None;fault=dict(code=e.code,message=str(e))
                    observations.append((result,fault,bytes(work),machine.stores))
                self.assertEqual(observations[0],observations[1],(label,name,extent,base))
                result,fault,work,accesses=observations[0]
                traces.append(dict(profile=label,function=name,extent=extent,base=base,stores=accesses))
                records.append(dict(profile=label,function=name,extent=extent,base=base,
                    result=result,fault=fault,buffer=pin(work),store_attempts=len(accesses),
                    store_trace=pin(wire(accesses)),complete_old_new_return_fault_buffer_and_store_trace_equal=True))
        save('SEED_PAIRS.json',dict(pairs=records,scope='complete ordered atomic u64 stores and first bounds fault for fixed table banks; no fuel or arbitrary stack equivalence'))
        (OUT/'SEED_TRACES.json.gz').write_bytes(gzip.compress(wire(traces),mtime=0))

    def invoke(self,label,data,role=12,raw_mode=False,bad_pin=False,short_output=False,short_work=False):
        from hepta.hia_program_runtime import _Machine,_Owner,_View
        self.make(label)
        out=bytearray(self.current.OUTPUT_BYTES-int(short_output))
        work=bytearray(self.current.WORKSPACE_BYTES-int(short_work))
        struct.pack_into('<Q',work,0,role|(1<<32 if raw_mode else 0))
        work[8:72]=b'0'*64 if bad_pin else hashlib.sha256(self.catalogues[label]).hexdigest().encode()
        machine=_Machine(self.programs[label],10000000,64<<20,None,128)
        result=machine.invoke(machine.functions['f0'],[
            _View(_Owner(-1,bytearray(data)),False),_View(_Owner(-2,out),True),_View(_Owner(-3,work),True)])[0]
        rendered=bytes(out[:result]) if result<=len(out) else b''
        self.calls.append(dict(profile=label,input=pin(data),role=role,raw_mode=raw_mode,bad_pin=bad_pin,
            short_output=short_output,short_work=short_work,returncode=result,steps=machine.steps,output=pin(rendered)))
        return result,rendered

    def test_actual_slot_diagnostic_and_original_selector_refusals(self):
        from jsonschema import Draft202012Validator
        base=dict(catalog_sha256='a'*64,observation_id='observe-1',target_slot='slot-1')
        schema=json.loads(self.catalogues['slot-c703'])['tools'][-1]['inputSchema']
        cases=[('valid',base),('max-id',dict(base,observation_id='x'*192)),
               ('empty-id',dict(base,observation_id='')),('long-id',dict(base,observation_id='x'*193)),
               ('unicode-id',dict(base,observation_id='Ω')),('missing-id',{k:v for k,v in base.items() if k!='observation_id'}),
               ('extra-field',dict(base,extra=True)),('wrong-type',dict(base,observation_id=0))]
        validator=Draft202012Validator(schema)
        for name,value in cases:
            expected=validator.is_valid(value);code,output=self.invoke('slot-c703',wire(value))
            self.assertEqual(code==0,expected,name)
            if not expected:
                message=json.loads(output)
                self.assertEqual(message['code'],-32602,name)
                self.assertIn('HIA input does not match its advertised contract:',message['message'])
        escaped=wire(base).replace(b'observe-1',b'\\u006fbserve-1')
        self.assertEqual(json.loads(escaped),base)
        self.assertEqual(self.invoke('slot-c703',escaped,raw_mode=True),(0,b''))
        self.assertEqual(self.invoke('slot-extended',wire(base)),(0,b''))
        for label,role,options in [('old-c703',12,{}),('slot-c703',13,{}),('slot-c703',0,{}),
                                  ('slot-c703',(2<<32)|12,{}),('slot-c703',12,{'bad_pin':True}),
                                  ('slot-c703',12,{'short_output':True}),('slot-c703',12,{'short_work':True})]:
            self.assertEqual(self.invoke(label,wire(base),role=role,**options)[0],4294967293)

