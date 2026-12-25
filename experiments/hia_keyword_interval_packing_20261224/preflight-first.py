import sys,pathlib,json,hashlib,ast
p=pathlib.Path(__file__).resolve().parent;root=pathlib.Path('/tmp/hia24d-current/2017-cold.cold/source');sys.path[:0]=[str(p),str(root)]
import candidate
from tools import generate_hia_selfhost_keyword_modules as original
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from tools.hia_selfhost_keyword_cases import lookup_source
from tools.hia_selfhost_limits import MAX_FUNCTIONS,MAX_BLOCKS,MAX_INSTRUCTIONS
sha=lambda b:hashlib.sha256(b).hexdigest();out=p/'preflight';out.mkdir();old=original.document('semantic');new=candidate.semantic_document_candidate();inventory=original.counts(new);assert inventory['functions']<=MAX_FUNCTIONS and inventory['blocks']<=MAX_BLOCKS and inventory['instructions']<=MAX_INSTRUCTIONS and inventory['maximum_SSA_names_per_function']<=2048 and all(r['blocks']<=256 for r in inventory['per_function']),inventory
old_raw=render_assembly(old).encode();new_raw=render_assembly(new).encode();assert old_raw==(root/original.SOURCE_PATHS['semantic']).read_bytes();assert old_raw!=new_raw;old_sha=verify_program(old).sha256;new_sha=verify_program(new).sha256
changed=[(a['name'],b['name']) for a,b in zip(old['functions'],new['functions'],strict=True) if a!=b];assert changed==[('f33','f33')],changed
original_keyword=original.keyword_source();candidate_keyword=candidate.keyword_source_candidate();assert original_keyword.split('    bucket = ',1)[1]==candidate_keyword.split('    bucket = ',1)[1];assert candidate_keyword.replace(candidate.NEW,candidate.OLD,1)==original_keyword
for offset in (0,3):
 a=candidate.original_guarded_probe_source(offset);b=candidate.original_guarded_probe_source(offset,candidate=True);assert a==lookup_source(offset).encode();(out/f'old-probe-{offset}.hepta').write_bytes(a);(out/f'new-probe-{offset}.hepta').write_bytes(b)
for label in ('old','new'):(out/f'{label}-explicit-probe.hepta').write_bytes(candidate.explicit_begin_size_probe_source(candidate=label=='new'))
(out/'old-semantic.hepta').write_bytes(old_raw);(out/'new-semantic.hepta').write_bytes(new_raw)
report={'status':'ACTUAL_ORIGINAL_AND_CANDIDATE_AUTHOR_SOURCE_PREFLIGHT_PASS','old_source_sha256':sha(old_raw),'new_source_sha256':sha(new_raw),'old_core_sha256':old_sha,'new_core_sha256':new_sha,'only_changed_typed_core_functions':changed,'old_inventory':original.counts(old),'new_inventory':inventory,'all_original_source_and_limits_retained':True,'probe_sha256':{f.name:sha(f.read_bytes()) for f in out.glob('*.hepta')}};(out/'report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ('old_inventory','new_inventory')},sort_keys=True));print('inventory',[(k,original.counts(old)[k],inventory[k]) for k in ('functions','blocks','instructions','maximum_SSA_names_per_function')])
