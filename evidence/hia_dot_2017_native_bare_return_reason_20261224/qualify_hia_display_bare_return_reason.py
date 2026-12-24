"""Future actual source-only grammar display proof (no default/admission route)."""
from pathlib import Path
from hashlib import sha256
import argparse,json,os,struct,subprocess,sys
from hepta.hia_agent_assembly import _source,_parse_assembly_document,HIAAssemblyRejected
from hepta.hia_diagnostics import _line_span
from tools import hia_selfhost_native_observer as q
from bare_return_reason_cases import cases

RESULT=struct.Struct('<5Q')
TARGET='expected typed instruction or explicit terminator'
def digest(b):return sha256(b).hexdigest()
def req(x,m):
    if not x:raise AssertionError(m)
def oracle(raw):
    try:_source(raw)
    except HIAAssemblyRejected as error:
        return {'lexical_preflight_passed':False,'code':error.code,'message':str(error),'line':error.line,'span':_line_span(raw,error.line),'grammar_parsed':False}
    try:_parse_assembly_document(raw)
    except HIAAssemblyRejected as error:
        return {'lexical_preflight_passed':True,'code':error.code,'message':str(error),'line':error.line,'span':_line_span(raw,error.line),'grammar_parsed':False}
    return {'lexical_preflight_passed':True,'grammar_parsed':True,'code':None,'message':None,'line':None,'span':None}
def expected_positive(o):
    line=o['line'];span=o['span']
    req(o['lexical_preflight_passed'] and not o['grammar_parsed'] and o['code']=='E_HIA_ASSEMBLY' and type(line) is int and span is not None
        and o['message']==f'E_HIA_ASSEMBLY: line {line}: {TARGET}','ordinary canonical prefix must reach exact grammar fallback')
    return RESULT.pack(6,line,span['byte_start'],span['byte_end'],span['end_column'])
def admitted(a):
    code='from pathlib import Path; from tools.build_hia_json_preflight import admit_cold_build; import sys,json,hashlib; d=admit_cold_build(Path(sys.argv[1]).read_bytes(),Path(sys.argv[2]).read_bytes()); print(json.dumps({"source_files":len(d),"source_manifest_digest":hashlib.sha256(json.dumps(d,sort_keys=True,separators=(",",":")).encode()).hexdigest()}))'
    result=subprocess.run([sys.executable,'-B','-c',code,str(a.compiler),str(a.cold_report)],cwd=a.admission_root,env={**os.environ,'PYTHONPATH':str(a.admission_root)},check=True,capture_output=True)
    return json.loads(result.stdout)
def diagnostic(row,key):
    out=json.loads(row[key][1])
    return out['diagnostic'] if row['action']=='check-assembly' else out['diagnostics'][0]
def main():
    parser=argparse.ArgumentParser()
    for key in ('compiler','cold-report','admission-root','observer','source','fixtures','prior-mapped-report','output'):
        parser.add_argument('--'+key,type=lambda x:Path(x).resolve(),required=True)
    a=parser.parse_args();proof=admitted(a)
    compiler=a.compiler.read_bytes();observer=a.observer.read_bytes();source=a.source.read_bytes()
    a.output.mkdir(exist_ok=False)
    from tools import qualify_hia_selfhost as build
    build.NATIVE_OBSERVER=a.observer
    p1,_=build.compile_stage(a.output,'bare-return-first',a.compiler,source)
    p2,_=build.compile_stage(a.output,'bare-return-second',a.compiler,source,workspace_fill=255)
    image=p1.read_bytes();req(image==p2.read_bytes(),'same two native compiles')
    records=[];positive_results={}
    def observe(name,raw,expected,code=40,cap=72,ws=64,fill=174):
        packet=q.frame(image,raw,cap,ws,fill);proc=q.execute(observer,packet,cwd=a.output)
        wire=proc.stdout
        req(proc.returncode==0 and proc.stderr==b'' and wire[:8]==b'HIAOBR02',name)
        req(len(wire)==24+len(raw)+cap+ws,name)
        value,elapsed=struct.unpack_from('<2Q',wire,8)
        req(value==code and wire[24:24+len(raw)]==raw,name)
        out=wire[24+len(raw):24+len(raw)+cap];work=wire[24+len(raw)+cap:]
        req(out==expected+b'\xa5'*(cap-len(expected)) and work==bytes([fill])*ws,name)
        return {'case':name,'input_bytes':len(raw),'input_sha256':digest(raw),'return_u64':value,
                'output_sha256':digest(out),'workspace_sha256':digest(work),'elapsed_ns':elapsed}
    for name,raw,positive in cases(a.fixtures):
        req(type(raw) is bytes and len(raw)<=1<<20,('bounded fixture',name))
        o=oracle(raw)
        expected=expected_positive(o) if positive else RESULT.pack(0,0,0,0,0)
        r=observe(name,raw,expected)
        records.append({**r,'native_reason':6 if positive else 0,'ordinary':o})
        if name in ('actual-syntax-1','actual-syntax-2'):
            positive_results[name]=(raw,o,expected)
    prior=json.loads(a.prior_mapped_report.read_bytes())
    residual=[r for r in prior['route_rows'] if r['route']=='mapped' and not r['ordinary_equals_projected']]
    req(len(residual)==12 and {r['case'] for r in residual}==set(positive_results),'exact prior mapped residual rows')
    joined=[]
    for row in residual:
        raw,o,wire=positive_results[row['case']]
        ordinary=diagnostic(row,'ordinary');upstream=diagnostic(row,'baseline');projected=diagnostic(row,'projected')
        req(upstream==projected,'existing lexical display retained unknown grammar')
        effects=row['effects']
        req(type(effects) is list and len(effects)==1
            and effects[0].get('status')=='unknown_grammar_retained'
            and effects[0].get('reason')==0 and effects[0].get('source_sha256')==digest(raw)
            and effects[0].get('original_error_unchanged') is True
            and row['native_calls']['reason']==1,'actual prior selected native lexical classifier reason0 required')
        req(upstream['code']=='E_HIA_ASSEMBLY' and upstream['phase']=='syntax'
            and upstream['message']==f"E_HIA_ASSEMBLY: line {o['line']}: native assembly syntax refused"
            and upstream['line']==o['line'] and upstream['source_sha256']==digest(raw)
            and upstream['source_bytes']==len(raw),'actual prior upstream refusal identity and line')
        req(ordinary['code']==o['code'] and ordinary['message']==o['message'] and ordinary['span']==o['span'],'ordinary exact prior row')
        projected=dict(upstream);projected['message']=o['message'];projected['line']=o['line'];projected['column']=1;projected['span']=o['span']
        req(projected==ordinary,'display-only projected record equals ordinary on exact existing actual rejected fixture')
        joined.append({'fixture':row['case'],'profile':row['profile'],'action':row['action'],'source_sha256':digest(raw),
            'original_upstream_code':upstream['code'],'original_upstream_line':upstream['line'],'original_error_message':upstream['message'],
            'native_reason_sha256':digest(wire),'display_projection_matches':True,'prior_actual_upstream_refusal_used':True,'prior_actual_native_lexical_reason':0})
    raw=positive_results['actual-syntax-1'][0]
    for cap in (0,1,39):records.append(observe('capacity-'+str(cap),raw,b'',0xfffffffe,cap=cap))
    records.append(observe('exact-capacity',raw,positive_results['actual-syntax-1'][2],cap=40,ws=0))
    initial=bytes((i*73+29)%256 for i in range(39))
    with q.shared_output(initial,True) as fd:
        packet=q.frame(image,raw,len(initial),51,79,fd)
        proc=q.execute(observer,packet,cwd=a.output,output_fd=fd);wire=proc.stdout
        req(proc.returncode==0 and proc.stderr==b'' and wire[:8]==b'HIAOBR02' and len(wire)==24+len(raw)+len(initial)+51,'nonuniform capacity frame')
        value,elapsed=struct.unpack_from('<2Q',wire,8)
        req(value==0xfffffffe and wire[24:24+len(raw)]==raw,'nonuniform raw preserved')
        req(wire[24+len(raw):24+len(raw)+len(initial)]==q.read_capture(fd,len(initial))==initial and wire[-51:]==bytes([79])*51,'nonuniform preimage preserved')
        records.append({'case':'nonuniform-capacity','input_sha256':digest(raw),'input_bytes':len(raw),'return_u64':value,
                        'output_sha256':digest(initial),'workspace_sha256':digest(bytes([79])*51),'elapsed_ns':elapsed})
    req(a.compiler.read_bytes()==compiler and a.observer.read_bytes()==observer and a.source.read_bytes()==source,'source/compiler/observer unchanged')
    report={'schema':'hepta.hia.display-bare-return-reason-developer-proof.v1','status':'PASS',
       'source_sha256':digest(source),'candidate_sha256':digest(image),'candidate_bytes':len(image),'compiler_sha256':digest(compiler),
       'cold_report_sha256':digest(a.cold_report.read_bytes()),'observer_sha256':digest(observer),'frozen_source_admission':proof,
       'prior_actual_mapped_report_sha256':digest(a.prior_mapped_report.read_bytes()),'two_native_compiles_same':True,
       'native_cases':records,'prior_actual_mapped_residual_display_joins':joined,
       'prior_actual_upstream_refusal_rerun_in_this_proof':False,'unknown_reason_is_not_acceptance':True,
       'ordinary_generic_grammar_parity_proved':False,'runtime_selection_changed':False,'admission_authority':False}
    (a.output/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    print(json.dumps({'status':'PASS','native_cases':len(records),'prior_actual_refusal_joins':len(joined),'candidate_sha256':digest(image),'positive_cases':sum(x.get('native_reason')==6 for x in records)}))
if __name__=='__main__':main()
