"""Review the six original Core616 workflow artifacts without replaying any proof."""
import hashlib
import json
import zipfile
from pathlib import Path

BASE=Path('/tmp/hia-root-current-blockers-a79e-r33')
SOURCE=Path('/tmp/hia-core616-root-static-source-r33')
HEAD='616daa53ec42f0e155ece0bd0d0af9f102ffdbbc'
TREE='dbfe82ff7ffb87d2704f807741636a75695217ee'
ARTIFACTS=json.loads((BASE/'core616-formal-existing-archive-index.json').read_text())
result=[]
for artifact in ARTIFACTS:
    path=BASE/artifact['filename']
    assert path.stat().st_size==artifact['bytes']
    with path.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==artifact['sha256']
    records=[]; pinned_sources=0; retained=0; positive_processes=[]
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
        for name in archive.namelist():
            if name.endswith('/process.json'):
                proc=json.loads(archive.read(name))
                # Nested observed-heap case folders deliberately contain
                # semantic mutations. Positive top-level cases are exactly
                # profile/case_N/process.json; mutation refusals are separate.
                parts=Path(name).parts
                if len(parts)==3 and parts[1].startswith('case_') and parts[1][5:].isdigit():
                    assert proc['returncode']==0 and proc.get('timed_out') is False,name
                    if 'timeout_seconds' in proc:
                        assert proc['elapsed_seconds']<=proc['timeout_seconds'],name
                    positive_processes.append({'path':name,'elapsed_seconds':proc.get('elapsed_seconds'),
                                               'timeout_seconds':proc.get('timeout_seconds'),
                                               'original_case_seconds':proc.get('original_case_seconds'),
                                               'returncode':0,'timed_out':False})
            if not (name.endswith('/report.json') or name.endswith('/qualification.json')): continue
            raw=archive.read(name); d=json.loads(raw)
            if 'ok' in d: assert d['ok'] is True,name
            if 'expected_head' in d: assert d['expected_head']==HEAD,name
            checkout=d.get('source_checkout')
            if checkout:
                assert checkout['head']==HEAD and checkout['tree']==TREE,name
                assert checkout.get('files',checkout.get('tracked_files'))==7452,name
            identity=d.get('source_identity',{})
            for relative,expected in identity.items():
                assert type(expected) is str and len(expected)==64,(name,relative)
                assert hashlib.sha256((SOURCE/relative).read_bytes()).hexdigest()==expected,(name,relative)
                pinned_sources+=1
            positive=d.get('positive')
            if positive:
                assert positive['returncode']==0,name
            mutations=d.get('negative_mutations',[])
            for mutation in mutations:
                assert mutation['returncode']!=0,(name,mutation.get('name'))
                assert not mutation.get('timed_out',False),(name,mutation.get('name'))
            negatives=d.get('negative_controls',[])
            for control in negatives:
                if 'kernel_rejected_at_changed_boundary' in control:
                    assert control['kernel_rejected_at_changed_boundary'] is True,(name,control.get('label'))
                else:
                    assert control['returncode']!=0 and not control.get('timed_out',False),name
                    assert control['status'] in ('rejected_as_expected','rejected-as-expected'),name
            refusals={k:v for k,v in d.items() if '_rejected_at_' in k}
            assert all(v is True for v in refusals.values()),name
            for relative,expected in d.get('retained_files',{}).items():
                data=archive.read(str(Path(name).parent/relative))
                assert len(data)==expected['bytes'] and hashlib.sha256(data).hexdigest()==expected['sha256'],(name,relative)
                retained+=1
            for case in d.get('cases',[]):
                if isinstance(case,dict) and 'kernel_checked' in case: assert case['kernel_checked'] is True,name
            if name=='hia-selected-heap-models/report.json': assert d['kernel_timeout_seconds']==60
            records.append({'path':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
                'schema':d.get('schema'),'status':d.get('status'),'ok':d.get('ok'),
                'source_identity_files':len(identity),'source_checkout':checkout,
                'positive_kernel_returncode':positive.get('returncode') if positive else None,
                'negative_mutations_rejected':len(mutations),'negative_controls_rejected':len(negatives),
                'explicit_counted_refusals':refusals,'retained_files_rechecked':len(d.get('retained_files',{})),
                'elapsed_seconds':d.get('elapsed_seconds'),'whole_gate_seconds':d.get('whole_gate_seconds'),
                'kernel_timeout_seconds':d.get('kernel_timeout_seconds'),'per_complete_case_seconds':d.get('per_complete_case_seconds'),
                'claims':d.get('claims')})
    result.append({'artifact':{k:v for k,v in artifact.items() if k!='first_members'},'report_count':len(records),
                   'source_identity_bindings_rechecked':pinned_sources,'retained_file_bindings_rechecked':retained,
                   'positive_case_processes':positive_processes,'reports':records})
out={'schema':'hepta.audit.root-core616-formal-artifact-review.v1','run_id':53170399452,'head':HEAD,'tree':TREE,
     'artifacts':result,'all_six_artifact_digests_and_crc_valid':True,
     'proofs_reexecuted_in_this_review':False,'whole_language_soundness_proved':False,
     'python_checker_general_soundness_proved':False,'machine_or_hardware_refinement_proved':False,
     'combined_new_runtime_release_qualified':False}
dest=BASE/'core616-formal-root-review.json';dest.write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'report_bytes':dest.stat().st_size,'report_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),
                  'artifacts':len(result),'reports':sum(x['report_count'] for x in result),
                  'source_bindings':sum(x['source_identity_bindings_rechecked'] for x in result),
                  'retained_file_bindings':sum(x['retained_file_bindings_rechecked'] for x in result),
                  'positive_case_processes':sum(len(x['positive_case_processes']) for x in result),
                  'whole_language_soundness_proved':False}))
