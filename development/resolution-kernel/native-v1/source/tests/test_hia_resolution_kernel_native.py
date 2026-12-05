"""Replay every retained source-policy packet through flat and loaded ELF code."""
import base64
import ctypes
import hashlib
import json
from pathlib import Path
import sys
import time

BASE=Path('/home/alex/HeptaRuntimeTasks/hia-resolution-kernel-native-a0c846c577cc-v1')
SOURCE=Path('/home/alex/HeptaRuntimeTasks/hia-d32-original-cold-a0c846c577cc-v1/source')
CASES=Path('/home/alex/HeptaRuntimeTasks/hia-resolution-kernel-policy-a0c846c577cc-v1/evidence/cases.json')
sys.path.insert(0,str(SOURCE))
GUARD=b'\x5a'*32
WORKSPACE=20975616

def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
                git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

class View:
    def __init__(self,size,initial=None):
        assert type(size) is int and 0<=size<=WORKSPACE
        self.size=size
        self.buffer=ctypes.create_string_buffer(size+2*len(GUARD))
        self.address=ctypes.addressof(self.buffer)+len(GUARD)
        ctypes.memmove(self.address-len(GUARD),GUARD,len(GUARD))
        ctypes.memmove(self.address+size,GUARD,len(GUARD))
        if initial is not None:
            assert len(initial)==size
            ctypes.memmove(self.address,initial,size)
    def bytes(self):
        return ctypes.string_at(self.address,self.size)
    def checked(self):
        assert ctypes.string_at(self.address-len(GUARD),len(GUARD))==GUARD
        assert ctypes.string_at(self.address+self.size,len(GUARD))==GUARD

def executable_mapping(address,size):
    rows=[]
    for line in Path('/proc/self/maps').read_text().splitlines():
        fields=line.split(None,5)
        start,end=(int(x,16) for x in fields[0].split('-'))
        if start<=address and address+size<=end:
            assert 'x' in fields[1] and 'w' not in fields[1]
            rows.append(dict(start=start,end=end,permissions=fields[1],offset=fields[2],device=fields[3],inode=fields[4],name=fields[5] if len(fields)==6 else ''))
    assert len(rows)==1
    return rows[0]

def main():
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    report=json.loads((BASE/'build/build.json').read_bytes())
    assert report['status']=='BUILT_NOT_YET_REPLAYED'
    flat_path=BASE/'build/resolution-flat.image.bin'
    shared_path=BASE/'build/resolution.so'
    flat=flat_path.read_bytes()
    shared=shared_path.read_bytes()
    assert pin(flat)==report['artifacts'][flat_path.name]
    assert pin(shared)==report['artifacts'][shared_path.name]
    raw=CASES.read_bytes()
    assert pin(raw)==dict(bytes=987481,git_blob='7146ce0b14c1eef2b4b3caa6d3b39a9340d034a4',sha256='13b1ea24af2b36edd755b73ee1f1180c33ac192001c9f1b0095daf64cb0cb8ef')
    suite=json.loads(raw)
    assert suite['tests']==9 and suite['errors']==suite['failures']==suite['skipped']==0
    assert len(suite['cases'])==1062
    image=NativeHiaJsonImage(flat,hashlib.sha256(flat).hexdigest())
    library=ctypes.CDLL(str(shared_path))
    linked=library.f0
    linked.argtypes=[ctypes.c_void_p,ctypes.c_uint64]*3
    linked.restype=ctypes.c_uint64
    shared_address=ctypes.cast(linked,ctypes.c_void_p).value
    engines=[('flat',image._entry,image._image_address),('linked-ELF',linked,shared_address)]
    observed=[]
    loaded=[]
    started=time.monotonic_ns()
    output=BASE/'replay'
    output.mkdir(mode=0o700)
    with (output/'observations.ndjson').open('x') as stream:
        for label,entry,address in engines:
            before=ctypes.string_at(address,len(flat))
            assert before==flat
            mapping=executable_mapping(address,len(flat))
            workspace=View(WORKSPACE)
            engine_started=time.monotonic_ns()
            for index,row in enumerate(suite['cases']):
                assert row['ordinal']==index
                wire=base64.b64decode(row['request_base64'],validate=True)
                expected=base64.b64decode(row['reply_base64'],validate=True)
                assert len(wire)==row['request_bytes'] and hashlib.sha256(wire).hexdigest()==row['request_sha256']
                assert len(expected)==row['output_bytes'] and hashlib.sha256(expected).hexdigest()==row['reply_sha256']
                source=View(len(wire),wire)
                reply=View(row['output_bytes'],b'\xa5'*row['output_bytes'])
                work=workspace if row['workspace_bytes']==WORKSPACE else View(row['workspace_bytes'])
                returned=entry(source.address,source.size,reply.address,reply.size,work.address,work.size)
                actual=reply.bytes()
                source.checked();reply.checked();work.checked()
                assert source.bytes()==wire
                record=dict(engine=label,ordinal=index,test=row['test'],request_sha256=row['request_sha256'],
                            output_bytes=reply.size,workspace_bytes=work.size,returned_u64=returned,
                            reply_base64=base64.b64encode(actual).decode(),reply_pin=pin(actual),
                            source_unchanged=True,all_three_view_canaries_unchanged=True,
                            matches_source_policy=(returned==row['return'] and actual==expected))
                stream.write(json.dumps(record,sort_keys=True,separators=(',',':'))+'\n')
                stream.flush()
                assert record['matches_source_policy'],(label,index,record,row)
            after=ctypes.string_at(address,len(flat))
            assert after==before==flat
            loaded.append(dict(engine=label,address=address,mapping_before=mapping,
                               mapping_after=executable_mapping(address,len(flat)),loaded_code_pin=pin(before),
                               loaded_code_before_after_equal=True,whole_loaded_text_equals_flat=True,
                               cases=1062,elapsed_ns=time.monotonic_ns()-engine_started))
    assert CASES.read_bytes()==raw and flat_path.read_bytes()==flat and shared_path.read_bytes()==shared
    observations=(output/'observations.ndjson').read_bytes()
    assert len(observations.splitlines())==2124
    result=dict(schema='hepta.resolution-kernel.native-replay.v1',status='PASS',
                source_policy_cases=pin(raw),source_policy_tests=9,source_policy_case_count=1062,
                native_call_count=2124,engines=loaded,flat_image=pin(flat),shared_image=pin(shared),
                observations=pin(observations),elapsed_ns=time.monotonic_ns()-started,
                complete_requests_and_replies_compared=True,ordinary_three_view_SysV_ABI=True,
                source_and_image_inputs_unchanged=True,parser_native_refinement_proved=False,installed_qualified=False)
    with (output/'report.json').open('x') as stream:
        stream.write(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print(json.dumps(dict(status='PASS',calls=2124,report=pin((output/'report.json').read_bytes()),observations=pin(observations))),flush=True)

if __name__=='__main__':
    main()
