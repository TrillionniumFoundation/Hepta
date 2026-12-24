"""Original matching-current builders for two existing native source-map owners."""
from pathlib import Path
from hashlib import sha256
import json,os
from tools.build_hia_json_preflight import admit_cold_build
from tools.build_hia_source_map_identity import build as identity_build
from tools.build_hia_source_diagnostic_selection import build as diagnostic_build
root=Path.cwd();base=Path(os.environ['HIA_MAP1953']);out=base/'build';out.mkdir()
cold=Path('/tmp/hia24d-current/1953-cold.json');b3=Path('/tmp/hia24d-current/1953-cold.cold/qualification.evidence/B3.image.bin')
def sha(raw):return sha256(raw).hexdigest()
def req(x,m):
    if not x:raise ValueError(m)
raw=cold.read_bytes();compiler=b3.read_bytes()
req(sha(raw)=='2dc1f9c63613afbaec21dbb18c008bc94c93a324e754cbf1a4086b9d4533631b' and sha(compiler)=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96','exact current cold/B3')
sources=admit_cold_build(compiler,raw);req(len(sources)==5365,'complete current source map')
rows=[]
for role,build,resource,expected in (
    ('identity',identity_build,'source_map_identity.hepta','405d5a07e4f32337c33603c7f1e5e71faafde60b6f0938fee2e56a07cc1adb76'),
    ('diagnostic',diagnostic_build,'source_diagnostic_selection.hepta','5070378c0eff44d7ae9181bd29594f59cd8f2ad3079bf65216fb958dcd5a532f')):
    original='examples/hia_bootstrap/'+resource;mirror='hepta/_data/'+original
    original_raw=(root/original).read_bytes();mirror_raw=(root/mirror).read_bytes()
    req(original_raw==mirror_raw and sha(original_raw)==sources[original]==sources[mirror],('exact original/mirror current source',role))
    manifest=build(out/role,b3,cold);value=json.loads(manifest.read_bytes());receipt=json.loads((manifest.parent/'build.json').read_bytes());image=(manifest.parent/value['image_path']).read_bytes()
    req(sha(image)==expected and value['image_sha256']==expected and value['source_sha256']==sha(original_raw)
        and receipt['cold_report_sha256']==sha(raw) and receipt['source_manifest']==sources
        and receipt['status']=='NATIVE_CANDIDATE_BUILT',('original matching-current builder',role))
    rows.append({'role':role,'manifest':value,'manifest_sha256':sha(manifest.read_bytes()),'build_report_sha256':sha((manifest.parent/'build.json').read_bytes()),'source_mirror_exact':True,'actual_original_current_builder':True,'previous_image_exact':True,'native_compile_receipt':receipt['native_compile_receipt']})
req(cold.read_bytes()==raw and b3.read_bytes()==compiler and admit_cold_build(compiler,raw)==sources,'exact current input custody after original builds')
(out/'report.json').write_text(json.dumps({'current_source_commit':'ab331cc2189cd0e0a201eeab8cc0508f0ffe2586','current_source_tree':'bd3651b5ed81e4dbb8675caaa558d065f80ae31a','cold_sha256':sha(raw),'actual_admit_cold_build':True,'source_members':len(sources),'rows':rows,'changed_source_candidate_admitted':False,'default_changed':False},sort_keys=True,indent=2)+'\n')
print(json.dumps(rows,sort_keys=True))
