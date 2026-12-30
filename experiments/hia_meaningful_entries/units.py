"""Pure HIALOW01 calls up to the first primitive. No foreign action is invoked."""
from functools import lru_cache
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import json
import struct

ABI={
    'core_lowering':'65cdb5562871bcf0f17f37d9efe61ba56021bccb52825294e8ae09e66ce93491',
    'core_emitter':'431aa7a5f6566f912bcc33302853e4f5952c1e54f19c3a601ee54122954fb1d6',
    'byte_wrapper':'2c190f967a740b7c72b0ebf854a06361886e407fb1c8cbcb83ea7a5ddfe89d51',
    'machine_object':'1cf2884ca1b5da7fd43d0e29ca8a575e4240e0a55548e0ca6d1fa430d75714c3',
    'execution_observation':'c204c6ac7a20a569ac59392b6b8e7451987e5e3ae01dcaa5bf0bdf422fc2f19b'
}


@lru_cache
def metadata(name,root):
    from samples import need
    raw=(root/('docs/HIA_'+name.upper()+'_ABI.json')).read_bytes()
    need(sha256(raw).hexdigest()==ABI[name],'ABI digest')
    doc=json.loads(raw)
    generator=import_module('tools.generate_hia_'+name)
    literals,_,entries,ir=generator.compile_policy(generator.POLICY.read_text())
    from tools.generate_hia_core_lowering import pool_wire
    pool=pool_wire(literals.values)
    need(len(pool)==doc['pool_bytes'] and len(literals.values)==doc['literal_count'],'literal pool')
    for key,entry in entries.items():
        need(doc['modes'][key]==dict(number=entry['mode'],arity=len(entry['parameters'])),'mode mismatch')
    return doc,entries,ir,pool


def select(path,root):
    name,index=Path(path).stem.rsplit('_',1) if '_' in path.split('/')[-1] else ('','')
    if name not in ABI or not path.startswith('examples/hia_bootstrap/'):
        return False
    if index=='pool':
        return True
    _,entries,_,_=metadata(name,root)
    return int(index) in {(en['pc']-1)//64 for en in entries.values()}


def cases(path,root):
    from samples import q,need,Case
    name,index=Path(path).stem.rsplit('_',1)
    doc,entries,ir,pool=metadata(name,root)
    if index=='pool':
        yield Case('literals','nullary',b'',len(pool),0,a=len(pool),expected=pool)
        return
    out,work=doc['output_bytes'],doc['workspace_bytes']
    magic=doc['protocol_magic']
    for key,entry in entries.items():
        mode,pc=entry['mode'],entry['pc']
        target=(pc-1)//64
        if int(index) not in (0,target):
            continue
        def frame(*words):
            return q(*words).ljust(128,b'\0')
        def value(ref):
            if hasattr(ref,'value'):
                return ref.value
            return ref.index+1 if ref.kind=='constant' else slots[ref.index]

        arity=len(entry['parameters'])
        args=[doc['literal_count']+i+1 for i in range(arity)]
        slots=dict(enumerate(args))
        state=bytearray(work)
        state[:40]=q(magic,0,0,pc,mode)
        state[1024:1024+8*arity]=q(*args)
        data=frame(magic,0,0,mode,arity,*args)
        packed=b''
        if target:
            state[8:24]=q(2,1)
            state[88:96]=q(target)
            if int(index)==0:
                yield Case(key,'handoff',data,out,work,b'',out,work,frame(magic,1,19,target).ljust(out,b'\0'),
                           2,bytes(state))
                continue
            data=frame(magic,2,1,target)
            packed=bytes(state)
        while ir[pc-1]['kind']!='effect':
            ins=ir[pc-1]
            need(ins['kind'] in ('move','identity'),'unreviewed prologue')
            if ins['kind']=='move':
                value_id=value(ins['value'])
            else:
                equal=(value(ins['left'])==value(ins['right']))!=ins['negate']
                value_id=value(ins['true' if equal else 'false'])
            pos=ins['destination'].index
            slots[pos]=value_id
            struct.pack_into('<Q',state,1024+pos*8,value_id)
            pc+=1
        ins=ir[pc-1]
        need(ins['function']==key and (pc-1)//64==target,'crossed method')
        argv=list(map(value,ins['arguments']))
        vec=list(map(value,ins.get('vector',())))
        dst=[1024+v.index*8 for v in ins['destinations']]
        seq=1+int(bool(target))
        header=frame(magic,seq,ins['opcode'],len(argv),len(vec),len(dst),pc,0,*argv)
        expected=(header+q(*vec)).ljust(out,b'\0')
        state[:64]=q(magic,1,seq,pc+1,mode,0,ins['opcode'],len(dst))
        state[64:88]=q(*dst).ljust(24,b'\0')
        yield Case(key,'first-operation',data,out,work,packed,out,work,expected,1,bytes(state))
