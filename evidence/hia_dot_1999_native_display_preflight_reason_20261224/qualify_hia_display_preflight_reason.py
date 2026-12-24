"""Future actual native display-only preflight reason proof; no selection."""
from pathlib import Path
from hashlib import sha256
import argparse,json,os,struct,subprocess,sys
from hepta.hia_agent_assembly import _source,HIAAssemblyRejected,diagnose_assembly
from hepta.hia_diagnostics import _line_span
from tools import hia_selfhost_native_observer as q
from preflight_reason_cases import cases

MAX_SOURCE=1<<20
RESULT=struct.Struct('<5Q')
REASONS={
    'source is not valid UTF-8':1,
    'unsupported control character or byte-order mark':2,
    'source exceeds line budget':3,
    'line exceeds byte budget':4,
    'carriage return must be part of CRLF':5}
def digest(data):return sha256(data).hexdigest()

def oracle(raw):
    try:_source(raw)
    except HIAAssemblyRejected as error:
        message=str(error).removeprefix(error.code+': ')
        line=error.line
        if line is not None:message=message.removeprefix(f'line {line}: ')
        reason=REASONS[message]
        assert error.code==('E_HIA_ASSEMBLY_LIMIT' if reason in (3,4) else 'E_HIA_ASSEMBLY')
        assert (line is None)==(reason in (1,2,3))
        span=_line_span(raw,line)
        if span is None:
            assert line is None
            return RESULT.pack(reason,0,0,0,0),{'reason':reason,'message':str(error),'code':error.code,'line':line,'span':None}
        return RESULT.pack(reason,line,span['byte_start'],span['byte_end'],span['end_column']),{'reason':reason,'message':str(error),'code':error.code,'line':line,'span':span}
    return RESULT.pack(0,0,0,0,0),{'reason':0,'preflight_reason_unknown':True}

def admit(a):
    code='from pathlib import Path; from tools.build_hia_json_preflight import admit_cold_build; import hashlib,json,sys; sources=admit_cold_build(Path(sys.argv[1]).read_bytes(),Path(sys.argv[2]).read_bytes());print(json.dumps({"source_files":len(sources),"source_manifest_digest":hashlib.sha256(json.dumps(sources,sort_keys=True,separators=(",",":")).encode()).hexdigest()}))'
    result=subprocess.run([sys.executable,'-B','-c',code,str(a.compiler),str(a.cold_report)],cwd=a.admission_root,env={**os.environ,'PYTHONPATH':str(a.admission_root)},capture_output=True,check=True)
    return json.loads(result.stdout)

def main():
    parser=argparse.ArgumentParser()
    for name in ('compiler','cold-report','admission-root','observer','source','fixtures','output'):
        parser.add_argument('--'+name,type=lambda p:Path(p).resolve(),required=True)
    a=parser.parse_args()
    admitted=admit(a)
    compiler=a.compiler.read_bytes();observer=a.observer.read_bytes();source=a.source.read_bytes()
    a.output.mkdir(exist_ok=False)
    from tools import qualify_hia_selfhost as build
    build.NATIVE_OBSERVER=a.observer
    p1,r1=build.compile_stage(a.output,'preflight-reason-first',a.compiler,source)
    p2,r2=build.compile_stage(a.output,'preflight-reason-second',a.compiler,source,workspace_fill=255)
    image=p1.read_bytes();assert image==p2.read_bytes()
    records=[];actual=[]
    def observe(name,raw,result,expected,cap=72,ws=64,fill=194):
        packet=q.frame(image,raw,cap,ws,fill)
        proc=q.execute(observer,packet,cwd=a.output)
        assert proc.returncode==0 and proc.stderr==b'',name
        wire=proc.stdout
        assert wire[:8]==b'HIAOBR02' and len(wire)==24+len(raw)+cap+ws
        value,elapsed=struct.unpack_from('<2Q',wire,8)
        assert value==result and wire[24:24+len(raw)]==raw,name
        out=wire[24+len(raw):24+len(raw)+cap];work=wire[24+len(raw)+cap:]
        assert out==expected+b'\xa5'*(cap-len(expected)) and work==bytes([fill])*ws,name
        return {'case':name,'input_bytes':len(raw),'input_sha256':digest(raw),'return_u64':value,'output_sha256':digest(out),'workspace_sha256':digest(work),'elapsed_ns':elapsed}
    for name,raw in cases(a.fixtures):
        assert type(raw) is bytes and len(raw)<=MAX_SOURCE
        expected,reason=oracle(raw)
        result=observe(name,raw,40,expected)
        records.append({**result,'oracle':reason})
        if name.startswith('actual-'):
            document=diagnose_assembly(raw,source_name=name+'.hia')
            assert document['accepted'] is False
            diagnostic=document['diagnostic']
            if reason['reason']!=0:
                for key in ('message','code','line','span'):
                    assert diagnostic[key]==reason[key],(name,key,diagnostic,reason)
            actual.append({'case':name,'ordinary_refusal_preserved':True,'preflight_reason':reason['reason'],'diagnostic':diagnostic})
    for cap in (0,1,39):
        records.append(observe('capacity-'+str(cap),b'\xff',0xfffffffe,b'',cap=cap))
    records.append(observe('exact-capacity',b'\xff',40,oracle(b'\xff')[0],cap=40,ws=0))
    for name,raw,cap in [('nonuniform-capacity',b'\xff',39),('nonuniform-empty',b'',1)]:
        initial=bytes((i*73+29)%256 for i in range(cap))
        with q.shared_output(initial,True) as fd:
            packet=q.frame(image,raw,cap,47,79,fd)
            proc=q.execute(observer,packet,cwd=a.output,output_fd=fd)
            wire=proc.stdout
            assert proc.returncode==0 and proc.stderr==b'' and wire[:8]==b'HIAOBR02'
            value,elapsed=struct.unpack_from('<2Q',wire,8)
            assert value==0xfffffffe and len(wire)==24+len(raw)+cap+47
            assert wire[24:24+len(raw)]==raw
            assert wire[24+len(raw):24+len(raw)+cap]==q.read_capture(fd,cap)==initial
            assert wire[24+len(raw)+cap:]==bytes([79])*47
            records.append({'case':name,'input_bytes':len(raw),'input_sha256':digest(raw),'return_u64':value,'output_sha256':digest(initial),'workspace_sha256':digest(bytes([79])*47),'elapsed_ns':elapsed,'nonuniform_capture_equal':True})
    assert a.compiler.read_bytes()==compiler and a.observer.read_bytes()==observer and a.source.read_bytes()==source
    result={'schema':'hepta.hia.display-preflight-reason-developer-proof.v1','status':'PASS','source_sha256':digest(source),'candidate_sha256':digest(image),'candidate_bytes':len(image),'compiler_sha256':digest(compiler),'observer_sha256':digest(observer),'cold_report_sha256':digest(a.cold_report.read_bytes()),'frozen_admitted_source':admitted,'two_native_compiles_same':True,'native_cases':records,'actual_original_refusals':actual,'unknown_reason_is_not_acceptance':True,'runtime_selection_changed':False,'admission_authority':False}
    (a.output/'REPORT.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print(json.dumps({'status':'PASS','native_cases':len(records),'actual_original_refusals':len(actual),'candidate_sha256':digest(image)}))
if __name__=='__main__':main()
