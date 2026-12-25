from pathlib import Path
from hashlib import sha256
import os,json
from tools.build_hia_json_preflight import build
root=Path(os.environ['HIA_ARENA_PROOF_ROOT']);cold=Path(os.environ['HIA_ARENA_COLD_RECEIPT']);b3=Path(os.environ['HIA_ARENA_B3'])
manifest=build(root/'original-decoder-rebuild',b3,cold,candidate='decode-positions')
m=json.loads(manifest.read_bytes())
if m['schema']!='hepta.hia.core-json-decode-positions-native.v1' or m['source_sha256']!='3872a7815fc1912fc83e2821265bdc9ad0a97515a636ad71ab293ed690394dd8' or m['image_sha256']!='7285683404c900577f41640a1e98be9e76647c8fd1caefe1be6f23e9e140564c':
    raise ValueError('actual original decoder reproducibility mismatch')
if sha256((manifest.parent/m['image_path']).read_bytes()).hexdigest()!=m['image_sha256']:
    raise ValueError('actual decoder image byte mismatch')
print(json.dumps({'actual_manifest_sha256':sha256(manifest.read_bytes()).hexdigest(),'manifest':m,'fresh_original_matching_2017_build':True,'legacy_manifest_retagged':False},sort_keys=True))
