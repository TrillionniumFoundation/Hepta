"""Author an explicit Darwin scalar-call profile with original HIA limits."""
from __future__ import annotations
import argparse,ast,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_selfhost_aarch64 as original
from tools import generate_hia_selfhost_aarch64_compact as compact
pin=lambda raw:{"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def source_program():
 text,old_proof=original.source_program();functions=original._functions(text)
 before=functions["export_wrapper"];after=before;changes=[]
 def replace(old,new):
  nonlocal after
  assert after.count(old)==1,(old,after.count(old))
  after=after.replace(old,new,1);changes.append({"before":old,"after":new})
 replace("    i = 0\n    while i < count:\n","    i = 0\n    stack = 16\n    while i < count:\n        arg_type = get(w, fb + 48 + i * 8)\n")
 replace("            mem(o, w, 139, 0, 5, 16 + (i - 8) * 8)",
 """            bits = choose(arg_type == 5, 8, integer_width(arg_type))
            size = (bits >> 4) - (bits >> 6)
            width = 1 << size
            stack = (stack + width - 1) & (0 - width)
            emit4(o, w, 960495616 | (size << 30) | ((stack >> size) << 10) | 937)
            stack = stack + width""")
 replace("        normalize(o, w, get(w, fb + 48 + i * 8))","        normalize(o, w, arg_type)")
 reverse=after
 for c in reversed(changes):
  assert reverse.count(c["after"])==1
  reverse=reverse.replace(c["after"],c["before"],1)
 assert reverse==before
 functions["export_wrapper"]=after
 derived="\n\n".join(functions.values())+"\n"
 original_functions=original._functions(text)
 assert all(value==original_functions[name] for name,value in functions.items() if name!="export_wrapper")
 assert derived.replace(after,before,1)==text
 relation={"original_complete_wrapper":before,"darwin_complete_wrapper":after,"changes":changes,"complete_original_wrapper_inverse_exact":True,"all_other_functions_unchanged":True,"original_full_source":pin(text.encode()),"darwin_full_source":pin(derived.encode()),"stack_rule":"natural scalar width/alignment 1, 2, 4, or 8; start at incoming SP; exact-width unsigned load followed by original normalization","reserved_x18_unchanged":True,"variadic_or_floating_abi_claimed":False,"intermediate_container":"original canonical ELF64 AArch64 transport; output code uses Darwin scalar-call semantics; separate HIA owner produces Mach-O"}
 proof=dict(old_proof,output_target="arm64-apple-darwin",darwin_scalar_relation=relation)
 return derived,proof
def document():
 source=(ROOT/"tools/generate_hia_selfhost_aarch64_compact.py").read_bytes()
 tree=ast.parse(source);fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="document")
 before=ast.get_source_segment(source.decode(),fn);after=before;changes=[]
 for a,b in [("def document():","def darwin_document():"),("text, old_proof = original.source_program()","text, old_proof = darwin_source_program()"),("'module': 'selfhost_aarch64_compact'","'module': 'selfhost_aarch64_darwin_compact'")]:
  assert after.count(a)==1;after=after.replace(a,b,1);changes.append({"before":a,"after":b})
 reverse=after
 for c in reversed(changes):
  assert reverse.count(c["after"])==1;reverse=reverse.replace(c["after"],c["before"],1)
 assert reverse==before
 namespace=vars(compact).copy();namespace["darwin_source_program"]=source_program
 exec(compile(after,"<complete-inverse-Darwin-compact-author>","exec"),namespace)
 program,proof=namespace["darwin_document"]()
 old_program,old_proof=compact.document();old_hia=render_assembly(old_program).encode()
 assert pin(old_hia)=={"bytes":475855,"sha256":"4926f9b3b2648c591e24264b6ab5359e8c2c5b45ee62ab13f6e78bc947d3fffe"}
 assert (ROOT/"examples/hia_bootstrap/selfhost_aarch64_compact.hepta").read_bytes()==old_hia
 proof.update(schema="hepta.hia.darwin-scalar-compact-author.v1",original_linux_compact_source=pin(old_hia),original_author=pin(source),complete_original_document=before,complete_derived_document=after,document_changes=changes,complete_original_document_inverse_exact=True,original_compact_counts=old_proof["counts"],general_public_export_abi_qualified=False,full_darwin_cold_qualified=False)
 return program,proof
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--output",type=Path,required=True);p.add_argument("--report",type=Path,required=True);a=p.parse_args()
 program,proof=document();raw=render_assembly(program).encode()
 assert 0<len(raw)<=1048576
 proof["assembly"]=pin(raw)
 with a.output.open("xb") as f:f.write(raw)
 with a.report.open("x") as f:json.dump(proof,f,indent=2,sort_keys=True);f.write("\n")
 print(json.dumps({"status":"PASS","assembly":pin(raw),"counts":proof["counts"],"original_counts":proof["original_compact_counts"],"native_qualified":False}),flush=True)
if __name__=="__main__":main()
