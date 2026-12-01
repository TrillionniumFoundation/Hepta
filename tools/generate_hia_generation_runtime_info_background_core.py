"""Strict Info lock-order profile with the existing installed BG binding."""
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_generation_runtime_info_unlocked_core as info
from tools.generate_hia_multiversion_future import document
ROOT=Path(__file__).resolve().parents[1]

def source_program():
    source=info.source_program()
    old='            if get(w,680)!=62 and get(w,680)!=190:\n'
    assert source.count(old)==1
    source=source.replace(old,'            if get(w,680)!=62 and get(w,680)!=190 and get(w,680)!=254:\n')
    old='            if get(w,680)==190:\n'
    assert source.count(old)==1
    source=source.replace(old,'            if get(w,680)==190 or get(w,680)==254:\n')
    old='        if get(w,848)!=1 or get(w,856)!=0 or (get(w,800)^get(w,832))!=get(w,864):\n'
    assert source.count(old)==1
    extra='''        if get(w,680)==254:
            if get(w,1088)==0 or get(w,1096)!=8388608:
                return unlock(o,w,1,0)
            if get(w,1144)!=2 or get(w,72)==0 or get(w,1208)==0:
                return unlock(o,w,1,0)
            if get(w,872)==0 or get(w,880)!=512 or get(w,888)==0:
                return unlock(o,w,1,0)
'''
    return source.replace(old,extra+old)

def main():
    doc=document(source_program(),'generation_runtime_info_background_core')
    path=ROOT/'examples/hia_bootstrap/generation_runtime_info_background_core.hepta'
    path.write_text(render_assembly(doc))
    print(path.name,path.stat().st_size,len(doc['functions']),sum(len(f['blocks'])for f in doc['functions']),sum(len(b['ops'])for f in doc['functions']for b in f['blocks']),flush=True)
if __name__=='__main__':main()
