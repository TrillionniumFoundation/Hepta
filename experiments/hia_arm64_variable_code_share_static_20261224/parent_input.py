"""Load exact already-verified #1837 complete source+static body custody."""
import gzip,hashlib,io,json,struct,zipfile
import z3
from hepta.hia_program import verify_program
from hepta.hia_machine_aarch64_elf import write_elf_object
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
sha=lambda b:hashlib.sha256(b).hexdigest()
PARENT='407b79d47d0ee4e9b59cdb5f0198686af2f91db5'
PINS={'ACTUAL_STATIC_ONLY_EVIDENCE.zip':'416290b544c023ee6ec2d6cd7ba0369296d67daf35d6939c0d8db2c30a3e8293','actual-summary.json.gz':'b6c61ccc5b7a993bc9703efab4407a4e22445184d6e2ed7c2da8d19fd5d19434','independent-readback.json':'07154c980ae9190998dcf37cdba11899e663df3890c8bd7d4b7be80d9c242126'}
MASK=(1<<64)-1;BASE={0x8b000000:'int.add.wrap',0xcb000000:'int.sub.wrap',0x9b007c00:'int.mul.wrap',0x8a000000:'bit.and',0xaa000000:'bit.or',0xca000000:'bit.xor'}
def arithmetic(op,x,y):
    return {'int.add.wrap':lambda:x+y,'int.sub.wrap':lambda:x-y,'int.mul.wrap':lambda:x*y,'bit.and':lambda:x&y,'bit.or':lambda:x|y,'bit.xor':lambda:x^y}[op]()
def decode(words,a,b):
    # Decode complete position-independent pure u64 leaf, no control-transfer
    # except final RET X30, no memory, flags, resource or callee-saved clobber.
    regs={0:a,1:b,31:z3.BitVecVal(0,64)}
    assert 1<=len(words)<=64
    for i,w in enumerate(words):
        if w==0xd65f03c0:assert i==len(words)-1;return regs[0]
        d=w&31;k=w&0xff800000
        if k in (0xd2800000,0x92800000,0xf2800000):
            assert d<18;shift=(w>>21&3)*16;v=z3.BitVecVal((w>>5&65535)<<shift,64)
            if k==0xd2800000:regs[d]=v
            elif k==0x92800000:regs[d]=~v
            else:assert d in regs;regs[d]=(regs[d]&z3.BitVecVal(MASK^(65535<<shift),64))|v
            continue
        op=BASE[w&0xffe0fc00];u=(w>>5)&31;v=(w>>16)&31;assert d<18 and v<18 and (u<18 or (i==len(words)-2 and op=='bit.or' and d==0 and u==31));assert u in regs and v in regs
        regs[d]=arithmetic(op,regs[u],regs[v])
    raise AssertionError('no final RET')
def source_result(core,a,b):
    x=core.as_dict();assert len(x['functions'])==1;f=x['functions'][0];assert x['exports']==[f['name']] and f['effects']==[] and f['returns']==['u64'] and [p['type'] for p in f['params']]==['u64']*2 and len(f['blocks'])==1
    block=f['blocks'][0];assert block['params']==f['params'];env={p['name']:v for p,v in zip(f['params'],(a,b))}
    for op in block['ops']:
        assert len(op['out'])==1 and op['out'][0]['type']=='u64';name=op['out'][0]['name'];assert name not in env
        if op['op']=='const':
            assert op['args']==[] and set(op['attrs'])=={'value'} and type(op['attrs']['value'])==int;v=z3.BitVecVal(op['attrs']['value'],64)
        else:
            assert op['op'] in BASE.values() and op['attrs']=={} and len(op['args'])==2;v=arithmetic(op['op'],*[env[k] for k in op['args']])
        env[name]=v
    assert block['term']['op']=='ret' and len(block['term']['values'])==1
    return env[block['term']['values'][0]]
def exact_query(core,body,pin):
    # Reconstruct the same original solver query independently, not re-run solver:
    # the prior exact #1837 all-input UNSAT proof is independently attested.
    words=struct.unpack('<'+'I'*(len(body)//4),body);a,b=z3.BitVecs('min_a min_b',64);s=z3.Solver();s.set(timeout=10000);s.add(z3.Not(decode(words,a,b)==source_result(core,a,b)))
    actual=sha(s.sexpr().encode());assert pin['UNSAT'] and pin['label']=='compounded_actual_changed_VM_literal_words_source_equivalence' and actual==pin['query_sha256'],(core.sha256,actual,pin['query_sha256'])
    return actual

def load_parent(parent):
    assert all(sha((parent/k).read_bytes())==h for k,h in PINS.items())
    raw=gzip.decompress((parent/'actual-summary.json.gz').read_bytes());r=json.loads(raw);readback=json.loads((parent/'independent-readback.json').read_bytes());assert readback['actual_summary_sha256']==sha(raw) and readback['actual_complete_composed_new_word_proofs_readback']==447 and r['actual_complete_composed_new_word_proofs']==447 and r['actual_new_composed_text_bytes']==10576 and r['new_target_executions']==r['native_helper_runtime_executions']==0
    with zipfile.ZipFile(parent/'ACTUAL_STATIC_ONLY_EVIDENCE.zip') as outer:data=outer.read('STATIC_COMPOSITIONAL_REFERENCE_OBJECTS.zip');assert sha(data)==r['actual_reference_archive_sha256']
    inputs=[]
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert len(z.namelist())==len(set(z.namelist()))==894
        for i,q in enumerate(r['actual_rows']):
            pre=f'{i:03}-{q["fixture_id"]}';raw=z.read(pre+'.core.json');core=verify_program(raw);symbol=core.as_dict()['exports'][0];assert core.canonical_bytes==raw and core.sha256==q['core_sha256']
            obj=z.read(pre+'.o');e=Elf(obj,1);body=e.body(symbol);assert sha(obj)==q['hosted_static_reference_object_sha256'] and len(obj)==q['hosted_static_reference_object_bytes'] and set(e.defs)=={symbol} and e.relocs('.rela.text',e.symbols)=={}
            assert 4<=len(body)<=256 and body==b''.join(struct.pack('<I',int(w,16)) for w in q['composed_new_words']) and sha(body)==q['composed_text_sha256'] and obj==write_elf_object(body,[{'name':symbol,'offset':0,'size':len(body),'global':True}],[])
            actual_query=exact_query(core,body,q['new_composed_all_input_proof'])
            inputs.append({'id':i,'fixture_id':q['fixture_id'],'family':q['family'],'source_symbol':symbol,'catalog_symbol':f'hcase_{i:03}_{symbol}','core_sha256':core.sha256,'original_object_sha256':sha(obj),'exact_prior_UNSAT_query_sha256':actual_query,'body':body,'words':list(struct.unpack('<'+'I'*(len(body)//4),body))})
    assert len(inputs)==447 and len({ q['source_symbol'] for q in inputs})==410 and len({q['catalog_symbol'] for q in inputs})==447
    return inputs
