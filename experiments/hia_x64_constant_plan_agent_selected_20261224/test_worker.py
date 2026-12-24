#!/usr/bin/env python3
# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Actual independent local source-only Worker subprocess and JSON relay tests."""
import argparse,base64,copy,concurrent.futures,hashlib,json,os,subprocess,sys
from pathlib import Path
import jsonschema
D=Path(__file__).resolve().parent
SHA=lambda x:hashlib.sha256(x).hexdigest()
PROFILE='hepta.hia.experimental.agent.x86_64-constant-divide-object.v1'
REQ='hepta.hia.experimental.agent.constant-divide-tool-request.v1'
X1='hepta.hia.agent.x86_64-constant-divide-leaf-plan.v1';X2='hepta.hia.agent.x86_64-constant-divide-leaf-plan.v2'
TARGET='x86_64-linux-gnu'
NODE='let s="";process.stdin.on("data",d=>s+=d);process.stdin.on("end",()=>process.stdout.write(JSON.stringify(JSON.parse(s))))'
def canonical(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode('ascii')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('source-root','solver-root','scratch-root','wrong-source-root','output'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();assert sys.flags.isolated and sys.dont_write_bytecode and __debug__
    root=a.source_root.resolve(strict=True);solver=a.solver_root.resolve(strict=True);scratch=a.scratch_root.resolve(strict=True)
    assert sorted(scratch.iterdir())==[]
    worker=D/'worker.py'
    base=[sys.executable,'-I','-B',str(worker),'--profile',PROFILE,'--source-root',str(root),'--solver-root',str(solver),'--scratch-root',str(scratch)]
    def run(cmd,raw=b'',env=None):return subprocess.run(cmd,input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=40,env=env)
    start=run(base+['--installation-manifest']);assert start.returncode==0 and not start.stderr
    manifest=json.loads(start.stdout);catalog=manifest['catalog'];pins=[manifest['worker_sha256'],manifest['catalog_sha256'],manifest['backend_sha256']]
    assert pins[0]==SHA(worker.read_bytes()) and pins[1]==SHA(canonical(catalog))
    assert (D/'catalog.json').read_bytes()==canonical(catalog)
    assert manifest['backend']['source_commit']=='bd90516e488799e376243f6eb6dbe71e68438f67'
    tools={v['name']:v for v in catalog['tools']};assert set(tools)=={'hia_constant_plan_describe','hia_constant_plan_emit','hia_constant_plan_verify'}
    for t in tools.values():
        for key in ('inputSchema','outputSchema'):jsonschema.Draft202012Validator.check_schema(t[key])
    cmd=base+['--request-json-stdin','--expected-worker-sha256',pins[0],'--expected-catalog-sha256',pins[1],'--expected-backend-sha256',pins[2]]
    def req(tool,args):return {'schema':REQ,'tool':tool,'arguments':args}
    def invoke(value,*,relay=False,known=None):
        raw=value if type(value)is bytes else canonical(value)
        if relay:raw=subprocess.check_output(['node','-e',NODE],input=raw,timeout=10)
        r=run(cmd,raw);assert r.returncode==0 and not r.stderr,(r.returncode,r.stderr,r.stdout[:100])
        result=json.loads(r.stdout)
        assert [result[k] for k in ('worker_sha256','catalog_sha256','backend_sha256')]==pins and result['authority']==manifest['authority']
        if known is not None:assert result['tool']==known,(known,result['tool'],result['error'],raw[:180])
        if result['tool'] in tools:jsonschema.Draft202012Validator(tools[result['tool']]['outputSchema']).validate(result)
        return result,SHA(raw),SHA(r.stdout)
    def args(row):return {'catalog_sha256':pins[1],'target':TARGET,'core_asm':row['core_asm'],'machine_plan':row['wire']}
    discover,di,do=invoke(req('hia_constant_plan_describe',{}),known='hia_constant_plan_describe');assert discover['status']=='completed' and discover['result']==manifest
    fixtures=json.loads((D/'fixtures.json').read_bytes())['rows'];assert len(fixtures)==15
    def positive(row):
        p,inp,out=invoke(req('hia_constant_plan_emit',args(row)),relay=True,known='hia_constant_plan_emit');assert p['status']=='completed',p['error']
        r=p['result'];obj=base64.b64decode(r['object_base64'],validate=True);pr=base64.b64decode(r['proof_json_base64'],validate=True);plan=base64.b64decode(r['exact_machine_plan_json_base64'],validate=True)
        assert r['artifact_sha256']==row['artifact_sha256']==SHA(obj) and r['machine_plan_sha256']==row['exact_plan_sha256']==SHA(plan)
        assert r['proof_sha256']==SHA(pr) and json.loads(pr)['artifact_sha256']==SHA(obj)
        assert r['core_sha256']==row['core_sha256'] and r['divisor_decimal']==row['wire']['divisor'] and r['decoded_magic_decimal']==row['wire'].get('magic')
        recovered=json.loads(plan);assert recovered['divisor']==int(row['wire']['divisor']) and recovered.get('magic')==(None if 'magic' not in row['wire'] else int(row['wire']['magic']))
        assert [x['result'] for x in r['obligations']]==['sat','unsat','unsat']
        va={'catalog_sha256':pins[1],'target':TARGET,'core_asm':row['core_asm'],'plan_schema':row['wire']['schema'],'object_base64':r['object_base64']}
        v,vi,vo=invoke(req('hia_constant_plan_verify',va),relay=True,known='hia_constant_plan_verify');assert v['status']=='completed',v['error']
        vr=v['result'];assert vr['artifact_sha256']==SHA(obj) and vr['proof_sha256']==r['proof_sha256'] and vr['obligations']==r['obligations'] and not vr['publication_performed'] and vr['object_base64'] is None
        return {'wire':row['wire'],'artifact_sha256':SHA(obj),'object_base64':r['object_base64'],'artifact_bytes':len(obj),'exact_plan_sha256':SHA(plan),'proof_sha256':SHA(pr),'emit_input_sha256':inp,'emit_output_sha256':out,'verify_input_sha256':vi,'verify_output_sha256':vo,'obligation_hashes':[x['smt2_sha256'] for x in r['obligations']]}
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:positive_results=list(pool.map(positive,fixtures))
    assert len(positive_results)==15
    (D/'positive_stage.json').write_text(json.dumps([{k:v for k,v in x.items() if k!='object_base64'} for x in positive_results],sort_keys=True,indent=2)+'\n')
    print('actual emit/verify 15 each PASS',flush=True)
    # Semantic proof refusals are distinct from malformed transport. A valid
    # source-bound shape with wrong magic/shift is actually refused by the
    # original create-only supplied-byte proof gate.
    sample=fixtures[0];a0=args(sample);p0=sample['wire'];bad=[]
    def bad_emit(code,plan):bad.append((code,req('hia_constant_plan_emit',{**a0,'machine_plan':plan}),'unknown' if type(plan.get('shift')) is float else 'hia_constant_plan_emit'))
    for field,replacement in [('divisor',2),('divisor','02'),('divisor','２'),('divisor','18446744073709551616'),('divisor','1'),('divisor','0'),
        ('magic',9223372036854775808),('magic','0'),('magic','18446744073709551616'),('magic','01'),('magic',' 1'),('magic','+1'),('magic','1e2'),('magic','١'),
        ('shift',True),('shift',64),('shift',-1),('shift',1.5),('transport',''),('schema','hepta.hia.agent.arm64-constant-divide-leaf-plan.v1'),('function','bad/name'),('core_sha256','0'*63)]:
        bad_emit('malformed_plan',{**p0,field:replacement})
    for field in p0:bad_emit('missing_plan_field',{k:v for k,v in p0.items() if k!=field})
    for plan in ({**p0,'execution_authorized':True},{**p0,'variant':'power_shift'},{**p0,'target':'arm64-apple-macos13'},{**p0,'other':1}):bad_emit('extra_plan_field',plan)
    for field,replacement in [('core_sha256','f'*64),('function','other'),('divisor','3'),('magic','9223372036854775809'),('shift',1)]:bad_emit('source_or_proof_refusal',{**p0,field:replacement})
    # Exact v2 declared shapes and independent plan separation.
    power=next(x for x in fixtures if x['wire'].get('variant')=='power_shift');mulhi=next(x for x in fixtures if x['wire'].get('variant')=='mulhi_add_shift')
    for row,plan in ((power,{**power['wire'],'magic':'1'}),(mulhi,{k:v for k,v in mulhi['wire'].items() if k!='magic'}),
                      (power,{**power['wire'],'variant':'unknown'}),(power,{**power['wire'],'shift':0}),
                      (mulhi,{**mulhi['wire'],'magic':'1'})):
        bad.append(('v2_refusal',req('hia_constant_plan_emit',{**args(row),'machine_plan':plan}),'hia_constant_plan_emit'))
    for field,val in [('target','arm64-apple-macos13'),('target','x86_64-windows-msvc'),('catalog_sha256','0'*64),('core_asm','not HIA'),('core_asm',''),
                       ('core_asm','é'),('core_asm',sample['core_asm'].replace('int.div.checked','int.add.wrap'))]:
        bad.append(('outer_selection_or_source_refusal',req('hia_constant_plan_emit',{**a0,field:val}),'hia_constant_plan_emit'))
    for key in ('output','artifact_root','state_root','execute','adopt','slot','request_key','native_helpers_manifest'):
        bad.append(('extra_authority_refusal',req('hia_constant_plan_emit',{**a0,key:'refused'}),'hia_constant_plan_emit'))
    for tool in ('hia_emit','hia_eval','hia_evaluate','hia_adopt','hia_rollback','hia_slot_status','hia_context','hia_candidate','hia_describe','hia_verify','hia_read','hia_artifact'):
        bad.append(('ordinary_tool_refusal',req(tool,{}),'unknown'))
    encoded=canonical(req('hia_constant_plan_emit',a0));bad += [
        ('duplicate_member',encoded.replace(b'"divisor":"2"',b'"divisor":"2","divisor":"2"'),'unknown'),
        ('float_json',encoded.replace(b'"shift":0',b'"shift":0.0'),'unknown'),
        ('nonfinite_json',encoded.replace(b'"shift":0',b'"shift":NaN'),'unknown'),
        ('bad_request_schema',{'schema':'old','tool':'hia_constant_plan_emit','arguments':a0},'hia_constant_plan_emit'),
        ('oversized_request',b'x'*(1048576+1),'unknown'),('empty_request',b'','unknown'),
    ]
    va={'catalog_sha256':pins[1],'target':TARGET,'core_asm':sample['core_asm'],'plan_schema':X1,'object_base64':positive_results[0]['object_base64']}
    for val in ('','AAAA','====','!!!!',va['object_base64']+'=',va['object_base64'][:-1]+'\n','é'*4):bad.append(('object_base64_or_structure_refusal',req('hia_constant_plan_verify',{**va,'object_base64':val}),'hia_constant_plan_verify'))
    bad.append(('wrong_checker_refusal',req('hia_constant_plan_verify',{**va,'plan_schema':X2}),'hia_constant_plan_verify'))
    def negative(c):
        kind,value,name=c;result,i,o=invoke(value,known=name);assert result['status']=='rejected' and result['error'] is not None,(kind,result['status'],result['error']);assert result['result'] is None or result['result'].get('object_base64') is None
        return {'kind':kind,'code':result['error']['code'],'input_sha256':i,'output_sha256':o}
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:negative_results=list(pool.map(negative,bad))
    # A structurally valid supplied v1 object compared against a different
    # valid quotient source must actually refute with a real checker obligation.
    wrong_source=fixtures[1]['core_asm'];wrong,wi,wo=invoke(req('hia_constant_plan_verify',{**va,'core_asm':wrong_source}),known='hia_constant_plan_verify');assert wrong['status']=='rejected' and wrong['result']['ok'] is False
    assert wrong['result']['obligations'][-1]['result']=='sat' and wrong['result']['object_base64'] is None and not wrong['result']['publication_performed']
    # Invalid administrative profile/pins/ambient selectors are rejected before
    # any tool call; the original source owner is never silently substituted.
    startup=[]
    def startup_case(name,command,env=None):
        r=run(command,b'',env);assert r.returncode!=0 and not r.stdout and r.stderr,(name,r.returncode,r.stdout[:200],r.stderr)
        startup.append({'name':name,'exit_code':r.returncode,'stderr_sha256':SHA(r.stderr)})
    for option in ('--expected-worker-sha256','--expected-catalog-sha256','--expected-backend-sha256'):
        badcmd=list(cmd);badcmd[badcmd.index(option)+1]='0'*64;startup_case(option,badcmd)
    altered=list(base);altered[altered.index('--profile')+1]='old';startup_case('profile',altered+['--installation-manifest'])
    altered=list(base);i=altered.index('--profile');del altered[i:i+2];startup_case('missing-profile',altered+['--installation-manifest'])
    altered=list(base);altered[altered.index('--source-root')+1]=str(a.wrong_source_root.resolve(strict=True));startup_case('wrong-source-root',altered+['--installation-manifest'])
    startup_case('ambient-empty-native-manifest',base+['--installation-manifest'],env={**os.environ,'HEPTA_HIA_TEST_MANIFEST':''})
    startup_case('ambient-execution-profile',base+['--installation-manifest'],env={**os.environ,'HIA_TEST_EXECUTION_PROFILE':'refused'})
    startup_case('discovery-with-expected-pin',base+['--installation-manifest','--expected-worker-sha256',pins[0]])
    assert sorted(scratch.iterdir())==[]
    summary={'schema':'hepta.hia.experimental.agent.constant-divide-local-worker-qualification.v1','profile':PROFILE,'base_commit':manifest['backend']['source_commit'],'base_tree':manifest['backend']['source_tree'],'worker_sha256':pins[0],'catalog_sha256':pins[1],'backend_sha256':pins[2],
        'actual':{'selected_describe_calls':1,'selected_emit_calls':len(positive_results),'selected_independent_verify_calls':len(positive_results),
                  'selected_malformed_or_semantic_refusals':len(negative_results),'selected_independent_counterexample_refusals':1,'startup_selection_refusals':len(startup),
                  'node_json_relays':2*len(positive_results),'scratch_empty_after_all_requests':True},
        'discover_request_sha256':di,'discover_response_sha256':do,'positive':[{k:v for k,v in x.items() if k!='object_base64'} for x in positive_results],
        'negative':negative_results,'independent_wrong_source_refusal':{'input_sha256':wi,'output_sha256':wo,'counterexample':wrong['result']['obligations'][-1].get('counterexample'),'proof_sha256':wrong['result']['proof_sha256']},
        'startup_refusals':startup,'authority':manifest['authority']}
    a.output.write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n');print(json.dumps(summary['actual'],sort_keys=True))
if __name__=='__main__':main()
