"""Bind the prepared immutable inputs and normal observation code as data."""
from pathlib import Path
import ast,hashlib,json,os
HERE=Path(__file__).resolve().parent

def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

def main():
    prepared_raw=(HERE/'PREPARED_INPUTS.json').read_bytes()
    assert pin(prepared_raw)['git_blob']=='5b91bf9cf90ded987f875a35de8732f77440e658'
    prep=json.loads(prepared_raw);assert prep['passed'] and prep['native_calls']==0
    sources={}
    names=['phase.py','phase_entry.py','finite_journal_data.py','normal_plan.py','retained_decoder_reader.py','common.py','observation_io.py','process_owner.py']
    for n in names:
        raw=(HERE/n).read_bytes();ast.parse(raw);sources[n]=pin(raw)
    assert sources['process_owner.py']['git_blob']=='6f600ab75894859b9840c0311cc8891a67b6c53a'
    assert sources['observation_io.py']['git_blob']=='e05f32426fd720e2141bb1f918d1bfe2aa29ed3e'
    assert sources['retained_decoder_reader.py']['git_blob']=='cabc5dcbc1cb7e9837d2700b7c8904bdb17f1164'
    assert sources['common.py']['git_blob']=='a5ebb4e05b9f32cbfc50b879a3bfb2afa37f25a2'
    # Verify the retained Plan class in full, including methods not used here.
    source=(HERE.parent/'reference/tools/generate_hia_cold_qualification_plan.py').read_text()
    retained=ast.get_source_segment(source,next(n for n in ast.parse(source).body if isinstance(n,ast.ClassDef) and n.name=='Plan'))
    normal=(HERE/'normal_plan.py').read_text()
    actual=ast.get_source_segment(normal,next(n for n in ast.parse(normal).body if isinstance(n,ast.ClassDef) and n.name=='Plan'))
    assert actual==retained
    mapping={'prepared':'PREPARED_INPUTS.json','build_phase':'inputs/BUILD_PHASE.json','build_outer':'inputs/BUILD_OUTER.json','build_readback':'inputs/BUILD_READBACK.json',
        'original_driver':'inputs/original-driver.elf','candidate_driver':'inputs/candidate-driver.elf','fast':'inputs/fast.elf','cold':'inputs/cold.elf',
        'sample_policy':'inputs/sample-policy.bin','sample_hia':'inputs/sample-hia.bin','sample_result':'inputs/sample-result.bin','plan':'inputs/finite.hiacases',
        'plan_description':'inputs/finite-plan.json','original_signed_plan':'inputs/original-signed.hiacases'}
    inputs={k:dict(path=str(HERE/p),**pin((HERE/p).read_bytes())) for k,p in mapping.items()}
    for path,row in prep['outputs'].items():
        now=pin((HERE/path).read_bytes());assert all(now[k]==row[k] for k in now)
    config=dict(schema='hepta.private-wide-chunks.positive-journal-inputs.v1',source_head='1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0',source_tree='d505ded60ec6f80c10c2bd14a02e9a897db3c640',
        native_calls=6,qualification_seconds=180,cleanup_seconds=3,nodes=258,repetitions=128,sources=sources,inputs=inputs,
        complete_immutable_samples=True,normal_target_execution_operations=0,installed_entry_execution=False,whole_cold_qualification=False,
        scope='Use the original actual owner request deadline for all six ordinary finite driver calls; compare every expanded logical byte to an independent finite-plan oracle.')
    raw=(json.dumps(config,indent=2,sort_keys=True)+'\n').encode()
    with (HERE/'INPUTS.json').open('xb') as f:f.write(raw)
    original=(HERE/'observe_unbound.py').read_bytes();assert original.count(b'INPUT_PIN=None')==1
    bound=original.replace(b'INPUT_PIN=None',('INPUT_PIN='+repr(pin(raw))).encode());ast.parse(bound)
    with (HERE/'observe.py').open('xb') as f:f.write(bound)
    result=dict(passed=True,pure_data=True,native_calls=0,input=pin(raw),observer=pin(bound),sources=sources,
        complete_retained_plan_class_bytes_equal=True,owner_complete_bytes_equal=True,io_complete_bytes_equal=True,decoder_complete_bytes_equal=True,
        prepared=pin(prepared_raw),input_files=len(inputs),input_bytes=sum(x['bytes'] for x in inputs.values()),attempt_already_exists=(HERE/'attempt001').exists())
    assert not result['attempt_already_exists']
    report=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
    with (HERE/'STATIC_BINDING.json').open('xb') as f:f.write(report)
    print(json.dumps(dict(input=pin(raw),observer=pin(bound),static=pin(report),input_files=len(inputs),input_bytes=result['input_bytes'])))

if __name__=='__main__':main()
