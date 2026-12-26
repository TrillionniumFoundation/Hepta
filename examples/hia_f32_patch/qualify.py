"""Qualify native bit patches and exact inversion on an isolated real adapter copy.

There is no model forward, loss evaluation, trading action, live file mutation
or claim that the mechanism-test patch improves the model.
"""
import argparse
import hashlib
import json
import math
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
def need(ok,message):
    if not ok:raise AssertionError(message)
def persist(path,value):
    raw=value if isinstance(value,bytes) else (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
    with path.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    return pin(raw)
def pack_patch(n,records):return b'P321'+struct.pack('<II',len(records),n)+b''.join(struct.pack('<III',*r) for r in records)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for f in ('protocol','source-root','checkpoint','output'):ap.add_argument('--'+f,type=Path,required=True)
    args=ap.parse_args();start=time.monotonic();cpu=time.process_time();here=Path(__file__).resolve().parent
    proto_raw=args.protocol.read_bytes();p=json.loads(proto_raw)
    for relative,identity in p['local_files'].items():need(pin((here/relative).read_bytes())==identity,'frozen file changed '+relative)
    source=args.source_root.resolve(strict=True)
    for relative,identity in p['installation_source'].items():need(pin((source/relative).read_bytes())==identity,'installation source changed '+relative)
    fixture=json.loads((here/'SYNTHETIC_FIXTURE.json').read_bytes());cases=fixture['cases']
    need(len(cases)==p['synthetic_owned_calls'],'fixed synthetic workload changed')
    original=args.checkpoint.read_bytes();need(pin(original)==p['checkpoint'],'checkpoint identity differs')
    header_len=struct.unpack_from('<Q',original)[0];start_data=8+header_len
    need(start_data<len(original),'missing safetensors data')
    header=json.loads(original[8:start_data]);tensors={k:v for k,v in header.items() if k!='__metadata__'}
    need(len(tensors)==6,'expected six exact factor tensors')
    end=0
    for name,item in sorted(tensors.items(),key=lambda kv:kv[1]['data_offsets'][0]):
        a,b=item['data_offsets']
        need(item['dtype']=='F32' and a==end and b-a==math.prod(item['shape'])*4,'layout differs '+name);end=b
    payload=original[start_data:];need(len(payload)==end==2379*4,'payload extent differs')
    site=tensors['model.act_head.2.B'];need(site['shape']==[2,1],'ACT B geometry differs')
    a,b=site['data_offsets'];need(b-a==8 and a%4==0,'ACT B layout differs')
    indices=[a//4,a//4+1];old_bits=[struct.unpack_from('<I',payload,4*i)[0] for i in indices]
    need(all(v&0x7fffffff for v in old_bits),'mechanism fixture requires two nonzero ACT B values')
    records=[(i,old,0) for i,old in zip(indices,old_bits)]
    inverse=[(i,new,old) for i,old,new in records]
    patch=pack_patch(2379,records);undo=pack_patch(2379,inverse)
    expected=bytearray(payload)
    for i in indices:struct.pack_into('<I',expected,4*i,0)
    expected=bytes(expected)
    for name in list(os.environ):
        if name.startswith('HEPTA_'):del os.environ[name]
    sys.path.insert(0,str(source))
    from hepta.hia_agent_service import HIAAgentService
    from tools.hia_agent_native_qualification import ToolClient,Session
    output=args.output.resolve();output.mkdir(parents=True,exist_ok=False)
    temporary=Path(tempfile.mkdtemp(prefix='native-f32-patch-',dir=output));service=None
    report={'schema':'hepta.native-f32-patch-qualification.v1','status':'running','protocol':pin(proto_raw),
            'checkpoint':pin(original),'payload':pin(payload),'header':pin(original[:start_data]),
            'synthetic_calls':0,'adapter_copy_calls':0,'model_forward_backward_calls':0,
            'model_quality_evaluated':False,'live_checkpoint_modified':False,'production_adoption':False,
            'patch_is_mechanism_test_not_an_improvement_proposal':True,'cases':[],'adapter_cases':[],
            'qualification_state':str(temporary)}
    persist(output/'ADAPTER_BINDING.private.json',{'checkpoint':pin(original),'header':pin(original[:start_data]),
        'data_offset':start_data,'site':'model.act_head.2.B','indices':indices,'records':records,'inverse':inverse,
        'zeroing_purpose':'native bit-write and inverse mechanism qualification only','model_quality_claim':False})
    persist(output/'stage.patch.bin',patch);persist(output/'inverse.patch.bin',undo)
    journal=(output/'tool_calls.jsonl').open('xb')
    def record(value):
        journal.write((json.dumps(value,sort_keys=True)+'\n').encode());journal.flush();os.fsync(journal.fileno())
    def deadline(_signum,_frame):raise TimeoutError('fixed qualification wall bound')
    signal.signal(signal.SIGALRM,deadline);signal.alarm(p['wall_seconds'])
    try:
        service=HIAAgentService(temporary/'state',artifact_roots=(str(temporary),))
        client=ToolClient(service.call,validate=True,journal=record);session=Session(client,prefix='native-f32-patch')
        formal=[next(c for c in cases if c['label']==name) for name in ['first_and_last','late_preimage_mismatch','late_new_quiet_nan']]
        workload={'schema':'hepta.hia.agent.workload.v2','foreign_buffer_exports':[{'function':'patch_f32','max_buffer_bytes':131072}],
                  'cases':[{'function':'patch_f32','arguments':[{'bytes_hex':c['patch_hex']},{'bytes_hex':c['payload_hex']}],
                            'expected':{'status':'returned','values':[c['status']]}} for c in formal],
                  'warmup_iterations':0,'repetitions':1}
        session.freeze(workload,budget={'max_candidates':3,'max_total_wall_ms':60000,'max_native_wall_ms':5000})
        candidate=session.import_program((here/'patch_f32.hepta').read_text(),format='hia-asm.v1')
        checked=session.verify(candidate);build=session.emit(candidate,receipts=[checked['verification_receipt']])
        encoding=session.encoding(candidate,build);need(all(x['status']=='proved' for x in encoding['checks']),'encoding incomplete')
        receipts=[checked['verification_receipt'],encoding['verification_receipt']]
        evaluation=session.evaluate(build,build,receipts=receipts)
        need(evaluation['outcome']=='unchanged' and evaluation['termination_confirmed'] and evaluation['planned_workload_complete'],'formal evaluation incomplete')
        slot='native-f32-patch/operator'
        adoption=client.result('hia_adopt',session.arguments(target_slot=slot,expected_current={'generation':'0','epoch':'0'},
            candidate_artifact=build['native_artifact'],evaluation_receipt=evaluation['evaluation_receipt'],verification_receipts=receipts))
        owner=service.owned_slot_leases('native-f32-patch/owner',{'protocol':pin(proto_raw),'checkpoint':pin(original),'adoption':adoption['current']})
        owner.acquire('patch',slot,expected_generation=adoption['current']['generation'],expected_artifact=adoption['active_artifact'])
        def invoke(key,patch_raw,before,code):
            response=owner.invoke('patch',key,'patch_f32',[{'bytes_hex':patch_raw.hex()},{'bytes_hex':before.hex()}])
            need(response['status']=='returned' and response['termination_confirmed'] and response['values']==[code],'native status differs '+key)
            need([(x['argument'],x['kind']) for x in response['buffers']]==[(0,'readbuf'),(1,'mutbuf')],'buffer descriptors differ')
            actual_patch,after=[service.store.get(x['artifact'])[0] for x in response['buffers']]
            need(actual_patch==patch_raw and len(after)==len(before),'native patch/extent changed')
            if code:need(after==before,'refused patch changed payload '+key)
            return after,response
        for case in cases:
            raw=bytes.fromhex(case['patch_hex']);before=bytes.fromhex(case['payload_hex'])
            after,response=invoke('synthetic/'+case['label'],raw,before,case['status'])
            need(after==bytes.fromhex(case['expected_hex']),'synthetic mutation differs '+case['label'])
            persist(output/('synthetic_'+case['label']+'.bin'),after)
            report['cases'].append({'label':case['label'],'status':case['status'],'patch':pin(raw),'before':pin(before),
                                    'after':pin(after),'byte_exact':True,'native_result':response});report['synthetic_calls']+=1
        actual_steps=[('stage',patch,payload,0,expected),('stale_stage',patch,expected,13,expected),
                      ('inverse',undo,expected,0,payload),('stale_inverse',undo,payload,13,payload)]
        native_stage=None;native_restored=None
        for label,raw,before,status,wanted in actual_steps:
            if label in ('stale_stage','inverse'):before=native_stage
            if label=='stale_inverse':before=native_restored[start_data:]
            after,response=invoke('adapter-copy/'+label,raw,before,status)
            need(after==wanted,'actual adapter-copy bytes differ '+label)
            changed=[i for i in range(2379) if before[4*i:4*i+4]!=after[4*i:4*i+4]]
            need(changed==(indices if status==0 else []),'support changed unexpectedly '+label)
            report['adapter_cases'].append({'label':label,'status':status,'before':pin(before),'after':pin(after),
                                            'changed_words':changed,'native_result':response});report['adapter_copy_calls']+=1
            if label=='stage':
                native_stage=after;persist(output/'adapter.staged.safetensors',original[:start_data]+after)
            if label=='inverse':
                native_restored=original[:start_data]+after
                need(native_restored==original,'inverse did not restore whole checkpoint bytes')
                persist(output/'adapter.restored.safetensors',native_restored)
        prior=service.store.db.execute('SELECT COUNT(*) FROM hia_owned_lease_calls_v1').fetchone()[0]
        replay,_receipt=invoke('adapter-copy/stage',patch,payload,0)
        need(replay==native_stage and service.store.db.execute('SELECT COUNT(*) FROM hia_owned_lease_calls_v1').fetchone()[0]==prior,'completed replay changed effect count')
        need(prior==p['synthetic_owned_calls']+4,'wrong owned count')
        closed=owner.close();need(closed['closed'],'owner close incomplete')
        active=service.store.db.execute('SELECT COUNT(*) FROM leases WHERE active=1').fetchone()[0];need(active==0,'lease leak')
        need(args.checkpoint.read_bytes()==original,'source checkpoint copy changed during qualification')
        with sqlite3.connect(output/'owned_state.sqlite') as snapshot:service.store.db.backup(snapshot)
        image=session.read(build['native_artifact']);persist(output/'patch_f32.so',image)
        report.update(status='passed',owned_calls=prior,active_leases=active,closed=closed,
                      confirmed_replay_without_extra_call=True,source_checkpoint_copy_unchanged=True,
                      whole_checkpoint_rollback=pin(native_restored),native_image=pin(image),
                      sqlite_snapshot=pin((output/'owned_state.sqlite').read_bytes()),
                      evaluation=evaluation,core_checks=checked['checks'],encoding_checks=encoding['checks'],
                      adoption=adoption,installation=service.identities)
    except BaseException as error:
        report.update(status='failed',error_type=type(error).__name__,error=str(error),traceback=traceback.format_exc());raise
    finally:
        signal.alarm(0);report['wall_seconds']=time.monotonic()-start;report['CPU_seconds']=time.process_time()-cpu
        persist(output/'RESULT.json',report)
        if service is not None:service.close()
        journal.close()
        if report['status']=='passed':shutil.rmtree(temporary)
        print(json.dumps({k:report.get(k) for k in ['status','synthetic_calls','adapter_copy_calls','owned_calls','active_leases','wall_seconds','error']}),flush=True)

if __name__=='__main__':main()
