"""Qualify native Q48 interval intersection and F64 parameter construction."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import sys
import tempfile
import time
import traceback


def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def need(value,message):
    if not value: raise AssertionError(message)


def persist(path,value):
    raw=value if isinstance(value,bytes) else (json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
    with path.open('xb') as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return pin(raw)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for field in ('protocol','source-root','output'):parser.add_argument('--'+field,type=Path,required=True)
    args=parser.parse_args();start=time.monotonic();cpu=time.process_time()
    here=Path(__file__).resolve().parent;protocol_raw=args.protocol.read_bytes();p=json.loads(protocol_raw)
    for relative,identity in p['local_files'].items():
        need(pin((here/relative).read_bytes())==identity,'frozen source changed: '+relative)
    source=args.source_root.resolve(strict=True)
    for relative,identity in p['installation_source'].items():
        need(pin((source/relative).read_bytes())==identity,'installation source changed: '+relative)
    fixture=json.loads((here/'FIXTURE.private.json').read_bytes())
    need(len(fixture['cases'])==22,'fixed case count')
    for name in list(os.environ):
        if name.startswith('HEPTA_'):del os.environ[name]
    sys.path.insert(0,str(source))
    from hepta.hia_agent_service import HIAAgentService
    from tools.hia_agent_native_qualification import ToolClient,Session
    output=args.output.resolve();output.mkdir(parents=True,exist_ok=False)
    state=Path(tempfile.mkdtemp(prefix='native-bias-',dir=output));service=None
    report={'schema':'hepta.native-read-bias-qualification.v1','status':'running','protocol':pin(protocol_raw),
            'driver':pin(Path(__file__).read_bytes()),'qualification_state':str(state),'owned_calls':0,
            'cases':[],'new_model_LP_DP_calls':0,'new_backward_calls':0,'new_worlds':0,'live_services':False,
            'host_normalized_Q48_constraints':True,'full_native_WSP_controller':False,'production_adoption':False,
            'parameter_class':'zero-centered159, only C-order word101 READ bias can become nonzero'}
    journal=(output/'tool_calls.jsonl').open('xb')
    def record(value):
        journal.write((json.dumps(value,sort_keys=True)+'\n').encode());journal.flush();os.fsync(journal.fileno())
    def deadline(_sig,_frame):raise TimeoutError('frozen wall limit')
    signal.signal(signal.SIGALRM,deadline);signal.alarm(p['wall_seconds'])
    try:
        service=HIAAgentService(state/'state',artifact_roots=(str(state),))
        client=ToolClient(service.call,validate=True,journal=record)
        session=Session(client,prefix='native-read-bias')
        cases=fixture['cases'];target='program_read_bias'
        formal=[cases[0],cases[1],cases[-1]]
        workload={'schema':'hepta.hia.agent.workload.v2','foreign_buffer_exports':[{'function':target,'max_buffer_bytes':8192}],
                  'cases':[{'function':target,'arguments':[{'bytes_hex':c['input_hex']},{'byte_length':c['output_length'],'fill_byte':165}],
                            'expected':{'status':'returned','values':[c['expected_status']]}} for c in formal],
                  'warmup_iterations':0,'repetitions':1}
        session.freeze(workload,budget={'max_candidates':3,'max_total_wall_ms':60000,'max_native_wall_ms':5000})
        candidate=session.import_program((here/'read_bias_q48.hepta').read_text(),format='hia-asm.v1')
        checked=session.verify(candidate)
        build=session.emit(candidate,receipts=[checked['verification_receipt']])
        encoding=session.encoding(candidate,build)
        need(all(c['status']=='proved' for c in encoding['checks']),'encoding checks incomplete')
        receipts=[checked['verification_receipt'],encoding['verification_receipt']]
        evaluation=session.evaluate(build,build,receipts=receipts)
        need(evaluation['outcome']=='unchanged' and evaluation['termination_confirmed'] and evaluation['planned_workload_complete'],
             'execution evaluation incomplete')
        slot='native-read-bias/constructor'
        adoption=client.result('hia_adopt',session.arguments(target_slot=slot,
            expected_current={'generation':'0','epoch':'0'},candidate_artifact=build['native_artifact'],
            evaluation_receipt=evaluation['evaluation_receipt'],verification_receipts=receipts))
        owner=service.owned_slot_leases('native-read-bias/owner',{'protocol':pin(protocol_raw),'fixture':p['local_files']['FIXTURE.private.json']})
        owner.acquire('constructor',slot,expected_generation=adoption['current']['generation'],expected_artifact=adoption['active_artifact'])
        for case in cases:
            values=[{'bytes_hex':case['input_hex']},{'byte_length':case['output_length'],'fill_byte':165}]
            result=owner.invoke('constructor',case['label'],target,values)
            need(result['status']=='returned' and result['termination_confirmed'] and result['values']==[case['expected_status']],
                 'native status mismatch '+case['label'])
            need([(v['argument'],v['kind']) for v in result['buffers']]==[(0,'readbuf'),(1,'mutbuf')],'buffer descriptor mismatch')
            before,after=[service.store.get(v['artifact'])[0] for v in result['buffers']]
            need(before==bytes.fromhex(case['input_hex']),'native input changed')
            need(after==bytes.fromhex(case['expected_hex']),'native output differs '+case['label'])
            item={'label':case['label'],'status':case['expected_status'],'input':pin(before),'output':pin(after),
                  'byte_exact':True,'output_unchanged_on_refusal':case['expected_status']!=0,'native_result':result}
            if case['label']=='read_reserve':
                params=after[24:]
                need(pin(params)==fixture['selected_parameters'],'native parameter bytes differ from archived selected candidate')
                report['native_constructed_parameters']=persist(output/'read_reserve.native.f64le',params)
                report['same_previously_verified_159_parameter_bytes']=True
            report['cases'].append(item);report['owned_calls']+=1
            persist(output/(case['label']+'.output.bin'),after)
        count=service.store.db.execute('SELECT COUNT(*) FROM hia_owned_lease_calls_v1').fetchone()[0]
        first=cases[0]
        owner.invoke('constructor',first['label'],target,[{'bytes_hex':first['input_hex']},{'byte_length':1296,'fill_byte':165}])
        need(service.store.db.execute('SELECT COUNT(*) FROM hia_owned_lease_calls_v1').fetchone()[0]==count,'replay added invocation')
        need(count==22,'unexpected actual owned count')
        closed=owner.close();need(closed['closed'],'owner cleanup incomplete')
        leases=service.store.db.execute('SELECT COUNT(*) FROM leases WHERE active=1').fetchone()[0]
        need(leases==0,'leaked active lease')
        image=session.read(build['native_artifact']);persist(output/'read_bias_q48.so',image)
        report.update(status='passed',native_image=pin(image),active_leases=leases,closed=closed,
                      confirmed_response_replay_without_extra_call=True,adoption=adoption,
                      core_checks=checked['checks'],encoding_checks=encoding['checks'],evaluation=evaluation,
                      installation=service.identities,formal_workload_cases=len(formal))
    except BaseException as error:
        report.update(status='failed',error_type=type(error).__name__,error=str(error),traceback=traceback.format_exc())
        raise
    finally:
        signal.alarm(0);report['wall_seconds']=time.monotonic()-start;report['coordinator_CPU_seconds']=time.process_time()-cpu
        persist(output/'RESULT.json',report)
        if service is not None:service.close()
        journal.close()
        if report['status']=='passed':shutil.rmtree(state)
        print(json.dumps({k:report.get(k) for k in ('status','owned_calls','active_leases','wall_seconds','native_constructed_parameters','error')}),flush=True)


if __name__=='__main__':main()
