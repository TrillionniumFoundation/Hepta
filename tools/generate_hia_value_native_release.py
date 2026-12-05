"""Declare the retained fifteen-leaf cancellation-aware HIA Value product.

Every runtime leaf is captured and compiled independently. The native HIA packer
emits exactly the already qualified Value body; consumers import this single
product. Python is only the development author of the retained HIASTD01 data.
"""
from tools.hia_current_release_construction import bind_current_construction_profile
from pathlib import Path
import hashlib,json
from tools.generate_hia_native_controller_release import (ControllerRecipe,BOOT,FILTER_POLICY,
    current_source_compiler,bind_checked_kit_body)

ROOT=Path(__file__).resolve().parents[1]
RECIPE=BOOT+'release_stage_value.hiastd'
RECEIPT='docs/HIA_NATIVE_VALUE_RELEASE_BUILD.json'
PUBLISHED=('hia-result-value.core.bin',)

def pin(r,value,record):
 r.node(8,(r.digest(value),r.literal(bytes.fromhex(record['sha256']))))
 r.node(8,(r.length(value),r.q(record['bytes'])))

def build_recipe():
 raw=(ROOT/RECEIPT).read_bytes();receipt=json.loads(raw)
 assert receipt['schema']=='hepta.hia.value-native-release-build.v2'
 assert receipt['status']=='PASS'and receipt['native_construction_passed']
 assert receipt['recursive_algorithm_leaves']==15 and receipt['value_protocol']=='HIABVP15'
 assert not receipt['full_release_pass']and not receipt['production_activated']
 assert receipt['production_source_only'] and receipt['empty_PATH_native_construction']
 # This receipt binds construction only; runtime semantics remain a separate gate.
 assert not receipt['semantic_qualification_complete'] and not receipt['whole_public_runtime_qualified']
 assert receipt['required_runtime_binding']=='sole-native15-plus-real-ID6-query-ACK-and-fixed-parent-finalizer'
 paths=sorted(row['path']for row in receipt['modules'])
 assert len(paths)==len(set(paths))and all(p.endswith('.hepta')for p in paths)
 assert {BOOT+FILTER_POLICY,BOOT+'native_filter_packer.hepta',BOOT+'selfhost.hepta'}<=set(paths)
 r=ControllerRecipe();r.compile_exact(paths)
 pin(r,r.import_product('hia-source-build'),current_source_compiler(receipt['compiler']))
 for row in receipt['modules']:
  assert row['two_builds_identical']
  pin(r,r.source_views[row['path']],row['source'])
  pin(r,r.compiled[row['path']],row['flat'])
 for path,record in sorted(receipt['source_files'].items()):
  assert Path(path).suffix in('.hepta','.S')
  pin(r,r.source(path),record)
 r.small_builder=r.checked_kit('native_filter_packer.hepta')
 pin(r,r.small_builder,receipt['kits']['small'])
 packer=r.native_filter(r.compiled[BOOT+'result_value_native15_packer.hepta'],wide=False)
 pin(r,packer,receipt['wrappers']['result_value_native15_packer'])
 parts=[r.compiled[path]for path in receipt['algorithm_leaf_paths']]
 assert len(parts)==15 and len(set(receipt['algorithm_leaf_paths']))==15
 wire=r.concat(r.literal(b'HIABVP15'),r.q(15),*(r.length(p)for p in parts),r.q(1),*parts)
 body=r.run(packer,wire,0);pin(r,body,receipt['products'][PUBLISHED[0]])
 r.publish(PUBLISHED[0],body,receipt['products'][PUBLISHED[0]]['sha256'])
 pin(r,r.source(RECEIPT),dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
 resources=sorted((set(receipt['source_files'])-set(paths))|{RECEIPT})
 bind_checked_kit_body(r,r.small_builder,receipt['kits']['small'])
 assert tuple(r.published)==PUBLISHED
 assert len(r.nodes)<=8192 and r.next_handle<=2049 and len(r.binary())<=1048576
 bind_current_construction_profile(r, recipe_path=RECIPE, receipt_path=RECEIPT,
                                   receipt_bytes=raw, root=ROOT)
 return r,paths,resources

def registration(stage,paths,resources,published):
 """Return records without changing the shared release stage table."""
 assert isinstance(stage,int)and 1<=stage<=512
 s=str(stage);rows=['stage\t'+s+'\tnative-value',
  'need\t'+s+'\t0\thia-source-build','need\t'+s+'\t0\tselfhost.image.bin']
 rows+=['compile\t'+s+'\tvalue\t'+Path(p).name+'\t'+p.removeprefix(BOOT)for p in paths]
 rows+=['kit\t'+s+'\t'+FILTER_POLICY+'\tnative_filter_packer.hepta']
 rows+=['resource\t'+s+'\t'+p for p in resources]
 rows+=['output\t'+s+'\t'+p for p in published]
 rows+=['framing\t'+s+'\t1\tHIABVP15\tfifteen-cancellation-HIA-leaves-one-final-Value']
 return rows

def main():
 r,paths,resources=build_recipe();raw=r.binary();(ROOT/RECIPE).write_bytes(raw)
 print(json.dumps(dict(recipe=RECIPE,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
  nodes=len(r.nodes),handles=r.next_handle-1,paths=paths,resources=resources,products=r.published),indent=2))

if __name__=='__main__':main()
