"""Independent current full verifier after physical native evidence."""
from pathlib import Path
import hashlib,gzip,json,sys
W=Path(__file__).resolve().parent;R=W.parent/'hia-wave33-operation-envelope-joint/source';H=lambda b:hashlib.sha256(b).hexdigest()
D=W/'actual-proof';raw=gzip.decompress((D/'ACTUAL-RECOMPOSED-FINAL-CORE.json.gz').read_bytes());a=json.loads((D/'REPORT.json').read_bytes())
assert H(raw)==a['actual_final_core_sha256']=='9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e'
sys.path.insert(0,str(R))
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import render_assembly,assemble_program
from hepta import hia_program
assert Path(hia_program.__file__).resolve()==(R/'hepta/hia_program.py').resolve()
p=verify_program(raw);assert p.canonical_bytes==raw
assembly=render_assembly(json.loads(raw)).encode();assert H(assembly)=='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'
assert assemble_program(assembly).canonical_bytes==raw
r={'status':'CURRENT_ORIGINAL_FULL_VERIFIER_AND_ASSEMBLY_ROUNDTRIP_EXACT','current_source_support_sha256':H((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()),'verifier_source_sha256':H((R/'hepta/hia_program.py').read_bytes()),'actual_native_full_final_core_sha256':H(raw),'actual_final_author_assembly_sha256':H(assembly),'actual_native_report_sha256':H((D/'REPORT.json').read_bytes()),'runtime_execution':False,'matching_current_cold':False}
(D/'CURRENT-VERIFIER-READBACK.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print(json.dumps(r,sort_keys=True))
