"""Read frozen source and original metadata only. Never import project modules."""
from pathlib import Path
import ast, hashlib, json
R=Path(__file__).resolve().parent
A=Path('/tmp/hia-normal-package-49633842651-original-38b4-v1')
def pin(b):
    return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def source(name):return (R/name).read_bytes()
def functions(b):
    lines=b.splitlines(keepends=True)
    return {n.name:b''.join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(b).body if isinstance(n,ast.FunctionDef)}
old=source('INVERSE.py');new=source('SOURCE.py')
assert pin(old)['git_blob']=='c319a131660f5f70e3b8fa967d284e0b00dc442e'
assert pin(new)['git_blob']=='1ec7b1ea078f18f4c407bbe33e1e86f95fba85be'
assert functions(old)==functions(new) and len(functions(new))==9
start=new.index(b'\n    argv = [sys.executable, "-B", "tools/run_hia_unittest_gate.py", *INPUT["test_selectors"]]')+1
marker=b'    report["passed"] = True\n'
owner=new[start:new.index(marker,start)+len(marker)]
assert len(owner)==2144 and pin(owner)['sha256']=='676e0ff104eb97552f33198c9104b476e90ff521576f469bf13093f1fa57881e'
tail=new[new.index(b'except BaseException as error:\n    report.update(passed=False'):]
assert len(tail)==1068 and pin(tail)['sha256']=='792f340c02ef02bd360ba226de33affe034897d1d7a37477866abd4be4a8ac73'
wf=source('WORKFLOW.yml');owf=source('original-workflow.yml')
assert owf.count(b'UNBOUND_FINAL_SOURCE53_COMMIT')==1
assert owf.replace(b'UNBOUND_FINAL_SOURCE53_COMMIT',b'1c4823c96d1223ced35020124fc4467e92bdf9c5')==wf
contract_raw=source('retained-contract.json');assert pin(contract_raw)['git_blob']=='06846a494c6ce0d6f35ae76f816dc4c35cac3c68'
contract=json.loads(contract_raw)['source_identity']['files']
authority=json.loads((A/'current-cas/5d5c3361c2202bfed4e6deb697e62c7bd17efb2d').read_bytes())['paths']
maps=json.loads((A/'history-inputs/normal-author-001/AFTER_GENERATE.json').read_bytes())['files']
assert len(authority)==len(set(authority))==1913
assert len(contract)==1912 and set(contract)==set(authority)-{'docs/HIA_SELFHOST_CORE_SUPPORT.json'}
pending=sorted(n for n,h in contract.items() if maps[n]['sha256']!=h)
assign={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(new).body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('INPUT','EXPECTED_CHANGED_NATIVE_INPUTS','PENDING_NATIVE_CONTRACT_PIN')}
assert pending==assign['EXPECTED_CHANGED_NATIVE_INPUTS'] and len(pending)==4
assert assign['PENDING_NATIVE_CONTRACT_PIN']=={k:pin(contract_raw)[k] for k in ('bytes','sha256')}
assert len(maps)==assign['INPUT']['source_count']==11344 and sum(r['bytes'] for r in maps.values())==assign['INPUT']['source_bytes']==722051881
before=source('data-reader-original.py').decode();after=source('data-reader.py').decode();changes=json.loads(source('data-reader-changes.json'))
forward=before.replace('source52','source53').replace('SOURCE52','SOURCE53').replace('original_failure','original_terminal')
for a,b in changes:
    assert forward.count(a)==1,(a,forward.count(a))
    forward=forward.replace(a,b)
assert forward==after
inverse=after
for a,b in reversed(changes):
    assert inverse.count(b)==1,(b,inverse.count(b))
    inverse=inverse.replace(b,a)
inverse=inverse.replace('source53','source52').replace('SOURCE53','SOURCE52').replace('original_terminal','original_failure')
assert inverse==before
f0=functions(before.encode());f1=functions(after.encode());assert set(f0)==set(f1) and len(f1)==20
changed=sorted(k for k in f0 if f0[k]!=f1[k]);assert changed==['read_source_control','reader_snapshot']
b=json.loads(source('data-reader-inputs.json'))
assert b['artifact'] is None and b['stderr'] is None and b['original_terminal'] is None and b['original']['conclusion'] is None
assert b['source']=={'head':assign['INPUT']['head'],'tree':assign['INPUT']['tree'],'files':11344,'bytes':722051881}
assert b['protocol']['tests']==53 and b['protocol']['test_seconds']==180 and b['protocol']['cleanup_seconds']==b['protocol']['cleanup_escalation_seconds']==3
assert b['pending']==pending and b['protocol']['selectors']==assign['INPUT']['test_selectors'] and len(b['protocol']['files'])==12
reader_ast=ast.parse(after)
imports=[ast.dump(n,include_attributes=False) for n in reader_ast.body if isinstance(n,(ast.Import,ast.ImportFrom))]
assert imports==[ast.dump(n,include_attributes=False) for n in ast.parse(before).body if isinstance(n,(ast.Import,ast.ImportFrom))]
assert not any(isinstance(n,ast.Import) and any(x.name.startswith(('subprocess','hepta','tools')) for x in n.names) for n in ast.walk(reader_ast))
out={'schema':'hepta.source53-binding-and-data-reader-independent-static-review.v1','status':'SOURCE_REVIEW_GO_UNBOUND_DATA_READER','source_observer':pin(new),'unbound_observer':pin(old),'source_workflow':pin(wf),'functions_byte_identical':9,'owner':pin(owner),'finally_tail':pin(tail),'source_input':assign['INPUT'],'pending_native_inputs':pending,'native_authority_count':1913,'native_input_count':1912,'actual_normal_map_bytes_used':True,'new_full_checkout_physical_observation':False,'data_reader':pin(after.encode()),'baseline_data_reader':pin(before.encode()),'data_reader_complete_forward_and_inverse':True,'data_reader_functions':20,'data_reader_unchanged_functions':sorted(k for k in f0 if f0[k]==f1[k]),'data_reader_changed_functions':changed,'reader_input_unbound':True,'data_reader_executed':False,'product_gate_executed_by_this_review':False,'native_vm_worker_installed_executed':False,'source53_result_claimed':False,'scope':'Six fixed source identity slots and one workflow ref, against actual normal maps; independent full reader delta review only. Actual new source53 artifact and terminal still required before binding or execution of the data reader.'}
(R/'REVIEW.json').write_bytes((json.dumps(out,indent=2,sort_keys=True)+'\n').encode())
print(json.dumps({'status':out['status'],'report':pin((R/'REVIEW.json').read_bytes())},sort_keys=True))
