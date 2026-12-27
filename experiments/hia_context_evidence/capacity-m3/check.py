"""Audit the published summaries without importing host code or loading objects."""
from pathlib import Path
from hashlib import sha256
import json
import sys

ROOT = Path(__file__).resolve().parent
PINS = {
    "hepta":"0ef53ce37e3faf910b85c13d7d74c731cc16f481",
    "hepta_tree":"08ef1fea0410af5918d8a59e13a2706a6dd456aa",
    "runtime":"69204b81f1cbf0a3cb40ec60a556a1cf44401a2c",
    "runtime_tree":"1f5fcd807b2a85e7c03348256882f3960eab6213",
    "worker_sha256":"ec6d90afdb6c34784327a4bc1c09f584ffd86910ed38aeb4a5820600b3f6bd89",
    "catalog_sha256":"e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9",
    "source_pair_record_sha256":"cda6977d182c9b882689069101e07f9be24e47a94aaecaa3b7576dd117d1911c",
}
FILES = {
    "host-a.json":"6d74dc776d18cf46a2d92b60b05bca3d7999484a2a212d660f20220e894eee1a",
    "host-b.json":"69f85fbb1858bb8641b0f9ec730839210f19bafd04e502f294ff3e6a7e7e5769",
    "module-host-a.json":"b0b78bafa3d9ff959573e38e713e6848017abe8521612a62184602b8ab8a08e6",
    "module-host-b.json":"b64b4487ed03a287500d804ca16c001364ba7fb8d5f7740f81f64ee55cf2ebdd",
}
OBJECTS = {
    'word':(7496,'6af2c2c76e9db504a7545068e84e25592cd984ecfae55b0e587cd79c00503b99'),
    'complete':(629272,'45d42b9248c9db6ee7781ad5f71c74535edbc4a726320c41cfade21cd670d6e1')
}
EXPECTED = {
    'M0':{'direct':(15,47,49,106,19,0),'core':(17,49,51,109,23,0)},
    'M3':{'direct':(16,47,49,106,21,9),'core':(18,49,51,109,26,11),
          'json_core':(19,71,73,155,30,13)}
}

def check(x, reason):
    if not x:
        raise ValueError(reason)

def read(name):
    raw=(ROOT/name).read_bytes()
    check(sha256(raw).hexdigest()==FILES[name],name)
    return json.loads(raw)

def audit(sets):
    manifests=set()
    reports=set()
    counts=dict(profiles=0,worker_requests=0,mcp_calls=0,mcp_checks=0,offline_generation_refusals=0)
    for module,gen in sets:
        check(module['runtime_binary_sha256']==gen['runtime_binary_sha256'],'version mismatch')
        check(module['profiles']['direct']['installation']['manifest_sha256']==gen['m0']['manifest_sha256'],'M0 lineage')
        cold=gen['cold']
        check(cold['checks']==11 and cold['status']=='COLD_SELFHOST_REPLAY_PASS' and
              cold['generation_sha256']==['fef3bd6a2f5496375ef0db88975276d9a9b8ac384fe8959d69e6f8576190ee3c']*3,'cold replay')
        p,q,r=cold['modified_generation_sha256']
        check(p!=q==r and q!=cold['generation_sha256'][0],'modified fixed point')
        g=gen['generations']
        check(g['status']=='PASS' and g['completed_native_calls']==175 and g['completed_transitions']==3
              and g['stages']==19 and g['actual_owner_invocations']==30 and g['controlled_interruption_invocations']==1
              and g['all_published_products_reconciled_after_ECHILD'] is True,'chain')
        bridge=module['profiles']['direct']['bridge']
        check(bridge['native_hia_packer_calls']==2 and bridge['native_stub_calls']==5 and
              bridge['repeat_common_fields_equal']==10 and bridge['record_sha256']!=bridge['repeat_sha256']
              and bridge['all_input_refinement_proved'] is False,'bridge')
        for group,record in [('M0',module),('M3',gen)]:
            check(all(record[k]==v for k,v in PINS.items()) and record['installed_service_changed'] is False,'source')
            check(set(record['profiles'])==set(record['transport'])==set(EXPECTED[group]),'inventory')
            for k,expected in EXPECTED[group].items():
                profile=record['profiles'][k]
                install=profile['installation']
                w=profile['local_worker']
                t=record['transport'][k]
                m=install['manifest_sha256']
                check(m==w['manifest_sha256']==t['manifest_sha256'] and m not in manifests,'identity')
                manifests.add(m)
                check(w['status'].endswith('_PASS') and w['execution_refusals']==4 and w['original_replay_equal'] is True,'worker')
                check(w['generated_object_invocations']==t['generated_object_invocations']==0,'execution')
                check(t['status']=='PASS' and t['cleanup_errors']==0 and t['terminal_jobs_confirmed'] is True and
                      t['all_checks_passed'] is True and t['runtime_binary_sha256']==record['runtime_binary_sha256'],'MCP')
                check(t['report_sha256'] not in reports,'reused report')
                reports.add(t['report_sha256'])
                check((w['checks'],w['tool_calls'],w['worker_calls'],t['calls'],t['checks_passed'],
                       t.get('generation_cli_refusals',0))==expected,'call count')
                for name,(size,digest) in OBJECTS.items():
                    o=w['objects'][name]
                    check(o['size']==size and o['sha256']==digest,'object')
                if group=='M3':
                    stop=profile['interruption']
                    check(stop['status']=='HOLD' and not stop['manifest_published'] and
                          stop['original_guarded_storage_reconciled_after_ECHILD'] and install['manifest_published']
                          and not install['worker_complete_compiler_object_executions']
                          and not install['full_cold_qualification_inherited'],'interruption')
                if k!='direct':
                    ctl=profile['controls']
                    check(ctl['package_accept']==2 and ctl['package_reject']==(12 if group=='M3' else 10)
                          and len(ctl['cases'])==(5 if k=='json_core' else 3)
                          and all(x['echild'] and x['status'].endswith('_PASS') for x in ctl['cases'].values()),'controls')
                    if group=='M3':
                        checked=ctl['cases']['complete']['input']
                        check(checked==dict(functions=126,blocks=1520,operations=8057,canonical_core_bytes=1170912,
                              canonical_core_sha256='5c9153719bad39322172d5cf914edbe7a3a016bbbc308c29ab09cac29d636d0c'),'compiler')
                for key,v in zip(counts,(1,w['tool_calls'],t['calls'],t['checks_passed'],expected[-1])):
                    counts[key]+=v
    check(len(manifests)==len(reports)==10,'host coverage')
    return counts

if __name__=='__main__':
    pairs=[(read('module-host-'+h+'.json'),read('host-'+h+'.json')) for h in 'ab']
    print(json.dumps(audit(pairs),sort_keys=True))
