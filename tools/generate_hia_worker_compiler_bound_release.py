"""Author independently registered native selected-Worker compiler material."""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
from tools import generate_hia_native_filter as filters
from tools import generate_hia_worker_compiler_bound as bound
from tools import generate_hia_worker_compiler_product_bind as binding
from tools.generate_hia_native_controller_release import FILTER_POLICY,WIDE_FILTER
from tools.generate_hia_release_collection_release import CollectionRecipe,template
from tools.generate_hia_release_stage_recipes import PROGRAMS,Recipe
ROOT=Path(__file__).resolve().parents[1]
RECIPE=PROGRAMS+"release_stage_worker_compiler_bound.hiastd"
IMAGES=(
 ("hia-worker-selected-compiler-policy.bin",bound.SOURCE),
 ("hia-worker-selected-compiler-binding.bin",binding.SOURCE),
 ("hia-worker-selected-compiler-sha256.bin",PROGRAMS+"sha256_stream.hepta"),
)
PACKER="hia-worker-selected-compiler-pack"
OUTPUTS=(PACKER,*(name for name,_ in IMAGES))
COMPILED=tuple(sorted({PROGRAMS+FILTER_POLICY,PROGRAMS+WIDE_FILTER,PROGRAMS+"selfhost.hepta",
 bound.PACKER_SOURCE,*(path for _,path in IMAGES)}))
SOURCES=(*COMPILED,bound.ADAPTER)
def build_recipe(root=ROOT):
    root=Path(root)
    r=CollectionRecipe()
    captured={name:(root/name).read_bytes() for name in SOURCES}
    for name in SOURCES:r.source(name)
    r.compile_exact(COMPILED)
    r.wide_builder=r.checked_kit(WIDE_FILTER)
    packed=r.native_filter(r.compiled[bound.PACKER_SOURCE],wide=True)
    prefix,calls=filters.template(wire_bytes=67108864,output_bytes=67108864,workspace_bytes=16777216)
    r.node(8,(packed,r.expected_elf(prefix,{"entry":calls[0]},(("entry",0),),(r.compiled[bound.PACKER_SOURCE],))))
    _,_,adapter_pin=template(root,bound.ADAPTER,bound.CALLS)
    r.node(9,(r.source_views[bound.ADAPTER],),adapter_pin)
    for name in SOURCES:r.node(8,(r.source_views[name],Recipe.source(r,name)))
    if any((root/name).read_bytes()!=raw for name,raw in captured.items()):
        raise ValueError("bound Worker compiler source changed during authoring")
    r.publish(PACKER,packed)
    for name,path in IMAGES:r.publish(name,r.compiled[path])
    if tuple(r.published)!=OUTPUTS:raise ValueError("bound Worker compiler publication order differs")
    if len(r.nodes)>8192 or r.next_handle>2049 or len(r.binary())>1048576:
        raise ValueError("bound Worker compiler release exceeds original DAG bounds")
    return r
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    recipe=build_recipe(args.root);raw=recipe.binary();path=args.root/RECIPE
    if args.check:
        if path.read_bytes()!=raw:raise SystemExit("bound Worker compiler release recipe differs")
    else:path.write_bytes(raw);path.chmod(0o644)
    print(json.dumps({"recipe":RECIPE,"bytes":len(raw),"sha256":sha256(raw).hexdigest(),
      "nodes":len(recipe.nodes),"handles":recipe.next_handle-1,"publications":recipe.published,
      "sources":SOURCES,"installed_selection_binding_qualified":False,"whole_native_worker_qualified":False},sort_keys=True))
