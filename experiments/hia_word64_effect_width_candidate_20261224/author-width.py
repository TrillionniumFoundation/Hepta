"""Separate exact original Word64 effect pair + explicitly unsigned comparisons."""
from pathlib import Path
from hashlib import sha256
import argparse,json,os,sys
OLD_OBJECT="11bdd82f3d4d0463947ec23dc2afe7dccc82bcce5eb213e251142ada416847e1"
FRONTEND="9fd7ba83508cf960d1debbd0025fc6a9f3497c973d1f31703ee4a35cf7e625c6"
def digest(raw):return sha256(raw).hexdigest()
def req(x,m):
 if not x:raise ValueError(m)
def main():
 p=argparse.ArgumentParser();p.add_argument("--compiler-root",type=Path,required=True);p.add_argument("--base",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 root=a.compiler_root.resolve(strict=True);base=a.base.resolve(strict=True);out=a.output.resolve();out.mkdir(mode=0o700);t=out/"author-temp";t.mkdir(mode=0o700)
 for k in ("HIA_COMPILER_MODULE_V4_OUTPUT","HIA_COMPILER_MODULE_V5_OUTPUT"):os.environ[k]=str(t)
 sys.path.insert(0,str(root));sys.path.insert(0,str(root/"experiments/hia_compiler_modules_v5"))
 import generate_compiler_module_v5 as v5
 from experiments.hia_compiler_owners_modular import generate_recursive_object as prior
 from experiments.hia_word64_consumers import generate_word64_object as oldo
 from hepta.hia_agent_assembly import assemble_program
 o=oldo.extend(oldo.original_source(v5,prior),v5,prior)
 o=prior.replace_once(o,"if effects != 14:","if effects > 14 or (effects & 1) != 0:")
 o=prior.replace_once(o,"if effects != 14 or borrowed_signature(w, fb, count, rt) != 1:","if effects > 14 or (effects & 1) != 0 or borrowed_signature(w, fb, count, rt) != 1:")
 old,core,names=prior.build(o,v5)
 req(old==(base/"object.hepta").read_bytes() and digest(old)==OLD_OBJECT,"exact prior candidate author reproduction")
 before=prior.definition(o,"module_value_operation")
 old_guard="if at != 1 and (at != 5 or (op != 345 and op != 346)):"
 new_guard="if (at < 1 or at > 4) and (at != 5 or (op != 345 and op != 346)):"
 after=prior.replace_once(before,old_guard,new_guard)
 anchor="        load_var(o, w, 0, a, 0)\n        load_var(o, w, 1, b, 0)\n        emit_bytes(o, w, 13121864, 3)"
 replacement="""        load_var(o, w, 0, a, 0)
        load_var(o, w, 1, b, 0)
        # Explicitly mask only newly admitted narrow operands. Full-width value
        # comparisons preserve original unsigned CMP/SETcc bytes.
        if at == 3:
            emit_bytes(o, w, 49353, 2)
            emit_bytes(o, w, 51593, 2)
        if at == 4:
            emit_bytes(o, w, 12629519, 3)
            emit_bytes(o, w, 13219343, 3)
        emit_bytes(o, w, 13121864, 3)"""
 # Encode mov eax,eax (89 c0), mov ecx,ecx (89 c9), movzx eax,al
 # (0f b6 c0), movzx ecx,cl (0f b6 c9). Use computed LE literals to avoid
 # typo-prone hand-entered constants, checked against literal byte oracle.
 for wrong,raw in zip(("49353","51593","12629519","13219343"),("89c0","89c9","0fb6c0","0fb6c9")):
  replacement=replacement.replace(wrong,str(int.from_bytes(bytes.fromhex(raw),"little")))
 after=prior.replace_once(after,anchor,replacement)
 o=prior.set_definition(o,"module_value_operation",after)
 raw,new,nn=prior.build(o,v5);req(names==nn and {x["name"] for x,y in zip(core["functions"],new["functions"],strict=True) if x!=y}=={nn["module_value_operation"]},"only original comparison body changed")
 req(assemble_program(raw).as_dict()==new,"exact complete new assembler")
 limits=json.loads((base/"sources.json").read_text())["limits"];observed=v5.counts(new)
 req(all(observed[k]<=v for k,v in limits.items()),"unchanged module capacities")
 frontend=(base/"frontend.hepta").read_bytes();req(digest(frontend)==FRONTEND,"exact untouched prior frontend")
 report={"schema":"hepta.audit.private-word64-effect-unsigned-width-source.v1","profile":"hia.explicit-word64-effect-unsigned-width.v1","base_object_source_sha256":OLD_OBJECT,"candidate_sources":{"frontend":FRONTEND,"object":digest(raw)},"changed_functions":{"module_value_operation":names["module_value_operation"]},"counts":observed,"limits":limits,"old_comparison_opcode_and_BOOL_eq_ne_unchanged":True,"unsigned_narrow_explicit_zero_extension":{"u32":["89c0","89c9"],"u8":["0fb6c0","0fb6c9"]},"ordinary_profile_changed":False,"G3_native_qualification":False}
 for name,r in (("frontend.hepta",frontend),("object.hepta",raw),("sources.json",(json.dumps(report,sort_keys=True,indent=2)+"\n").encode())):
  with (out/name).open("xb") as f:f.write(r)
 print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
