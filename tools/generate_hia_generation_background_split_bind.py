"""Fixed BG core and rank products with native FD-loader lifetime custody.

Both entries come from a reviewed catalog and actual sealed native mappings.
The parent owns both loader borrows until the BG registry and reaper retire.
"""
from pathlib import Path
import re
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_multiversion_future import document
from tools import generate_hia_generation_background_rank_bind as retained
ROOT=Path(__file__).resolve().parents[1]
C=dict(retained.C);C.update(TAG=int.from_bytes(b'HIAGBAM1','little'),
 LOADER_Q=int.from_bytes(b'HIANLCF1','little'),LOADER_TAG=int.from_bytes(b'HIANLFW1','little'),
 BG_INIT=int.from_bytes(b'HIABGNI3','little'),SPAN=54525952,RANK_LOADER_AT=28311552,
 RANK_ENTRY=retained.C['M']+448,RANK_CAP=retained.C['M']+456,
 RANK_STARTED=retained.C['M']+480,RANK_PENDING=retained.C['M']+488)
def change(text,old,new):
    assert text.count(old)==1,(old[:120],text.count(old))
    return text.replace(old,new)
def source_template():
    s=retained.source_template()
    s=change(s,'def background_rank_bind(','def background_split_bind(')
    s=change(s,'    if phase>=10 and phase<100:\n        return initializing(s,o,w,phase,r)',
        '    if phase>=60 and phase<=62:\n        return rank_initializing(s,o,w,phase,r)\n'
        '    if phase>=10 and phase<100:\n        return initializing(s,o,w,phase,r)')
    s=change(s,'    if phase>=170 and phase<=177:\n        return proof_closing(s,o,w,phase,r)',
        '    if phase>=180 and phase<=184:\n        return rank_closing(o,w,phase,r)\n'
        '    if phase>=170 and phase<=177:\n        return proof_closing(s,o,w,phase,r)')
    s=change(s,'    if phase==700:',
        '''    if phase==910:
        if r!=0 or valid_anchor(o,N)==0 or get(o,N+64)!=1 or get(o,N+48)!=1 or get(o,N+72)!=0:
            return broken_locked(o,w,910)
        put(o,RESUME,0)
        return save_release(o,w,62)
    if phase==700:''')
    s=change(s,'        if resume==2:\n            return memory(o,900,0,get(w,1088)+ANCHOR,3,N,512)',
        '        if resume==2:\n            return memory(o,900,0,get(w,1088)+ANCHOR,3,N,512)\n'
        '        if resume==3:\n            return memory(o,910,0,get(w,1088)+ANCHOR,3,N,512)')
    s=change(s,'    if get(o,at+48)<1 or get(o,at+48)>5 or get(o,at+64)>1:',
        '    if get(o,at+480)>3 or get(o,at+488)>1 or get(o,at+496)!=0 or get(o,at+504)!=0:\n        return 0\n'
        '    if get(o,at+456)!=0 and cap_shape(o,at+456)==0:\n        return 0\n'
        '    if get(o,at+48)<1 or get(o,at+48)>5 or get(o,at+64)>1:')
    start=s.index('        zero(o,FRAME,256)\n        put(o,FRAME,BG_INIT)')
    end=s.index('    if phase==50:',start)
    context=s[start:end]
    context=change(context,'        put(o,FRAME+80,get(o,SOURCEFD))',
        '        put(o,FRAME+80,get(o,SOURCEFD))\n        put(o,FRAME+104,get(o,RANK_ENTRY))')
    s=s[:start]+'''        put(o,RANK_STARTED,1)
        put(o,STAGE,60)
        return rank_loader(o,60,0)
'''+s[end:]
    s=change(s,'        put(o,FRAME+16,1)\n    if op==3:',
        '        put(o,FRAME+16,1)\n        put(o,FRAME+24,get(o,SOURCEFD))\n    if op==3:')
    s=change(s,'    if phase==140:\n        if get(o,PROOF_WORK)!=0:',
        '    if phase==140:\n        if get(o,RANK_CAP)!=0 or (get(o,RANK_STARTED)!=0 and get(o,RANK_STARTED)!=3):\n'
        '            return again(o,180)\n        if get(o,PROOF_WORK)!=0:')
    s=change(s,'or get(o,LPENDING)!=0 or get(o,BPENDING)!=0',
        'or get(o,LPENDING)!=0 or get(o,RANK_PENDING)!=0 or get(o,BPENDING)!=0')
    return s+INITIALIZE+'    if phase==62:\n'+context+'    return BAD\n'+RETIRE
INITIALIZE=r'''
def rank_initializing(s:readbuf,o:mutbuf,w:mutbuf,phase:u64,r:u64) -> u32:
    if phase==60:
        if loader_reply(o,r)==0 or get(o,CHILD+88)!=1:
            return quarantine(o,w,60)
        put(o,RANK_PENDING,get(o,CHILD+80))
        if get(o,CHILD+104)==1:
            put(o,RANK_STARTED,3)
        if get(o,CHILD+8)!=0 or get(o,CHILD+16)!=2 or get(o,CHILD+80)!=0:
            return initial_fail(o,w,get(o,CHILD+8),get(o,CHILD+112))
        put(o,RANK_STARTED,2)
        return rank_loader(o,61,2)
    if phase==61:
        if loader_reply(o,r)==0 or get(o,CHILD+88)!=1:
            return quarantine(o,w,61)
        if get(o,CHILD+96)==1:
            if cap_shape(o,CHILD+24)==0:
                return quarantine(o,w,62)
            within(o,RANK_CAP,CHILD+24,24)
        put(o,RANK_PENDING,get(o,CHILD+80))
        if get(o,CHILD+8)!=0 or get(o,CHILD+80)!=0 or get(o,RANK_CAP)==0:
            return initial_fail(o,w,get(o,CHILD+8),get(o,CHILD+112))
        if get(o,CHILD+48)!=1 or get(o,CHILD+128)==0:
            return quarantine(o,w,63)
        put(o,RANK_ENTRY,get(o,CHILD+128))
        put(o,STAGE,62)
        put(o,RESUME,3)
        return lock(o,2)
'''
RETIRE=r'''
def rank_loader(o:mutbuf,next:u64,op:u64) -> u32:
    zero(o,FRAME,128)
    put(o,FRAME,LOADER_Q)
    put(o,FRAME+8,op)
    if op==0:
        put(o,FRAME+16,2)
        put(o,FRAME+24,get(o,SOURCEFD))
    if op==3:
        within(o,FRAME+24,RANK_CAP,24)
    return role(o,next,17)

def rank_closing(o:mutbuf,w:mutbuf,phase:u64,r:u64) -> u32:
    if phase==180:
        if get(o,RANK_CAP)!=0:
            return rank_loader(o,181,3)
        return again(o,182)
    if phase==181:
        if loader_reply(o,r)==0 or get(o,CHILD+88)!=1:
            return quarantine(o,w,181)
        if get(o,CHILD+96)==1:
            zero(o,RANK_CAP,24)
        put(o,RANK_PENDING,get(o,CHILD+80))
        if get(o,RANK_CAP)!=0:
            return parked(o,w,get(o,CHILD+8),181)
        return again(o,182)
    if phase==182:
        if get(o,RANK_STARTED)==1:
            return memory(o,184,0,get(o,MP)+RANK_LOADER_AT,3,SNAP,4096)
        if get(o,RANK_STARTED)!=0 and get(o,RANK_STARTED)!=3:
            if get(o,RANK_PENDING)!=0:
                return rank_loader(o,183,4)
            return rank_loader(o,183,1)
        return again(o,140)
    if phase==183:
        if loader_reply(o,r)==0 or get(o,CHILD+88)!=1:
            return quarantine(o,w,183)
        put(o,RANK_PENDING,get(o,CHILD+80))
        if get(o,CHILD+104)!=1 or get(o,CHILD+80)!=0:
            return parked(o,w,get(o,CHILD+8),183)
        put(o,RANK_STARTED,3)
        put(o,RANK_ENTRY,0)
        return again(o,140)
    if phase==184:
        if r!=0:
            return quarantine(o,w,184)
        if get(o,SNAP)==0:
            i=0
            while i<4096:
                if get(o,SNAP+i)!=0:
                    return quarantine(o,w,184)
                i=i+8
            put(o,RANK_STARTED,3)
            return again(o,140)
        if get(o,SNAP)!=LOADER_TAG:
            return quarantine(o,w,184)
        return rank_loader(o,183,1)
    return BAD
'''
def source_program():
    s=source_template()
    for key,value in sorted(C.items(),key=lambda x:-len(x[0])):
        s=re.sub(r'\b'+key+r'\b',str(value),s)
    return s
def main():
    name='generation_background_split_bind'
    d=document(source_program(),name)
    assert len(d['functions'])<=128 and all(len(f['blocks'])<256 for f in d['functions'])
    assert sum(len(f['blocks'])for f in d['functions'])<=1536
    assert sum(len(b['ops'])for f in d['functions']for b in f['blocks'])<=8192
    p=ROOT/'examples/hia_bootstrap'/(name+'.hepta');p.write_text(render_assembly(d))
    print(p.name,p.stat().st_size,len(d['functions']),sum(len(f['blocks'])for f in d['functions']),
      sum(len(b['ops'])for f in d['functions']for b in f['blocks']),flush=True)
if __name__=='__main__':main()
