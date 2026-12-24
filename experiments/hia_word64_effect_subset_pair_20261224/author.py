"""Separate experimental borrowed Word64 narrow effect pair, no ordinary selection."""
from pathlib import Path
from hashlib import sha256
import argparse,json,os,subprocess,sys
PROFILE="hia.explicit-recursive-bool-word64-effect-subset-pair.v1"
HEAD="9a82b6d732ea3458b25f44ca1c5e7a611d092e07"
TREE="2db532e7d7aeb2adb1ca565801fc9e9afc00a695"
def digest(raw):return sha256(raw).hexdigest()
def req(ok,m):
 if not ok:raise ValueError(m)
def generate(root):
 root=Path(root).resolve(strict=True)
 def git(*a):return subprocess.run(["git","-C",str(root),*a],capture_output=True,text=True,check=True).stdout.strip()
 req(git("rev-parse","HEAD","HEAD^{tree}").splitlines()==[HEAD,TREE] and not git("status","--porcelain=v1"),"exact clean source root")
 sys.path.insert(0,str(root));sys.path.insert(0,str(root/"experiments/hia_compiler_modules_v5"))
 import generate_compiler_module_v5 as v5
 import generate_compiler_module_v5_transport as transport
 from experiments.hia_compiler_owners_modular import generate_recursive_object as prior,generate_boolean_frontend as oldf
 from experiments.hia_word64_consumers import generate_word64_object as oldo
 from hepta.hia_program import verify_program
 from hepta.hia_agent_assembly import render_assembly,assemble_program
 original_front,front_core,front_meta=oldf.document()
 original_obj,obj_core,obj_meta=oldo.document()
 req(original_front==(root/"experiments/hia_compiler_owners_modular/frontend_bool_ops.hepta").read_bytes() and original_obj==(root/"experiments/hia_word64_consumers"/oldo.SOURCE_NAME).read_bytes(),"original exact owner source and author replay")
 f=transport.frontend_source_program()
 anchor="if mp_type(w, child(w, returns)) != 1 and mp_type(w, child(w, returns)) != 3:"
 f=prior.replace_once(f,anchor,anchor[:-1]+" and mp_type(w, child(w, returns)) != 5:")
 def front(s):
  checked,_,names=transport.authored_document(s,"compiler_module_v5_frontend",transport.Builder)
  return verify_program(checked).as_dict(),names
 old_front,fnames=front(f);req(old_front==front_core,"exact original frontend author replay")
 f=prior.replace_once(f,"if mp_effects(w, field(w, item, 16)) != 14:","if mp_effects(w, field(w, item, 16)) == 16:") if "if mp_effects(w, field(w, item, 16)) != 14:" in f else f
 # The generated source is already literal-expanded; bind the unique original
 # mask14 check exactly, change only the invalid-sentinel comparison.
 import re
 matches=re.findall(r"if mp_effects\(w, field\(w, item, [0-9]+\)\) != 14:",f)
 if matches:
  req(len(matches)==1,"one native import effect admission")
  f=prior.replace_once(f,matches[0],matches[0].replace("!= 14","== 16"))
 new_front,new_fnames=front(f)
 req(fnames==new_fnames and {x["name"] for x,y in zip(old_front["functions"],new_front["functions"],strict=True) if x!=y}=={fnames["mp_metadata"]},"only original import metadata function changes")
 o=oldo.extend(oldo.original_source(v5,prior),v5,prior)
 old_raw,old_core,onames=prior.build(o,v5);req(old_raw==original_obj and old_core==obj_core,"exact original Word64 object author replay")
 o=prior.replace_once(o,"if effects != 14:","if effects > 14 or (effects & 1) != 0:")
 o=prior.replace_once(o,"if effects != 14 or borrowed_signature(w, fb, count, rt) != 1:","if effects > 14 or (effects & 1) != 0 or borrowed_signature(w, fb, count, rt) != 1:")
 objraw,new_obj,new_onames=prior.build(o,v5)
 req(onames==new_onames and {x["name"] for x,y in zip(old_core["functions"],new_obj["functions"],strict=True) if x!=y}=={onames["module_frame"],onames["module_function"]},"only original object declaration/import shape changes")
 req("get(w, fb + 184) != 1 or get(w, fb + 176) != 14" in prior.definition(o,"validate_exports"),"original public mask14")
 req("require_effects(w, get(w, fb + 176))" in prior.definition(o,"module_instruction"),"original callee required effects")
 req("module_hex(o, w, get(w, fb + 176), 2)" in prior.definition(o,"module_namespace"),"exact symbol effect binding")
 # Layout exact reserved extents from original complete source, no change.
 from tools import generate_hia_borrowed_cfg_module_object as old_layout
 req("1040576 + 8" in prior.definition(o,"module_frame") and "1040832 + i * 8" in prior.definition(o,"module_frame") and "1041856 + i * 32" in prior.definition(o,"module_frame"),"existing module tables")
 intervals=[(1010448,1010448+128*48,"classic export table"),(1022128,1040560,"literal cache"),(1040576,1040832,"module metadata"),(1040832,1040832+128*8,"module imports"),(1041856,1041856+128*32,"module exports"),(oldo.SCHEMA_STATE,oldo.SCHEMA_STATE+8,"schema flag")]
 req(all(x[1]<=y[0] for x,y in zip(intervals,intervals[1:])) and intervals[-1][1]==1<<20,"disjoint original reserved intervals")
 fraw=render_assembly(new_front).encode()
 limits=obj_meta["limits"];counts={"frontend":v5.counts(new_front),"object":v5.counts(new_obj)}
 req(all(all(c[k]<=v for k,v in limits.items()) for c in counts.values()),"unchanged native module capacities")
 req(assemble_program(objraw).as_dict()==new_obj and assemble_program(fraw).as_dict()==new_front,"generated exact assembly")
 metadata={"schema":"hepta.audit.experimental-word64-effect-subset-pair-source.v1","profile":PROFILE,"source_commit":HEAD,"source_tree":TREE,"front_changed":{"mp_metadata":fnames["mp_metadata"]},"object_changed":{"module_frame":onames["module_frame"],"module_function":onames["module_function"]},"original_sources":{"frontend":digest(original_front),"object":digest(original_obj)},"candidate_sources":{"frontend":digest(fraw),"object":digest(objraw)},"counts":counts,"limits":limits,"reserved_intervals":intervals,"per_operation_callee_effect_and_public_export_exact14_retained":True,"typed_effect_namespaced_symbol_retained":True,"ordinary_profile_changed":False,"actual_G3_owner_qualification":False}
 return {"old_frontend":original_front,"old_object":original_obj,"frontend":fraw,"object":objraw},metadata
def main():
 p=argparse.ArgumentParser();p.add_argument("--compiler-root",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 a.output.mkdir(mode=0o700);temp=a.output/"author-temp";temp.mkdir(mode=0o700)
 for name in ("HIA_COMPILER_MODULE_V4_OUTPUT","HIA_COMPILER_MODULE_V5_OUTPUT"):os.environ[name]=str(temp.resolve())
 raws,meta=generate(a.compiler_root)
 for name,raw in raws.items():
  with (a.output/(name+".hepta")).open("xb") as f:f.write(raw)
 with (a.output/"sources.json").open("x") as f:json.dump(meta,f,sort_keys=True,indent=2);f.write("\n")
 print(json.dumps(meta,sort_keys=True))
if __name__=="__main__":main()
