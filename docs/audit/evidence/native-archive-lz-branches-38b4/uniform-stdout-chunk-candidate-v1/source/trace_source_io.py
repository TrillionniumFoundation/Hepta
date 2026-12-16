"""Pure data traces of exact author functions at the read/count/commit boundary.

The only bridge supplies typed u64 arithmetic and in-memory pread outcomes.
It performs no syscall, native callback, codec, SHA or installed entry call.
Phase 1104 is entered with an explicitly admitted raw-frame byte length after
the selected raw prefix has been fully compared. No codec qualification is
claimed by this source control.
"""
from pathlib import Path
import ast,hashlib,json,struct,time
R=Path(__file__).resolve().parent
MASK=(1<<64)-1
class U(int):
    def __new__(cls,x):return int.__new__(cls,int(x)&MASK)
    def __add__(a,b):return U(int(a)+int(b))
    __radd__=__add__
    def __sub__(a,b):return U(int(a)-int(b))
    def __rsub__(a,b):return U(int(b)-int(a))
    def __mul__(a,b):return U(int(a)*int(b))
    __rmul__=__mul__
    def __xor__(a,b):return U(int(a)^int(b))
    __rxor__=__xor__
    def __and__(a,b):return U(int(a)&int(b))
    __rand__=__and__
    def __or__(a,b):return U(int(a)|int(b))
    __ror__=__or__
    def __rshift__(a,b):return U(int(a)>>int(b))
    def __lshift__(a,b):return U(int(a)<<int(b))
def pin(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())
def load(w,a):assert 0<=a<=len(w)-8;return U(struct.unpack_from('<Q',w,a)[0])
def put(w,a,v):assert 0<=a<=len(w)-8;struct.pack_into('<Q',w,a,int(v)&MASK);return U(0)
def byte(w,a):assert 0<=a<len(w);return U(w[a])
def store(w,a,v):assert 0<=a<len(w);w[a]=int(v)&255;return U(0)
def move(w,to,source,size):
    assert 0<=to<=len(w) and 0<=source<=len(w) and 0<=size<=min(len(w)-to,len(w)-source)
    w[to:to+size]=bytes(w[source:source+size]);return U(0)
NAMES={'archive_step','archive_count','raw_index_enabled','reading','transfer','failed','finish','call','resume','chunk_fingerprint','copyw','result_partition','complete_stdout_word_run'}
def environment(source):
    env=dict(mutbuf=bytearray,readbuf=bytes,u64=U,u32=U,length=len,minimum=min,word_load=load,word_store=put,put=put,byte=byte,store=store,move_within=move)
    functions=[n for n in ast.parse(source).body if n.name in NAMES]
    exec(compile(ast.Module(body=functions,type_ignores=[]),'unchanged-complete-author-functions','exec'),env)
    return env,{n.name:pin(ast.get_source_segment(source,n).encode()) for n in functions}
def run(env,data,profile,io,failure=None):
    w=bytearray(4194304);o=bytearray(128);s=bytes(128);origin=0 if profile!='memory' else 2000000
    if profile=='result':
        w[62064:62128]=data[:64];assert env['result_partition'](w,U(len(data)))==1
    else:put(w,1501200,0)
    if profile=='memory':w[origin:origin+len(data)]=data
    put(w,1500256,0 if profile=='memory' else 9);put(w,1500264,origin);put(w,1500272,len(data));put(w,1500280,12345)
    parts=[];calls=[];chunks=[];terminal=None;retry_checks=0
    while load(w,1500272):
        start=int(load(w,1500264));position=start-origin;before_count=int(load(w,1500272))
        code=env['archive_step'](s,o,w,U(1100),U(0));prefetch=int(load(w,1500288));first=len(calls)
        while code==1:
            wire=tuple(int(load(o,8*i)) for i in range(8))
            if wire[0]==60:
                terminal=wire[1];break
            assert wire[0]==17 and wire[1]==9 and wire[7]==12
            buffer,count,offset=wire[2:5];assert count>0 and 0<=offset<=len(data) and count<=len(data)-offset
            prior=(buffer,count,offset)
            if failure=='oversized':reply=count+1
            elif failure in ('error','eof') and offset>=20000:reply=MASK-4 if failure=='error' else 0
            elif io=='short_eintr' and len(calls)%11==0:reply=MASK-3
            else:
                reply=min(count,8191) if io=='short_eintr' else count
                if failure in ('error','eof'):reply=min(reply,20000-offset)
                if len(calls)==1 and io=='short_eintr':reply=min(reply,1)
                assert reply>0;w[buffer:buffer+reply]=data[offset:offset+reply]
            calls.append(dict(pread=wire,result=reply));assert len(calls)<10000
            code=env['transfer'](s,o,w,U(201),U(reply))
            if reply==MASK-3:
                assert code==1 and tuple(int(load(o,8*i)) for i in range(8))==wire
                assert tuple(int(load(w,a)) for a in (816,824,832))==prior;retry_checks+=1
        if terminal is not None:break
        assert code==4 and load(w,0)==1101
        code=env['archive_step'](s,o,w,U(1101),U(0));assert code==4 and load(w,0)==1140
        count=int(load(w,1500288));raw=bytes(w[700000:700000+count])
        assert 0<count<=prefetch and raw==data[position:position+count]
        parts.append(raw)
        # An admitted raw frame is 32 + count bytes; the encoder itself is not called.
        put(w,1501104,0);put(w,1500296,32+count)
        code=env['archive_step'](s,o,w,U(1104),U(0));assert code==4 and load(w,0)==1100
        assert load(w,1500264)==start+count and load(w,1500272)==before_count-count
        chunks.append(dict(source_offset=position,prefetched=prefetch,consumed=count,selected=pin(raw),read_calls=len(calls)-first,result_region_index=int(load(w,1501208))))
    consumed=b''.join(parts);assert consumed==data[:len(consumed)]
    if terminal is None:
        assert consumed==data and load(w,1500240)==len(data)
        assert env['archive_step'](s,o,w,U(1100),U(0))==4 and load(w,0)==12345
    else:assert terminal==74
    return dict(profile=profile,io=io,injected_data_failure=failure,input=pin(data),success=terminal is None,terminal_exit=terminal,
        consumed_prefix=pin(consumed),whole_consumed_prefix_full_bytes_equal=True,whole_input_consumed=consumed==data,
        final_offset=int(load(w,1500264))-origin,remaining=int(load(w,1500272)),wide_consumed_chunks=sum(c['consumed']==65504 for c in chunks),
        eintr_retry_requests_unchanged=retry_checks,chunks=chunks,pread_calls=calls)
def main():
    started=time.monotonic();assert isinstance(1^U(2),U) and U(MASK)+1==0 and U(0)-1==MASK
    old=(R.parent/'original-policy.py.txt').read_text();new=(R/'candidate-policy.py.txt').read_text()
    oe,opins=environment(old);ne,npins=environment(new)
    common=set(opins)&set(npins)-{'archive_step','archive_count','raw_index_enabled'}
    assert all(opins[n]==npins[n] for n in common)
    actual=(R.parent/'journal-pair/inputs/sample-result.bin').read_bytes();hia=(R.parent/'original.hepta').read_bytes()
    rr=struct.unpack_from('<8Q',actual);receipt=actual[64:64+rr[3]];request=actual[-rr[6]:]
    cases=[('actual-result-full',actual,'result','full',None),('actual-result-short-eintr',actual,'result','short_eintr',None),
        ('generic-HIA-file',hia,'generic','full',None),('generic-HIA-short',hia,'generic','short_eintr',None),('generic-HIA-memory',hia,'memory','full',None)]
    for n in (16383,16384,16385,65503,65504,65505,65511,131008):
        value=(b'\xa5'*n);payload=b'HIAQRR01'+struct.pack('<7Q',len(value),0,128,0,0,len(request),0)+receipt+value+request
        cases.append(('uniform-size-'+str(n),payload,'result','short_eintr',None))
    value=bytearray(131008);value[111]=1
    payload=b'HIAQRR01'+struct.pack('<7Q',len(value),0,128,0,0,len(request),0)+receipt+bytes(value)+request
    cases.append(('unsampled-byte-diff',payload,'result','full',None))
    for failure in ('error','eof','oversized'):cases.append(('prefetch-'+failure,actual,'result','full',failure))
    results=[]
    for label,data,profile,io,failure in cases:
        pair=[run(e,data,profile,io,failure) for e in (oe,ne)]
        if failure is None:
            assert pair[0]['whole_input_consumed'] and pair[1]['whole_input_consumed'] and pair[0]['consumed_prefix']==pair[1]['consumed_prefix']
            if profile!='result':assert pair[0]['chunks']==pair[1]['chunks'] and pair[0]['pread_calls']==pair[1]['pread_calls']
        else:assert pair[0]['terminal_exit']==pair[1]['terminal_exit']==74
        results.append(dict(label=label,original=pair[0],candidate=pair[1]))
    result=dict(schema='hepta.private-uniform-stdout-source-byte-traces.v1',status='EXACT_SOURCE_READ_COUNT_COMMIT_DATA_CONTROLS_PASS',native_calls=0,syscalls=0,native_callbacks=0,
        original_source=pin(old.encode()),candidate_source=pin(new.encode()),executed_source_functions_original=opins,executed_source_functions_candidate=npins,
        original_read_transfer_finish_call_resume_complete_bytes_unchanged=True,typed_u64_modular_bridge=True,case_count=len(results),cases=results,
        actual_source_sample_full_bytes=pin(actual),all_successful_consumed_streams_full_bytes_equal=True,all_generic_file_memory_read_and_commit_traces_exact_equal=True,
        failure_codes_preserved=True,failure_partial_journal_equivalence_claimed=False,
        failure_limitation='A failing wider pre-read can reject before the old 16384 first chunk would commit. Both paths retain exit 74; their failed partial journals need not be identical. No success or cold qualification is granted to either failure.',
        scope='Exact full original functions at phases 1100,201,1101,1104. Phase1104 is modeled with an admitted raw-frame length; encoding/SHA/caches/native execution are outside this data control.',
        whole_cold_qualified=False,performance_claimed=False,seconds=time.monotonic()-started)
    raw=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
    with (R/'SOURCE_IO_TRACES.json').open('xb') as f:f.write(raw)
    print(json.dumps(dict(status=result['status'],result=pin(raw),cases=len(results),seconds=result['seconds'],summary=[dict(label=r['label'],old_wide=r['original']['wide_consumed_chunks'],new_wide=r['candidate']['wide_consumed_chunks'],old_consumed=r['original']['consumed_prefix']['bytes'],new_consumed=r['candidate']['consumed_prefix']['bytes'],old_status=r['original']['terminal_exit'],new_status=r['candidate']['terminal_exit']) for r in results])))
if __name__=='__main__':main()
