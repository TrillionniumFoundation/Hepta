"""Complete current generation-depot source and graph successor.

The historical five buffers remain independently recoverable. Current source
capture is never replaced, and native construction evidence grants no complete
release, cold-build, installation or runtime qualification.
"""
from __future__ import annotations
from copy import deepcopy
from hashlib import sha256
import argparse,json,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if __package__ in (None,""):sys.path.insert(0,str(ROOT))
from tools import hia_current_depot_catalogs as depots
from tools import generate_hia_generation_identity_catalog as catalog_author
from tools.hia_native_toolchain_binding import parse_graph,encode_graph

SELF="tools/hia_current_generation_depot_successor.py"
EXECUTED_SOURCE=Path(__file__).read_bytes()
PROFILE="docs/HIA_CURRENT_GENERATION_DEPOT_SUCCESSOR_V1.json"
PROFILE_PIN={'bytes': 11479, 'sha256': 'c5f060ae079f6dc4a0bc8c77d95df4b972260b84dc2710fefe6d27ee83770c50'}
EVIDENCE="docs/hia_current_generation_depot_evidence/observations.json"
OBSERVER="tools/build_hia_current_generation_depots.py"
STAGE="generation_root"
BOOT="examples/hia_bootstrap/"
GRAPH=BOOT+"release_stage_generation_root.hiastd"
CATALOG="docs/HIA_GENERATION_IDENTITY_COMPONENT_CATALOG.json"
CATALOG_SOURCE=BOOT+"generation_component_identity_catalog.hepta"
PATHS=(depots.PROOF,depots.CONSTRUCTOR,CATALOG,CATALOG_SOURCE,GRAPH)
SOURCES=tuple(dict.fromkeys((SELF,PROFILE,EVIDENCE,OBSERVER,*depots.SOURCES,
 "tools/generate_hia_generation_identity_catalog.py",*PATHS)))
TARGETS={"prepare_import":300,"component_catalog_source":10,"component_catalog_flat":22,"component_catalog_json":867,"proof_catalog_source":5,"proof_catalog_flat":17,"constructor_catalog_source":115,"constructor_catalog_flat":127,"global_packet":1045,"global_object":1050,"global_capsule_packet":1063,"global_capsule":1068,"background_packet":1129,"background_object":1134,"background_capsule_packet":1139,"background_capsule":1144,"root_packet":1255,"root_object":1260,"root_image":1272}
HISTORICAL_PREPARE={"bytes":5612304,"sha256":"957af082da5810869c502d97a3022b0ecf1fb83d7f6d614aca86bb99916541ab"}
CURRENT_PREPARE={"bytes":5632784,"sha256":"7cab9a6cd7f860a3cda0edc0e2c3d0a08c3ab78f7a73413c5fe88c36074ee3f7"}

def require(ok,reason):
 if not ok:raise ValueError("current generation depot successor: "+reason)

def pin(raw):
 require(type(raw)is bytes,"complete immutable input required")
 return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}

def canonical(value):
 return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()

def _read_default(name):
 return (ROOT/name).read_bytes()

def _operands(op,args):
 if op in (1,11,12):return ()
 if op in (2,3,4,13,15,17):return args[:1]
 if op==6:return args[0],args[2]
 if op in (7,8,16):return args
 raise ValueError("operation outside the complete retained root domain")

def _bindings(nodes):
 definitions={};users={}
 for index,(op,handle,args,payload)in enumerate(nodes):
  if handle:
   require(handle not in definitions,"duplicate original handle")
   definitions[handle]=(index,op,args,payload)
  for parent in _operands(op,args):
   if parent:
    require(parent in definitions and definitions[parent][0]<index,"original operand order differs")
    users.setdefault(parent,[]).append(index)
 result={}
 for role,target in TARGETS.items():
  for view_op,field in ((13,"sha256"),(17,"bytes")):
   views=[(index,h)for index,(op,h,a,p)in enumerate(nodes)if op==view_op and a==(target,)and not p]
   require(len(views)==1,"one complete identity view required")
   view_index,view=views[0];found=[]
   for index in users[view]:
    op,handle,args,payload=nodes[index]
    if op!=8:
     require(field=="bytes"and op==16 and not payload and args.count(view)==1,
             "complete actual extent has an unrelated consumer")
     continue
    require(handle==0 and not payload and len(args)==2 and args.count(view)==1,"original identity comparison differs")
    found.append(args[1-args.index(view)])
   require(len(set(found))==1,"identity views select different literals")
   literal=found[0];index,op,args,payload=definitions[literal]
   require(op==12 and not args and len(payload)==(32 if field=="sha256"else 8),"typed identity literal differs")
   for consumer in users[literal]:
    op,handle,args,payload=nodes[consumer]
    require((op==8 and handle==0 and not payload and args in ((view,literal),(literal,view)))or
            (op==7 and handle==0 and field=="sha256"and args==(target,literal)),
            "identity literal has an unrelated data use")
   require(literal not in result,"overlapping complete identity domain")
   result[literal]={"node":index,"handle":literal,"subject":target,"role":role,"field":field,
                    "view":view,"view_node":view_index,"consumers":users[literal]}
 require(len(result)==38,"all nineteen complete identities required")
 return result

def transform_graph(raw,profile,*,inverse):
 relation=profile["relations"][GRAPH];source="after"if inverse else"before";target="before"if inverse else"after"
 require(pin(raw)==relation[source],"complete root source endpoint differs")
 published,nodes=parse_graph(raw)
 require(published==1 and len(nodes)==1867 and sum(op==8 for op,h,a,p in nodes)==578
         and encode_graph(published,nodes)==raw,"complete root graph inventory differs")
 bindings=_bindings(nodes);changed=set();result=list(nodes)
 for row in profile["literal_edits"]:
  handle=row["handle"];require(handle in bindings and handle not in changed,"unregistered or duplicate identity edit")
  expected=bindings[handle]
  require({k:row[k]for k in expected}==expected,"typed complete identity relationship differs")
  index=row["node"];op,h,args,payload=result[index]
  old,new=bytes.fromhex(row[source+"_hex"]),bytes.fromhex(row[target+"_hex"])
  require(payload==old and len(new)==len(old)and new!=old,"complete identity literal endpoints differ")
  result[index]=(op,h,args,new);changed.add(handle)
 require(changed and len(changed)<=38,"nonempty bounded literal successor required")
 value=encode_graph(published,result)
 require(pin(value)==relation[target]and len(value)==len(raw),"complete root successor identity differs")
 return value


def load_profile(read=None):
 read=read or _read_default
 require(read(SELF)==EXECUTED_SOURCE,"complete executing relation source differs")
 raw=read(PROFILE);require(pin(raw)==PROFILE_PIN,"complete successor profile differs")
 value=catalog_author.parse(raw)
 require(canonical(value)==raw and value["schema"]=="hepta.hia.current-generation-depot-successor.v1",
         "canonical explicit successor profile required")
 require(set(value["relations"])==set(PATHS)and value["native_execution_qualified"]is False
         and value["whole_cold_qualified"]is False and value["whole_native_delivery_qualified"]is False
         and value["historical_qualification_transferred"]is False,"five-source component-only boundary differs")
 observation=read(EVIDENCE)
 require(pin(observation)==value["construction"]["report"]and
         pin(read(OBSERVER))==value["construction"]["observer"],"complete native construction evidence or observer differs")
 record=catalog_author.parse(observation)
 require(record["schema"]=="hepta.hia.current-generation-depot-native-construction.v1"
         and record["scope"]=="COMPONENT_CONSTRUCTION_ONLY"and record["passed"]is True
         and record["complete_captured_inputs_unchanged"]is True
         and record["two_current_constructions_identical"]is True
         and record["source_modified"]is False and record["historical_qualification_transferred"]is False
         and record["whole_cold_qualified"]is False and record["whole_release_qualified"]is False
         and record["same_installation_qualified"]is False,"actual component construction scope differs")
 require(record["budget_seconds"]==1830 and record["per_native_call_seconds"]==120
         and 0<record["elapsed_seconds"]<=1830 and record["source_before"]==record["source_after"]
         and record["observer"]==value["construction"]["observer"]
         and record["source_before"]==value["construction"]["source"],"complete construction source or budget differs")
 require(record["candidate_graph"]==value["relations"][GRAPH]["after"]
         and record["discovery"]["literal_edits"]==value["literal_edits"],"actual proposed graph relationship differs")
 for label in ("retained_root","replay_1","replay_2"):
  graph=record[label]
  expected=value["relations"][GRAPH]["before"if label=="retained_root"else"after"]
  require(graph["graph"]==expected and graph["nodes"]==1867 and graph["original_publications"]==1
          and len(graph["comparisons"])==578 and all(row["matched"]is True for row in graph["comparisons"])
          and not graph["literal_edits"],"complete strict root construction differs: "+label)
 require(record["replay_1"]["publications"]==record["replay_2"]["publications"]==
         record["current_products"]==value["products"],"two complete current products differ")
 for label,expected in (("retained-prepare",HISTORICAL_PREPARE),("current-prepare",CURRENT_PREPARE)):
  graph=record[label]
  require(graph["nodes"]==768 and graph["original_publications"]==1 and
          graph["publications"]=={"hia-generation-prepare.so":expected}
          and all(row["matched"]is True for row in graph["comparisons"]),"actual complete prepare construction differs")
 require(record["native_calls"]and all(row["returncode"]==0 and
         row["stderr"]==pin(b"")and row["sealed_memfd"]is True and row["environment"]=={"PATH":""}
         and row["per_call_limit_seconds"]==120 for row in record["native_calls"]),
         "complete ordinary native-call evidence differs")
 for name in PATHS:
  if name!=GRAPH:
   require(record["candidate_sources"][name]==value["relations"][name],"actual source relation differs: "+name)
 require(set(record["candidate_sources"])==set(PATHS)-{GRAPH},"complete candidate source inventory differs")
 return value

def _catalog_previous(raw,profile):
 require(pin(raw)==profile["relations"][CATALOG]["after"],"complete current component catalog differs")
 value=catalog_author.parse(raw)
 require(canonical(value)==raw and len(value["components"])==7,"seven complete canonical component rows required")
 row=value["components"][2]
 require(row["id"]==3 and row["artifact"]=="hia-generation-prepare.so"and row["source_directory"]==""
         and len(row["exports"])==10 and {k:row[k]for k in ("bytes","sha256")}==CURRENT_PREPARE,
         "current complete prepare identity domain differs")
 old=deepcopy(value);old["components"][2].update(HISTORICAL_PREPARE)
 result=canonical(old)
 require(pin(result)==profile["relations"][CATALOG]["before"],"complete old component catalog differs")
 replay=deepcopy(old);replay["components"][2].update(CURRENT_PREPARE)
 require(canonical(replay)==raw,"complete component catalog replay differs")
 return result

def predecessors(read=None):
 read=read or _read_default
 profile=load_profile(read)
 current={name:read(name)for name in PATHS}
 require(all(pin(raw)==profile["relations"][name]["after"]for name,raw in current.items()),
         "actual current source endpoint differs")
 old={name:depots.predecessor(name,current[name],read)for name in depots.ROWS}
 old[CATALOG]=_catalog_previous(current[CATALOG],profile)
 render=lambda raw:catalog_author.render_assembly(catalog_author.document(
  catalog_author._source_program(catalog_author.parse(raw)["components"]),
  "generation_component_identity_catalog")).encode()
 require(render(current[CATALOG])==current[CATALOG_SOURCE],"complete current component-catalog author differs")
 old[CATALOG_SOURCE]=render(old[CATALOG])
 old[GRAPH]=transform_graph(current[GRAPH],profile,inverse=True)
 require(transform_graph(old[GRAPH],profile,inverse=False)==current[GRAPH],"complete root forward replay differs")
 require(set(old)==set(PATHS)and all(pin(raw)==profile["relations"][name]["before"]for name,raw in old.items()),
         "complete five-source inverse differs")
 return old,profile

def retained_graph(raw,stage,*,profile):
 return transform_graph(raw,profile,inverse=True)if stage==STAGE else raw

def bind_graph(raw,stage,*,profile):
 return transform_graph(raw,profile,inverse=False)if stage==STAGE else raw

def observation(read=None):
 old,profile=predecessors(read)
 return {"schema":"hepta.hia.current-generation-depot-source-selection.v1",
  "paths":profile["relations"],"complete_historical_predecessors":len(old),
  "original_nodes":1867,"original_comparisons":578,"original_publications":1,
  "literal_edits":len(profile["literal_edits"]),"physical_capture_rewritten":False,
  "historical_qualification_transferred":False,"native_execution_qualified":False,
  "whole_cold_qualified":False,"whole_native_delivery_qualified":False}

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.parse_args()
 print(json.dumps(observation(),sort_keys=True),flush=True)

if __name__=="__main__":main()
