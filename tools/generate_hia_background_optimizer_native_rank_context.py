"""NI3: independent native rank binding with retained reaper/context custody.

The only rank entry comes from the parent's actual guarded BG anchor after
fixed catalog loading. Public constructor/method requests cannot choose it.
"""
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_multiversion_future import document
from tools import generate_hia_background_optimizer_native_reaper_context as retained
from tools import hia_background_managed_value_source as M
ROOT=Path(__file__).resolve().parents[1]
C=dict(retained.C);C.update(INIT=int.from_bytes(b'HIABGNI3','little'),
 RANK_TAG=int.from_bytes(b'HIAGBAM1','little'),RANK_META=13056,RANK_ANCHOR=13120,
 GLOBAL_SIZE=8388608,BG_ANCHOR=7340544,BG_ALLOCATION=54525952)
ENTRY_NAMES=retained.ENTRY_NAMES
def source_template():
    render=M.render
    try:
        M.render=lambda text,constants,name:text
        text=retained.source_program()
    finally:
        M.render=render
    text=M.replace(text,'def background_native_reaper_context(','def background_native_rank_context(')
    text=M.replace(text,'word_load(s,72)>2147483647 or read_zero(s,104,152)==0',
        'word_load(s,72)>2147483647 or word_load(s,104)==0 or read_zero(s,112,144)==0')
    text=M.replace(text,'        put(o,TEMP+33*8,get(o,VALUES+224))\n        return again(o,8)',
        '        put(o,TEMP+33*8,get(o,VALUES+224))\n'
        '        return memory(o,10,0,word_load(s,16)+1088,3,RANK_META,16)')
    text=M.replace(text,'    if phase==8:\n        i=0',EXTRA+'    if phase==8:\n        i=0')
    return text
EXTRA=r'''
    if phase==10:
        if get(o,FB)!=0 or get(o,RANK_META)==0 or get(o,RANK_META+8)!=GLOBAL_SIZE or get(o,RANK_META)>MAX-GLOBAL_SIZE:
            return finish(o,w,11)
        return memory(o,11,0,get(o,RANK_META)+BG_ANCHOR,3,RANK_ANCHOR,512)
    if phase==11:
        if get(o,FB)!=0:
            return finish(o,w,11)
        a=RANK_ANCHOR
        if get(o,a)!=RANK_TAG or get(o,a+8)!=get(o,PID) or get(o,a+16)!=word_load(s,16) or get(o,a+24)==0:
            return finish(o,w,11)
        if get(o,a+32)!=get(o,SELF) or get(o,a+40)!=BG_ALLOCATION or get(o,a+48)!=1 or get(o,a+64)!=1 or get(o,a+72)!=0:
            return finish(o,w,11)
        if get(o,a+80)!=1 or get(o,a+88)!=1 or get(o,a+232)!=get(o,HEADER+664) or get(o,HEADER+72)==0:
            return finish(o,w,11)
        if get(o,a+336)==0 or get(o,a+344)==0 or get(o,a+352)!=get(o,HEADER+40):
            return finish(o,w,11)
        if get(o,a+448)!=word_load(s,104) or get(o,a+456)==0 or get(o,a+464)==0 or get(o,a+472)==0:
            return finish(o,w,11)
        if get(o,a+480)!=2 or get(o,a+488)!=0 or get(o,a+496)!=0 or get(o,a+504)!=0:
            return finish(o,w,11)
        put(o,TEMP+37*8,get(o,a+448))
        return again(o,8)
'''
def source_program():return M.render(source_template(),C,'background_native_rank_context')
def main():
    name='background_optimizer_native_rank_context'
    d=document(source_program(),name)
    assert len(d['functions'])<=128 and all(len(f['blocks'])<256 for f in d['functions'])
    assert sum(len(f['blocks'])for f in d['functions'])<=1536
    assert sum(len(b['ops'])for f in d['functions']for b in f['blocks'])<=8192
    p=ROOT/'examples/hia_bootstrap'/(name+'.hepta');p.write_text(render_assembly(d))
    print(p.name,p.stat().st_size,len(d['functions']),sum(len(f['blocks'])for f in d['functions']),
          sum(len(b['ops'])for f in d['functions']for b in f['blocks']),flush=True)
if __name__=='__main__':main()
