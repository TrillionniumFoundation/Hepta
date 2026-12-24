"""Exact HCL2 private metadata relocation; retain wire, limits and literal optimization."""
from pathlib import Path
import ast,hashlib,importlib.util,json,sys
ROOT=Path(sys.argv[1]).resolve(strict=True);sys.path.insert(0,str(ROOT))
from tools import generate_hia_selfhost as base
from hepta.hia_agent_assembly import render_assembly,assemble_program
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("explicit_hcl2_layout_author",ROOT/"tools/generate_hia_core_loan_module_object.py")
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
def sha(x):return hashlib.sha256(x).hexdigest()
def replace(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
g.MAGIC=int.from_bytes(b"HIACOLN2","little");g.ELF_FLAGS=int.from_bytes(b"HCL2","little");g.NAMESPACE_PREFIX=b".hia_core_loan_v2."
original=g.source_program
def source_program():
 s=original()
 s=replace(s,"        expect(s,w,"+str(base.W["hepta.hia.program.v8"])+")",
            "        put(w,"+str(base.SCHEMA_STATE)+",9)\n        expect(s,w,"+str(base.W["hepta.hia.program.v9"])+")")
 return replace(s,"module_uint(s, 8) != 1:", "module_uint(s, 8) != 2:")
g.source_program=source_program
old=source_program();old_doc=g.document();old_raw=render_assembly(old_doc).encode()
assert old_raw==(HERE/"core_loan_module_v9_object.hepta").read_bytes()
old_map={k:getattr(g,k) for k in ["MBASE","IMPORTS","EXPORTS","WRAPPERS"]}
metadata_end=old_map["WRAPPERS"]+128*16
# Actual inherited MBASE spans the old literal cache. The HCL2 author discards
# classic read_exports/export_wrapper and the separate keyword-table loader.
# Their former 11,680-byte interval is unused by this exact reached source.
start,end=1010448,1022128
delta=start-old_map["MBASE"];required=metadata_end-old_map["MBASE"]
assert start+required<=end and end==base.LITERAL_VALUES and start>=1004304+256*24
old_nodes=ast.parse(old).body
expected={"compile","fix_all","module_frame","module_exports","module_finish","relocation"}
# Only the old MBASE references are in this vacated classic export/keyword
# interval; no retained original author addresses the interval.
references={n.name:sorted(set(x.value for x in ast.walk(n) if isinstance(x,ast.Constant)
                           and type(x.value) is int and start<=x.value<end)) for n in old_nodes}
references={n:v for n,v in references.items() if v}
assert set(references)==expected and all(v==[old_map["MBASE"]] for v in references.values())
assert not set(n.name for n in old_nodes)&{"read_exports","export_wrapper","export_records","keyword_table_init","keyword_lookup_table"}
# Original literal cache [1022128,1040560) and RAX metadata kept intact.
assert old_map["IMPORTS"]==base.LITERAL_VALUES+2*8 and old_map["EXPORTS"]==base.LITERAL_VALUES+130*8
for k,v in old_map.items():setattr(g,k,v+delta)
new=source_program();new_doc=g.document();new_raw=render_assembly(new_doc).encode();p=assemble_program(new_raw)
def nodes(s):return {n.name:ast.dump(n,include_attributes=False) for n in ast.parse(s).body}
a=nodes(old);b=nodes(new);assert set(a)==set(b)
changed=sorted(k for k in a if a[k]!=b[k]);assert set(changed)==expected|{"core_export_wrapper"},changed
# Independently rewrite only exact four numeric addresses in old author.
class Delta(ast.NodeTransformer):
 def visit_Constant(self,node):
  if type(node.value) is int and node.value in old_map.values():
   return ast.copy_location(ast.Constant(node.value+delta),node)
  return node
assert ast.dump(Delta().visit(ast.parse(old)),include_attributes=False)==ast.dump(ast.parse(new),include_attributes=False)
def counts(doc):
 fs=doc["functions"];bs=[b for f in fs for b in f["blocks"]]
 return {"functions":len(fs),"blocks":len(bs),"operations":sum(len(b["ops"]) for b in bs)}
assert counts(old_doc)==counts(new_doc)
(HERE/"core_loan_module_v9_object_layout_fixed.hepta").write_bytes(new_raw)
report={"schema":"hepta.audit.experimental.hcl2-v9-layout-derivation.v1","old_hcl2_source_sha256":sha(old_raw),"new_hcl2_source_sha256":sha(new_raw),"new_core_sha256":p.sha256,
        "changed_author_functions":changed,"old_map":old_map,"new_map":{k:getattr(g,k) for k in old_map},
        "old_metadata_extent":[old_map["MBASE"],metadata_end],"new_metadata_extent":[start,start+required],
        "literal_extent":[base.LITERAL_VALUES,base.LITERAL_FLAGS+2048],"original_reached_address_references":references,
        "old_import_literal_index":2,"old_export_literal_index":130,"counts":counts(new_doc),"schema_and_limits_unchanged":True,"production_activated":False}
(HERE/"layout-derivation.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
print(json.dumps(report,sort_keys=True))
