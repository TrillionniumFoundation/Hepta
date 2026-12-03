"""One fixed engine product catalog; author is outside production authority."""
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_native_fixed_component_catalog import source_program
ROOT=Path(__file__).resolve().parents[1]
ROWS=[dict(id=1,artifact='../hia-program-llvm-engine.so',source_directory='.',
 bytes=1434384,sha256='790b15fcbfa8e96068915ba500df5d511f384e2acda6d9248d60c09bfd55a82f',
 exports=['hia_program_llvm','hia_program_llvm_metadata']),
 dict(id=2,artifact='../hia-program-llvm-budget-values.so',source_directory='.',
 bytes=1102608,sha256='ff1214e5d76637f43c212e04dedd93ac25b72495d3cd21e631c540faebc9287e',
 exports=['hia_program_llvm_budget_values'])]
def main():
 t=document(source_program(ROWS),'program_llvm_engine_catalog')
 p=ROOT/'examples/hia_bootstrap/program_llvm_engine_catalog.hepta';p.write_text(render_assembly(t))
 print(p.name,p.stat().st_size,len(t['functions']),sum(len(f['blocks'])for f in t['functions']),sum(len(b['ops'])for f in t['functions']for b in f['blocks']),flush=True)
if __name__=='__main__':main()
