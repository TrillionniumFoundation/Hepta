"""Execute the native envelope optimizer and its exact affine159 composition."""
import argparse
from fractions import Fraction as F
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import signal
import sqlite3
import struct
import sys
import tempfile
import time
import traceback

def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def need(value,message):
    if not value:raise AssertionError(message)
def persist(path,value):
    raw=value if isinstance(value,bytes) else (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
    with path.open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return pin(raw)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for field in ('protocol','source-root','reference','output'):ap.add_argument('--'+field,type=Path,required=True)
    args=ap.parse_args();started=time.monotonic();cpu=time.process_time()
    here=Path(__file__).resolve().parent;proto_raw=args.protocol.read_bytes();p=json.loads(proto_raw)
    for relative,identity in p['local_files'].items():need(pin((here/relative).read_bytes())==identity,'source differs '+relative)
    source=args.source_root.resolve(strict=True);reference=args.reference.resolve(strict=True)
    for relative,identity in p['installation_source'].items():need(pin((source/relative).read_bytes())==identity,'installation differs '+relative)
    for relative,identity in p['reference_files'].items():need(pin((reference/relative).read_bytes())==identity,'reference differs '+relative)
    fixture_raw=(here/'FIXTURE.private.json').read_bytes();fixture=json.loads(fixture_raw)
    need(len(fixture['cases'])==p['native_optimizer_calls'] and len(fixture['rows'])==8,'fixed workload changed')
    for name in list(os.environ):
        if name.startswith('HEPTA_'):del os.environ[name]
    sys.path.insert(0,str(source))
    from hepta.hia_agent_service import HIAAgentService
    from tools.hia_agent_native_qualification import ToolClient,Session
    spec=importlib.util.spec_from_file_location('native_maxmargin_codec',reference/'codec.py')
    codec=importlib.util.module_from_spec(spec);spec.loader.exec_module(codec)
    output=args.output.resolve();output.mkdir(parents=True,exist_ok=False)
    temporary=Path(tempfile.mkdtemp(prefix='native-maxmargin-',dir=output));service=None
    report={'schema':'hepta.native-maxmargin-composition.v1','status':'running','protocol':pin(proto_raw),
            'fixture':pin(fixture_raw),'new_model_backward_LP_DP_world_calls':0,'optimizer_calls':0,'affine_calls':0,
            'native_chooses_k':True,'host_supplies_envelope_error_proof_and_codec':True,
            'production_adoption':False,'full_native_WSP_controller':False,'new_source_J_gain':False,
            'same_eight_exposed_rows_only':True,'cases':[],'rows':[],'builds':{},'qualification_state':str(temporary)}
    journal=(output/'tool_calls.jsonl').open('xb')
    def record(value):
        journal.write((json.dumps(value,sort_keys=True)+'\n').encode());journal.flush();os.fsync(journal.fileno())
    def deadline(_signum,_frame):raise TimeoutError('frozen qualification wall limit')
    signal.signal(signal.SIGALRM,deadline);signal.alarm(p['wall_seconds'])
    try:
        service=HIAAgentService(temporary/'state',artifact_roots=(str(temporary),))
        client=ToolClient(service.call,validate=True,journal=record)
        def build_role(role,program,target,formal,outsize):
            session=Session(client,prefix='native-maxmargin-'+role)
            workload={'schema':'hepta.hia.agent.workload.v2',
                      'foreign_buffer_exports':[{'function':target,'max_buffer_bytes':8192}],
                      'cases':[{'function':target,'arguments':[{'bytes_hex':raw.hex()},{'byte_length':outsize,'fill_byte':165}],
                                'expected':{'status':'returned','values':[status]}} for raw,status in formal],
                      'warmup_iterations':0,'repetitions':1}
            session.freeze(workload,budget={'max_candidates':3,'max_total_wall_ms':60000,'max_native_wall_ms':5000})
            candidate=session.import_program(program,format='hia-asm.v1')
            verified=session.verify(candidate);build=session.emit(candidate,receipts=[verified['verification_receipt']])
            encoding=session.encoding(candidate,build)
            need(all(c['status']=='proved' for c in encoding['checks']),'encoding incomplete '+role)
            receipts=[verified['verification_receipt'],encoding['verification_receipt']]
            evaluation=session.evaluate(build,build,receipts=receipts)
            need(evaluation['outcome']=='unchanged' and evaluation['termination_confirmed'] and evaluation['planned_workload_complete'],'formal evaluation incomplete '+role)
            slot='native-maxmargin/'+role
            adopted=client.result('hia_adopt',session.arguments(target_slot=slot,expected_current={'generation':'0','epoch':'0'},
                candidate_artifact=build['native_artifact'],evaluation_receipt=evaluation['evaluation_receipt'],verification_receipts=receipts))
            image=session.read(build['native_artifact']);persist(output/(role+'.so'),image)
            report['builds'][role]={'image':pin(image),'formal_cases':len(formal),'adoption':adopted,'evaluation':evaluation,
                                  'core_checks':verified['checks'],'encoding_checks':encoding['checks']}
            return slot,adopted
        cases=fixture['cases'];selected=cases[0]
        formal=[(bytes.fromhex(c['input_hex']),c['expected_status']) for c in [cases[0],cases[4],next(c for c in cases if c['label']=='rounding_bound_insufficient')]]
        opt_slot,opt_adopt=build_role('optimizer',(here/'maxmargin_q53.hepta').read_text(),'program_maxmargin',formal,1336)
        rows=fixture['rows']
        affine_slot,affine_adopt=build_role('affine',(reference/'affine159.hepta').read_text(),codec.TARGET,
                                         [(bytes.fromhex(rows[0]['input_hex']),0),(bytes.fromhex(rows[-1]['input_hex']),0)],232)
        owner=service.owned_slot_leases('native-maxmargin/owner',{'protocol':pin(proto_raw),'fixture':pin(fixture_raw),
            'parameter':fixture['parameters'],'role_artifacts':{'optimizer':opt_adopt['active_artifact'],'affine':affine_adopt['active_artifact']}})
        for role,slot,adopt in [('optimizer',opt_slot,opt_adopt),('affine',affine_slot,affine_adopt)]:
            owner.acquire(role,slot,expected_generation=adopt['current']['generation'],expected_artifact=adopt['active_artifact'])
        def invoke(role,key,target,raw,outsize,status):
            result=owner.invoke(role,key,target,[{'bytes_hex':raw.hex()},{'byte_length':outsize,'fill_byte':165}])
            need(result['status']=='returned' and result['termination_confirmed'] and result['values']==[status],'native status differs '+key)
            need([(b['argument'],b['kind']) for b in result['buffers']]==[(0,'readbuf'),(1,'mutbuf')],'buffer shape differs')
            before,after=[service.store.get(b['artifact'])[0] for b in result['buffers']]
            need(before==raw and len(after)==outsize,'native input/extent changed')
            if status:need(after==b'\xa5'*outsize,'refusal wrote output '+key)
            return after,result
        native_parameters=None
        for case in cases:
            raw=bytes.fromhex(case['input_hex'])
            after,receipt=invoke('optimizer',case['label'],'program_maxmargin',raw,case['output_length'],case['expected_status'])
            need(after==bytes.fromhex(case['expected_hex']),'native optimizer bytes differ '+case['label'])
            item={'label':case['label'],'status':case['expected_status'],'input':pin(raw),'output':pin(after),'native_result':receipt,'byte_exact':True}
            if not case['expected_status']:item['metadata_signed64']=[str(v) for v in struct.unpack('<8q',after[:64])]
            if case['label']=='source_maxmargin':
                native_parameters=after[64:]
                need(pin(native_parameters)==fixture['parameters'],'native optimizer chose different source parameters')
                report['native_constructed_parameters']=persist(output/'maxmargin.native.f64le',native_parameters)
                report['source_native_metadata']=item['metadata_signed64']
            persist(output/(case['label']+'.output.bin'),after)
            report['cases'].append(item);report['optimizer_calls']+=1
        need(native_parameters is not None,'native parameters missing')
        for row in rows:
            raw=codec.pack(native_parameters,bytes.fromhex(row['features_hex']),bytes.fromhex(row['base_hex']),row['tick'],row['mask'])
            need(raw==bytes.fromhex(row['input_hex']),'native constructed parameters did not reproduce affine input')
            key='row-'+str(row['node']);after,receipt=invoke('affine',key,codec.TARGET,raw,232,0)
            need(after[:200]==bytes.fromhex(row['expected_hex']),'native affine scores differ '+key)
            action,ties,numerators=codec.decode(after)
            need(action==row['target']==row['F64_action'] and ties==row['F64_ties'],'native action/ties differ '+key)
            need([F(n,2**192) for n in numerators]==[F(s) for s in row['exact_scores']],'all six exact scores differ '+key)
            persist(output/(key+'.output.bin'),after)
            report['rows'].append({'node':row['node'],'action':action,'ties':ties,'six_scores_exact':True,'input':pin(raw),
                                   'output':pin(after),'semantic_output':pin(after[:200]),'native_result':receipt})
            report['affine_calls']+=1
        prior=service.store.db.execute('SELECT COUNT(*) FROM hia_owned_lease_calls_v1').fetchone()[0]
        invoke('optimizer',selected['label'],'program_maxmargin',bytes.fromhex(selected['input_hex']),1336,0)
        invoke('affine','row-'+str(rows[0]['node']),codec.TARGET,bytes.fromhex(rows[0]['input_hex']),232,0)
        need(service.store.db.execute('SELECT COUNT(*) FROM hia_owned_lease_calls_v1').fetchone()[0]==prior,'replay invoked native again')
        need(prior==len(cases)+8,'wrong actual owned count')
        closed=owner.close();need(closed['closed'],'owner cleanup incomplete')
        leases=service.store.db.execute('SELECT COUNT(*) FROM leases WHERE active=1').fetchone()[0]
        need(leases==0,'active lease leak')
        with sqlite3.connect(output/'owned_state.sqlite') as snapshot:service.store.db.backup(snapshot)
        report.update(status='passed',owned_calls=prior,confirmed_replays_without_extra_calls=2,closed=closed,
                      active_leases=leases,sqlite_snapshot=pin((output/'owned_state.sqlite').read_bytes()),installation=service.identities)
    except BaseException as error:
        report.update(status='failed',error_type=type(error).__name__,error=str(error),traceback=traceback.format_exc());raise
    finally:
        signal.alarm(0);report['wall_seconds']=time.monotonic()-started;report['CPU_seconds']=time.process_time()-cpu
        persist(output/'RESULT.json',report)
        if service is not None:service.close()
        journal.close()
        if report['status']=='passed':shutil.rmtree(temporary)
        print(json.dumps({k:report.get(k) for k in ['status','optimizer_calls','affine_calls','owned_calls','active_leases','wall_seconds','error']}),flush=True)

if __name__=='__main__':main()
