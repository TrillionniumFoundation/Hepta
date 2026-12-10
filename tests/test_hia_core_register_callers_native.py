"""Exercise both native register-plan callers against their original products."""
from __future__ import annotations
from copy import deepcopy
import ctypes,fcntl,hashlib,json,os,struct,subprocess,time,unittest
from pathlib import Path
from tools.qualify_hia_machine_registers import fixture,explicit_plan,workload
from hepta.hia_program import verify_program
from hepta.hia_machine_plan import MACHINE_V4
from hepta.hia_program_native import emit_program_machine

def digest(raw):return hashlib.sha256(raw).hexdigest()
def pin(raw):return {'bytes':len(raw),'sha256':digest(raw)}
def identity(path):
    s=path.stat()
    return [getattr(s,k) for k in ('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')]
def wire(plan):return json.dumps(plan,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def authorized(raw,expected=None):
    value=digest(raw).encode()
    return b'HIAEVQ03'+bytes(8)+value+(value if expected is None else expected)+raw

class RegisterDualCallerNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out=Path(os.environ['HIA_REGISTER_CALLERS_EVIDENCE']);cls.out.mkdir(mode=0o700)
        cls.bins={name:Path(os.environ[key]) for name,key in [('old','HIA_REGISTER_ORIGINAL_BIN'),('new','HIA_REGISTER_CURRENT_BIN')]}
        cls.implementation=Path(os.environ['HIA_REGISTER_CURRENT_IMPLEMENTATION'])
        paths=[cls.implementation,Path(__file__)]
        for root in cls.bins.values():paths.extend(root/name for name in ('hia-emit-object','hia-build-object'))
        cls.before={str(p):(p.read_bytes(),identity(p)) for p in paths}
        expected_original={'hia-emit-object':(3394857,'b58c281afeddd7bd64d19edc8639835a7d4b04cbe44cd25cee5558a83bb9a31c'),
                           'hia-build-object':(4013378,'e3c59b764cc7474c870d89b26bc6c7d6215958f47d31d60df68782a3290c8d26')}
        for name,(size,expected) in expected_original.items():
            raw=(cls.bins['old']/name).read_bytes()
            if len(raw)!=size or digest(raw)!=expected:raise AssertionError('original complete native product changed: '+name)
        doc,placements=fixture();cls.program=verify_program(doc);cls.core=cls.program.canonical_bytes
        cls.plans={'default-v3':explicit_plan(cls.program),
                   'assigned-v3':explicit_plan(cls.program,placements,select='cmov_scalar',layout=True,compact=True)}
        leaf=deepcopy(cls.plans['assigned-v3']);leaf['schema']=MACHINE_V4
        leaf['value_registers']['plus7']['x']='r8';leaf['value_registers']['plus7']['seven']='r9'
        cls.plans['leaf-v4']=leaf
        cls.rows=[];cls.semantic_cases=[];cls.counter=0
        (cls.out/'core.json').write_bytes(cls.core)
    @classmethod
    def tearDownClass(cls):
        unchanged=all(Path(p).read_bytes()==raw and identity(Path(p))==st for p,(raw,st) in cls.before.items())
        record={'schema':'hepta.hia.register-dual-caller-native-controls.v1','input_identities':{
            p:{**pin(raw),'identity':st} for p,(raw,st) in cls.before.items()},
            'source_and_products_unchanged':unchanged,'native_calls':cls.rows,'semantic_cases':cls.semantic_cases,
            'whole_cold_qualified':False,'installed_qualified':False}
        (cls.out/'observations.json').write_text(json.dumps(record,sort_keys=True,indent=2)+'\n')
        if not unchanged:raise AssertionError('register caller source or native products changed')
    def invoke(self,generation,kind,source,raw,*,payload=None,sealed=True,existing=False):
        type(self).counter+=1;n=type(self).counter
        label=f'{n:03}-{generation}-{kind}';target=self.out/(label+'.o')
        if existing:target.write_bytes(b'original target')
        fd=os.memfd_create('hia-register-original-fixture',os.MFD_ALLOW_SEALING)
        try:
            body=raw if kind=='emit' else authorized(raw) if payload is None else payload
            self.assertEqual(os.write(fd,body),len(body))
            if sealed:fcntl.fcntl(fd,1033,15);self.assertEqual(fcntl.fcntl(fd,1034),15)
            executable=self.bins[generation]/('hia-emit-object' if kind=='emit' else 'hia-build-object')
            argv=[str(executable),*(['--planned-registers',str(fd)] if kind=='emit'
                                  else ['--planned-layout',format(fd,'08x'),str(target)])]
            start=time.monotonic();p=subprocess.run(argv,input=source,capture_output=True,pass_fds=(fd,),env={'PATH':''},timeout=90)
            (self.out/(label+'.stdout')).write_bytes(p.stdout);(self.out/(label+'.stderr')).write_bytes(p.stderr)
            self.rows.append({'label':label,'argv':argv,'returncode':p.returncode,'stdout':pin(p.stdout),'stderr':pin(p.stderr),
                              'source':pin(source),'plan_payload':pin(body),'sealed':sealed,'seconds':time.monotonic()-start,
                              'target':pin(target.read_bytes()) if target.exists() else None})
            return p,target
        finally:os.close(fd)
    def test_original_full_register_fixture_both_callers_all_three_plans(self):
        for name,plan in self.plans.items():
            raw=wire(plan);expected=emit_program_machine(self.program,machine_plan=plan).object_bytes
            (self.out/(name+'.plan.json')).write_bytes(raw)
            reports={}
            for generation in ('old','new'):
                emitted,_=self.invoke(generation,'emit',self.core,raw)
                self.assertEqual((emitted.returncode,emitted.stderr,emitted.stdout),(0,b'',expected))
                built,target=self.invoke(generation,'build',self.core,raw)
                self.assertEqual((built.returncode,built.stderr),(0,b''),built.stdout)
                self.assertEqual(target.read_bytes(),expected)
                report=json.loads(built.stdout)
                self.assertEqual(report['object_sha256'],digest(expected))
                self.assertEqual(report['machine_plan_sha256'],digest(raw))
                if generation=='new':self.assertEqual(report['implementation_sha256'],digest(self.implementation.read_bytes()))
                report.pop('output');report.pop('implementation_sha256')
                reports[generation]=report
            self.assertEqual(reports['old'],reports['new'])
    def test_native_emitted_objects_execute_complete_original_workload(self):
        cases=workload(self.program)
        self.assertGreater(len(cases),400)
        for name,plan in self.plans.items():
            raw=wire(plan)
            for generation in ('old','new'):
                emitted,_=self.invoke(generation,'emit',self.core,raw)
                self.assertEqual((emitted.returncode,emitted.stderr),(0,b''))
                obj=self.out/(name+'-'+generation+'.o');obj.write_bytes(emitted.stdout)
                library=self.out/(name+'-'+generation+'.so')
                linker=subprocess.run(['/usr/bin/ld','-shared','-o',str(library),str(obj)],capture_output=True,timeout=30)
                self.assertEqual((linker.returncode,linker.stderr),(0,b''))
                handle=ctypes.CDLL(str(library));functions={}
                for f in self.program.as_dict()['functions']:
                    if f['name']=='pair':continue
                    fn=getattr(handle,f['name'])
                    fn.argtypes=[ctypes.c_bool if p['type']=='bool' else ctypes.c_uint64 for p in f['params']]
                    fn.restype=ctypes.c_uint64;functions[f['name']]=fn
                for case in cases:
                    got=functions[case['function']](*case['args'])
                    self.assertEqual(got,case['expected'],(name,generation,case))
                self.semantic_cases.append({'plan':name,'generation':generation,'cases':len(cases),'passed':True})
    def test_malformed_plan_core_identity_and_register_interference_refuse_equally(self):
        plan=self.plans['assigned-v3'];cases=[('truncated',wire(plan)[:-1]),('malformed',b'{}'),('trailing',wire(plan)+b'x')]
        for where in ('first','last','upper'):
            p=deepcopy(plan);h=p['core_sha256']
            p['core_sha256']=('f' if h[0]!='f' else 'e')+h[1:] if where=='first' else h[:-1]+('f' if h[-1]!='f' else 'e') if where=='last' else h.upper()
            cases.append(('core-hash-'+where,wire(p)))
        p=deepcopy(plan);p['value_registers']['plus7']['seven']='r12';cases.append(('interference',wire(p)))
        p=deepcopy(self.plans['leaf-v4']);p['value_registers']['across_calls']['x']='r8';cases.append(('nonleaf-r8',wire(p)))
        p=deepcopy(plan);p['schema']='hepta.hia.machine-plan.v999';cases.append(('unknown-schema',wire(p)))
        for name,raw in cases:
            for kind in ('emit','build'):
                results=[]
                for generation in ('old','new'):
                    p,target=self.invoke(generation,kind,self.core,raw)
                    self.assertIn(p.returncode,(2,4),(name,generation,kind,p.stdout,p.stderr))
                    self.assertEqual(p.stderr,b'')
                    self.assertFalse(target.exists())
                    results.append((p.returncode,p.stdout,p.stderr))
                self.assertEqual(*results)
    def test_bad_core_and_unsealed_plans_keep_original_refusal(self):
        raw=wire(self.plans['assigned-v3'])
        for source,sealed in [(self.core[:-1],True),(b'{}',True),(self.core,False)]:
            for kind in ('emit','build'):
                results=[]
                for generation in ('old','new'):
                    p,target=self.invoke(generation,kind,source,raw,sealed=sealed)
                    self.assertIn(p.returncode,(2,4))
                    self.assertEqual(p.stderr,b'')
                    self.assertFalse(target.exists())
                    results.append((p.returncode,p.stdout,p.stderr))
                self.assertEqual(*results)
    def test_nominal_optional_plan_digest_exact_lowercase_and_complete_bytes(self):
        raw=wire(self.plans['assigned-v3']);h=digest(raw).encode()
        bad=[bytes([h[0]^1])+h[1:],h[:-1]+bytes([h[-1]^1]),h.upper()]
        for expected in bad:
            for generation in ('old','new'):
                p,target=self.invoke(generation,'build',self.core,raw,payload=authorized(raw,expected))
                self.assertEqual((p.returncode,p.stdout,p.stderr),(2,b'',b''))
                self.assertFalse(target.exists())
    def test_rejected_plan_never_replaces_an_existing_target(self):
        raw=wire(self.plans['assigned-v3'])[:-1]
        results=[]
        for generation in ('old','new'):
            p,target=self.invoke(generation,'build',self.core,raw,existing=True)
            self.assertEqual(p.returncode,4)
            self.assertEqual(target.read_bytes(),b'original target')
            results.append((p.returncode,p.stdout,p.stderr))
        self.assertEqual(*results)
