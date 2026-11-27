"""FD-bound fixed native engine loading with real borrow and retirement custody.

The parent passes its actual captured directory FD during trusted initialization.
All paths, product pins and exports still come from the compiled fixed catalog.
No request can provide executable addresses. Other loader operations and their
ownership acknowledgements retain the original native loader semantics.
"""
from pathlib import Path
import re
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools import generate_hia_native_fixed_component_loader as original
ROOT=Path(__file__).resolve().parents[1]
C=dict(original.C)
C.update(Q=int.from_bytes(b'HIANLCF1','little'),TAG=int.from_bytes(b'HIANLFW1','little'),NODETAG=int.from_bytes(b'HIANLFN1','little'))
def once(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
def source_program():
 s=original.SOURCE
 s=once(s,'if op==0 and i==16:','if op==0 and (i==16 or i==24):')
 s=once(s,'if op==0 and word(s,16)==0:','if op==0 and (word(s,16)==0 or word(s,24)>2147483647):')
 start=s.index('        put(o,PH,11)\n        return 5\n')
 end=s.index('    if phase==16:\n',start)
 s=s[:start]+'''        return system(o,16,72,0,word(s,24),1030,3,0,0,0)
'''+s[end:]
 s=once(s,'''    if phase==16:
        if failed(r):''','''    if phase==16:
        if r==18446744073709551612:
            return system(o,16,72,0,word(s,24),1030,3,0,0,0)
        if failed(r):''')
 s=once(s,'return system(o,18,11,0,get(w,PATHMAP),get(w,PATHCAP),0,0,0,0)','return again(o,18)')
 first=s.index('def peek(');last=s.index('def memory(',first);s=s[:first]+s[last:]
 for key,value in sorted(C.items(),key=lambda x:-len(x[0])):
  s=re.sub(r'\b'+key+r'\b',str(value),s)
 return s
def main():
 t=document(source_program(),'program_llvm_engine_binding')
 assert len(t['functions'])<=128 and all(len(f['blocks'])<256 for f in t['functions'])
 assert sum(len(f['blocks'])for f in t['functions'])<=1536
 assert sum(len(b['ops'])for f in t['functions']for b in f['blocks'])<=8192
 p=ROOT/'examples/hia_bootstrap/program_llvm_engine_binding.hepta';p.write_text(render_assembly(t))
 print(p.name,p.stat().st_size,len(t['functions']),sum(len(f['blocks'])for f in t['functions']),sum(len(b['ops'])for f in t['functions']for b in f['blocks']),flush=True)
if __name__=='__main__':main()
