"""Immediate real-snapshot Info cache pruning after public Lease close."""
from pathlib import Path
import ast
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_generation_runtime_public_methods_core as prior
ROOT=Path(__file__).resolve().parents[1]
edit=prior.prior.function
once=prior.prior.once

def source_program():
    s=prior.source_program()
    s=edit(s,'owner',lambda x:once(x,'if phase>=130 and phase<=153:','if phase>=130 and phase<=154:'))
    s=edit(s,'method_cleanup',lambda x:once(x,
        '    if get(o,1160)!=0:\n        within(o,16384,2048,128)\n',
        '    if get(o,1160)!=0:\n        within(o,16384,2048,128)\n        put(o,704,4)\n'))
    s=edit(s,'method_phases',lambda x:once(x,
        '''    if phase==144:
        method_main(o,16384)
        if get(o,384)!=0 or get(o,16384)!=3544423437172820296 or get(o,16392)!=0:
            put(o,1144,5)
        return method_cleanup(o)
''',
        '''    if phase==144:
        method_main(o,16384)
        if get(o,384)!=0 or get(o,16384)!=3544423437172820296 or get(o,16392)!=0:
            put(o,1144,5)
        if get(o,1600)==12 and get(o,1144)==0:
            put(o,1664,1)
            put(o,256,154)
            return 2
        return method_cleanup(o)
'''))
    s=edit(s,'method_phases',lambda x:once(x,'    return 4294967293\n',
        '''    if phase==154:
        if get(o,384)!=0:
            return 2
        put(o,1592,1)
        if get(w,1104)!=0 or get(w,1112)!=0 or get(w,1120)!=0 or get(w,1128)!=0:
            put(o,1664,0)
            put(o,1144,5)
            put(o,728,11)
            return method_cleanup(o)
        within(o,640,1408,24)
        return method_prune_query(o)
    return 4294967293
'''))
    s=edit(s,'info_phases',lambda x:once(x,
        '        put(o,1096,get(o,16384+32))\n',
        '''        put(o,1096,get(o,16384+32))
        if get(o,1664)==1:
            return info_cache_phases(o,w,72)
'''))
    s=edit(s,'info_cache_phases',lambda x:once(x,
        '        within(o,32768+48,2072,24)\n',
        '        if get(o,1664)==0:\n            within(o,32768+48,2072,24)\n'))
    s=edit(s,'info_cache_phases',lambda x:once(x,
        '            put(o,1168,76)\n',
        '            if get(o,1664)==0:\n                put(o,1168,76)\n'))
    s=edit(s,'info_tempdrop',lambda x:once(x,
        'def info_tempdrop(o:mutbuf,w:mutbuf) -> u32:\n',
        '''def info_tempdrop(o:mutbuf,w:mutbuf) -> u32:
    if get(o,1664)==1:
        put(o,1664,0)
        return method_cleanup(o)
'''))
    return s+'''
def method_prune_query(o:mutbuf) -> u32:
    zero(o,4096,128)
    zero(o,16384,128)
    put(o,4096,3549197516845173064)
    put(o,4104,6)
    put(o,4112,2)
    within(o,4120,960,24)
    put(o,560,1)
    put(o,256,62)
    return 12
'''

def main():
    t=prior.document(source_program(),'generation_runtime_public_prune_core')
    p=ROOT/'examples/hia_bootstrap/generation_runtime_public_prune_core.hepta'
    p.write_text(render_assembly(t))
    print(p.name,p.stat().st_size,len(t['functions']),sum(len(f['blocks'])for f in t['functions']),sum(len(b['ops'])for f in t['functions']for b in f['blocks']),flush=True)
if __name__=='__main__':main()
