"""Public LLVM root exposes real immutable record factories and refuses private domains."""
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_multiversion_future import document
from tools import generate_hia_generation_lease_owner_component_core as original
ROOT=Path(__file__).resolve().parents[1]
def source_program():
 source=original.source_program()
 token='        magic = word_load(s, 64)\n'
 if token not in source:token='        magic=word_load(s,64)\n'
 assert source.count(token)==1
 guards=''.join('        if magic=='+str(int.from_bytes(m,'little'))+':\n            return 4294967293\n'for m in(b'HIABVQ12',b'HIABVQ13'))
 source=source.replace(token,token+guards)
 public=' and action!=87:'
 assert source.count(public)==1
 return source.replace(public,' and action!=87 and action!=99 and action!=100:')
def main():
 t=document(source_program(),'program_llvm_public_root_core')
 p=ROOT/'examples/hia_bootstrap/program_llvm_public_root_core.hepta'
 p.write_text(render_assembly(t))
 print(p.name,p.stat().st_size,len(t['functions']),sum(len(f['blocks'])for f in t['functions']),sum(len(b['ops'])for f in t['functions']for b in f['blocks']),flush=True)
if __name__=='__main__':main()
