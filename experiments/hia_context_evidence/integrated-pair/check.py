"""Audit the published summaries without importing host code or loading objects."""
from pathlib import Path
from hashlib import sha256
import json
import sys

ROOT = Path(__file__).resolve().parent
PINS = {
    "hepta":"7e09c66e6487a3f5052c2eaf01d6f25d282584a2",
    "hepta_tree":"4bb81f3cdc5ae091d252b0a2580563d8d80c8a2e",
    "runtime":"04aae3c3c79bcf401ad5a22300fe865955fb88a7",
    "runtime_tree":"6112f1165ce9d6ea32dc1bde2bfa3baadf1b5117",
    "worker_sha256":"88c7b438431f6f777750d519dd4d627049b1ec6cbb99c036e513cbf3883a7716",
    "catalog_sha256":"e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9",
    "source_pair_record_sha256":"2ce9068377924894fbf43c266c66d8b54c400e8f4db6c10ff40d6f282f35be06",
}
FILES = {
    "host-a.json": "6a32ea8f79d70aa47ff21beb3f87ee9d6f39188dc1a53e9fbf7224e117c21de8",
    "host-b.json": "b793ad38496353cf0a074607bf0ac580b2c6c6f0199ea91647624fe3394dd591",
    "module-host-a.json": "124177d8f0cfdae6bd717ec7c100d3e6af27715b8a8e6ab08d705a1db1112f0c",
    "module-host-b.json": "c6f02564be251e0a74c12bb58d644b1b5402bbae8fac4f57bf3931e59f915f33",
    "overlap-a.json": "990fb4202a4e160811530ed9dcbc1e627efea731512529aa194e1e866b15a756",
    "overlap-b.json": "5fc4c51453f83c8d93cd07997c5e3cf9496a0ca91d59485a55b25c88d7df1a1e"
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
