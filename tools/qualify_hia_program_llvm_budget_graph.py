"""Actual Core decoder and native event graph against the original analyzer."""
from pathlib import Path
import argparse,copy,ctypes as C,hashlib,json,mmap,platform,random,signal,struct,time,traceback
from hepta.hia_program import verify_program
from hepta import hia_static_budget as original
from tests.test_hia_program import b,f,i,c,m,ret
from tests.test_hia_static_budget import acyclic_choice,acyclic_calls,cyclic_control_flow,cyclic_calls
def pin(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
class Native:
    def __init__(self,path):
        flat=Path(path).read_bytes();self.pin=pin(flat)
        self.image=mmap.mmap(-1,len(flat),prot=mmap.PROT_READ|mmap.PROT_WRITE);self.image.write(flat)
        base=C.addressof(C.c_char.from_buffer(self.image));lib=C.CDLL(None)
        lib.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int];lib.mprotect.restype=C.c_int
        assert lib.mprotect(base,len(flat),mmap.PROT_READ|mmap.PROT_EXEC)==0
        self.fn=C.CFUNCTYPE(C.c_uint32,C.c_void_p,C.c_uint64,C.c_void_p,C.c_uint64,C.c_void_p,C.c_uint64)(base)
    def close(self):self.image.close()
class Fixture:
    def __init__(self,build):
        self.decoder=Native(Path(build)/'program_llvm_budget_decode.flat')
        self.graph=Native(Path(build)/'program_llvm_budget_graph.flat')
        self.work=mmap.mmap(-1,128<<20);self.wp=C.addressof(C.c_char.from_buffer(self.work));self.out=C.create_string_buffer(32896)
    def close(self):
        self.decoder.close();self.graph.close();self.work.close()
    def run(self,checked,limits,profile=0):
        core=checked.canonical_bytes;allocator=limits['max_allocator_interactions']
        abytes=allocator.to_bytes(max(1,(allocator.bit_length()+7)//8),'little')
        raw=struct.pack('<8Q',int.from_bytes(b'HIABGQ01','little'),0,len(core),profile,len(abytes),limits['max_vm_ticks'],limits['max_call_depth'],limits['max_live_heap_bytes'])+core+abytes
        src=C.create_string_buffer(raw)
        C.c_uint64.from_address(self.wp+(104<<20)+48).value=262144
        C.c_uint64.from_address(self.wp+(104<<20)+56).value=64
        rc=int(self.decoder.fn(C.addressof(src)+64,len(core),self.wp,24<<20,self.wp+(104<<20),24<<20))
        assert rc<0xfffffffc,(rc,core[:100])
        rc=int(self.graph.fn(src,len(raw),self.out,len(self.out),self.wp,128<<20));out=bytes(self.out)
        assert rc==0 and out[:8]==b'HIABGR01',(rc,out[:128].hex())
        status,fn,block,item,n,version,width=struct.unpack_from('<7Q',out,8)
        name=None
        for j in range(n):
            node=C.c_uint64.from_address(self.wp+(25<<20)+j*64).value
            if node==fn:name=checked.as_dict()['functions'][j]['name']
        rows=[]
        if status==0:
            for j in range(n):
                node,alloc,ticks,depth=struct.unpack_from('<4Q',out,128+j*32)
                rows.append(dict(function=checked.as_dict()['functions'][j]['name'],max_allocator_interactions=alloc,max_vm_ticks=ticks,max_call_depth=depth))
        return dict(status=status,function=name,rows=rows,version=version,width=width),raw
def reference(checked,limits,profile=0):
    doc=checked.as_dict();schema=doc['schema']
    if profile or schema not in original._ALLOWED_CORE_SCHEMAS|{original._V8_SCHEMA,original._V9_SCHEMA}:
        original._reject('E_HIA_BUDGET_PROFILE','bounded resources require explicit primitive v1..v6 or reviewed byte-only v8/v9 Core')
    if type(doc.get('exports'))is not list or not 1<=len(doc['exports'])<=128:
        original._reject('E_HIA_BUDGET_PROFILE','bounded resources require 1..128 explicit scalar exports')
    return original.analyze_static_budget(checked,**{k:limits[k]for k in('max_allocator_interactions','max_vm_ticks','max_call_depth')})['functions']
def diagnostic(row):
    status=row['status'];name=row['function']
    fixed={
      1:('E_HIA_BUDGET_PROFILE','bounded resources require explicit primitive v1..v6 or reviewed byte-only v8/v9 Core'),
      2:('E_HIA_BUDGET_PROFILE','bounded resources require 1..128 explicit scalar exports'),
      6:('E_HIA_BUDGET_GRAPH','HIA call graph: unknown dependency'),
      7:('E_HIA_BUDGET_UNBOUNDED','HIA call graph: recursion or CFG cycle requires a separate invariant'),
      8:('E_HIA_BUDGET_GRAPH',str(name)+' control flow: unknown dependency'),
      9:('E_HIA_BUDGET_UNBOUNDED',str(name)+' control flow: recursion or CFG cycle requires a separate invariant'),
    }
    schema='hepta.hia.program.v'+str(row['version'])
    if status==3:return 'E_HIA_BUDGET_PROFILE: unreviewed '+schema+' terminator'
    if status==4:return 'E_HIA_BUDGET_PROFILE: '+str(name)+': opcode lacks this '+schema+' resource-event review'
    if status==5:return 'E_HIA_BUDGET_PROFILE: '+str(name)+': resource type lacks this '+schema+' resource-event review'
    if status in(10,11,12):return 'E_HIA_BUDGET_EXCEEDED: '+str(name)+': '+('max_allocator_interactions','max_vm_ticks','max_call_depth')[status-10]+' exceeds explicit policy'
    if status in fixed:return ': '.join(fixed[status])
    return 'INTERNAL '+str(row)
def module(depth,fan=2,alloc=False,shuffle=False):
    functions=[]
    for x in range(depth):
        ops=[]
        if x+1<depth:
            for z in range(fan):ops.append(i('call',['x'],[('y'+str(z),'u64')],function='fun'+str(x+1)))
        elif alloc:
            ops=[c('n','usize',11),i('buffer.new',['n'],[('owner','buffer')]),i('owner.drop',['owner'])]
        functions.append(f('fun'+str(x),[('x','u64')],['u64'],['alloc','trap']if alloc else[],[b('entry',[('x','u64')],ops,ret('x'))]))
    if shuffle:random.Random(depth).shuffle(functions)
    d=m(*functions);d['schema']='hepta.hia.program.v6';d['exports']=['fun0'];return d
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--build',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    assert platform.python_version()=='3.14.4';signal.alarm(300);a.output.mkdir()
    fix=Fixture(a.build);start=time.monotonic();report=dict(schema='hia.program-llvm.budget-graph.original-comparison.v1',passed=False,groups=[],decoder=fix.decoder.pin,graph=fix.graph.pin,whole_public_llvm_qualified=False)
    def save():(a.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    def test(name,doc,**changes):
        limits=dict(max_allocator_interactions=10**6,max_vm_ticks=10000000,max_call_depth=256,max_live_heap_bytes=1073741824);limits.update(changes)
        checked=verify_program(doc);expected_error=None
        try:expected=reference(checked,limits)
        except original.HIAStaticBudgetRejected as e:expected=None;expected_error=str(e)
        actual,raw=fix.run(checked,limits)
        if expected_error is None:
            assert actual['status']==0 and actual['rows']==expected,(name,actual,expected)
        else:assert actual['status']!=0 and diagnostic(actual)==expected_error,(name,actual,diagnostic(actual),expected_error)
        report['groups'].append(dict(case=name,passed=True,source=pin(checked.canonical_bytes),receipt=actual,expected_error=expected_error));save()
        print('GRAPH_CASE_PASS',name,flush=True)
    try:
        for name,factory in [('choice',acyclic_choice),('calls',acyclic_calls),('cfg-cycle',cyclic_control_flow),('call-cycle',cyclic_calls)]:
            doc=factory();doc['schema']='hepta.hia.program.v6';doc['exports']=[x['name']for x in doc['functions']]
            test(name,doc)
            if name in('choice','calls'):
                for key,val in [('max_allocator_interactions',0),('max_vm_ticks',1),('max_call_depth',1)]:test(name+'-'+key,doc,**{key:val})
        for depth in(1,2,3,8,16,32,64,100):
            for alloc in(False,True):
                test('chain-'+str(depth)+'-'+str(alloc),module(depth,2,alloc,True))
                if depth>=32:test('chain-big-allocator-'+str(depth)+'-'+str(alloc),module(depth,2,alloc,True),max_allocator_interactions=1<<2048)
        for schema in(1,2,3,4,5,6,7,8,9):
            d=module(3,2,False);d['schema']='hepta.hia.program.v'+str(schema);test('schema-'+str(schema),d)
        d=module(1);d.pop('exports');test('missing-explicit-exports',d)
        d=module(1);d['exports']=[];test('empty-explicit-exports',d)
        for seed in range(30):
            rng=random.Random(seed);test('ordered-random-'+str(seed),module(rng.randint(1,20),rng.randint(1,4),bool(seed&1),True))
        report.update(passed=True,wall_seconds=time.monotonic()-start);save()
    except BaseException as e:
        report.update(error=repr(e),traceback=traceback.format_exc(),wall_seconds=time.monotonic()-start);save();raise
    finally:fix.close()
    print('BUDGET_GRAPH_ORIGINAL_COMPARISON_PASS',len(report['groups']),flush=True)
if __name__=='__main__':main()
