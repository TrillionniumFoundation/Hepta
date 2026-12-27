"""Audit the published summaries without importing host code or loading objects."""
from pathlib import Path
from hashlib import sha256
import json
import sys

ROOT = Path(__file__).resolve().parent
PINS = {
    "hepta":"9628db1b819d5b7c1d2ea5fdb2836c347795802a",
    "hepta_tree":"3ebe6be0cb2ca01acc51ec17948ee789435dc85d",
    "runtime":"dab7c2f4d615133fbb17995a52e2c8f86f85060f",
    "runtime_tree":"34a01985eee4626bd05cdb2f7a48c0610a4d0323",
    "worker_sha256":"a1c76b44b569dc0fdc5ee9ca2049e6f9bcb931e076c38f2788e9d4e1cad5b423",
    "catalog_sha256":"e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9",
    "source_pair_record_sha256":"2ebb2f21108e5193e46c8246a2ecac46cd72b42f460660ef02ee4ce760a54eb3",
}
FILES = {
    "host-a.json": "7030a7e83a908001e1e71194f21affdaf010f35af7068e76f7dceca7a16d023f",
    "host-b.json": "3dd8ec392dd7104bc9ef9fe5ae66d22b88d3f0e34c8072e6909bf2bba3d9d728",
    "module-host-a.json": "f387a49076947218a3b096eea01b5d4780253c0cddc1b140d86a1f4a10f54d92",
    "module-host-b.json": "cba9060f5d6dd957533bd226d4d32bc31114f48d9d56d2e5bde015f12cf3a139",
    "overlap-a.json": "598857b5b49c96c5b0abe20ba055279ceabe1cea96d43a244a1ef57434730552",
    "overlap-b.json": "fdc97c913f3d4caa559c4bbcc6903b2328b6a9bc360ae436f91d0d5613802ed6"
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
