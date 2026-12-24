"""Independent source derivation, only explicit experimental v9 HCL2 profile."""
from pathlib import Path
import ast, hashlib, importlib.util, json, sys
ROOT=Path(sys.argv[1]).resolve(strict=True)
# This is the historical pre-HCL1-repair experiment. Never overwrite the
# frozen derivation and object sources using a newer (even valid) HCL1 owner.
for relative, expected in (
    ("tools/generate_hia_core_loan_module_object.py",
     "8a35faf9ee27389e1737266f84871a816d85fb2880c0d8e2e4085737221d80ee"),
    ("examples/hia_bootstrap/core_loan_module_object.hepta",
     "cfd5af30829427151f4e0d80be81fc51840806c97dad921aeef27bc5deb292f0"),
):
    if hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() != expected:
        raise SystemExit("Historical HCL2 predecessor identity mismatch: " + relative)
sys.path.insert(0,str(ROOT))
from tools import generate_hia_selfhost as base
from hepta.hia_agent_assembly import render_assembly, assemble_program
src=ROOT/"tools/generate_hia_core_loan_module_object.py"
spec=importlib.util.spec_from_file_location("explicit_hcl2_author",src)
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def exact(s,a,b):
 if s.count(a)!=1:raise ValueError(("unexpected original source",a))
 return s.replace(a,b,1)
old=g.source_program()
old_doc=g.document()
old_raw=render_assembly(old_doc).encode()
assert old_raw==(ROOT/"examples/hia_bootstrap/core_loan_module_object.hepta").read_bytes()
original_source=g.source_program
old_magic=g.MAGIC;old_flags=g.ELF_FLAGS
g.MAGIC=int.from_bytes(b"HIACOLN2","little")
g.ELF_FLAGS=int.from_bytes(b"HCL2","little")
g.NAMESPACE_PREFIX=b".hia_core_loan_v2."
assert len(g.NAMESPACE_PREFIX)==len(b".hia_core_loan_v1.")
# Explicit new version only: do not reinterpret old HCL1 framing or claim the
# existing wrapper native profile gained v9.
def source_program():
 s=original_source()
 s=exact(s,"        expect(s,w,"+str(base.W["hepta.hia.program.v8"])+")",
            "        put(w,"+str(base.SCHEMA_STATE)+",9)\n        expect(s,w,"+str(base.W["hepta.hia.program.v9"])+")")
 s=exact(s,"module_uint(s, 8) != 1:", "module_uint(s, 8) != 2:")
 return s
g.source_program=source_program
new=source_program()
doc=g.document()
raw=render_assembly(doc).encode()
p=assemble_program(raw)
def nodes(x):return {n.name:ast.dump(n,include_attributes=False) for n in ast.parse(x).body}
old_nodes=nodes(old);new_nodes=nodes(new)
assert set(old_nodes)==set(new_nodes)
changed=sorted(k for k in old_nodes if old_nodes[k]!=new_nodes[k])
assert set(changed)<={"compile","module_frame","module_namespace","module_finish"},changed
def counts(d):
 fs=d["functions"];bs=[b for f in fs for b in f["blocks"]]
 return {"functions":len(fs),"blocks":len(bs),"ops":sum(len(b["ops"]) for b in bs),
         "max_function_blocks":max(len(f["blocks"]) for f in fs),
         "max_block_params":max(len(b["params"]) for b in bs)}
out=Path(__file__).resolve().parent
(out/"core_loan_module_v9_object.hepta").write_bytes(raw)
r={"schema":"hepta.audit.experimental.hcl2-v9-derivation.v1","original_author_sha256":sha(src.read_bytes()),
   "original_source_sha256":sha(old_raw),"old_authoring_sha256":sha(old.encode()),"new_authoring_sha256":sha(new.encode()),
   "old_counts":counts(old_doc),"new_counts":counts(doc),"new_source_sha256":sha(raw),"new_core_sha256":p.sha256,
   "exact_changed_author_functions":changed,"old_frame_magic":old_magic,"new_frame_magic":g.MAGIC,
   "old_elf_flags":old_flags,"new_elf_flags":g.ELF_FLAGS,"new_typed_namespace":g.NAMESPACE_PREFIX.decode(),
   "schema_state":base.SCHEMA_STATE,"wrapper_table_end":g.WRAPPERS+128*16,
   "old_source_unchanged":True,"target_native_verified":False,"production_activated":False}
(out/"derivation.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
print(json.dumps(r,sort_keys=True))
