"""Static source/encoding qualification only; never launch generated native code."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,struct,sys,zipfile
import z3
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from author import document
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program import verify_program,execute_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_machine_aarch64_elf import write_elf_object
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
sha=lambda b:hashlib.sha256(b).hexdigest();MASK=(1<<64)-1;BAD=MASK
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
BASE={0x8b000000:1,0xcb000000:2,0x9b007c00:3,0x8a000000:4,0xaa000000:5,0xca000000:6}
PIN_SOURCE='06a2e0fd45a34fc1f0e3d7aedefe83b3414f008bfce6ff27262ef0bd044abddd';PIN_CORE='55855efa660160702cd899a59de0509232f9862340e8d18db2e9cc73e8a207fd';PIN_OBJ='09534c7fd9db2a2346013ecb82d59b5d28a0fdca85c837a22330eda82aeef910'
OLD_SRC='089e09ebcf1cf503203773fa3e5c3080351024d94312ec737e427bd9c4c7b93e'
OLD_CONST='4f8c222b6093129af41a6d4a61fc9a26108556340e80567a438f1960c55d05ef'
OLD_RAW_PLAN='3b8bbc0d2d1f96811ee32cd10ddeaaa1f01638e3' # exact Git blob identity
def calc(op,a,b):return {1:lambda:a+b,2:lambda:a-b,3:lambda:a*b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[op]()
def unsat(label,formula,assumptions=()):
    q=z3.Solver();q.set(timeout=10000);q.add(*assumptions,z3.Not(formula));assert q.check()==z3.unsat,label
    return {'label':label,'UNSAT':True,'query_sha256':sha(q.sexpr().encode())}
def abstract_proofs():
    imm=z3.BitVec('imm64',64);dst=z3.BitVec('dst',32);lanes=[z3.Extract(16*i+15,16*i,imm) for i in range(4)];reports=[]
    for mask in range(16):
        selected=[i for i in range(4) if (mask>>i)&1] or [0];values=[z3.ZeroExt(16,lanes[i]) for i in selected]
        cond=[z3.ULE(dst,17)]+[lanes[i]!=0 if (mask>>i)&1 else lanes[i]==0 for i in range(4)]
        words=[z3.BitVecVal(0xd2800000 if j==0 else 0xf2800000,32)|(z3.BitVecVal(i,32)<<21)|(values[j]<<5)|dst for j,i in enumerate(selected)]
        decoded=z3.BitVecVal(0,64);checks=[]
        for j,(i,w) in enumerate(zip(selected,words)):
            checks.extend([(w&z3.BitVecVal(0xff800000,32))==z3.BitVecVal(0xd2800000 if j==0 else 0xf2800000,32),z3.Extract(4,0,w)==z3.Extract(4,0,dst),z3.Extract(22,21,w)==i,z3.Extract(20,5,w)==lanes[i]])
            v=z3.ZeroExt(48,z3.Extract(20,5,w))<<(16*i)
            decoded=v if j==0 else (decoded&z3.BitVecVal(MASK^(65535<<(16*i)),64))|v
        reports.append(unsat('literal-mask-'+str(mask),z3.And(decoded==imm,*checks),cond))
    # Abstract selection property of the source algorithm: an available
    # candidate is either an empty 63 field or a dead previous SSA value.
    fields=[z3.BitVec('r'+str(i),6) for i in range(18)];after=z3.BitVec('live_after',64)
    live=[(z3.LShR(after,z3.ZeroExt(58,x))&1)!=0 for x in fields]
    out=z3.BitVec('output',6);candidate=[z3.Or(x==63,z3.Not(v)) for x,v in zip(fields,live)]
    chosen=z3.IntVal(31)
    for i in reversed(range(18)):chosen=z3.If(candidate[i],i,chosen)
    reports.append(unsat('constant-available-register-selected-without-live-clobber',z3.And(chosen>=0,chosen<18,*[z3.Implies(z3.And(fields[i]!=63,live[i]),chosen!=i) for i in range(18)]),[z3.Or(*candidate)]))
    reports.append(unsat('constant-full-live-map-explicit-refusal',chosen==31,[z3.Not(z3.Or(*candidate))]))
    new=[z3.If(chosen==i,out,fields[i]) for i in range(18)]
    reports.append(unsat('constant-map-insert-unique-and-old-live-identities-retained',z3.And(*[z3.Implies(chosen==i,new[i]==out) for i in range(18)],*[z3.Implies(chosen!=i,new[i]==fields[i]) for i in range(18)],*[z3.Implies(chosen==i,z3.And(*[new[j]!=out for j in range(18) if j!=i])) for i in range(18)]),[z3.Or(*candidate),*[x!=out for x in fields]]))
    bit=z3.BitVecVal(1,64)<<z3.ZeroExt(58,out);before=z3.If((after&bit)!=0,after^bit,after)
    reports.append(unsat('constant-backwards-frontier-removes-only-output',z3.And((before&bit)==0,(before&~bit)==(after&~bit))))
    return reports
def from_old(row):
    d=row['desc'];mode=row['mode'];x=row['literal_a'];y=row['literal_b'];ops=[((d>>(6+9*i))&7,(d>>(9+9*i))&7,(d>>(12+9*i))&7) for i in range(d&7)];ret=(d>>3)&7
    params=[{'name':'a','type':'u64'},{'name':'b','type':'u64'}];names=['a','b']+['v'+str(i) for i in range(len(ops))];body=[]
    for i,v in enumerate((x,y)):
        if mode&(1<<i):names[i]='literal'+str(i);body.append({'op':'const','args':[],'out':[{'name':names[i],'type':'u64'}],'attrs':{'value':v}})
    body += [{'op':OP[op],'args':[names[a],names[b]],'out':[{'name':names[i+2],'type':'u64'}],'attrs':{}} for i,(op,a,b) in enumerate(ops)]
    return verify_program({'schema':'hepta.hia.program.v8','module':'dag_constant_fixture','exports':[row['name']],'functions':[{'name':row['name'],'params':params,'returns':['u64'],'effects':[],'entry':'entry','blocks':[{'id':'entry','params':params,'ops':body,'term':{'op':'ret','values':[names[ret]]}}]}]})
def from_wide(seed):
    params=[{'name':'a','type':'u64'},{'name':'b','type':'u64'}];body=[];last='a'
    for i in range(32):
        name='v'+str(i)
        if i%4 in (0,2):
            v=(0x9e3779b97f4a7c15*(i+1+seed)&MASK) if ((i+seed)%3) else 0
            body.append({'op':'const','args':[],'out':[{'name':name,'type':'u64'}],'attrs':{'value':v}})
        else:
            body.append({'op':OP[(i+seed)%6+1],'args':[last,'v'+str(i-1) if i%4==1 else 'b'],'out':[{'name':name,'type':'u64'}],'attrs':{}});last=name
    name='wide_literal_'+str(seed)
    return verify_program({'schema':'hepta.hia.program.v8','module':'wide_literal_fixture','exports':[name],'functions':[{'name':name,'params':params,'returns':['u64'],'effects':[],'entry':'entry','blocks':[{'id':'entry','params':params,'ops':body,'term':{'op':'ret','values':[last]}}]}]})
def graph(core):
    f=core.as_dict()['functions'][0];b=f['blocks'][0];slots={p['name']:i for i,p in enumerate(f['params'])};ops=[]
    assert len(slots)==2 and len(b['ops'])<=32 and len(b['ops'])>=1
    for o in b['ops']:
        if o['op']=='const':ops.append((7,0,0,o['attrs']['value']))
        else:ops.append((next(k for k,v in OP.items() if v==o['op']),*[slots[v] for v in o['args']],0))
        slots[o['out'][0]['name']]=len(slots)
    return f['name'],ops,slots[b['term']['values'][0]]
def map_pack(fields):return tuple(sum(v<<(6*i) for i,v in enumerate(fields[j:j+9])) for j in (0,9))
def mask(s):return sum(1<<i for i in s)
def direct_decode(words,a,b):
    regs={0:a,1:b,31:z3.BitVecVal(0,64)}
    for i,w in enumerate(words):
        if w==0xd65f03c0:assert i==len(words)-1;return regs[0]
        d=w&31;k=w&0xff800000
        if k in (0xd2800000,0xf2800000):
            assert d<18;shift=(w>>21&3)*16;v=z3.BitVecVal((w>>5&65535)<<shift,64)
            if k==0xd2800000:regs[d]=v
            else:assert d in regs;regs[d]=(regs[d]&z3.BitVecVal(MASK^(65535<<shift),64))|v
            continue
        op=BASE[w&0xffe0fc00];u=(w>>5)&31;v=(w>>16)&31;assert d<18 and v<18 and (u<18 or (i==len(words)-2 and op==5 and d==0 and u==31));assert u in regs and v in regs
        regs[d]=calc(op,regs[u],regs[v])
    raise AssertionError('missing RET')
def expected(ops,ret,a,b):
    vals=[a,b]
    for op,x,y,imm in ops:vals.append(z3.BitVecVal(imm,64) if op==7 else calc(op,vals[x],vals[y]))
    return vals[ret]
def evaluate_graph(vm,core):
    name,ops,ret=graph(core);n=len(ops);needed={ret};af={};be={}
    for slot in range(n,0,-1):
        op,a,b,imm=ops[slot-1];row=op|(a<<3)|(b<<9);af[slot]=set(needed)
        if slot+1 in needed:
            needed.remove(slot+1)
            if op!=7:needed.update((a,b))
        be[slot]=set(needed);assert vm('frontier',[n,slot,row,mask(af[slot])])==mask(needed)
    fields=[0,1]+[63]*16;lo,hi=map_pack(fields);assert (vm('initial',[0]),vm('initial',[1]))==(lo,hi);words=[];steps=[]
    for slot,(op,a,b,imm) in enumerate(ops,1):
        assert all(v in fields for v in be[slot]);row=op|(a<<3)|(b<<9);args=[n|(slot<<6),row,imm,lo,hi,mask(af[slot])];got=[vm('step',args+[q]) for q in range(7)]
        if slot+1 not in af[slot]:
            assert got==[0,lo,hi,BAD,BAD,BAD,BAD];steps.append({'slot':slot,'dead':True,'actual_VM_count':0,'actual_VM_map':[lo,hi]});continue
        ia=ib=31;dest=31
        if op!=7:
            ia=fields.index(a);ib=fields.index(b)
            if a not in af[slot]:dest=ia
            elif b not in af[slot]:dest=ib
        if dest==31:
            candidates=[i for i,v in enumerate(fields) if i not in (ia,ib) and (v==63 or v not in af[slot])]
            if not candidates:
                assert got==[BAD]*7
                return {'explicit_register_pressure_refusal':True,'slot':slot}
            dest=candidates[0]
        if op==7:
            indices=[i for i in range(4) if (imm>>(16*i))&65535] or [0]
            want=[(0xd2800000 if j==0 else 0xf2800000)|(i<<21)|(((imm>>(16*i))&65535)<<5)|dest for j,i in enumerate(indices)]
        else:
            base=next(k for k,v in BASE.items() if v==op);want=[base|(ib<<16)|(ia<<5)|dest]
        fields[dest]=slot+1;lo,hi=map_pack(fields)
        assert got==[len(want),lo,hi,*want,*([BAD]*(4-len(want)))] and all(v in fields for v in af[slot])
        words+=got[3:3+len(want)];steps.append({'slot':slot,'dead':False,'actual_VM_count':len(want),'actual_VM_map':[lo,hi],'actual_VM_dest':dest,'actual_VM_words':[f'{w:08x}' for w in want]})
    r=fields.index(ret);tail=[vm('finish',[n,ret,lo,hi,q]) for q in range(3)]
    assert tail==([1,0xd65f03c0,BAD] if r==0 else [2,0xaa0003e0|(r<<16),0xd65f03c0]);words+=tail[1:1+tail[0]]
    a,b=z3.BitVecs('src_a src_b',64);got=direct_decode(words,a,b);want=expected(ops,ret,a,b);q=unsat('actual_VM_stream_words_to_exact_core_graph',got==want)
    return {'explicit_register_pressure_refusal':False,'name':name,'core_sha256':core.sha256,'ops':len(ops),'literal_ops':sum(x[0]==7 for x in ops),'dead_literal_ops':sum(ops[x['slot']-1][0]==7 and x['dead'] for x in steps),'actual_VM_words':[f'{w:08x}' for w in words],'actual_VM_step_trace':steps,'independent_all_input_proof':q}
def main():
    p=argparse.ArgumentParser()
    for k in ('const-corpus','raw-front','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();assert not out.exists();import shutil;assert shutil.disk_usage(out.parent).free>=int(3.5*(1<<30))
    old=HERE.parent/'hia_arm64_authored_stream_register_dag_20261224/author.py';assert sha(old.read_bytes())==OLD_SRC
    src=(HERE/'stream_literal_a64.hepta').read_bytes();p=assemble_program(src);d=p.as_dict();assert src==render_assembly(document()).encode() and sha(src)==PIN_SOURCE and p.sha256==PIN_CORE and (len(d['functions']),sum(len(f['blocks']) for f in d['functions']),sum(len(b['ops']) for f in d['functions'] for b in f['blocks']))==(11,128,407)
    x=emit_program_aarch64_direct(p);y=emit_program_aarch64_direct(p);assert x.object_bytes==y.object_bytes and len(x.object_bytes)==36944 and sha(x.object_bytes)==PIN_OBJ;elf=Elf(x.object_bytes,1);rels=elf.relocs('.rela.text',elf.symbols);assert all(v[0]==283 and v[2]==0 and (v[1] in elf.defs or v[1]=='abort') for v in rels.values()) and (len(elf.defs),sum(v[1] in elf.defs for v in rels.values()),sum(v[1]=='abort' for v in rels.values()))==(17,20,11)
    proof=abstract_proofs();out.mkdir();(out/'planner-static.o').write_bytes(x.object_bytes);(out/'planner.core.json').write_bytes(p.canonical_bytes)
    prior=a.const_corpus.read_bytes();assert sha(prior)==OLD_CONST;old_const=json.loads(prior);assert len(old_const['actual_cases'])==394
    raw_plan=HERE.parent/'hia_arm64_raw_native_source_object_20261224/evidence/partial-summary.json';q=raw_plan.read_bytes();assert hashlib.sha1(b'blob '+str(len(q)).encode()+b'\0'+q).hexdigest()==OLD_RAW_PLAN;old_raw=json.loads(q);assert len(old_raw['actual_planned_cases'])==41
    calls=0
    def vm(fn,args):
        nonlocal calls
        calls+=1;r=execute_program(p,fn,args,max_steps=16384);assert r['status']=='returned' and len(r['values'])==1 and r['resources']['allocations']==0 and r['resources']['loans_started']==0;return r['values'][0]
    # Constant materialization primitive across all masks/registers,
    # plus invalid selectors (actual interpretation of new HIA Core only).
    primitive=0
    for k in range(16):
        imm=sum((0x1357+0x111*i)<<(16*i) for i in range(4) if (k>>i)&1);lanes=[i for i in range(4) if (k>>i)&1] or [0];assert vm('const_count',[imm])==len(lanes)
        for dest in range(18):
            for j,i in enumerate(lanes):
                w=vm('const_word',[imm,dest,j]);assert w==((0xd2800000 if j==0 else 0xf2800000)|(i<<21)|(((imm>>(16*i))&65535)<<5)|dest);primitive+=1
            assert vm('const_word',[imm,dest,len(lanes)])==BAD
    assert vm('const_word',[1,18,0])==BAD
    bad=[]
    lo=vm('initial',[0]);hi=vm('initial',[1]);ctrl=1|(1<<6)
    for args in ([ctrl,1|(1<<9),1,lo,hi,4,0],[ctrl,7|(1<<3),0,lo,hi,4,0],[ctrl,7,1,lo,hi,4,7],[ctrl,7,1,lo,hi,8,0],[0,7,1,lo,hi,4,0],[ctrl,7,1,0,hi,4,0]):
        assert vm('step',list(args))==BAD;bad.append(args)
    work=[]
    for row in old_const['actual_cases']:
        c=from_old(row);assert c.sha256==row['core_sha256'];work.append(('prior-constant',row['name'],c,row))
    for row in old_raw['actual_planned_cases']:
        b=(a.raw_front/(row['name']+'.hepta')).read_bytes();assert sha(b)==row['source_sha256'];c=assemble_program(b);assert c.sha256==row['core_sha256'];work.append(('prior-native-binary',row['name'],c,row))
    for seed in range(12):
        c=from_wide(seed);work.append(('new-wide-literal',graph(c)[0],c,None))
    results=[];proof_count=parity=0;old_text=new_text=0;refusals=0;archive=out/'STATIC_REFERENCE_OBJECTS.zip'
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for i,(family,name,c,old) in enumerate(work):
            r=evaluate_graph(vm,c);r.update(family=family,fixture_id=name)
            assert not r['explicit_register_pressure_refusal'];proof_count+=1
            raw=struct.pack('<'+'I'*len(r['actual_VM_words']),*(int(w,16) for w in r['actual_VM_words']))
            if family=='prior-native-binary':
                assert r['actual_VM_words']==old['actual_guest_words'];parity+=1
            if family=='prior-constant':old_text+=4*len(old['words']);new_text+=len(raw)
            b=write_elf_object(raw,[{'name':r['name'],'offset':0,'size':len(raw),'global':True}],[]);e=Elf(b,1);assert e.body(r['name'])==raw and set(e.defs)=={r['name']} and e.relocs('.rela.text',e.symbols)=={}
            r.update(hosted_static_reference_object_sha256=sha(b),hosted_static_reference_object_bytes=len(b),actual_VM_text_sha256=sha(raw))
            for suffix,data in (('.o',b),('.core.json',c.canonical_bytes)):
                zi=zipfile.ZipInfo(f'{i:03}-{name}'+suffix);zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,data)
            results.append(r)
            if i%64==0:print('source VM static proof',i+1,'of',len(work),'queries',calls,flush=True)
    assert proof_count==447 and parity==41
    v={'schema':'hepta.audit.hia-aarch64-stream-literal-static.v1','source_sha256':PIN_SOURCE,'source_core_sha256':PIN_CORE,'actual_direct_helper_object_sha256':PIN_OBJ,'actual_direct_helper_object_bytes':36944,'actual_duplicate_direct_helper_object_equal':True,'actual_static_helper_symbol_definitions':len(elf.defs),'actual_static_internal_CALL26':20,'actual_static_abort_CALL26':11,'source_abstract_proof_queries':proof,'actual_source_VM_calls':calls,'actual_source_VM_literal_word_cases':primitive,'actual_source_VM_malformed_refusals':len(bad),'actual_source_VM_invalid_arguments':bad,'actual_exact_prior_constant_corpus':394,'actual_exact_prior_binary_machine_parity':parity,'actual_new_wide_literal_sources':12,'actual_source_VM_all_input_word_proofs':proof_count,'actual_static_hosted_reference_objects':len(results),'actual_prior_constant_old_text_bytes':old_text,'actual_new_stream_literal_VM_text_bytes':new_text,'actual_reference_archive_sha256':sha(archive.read_bytes()),'actual_rows':results,'native_helper_runtime_executions':0,'new_target_executions':0,'physical_execution':False,'production':False}
    (out/'summary.json').write_text(json.dumps(v,sort_keys=True,indent=2)+'\n');print({k:x for k,x in v.items() if type(x) in (int,bool)})
if __name__=='__main__':main()
