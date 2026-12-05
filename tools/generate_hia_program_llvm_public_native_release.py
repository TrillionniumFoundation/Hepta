"""Source-only native public LLVM release declaration.
Python serializes development declarations; production executes HIASTD01.
The shared stage number and installation order are assigned by the parent DAG.
"""
from tools.hia_current_release_construction import bind_current_construction_profile
from pathlib import Path
import hashlib,json
from tools.generate_hia_native_controller_release import (ControllerRecipe,BOOT,FILTER_POLICY,
    current_source_compiler,bind_checked_kit_body)
ROOT=Path(__file__).resolve().parents[1]
RECIPE=BOOT+'release_stage_llvm_public.hiastd'
RECEIPT='docs/HIA_NATIVE_PROGRAM_LLVM_PUBLIC_DEPOT_RELEASE_BUILD.json'
PUBLISHED=('hia-program-llvm-public.so',)
REQUIRES=('hia-source-build','selfhost.image.bin','hia-program-llvm-engine.so','hia-program-llvm-budget-values.so')

def pin(r,value,record):
    r.node(8,(r.digest(value),r.literal(bytes.fromhex(record['sha256']))))
    r.node(8,(r.length(value),r.q(record['bytes'])))

def build_recipe():
    raw=(ROOT/RECEIPT).read_bytes();receipt=json.loads(raw)
    assert receipt['schema']=='hepta.hia.program-llvm-public-depot-native-release-build.v1'
    assert receipt['status']=='PASS'and receipt['native_construction_passed']
    assert receipt['recursive_algorithm_leaves']==64 and receipt['distinct_algorithm_sources']==61
    assert receipt['component_evidence']['public_original']['groups']==187
    assert receipt['component_evidence']['actual_faults']['groups']==3
    assert not receipt['full_release_pass']and not receipt['production_activated']
    assert receipt['binding_request']=='HIAMVCB4' and receipt['component_loader_request']=='HIANLCF2'
    assert receipt['production_source_only'] and receipt['empty_PATH_native_construction']
    assert receipt['public_original_behavior_qualified']
    # Private adapter and complete runtime qualification remain separate gates.
    assert not receipt['private_compile_adapter_behavior_qualified'] and not receipt['whole_runtime_qualified']
    paths=sorted(row['path']for row in receipt['modules'])
    assert len(paths)==len(set(paths))==69
    assert all(p.endswith('.hepta')for p in paths)
    r=ControllerRecipe();r.compile_exact(paths)
    pin(r,r.import_product('hia-source-build'),current_source_compiler(receipt['compiler']))
    for row in receipt['modules']:
        assert row['two_builds_identical']
        pin(r,r.source_views[row['path']],row['source'])
        pin(r,r.compiled[row['path']],row['flat'])
    for path,record in sorted(receipt['source_files'].items()):
        assert Path(path).suffix in('.hepta','.S','.inc','.json','.hiadat')
        if path not in paths:pin(r,r.source(path),record)
    for name,record in sorted(receipt['external_products'].items()):
        assert name in REQUIRES
        pin(r,r.import_product(name),record)
    r.small_builder=r.checked_kit('native_filter_packer.hepta')
    pin(r,r.small_builder,receipt['kits']['small'])
    wrappers={}
    for name in('program_llvm_public_depot_components','program_llvm_public_depot_packer','multiversion_runtime_linker'):
        body=r.native_filter(r.compiled[BOOT+name+'.hepta'],wide=False)
        pin(r,body,receipt['wrappers'][name]);wrappers[name]=body
    leaves=receipt['algorithm_leaf_paths']
    assert len(leaves)==len(set(leaves))==61
    parts=[r.compiled[path]for path in leaves]
    parts.append(r.source(receipt['catalog_resource']))
    wire=r.concat(r.literal(b'HIALCMP1'),r.q(62),*(r.length(p)for p in parts),*parts)
    packet=r.run(wrappers['program_llvm_public_depot_components'],wire,0)
    pin(r,packet,receipt['component_packet'])
    obj=r.run(wrappers['program_llvm_public_depot_packer'],packet,0)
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
    s=str(stage);rows=['stage\t'+s+'\tnative-llvm-public']
    rows+=['need\t'+s+'\t0\t'+name for name in REQUIRES]
    rows+=['compile\t'+s+'\tllvm-public\t'+Path(p).name+'\t'+p.removeprefix(BOOT)for p in paths]
    rows+=['kit\t'+s+'\t'+FILTER_POLICY+'\tnative_filter_packer.hepta']
    rows+=['resource\t'+s+'\t'+p for p in resources]
    rows+=['output\t'+s+'\t'+name for name in published]
    return rows

def main():
    recipe,paths,resources=build_recipe()
    destination=ROOT/RECIPE;destination.write_bytes(recipe.binary())
    print(json.dumps(dict(recipe=RECIPE,nodes=len(recipe.nodes),handles=recipe.next_handle-1,bytes=len(recipe.binary()),compile_paths=len(paths),resources=len(resources),published=recipe.published,required_products=REQUIRES),indent=2))
if __name__=='__main__':main()
