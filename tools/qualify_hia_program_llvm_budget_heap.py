"""Real native event and owner/loan analysis compared with the composed original."""
from pathlib import Path
import argparse,copy,ctypes as C,json,platform,signal,struct,time,traceback
from hepta.hia_program import verify_program,SCALARS
from hepta import hia_static_budget as static
from hepta import hia_heap_bound as original
from tools.qualify_hia_program_llvm_budget_graph import Fixture,Native,pin,diagnostic
from tests.test_hia_program import b,c,f,i,m,ret
from tests.test_hia_heap_bound import local_buffers,joined_max,scalar_call,unknown_size
from tests.test_hia_heap_borrowed import local_borrow_length,nested_reborrow_cross_block,diamond_view_join
from tests.test_hia_heap_intervals import selected,computed,diamond,wrapped_zero,dynamic_unknown,checked_overflow_unknown
from tests.test_hia_bounded_profile import fallible_module
from tests.test_hia_returned_loan_budgets import fixed_loan_program,temporary_loan_program,looping_loan_program
def explicit(d):
    d=copy.deepcopy(d)
    if 'exports'not in d:
        d['exports']=[x['name']for x in d['functions']if all(p['type']in SCALARS for p in x['params'])and all(t in SCALARS for t in x['returns'])]
    if not d['exports']:
        d['functions'].append(f('public_dummy',[],['u64'],[],[b('entry',[],[c('answer','u64',1)],ret('answer'))]));d['exports']=['public_dummy']
    return d
class Heap(Fixture):
    def __init__(self,build):
        super().__init__(build);self.heap=Native(Path(build)/'program_llvm_budget_heap.flat')
    def close(self):
        self.heap.close();super().close()
    def word(self,at):return C.c_uint64.from_address(self.wp+at).value
    def field(self,node,key):
        child=self.word(64+node*56+24)
        while child!=(1<<64)-1:
            p=self.word(64+child*56+40);n=self.word(64+child*56+48)
            assert p+n<=24<<20
            if C.string_at(self.wp+p,n)==key.encode():return child
            child=self.word(64+child*56+16)
        return None
    def text(self,node):
        if node is None:return None
        p=self.word(64+node*56+24);n=self.word(64+node*56+32)
        assert p+n<=24<<20
        return C.string_at(self.wp+p,n).decode()
    def run_heap(self,checked,limits):
        events,raw=super().run(checked,limits)
        if events['status']:return dict(stage='events',error=diagnostic(events),error_class='HIAStaticBudgetRejected',events=events)
        src=C.create_string_buffer(raw)
        rc=int(self.heap.fn(src,len(raw),self.out,len(self.out),self.wp,128<<20));out=bytes(self.out)
        assert rc==0 and out[:8]==b'HIABHR01',(rc,out[:128].hex())
        status,fn,block,item,n,version=struct.unpack_from('<6Q',out,8)
        function=self.text(self.field(fn,'name'))if fn else None
        label=self.text(self.field(block,'id'))if block else None
        row=dict(stage='heap',status=status,function=function,block=label,events=events,peaks={})
        if status==0:
            for j in range(n):
                _,lo,hi=struct.unpack_from('<3Q',out,128+j*24)
                row['peaks'][checked.as_dict()['functions'][j]['name']]=lo+(hi<<64)
            return row
        simple={100:'resource arguments have unbounded external extent',101:'owned return needs a caller-size invariant',102:'missing reachable CFG input',
          103:'allocator extent lacks a finite verified bound',104:'borrowed extent lacks a bounded owner root',105:'ending a loan without a bounded root',
          106:'owner move lacks a free bounded source',107:'drop lacks a free bounded source',108:'interprocedural resource transfer requires a separate proof',
          109:'callee heap bound not available',110:'returned loan lacks its caller root',111:'buffer.len lacks a bounded root',
          113:'missing bounded owner at edge',114:'loan edge lacks its bounded owner',115:'incompatible owner inventory at a CFG join',
          116:'incompatible borrowed owner roots',117:'local owner and external loan roots disagree'}
        row['error_class']='HIAHeapBoundRejected'
        if status in simple:
            prefix=function if status in(100,101,102)else function+'/'+str(label)
            row['error']='E_HIA_BUDGET_UNBOUNDED: '+prefix+': '+simple[status]
        elif status in(201,202,203,204,205):
            detail={201:'checked constant arithmetic may trap',202:'unreviewed integer cast mode cannot qualify a heap budget',203:'checked constant shift count traps',204:'checked constant division or remainder traps',205:function+'/'+str(label)+': checked constant negation may trap'}[status]
            row['error']='E_HIA_BUDGET_UNBOUNDED: '+detail
        elif status==130:
            row['error']='E_HIA_BUDGET_EXCEEDED: requested payload peak exceeds bounded resource policy';row['error_class']='HIAStaticBudgetRejected'
        elif status==131:row['error']='E_HIA_BUDGET_EXCEEDED: '+function+': live payload entry bound exceeds policy'
        elif status==112:row['error']='E_HIA_BUDGET_UNBOUNDED: '+function+'/'+str(label)+': unreviewed opcode '+self.text(self.field(item,'op'))+' has no heap accounting'
        else:row['error']='INTERNAL '+str(status)
        return row
def arithmetic(op,typ='usize',av=5,bv=7):
    return explicit(m(f('calculated',[],[],['alloc','trap'],[b('entry',[],[
       c('a',typ,av),c('b',typ,bv),i(op,['a','b'],[('bound',typ)]),
       i('int.cast',['bound'],[('size','usize')],mode='checked'),
       i('buffer.try_new',['size'],[('owner','buffer'),('ok','bool')]),i('owner.drop',['owner'])],ret())])))
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--build',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    assert platform.python_version()=='3.14.4';signal.alarm(300);a.output.mkdir()
    fix=Heap(a.build);start=time.monotonic();report=dict(schema='hia.program-llvm.budget-heap.original-comparison.v1',passed=False,groups=[],heap=fix.heap.pin,graph=fix.graph.pin,decoder=fix.decoder.pin,whole_public_llvm_qualified=False)
    def save():(a.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True,default=repr)+'\n')
    def test(name,document,limit=1073741824):
        document=explicit(document);checked=verify_program(document)
        limits=dict(max_allocator_interactions=1000000,max_vm_ticks=10000000,max_call_depth=256,max_live_heap_bytes=limit)
        expected=None;error=None;error_class=None
        try:expected=static.qualify_bounded_resources(checked,limits=limits)
        except (static.HIAStaticBudgetRejected,original.HIAHeapBoundRejected)as e:error=str(e);error_class=type(e).__name__
        actual=fix.run_heap(checked,limits)
        if error is not None:
            assert actual.get('error')==error and actual.get('error_class')==error_class,(name,actual,error_class,error)
        else:
            assert actual.get('status')==0,(name,actual)
            assert actual['events']['rows']==expected['static_events']['functions'],(name,actual,expected)
            if expected['borrowed_entry_payload']:
                peaks={x['function']:x['max_additional_local_payload_bytes']for x in expected['borrowed_entry_payload'][0]['local_peak_summaries']}
            else:peaks=original.analyze_constant_live_heap(checked)
            assert actual['peaks']==peaks,(name,actual,peaks)
            assert [dict(function=x['function'],max_live_heap_bytes=actual['peaks'][x['function']])for x in expected['exports']]==[{k:x[k]for k in('function','max_live_heap_bytes')}for x in expected['exports']]
        report['groups'].append(dict(case=name,passed=True,core=pin(checked.canonical_bytes),receipt=actual,expected_error=error));save();print('HEAP_CASE_PASS',name,flush=True)
        return expected
    try:
        factories=[local_buffers,joined_max,scalar_call,unknown_size,local_borrow_length,nested_reborrow_cross_block,diamond_view_join,selected,computed,diamond,wrapped_zero,dynamic_unknown,checked_overflow_unknown,fixed_loan_program,temporary_loan_program,fallible_module,looping_loan_program]
        for factory in factories:
            doc=factory();result=test(factory.__name__,doc)
            if result is not None:
                peak=max(x['max_live_heap_bytes']for x in result['exports'])
                test(factory.__name__+'-exact-limit',doc,peak)
                if peak:test(factory.__name__+'-under-limit',doc,peak-1)
        for op in ('int.add.checked','int.sub.checked','int.mul.checked','int.add.wrap','int.sub.wrap','int.mul.wrap','int.div.checked','int.rem.checked','int.shl.checked','int.shr.checked','bit.and','bit.or','bit.xor'):
            for typ,av,bv in [('usize',5,7),('i8',-5,7),('u8',250,7),('u64',(1<<64)-1,2)]:
                test(op+'-'+typ,arithmetic(op,typ,av,bv))
        for schema in(1,2,3,4,5,6,8,9):
            doc=explicit(local_buffers());doc['schema']='hepta.hia.program.v'+str(schema);test('heap-schema-'+str(schema),doc)
        doc=fallible_module()
        for fn in doc['functions']:
            for block in fn['blocks']:
                for op in block['ops']:
                    if op['op']=='const'and op['out'][0]['type']=='usize':op['attrs']['value']=0
        test('borrowed-empty-owners',doc,0)
        for kind in('buffer','readbuf','mutbuf'):
            private=f('private_resource',[('resource',kind)],[],['alloc']if kind=='buffer'else[],[b('entry',[('resource',kind)],[i('owner.drop',['resource'])]if kind=='buffer'else[],ret())])
            doc=m(private);test('private-boundary-'+kind,doc)
        report.update(passed=True,wall_seconds=time.monotonic()-start);save()
    except BaseException as e:
        report.update(error=repr(e),traceback=traceback.format_exc(),wall_seconds=time.monotonic()-start);save();raise
    finally:fix.close()
    print('BUDGET_HEAP_ORIGINAL_COMPARISON_PASS',len(report['groups']),flush=True)
if __name__=='__main__':main()
