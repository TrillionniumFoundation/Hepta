"""NEW deterministic original published fixture-author replay, not old raw recovery."""
from pathlib import Path
import os,sys,json,hashlib,copy,inspect,subprocess,gzip
out=Path(__file__).resolve().parent
source=out.parent/'fixture-source-1888'
sys.path.insert(0,str(source))
from tests.test_hia_agent_entry import fixture
from hepta.hia_agent_assembly import render_assembly
sha=lambda b:hashlib.sha256(b).hexdigest()
def require(v,m):
    if not v:raise ValueError(m)
head=subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD','HEAD^{tree}'],text=True).splitlines()
require(head==['93b90a8ec31ecfa0c1a95a1e2ff2e584f5b00ede','4d6578c2aa6a3df253e675e6d3f53898c654e53b'],'exact historical author commit/tree')
def git_blob(raw):return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
authors=[]
for rel,pin in [('tests/test_hia_agent_entry.py','3dc95d712e13263c57bd9d57c1a3e07107a07354'),
                ('hepta/hia_agent_assembly.py','9843acd154d3138efe18b77a28a76cf1ccb0b307')]:
    raw=(source/rel).read_bytes()
    require(git_blob(raw)==pin,'actual exact original fixture author source '+rel)
    authors.append({'path':rel,'git_blob_sha1':pin,'source_sha256':sha(raw),'bytes':len(raw)})
require(Path(inspect.getsourcefile(fixture)).resolve()==(source/'tests/test_hia_agent_entry.py').resolve()
        and Path(inspect.getsourcefile(render_assembly)).resolve()==(source/'hepta/hia_agent_assembly.py').resolve(),
        'actual original imported author origins')
replay=(out/'original-published-replay.py').read_bytes()
require(git_blob(replay)=='effc64ccd0e379755cf0ef288707aa8e84d8aaed','exact original published replay source')
# This is precisely the original published fixture-generation slice (no prior
# CLI effects, old native route, or old process receipts are re-created).
doc=fixture();valid=json.dumps(doc).encode();assembly=render_assembly(doc)
bad=copy.deepcopy(doc);bad['functions'][0]['blocks'][0]['ops'][1]['args'][1]='missing'
bad_asm=assembly.replace('int.add.wrap(x,one)','int.add.wrap(x,missing)')
assert bad_asm!=assembly
raw_report=(out.parent/'exact-published-cli-fixtures/original-source-report.json').read_bytes()
require(sha(raw_report)=='651ea628504e529cd4e024f0c56f5ce9df6424fe6948fece46d5e3580af09254','exact published later prior input pins')
pins=json.loads(raw_report)['inputs'];rows=[]
for name,raw in [('valid.hia',valid),('valid.hepta',assembly.encode()),('bad.hia',json.dumps(bad).encode()),('bad.hepta',bad_asm.encode())]:
    p=out/name
    with p.open('xb') as f:f.write(raw)
    readback=p.read_bytes();require(readback==raw and sha(raw)==pins[name]['sha256'] and len(raw)==pins[name]['bytes'],'exact regenerated fixture differs from independent published prior input pin '+name)
    rows.append({'name':name,'bytes':len(raw),'new_actual_sha256':sha(raw),'published_original_input_sha256':pins[name]['sha256'],'exact_historical_byte_pin_equal':True})
require((out/'valid.hepta').read_bytes()==(out.parent/'exact-published-cli-fixtures/valid.hepta').read_bytes(),'independent existing remote exact valid assembly bytes')
report={'status':'NEW_DETERMINISTIC_ORIGINAL_AUTHOR_FIXTURE_REPRODUCTION_PASS','source_head':head[0],'source_tree':head[1],
        'author_source_files':authors,'original_published_replay_git_blob_sha1':git_blob(replay),'original_published_replay_sha256':sha(replay),
        'actual_fixture_function_source_sha256':sha(inspect.getsource(fixture).encode()),
        'actual_render_function_source_sha256':sha(inspect.getsource(render_assembly).encode()),
        'independent_published_historical_input_pin_report_sha256':sha(raw_report),'fixtures':rows,
        'actual_runtime':sys.version,'original_missing_raw_fixture_recovered':False,
        'new_fixture_bytes_reproduced_and_original_pin_equal':True,'old_command_receipt_reconstructed':False,
        'ordinary_default_changed':False,'current_matching_cold_qualified':False}
with (out/'reproduction-report.json').open('x') as f:json.dump(report,f,sort_keys=True,indent=2);f.write('\n')
print(json.dumps(report,sort_keys=True))
