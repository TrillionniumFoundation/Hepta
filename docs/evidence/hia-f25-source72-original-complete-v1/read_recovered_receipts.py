"""Cross-check complete raw identities against the original suite and six process seals."""
from pathlib import Path
import hashlib, json, time

ROOT=Path(__file__).absolute().parent

def main():
    begun=time.monotonic_ns()
    inventory=json.loads((ROOT/'complete-raw-readback.json').read_bytes())
    rows={x['path']:x for x in inventory['members']}
    assert len(rows)==153 and sum(x['bytes'] for x in rows.values())==3253557844
    prefix='component/source-9481-1796389951462772070/'
    def data(path):
        row=rows[path]; b=(ROOT/row['selected_file']).read_bytes()
        assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
        return b
    def obj(path): return json.loads(data(path))
    def pin(path,expected):
        row=rows[path]
        assert row['bytes']==expected['bytes'] and row['sha256']==expected['sha256'], path
    report=obj('report.json'); suite=obj('suite/report.json'); result=obj('suite.result.json')
    start=obj('suite.start.json'); terminal=obj('suite.tree-terminal.json')
    original_read=obj('independent-readback.json')
    assert report['status']==suite['status']=='PASS_COMPLETE_SUITE'
    assert suite['run']==8 and suite['new_outer_budget_seconds']==1800
    assert all(suite[k]==0 for k in ['errors','failures','skips','expected_failures','unexpected_successes'])
    assert suite['planned']==suite['starts']==suite['stops'] and len(suite['planned'])==8
    assert suite['method_statuses']==dict.fromkeys(suite['planned'],'success')
    assert data('suite.stderr.log').endswith(b'Ran 8 tests in 1663.335s\n\nOK\n')
    assert result['returncode']==0 and result['reaped'] and not result['timeout']
    assert result['supervisor_error'] is None and result['cleanup_error'] is None
    assert result['timeout_seconds']==start['timeout_seconds']==1800
    assert result['cleanup_seconds']==start['cleanup_seconds']==3
    assert result['command']==start['command']==report['command']
    assert result['pid']==start['pid']==suite['pid']==9481
    assert result['pgid']==start['pgid']==suite['pgid']==9481
    assert 1663<result['elapsed_seconds']<1664 and not result['cleanup']['after']
    assert terminal['all_captured_reaped'] and not terminal['unattributed_children']
    pin('suite/report.json',result['report']);pin('suite.stderr.log',result['stderr']);pin('suite.stdout.log',result['stdout'])
    pin('suite/events.jsonl',suite['events']);pin('suite.result.json',report['outer_result']);pin('suite.start.json',report['outer_start'])
    assert original_read['status']=='PASS_READBACK_ONLY' and original_read['construction_scope']=='SOURCE_AND_VM_ONLY'
    assert original_read['ordered_ids']==suite['planned'] and original_read['method_count']==8
    assert not original_read['whole_native_stack_qualified']
    pin('report.json',original_read['producer_report'])
    sources=suite['source_before']
    assert len(sources)==586 and suite['source_after']==sources
    assert report['source_before']==report['source_after']==sources
    custody=obj(prefix+'source-custody.json')
    assert custody['before']==custody['after']==sources
    assert sources['tools/hia_selfhost_contract.py']=={'bytes':352151,'sha256':'8c67889f6035449c2ece34a4b1e95ebf178629a4b692fdf0ed64177bfef8e871'}
    lanes=['originals/basis-first','originals/basis-second','originals/complete-first','originals/complete-second',
           'complete-vm/candidate','complete-unselected/candidate']
    receipts=[]; file_links=0
    for lane in lanes:
        base=prefix+lane
        seal=obj(base+'/process-terminal.json'); child=obj(base+'.result.json'); begin=obj(base+'.start.json')
        assert seal['status']=='TERMINAL_COMPLETE' and seal['natural_exit'] and seal['owned_group_gone']
        assert not seal['whole_native_stack_qualified']
        assert child['returncode']==0 and child['reaped'] and not child['timeout']
        assert child['cleanup_error'] is None and child['supervisor_error'] is None
        assert not child['cleanup']['after']
        assert child['pid']==begin['pid']==seal['pid'] and child['pgid']==begin['pgid']==seal['pgid']
        assert child['command']==begin['command'] and child['timeout_seconds']==begin['timeout_seconds']
        assert child['elapsed_seconds']<child['timeout_seconds']
        pin(base+'.result.json',seal['result']);pin(base+'.start.json',seal['start'])
        pin(base+'.stderr.log',child['stderr']);pin(base+'.stdout.log',child['stdout'])
        for name,value in seal['files'].items():
            pin(base+'/'+name,value); file_links+=1
        body=obj(base+'/report.json')
        assert body['source_before']==body['source_after']==sources
        assert not body['whole_native_stack_qualified']
        assert body['differences']==0
        receipts.append({'lane':lane,'pid':child['pid'],'seconds':child['elapsed_seconds'],
                         'timeout_seconds':child['timeout_seconds'],'natural_exit':True,
                         'owned_group_gone':True,'count':body['count'],
                         'entries':body['native_or_VM_entries']})
    complete=lanes[2:]
    equal_streams={}
    for name in ['observations.jsonl','case-terminals.jsonl','late-events.jsonl']:
        values=[{k:rows[prefix+lane+'/'+name][k] for k in ['bytes','sha256','git_blob']} for lane in complete]
        assert all(v==values[0] for v in values)
        equal_streams[name]=values[0]
    assert equal_streams['observations.jsonl']['bytes']==760288413
    assert equal_streams['case-terminals.jsonl']['bytes']==6243557
    authority=obj(prefix+'originals/authority.json')
    assert authority['count']==15830 and authority['originals_equal'] and authority['process_terminal_complete']
    assert authority['source_before']==authority['source_after']==sources
    for lane in ['complete-vm','complete-unselected']:
        compared=obj(prefix+lane+'/report.json'); candidate=obj(prefix+lane+'/candidate/report.json')
        assert compared['status']=='PASS_FINITE_ONLY' and compared['count']==candidate['count']==15830
        assert compared['ordered_ids']==candidate['ordered_ids']==authority['ordered_ids']
        assert len(set(compared['ordered_ids']))==15830
        assert compared['full_raw_byte_equality'] and compared['complete_case_terminals_equal'] and compared['complete_late_byte_equality']
        assert compared['terminal_late_difference_count']==0
        assert compared['source_before']==compared['source_after']==sources
        assert not compared['whole_native_stack_qualified']
    assert obj(prefix+'complete-vm/candidate/report.json')['native_or_VM_entries']==1358722
    assert obj(prefix+'complete-unselected/candidate/report.json')['native_or_VM_entries']==0
    api=json.loads((ROOT/'original-api-identity.json').read_bytes())
    job=api['source_job'][0]; artifact=api['artifact'][0]
    assert job['id']==145020535745 and job['conclusion']=='success'
    assert {x['number']:x['conclusion'] for x in job['steps'] if x['number'] in [72,73]}=={72:'success',73:'success'}
    assert artifact['id']==15847317694 and artifact['size_in_bytes']==193340491
    assert artifact['digest']=='sha256:'+inventory['original_zip_sha256']
    output={'schema':'hepta.f25.source72-recovered-original-receipts.v1',
      'status':'ORIGINAL_SOURCE72_AND73_RECEIPTS_CROSSCHECK_PASS','scope':'SOURCE_AND_VM_ONLY',
      'original_run':47326978365,'original_attempt':1,'original_job':145020535745,
      'original_artifact':15847317694,'frozen_source':'524da27dc40a5f88911699710be27be7696259ab',
      'suite_tests':8,'suite_seconds':result['elapsed_seconds'],'suite_budget_seconds':1800,
      'suite_cleanup_seconds':3,'source_pins_consistent':586,'owned_processes':receipts,
      'terminal_file_references_bound_to_complete_raw':file_links,'complete_equal_streams':equal_streams,
      'raw_members':153,'raw_bytes':3253557844,'whole_native_stack_qualified':False,
      'source_pin_mapping_to_git_checked_again_in_this_reader':False,
      'prior_complete_source_mapping_readback':'Completed before workspace loss; not substituted for this reader.',
      'archive_programs_executed':False,'original_gate_reexecuted':False,
      'elapsed_ns':time.monotonic_ns()-begun}
    (ROOT/'receipt-readback.json').write_text(json.dumps(output,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'status':output['status'],'terminal_files':file_links,'elapsed_ns':output['elapsed_ns']}))

if __name__=='__main__':main()
