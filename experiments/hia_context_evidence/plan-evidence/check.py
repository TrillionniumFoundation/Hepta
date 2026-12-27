"""Validate the published result bindings. The two complete Worker traces have a separate replay."""
from pathlib import Path
from hashlib import sha256
import json, gzip

root=Path(__file__).resolve().parent

def read(name):
    return json.loads((root/name).read_bytes())

def digest(path):
    return sha256((root/path).read_bytes()).hexdigest()

def verify(p,q,j,r):
    host=read('../capacity-m3/host-a.json')
    assert digest('json-summary.json')=='3fae5f5c242d0bc288b47fae39d3a4bc7650c1e840f8264c07a597f7f5a3f099'
    assert digest('mcp-summary.json')=='709f862bcf99811ef841824beb2f01a5b005f32ec7cbaf125cdc4cf4b3af7cbe'
    assert digest('m3/summary.json')==r['direct_summary_sha256']=='839d068fac0ffe90e1352237bb600bdda321fd09cc2ea2df1bb501bcfea71bbe'
    assert digest('m3-core/summary.json')=='089a4ff5f4c0640ca29e6fd6bb39374f4edb19582ba51e46f1eeac6c7c4af81c'
    assert digest('../plan-admission/m3.py')==r['policy_sha256']==j['policy_sha256']
    assert r['client_sha256']==digest('../plan-mcp/m3_mcp.py')
    assert j['client_sha256']==digest('../plan-json/m3_json.py')
    for rec,name,key in [(p,'m3','direct'),(q,'m3-core','core')]:
        with gzip.open(root/name/'transcript.json.gz') as stream:
            raw=stream.read(8388609)
        assert len(raw)<=8388608 and sha256(raw).hexdigest()==rec['transcript_sha256']
        assert len(json.loads(raw))==rec['calls']==44 and rec['mcp'] is False
        assert rec['admin']['manifest_sha256']==host['transport'][key]['manifest_sha256']
        assert rec['generated_object_invocations']==0 and rec['adopted'] is False
        assert rec['controls']['public_selector']=='E_HIA_SCHEMA'
    assert host['hepta']==r['hepta']==j['source']['head']==q['admin']['source']['head']==p['admin']['source']['head']
    assert j['manifest_sha256']==host['transport']['json_core']['manifest_sha256']
    assert j['private_replay_matched'] and j['v1_raw_archive_would_be_blocked'] and not j['full_transcript_exported']
    assert j['status']=='VERIFIED_ON_ORIGINAL_HOST' and j['diagnostic']['unexpected_private_fields']==0
    assert j['calls']==50 and j['task_calls']==44 and j['observations']==dict(native_core_observations_checked=7,raw_intakes_checked=6)
    assert not j['adopted'] and not j['generated_object_invocations'] and j['machine_plan_emit_refused'] and j['machine_plan_verify_refused']
    for k in ['behavior','builds','programs','metric','stale_patch','refused_by_client']:
        assert r['task'][k]==p[k]==q[k]
    for k in ('original','revised'):
        assert all(p['builds'][k][key]==value for key,value in j['builds'][k].items())
    assert p['behavior']['checked']==j['all_u8_inputs_checked']==256
    assert p['refused_by_client']['witness']['arguments']==[j['behavior_refuted_at_input']]==[0]
    assert len({x['frozen_context']['id'] for x in (p,q,r['task'])})==3
    assert r['manifest_sha256']==p['admin']['manifest_sha256'] and r['runtime']==host['runtime']
    assert r['runtime_binary_sha256']==host['runtime_binary_sha256'] and r['status']=='PASS'
    assert r['owned_jobs']==r['typed_calls']==r['confirmed_terminal_jobs']==len(r['bindings'])==43
    assert len({x['request_sha256'] for x in r['bindings']})==43
    assert [x['sequence'] for x in r['bindings']]==list(range(1,44))
    assert r['admin_field']==dict(explicit_error='jsonrpc_error',worker_jobs_created=0)
    assert not r['failures'] and r['private_credentials_disposed'] and not r['controller_exit_code']
    assert all(not r['scope'][k] for k in ('generated_object_invocations','adopted','production_activated','target_execution_enabled'))
    print('Matched 2 Worker archives, 1 private JSON replay summary, 43 MCP bindings and 2 object identities.')

if __name__=='__main__':
    if not __debug__:
        raise SystemExit('do not disable assertions')
    verify(read('m3/summary.json'),read('m3-core/summary.json'),read('json-summary.json'),read('mcp-summary.json'))
