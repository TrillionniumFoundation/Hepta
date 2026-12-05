"""Author the seven-leaf native budget release declaration.

Python only serializes this development declaration. HIASTD01 executes source
capture, duplicate native compilation, checked native filters, fixed packing,
linking, identity checks and publication without Python in the runtime catalog.
"""
from tools.hia_current_release_construction import bind_current_construction_profile
from pathlib import Path
import hashlib,json
from tools.generate_hia_native_controller_release import (ControllerRecipe,BOOT,FILTER_POLICY,
    current_source_compiler,bind_checked_kit_body)

ROOT=Path(__file__).resolve().parents[1]
RECIPE=BOOT+'release_stage_llvm_budget.hiastd'
RECEIPT='docs/HIA_NATIVE_PROGRAM_LLVM_BUDGET_RELEASE_BUILD.json'
PUBLISHED=('hia-program-llvm-budget-values.so',)

def pin(r,value,record):
 r.node(8,(r.digest(value),r.literal(bytes.fromhex(record['sha256']))))
 r.node(8,(r.length(value),r.q(record['bytes'])))

def build_recipe():
 raw=(ROOT/RECEIPT).read_bytes();receipt=json.loads(raw)
 assert receipt['schema']=='hepta.hia.program-llvm-budget-native-release-build.v1'
 assert receipt['status']=='PASS'and receipt['native_construction_passed']
 assert receipt['recursive_algorithm_leaves']==7
 assert receipt['component_evidence']['value_comparison']['groups']==238
 assert receipt['component_evidence']['actual_faults']['groups']==4
 assert receipt['component_evidence']['atomic_snapshot']['groups']==1
 assert not receipt['full_release_pass']and not receipt['production_activated']
 assert not receipt['general_custom_key_hash_equality_qualified']
 paths=sorted(row['path']for row in receipt['modules'])
 assert len(paths)==15 and len(paths)==len(set(paths))
 assert all(p.endswith('.hepta')for p in paths)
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
 wrappers={}
 for name in('program_llvm_budget_packer','program_llvm_budget_values_packer','multiversion_runtime_linker'):
  body=r.native_filter(r.compiled[BOOT+name+'.hepta'],wide=False)
  pin(r,body,receipt['wrappers'][name]);wrappers[name]=body
 leafs=receipt['algorithm_leaf_paths']
 assert len(leafs)==len(set(leafs))==7
 assert leafs[0]==BOOT+'program_llvm_budget_values.hepta'
 parts=[r.compiled[p]for p in leafs[1:]]
 wire=r.concat(r.literal(b'HIABGPK1'),r.q(6),*(r.length(p)for p in parts),r.q(1),*parts)
 analysis=r.run(wrappers['program_llvm_budget_packer'],wire,0)
 pin(r,analysis,receipt['analysis_flat'])
 parts=[r.compiled[leafs[0]],analysis]
 wire=r.concat(r.literal(b'HIABGVPK'),r.q(2),*(r.length(p)for p in parts),r.q(0),*parts)
 obj=r.run(wrappers['program_llvm_budget_values_packer'],wire,0)
 pin(r,obj,receipt['object'])
 image=r.run(wrappers['multiversion_runtime_linker'],obj,0)
 pin(r,image,receipt['products'][PUBLISHED[0]])
 r.publish(PUBLISHED[0],image,receipt['products'][PUBLISHED[0]]['sha256'])
 pin(r,r.source(RECEIPT),dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
 resources=sorted((set(receipt['source_files'])-set(paths))|{RECEIPT})
 bind_checked_kit_body(r,r.small_builder,receipt['kits']['small'])
 assert tuple(r.published)==PUBLISHED
 assert len(r.nodes)<=8192 and r.next_handle<=2049 and len(r.binary())<=1048576
 bind_current_construction_profile(r, recipe_path=RECIPE, receipt_path=RECEIPT,
                                   receipt_bytes=raw, root=ROOT)
 return r,paths,resources

def registration(stage,paths,resources,published):
 assert isinstance(stage,int)and 1<=stage<=512
 s=str(stage)
 rows=['stage\t'+s+'\tnative-llvm-budget',
       'need\t'+s+'\t0\thia-source-build',
       'need\t'+s+'\t0\tselfhost.image.bin']
 rows+=['compile\t'+s+'\tllvm-budget\t'+Path(p).name+'\t'+p.removeprefix(BOOT)for p in paths]
 rows+=['kit\t'+s+'\t'+FILTER_POLICY+'\tnative_filter_packer.hepta']
 rows+=['resource\t'+s+'\t'+p for p in resources]
 rows+=['output\t'+s+'\t'+p for p in published]
 rows+=['framing\t'+s+'\t0\tHIABGPK1\tsix-analysis-leaves',
        'framing\t'+s+'\t0\tHIABGVPK\tseven-recursive-HIA-algorithm-leaves']
 return rows

def main():
 r,paths,resources=build_recipe();raw=r.binary();(ROOT/RECIPE).write_bytes(raw)
 print(json.dumps(dict(recipe=RECIPE,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
  nodes=len(r.nodes),handles=r.next_handle-1,paths=paths,resources=resources,products=r.published),indent=2))

if __name__=='__main__':main()
