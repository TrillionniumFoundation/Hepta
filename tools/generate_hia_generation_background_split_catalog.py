"""Reviewed independent BackgroundOptimizer core and rank products."""
from pathlib import Path
import json
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_native_fixed_component_catalog import source_program
ROOT=Path(__file__).resolve().parents[1]
EXPORTS=('hia_background_native_public','hia_background_native_context',
 'hia_background_native_finalizer','hia_background_native_registry')
def main():
    rows=json.loads((ROOT/'docs/HIA_BACKGROUND_NATIVE_SPLIT_CHILD_CATALOG.json').read_text())['components']
    assert [x['id']for x in rows]==[1,2]
    assert rows[0]['artifact']=='../hia-background-native-component.so'
    assert rows[0]['exports']==list(EXPORTS)
    assert rows[1]['artifact']=='../hia-background-rank.so'
    assert rows[1]['exports']==['hia_ndu_rank_engine']
    assert all(x['source_directory']=='.'for x in rows)
    tree=document(source_program(rows),'generation_background_split_catalog')
    assert len(tree['functions'])<=128
    assert sum(len(f['blocks'])for f in tree['functions'])<=1536
    assert sum(len(b['ops'])for f in tree['functions']for b in f['blocks'])<=8192
    p=ROOT/'examples/hia_bootstrap/generation_background_split_catalog.hepta'
    p.write_text(render_assembly(tree))
    print(p.name,p.stat().st_size,flush=True)
if __name__=='__main__':main()
