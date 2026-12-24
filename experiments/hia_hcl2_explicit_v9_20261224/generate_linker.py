"""Derive distinct HCL2 callable linker from the immutable original HIA author."""
from pathlib import Path
import ast,hashlib,importlib.util,json,sys
ROOT=Path(sys.argv[1]).resolve(strict=True)
sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly,assemble_program
src=ROOT/"tools/generate_hia_core_loan_module_linker.py"
spec=importlib.util.spec_from_file_location("explicit_hcl2_linker_author",src)
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
def sha(x):return hashlib.sha256(x).hexdigest()
def one(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
old=g.source_program(); doc=g.document(); raw=render_assembly(doc).encode()
assert raw==(ROOT/"examples/hia_bootstrap/core_loan_module_linker.hepta").read_bytes()
old_magic=g.MAGIC;old_flags=g.ELF_FLAGS
g.MAGIC=int.from_bytes(b"HIACLLN2","little");g.ABI_MAGIC=int.from_bytes(b"HIACLAB2","little")
g.STDIO_MAGIC=int.from_bytes(b"HIACLSN2","little");g.STDIO_ABI_MAGIC=int.from_bytes(b"HIACLSB2","little")
g.ELF_FLAGS=int.from_bytes(b"HCL2","little");g.PREFIX=b".hia_core_loan_v2."
original=g.source_program
def revised():
 s=original()
 s=one(s,f"    if (uint(s, 0, 8) != {g.MAGIC} and uint(s, 0, 8) != {g.STDIO_MAGIC}) or uint(s, 24, 8) != 1:",
         f"    if uint(s, 0, 8) != {g.MAGIC} or uint(s, 24, 8) != 2:")
 s=one(s,"    put(o, at + 8, 1)","    put(o, at + 8, 2)")
 return s
g.source_program=revised
new=revised();ndoc=g.document();nraw=render_assembly(ndoc).encode();p=assemble_program(nraw)
def nodes(x):return {n.name:ast.dump(n,include_attributes=False) for n in ast.parse(x).body}
a=nodes(old);b=nodes(new);assert set(a)==set(b)
changed=sorted(k for k in a if a[k]!=b[k])
assert set(changed)<={"link","objects","headers","loan_name","loan_descriptor","emit_image","emit_header","elf_header","elf","image"},changed
def coun(d):
 fs=d["functions"];bs=[b for f in fs for b in f["blocks"]]
 return {"functions":len(fs),"blocks":len(bs),"operations":sum(len(b["ops"]) for b in bs)}
D=Path(__file__).resolve().parent
(D/"core_loan_module_v9_linker.hepta").write_bytes(nraw)
r={"schema":"hepta.audit.experimental.hcl2-v9-linker-derivation.v1","original_author_sha256":sha(src.read_bytes()),
   "old_source_sha256":sha(raw),"new_source_sha256":sha(nraw),"new_core_sha256":p.sha256,
   "changed_author_functions":changed,"old_counts":coun(doc),"new_counts":coun(ndoc),"old_magic":old_magic,
   "new_callable_magic":g.MAGIC,"new_callable_descriptor":g.ABI_MAGIC,"new_refused_stdio_magic":g.STDIO_MAGIC,
   "old_elf_flags":old_flags,"new_elf_flags":g.ELF_FLAGS,"old_source_unchanged":True,
   "production_activated":False}
(D/"linker-derivation.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
print(json.dumps(r,sort_keys=True))
