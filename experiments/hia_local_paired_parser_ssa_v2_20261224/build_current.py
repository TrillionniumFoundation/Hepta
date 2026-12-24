"""Use actual admitted #1943 B3 for original legacy positions and exact development v2 images."""
from pathlib import Path
from hashlib import sha256
import json,os
from tools.build_hia_json_preflight import admit_cold_build
from tools.qualify_hia_selfhost import compile_stage
from hepta.hia_json_source_positions_native import SCHEMA as POSITION_SCHEMA
root=Path.cwd()
base=Path('/tmp/hia-assembly-eof-diagnostic-1943')
out=base/'current-build';out.mkdir()
cold=Path('/tmp/hia24d-current/1943-cold.json')
compiler=Path('/tmp/hia24d-current/1943-cold.cold/qualification.evidence/B3.image.bin')
def sha(raw):return sha256(raw).hexdigest()
def req(x,m):
    if not x:raise ValueError(m)
raw=cold.read_bytes();b3=compiler.read_bytes()
req(sha(raw)=='311af23ff0f7214a846276b9e4def558a0a240d1ae471a0c022fa76a8ac520ee','exact current cold receipt')
req(sha(b3)=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96','exact current B3')
sources=admit_cold_build(b3,raw)
inputs=[
 ('core','hepta/_core_ssa_v2/core-admission-ssa-v2.hepta',root/'hepta/_core_ssa_v2/core-admission-ssa-v2.hepta','hepta.hia.core-admission-ssa-development.v2','acf0cd91a549f33baba7b3544644b4f07ad957592235b30b9f5de730c46868e7'),
 ('parser',None,base/'build/assembly-eof-diagnostic-v2.hepta','hepta.hia.assembly-eof-diagnostic-development.v2','2b6786c3f3de5328968991c384ce0a3b3e65b302c3dab4c894e96f47c27e358d'),
 ('positions','examples/hia_bootstrap/json_source_positions.hepta',root/'examples/hia_bootstrap/json_source_positions.hepta',POSITION_SCHEMA,None)]
rows=[]
for name,rel,source,schema,expected in inputs:
    source_bytes=source.read_bytes();d=sha(source_bytes)
    if rel is not None:req(sources[rel]==d,('source custody',name))
    else:req(d=='a500d3d4073cdbe65d3faf8a48e3680c0b9761416c8b999fb3780ac3b894e47c' and d not in sources.values(),'distinct added development parser')
    folder=out/name;folder.mkdir()
    image,receipt=compile_stage(folder,'candidate',compiler,source_bytes)
    image_bytes=image.read_bytes();ih=sha(image_bytes)
    if expected is not None:req(ih==expected,('historical independently compiled image equality',name))
    if name=='positions':
        second,_=compile_stage(folder,'repeat',compiler,source_bytes)
        req(second.read_bytes()==image_bytes,'legacy source position deterministic native compile')
    value={'schema':schema,'source_sha256':d,'image_path':image.name,'image_sha256':ih,'compiler_sha256':sha(b3)}
    manifest=folder/'manifest.json';manifest.write_text(json.dumps(value,sort_keys=True)+'\n')
    req(source.read_bytes()==source_bytes,'source unchanged')
    rows.append({'role':name,'manifest':value,'manifest_sha256':sha(manifest.read_bytes()),'source_in_admitted_base':rel is not None,'historical_image_equal':expected is not None,'native_receipt_sha256':sha((folder/'candidate.receipt.json').read_bytes())})
req(compiler.read_bytes()==b3 and cold.read_bytes()==raw and admit_cold_build(b3,raw)==sources,'actual admitted input custody after')
(out/'report.json').write_text(json.dumps({'exact_current_cold_sha256':sha(raw),'actual_admit_cold_build':True,'source_members':len(sources),'rows':rows,'changed_package_candidate_cold_qualified':False,'ordinary_default_changed':False},sort_keys=True,indent=2)+'\n')
print(json.dumps(rows,sort_keys=True))
