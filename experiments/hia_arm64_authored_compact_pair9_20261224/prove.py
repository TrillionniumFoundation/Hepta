"""Original full machine proof unchanged + independently proven exact pair9 replacement.
Strict byte identity outside selected whole span; no substitution of original proof.
"""
import argparse,hashlib,importlib.util,json,struct,sys
from pathlib import Path
import z3
from profile import admit,fixtures,old
from tools.qualify_hia_android_arm64_scalar import elf_function
HERE=Path(__file__).resolve().parent;PRIOR=HERE.parent/'hia_arm64_authored_unified_pure_20261224';sha=lambda b:hashlib.sha256(b).hexdigest()
def bv(v):return z3.BitVecVal(v,64)
def signed(v,w):return v-(1<<w) if v&(1<<(w-1)) else v
def check(a,b):
    s=z3.Solver();s.set(timeout=5000);s.add(a!=b);v=s.check()
    if v!=z3.unsat:raise ValueError('actual pair9 machine proof '+str(v))
def original_proof(doc,text):
    saved=sys.modules['profile']
    try:
        sys.modules['profile']=old;spec=importlib.util.spec_from_file_location('immutable_unified_proof',PRIOR/'prove.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m.prove(doc,text)
    finally:sys.modules['profile']=saved

def prove(doc,text):
    core,_=admit(doc);d=core.as_dict();n=d['exports'][0];fs=d['functions'];prior=json.loads((PRIOR/'evidence/actual-generation.json').read_bytes());row=next(r for r in prior['actual_accepted_rows'] if r['fixture']==n);obj=(PRIOR/'evidence/actual-generated'/(n+'.o')).read_bytes();assert sha(obj)==row['actual_object_sha256'];prev=elf_function(obj,n,row['actual_text_bytes']);assert sha(prev)==row['actual_text_sha256'] and len(prev)==len(text)
    old_result=original_proof(doc,prev);old_record=next(r for r in json.loads((PRIOR/'evidence/actual-machine-proof.json').read_bytes())['proof_rows'] if r['name']==n);assert {'name':n,**old_result}==old_record
    at=0;selected=[]
    for f in fs:
        end=at+64+416*len(f['blocks'])
        if f['name']=='pair9':selected.append((f,at,end))
        at=end
    assert at==len(text) and len(selected)==1;f,lo,hi=selected[0];assert hi-lo==480 and text[:lo]==prev[:lo] and text[hi:]==prev[hi:]
    # No original machine control or caller assumption is reconstructed.
    # Every nonselected machine byte is exact, original full proof is
    # independently rerun, and this selected complete body is newly proven.
    assert len(f['params'])==9 and len(f['returns'])==2 and len(f['blocks'])==1;words=struct.unpack('<120I',text[lo:hi]);assert words[0]==0xf94003e9 and words[7]==0xd65f03c0 and words[8:]==(0xd503201f,)*112
    params=[z3.BitVec('pair9_word_'+str(i),64) for i in range(9)];regs=[z3.BitVec('pair9_incoming_'+str(i),64) for i in range(31)];regs[:8]=params[:8];incoming=list(regs);regs[9]=params[8];env={p['name']:v for p,v in zip(f['params'],params)}
    for op in f['blocks'][0]['ops']:
        a,b=(env[x] for x in op['args']);env[op['out'][0]['name']]=a+b if op['op']=='int.add.wrap' else a-b if op['op']=='int.sub.wrap' else (_ for _ in ()).throw(ValueError('unexpected Core'))
    for w in words[1:7]:
        dst=w&31;src=(w>>5)&31;m=(w>>16)&31
        if w&0xffe0fc00 in (0x8b000000,0xcb000000):
            assert dst in range(10,14) and src in (*range(8),*range(9,14)) and m in (*range(8),*range(9,14));regs[dst]=regs[src]+regs[m] if w&0xffe0fc00==0x8b000000 else regs[src]-regs[m]
        elif w&0xffe0ffe0==0xaa0003e0:
            assert dst in (0,1) and m in range(10,14);regs[dst]=regs[m]
        else:raise ValueError('unadmitted actual pair9 '+hex(w))
    for i,v in enumerate(f['blocks'][0]['term']['values']):check(regs[i],env[v])
    for i in range(18,31):check(regs[i],incoming[i])
    old_words=struct.unpack('<120I',prev[lo:hi]);pc=0;executed=0;non_nop=0
    while pc<480:
        w=old_words[pc//4];executed+=1;non_nop+=int(w!=0xd503201f)
        if w==0xd65f03c0:break
        if w>>26==5:pc+=4*signed(w&0x3ffffff,26)
        else:pc+=4
        assert executed<120
    else:raise AssertionError('original selected body no RET')
    return {'core_sha256':core.sha256,'actual_old_text_sha256':sha(prev),'actual_new_text_sha256':sha(text),'actual_original_full_proof_unchanged':True,'actual_original_proof':old_result,'actual_all_nonselected_bytes_equal':True,'actual_same_total_text_bytes':len(text),'selected_actual_span':[lo,hi],'actual_selected_old_executed_words':executed,'actual_selected_old_non_nop_words':non_nop,'actual_selected_new_executed_words':8,'actual_selected_new_local_frame':0,'actual_selected_incoming_ninth_from_SP0':True,'actual_selected_no_stack_write_SP_LR_change':True,'actual_selected_ordered_full_x0_x1_UNSAT':2,'actual_selected_preserved_x18_30_UNSAT':13,'actual_selected_direct_UNSAT':15,'actual_selected_new_tail_padding_all_NOP':True,'no_target_execution':True}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('actual',type=Path);p.add_argument('output',type=Path);a=p.parse_args();a.output.write_text(json.dumps([{'fixture':f['name'],**prove(f['document'],(a.actual/f['name']/'actual.text').read_bytes())} for f in fixtures()],indent=2,sort_keys=True)+'\n')
