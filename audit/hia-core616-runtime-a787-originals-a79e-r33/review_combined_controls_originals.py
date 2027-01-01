"""Check every retained small original and the two actual natural test sequences."""
import hashlib,json,re
from pathlib import Path
base=Path(__file__).resolve().parent
raw=(base/'combined-core-complete-controls-originals.json').read_bytes()
packet=json.loads(raw);originals=packet['complete_text_originals']
assert len(raw)==224414 and hashlib.sha256(raw).hexdigest()=='0c075accc48d71e53c61102de8befc9baffd0f1e5c7aae7f4bfb2e767097f2c4'
assert len(originals)==39
for name,item in originals.items():
    data=item['utf8'].encode()
    assert len(data)==item['bytes'] and hashlib.sha256(data).hexdigest()==item['sha256'],name
assert originals['REPORT.json']['utf8'].encode()==(base/'combined-core-REPORT.original.json').read_bytes()
groups=[]
for group in packet['control_groups']:
    label=group['label'];expected=group['expected_ids']
    gate=json.loads(originals[label.upper()+'_CONTROLS.json']['utf8'])
    assert gate['discovered']==gate['started']==gate['completed']==expected
    assert gate['testsRun']==len(expected) and len(set(expected))==len(expected)
    assert gate['successful'] and gate['original_gate_passed']
    assert gate['original_gate']=='tools/run_hia_unittest_gate.py:run_suite'
    for field in ('errors','failures','skipped','expectedFailures','unexpectedSuccesses'):assert gate[field]==[],(label,field)
    assert gate['mapped_before']==gate['mapped_after']
    lines=re.findall(r'^test\w+ \(([^)]+)\) \.\.\.([^\n]*)$',originals[label+'.stderr']['utf8'],re.M)
    assert [name for name,result in lines]==expected
    assert all(result.strip()=='ok' for name,result in lines)
    groups.append(dict(label=label,tests=len(expected),all_three_natural_sequences_equal=True,all_original_outcomes_ok=True,
                       mapped_files_before_after_equal=len(gate['mapped_before']),elapsed_seconds=gate['elapsed_seconds'],python=gate['python']))
assert [g['tests'] for g in groups]==[34,87]
generation=json.loads(originals['GENERATION_REPORT.json']['utf8'])
assert generation['status']=='PASS' and len(generation['changed_source_identity_paths'])==7 and len(generation['commands'])==5
terminal=packet['terminal_original_mcp'];assert terminal['status']=='fulfilled'
value=terminal['value'];assert not value['isError']
terminal=json.loads(next(x['text'] for x in value['content'] if x['type']=='text'))
assert terminal['job_id']==packet['job']=='1a2d22dfecb-5600-152f'
assert terminal['state']=='succeeded' and terminal['exit_code']==0 and not terminal['timed_out']
assert terminal['output_complete'] and terminal['output_durable'] and not terminal['automatic_retry']
assert not any(terminal['log_truncated'].values()) and not any(terminal['log_errors'].values())
out=dict(schema='hepta.audit.root-combined-control-originals-review.v1',job=packet['job'],packet=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()),
         retained_originals=39,retained_original_bytes=sum(x['bytes'] for x in originals.values()),control_groups=groups,
         original_support_writer_and_four_checks_passed=True,terminal_complete_durable=True,
         new_performance_experiments=0,whole_product_qualified=False)
dest=base/'combined-core-controls-root-review.json';dest.write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out))
