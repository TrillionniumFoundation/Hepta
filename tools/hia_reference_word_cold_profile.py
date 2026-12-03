"""Explicit current cold caller for the two guarded reference VM profiles.

The complete original 55-root bundle, both original VM products, all sixty
phase plans and every old construction operation remain present.  Two new
native VM products and a separate 57-root bundle are authored here.  Only the
47 vm and two vm_30m bindings select the new products.  Full inverse checks
recover every predecessor byte; the original author module is never patched.
"""
from __future__ import annotations
import ast
import copy
from hashlib import sha256
import json
from pathlib import Path
import struct
from tools import generate_hia_cold_toolchain_build as original
from tools import hia_reference_word_access as words

PROFILE="guarded-word-v1"
AUTHOR_PIN=(38085,"a84584cab2d91946cdaa2ee3bb9df807e67b89fbe6a584036bdcc2cbfd557cdb")
BUNDLE_PIN=(305632,"3ba3cf9771d59eb0df6d17bb899572b9ecf4dfbde9431be09a8284b7cc86e421")
AUTHORITY_PIN=(114089,"5f55bc5620576b2fc89d0016d4de31d7e1715c0555145e571038e3e2c4031e51")
PREPARE_PIN=(12785,"586768b073e5338fa00ab4230e57e7d369c4524b42fc1477ee2cb2beb417b2cf")
PREPARE_ADDITIONS=(
 '    parser.add_argument("--reference-vm-profile", choices=("original", "guarded-word-v1"),\n                        default="original", help="explicit cold caller selection; original remains the default")\n',
 '        "reference_vm_profile": args.reference_vm_profile,\n',
 '        if args.reference_vm_profile == "guarded-word-v1":\n            from tools.hia_reference_word_cold_profile import generate\n',
)
CURRENT_BUNDLE=original.BOOT+"cold_reference_word/cold_bundle_recipe.hiadat"
SOURCE_PINS={
 "owned":(287942,"1c02032030248239a41eda6ab26c4afcbaf6c9946829b430990d1a788dc4b1e9"),
 "export-30m":(287951,"c19b28fbb3e895602bfdbe20debe12147fc106f816a541c9a3a883468b86e93b")}
VM_ROWS=((55,"reference_word_vm","cold_reference_word/owned_reference",7,"vm",47),
         (56,"reference_word_vm_30m","cold_reference_word/cold_export_reference_vm",33,"vm_30m",2))
EXTRA_SOURCES=tuple(sorted((CURRENT_BUNDLE,*(v["output"] for v in words.PROFILES.values()))))
def require(ok,why):
 if not ok:raise ValueError(why)
def pin(raw):return len(raw),sha256(raw).hexdigest()
def author_bytes():
 raw=Path(original.__file__).read_bytes()
 require(pin(raw)==AUTHOR_PIN,"complete fixed cold author changed")
 return raw
def inverse_prepare(raw):
 if pin(raw)==PREPARE_PIN:return raw
 restored=bytes(raw)
 for addition in PREPARE_ADDITIONS:
  data=addition.encode()
  require(restored.count(data)==1,"reference profile caller addition differs")
  restored=restored.replace(data,b"",1)
 require(pin(restored)==PREPARE_PIN,"complete original preparation caller inverse differs")
 return restored
def checked_parent_recipe(raw):
 require(pin(raw)==BUNDLE_PIN,"complete original 55-root recipe differs")
 require(original.qualification_helper_recipe(raw)==raw,"original helper composition changed")
 return raw
def inverse_recipe(raw):
 require(len(raw)>=256 and raw[:8]==b"HIAQBT01","reference caller bundle header")
 roots,phases,bindings=struct.unpack_from("<3Q",raw,16)
 if roots==55:return checked_parent_recipe(bytes(raw))
 require((roots,phases,bindings)==(57,60,907),"reference caller root/phase/binding inventory")
 require(len(raw)==256+(57+60)*384+907*288,"reference caller complete extent")
 require(struct.unpack_from("<2Q",raw,96)==(len(raw),len(raw)),"reference caller repeated extent")
 end=256+55*384
 for added,name,_,_,_,_ in VM_ROWS:
  require(raw[256+added*384:256+(added+1)*384]==original.qualification_helper_row(added,name),
          "reference caller appended root differs")
 restored=bytearray(raw[:end]+raw[end+2*384:])
 struct.pack_into("<Q",restored,16,55)
 struct.pack_into("<2Q",restored,96,len(restored),len(restored))
 start=256+(55+60)*384;counts={x[4]:0 for x in VM_ROWS}
 for i in range(907):
  at=start+i*288;kind,role=struct.unpack_from("<2Q",restored,at)
  n=struct.unpack_from("<Q",restored,at+24)[0]
  require(n<=128,"reference caller binding alias extent")
  alias=bytes(restored[at+160:at+160+n])
  for added,_,_,prior,label,_ in VM_ROWS:
   if kind==0 and role==added:
    require(alias==label.encode(),"reference caller added root used under another alias")
    struct.pack_into("<Q",restored,at+8,prior);counts[label]+=1
 require(counts=={x[4]:x[5] for x in VM_ROWS},"reference caller exact replacement counts")
 return checked_parent_recipe(bytes(restored))
def compose_recipe(raw):
 parent=inverse_recipe(raw);end=256+55*384
 extra=b"".join(original.qualification_helper_row(i,name) for i,name,*_ in VM_ROWS)
 result=bytearray(parent[:end]+extra+parent[end:])
 struct.pack_into("<Q",result,16,57)
 struct.pack_into("<2Q",result,96,len(result),len(result))
 start=256+(57+60)*384;counts={x[4]:0 for x in VM_ROWS}
 for i in range(907):
  at=start+i*288;kind,role=struct.unpack_from("<2Q",result,at)
  n=struct.unpack_from("<Q",result,at+24)[0];alias=bytes(result[at+160:at+160+n])
  for added,_,_,prior,label,_ in VM_ROWS:
   if kind==0 and role==prior and alias==label.encode():
    struct.pack_into("<Q",result,at+8,added);counts[label]+=1
 require(counts=={x[4]:x[5] for x in VM_ROWS},"original reference binding inventory changed")
 result=bytes(result)
 require(inverse_recipe(result)==parent,"complete original recipe inverse changed")
 return result
def inverse_authority(raw):
 value=json.loads(raw)
 require(isinstance(value,dict) and set(value)=={"schema","paths"},"reference caller source authority shape")
 paths=value["paths"]
 require(isinstance(paths,list) and paths==sorted(set(paths)),"reference caller source authority order")
 if not set(EXTRA_SOURCES).intersection(paths):
  require(pin(raw)==AUTHORITY_PIN,"complete original source authority differs")
  return raw
 require(set(EXTRA_SOURCES)<=set(paths),"partial reference caller source extension")
 old=dict(value,paths=[x for x in paths if x not in EXTRA_SOURCES])
 restored=(json.dumps(old,indent=2)+"\n").encode()
 require(pin(restored)==AUTHORITY_PIN,"complete original source authority inverse differs")
 return restored
def compose_authority(raw):
 original_raw=inverse_authority(raw);value=json.loads(original_raw)
 value["paths"]=sorted([*value["paths"],*EXTRA_SOURCES])
 result=(json.dumps(value,indent=2)+"\n").encode()
 require(inverse_authority(result)==original_raw,"reference caller authority inverse changed")
 return result
def source_profiles(root):
 result={}
 for profile,spec in words.PROFILES.items():
  old=(Path(root)/spec["parent"]).read_bytes()
  require(pin(old)==(spec["bytes"],spec["sha256"]),"reference caller original source changed")
  current=(Path(root)/spec["output"]).read_bytes()
  require(pin(current)==SOURCE_PINS[profile],"reference caller full profile source changed")
  require(current==words.rendered(profile,root=root),"reference caller source is not complete author output")
  result[profile]={"parent_sha256":spec["sha256"],"source":spec["output"],"bytes":len(current),"sha256":sha256(current).hexdigest()}
 return result
def appended_vm_author():
 """Derive only the new-root loop from the authenticated full old function."""
 raw=author_bytes();tree=ast.parse(raw);old=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=="stage_vms")
 require([a.arg for a in old.args.args]==["build"] and not old.args.kwonlyargs,"fixed VM author arguments")
 expected=ast.parse('s = build.stage("complete-vms").semantic_roots()').body[0]
 require(ast.dump(old.body[0],include_attributes=False)==ast.dump(expected,include_attributes=False),"fixed VM author stage creation")
 loops=[x for x in old.body if isinstance(x,ast.For)]
 require(len(loops)==1,"fixed VM author loop inventory")
 expected_iter=ast.parse('((7,"vm","owned_reference"),(33,"vm_30m","cold_export_reference_vm"))',mode="eval").body
 require(ast.dump(loops[0].iter,include_attributes=False)==ast.dump(expected_iter,include_attributes=False),"fixed VM author original products")
 new=copy.deepcopy(old);new.name="append_reference_word_vms";new.args.args[0].arg="s";new.body=new.body[1:]
 loop=next(x for x in new.body if isinstance(x,ast.For))
 loop.iter=ast.parse(repr(tuple(x[:3] for x in VM_ROWS)),mode="eval").body
 restored=copy.deepcopy(new);restored.name=old.name;restored.args=copy.deepcopy(old.args)
 restored.body.insert(0,copy.deepcopy(old.body[0]))
 next(x for x in restored.body if isinstance(x,ast.For)).iter=copy.deepcopy(loops[0].iter)
 require(ast.dump(restored,include_attributes=False)==ast.dump(old,include_attributes=False),"complete VM author AST inverse differs")
 module=ast.fix_missing_locations(ast.Module(body=[new],type_ignores=[]))
 scope=dict(vars(original));exec(compile(module,"<fixed-current-reference-vm-author>","exec"),scope)
 return scope[new.name]
class CurrentStage(original.Stage):
 def source(self,path):
  if self.name=="descriptor-and-entries" and path==original.BUNDLE_RECIPE:
   self.build.reference_bundle_uses+=1
   path=CURRENT_BUNDLE
  return super().source(path)
class CurrentBuild(original.Build):
 def __init__(self,root):
  super().__init__(root);self.reference_bundle_uses=0
 def stage(self,name):
  stage=CurrentStage(self,len(self.stages),name)
  self.stages.append(stage);return stage
def graph(root,*,entry=True,current=True):
 author_bytes();root=Path(root)
 parent=checked_parent_recipe((root/original.BUNDLE_RECIPE).read_bytes())
 if current:
  actual=(root/CURRENT_BUNDLE).read_bytes()
  require(actual==compose_recipe(parent),"current reference bundle is not exact author output")
  source_profiles(root);build=CurrentBuild(root)
 else:build=original.Build(root)
 original.stage_semantic(build)
 original.stage_orchestration(build,entry=entry)
 original.stage_tools(build)
 original.stage_vms(build)
 if current:appended_vm_author()(build.stages[-1])
 original.stage_inventories(build,original.phase_sources(parent))
 original.stage_binding(build,entry=entry)
 require(len(build.stages)==7,"reference caller keeps seven construction stages")
 if current:require(build.reference_bundle_uses==1,"current bundle must be selected exactly once")
 require(all(len(s.bindings)<=64 for s in build.stages),"original stage import bound")
 return build
def generate(root=original.ROOT,entry=True):
 root=Path(root);author_bytes()
 inverse_prepare((root/"tools/hia_native_cold_prepare.py").read_bytes())
 authority=(root/"docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes()
 require(authority==compose_authority(authority),"current reference source authority must be explicitly selected")
 build=graph(root,entry=entry,current=True)
 result=build.finish(root/original.PLANS)
 require(set(EXTRA_SOURCES)<=set(result["source_paths"]),"current construction omitted profile inputs")
 result["reference_vm_profile"]=PROFILE
 result["original_roots_retained"]=55
 result["current_vm_roots"]=[x[0] for x in VM_ROWS]
 return result

