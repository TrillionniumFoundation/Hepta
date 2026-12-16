"""Data-only controls using original result bytes and explicit synthetic context."""
from pathlib import Path
import hashlib,importlib.util,json,os,struct,time
HERE=Path(__file__).resolve().parent

def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

def main():
    started=time.monotonic();spec=importlib.util.spec_from_file_location('data_relation',HERE/'op5_journal_data.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    target=(HERE/'inputs/observer.elf').read_bytes();rows=[]
    for index in (28,78,299):
        packet=(HERE/f'inputs/node{index}-request.bin').read_bytes();golden=(HERE/f'inputs/node{index}-golden-result.bin').read_bytes()
        q=struct.unpack_from('<16Q',golden,len(golden)-215);rr=struct.unpack_from('<8Q',golden);fh=struct.unpack_from('<7Q',packet)
        imports=[dict(alias=a,fd=fd,source=pin(raw)) for a,fd,raw in (('fast',1001,b'fixed-data-double-fast'),('cold',1002,b'fixed-data-double-cold'),('target',q[3],target),('request',q[4],packet))]
        context=dict(pid=q[1],imports=imports,request_words=[0,0,0,q[7]],inherited_fd_values=[q[3],q[4],q[7],1001,1002,1003,1004],
            native_started_ns=q[2]-20_001_000_000,native_finished_ns=q[2]-19_000_000_000,global_deadline_ns=q[2]+160_000_000_000)
        m.result_relation(golden,golden,packet,target,context,None)
        allowed=bytearray(golden);elapsed=struct.unpack_from('<Q',allowed,192+16)[0];struct.pack_into('<Q',allowed,192+16,elapsed+1)
        m.result_relation(bytes(allowed),golden,packet,target,context,None)
        mutations=[('unsampled-output-byte',192+24+fh[2]+90000),('workspace-last-byte',192+rr[1]-1),('source-byte',192+24+111),
            ('returned-value',192+8),('receipt-reaped',64+12*8),('receipt-group-empty',64+13*8),
            ('request-image-fd',len(golden)-215+3*8),('request-stdin-fd',len(golden)-215+4*8),
            ('request-directory-fd',len(golden)-215+7*8),('request-cleanup-budget',len(golden)-215+13*8),
            ('argument-environment-tail',len(golden)-1),('result-reserved-word',7*8)]
        rejected=[]
        for label,offset in mutations:
            changed=bytearray(golden);changed[offset]^=1
            try:m.result_relation(bytes(changed),golden,packet,target,context,None)
            except AssertionError:rejected.append(label)
            else:raise AssertionError('modified data incorrectly accepted: '+label)
        assert len(rejected)==12
        rows.append(dict(original_node=index,request=pin(packet),golden_result=pin(golden),synthetic_context_not_an_actual_owner_observation=True,
            unchanged_original_bytes_accepted=True,only_defined_native_elapsed_plus_one_accepted=True,rejected=rejected))
    result=dict(schema='hepta.uniform-stdout-op5-result-data-controls.v1',status='DATA_RELATION_CONTROLS_PASS',native_calls=0,actual_process_observations=0,
        synthetic_context=True,positive_controls=6,mutation_rejections=36,rows=rows,reader=pin(Path(__file__).read_bytes()),relation=pin((HERE/'op5_journal_data.py').read_bytes()),
        scope='Data predicates only. These synthetic owner contexts are not product executions or independent observations of the historical owner.',seconds=time.monotonic()-started)
    raw=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
    with (HERE/'RESULT_RELATION_CONTROLS.json').open('xb') as f:f.write(raw)
    os.chmod(HERE/'RESULT_RELATION_CONTROLS.json',0o600)
    print(json.dumps(dict(status=result['status'],result=pin(raw),positive=6,rejected=36,seconds=result['seconds'])))

if __name__=='__main__':main()
