from pathlib import Path
import ast,hashlib,json
BASE=Path('/workspace/scratch/38b49c2e4241')
OLD=BASE/'native-continuation-001/source53-bound-001'
NEW=BASE/'native-continuation-001/after-prepare-source53-bind-001/bound'
OUT=Path(__file__).parent
def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def assignments(source):
    return {n.targets[0].id:(ast.literal_eval(n.value),ast.get_source_segment(source,n))
            for n in ast.parse(source).body if isinstance(n,ast.Assign)
            and isinstance(n.targets[0],ast.Name)
            and n.targets[0].id in ('INPUT','PENDING_NATIVE_CONTRACT_PIN','EXPECTED_CHANGED_NATIVE_INPUTS','RUNNER_BRANCH')}
a=(OLD/'observe_current1913.py').read_text()
b=(NEW/'observe_current1913.py').read_text()
av,bv=assignments(a),assignments(b)
assert set(av)==set(bv)
expected=dict(av['INPUT'][0])
expected.update(head='27cf72205df9af0c740f13c1f54acc078ee2b0df',tree='21d6514982d9a055a45e321b7de81a98d41835b2',source_count=11344,source_bytes=722051693)
assert bv['INPUT'][0]==expected
assert bv['PENDING_NATIVE_CONTRACT_PIN'][0]==dict(bytes=376045,sha256='447b7de661539c21604cd9cd163c9279da2e2941724d98777c4fc782e47a85dd')
assert bv['EXPECTED_CHANGED_NATIVE_INPUTS'][0]==[]
assert bv['RUNNER_BRANCH'][0]=='audit/hia-after-prepare-source53-actions-38b4-v1'
restored=b
for key in bv:
    assert restored.count(bv[key][1])==1
    restored=restored.replace(bv[key][1],av[key][1])
assert restored==a
fa={n.name:ast.get_source_segment(a,n) for n in ast.parse(a).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
fb={n.name:ast.get_source_segment(b,n) for n in ast.parse(b).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
assert fa==fb and len(fa)==9
wa=(OLD/'hia-current1913-source.yml').read_text()
wb=(NEW/'hia-current1913-source.yml').read_text()
old_label=av['RUNNER_BRANCH'][0].removeprefix('audit/')
new_label=bv['RUNNER_BRANCH'][0].removeprefix('audit/')
assert wb.count(new_label)==2
wback=wb.replace(new_label,old_label).replace(expected['head'],av['INPUT'][0]['head'])
assert wback==wa
pins={p.name:pin(p.read_bytes()) for p in NEW.iterdir() if p.is_file()}
expected_sha={'observe_current1913.py':'318c16b9f6ec1513aa3fab13244082f55919163c','hia-current1913-source.yml':'0aca1f4cd34f152b53d15131a34a8f0a92ca9eb4','SOURCE.diff':'6ce770799836a46c4fcc8af34ac9736e502f21d5','WORKFLOW.diff':'46a7729afa94196e15ebc94bc47e32f459737678','BINDING_REVIEW.json':'abe5e45154e6e4da4ea19e09e1bd05bea1dd578f'}
assert set(pins)==set(expected_sha)
assert all(pins[n]['git_blob']==h for n,h in expected_sha.items())
root=json.loads((BASE/'normal-after-prepare-original-001/ROOT_READBACK.json').read_bytes())
assert root['native_contract_unchanged_and_all_1912_inputs_match']
assert root['generated_tree']==expected['tree'] and root['generated_files']==expected['source_count'] and root['generated_bytes']==expected['source_bytes']
report={'schema':'hepta.root.after-prepare-source53-static-peer.v1','status':'STATIC_PEER_GO','bindings':expected,'native_contract_pin':bv['PENDING_NATIVE_CONTRACT_PIN'][0],'expected_native_changes':[],'all_five_candidate_pins_verified':True,'complete_observer_inverse':True,'complete_workflow_inverse':True,'original_functions_whole_bytes_equal':9,'original_owner_deadlines_selectors_cleanup_and_result_predicates_unchanged':True,'original_source53_run':49637204289,'new_source53_executed':False,'whole_native_delivery_qualified':False,'candidate_pins':pins,'initial_data_reader_correction':'The first inverse check normalized the full audit/ branch but missed the workflow concurrency label without audit/. Only this data-read normalization was corrected; no product or candidate bytes changed.'}
raw=(json.dumps(report,indent=2)+'\n').encode()
(OUT/'ROOT_REVIEW.json').write_bytes(raw)
print(json.dumps({'review':pin(raw),'status':report['status']}))
