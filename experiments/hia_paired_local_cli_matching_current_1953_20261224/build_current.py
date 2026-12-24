"""Exact matching-current #1953 original cold admission + direct stock B3 resource builds."""
from pathlib import Path
from hashlib import sha256
import json,os
from tools.build_hia_json_preflight import admit_cold_build
from tools.qualify_hia_selfhost import compile_stage
from hepta.hia_json_source_positions_native import SCHEMA as POSITION_SCHEMA
from hepta.hia_core_ssa_diagnostic_v2 import SCHEMA as CORE_SCHEMA
from hepta.hia_assembly_eof_diagnostic_v2 import SCHEMA as PARSER_SCHEMA
root=Path.cwd();base=Path(os.environ['HIA_PAIRED1953'])
out=base/'current-build';out.mkdir()
cold=Path('/tmp/hia24d-current/1953-cold.json')
compiler=Path('/tmp/hia24d-current/1953-cold.cold/qualification.evidence/B3.image.bin')
def sha(raw):return sha256(raw).hexdigest()
def req(x,m):
    if not x:raise ValueError(m)
raw=cold.read_bytes();b3=compiler.read_bytes()
req(sha(raw)=='2dc1f9c63613afbaec21dbb18c008bc94c93a324e754cbf1a4086b9d4533631b','exact current cold receipt')
req(sha(b3)=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96','exact current B3')
sources=admit_cold_build(b3,raw)
req(len(sources)==5365,'current complete source closure')
inputs=[
 ('core','hepta/_core_ssa_v2/core-admission-ssa-v2.hepta',CORE_SCHEMA,'acf0cd91a549f33baba7b3544644b4f07ad957592235b30b9f5de730c46868e7'),
 ('parser','hepta/_assembly_eof_v2/assembly-eof-diagnostic-v2.hepta',PARSER_SCHEMA,'2b6786c3f3de5328968991c384ce0a3b3e65b302c3dab4c894e96f47c27e358d'),
 ('positions','examples/hia_bootstrap/json_source_positions.hepta',POSITION_SCHEMA,'7285683404c900577f41640a1e98be9e76647c8fd1caefe1be6f23e9e140564c')]
rows=[]
for name,rel,schema,expected in inputs:
    source=root/rel;source_bytes=source.read_bytes();d=sha(source_bytes)
    req(sources[rel]==d,('source custody',name))
    folder=out/name;folder.mkdir()
    image,receipt=compile_stage(folder,'candidate',compiler,source_bytes)
    image_bytes=image.read_bytes();ih=sha(image_bytes)
    req(ih==expected,('prior exact native image equality',name))
    repeat,rep_receipt=compile_stage(folder,'repeat',compiler,source_bytes)
    req(repeat.read_bytes()==image_bytes,'actual deterministic current native compile')
    value={'schema':schema,'source_sha256':d,'image_path':image.name,'image_sha256':ih,'compiler_sha256':sha(b3)}
    manifest=folder/'manifest.json';manifest.write_text(json.dumps(value,sort_keys=True)+'\n')
    req(source.read_bytes()==source_bytes,'source unchanged')
    rows.append({'role':name,'source_path':rel,'manifest':value,'manifest_sha256':sha(manifest.read_bytes()),'source_in_admitted_current':True,'prior_image_equal':True,'two_current_builds_identical':True,'native_receipt_sha256':sha((folder/'candidate.receipt.json').read_bytes()),'repeat_receipt_sha256':sha((folder/'repeat.receipt.json').read_bytes())})
req(compiler.read_bytes()==b3 and cold.read_bytes()==raw and admit_cold_build(b3,raw)==sources,'actual admitted input custody after')
(out/'report.json').write_text(json.dumps({'exact_current_source_commit':'ab331cc2189cd0e0a201eeab8cc0508f0ffe2586','exact_current_source_tree':'bd3651b5ed81e4dbb8675caaa558d065f80ae31a','exact_current_cold_sha256':sha(raw),'actual_admit_cold_build_before_after':True,'source_members':len(sources),'rows':rows,'ordinary_default_changed':False,'production_activated':False,'whole_native_delivery_qualified':False},sort_keys=True,indent=2)+'\n')
print(json.dumps(rows,sort_keys=True))
