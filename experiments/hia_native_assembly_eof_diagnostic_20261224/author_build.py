"""Explicit development-only native EOF syntax reason; original parser unchanged."""
from pathlib import Path
from hashlib import sha256
import json, os
from unittest.mock import patch
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_assembly_core_frontend as author
from tools.qualify_hia_selfhost import compile_stage
ROOT=Path.cwd()
OUT=Path(os.environ['HIA_EOF_NATIVE_OUTPUT'])
OUT.mkdir()
def req(x,m):
    if not x:raise ValueError(m)
def sha(raw):return sha256(raw).hexdigest()
original=(ROOT/'examples/hia_bootstrap/assembly_core_frontend.hepta').read_bytes()
req(sha(original)=='c585ac80b034e05e0e03371f1eb9aefece3a6bb238860422f65a15d3a65f6f0d','exact prior native parser source')
req(render_assembly(author.document()).encode()==original,'original source author reproduces exactly')
source=author.SOURCE
init='    store_word(w, 136, positions)\n    valid = text_valid(s)'
eof='    if load_word(w, 48) != 1:\n        return 4294967295'
req(source.count(init)==source.count(eof)==1,'exact original parse branches')
req(all(f'word(w, {offset})' not in source and f'word(w, {offset},' not in source for offset in (208,240)),'unused workspace words')
source=source.replace(init,'    store_word(w, 136, positions)\n    store_word(w, 208, 2)\n    valid = text_valid(s)')
source=source.replace(eof,'''    if load_word(w, 48) != 1:
        phase = load_word(w, 48)
        if phase >= 2 and phase <= 4:
            final_line = number
            if start > length(s):
                final_line = number - 1
            store_word(w, 112, final_line)
            store_word(w, 240, 1)
        return 4294967295''')
with patch.object(author,'SOURCE',source):
    result=render_assembly(author.document()).encode()
req(result!=original,'distinct native candidate')
(OUT/'assembly-eof-diagnostic-v2.hepta').write_bytes(result)
cold=Path('/tmp/hia24d-current/1844-cold.json')
b3=Path('/tmp/hia24d-current/1844-cold.cold/qualification.evidence/B3.image.bin')
req(sha(cold.read_bytes())=='87f573ad4108ca7c56090000127ce237b409dca1b69b53688b141626b6ff6643','exact historical report')
req(sha(b3.read_bytes())=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96','exact historical compiler')
r=json.loads(cold.read_bytes());req(r['status']=='COLD_SELFHOST_REPLAY_PASS' and all(r['checks'].values()),'historic original cold PASS only')
images=[]
for label in ('first','second'):
    image,receipt=compile_stage(OUT,label,b3,result)
    images.append(image.read_bytes())
req(images[0]==images[1] and len(images[0])<=1<<20,'native deterministic image limit')
manifest={'schema':'hepta.hia.assembly-eof-diagnostic-development.v2','source_sha256':sha(result),'image_sha256':sha(images[0]),'image_path':'first.image.bin','compiler_sha256':sha(b3.read_bytes())}
(OUT/'manifest.json').write_text(json.dumps(manifest,sort_keys=True)+'\n')
print(json.dumps({'original_source_sha256':sha(original),'actual_source_bytes':len(result),'manifest':manifest,'historical_cold_report_sha256':sha(cold.read_bytes()),'current_cold_qualified':False,'candidate_admitted':False}))
