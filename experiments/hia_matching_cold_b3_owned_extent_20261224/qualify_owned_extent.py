"""Test-only matching-cold B3 owned diagnostic-extent witness.

This deliberately does not select/extend the G3 Word64 borrowed-only profile,
compile the full diagnostic, or change its original external ABI/owner limits.
"""
from __future__ import annotations
import argparse, hashlib, json, os, pathlib, signal, subprocess, sys, time
from pathlib import Path

HEAD = '804e19ddb20f96d9b4bcc5eac35ea0e561ba8701'
TREE = '616a1b9363df3b7d2a8a5d613d056f506a82f495'
COLD_SHA = '44937492e457f34cf793aa7ab82aab84eb498bb95a3b294d4485b90b5c619c02'
NESTED_SHA = '582b1fec052fb592873bac3504374b42125755563f9ac2953b620b50aa0f2e3d'
B3_SHA = 'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
SIZES = (8, 8389120, 33554432)
VM_HEAP = 64 << 20
ORIGINAL_REFERENCE_VM_HEAP = 16 << 20
INITIAL = bytes([0xa5])*8
EXPECTED = bytes([0x31,0x32,0x41,0x42,0x11,0x22,0x5a,0x7e])
SUCCESS = 0x5a
FAILED = 0xfffffffe
HEADER = ('hia-asm.v1 hepta.hia.program.v8 selfhost_elf\n'
    'fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(b0)\n'
    'block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)\n')

def require(ok, msg):
    if not ok: raise ValueError(msg)
def digest(raw): return hashlib.sha256(raw).hexdigest()
def file_hash(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def save(path,raw):
    with path.open('xb') as f:f.write(raw)
def save_json(path,x): save(path,json.dumps(x,sort_keys=True,indent=2,allow_nan=False).encode()+b'\n')

# Small text authoring utility, not a native emitter. The actual B3 compiles the
# HIA bytes. The original verifier independently admits the complete fixture.
class Body:
    def __init__(self, first): self.next=first;self.lines=[]
    def value(self,typ,op,args=(),attrs=None):
        n='v'+str(self.next);self.next+=1
        self.lines.append(f'  {n}:{typ} = {op}('+','.join(args)+')'+(' '+json.dumps(attrs,separators=(',',':')) if attrs is not None else '')+'\n');return n
    def const(self,typ,v): return self.value(typ,'const',attrs={'value':v})
    def effect(self,op,args): self.lines.append('  _ = '+op+'('+','.join(args)+')\n')
    def multi(self,types,op,args):
        ns=['v'+str(self.next+i) for i in range(len(types))];self.next+=len(types)
        self.lines.append('  '+','.join(n+':'+t for n,t in zip(ns,types))+' = '+op+'('+','.join(args)+')\n');return ns
    def text(self):return ''.join(self.lines)
    def all_true(self,cond):
        out=cond[0]; false=self.const('bool',False)
        for x in cond[1:]:out=self.value('bool','select',[out,x,false])
        return out

def helper():
    """Borrowed-only helper with diagnostic-shaped parameters, not diagnostic body."""
    b=Body(3);cond=[]
    for v,size in zip(('v0','v1','v2'),SIZES):
        n=b.value('usize','buffer.len',[v]);cond.append(b.value('bool','compare.eq',[n,b.const('usize',size)]))
    for v,at,expected in (('v0',0,0x11),('v0',SIZES[0]-1,0x22),('v1',0,0),('v1',SIZES[1]-1,0),('v2',0,0),('v2',SIZES[2]-1,0)):
        value=b.value('u8','buffer.load',[v,b.const('usize',at)]);cond.append(b.value('bool','compare.eq',[value,b.const('u8',expected)]))
    ok=b.all_true(cond)
    for v,at,value in (('v1',0,0x31),('v1',SIZES[1]-1,0x32),('v2',0,0x41),('v2',SIZES[2]-1,0x42)):
        b.effect('buffer.store',[v,b.const('usize',at),b.const('u8',value)])
    result=b.value('u32','select',[ok,b.const('u32',SUCCESS),b.const('u32',0xe1)])
    return ('fn f1(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)\n'
        'block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)\n'+b.text()+f'  ret({result})\nend\n')

def success_body(b,owners,external):
    # A real owner move preserves the same allocation; it creates no new heap object.
    owners=[b.value('buffer','owner.move',[owners[0]]),*owners[1:]]
    iv=b.value('mutbuf','borrow.mut',[owners[0]])
    for at,value in ((0,0x11),(SIZES[0]-1,0x22)):
        b.effect('buffer.store',[iv,b.const('usize',at),b.const('u8',value)])
    b.effect('loan.end',[iv]);iv=b.value('readbuf','borrow.read',[owners[0]])
    ov=b.value('mutbuf','borrow.mut',[owners[1]]);wv=b.value('mutbuf','borrow.mut',[owners[2]])
    status=b.value('u32','call',[iv,ov,wv],{'function':'f1'})
    # Real post-call reuse of all original loans: observe both endpoint writes.
    for off,(v,at) in enumerate(((ov,0),(ov,SIZES[1]-1),(wv,0),(wv,SIZES[2]-1),(iv,0),(iv,SIZES[0]-1))):
        value=b.value('u8','buffer.load',[v,b.const('usize',at)])
        b.effect('buffer.store',[external,b.const('usize',off),value])
    byte=b.value('u8','int.cast',[status],{'mode':'wrap'})
    b.effect('buffer.store',[external,b.const('usize',6),byte])
    b.effect('buffer.store',[external,b.const('usize',7),b.const('u8',0x7e)])
    for v in (iv,ov,wv):b.effect('loan.end',[v])
    for owner in reversed(owners):b.effect('owner.drop',[owner])
    return status

def owned_source(optional):
    b=Body(3);owners=[];oks=[]
    for size in SIZES:
        n=b.const('usize',size)
        if optional:
            owner,ok=b.multi(('buffer','bool'),'buffer.try_new',[n]);owners.append(owner);oks.append(ok)
        else: owners.append(b.value('buffer','buffer.new',[n]))
    if not optional:
        status=success_body(b,owners,'v1')
        return (HEADER+b.text()+f'  ret({status})\nend\n'+helper()).encode()
    ok=b.all_true(oks)
    # Original ownership flow transfers all live owner capabilities on both edges.
    success_params=['v'+str(b.next+i) for i in range(4)]
    yes=Body(b.next+4);status=success_body(yes,success_params[:3],success_params[3])
    bad_params=['v'+str(yes.next+i) for i in range(4)]
    no=Body(yes.next+4)
    for owner in reversed(bad_params[:3]):no.effect('owner.drop',[owner])
    failure=no.const('u32',FAILED)
    edge=','.join([*owners,'v1'])
    block=lambda ns:','.join(n+':'+t for n,t in zip(ns,('buffer','buffer','buffer','mutbuf')))
    return (HEADER+b.text()+f'  branch {ok} b1({edge}) b2({edge})\nblock b1({block(success_params)})\n'+yes.text()+f'  ret({status})\nblock b2({block(bad_params)})\n'+no.text()+f'  ret({failure})\nend\n'+helper()).encode()

def zero_source():
    b=Body(3);n=b.const('usize',0);o=b.value('buffer','buffer.new',[n]);z,ok=b.multi(('buffer','bool'),'buffer.try_new',[n])
    o=b.value('buffer','owner.move',[o]);r=b.value('readbuf','borrow.read',[o]);w=b.value('mutbuf','borrow.mut',[z])
    cond=[ok]+[b.value('bool','compare.eq',[b.value('usize','buffer.len',[v]),n]) for v in (r,w)]
    flag=b.value('u8','select',[b.all_true(cond),b.const('u8',1),b.const('u8',0)])
    b.effect('buffer.store',['v1',b.const('usize',0),flag]);b.effect('loan.end',[r]);b.effect('loan.end',[w]);b.effect('owner.drop',[z]);b.effect('owner.drop',[o])
    status=b.value('u32','int.cast',[flag],{'mode':'wrap'})
    return (HEADER+b.text()+f'  ret({status})\nend\n').encode()

def cases():
    rows=[]
    for optional in (False,True):
        for fail in range(4):
            source=owned_source(optional); trapped=bool(fail and not optional)
            # `try_new` attempts all three and drops every logical owner on its normal failure branch.
            attempted=fail if trapped else 3
            successes=[(i+1,size) for i,size in enumerate(SIZES[:attempted]) if i+1!=fail]
            # Physical logical ids increase only on positive successful allocations.
            events=[];live=[]
            for i,size in enumerate(SIZES[:attempted],1):
                if i==fail:events.append(('calloc',size,0,False))
                else:
                    ident=len(live)+1;live.append((size,ident));events.append(('calloc',size,ident,True))
            if not trapped:events.extend(('free',size,ident,True) for size,ident in reversed(live))
            rows.append({'id':('try' if optional else 'new')+'-fail-'+str(fail),'source':source,'optional':optional,'allocation_fail_at':fail,
                'expected_trap':'allocation' if trapped else None,'expected_result':None if trapped else FAILED if fail else SUCCESS,
                'expected_output_hex':(INITIAL if fail else EXPECTED).hex(),'expected_allocation_attempts':attempted,
                'expected_allocations':len(successes),'expected_frees':0 if trapped else len(successes),
                'expected_failed_allocations':1 if fail else 0,'expected_peak_bytes':sum(size for _,size in successes),
                'expected_live_bytes':sum(size for _,size in successes) if trapped else 0,'expected_events':events})
    for fail in (0,1):
        rows.append({'id':'zero-owner-fail-'+str(fail),'source':zero_source(),'optional':True,'allocation_fail_at':fail,'expected_trap':None,'expected_result':1,
            'expected_output_hex':(bytes([1])+INITIAL[1:]).hex(),'expected_allocation_attempts':0,'expected_allocations':0,'expected_frees':0,
            'expected_failed_allocations':0,'expected_peak_bytes':0,'expected_live_bytes':0,'expected_events':[]})
    # One-past-end read occurs after three already-visible outer stores. The
    # original bounds trap does not undo them or prove allocator frees.
    raw=owned_source(False)
    needle=b'v28:usize = const() {"value":33554431}'
    require(raw.count(needle)==1,'exact last-work byte fixture changed')
    raw=raw.replace(needle,b'v28:usize = const() {"value":33554432}',1)
    rows.append({'id':'bounds-one-past-work','source':raw,'optional':False,'allocation_fail_at':0,
        'expected_trap':'bounds','expected_result':None,'expected_output_hex':(EXPECTED[:3]+INITIAL[3:]).hex(),
        'expected_allocation_attempts':3,'expected_allocations':3,'expected_frees':0,'expected_failed_allocations':0,
        'expected_peak_bytes':sum(SIZES),'expected_live_bytes':sum(SIZES),
        'expected_events':[('calloc',n,i+1,True) for i,n in enumerate(SIZES)]})
    return rows

def static_refusals():
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import HIAProgramRejected
    source=owned_source(False);rows=[]
    matrix=(('missing-alloc-effect',b'effects(alloc,read,write,trap)',b'effects(read,write,trap)','E_HIA_EFFECT'),
        ('drop-with-live-loan',b'  _ = loan.end(v10)\n',b'  _ = owner.drop(v9)\n  _ = loan.end(v10)\n','E_HIA_LOAN'),
        ('duplicate-drop',b'  _ = owner.drop(v8)\n',b'  _ = owner.drop(v8)\n  _ = owner.drop(v8)\n','E_HIA_RESOURCE'),
        ('normal-return-leaked-owner',b'  _ = owner.drop(v8)\n',b'','E_HIA_RESOURCE'))
    for label,old,new,code in matrix:
        require(source.count(old)==1,'negative fixture mutation lost precision')
        raw=source.replace(old,new,1)
        try: assemble_program(raw)
        except HIAProgramRejected as error:
            require(error.code==code,'static ownership refusal code changed')
            rows.append({'case':label,'source_sha256':digest(raw),'expected_code':code,'observed_code':error.code})
        else: raise ValueError('unsafe source admitted: '+label)
    return rows

def vm_observe(case,budget=VM_HEAP):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import _Machine,_Owner,_View,HIAProgramTrap,HIAProgramBudgetExceeded
    checked=assemble_program(case['source']);machine=_Machine(checked,10_000_000,budget,case['allocation_fail_at'] or None,256)
    roots=[_Owner(-1,bytearray()),_Owner(-2,bytearray(INITIAL)),_Owner(-3,bytearray())]
    args=[_View(roots[0],False),_View(roots[1],True),_View(roots[2],True)]
    func=next(f for f in checked.as_dict()['functions'] if f['name']=='f0')
    try:values=machine.invoke(func,args)
    except HIAProgramBudgetExceeded as err: report=machine.report('f0','budget_exceeded',error=err)
    except HIAProgramTrap as err: report=machine.report('f0','trapped',error=err)
    else:report=machine.report('f0','returned',values=values)
    report.update(core_sha256=checked.sha256,external_output_hex=roots[1].data.hex(),explicit_heap_budget_bytes=budget,allocation_fail_at=case['allocation_fail_at'] or None)
    return report

def verify_vm(case,report):
    if case['expected_trap']:
        require(report['status']=='trapped' and report['error']['code']==case['expected_trap'],'VM allocation trap differs')
    else:
        require(report['status']=='returned' and report['result']==case['expected_result'],'VM result differs')
        require(report['resources']['live_owners']==report['resources']['live_local_loans']==0,'VM normal owner/loan leak')
    require(report['external_output_hex']==case['expected_output_hex'],'VM output differs')
    for f in ('allocation_attempts','allocations','frees','peak_bytes','live_bytes'):
        require(report['resources'][f]==case['expected_'+f],'VM resource event count differs: '+f)

def source_contract_model(root):
    """Independent finite source-bound path check, not machine refinement.

    For this exact optional allocation program, enumerate every positive-size
    allocator success/NULL combination. Derive branch and legal constant accesses
    from the admitted Core document; assume the existing allocator's fresh,
    nonaliasing positive-size allocation or NULL contract. The Core verifier
    has independently checked owner/loan linearity. Never infer machine proof.
    """
    from itertools import product
    from hepta.hia_agent_assembly import assemble_program
    checked=assemble_program(owned_source(True));d=checked.as_dict();fs={f['name']:f for f in d['functions']}
    f0,f1=fs['f0'],fs['f1']; blocks={b['id']:b for b in f0['blocks']};entry=blocks['b0'];good=blocks['b1'];bad=blocks['b2']
    constants=lambda block:{p['out'][0]['name']:p['attrs']['value'] for p in block['ops'] if p['op']=='const'}
    cc=constants(entry);alloc=[p for p in entry['ops'] if p['op']=='buffer.try_new']
    require([cc[p['args'][0]] for p in alloc]==list(SIZES),'source exact owned allocation extent')
    owners=[p['out'][0]['name'] for p in alloc];flags=[p['out'][1]['name'] for p in alloc]
    require([p['out'][0]['type'] for p in alloc]==['buffer']*3 and [p['out'][1]['type'] for p in alloc]==['bool']*3,'source try_new result ABI')
    selects=[p for p in entry['ops'] if p['op']=='select'];require(len(selects)==2 and cc[selects[0]['args'][2]] is False and selects[0]['args'][:2]==flags[:2] and selects[1]['args'][0]==selects[0]['out'][0]['name'] and selects[1]['args'][1]==flags[2] and cc[selects[1]['args'][2]] is False,'source all-three-success branch condition')
    term=entry['term']; expected_edge=[*owners,'v1']; require(term=={'op':'branch','cond':selects[1]['out'][0]['name'],'then':{'target':'b1','args':expected_edge},'else':{'target':'b2','args':expected_edge}},'exact all-success branch and both complete owner edge transfers')
    require([p['type'] for p in good['params']]==['buffer','buffer','buffer','mutbuf'] and [p['type'] for p in bad['params']]==['buffer','buffer','buffer','mutbuf'],'source path owner parameters')
    require([p['op'] for p in bad['ops']]==['owner.drop','owner.drop','owner.drop','const'] and bad['term']=={'op':'ret','values':[bad['ops'][-1]['out'][0]['name']]} and bad['ops'][-1]['attrs']['value']==FAILED,'failure path exact normal refusal, no memory access, call, or borrow')
    require([p['args'][0] for p in bad['ops'][:3]]==[p['name'] for p in reversed(bad['params'][:3])],'failure drops every logical owner reverse order')
    sizes={p['name']:sz for p,sz in zip(good['params'],(*SIZES,8),strict=True)};gc=constants(good);loans=set();owners_live={p['name'] for p in good['params'][:3]};accesses=[];call_count=0
    for p in good['ops']:
        op,args,out=p['op'],p['args'],p['out']
        if op=='owner.move':
            require(args[0] in owners_live,'move consumes old live owner');owners_live.remove(args[0]);owners_live.add(out[0]['name']);sizes[out[0]['name']]=sizes[args[0]]
        elif op in ('borrow.mut','borrow.read'):
            require(args[0] in owners_live,'borrow of active source owner');loans.add(out[0]['name']);sizes[out[0]['name']]=sizes[args[0]]
        elif op=='loan.end':
            require(args[0] in loans,'end of exact active loan');loans.remove(args[0])
        elif op=='owner.drop':
            require(not loans and args[0] in owners_live,'drop after all loans ended');owners_live.remove(args[0])
        elif op=='call':
            require(p['attrs']['function']=='f1' and len(args)==3 and all(a in loans for a in args) and tuple(sizes[a] for a in args)==SIZES,'borrowed helper exact extents');call_count+=1
        elif op in ('buffer.load','buffer.store'):
            require(args[0] in loans or args[0]==good['params'][3]['name'],'caller memory access lacks active loan or original outer borrowed output');n=sizes[args[0]];i=gc[args[1]];require(0<=i<n,'constant caller access out of exact owner extent');accesses.append({'function':'f0','operation':op,'index':i,'extent':n})
    require(not owners_live and not loans and call_count==1 and good['term']['op']=='ret','normal success path consumes every owner/loan')
    require(f1['effects']==['read','trap','write'] or set(f1['effects'])=={'read','write','trap'},'borrowed helper cannot allocate');require(f1['returns']==['u32'] and len(f1['blocks'])==1,'closed helper scalar return');hb=f1['blocks'][0];hs={p['name']:sz for p,sz in zip(hb['params'],SIZES,strict=True)};hc=constants(hb)
    for p in hb['ops']:
        if p['op'] in ('buffer.load','buffer.store'):
            i=hc[p['args'][1]];n=hs[p['args'][0]];require(0<=i<n,'constant helper access out of exact owner extent');accesses.append({'function':'f1','operation':p['op'],'index':i,'extent':n})
    outcomes=[]
    for flags in product((False,True),repeat=3):
        live=sum(sz for sz,ok in zip(SIZES,flags) if ok);success=all(flags)
        outcomes.append({'allocator_success_flags':list(flags),'source_branch':'success' if success else 'failure','peak_live_owned_bytes':live,'positive_allocations':sum(flags),'normal_free_count':sum(flags),'normal_live_bytes_after_return':0,'memory_accesses_performed':len(accesses) if success else 0})
    return {'status':'FINITE_EXACT_SOURCE_CONTRACT_MODEL_PASS','core_sha256':checked.sha256,'allocator_success_null_combinations_exhaustive':8,'normal_live_owners_after_return':0,'normal_live_loans_after_return':0,'exact_constant_accesses':accesses,'outcomes':outcomes,'assumption':'existing ordinary positive-size allocator returns fresh nonaliasing storage of requested size or NULL','compiler_machine_refinement_proved':False,'native_execution_observed':False}

def source_controls(root):
    sys.path.insert(0,str(root)); rows=[]
    all_cases=cases()
    for case in all_cases:
        vm=vm_observe(case);verify_vm(case,vm)
        rows.append({'id':case['id'],'source_sha256':digest(case['source']),'core_sha256':vm['core_sha256'],'status':vm['status'],'result':vm.get('result'),'output_hex':vm['external_output_hex'],'resources':vm['resources']})
    low=vm_observe(all_cases[0],ORIGINAL_REFERENCE_VM_HEAP)
    require(low['status']=='budget_exceeded' and low['error']['code']=='heap','original 16MiB budget not distinguished')
    return {'status':'FINITE_SOURCE_VM_CONTROLS_PASS','cases':rows,'separate_heap_budget_bytes':VM_HEAP,'original_fixture_heap_budget_unchanged':ORIGINAL_REFERENCE_VM_HEAP,'negative_original_budget':{'status':low['status'],'error':low['error']['code']},'static_ownership_refusals':static_refusals(),'finite_source_contract_model':source_contract_model(root),'no_native_execution':True}

def verify_root(root):
    require(sys.flags.isolated==1 and sys.dont_write_bytecode,'explicit isolated no-bytecode driver required')
    require(not any(k.startswith('HEPTA_HIA_') for k in os.environ),'ambient native selectors refused')
    def git(*args):return subprocess.run(['git','-C',str(root),*args],capture_output=True,check=True,text=True,timeout=20).stdout.strip()
    require(git('rev-parse','HEAD','HEAD^{tree}').splitlines()==[HEAD,TREE] and not git('status','--porcelain=v1'),'exact tested compiler source identity required')

def owner_ok(owner, expected):
    cleanup=owner.get('cleanup',{})
    return (owner.get('qualification_seconds')==20 and owner.get('cleanup_seconds')==3
        and owner.get('returncode')==expected and owner.get('exit_observed_before_deadline') is True
        and owner.get('timed_out') is False and cleanup.get('complete') is True
        and cleanup.get('leader_reaped') is True and cleanup.get('observed_echild') is True
        and not cleanup.get('remaining_direct_children') and not cleanup.get('errors'))

def compile_child(root,args):
    # Original compiler invocation uses its own sealed/stdlib loader, 1-MiB
    # source/output/workspace, 20s native child timeout and native CPU/AS/stack.
    # An additional original process owner manages this private wrapper and its
    # descendants with the same 20+3 wall limit, never expanding it.
    import resource
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_CPU,(10,10))
    resource.setrlimit(resource.RLIMIT_AS,(256 << 20,256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK,(8 << 20,8 << 20))
    require(file_hash(Path(__file__).resolve())==args.driver_sha256,'child driver changed')
    source=args.source.resolve(strict=True);compiler=args.compiler_image.resolve(strict=True);folder=args.output.resolve(strict=True)
    require(file_hash(source)==args.source_sha256 and file_hash(compiler)==B3_SHA,'child original fixture input changed')
    sys.path.insert(0,str(root))
    from tools.qualify_hia_selfhost import compile_stage,invoke,INVALID
    if args.expect_refusal:
        receipt,raw=invoke(folder,'flat-owned-extent-refuse',compiler,source.read_bytes(),capacity=512)
        require(receipt['status']=='returned' and receipt['core_u32']==INVALID and receipt['source_unchanged'] is True
            and receipt['output_unchanged'] is True and raw==bytes([0xa5])*512,'original flat allocator refusal differs')
        print(json.dumps({'status':'EXACT_FLAT_ALLOCATOR_REFUSAL','source_sha256':args.source_sha256,'unchanged_output_bytes':512},sort_keys=True),flush=True)
        return
    path, receipt=compile_stage(folder,'owned-extent-object',compiler,source.read_bytes(),output_extension='.o')
    require(receipt['produced_sha256']==file_hash(path) and receipt['input_sha256']==args.source_sha256,'actual compiler product binding')
    print(json.dumps({'object_sha256':receipt['produced_sha256'],'object_bytes':path.stat().st_size,'source_sha256':args.source_sha256},sort_keys=True),flush=True)

def actual(root,cold_report,output):
    verify_root(root);sys.path.insert(0,str(root))
    from experiments.hia_compiler_modules_v5_workspace import owner_build
    from tools.hia_selfhost_process_owner import run_owned
    from tools.qualify_hia_selfhost import observe_native_tool
    from tools.qualify_hia_selfhost_owned_elf import inspect_owned_object
    from tools.qualify_hia_selfhost_chain_flow import counters,EVENT_CAPACITY,WITNESS,CHILD
    require(file_hash(cold_report)==COLD_SHA,'original cold report pin')
    c=json.loads(cold_report.read_bytes());nested=Path(c['nested_report']).resolve(strict=True)
    require(file_hash(nested)==NESTED_SHA and c['nested_report_sha256']==NESTED_SHA,'nested cold report pin')
    n=json.loads(nested.read_bytes());compiler=Path(n['generations'][-1]['produced_image']).resolve(strict=True)
    require(file_hash(compiler)==B3_SHA,'original cold B3 image pin')
    files,captures=owner_build.compiler_inputs(compiler,cold_report)
    require(json.loads(files['compiler-selection.json'])['scope']=='MATCHING_SOURCE_COLD_B3_REUSE_DEVELOPMENT_ONLY','no development fallback')
    require(root not in output.parents and output!=root and output!=cold_report.parent and not output.exists(),'fresh outside source output')
    output.mkdir(mode=0o700,parents=True,exist_ok=False)
    driver=Path(__file__).resolve();driver_sha=file_hash(driver)
    pins={str(p.relative_to(root)):file_hash(p) for p in (WITNESS,CHILD,root/'tools/qualify_hia_selfhost.py',root/'tools/qualify_hia_selfhost_owned_elf.py',root/'tools/qualify_hia_selfhost_chain_flow.py',root/'tools/hia_selfhost_process_owner.py',root/'hepta/hia_program_runtime.py',root/'examples/hia_bootstrap/selfhost.hepta')}
    report={'schema':'hepta.hia.matching-cold-owned-extent-allocator-experiment.v1','status':'HOLD','source_commit':HEAD,'source_tree':TREE,
        'cold_report_sha256':COLD_SHA,'nested_report_sha256':NESTED_SHA,'compiler_sha256':B3_SHA,'driver_sha256':driver_sha,'original_source_pins':pins,
        'scope':'finite original selfhost_elf private owned extent component, not diagnostic or current G3 alloc profile',
        'actual_owned_sizes_bytes':list(SIZES),'external_input_bytes':0,'external_output_bytes':8,'external_workspace_bytes':0,
        'original_borrowed_external_extent_cap_unchanged':True,'explicit_independent_VM_heap_bytes':VM_HEAP,'original_VM_fixture_heap_bytes_unchanged':ORIGINAL_REFERENCE_VM_HEAP,
        'native_owner_wall_seconds':20,'native_owner_cpu_seconds':10,'native_owner_cleanup_seconds':3,'native_address_space_bytes':256<<20,'native_stack_bytes':8<<20,
        'production_activated':False,'whole_language_refinement_proved':False,'complete_diagnostic_executed':False,'current_G3_alloc_profile_claimed':False,
        'cases':[],'builds':{},'tools':[]}
    try:
        controls=source_controls(root);save_json(output/'source-controls.json',controls)
        report['source_controls_sha256']=file_hash(output/'source-controls.json')
        witness=output/'allocator-witness.o'
        report['tools'].append(observe_native_tool(output,'allocator-witness-compile','cc',[
            '-std=c11','-O2','-fPIC','-fno-builtin','-Wall','-Wextra','-Werror','-c',WITNESS,'-o',witness]))
        report['allocator_witness_object_sha256']=file_hash(witness)
        helper_env={'PATH':os.defpath,'PYTHONDONTWRITEBYTECODE':'1'}
        sources={}
        for case in cases():
            source=case['source'];source_sha=digest(source)
            if source_sha in sources:continue
            label='new' if case['id'].startswith('new') else 'try' if case['id'].startswith('try') else 'bounds' if case['id'].startswith('bounds') else 'zero'
            folder=output/('build-'+label);folder.mkdir(mode=0o700)
            source_path=folder/'fixture.hepta';save(source_path,source)
            compile_owner=run_owned([sys.executable,'-I','-B',str(driver),'--compiler-root',str(root),'--compile-child',
                '--compiler-image',str(compiler),'--source',str(source_path),'--source-sha256',source_sha,'--driver-sha256',driver_sha,'--output',str(folder)],
                cwd=folder,env=helper_env,stdout_path=folder/'compile-owner.stdout.log',stderr_path=folder/'compile-owner.stderr.log',
                receipt_path=folder/'compile-owner.json',qualification_seconds=20,cleanup_seconds=3)
            record={'source_sha256':source_sha,'compile_owner':compile_owner}
            report['builds'][label]=record
            require(owner_ok(compile_owner,0) and compile_owner['status']=='OWNED_PROCESS_COMPLETED','original bounded compiler owner failed')
            obj=folder/'owned-extent-object.o';receipt=folder/'owned-extent-object.receipt.json';observation=json.loads(receipt.read_bytes())
            raw= obj.read_bytes();full=(folder/'owned-extent-object.output.bin').read_bytes()
            require(observation['source_unchanged'] is True and observation['forbidden_compiler_modules_loaded']==[]
                and observation['input_sha256']==source_sha and observation['artifact_sha256']==B3_SHA
                and observation['produced_sha256']==digest(raw) and len(raw)==observation['produced_bytes']
                and raw==full[:len(raw)],'actual original compiler bytes/receipt differ')
            inventory=inspect_owned_object(raw)
            readelf=observe_native_tool(folder,'owned-extent-readelf','readelf',['-W','-h','-S','-s','-r',obj])
            linked=folder/'allocator-observed.so'
            link=observe_native_tool(folder,'owned-extent-link','ld',['-m','elf_x86_64','-shared','-z','defs','-z','noexecstack','-z','relro','-z','now','--build-id=none','--wrap=calloc','--wrap=malloc','--wrap=free',obj,witness,'-lc','-o',linked])
            record.update(object_sha256=digest(raw),object_bytes=len(raw),compiler_receipt_sha256=file_hash(receipt),
                inspection=inventory,readelf=readelf,link=link,linked_sha256=file_hash(linked));sources[source_sha]=linked
        # Same legal general-Core owned source, only changed to the original flat
        # module name. Native owner must refuse before any output byte is changed.
        flat=output/'flat-refusal';flat.mkdir(mode=0o700)
        raw=owned_source(False).replace(b'v8 selfhost_elf\n',b'v8 selfhost\n',1)
        fp=flat/'fixture.hepta';save(fp,raw)
        flat_owner=run_owned([sys.executable,'-I','-B',str(driver),'--compiler-root',str(root),'--compile-child','--expect-refusal',
            '--compiler-image',str(compiler),'--source',str(fp),'--source-sha256',digest(raw),'--driver-sha256',driver_sha,'--output',str(flat)],
            cwd=flat,env=helper_env,stdout_path=flat/'compile-owner.stdout.log',stderr_path=flat/'compile-owner.stderr.log',
            receipt_path=flat/'compile-owner.json',qualification_seconds=20,cleanup_seconds=3)
        require(owner_ok(flat_owner,0) and flat_owner['status']=='OWNED_PROCESS_COMPLETED','actual flat refusal owner incomplete')
        flat_receipt=flat/'flat-owned-extent-refuse.receipt.json';fr=json.loads(flat_receipt.read_bytes())
        require(fr['source_unchanged'] is True and fr['output_unchanged'] is True and (flat/'flat-owned-extent-refuse.output.bin').read_bytes()==bytes([0xa5])*512,
            'original flat output changed')
        report['actual_flat_allocator_refusal']={'source_sha256':digest(raw),'compiler_receipt_sha256':file_hash(flat_receipt),'owner':flat_owner,'output_unchanged_bytes':512}
        for case in cases():
            vm=vm_observe(case);verify_vm(case,vm);source_sha=digest(case['source']);library=sources[source_sha];image_sha=file_hash(library)
            folder=output/case['id'];folder.mkdir(mode=0o700)
            output_path=folder/'external-output.bin';stats_path=folder/'allocator-counters.bin'
            request={'image':str(library.resolve()),'image_sha256':image_sha,'allocation_fail_at':case['allocation_fail_at'],
                'event_capacity':EVENT_CAPACITY,'output':str(output_path.resolve()),'counters':str(stats_path.resolve()),'return_encoding':'zero-extended-u32'}
            req=folder/'request.json';save_json(req,request)
            owner=run_owned([sys.executable,'-I','-B',str(CHILD.resolve()),str(req.resolve())],cwd=folder,env=helper_env,
                stdout_path=folder/'stdout.log',stderr_path=folder/'stderr.log',receipt_path=folder/'owner.json',qualification_seconds=20,cleanup_seconds=3)
            row={'case':case['id'],'source_sha256':source_sha,'vm_reference':vm,'native_owner':owner,'pass':False}
            report['cases'].append(row)
            expected=-signal.SIGILL if case['expected_trap'] else 0
            require(owner_ok(owner,expected),'actual original target owner return/cleanup differs')
            if case['expected_trap']:
                require(owner['status']=='QUALIFICATION_FAILED','expected raw allocation trap not observed')
                observed=None
            else:
                require(owner['status']=='OWNED_PROCESS_COMPLETED','normal target owner status')
                observed=json.loads((folder/'stdout.log').read_bytes())
                require(observed['status']=='returned' and observed['result_u64']==observed['core_u32']==case['expected_result']
                    and observed['abi_status']==0 and observed['image_sha256']==image_sha and not observed['forbidden_compiler_modules_loaded'],
                    'actual native returned status/full RAX/identity differs')
            out=output_path.read_bytes();stats=counters(stats_path)
            actual_events=[(e['operation'],e['bytes'],e['logical_allocation_id'],e['success']) for e in stats['events']]
            require(out.hex()==case['expected_output_hex'] and actual_events==case['expected_events']
                and stats['failure_index']==case['allocation_fail_at'] and stats['forced_failures']==case['expected_failed_allocations']
                and stats['foreign_frees']==stats['record_overflow']==stats['unexpected_libc_null']==stats['zero_size_calls']==stats['malloc_calls']==0,
                'actual allocator events or external output differs')
            for field in ('allocation_attempts','allocations','frees','peak_bytes','live_bytes'):
                require(stats[field]==case['expected_'+field],'actual allocator resource mismatch '+field)
            require(stats['calloc_calls']==case['expected_allocation_attempts'] and stats['events_replay_consistent'],'actual original calloc/free ledger mismatch')
            if not case['expected_trap']:
                require(stats['live_allocations']==stats['live_bytes']==0,'normal return retains allocation')
            require(file_hash(library)==image_sha and file_hash(CHILD)==pins[str(CHILD.relative_to(root))],
                'linked image or original witness child changed')
            row.update(native=observed,external_output_hex=out.hex(),allocator=stats,request_sha256=file_hash(req),
                owner_receipt_sha256=file_hash(folder/'owner.json'),allocation_trap_cleanup_claimed=False,pass_=True)
            row['pass']=True;row.pop('pass_')
            print(json.dumps({'case':case['id'],'status':'PASS','expected_raw_sigill':bool(case['expected_trap']),
                'allocations':stats['allocations'],'frees':stats['frees'],'peak_bytes':stats['peak_bytes'],'live_bytes_at_return_or_trap':stats['live_bytes']},sort_keys=True),flush=True)
        for capture in captures:capture.recheck()
        require(all(file_hash(root/p)==h for p,h in pins.items()) and file_hash(cold_report)==COLD_SHA and file_hash(nested)==NESTED_SHA and file_hash(compiler)==B3_SHA,
            'exact original source or predecessor custody changed')
        verify_root(root)
        require(len(report['cases'])==11 and all(row['pass'] is True for row in report['cases']) and len(report['builds'])==4,'complete finite fixture roster required')
        report.update(status='MATCHING_COLD_B3_OWNED_DIAGNOSTIC_EXTENT_FINITE_PASS',actual_compiler_calls=4,actual_flat_refusal_compiler_calls=1,actual_target_entries=11,
            normal_returns=7,expected_raw_sigill=4,all_successful_or_optional_failure_normal_returns_free_every_live_allocation=True,
            trap_cleanup_is_process_owner_only=True,diagnostic_body_execution_claimed=False)
    except BaseException as error:
        report['error']={'type':type(error).__name__,'message':str(error)};raise
    finally:save_json(output/'report.json',report)
    print(json.dumps({'status':report['status'],'report_sha256':file_hash(output/'report.json'),'compiler_calls':4,'flat_refusal_calls':1,'target_entries':11},sort_keys=True),flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--compiler-root',type=Path,required=True);p.add_argument('--cold-report',type=Path);p.add_argument('--output',type=Path);p.add_argument('--source-controls',action='store_true');p.add_argument('--compile-child',action='store_true');p.add_argument('--expect-refusal',action='store_true');p.add_argument('--compiler-image',type=Path);p.add_argument('--source',type=Path);p.add_argument('--source-sha256');p.add_argument('--driver-sha256');a=p.parse_args();root=a.compiler_root.resolve(strict=True)
    if a.compile_child:
        compile_child(root,a);return
    if a.source_controls:
        print(json.dumps(source_controls(root),sort_keys=True));return
    require(a.cold_report is not None and a.output is not None,'explicit matching-cold and fresh output required')
    actual(root,a.cold_report.resolve(strict=True),a.output.resolve())

if __name__=='__main__':main()
