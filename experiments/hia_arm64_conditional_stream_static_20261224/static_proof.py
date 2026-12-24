"""Exact native raw conditional rows to new A64 source VM + static proofs only."""
from pathlib import Path
import argparse,base64,gzip,hashlib,json,struct,sys,zipfile
import z3
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from author import document
from hepta.hia_agent_assembly import assemble_program,assemble_program_with_map,render_assembly
from hepta.hia_program import execute_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_machine_aarch64_elf import write_elf_object
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
sha=lambda b:hashlib.sha256(b).hexdigest();MASK=(1<<64)-1;BAD=MASK
PINS={'output/report.json':'d230a8a81def901caa52028f386228fb677fe3473542dc14e6ef0817c38339c9','output/controls.json':'e015c9880e81bf4b1e71224e2dad0f4e47ac3eedb0a12fa04bd69864d6ead5d1','output/all-traces.json.gz':'461a1ba344f5ff8f618aeb223ec1912b5f29981c7e78177e46289dd8a6abf10c','publish/fixture-manifest.json':'2f1738a62b8f3873ae2227ebd24a1d7e68eb7f53c59ab0afb14583d2150ac214','publish/fixtures.json.gz':'17e896a2a471ee7b298c60b2e8d694aef133dd76c0f12e579c29eca7f9b6259c'}
TRACE='2fc896de8b10bf37b17016b229a1af7584e8625017d8d761864659d31d7cb49c'
X64_1804='83535924147e0edcae16e060c06da81e3f7084794c9a76f1ffb4c13d23801805';X64_1825='b71f156fa18cf517d9ce905de0edb548fe0ec2792a68ff9945b502c1574f7b1d'
PIN_SOURCE='f91e6e0dd97ea7f3a364f6c4d3e57a5c4e4d8041cdfd19a5371c7f474ae5a88c';PIN_CORE='d05c1224207bfae8ccccb86c97cf9551a4d441c34e8bd364f6336b7acb551028';PIN_OBJ='2c411d36d5a029167b53bcf9f5ac92ae6823647edcdbe737c6e0bef8a27b9c90'
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
BASE={0x8b000000:1,0xcb000000:2,0x9b007c00:3,0x8a000000:4,0xaa000000:5,0xca000000:6}
def pure_graph(core):
    doc=core.as_dict();assert len(doc['functions'])==1;f=doc['functions'][0];assert f['returns']==['u64'] and f['effects']==[] and [x['type'] for x in f['params']]==['u64']*4 and doc['exports']==[f['name']] and len(f['blocks'])==1
    b=f['blocks'][0];assert b['params']==f['params'];slots={p['name']:i for i,p in enumerate(f['params'])};rows=[];i=0;opl=b['ops']
    while i<len(opl):
        o=opl[i];kind=o['op']
        if kind in OP.values():
            assert len(o['args'])==2 and len(o['out'])==1 and o['out'][0]['type']=='u64' and o['attrs']=={}
            row=[next(k for k,v in OP.items() if v==kind),slots[o['args'][0]],slots[o['args'][1]],0,0];i+=1
        else:
            signed=False
            if kind=='int.cast':
                assert i+3<len(opl);u,v,cmp,sel=opl[i:i+4]
                assert all(x['op']=='int.cast' and x['attrs']=={'mode':'wrap'} and len(x['args'])==1 and len(x['out'])==1 and x['out'][0]['type']=='i64' for x in (u,v))
                assert cmp['args']==[u['out'][0]['name'],v['out'][0]['name']];ab=[slots[u['args'][0]],slots[v['args'][0]]];signed=True;i+=4
            else:
                cmp,sel=opl[i:i+2];ab=[slots[v] for v in cmp['args']];i+=2
            assert cmp['op']=='compare.lt' and cmp['attrs']=={} and cmp['out'][0]['type']=='bool' and sel['op']=='select' and sel['attrs']=={} and len(sel['args'])==3 and sel['args'][0]==cmp['out'][0]['name'] and sel['out'][0]['type']=='u64'
            row=[8 if signed else 7,*ab,slots[sel['args'][1]],slots[sel['args'][2]]];o=sel
        slots[o['out'][0]['name']]=len(slots);rows.append(row)
    assert 4<=len(rows)<=8 and b['term']['op']=='ret' and len(b['term']['values'])==1
    return f['name'],rows,slots[b['term']['values'][0]]
def packrow(r):return sum(x<<(4*i) for i,x in enumerate(r))
def load_sources(front,old,new):
    assert all(sha((front/k).read_bytes())==h for k,h in PINS.items()) and sha(old.read_bytes())==X64_1804 and sha(new.read_bytes())==X64_1825
    x=json.loads(gzip.decompress(old.read_bytes()));y=json.loads(gzip.decompress(new.read_bytes()));older=x['actual_sources'];recent=y['actual_sources'];assert len(older)==59 and len(recent)==61 and set(older)<=set(recent)
    rep=json.loads((front/'output/report.json').read_bytes());ctrl=json.loads((front/'output/controls.json').read_bytes());raw=gzip.decompress((front/'output/all-traces.json.gz').read_bytes());assert sha(raw)==TRACE==rep['raw_trace_sha256'];tr=json.loads(raw)
    man=json.loads((front/'publish/fixture-manifest.json').read_bytes());b=gzip.decompress((front/'publish/fixtures.json.gz').read_bytes());assert sha(b)==man['raw_sha256'];files=json.loads(b);assert set(files)=={z['path'] for z in man['files']} and all(len(base64.b64decode(files[z['path']]))==z['bytes'] and sha(base64.b64decode(files[z['path']]))==z['sha256'] and base64.b64decode(files[z['path']])==(front/'output'/z['path']).read_bytes() for z in man['files'])
    rows=[];cores={}
    for z in ctrl['sources']:
        name=z['name'];r=tr['raw'][z['raw_id']];body=bytes.fromhex(r['raw_hex']);assert body==(front/'output'/(name+'.hepta')).read_bytes() and sha(body)==z['source_sha256']==r['source_sha256'] and not r['partial_discarded']
        trace=r['trace'];assert len(trace)==len(body) and all(t[0]==i and t[1]==body[i] for i,t in enumerate(trace)) and all(t[3]==u[2] for t,u in zip(trace,trace[1:]))
        ev=r['name_events']['3'];lo,hi=ev['start'],ev['end'];sym=body[lo:hi].decode('ascii');assert ev['word']==3|(1<<8)|(lo<<16)|(hi<<32) and [t[0] for t in trace if t[4]==ev['word']]==[hi]
        c,mp=assemble_program_with_map(body);assert mp==z['ordinary_source_map'] and c.sha256==z['core_sha256'] and c.canonical_bytes==(front/'output'/(name+'.core.json')).read_bytes()
        symbol,ops,ret=pure_graph(c);assert symbol==sym;desc=z['native_descriptor'];assert desc['actual_header']==len(ops)|(ret<<4) and desc['actual_row_count']==len(ops)==r['actual_rows'] and desc['native_rows']==[packrow(w) for w in ops] and desc['typed_return']==ret*8+1 and z['ordinary_descriptor_oracle']==[desc['actual_header'],*desc['native_rows']]
        q=recent[name];assert q['ordinary_ops']==ops and q['ordinary_return']==ret and q['native_rows']==desc['native_rows'] and q['native_header']==desc['actual_header'] and q['core_sha256']==c.sha256 and q['source_sha256']==sha(body) and q['actual_backward_trace']==z['actual_native_planner_backward']
        if name in older:
            u=older[name];assert all(u[k]==q[k] for k in ('ordinary_ops','ordinary_return','native_rows','core_sha256','source_sha256','actual_backward_trace')) and z['historical_1804_exact'] and q['historical_1804_exact']
        else:assert not z['historical_1804_exact'] and not q['historical_1804_exact']
        for x in z['actual_header_equality']:assert x['actual_equal'] and tr['pairs'][x['pair_id']]['actual_result']==1
        for x in z['actual_bindings']:
            ev1=r['name_events'][str(x['role'])];v=body[ev1['start']:ev1['end']];bi=tr['bindings'][x['lookup_id']];assert v==bytes.fromhex(x['hex'])==bytes.fromhex(tr['lexical'][bi['candidate_lex_id']]['raw_hex']) and bi['result']==x['actual_slot']
        rows.append({'fixture_id':name,'source_symbol':symbol,'raw_source_sha256':sha(body),'core_sha256':c.sha256,'raw_id':z['raw_id'],'native_name_event':ev,'native_descriptor':desc,'ordinary_ops':ops,'ordinary_return':ret,'historical_1804_exact':name in older,'prior_x64_backward_trace':q['actual_backward_trace']});cores[name]=c
    assert len(rows)==61 and sum(r['historical_1804_exact'] for r in rows)==59 and len(ctrl['negative_raw'])==13 and all(x['no_descriptor'] for x in ctrl['negative_raw']) and len(ctrl['semantic_controls'])==13 and all(x['no_descriptor'] for x in ctrl['semantic_controls'])
    return rows,cores
def calc(op,a,b):return {1:lambda:a+b,2:lambda:a-b,3:lambda:a*b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[op]()
def flags(a,b):
    r=a-b;N=z3.Extract(63,63,r)==1;C=z3.Extract(64,64,z3.ZeroExt(1,a)+z3.ZeroExt(1,~b)+z3.BitVecVal(1,65))==1
    V=z3.And(z3.Extract(63,63,a)!=z3.Extract(63,63,b),z3.Extract(63,63,a)!=z3.Extract(63,63,r));return N,C,V
def unsat(label,formula,assumptions=()):
    q=z3.Solver();q.set(timeout=10000);q.add(*assumptions,z3.Not(formula));assert q.check()==z3.unsat,label;return {'label':label,'actual_result':'UNSAT','query_sha256':sha(q.sexpr().encode())}
def machine_proofs():
    a,b,c,d=z3.BitVecs('cmp_a cmp_b sel_c sel_d',64);N,C,V=flags(a,b);r=[unsat('actual_SUBS_carry_LO_equivalence',z3.Not(C)==z3.ULT(a,b)),unsat('actual_SUBS_NxorV_LT_equivalence',z3.Xor(N,V)==(a<b))]
    r+=[unsat('CSEL_unsigned_exact_arbitrary_values',z3.If(z3.Not(C),c,d)==z3.If(z3.ULT(a,b),c,d)),unsat('CSEL_signed_exact_arbitrary_values',z3.If(z3.Xor(N,V),c,d)==z3.If(a<b,c,d))]
    live=[z3.Bool('live'+str(i)) for i in range(18)];selected=z3.IntVal(31)
    for i in reversed(range(18)):selected=z3.If(live[i],selected,i)
    r.append(unsat('at_most11_prior_values_on_18_registers_no_pressure_and_live_preservation',z3.And(selected>=0,selected<18,*[z3.Implies(live[i],selected!=i) for i in range(18)]),[z3.PbLe([(x,1) for x in live],11)]))
    return r
def expected(ops,ret,values):
    v=list(values)
    for op,a,b,c,d in ops:v.append(calc(op,v[a],v[b]) if op<=6 else z3.If(z3.ULT(v[a],v[b]) if op==7 else v[a]<v[b],v[c],v[d]))
    return v[ret]
def decode(words,values):
    regs={**dict(enumerate(values)),31:z3.BitVecVal(0,64)};flag=None
    for i,w in enumerate(words):
        if w==0xd65f03c0:assert flag is None and i==len(words)-1;return regs[0]
        dst=w&31;a=w>>5&31;b=w>>16&31
        if w&0xffe0fc1f==0xeb00001f:
            assert flag is None and a<18 and b<18 and a in regs and b in regs;flag=flags(regs[a],regs[b]);continue
        if w&0xffe00c00==0x9a800000:
            cond=(w>>12)&15;assert flag is not None and cond in (3,11) and dst<18 and a<18 and b<18 and a in regs and b in regs
            N,C,V=flag;regs[dst]=z3.If(z3.Not(C) if cond==3 else z3.Xor(N,V),regs[a],regs[b]);flag=None;continue
        assert flag is None;op=BASE[w&0xffe0fc00];assert dst<18 and b<18 and (a<18 or (i==len(words)-2 and op==5 and a==31 and dst==0)) and a in regs and b in regs
        regs[dst]=calc(op,regs[a],regs[b])
    raise AssertionError('missing RET')
def pack(fields):return tuple(sum(v<<(6*i) for i,v in enumerate(fields[j:j+9])) for j in (0,9))
def mask(v):return sum(1<<i for i in v)
def evaluate(vm,r):
    ops=r['ordinary_ops'];ret=r['ordinary_return'];n=len(ops);needed={ret};af={};be={};back=[]
    for slot in range(n,0,-1):
        op,a,b,c,d=ops[slot-1];row=r['native_descriptor']['native_rows'][slot-1];af[slot]=set(needed)
        if slot+3 in needed:
            needed.remove(slot+3);needed.update((a,b))
            if op>=7:needed.update((c,d))
        be[slot]=set(needed);before=vm('frontier',[n,slot,row,mask(af[slot])]);assert before==mask(needed);back.append({'after':mask(af[slot]),'before':before,'row':row,'slot':slot})
    assert back==r['prior_x64_backward_trace']
    fields=[0,1,2,3]+[63]*14;lo,hi=pack(fields);assert (vm('initial',[0]),vm('initial',[1]))==(lo,hi);words=[];trace=[];cmp_count=0;aliases=[0,0,0,0];peak=0;maxreg=3
    for slot,(op,a,b,c,d) in enumerate(ops,1):
        assert all(v in fields for v in be[slot]);row=r['native_descriptor']['native_rows'][slot-1];args=[n|(slot<<4),row,lo,hi,mask(af[slot])];got=[vm('step',args+[q]) for q in range(5)]
        if slot+3 not in af[slot]:
            assert got==[0,lo,hi,BAD,BAD];trace.append({'slot':slot,'dead':True,'actual_VM_words':[],'actual_VM_map':[lo,hi]});continue
        ia,ib=fields.index(a),fields.index(b);dest=next(i for i,v in enumerate(fields) if v==63 or v not in af[slot]);maxreg=max(maxreg,ia,ib,dest)
        if op>=7:
            ic,id=fields.index(c),fields.index(d);cmp_count+=1;maxreg=max(maxreg,ic,id)
            for k,x in enumerate((ia,ib,ic,id)):aliases[k]+=int(dest==x)
            want=[0xeb00001f|(ib<<16)|(ia<<5),0x9a800000|(id<<16)|((3 if op==7 else 11)<<12)|(ic<<5)|dest]
        else:
            base=next(k for k,v in BASE.items() if v==op);want=[base|(ib<<16)|(ia<<5)|dest]
        fields[dest]=slot+3;lo,hi=pack(fields);assert got==[len(want),lo,hi,*want,*([BAD]*(2-len(want)))] and all(v in fields for v in af[slot]);peak=max(peak,len(af[slot]))
        words+=got[3:3+len(want)];trace.append({'slot':slot,'dead':False,'actual_VM_words':[f'{w:08x}' for w in want],'actual_VM_map':[lo,hi],'actual_VM_dest':dest})
    dest=fields.index(ret);tail=[vm('finish',[n,ret,lo,hi,q]) for q in range(3)];assert tail==([1,0xd65f03c0,BAD] if dest==0 else [2,0xaa0003e0|(dest<<16),0xd65f03c0]);words+=tail[1:1+tail[0]]
    values=z3.BitVecs('raw_a raw_b raw_c raw_d',64);got=decode(words,values);want=expected(ops,ret,values);proof=unsat('actual_source_VM_conditional_words_exact_four_u64_inputs',got==want)
    return {'actual_VM_step_trace':trace,'actual_VM_words':[f'{w:08x}' for w in words],'actual_emitted_compare_select_pairs':cmp_count,'actual_compare_or_arm_destination_aliases':aliases,'actual_frontier_peak':peak,'actual_max_register':maxreg,'independent_all_input_proof':proof}
def mutations(rows):
    out=[]
    for name in ('signedness_s_ab','signedness_u_ab'):
        r=next(x for x in rows if x['fixture_id']==name);words=[int(w,16) for w in r['actual_VM_words']];values=z3.BitVecs('mut_a mut_b mut_c mut_d',64);want=expected(r['ordinary_ops'],r['ordinary_return'],values)
        i=next(i for i,w in enumerate(words) if w&0xffe00c00==0x9a800000);j=i-1;assert words[j]&0xffe0fc1f==0xeb00001f
        a=words[:];a[i]=(a[i]&~(15<<12))|((3 if ((a[i]>>12)&15)==11 else 11)<<12)
        b=words[:];x=b[j];ra=(x>>5)&31;rb=(x>>16)&31;b[j]=(x&~((31<<5)|(31<<16)))|(rb<<5)|(ra<<16)
        for label,m in [('wrong_signedness',a),('swapped_COMPARE_operands',b)]:
            q=z3.Solver();q.set(timeout=10000);q.add(decode(m,values)!=want);assert q.check()==z3.sat
            out.append({'fixture_id':name,'control':label,'actual_result':'SAT','query_sha256':sha(q.sexpr().encode()),'model':[q.model().eval(v,model_completion=True).as_long() for v in values],'mutant_words':[f'{w:08x}' for w in m],'executed':False})
    return out
def main():
    p=argparse.ArgumentParser()
    for k in ('front','historical-report','raw-target-report','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();import shutil;assert not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30))
    src=(HERE/'conditional_stream_a64.hepta').read_bytes();p=assemble_program(src);d=p.as_dict();assert src==render_assembly(document()).encode() and sha(src)==PIN_SOURCE and p.sha256==PIN_CORE and (len(d['functions']),sum(len(f['blocks']) for f in d['functions']),sum(len(b['ops']) for f in d['functions'] for b in f['blocks']))==(9,113,399)
    x=emit_program_aarch64_direct(p);y=emit_program_aarch64_direct(p);assert x.object_bytes==y.object_bytes and len(x.object_bytes)==32248 and sha(x.object_bytes)==PIN_OBJ;e=Elf(x.object_bytes,1);rels=e.relocs('.rela.text',e.symbols);assert all(v[0]==283 and v[2]==0 and (v[1] in e.defs or v[1]=='abort') for v in rels.values()) and (len(e.defs),sum(v[1] in e.defs for v in rels.values()),sum(v[1]=='abort' for v in rels.values()))==(13,17,9)
    rows,cores=load_sources(a.front,a.historical_report,a.raw_target_report);proof=machine_proofs();out.mkdir();(out/'planner-static.o').write_bytes(x.object_bytes);(out/'planner.core.json').write_bytes(p.canonical_bytes)
    calls=0
    def vm(fn,args):
        nonlocal calls
        calls+=1;r=execute_program(p,fn,args,max_steps=16384);assert r['status']=='returned' and len(r['values'])==1 and r['resources']['allocations']==0 and r['resources']['loans_started']==0;return r['values'][0]
    lo,hi=pack([0,1,2,3]+[63]*14);bad=[]
    for name,fn,args in [('short-n','frontier',[3,1,1,16]),('wide-n','frontier',[9,1,1,16]),('bad-slot','frontier',[4,5,1,16]),('bad-op-equality-unsupported','frontier',[4,1,9,16]),('high-row-bit','frontier',[4,1,(1<<20)|1,16]),('binary-extra-arm','frontier',[4,1,1|(1<<12),16]),('bad-compare-ref','frontier',[4,1,7|(4<<4),16]),('bad-arm-ref','frontier',[4,1,8|(4<<16),16]),('bad-after','frontier',[4,1,1,32]),('bad-selector','step',[4|16,1,lo,hi,16,5]),('map-duplicate','step',[4|16,1,0,hi,16,0]),('map-missing-live-input','step',[4|16,1,18014398509481983,hi,16,0]),('bad-return','finish',[4,8,lo,hi,0]),('initial-selector','initial',[2])]:
        assert vm(fn,args)==BAD,name;bad.append({'name':name,'function':fn,'args':args,'actual_source_VM_refusal':True})
    outputs=[];archive=out/'STATIC_REFERENCE_OBJECTS.zip'
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for i,r in enumerate(rows):
            assert shutil.disk_usage(out).free>=int(3.5*(1<<30))
            q=evaluate(vm,r);c=cores[r['fixture_id']];text=struct.pack('<'+'I'*len(q['actual_VM_words']),*(int(w,16) for w in q['actual_VM_words']));obj=write_elf_object(text,[{'name':r['source_symbol'],'offset':0,'size':len(text),'global':True}],[])
            e=Elf(obj,1);assert e.body(r['source_symbol'])==text and set(e.defs)=={r['source_symbol']} and e.relocs('.rela.text',e.symbols)=={}
            for suffix,data in (('.o',obj),('.core.json',c.canonical_bytes)):
                zi=zipfile.ZipInfo(f'{i:03}-{r["fixture_id"]}'+suffix);zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,data)
            outputs.append({**r,**q,'actual_VM_text_sha256':sha(text),'hosted_static_reference_object_sha256':sha(obj),'hosted_static_reference_object_bytes':len(obj)})
            if i%8==0:print('conditional source VM/static',i+1,'of',len(rows),'queries',calls,flush=True)
    ms=mutations(outputs);assert len(ms)==4
    report={'schema':'hepta.audit.hia-aarch64-conditional-stream.static.v1','exact_parent_front_commit':'ecccdc2245322324d731655ff988446c4b73724e','exact_historical_target_commit':'5f99036af18302016b86a66ccba42814334a98b5','exact_raw_target_commit':'7913d600a1a2644c6f473c70e35843bba2be9ec7','front_pins':PINS,'raw_trace_sha256':TRACE,'exact_historical_report_gzip_sha256':X64_1804,'exact_raw_target_report_gzip_sha256':X64_1825,'source_sha256':PIN_SOURCE,'source_core_sha256':PIN_CORE,'actual_direct_helper_object_sha256':PIN_OBJ,'actual_direct_helper_object_bytes':32248,'actual_duplicate_direct_helper_object_equal':True,'actual_static_helper_symbols':13,'actual_static_internal_CALL26':17,'actual_static_abort_CALL26':9,'actual_abstract_machine_proof_queries':proof,'actual_source_VM_calls':calls,'actual_source_VM_malformed_refusals':bad,'actual_exact_source_graphs':len(outputs),'actual_historical_1804_source_matches':sum(x['historical_1804_exact'] for x in outputs),'actual_new_1825_source_matches':sum(not x['historical_1804_exact'] for x in outputs),'actual_source_rows':sum(len(x['ordinary_ops']) for x in outputs),'actual_source_VM_all_input_word_proofs':len(outputs),'actual_source_VM_emitted_compare_select_pairs':sum(x['actual_emitted_compare_select_pairs'] for x in outputs),'actual_destination_alias_counts':[sum(x['actual_compare_or_arm_destination_aliases'][i] for x in outputs) for i in range(4)],'actual_static_nonexecuted_semantic_mutants':ms,'actual_hosted_static_reference_ELF_objects':len(outputs),'actual_VM_text_bytes':sum(4*len(x['actual_VM_words']) for x in outputs),'actual_reference_archive_sha256':sha(archive.read_bytes()),'actual_rows':outputs,'equality_compare_supported':False,'native_helper_runtime_executions':0,'new_target_executions':0,'physical_execution':False,'production':False}
    (out/'summary.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print({k:v for k,v in report.items() if type(v) in (int,bool)})
if __name__=='__main__':main()
