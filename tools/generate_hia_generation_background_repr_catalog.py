"""Fixed worker-representation candidate; prior split catalogs stay frozen."""
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_native_fixed_component_catalog import source_program
ROOT=Path(__file__).resolve().parents[1]
COMPONENTS=[{'id': 1, 'artifact': '../hia-background-native-component.so', 'source_directory': '.', 'exports': ['hia_background_native_public', 'hia_background_native_context', 'hia_background_native_finalizer', 'hia_background_native_registry'], 'bytes': 11424528, 'sha256': 'b97507a3b8012313494a4083bbed69fc6323660f0231fe8401b03b56357d5773'}, {'id': 2, 'artifact': '../hia-background-rank.so', 'source_directory': '.', 'exports': ['hia_ndu_rank_engine'], 'bytes': 4555536, 'sha256': '19fafba6d423d7cf2a3d21a4eb584eb4286d4f788850744f399cd8516cdfdeba'}]
def main():
 tree=document(source_program(COMPONENTS),"generation_background_repr_catalog")
 p=ROOT/"examples/hia_bootstrap/generation_background_repr_catalog.hepta"
 p.write_text(render_assembly(tree))
 print(p.name,p.stat().st_size,flush=True)
if __name__=="__main__":main()
