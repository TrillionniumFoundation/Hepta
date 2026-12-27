"""Audit the published summaries without importing host code or loading objects."""
from pathlib import Path
from hashlib import sha256
import json
import sys

ROOT = Path(__file__).resolve().parent
PINS = {
    "hepta":"0785eef9cebb818efdf88cfb31617acaeb839466",
    "hepta_tree":"cf26f75b1d3b3946e9583a62af6a685a739868b2",
    "runtime":"4e06bbf87b0c0e60774dc7000ac718d7de921458",
    "runtime_tree":"6d0fdea88033f3a8abf9a4fc5d15d96ee19179ee",
    "worker_sha256":"03a0eb37e9ad1ee5550f1a3ade64bc1fc4dd1d7dc6479420114d322750c770fa",
    "catalog_sha256":"e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9",
    "source_pair_record_sha256":"d6d7b1a1892f8bc68362ff2d794eb70c7a8d385c0f127119c68a027ae6ed5c8f",
}
FILES = {
    "host-a.json": "ee6dbc584a098cd4769dcd6d8034a8064210f199e5b905e9b795c1d58aca6bf3",
    "host-b.json": "5c943f8798ba2ba5545f859e1f0bcaa1544310e81ac286016db590342ad4eefe",
    "module-host-a.json": "0f09962478822dc5b6f5f60f448d87abfbb51cc7642dc2e094e2aacff84020cf",
    "module-host-b.json": "6a3b5c788330eab505924b872b1d1ca248c82d84f5aad2c54b2ffbf21e6d357f",
    "overlap-a.json": "2bdaf3de34e2180f06c0423af24ca6150493ba0918ecd5f937cba207159c8b26",
    "overlap-b.json": "b62948f280d87d8fca6cee1df12d70f7ac4194f8a9403cade7541eef4ffd6ac2"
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
    totals=audit(pairs)
    intervals={}
    for host,(mod,gen) in zip("ab",pairs,strict=True):
        rows=read("overlap-"+host+".json")
        by_name={f"{family}-{i}":report["transport"][label] for family,report in [("m0",mod),("m3",gen)]
                 for i,label in enumerate(("direct","core","json_core")) if label in report["transport"]}
        check(len(rows)==len(by_name)==5 and {x["profile"] for x in rows}==set(by_name),"profile grouping")
        for row in rows:
            t=by_name[row["profile"]]
            check(row["report_sha256"]==t["report_sha256"] and
                  0<int(t["elapsed_ns"])<=int(row["end_ns"])-int(row["start_ns"]),"observation interval")
        shared=min(int(v["end_ns"]) for v in rows)-max(int(v["start_ns"]) for v in rows)
        check(shared>0,"no common time")
        intervals[host]=shared
    check(pairs[0][0]["runtime_binary_sha256"]!=pairs[1][0]["runtime_binary_sha256"],"build separation")
    print(json.dumps(dict(totals,driver_overlap_ns=intervals),sort_keys=True))
