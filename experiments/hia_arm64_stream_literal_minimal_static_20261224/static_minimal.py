"""Detached minimal move-wide source VM/static composition, no target execution."""
from pathlib import Path
import argparse,gzip,hashlib,io,itertools,json,struct,sys,zipfile
import z3
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from author import document
sha=lambda b:hashlib.sha256(b).hexdigest()
OLD=HERE.parent/'hia_arm64_stream_literal_static_20261224';sys.path.insert(0,str(OLD))
assert sha((OLD/'static_proof.py').read_bytes())=='305bd64dec4fcd2c6a26385f1be315c35568bd74c263dc4d2ec52a3e197faccf' and sha((OLD/'move_wide_minimality.py').read_bytes())=='1a4532b96b297e2e84e1bd198880b4f254aab6b1dcf12af5759b8bd44d3b6f72'
from static_proof import (graph,expected,unsat,calc,map_pack,mask,direct_decode as old_decode,BASE,MASK,BAD)
from move_wide_minimality import theorem
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program import verify_program,execute_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_machine_aarch64_elf import write_elf_object
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
PIN_SOURCE='9b6cd21353c8c4aff13724e72ed65ab6a9bb66f4ffd6e7a2f180a9f548d253ea';PIN_CORE='b646a672b3019d8e2143cb61328d6ffeee0637dc0655eaead1a392c7e84a7cab';PIN_OBJ='3130e800c02b738b0021c11c2ce9c987416e56274a24a21cbe77392f3384f0e6'
PINS={'actual-summary.json.gz':'6610876ed636af3e6b4d4ad688285871128a2173dc2168519df332469d5bf792','ACTUAL_STATIC_ONLY_EVIDENCE.zip':'e78849b5c93a726664704c4aa4ec245489f5cfc9c1c747c2f2a7fcf32d325538','move-wide-minimality.json':'2312132bd3ae52c237dd0e603159ea3f5221b37bc1a472dbb58969702b3dc8ce','move-wide-opportunity.json':'e7110634be1d85d89cd78ad1aa76534e7e9323c8147cdb4abc078b050b13a09c','independent-readback.json':'aeee42b229904c63dc14cad381fb8d543408b027a614ebe1b703a74aea46dace'}
def parent():
    d=OLD/'evidence';assert all(sha((d/k).read_bytes())==v for k,v in PINS.items())
    raw=gzip.decompress((d/'actual-summary.json.gz').read_bytes());assert sha(raw)=='12e7e1515e5061cd796f73f43c10b43bfdecd9c33a7037a15b7e4b0d1eda7e1a'
    v=json.loads(raw);assert v['actual_source_VM_all_input_word_proofs']==447 and v['actual_exact_prior_binary_machine_parity']==41 and v['new_target_executions']==v['native_helper_runtime_executions']==0
    with zipfile.ZipFile(io.BytesIO((d/'ACTUAL_STATIC_ONLY_EVIDENCE.zip').read_bytes())) as ar:
        obj=ar.read('STATIC_REFERENCE_OBJECTS.zip');assert sha(obj)==v['actual_reference_archive_sha256']=='1f5bb6008cda3406ef5583b3d85b065b4b338021467ece32872ed71ba031876b'
    old_lanes=json.loads((d/'move-wide-minimality.json').read_bytes());assert json.dumps(theorem(),sort_keys=True)==json.dumps(old_lanes['rows'],sort_keys=True)
    return v,obj,old_lanes
def exact_core():
    raw=(HERE/'stream_literal_minimal_a64.hepta').read_bytes();p=assemble_program(raw);assert raw==render_assembly(document()).encode() and sha(raw)==PIN_SOURCE and p.sha256==PIN_CORE
    old_raw=(OLD/'stream_literal_a64.hepta').read_bytes();assert sha(old_raw)=='06a2e0fd45a34fc1f0e3d7aedefe83b3414f008bfce6ff27262ef0bd044abddd';old=assemble_program(old_raw)
    a={f['name']:f for f in old.as_dict()['functions']};b={f['name']:f for f in p.as_dict()['functions']};same=[k for k in a if a[k]==b[k]]
    assert set(a)-set(same)=={'const_count','const_word'} and set(b)-set(a)=={'background_count','use_movn'} and len(same)==9
    return p,{'exact_unchanged_canonical_functions':{k:sha(json.dumps(a[k],sort_keys=True,separators=(',',':')).encode()) for k in sorted(same)},'changed':['const_count','const_word'],'new':['background_count','use_movn']}
def min_words(imm,dst):
    lanes=[(imm>>(16*i))&65535 for i in range(4)];z=[i for i,v in enumerate(lanes) if v!=0];n=[i for i,v in enumerate(lanes) if v!=65535]
    movn=max(1,len(n))<max(1,len(z));ids=(n if movn else z) or [0]
    words=[]
    for j,i in enumerate(ids):
        base=(0x92800000 if movn else 0xd2800000) if j==0 else 0xf2800000
        lane=(lanes[i]^65535) if movn and j==0 else lanes[i]
        words.append(base|(i<<21)|(lane<<5)|dst)
    return words

def decode(words,a,b):
    regs={0:a,1:b,31:z3.BitVecVal(0,64)}
    for i,w in enumerate(words):
        if w==0xd65f03c0:assert i==len(words)-1;return regs[0]
        d=w&31;k=w&0xff800000
        if k in (0xd2800000,0x92800000,0xf2800000):
            assert d<18;shift=(w>>21&3)*16;v=z3.BitVecVal((w>>5&65535)<<shift,64)
            if k==0xd2800000:regs[d]=v
            elif k==0x92800000:regs[d]=~v
            else:assert d in regs;regs[d]=(regs[d]&z3.BitVecVal(MASK^(65535<<shift),64))|v
            continue
        op=BASE[w&0xffe0fc00];u=(w>>5)&31;v=(w>>16)&31;assert d<18 and v<18 and (u<18 or (i==len(words)-2 and op==5 and d==0 and u==31));assert u in regs and v in regs
        regs[d]=calc(op,regs[u],regs[v])
    raise AssertionError('missing RET')
def changed_args(core,row):
    name,ops,ret=graph(core);needed={ret};after={}
    for slot in range(len(ops),0,-1):
        op,a,b,imm=ops[slot-1];after[slot]=set(needed)
        if slot+1 in needed:
            needed.remove(slot+1)
            if op!=7:needed.update((a,b))
    lo,hi=map_pack([0,1]+[63]*16);contexts=[]
    for opdata,t in zip(ops,row['actual_VM_step_trace']):
        op,a,b,imm=opdata;slot=t['slot'];assert 1<=slot<=len(ops)
        if op==7 and not t['dead']:
            ctx=[len(ops)|(slot<<6),7,imm,lo,hi,mask(after[slot])]
            contexts.append((slot,ctx,t,min_words(imm,t['actual_VM_dest'])))
        lo,hi=t['actual_VM_map']
    return contexts
def compose(core,row,results):
    name,ops,ret=graph(core);contexts=changed_args(core,row);by={x['slot']:x for x in results};assert set(by)=={x[0] for x in contexts}
    for slot,args,t,w in contexts:
        r=by[slot];assert r['exact_VM_step_arguments']==args and r['actual_new_VM_step_selector_results']==[len(w),*t['actual_VM_map'],*w,*([BAD]*(4-len(w)))]
    old=[int(w,16) for w in row['actual_VM_words']];words=[];at=0
    for t in row['actual_VM_step_trace']:
        n=t['actual_VM_count']
        if t['dead']:assert n==0;continue
        part=[int(w,16) for w in t['actual_VM_words']];assert old[at:at+n]==part
        if t['slot'] in by:
            v=by[t['slot']]['actual_new_VM_step_selector_results'];words+=v[3:3+v[0]]
        else:words+=part
        at+=n
    words+=old[at:]
    a,b=z3.BitVecs('min_a min_b',64);want=expected(ops,ret,a,b);assert unsat('prior_source_VM_word_equivalence',old_decode(old,a,b)==want)['UNSAT']
    proof=unsat('compounded_actual_changed_VM_literal_words_source_equivalence',decode(words,a,b)==want)
    return words,proof
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();import shutil;assert not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30))
    v,archive,prior_theorem=parent();core,identity=exact_core();d=core.as_dict();assert (len(d['functions']),sum(len(f['blocks']) for f in d['functions']),sum(len(b['ops']) for f in d['functions'] for b in f['blocks']))==(13,138,432)
    x=emit_program_aarch64_direct(core);y=emit_program_aarch64_direct(core);assert x.object_bytes==y.object_bytes and len(x.object_bytes)==40056 and sha(x.object_bytes)==PIN_OBJ
    e=Elf(x.object_bytes,1);rr=e.relocs('.rela.text',e.symbols);assert all(v[0]==283 and v[2]==0 and (v[1] in e.defs or v[1]=='abort') for v in rr.values()) and (len(e.defs),sum(v[1] in e.defs for v in rr.values()),sum(v[1]=='abort' for v in rr.values()))==(19,26,13)
    out.mkdir();(out/'planner-static.o').write_bytes(x.object_bytes);(out/'planner.core.json').write_bytes(core.canonical_bytes)
    calls=0
    def vm(fn,args):
        nonlocal calls
        calls+=1;r=execute_program(core,fn,args,max_steps=16384);assert r['status']=='returned' and len(r['values'])==1 and r['resources']['allocations']==0 and r['resources']['loans_started']==0;return r['values'][0]
    primitive=[]
    for k,cats in enumerate(itertools.product(range(3),repeat=4)):
        imm=sum((0 if c==0 else 65535 if c==1 else (0x1357+0x111*i))<<(16*i) for i,c in enumerate(cats));dst=k%18;words=min_words(imm,dst);n=vm('const_count',[imm]);q=[vm('const_word',[imm,dst,j]) for j in range(n+1)]
        assert n==len(words) and q==words+[BAD];primitive.append({'lane_categories':cats,'immediate':imm,'register':dst,'actual_VM_count':n,'actual_VM_words_plus_refusal':q})
    assert vm('const_word',[1,18,0])==BAD
    bad=[]
    for args in v['actual_source_VM_invalid_arguments']:
        assert vm('step',args)==BAD;bad.append(args)
    results=[];changed_count=0;before=after=0;byfamily={};target_archive=out/'STATIC_COMPOSITIONAL_REFERENCE_OBJECTS.zip'
    with zipfile.ZipFile(io.BytesIO(archive)) as ar,zipfile.ZipFile(target_archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        assert len(ar.namelist())==894
        for i,row in enumerate(v['actual_rows']):
            name=row['fixture_id'];prefix=f'{i:03}-{name}';raw=ar.read(prefix+'.core.json');c=verify_program(raw);assert c.sha256==row['core_sha256'] and c.canonical_bytes==raw
            old_obj=ar.read(prefix+'.o');old_text=struct.pack('<'+'I'*len(row['actual_VM_words']),*(int(w,16) for w in row['actual_VM_words']));assert sha(old_obj)==row['hosted_static_reference_object_sha256'] and sha(old_text)==row['actual_VM_text_sha256'] and Elf(old_obj,1).body(row['name'])==old_text
            new=[]
            for slot,args,t,want in changed_args(c,row):
                got=[vm('step',args+[q]) for q in range(7)];assert got==[len(want),*t['actual_VM_map'],*want,*([BAD]*(4-len(want)))]
                new.append({'slot':slot,'exact_VM_step_arguments':args,'actual_new_VM_step_selector_results':got,'old_actual_VM_literal_words':t['actual_VM_words']});changed_count+=1
            words,proof=compose(c,row,new);text=struct.pack('<'+'I'*len(words),*words);b=write_elf_object(text,[{'name':row['name'],'offset':0,'size':len(text),'global':True}],[])
            e=Elf(b,1);assert e.body(row['name'])==text and e.relocs('.rela.text',e.symbols)=={} and set(e.defs)=={row['name']}
            nold=len(old_text);nnew=len(text);assert nnew<=nold;before+=nold;after+=nnew
            family=byfamily.setdefault(row['family'],{'old_bytes':0,'new_bytes':0,'source_cases':0});family['old_bytes']+=nold;family['new_bytes']+=nnew;family['source_cases']+=1
            results.append({'fixture_id':name,'family':row['family'],'core_sha256':c.sha256,'actual_changed_literal_VM_results':new,'old_word_stream_sha256':sha(old_text),'composed_new_words':[f'{w:08x}' for w in words],'composed_text_sha256':sha(text),'new_composed_all_input_proof':proof,'old_text_bytes':nold,'new_text_bytes':nnew,'hosted_static_reference_object_sha256':sha(b),'hosted_static_reference_object_bytes':len(b),'unchanged_nonliteral_and_dead_rows_reexecuted':False})
            for suffix,data in (('.o',b),('.core.json',raw)):
                zi=zipfile.ZipInfo(prefix+suffix);zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,data)
            if i%64==0:print('static compositional',i+1,'of447; actual changed VM queries',calls,flush=True)
    assert len(results)==447 and changed_count==344 and before-after==156 and byfamily['prior-native-binary']['old_bytes']==byfamily['prior-native-binary']['new_bytes'] and byfamily['new-wide-literal']['old_bytes']==byfamily['new-wide-literal']['new_bytes'] and byfamily['prior-constant']['old_bytes']==5916 and byfamily['prior-constant']['new_bytes']==5760
    v={'schema':'hepta.audit.hia-aarch64-stream-literal-minimal.static.v1','exact_parent_commit':'c6a522779e539ba872a9f37cf88783eff1b763c4','exact_parent_pins':PINS,'exact_parent_canonical_function_identity':identity,'source_sha256':PIN_SOURCE,'source_core_sha256':PIN_CORE,'actual_direct_helper_object_sha256':PIN_OBJ,'actual_direct_helper_object_bytes':40056,'actual_duplicate_direct_helper_object_equal':True,'actual_static_helper_symbols':19,'actual_static_internal_CALL26':26,'actual_static_external_abort_CALL26':13,'actual_changed_source_VM_calls':calls,'actual_changed_VM_live_literal_contexts':changed_count,'actual_changed_literal_primitive_results':primitive,'actual_static_category_proofs_replayed':len(prior_theorem['rows']),'actual_static_lower_bound_proofs_replayed':prior_theorem['actual_static_lane_coverage_lower_bound_proofs'],'actual_source_VM_invalid_controls':bad,'actual_composed_source_graphs':447,'actual_complete_old_word_proofs_replayed':447,'actual_complete_composed_new_word_proofs':447,'actual_hosted_static_reference_objects':447,'actual_old_total_text_bytes':before,'actual_new_composed_text_bytes':after,'actual_exact_static_size_reduction_bytes':before-after,'by_family':byfamily,'actual_reference_archive_sha256':sha(target_archive.read_bytes()),'actual_rows':results,'new_full_source_VM_plan_executions':0,'unchanged_rows_reexecuted':False,'native_helper_runtime_executions':0,'new_target_executions':0,'physical_execution':False,'production':False}
    (out/'summary.json').write_text(json.dumps(v,sort_keys=True,indent=2)+'\n');print({k:x for k,x in v.items() if type(x) in (int,bool)},byfamily)
if __name__=='__main__':main()
