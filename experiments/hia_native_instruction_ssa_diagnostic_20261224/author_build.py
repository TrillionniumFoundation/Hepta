"""Explicit development-only native reason/all-args variant; original source untouched."""
from pathlib import Path
from hashlib import sha256
import ast, json, os
from unittest.mock import patch
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_core_admission as author
from tools import hia_native_diagnostic_codegen as codegen
from tools.qualify_hia_selfhost import compile_stage
from tools.build_hia_json_preflight import current_sources
from tools.hia_selfhost_contract import validate_contract
ROOT = Path.cwd()
OUT = Path(os.environ['HIA_SSA_NATIVE_OUTPUT'])
OUT.mkdir()
def req(condition, message):
    if not condition:
        raise ValueError(message)
def sha(raw):return sha256(raw).hexdigest()
original = (ROOT/'examples/hia_bootstrap/core_admission.hepta').read_bytes()
req(sha(original)=='8cc5460de17b1f3a56cf2e74952fbc4100f9a499c9d8ed20a296eba4ede75d83','exact old/current source')
req(render_assembly(author.document()).encode()==original,'original source author byte reproduction')
prev = codegen.instrument_diagnostics
def instrument(nodes, **kwargs):
    req(kwargs=={'core': True},'whole Core only')
    result = prev(nodes, **kwargs)
    version=next(n for n in result if n.name=='diagnostic_begin')
    calls=[n for n in ast.walk(version) if isinstance(n,ast.Call) and ast.unparse(n)=='diagnostic_put(o, 8, 1)']
    req(len(calls)==1,'exact original trailer version')
    calls[0].args[2]=ast.Constant(2)
    block=next(n for n in result if n.name=='check_block')
    sites=[]
    for node in ast.walk(block):
        if not isinstance(node, ast.While) or ast.unparse(node.test)!='arg != 18446744073709551615':
            continue
        for i,stmt in enumerate(node.body[:-1]):
            if ast.unparse(stmt)=='value(w, o, arg)' and ast.unparse(node.body[i+1])=='if get(o, 0) != 0:\n    return 0':
                sites.append(node.body[i+1])
    req(len(sites)==1,'one precise native instruction value refusal')
    sites[0].body[:0]=ast.parse('''if get(o, 0) == 4294967285:
        diagnostic_put(o, 152, 1)
        diagnostic_put(o, 88, 0)
        diagnostic_arguments(w, o, ins)''').body
    return ast.fix_missing_locations(ast.Module(body=result,type_ignores=[])).body
with patch.object(codegen,'instrument_diagnostics',instrument):
    source=render_assembly(author.document()).encode()
req(source!=original,'distinct development source')
(OUT/'core-admission-ssa-v2.hepta').write_bytes(source)
cold=Path('/tmp/hia24d-current/1844-cold.json')
b3=Path('/tmp/hia24d-current/1844-cold.cold/qualification.evidence/B3.image.bin')
req(sha(cold.read_bytes())=='87f573ad4108ca7c56090000127ce237b409dca1b69b53688b141626b6ff6643','exact historical report')
req(sha(b3.read_bytes())=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96','exact historical B3')
r=json.loads(cold.read_bytes())
req(r['status']=='COLD_SELFHOST_REPLAY_PASS' and all(r['checks'].values()),'historical PASS only')
images=[]
for label in ('first','second'):
    image,receipt=compile_stage(OUT,label,b3,source)
    images.append(image.read_bytes())
req(images[0]==images[1] and len(images[0])<=1<<20,'native deterministic image limit')
manifest={'schema':'hepta.hia.core-admission-ssa-development.v2','source_sha256':sha(source),'image_sha256':sha(images[0]),'image_path':'first.image.bin','compiler_sha256':sha(b3.read_bytes())}
(OUT/'manifest.json').write_text(json.dumps(manifest,sort_keys=True)+'\n')
print(json.dumps({'original_source_sha256':sha(original),'actual_source_bytes':len(source),'manifest':manifest,'historical_cold_report_sha256':sha(cold.read_bytes()),'current_cold_qualified':False,'candidate_admitted':False}))
