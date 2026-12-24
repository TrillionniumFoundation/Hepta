"""Developer-only differential proof of explicit HIALIN01; no product selection."""
from contextlib import redirect_stdout
from hashlib import sha256
import argparse, io, json, os, random, struct, subprocess, sys
from pathlib import Path
from hepta.hia_agent_assembly import diagnose_assembly
from hepta.hia_diagnostics import _line_span
from hepta import cli
from tests.test_hia_rejection_diagnostics import invalid_scalar_source
from tools import hia_selfhost_native_observer as q

MAGIC=b'HIALIN01'
FRAME=struct.Struct('<8s3Q')
RESPONSE=struct.Struct('<5Q')
MAX_SOURCE=1048576-FRAME.size

def digest(data):return sha256(data).hexdigest()

def frame(raw,line):return FRAME.pack(MAGIC,line,len(raw),0)+raw

def output_for(raw,line):
    span=_line_span(raw,line)
    if span is None:return RESPONSE.pack(0,0,0,0,0)
    assert span['kind']=='source_line' and span['column']==1
    assert span['line']==span['end_line']==line
    return RESPONSE.pack(1,line,span['byte_start'],span['byte_end'],span['end_column'])

def admit(args):
    # Validate against the frozen admitted source, not a newer developer tree.
    command=[sys.executable,'-B','-c',
             'from pathlib import Path; from tools.build_hia_json_preflight import admit_cold_build;'
             'import sys,json,hashlib; s=admit_cold_build(Path(sys.argv[1]).read_bytes(),Path(sys.argv[2]).read_bytes());'
             'print(json.dumps({"source_files":len(s),"source_manifest_digest":hashlib.sha256(json.dumps(s,sort_keys=True,separators=(",",":")).encode()).hexdigest()}))',
             str(args.compiler),str(args.cold_report)]
    env=dict(os.environ);env['PYTHONPATH']=str(args.admission_root)
    result=subprocess.run(command,cwd=args.admission_root,env=env,capture_output=True,check=True)
    return json.loads(result.stdout)

def main():
    p=argparse.ArgumentParser()
    for name in ('compiler','cold-report','admission-root','observer','source','output'):
        p.add_argument('--'+name,type=lambda x:Path(x).resolve(),required=True)
    a=p.parse_args()
    admitted=admit(a)
    compiler=a.compiler.read_bytes();observer=a.observer.read_bytes();source=a.source.read_bytes()
    a.output.mkdir(parents=True,exist_ok=False)
    from tools import qualify_hia_selfhost as build
    build.NATIVE_OBSERVER=a.observer
    first,r1=build.compile_stage(a.output,'line-span-first',a.compiler,source)
    second,r2=build.compile_stage(a.output,'line-span-second',a.compiler,source,workspace_fill=255)
    image=first.read_bytes();assert image==second.read_bytes()
    records=[]
    def observe(name,request,expected,returned=40,cap=56,ws=64,fill=91):
        # Full output and workspace capture, independent source and canaries.
        payload=q.frame(image,request,cap,ws,fill)
        result=q.execute(observer,payload,cwd=a.output)
        assert result.returncode==0 and result.stderr==b'',(name,result.returncode,result.stderr)
        raw=result.stdout
        assert raw[:8]==b'HIAOBR02' and len(raw)==24+len(request)+cap+ws,name
        value,elapsed=struct.unpack_from('<2Q',raw,8)
        assert value==returned,(name,value,returned)
        assert raw[24:24+len(request)]==request,name
        out=raw[24+len(request):24+len(request)+cap]
        workspace=raw[24+len(request)+cap:]
        assert out==expected+b'\xa5'*(cap-len(expected)),(name,out.hex(),expected.hex())
        assert workspace==bytes([fill])*ws,name
        records.append({'case':name,'request_bytes':len(request),'request_sha256':digest(request),
                        'return_u64':value,'output_bytes':len(out),'output_sha256':digest(out),
                        'workspace_bytes':ws,'workspace_sha256':digest(workspace),'elapsed_ns':elapsed})
        return out
    def check(name,raw,line):
        return observe(name,frame(raw,line),output_for(raw,line))
    samples=[
      b'',b'\n',b'\r',b'\r\n',b'\r\r\n',b'a\rb\rc',b'a\r\nb\nc\r',
      b'\x00\x7f\r\t',b'\xff\nA\r\n\xff',b'A\n\xff\nB',b'\xf5\n\r\n',
      '\u0080\u07ff\u0800\ud7ff\ue000\uffff\U00010000\U0010ffff'.encode(),
      'aé😀\t\u2028\u2029\u0085\r\n汉字\r'.encode(),
      b'\xc0\xaf',b'\xc1\xbf',b'\x80',b'\xbf',b'\xc2',b'\xc2A',
      b'\xe0\x9f\xbf',b'\xe0\xa0\x80',b'\xed\xa0\x80',b'\xed\x9f\xbf',
      b'\xef\xbf\xbf',b'\xe2\x82',b'\xe2\x82\nA',b'\xf0\x8f\xbf\xbf',
      b'\xf0\x90\x80\x80',b'\xf4\x8f\xbf\xbf',b'\xf4\x90\x80\x80',
      b'\xf5\x80\x80\x80',b'\xf0\x80\x80\x80',b'\xf0\x90\x80',b'\xff\xfe']
    for i,raw in enumerate(samples):
        for line in range(1,raw.count(b'\n')+3):check(f'boundary-{i}-{line}',raw,line)
    rng=random.Random(1980)
    for i in range(96):
        # Mixed malformed bytes, Unicode scalars (no surrogates), LF/CR
        # and empty rows. Some selected lines valid despite other invalid rows.
        rows=[]
        for j in range(rng.randrange(1,8)):
            tags=rng.randrange(4)
            if tags==0:row=rng.randbytes(rng.randrange(0,36))
            else:
                scalars=[rng.choice((rng.randrange(128),rng.randrange(128,0xd800),rng.randrange(0xe000,0x110000))) for _ in range(rng.randrange(0,17))]
                row=''.join(chr(c) for c in scalars).encode()
            rows.append(row+rng.choice((b'',b'\r',b'\r\r')))
        raw=b'\n'.join(rows);line=rng.randrange(1,raw.count(b'\n')+3)
        check(f'random-{i}',raw,line)
    for name,raw,line in [
        ('max-single',b'z'*MAX_SOURCE,1),
        ('max-empty-final',b'\n'*MAX_SOURCE,MAX_SOURCE+1),
        ('maximum-line-id',b'x\ny',(1<<64)-1),
        ('exact-limit-mixed',b'\xff'+b'\n'+b'A'*(MAX_SOURCE-3)+b'\n',2)]:
        check(name,raw,line)
    valid=frame(b'abc',1)
    for name,req in [
        ('short-header',valid[:31]),('bad-magic',b'BROKEN!!'+valid[8:]),
        ('reserved-word',valid[:24]+struct.pack('<Q',1)+valid[32:]),
        ('zero-line',frame(b'abc',0)),('declared-wrong-small',FRAME.pack(MAGIC,1,2,0)+b'abc'),
        ('declared-wrong-large',FRAME.pack(MAGIC,1,4,0)+b'abc'),
        ('declared-overflow',FRAME.pack(MAGIC,1,(1<<64)-1,0)+b'abc')]:
        observe(name,req,b'',4294967295)
    for capacity in (0,1,39):observe(f'insufficient-capacity-{capacity}',valid,b'',4294967294,cap=capacity)
    observe('exact-capacity',valid,output_for(b'abc',1),cap=40,ws=0)
    # A distinctive nonuniform preimage also catches blanket clearing before
    # malformed-frame validation. The retained shared fd independently observes
    # bytes, even if the native invocation had faulted.
    for name,req,cap,returned in [
        ('custom-malformed',valid[:31],48,4294967295),
        ('custom-capacity',valid,39,4294967294)]:
        initial=bytes((i*73+29)%256 for i in range(cap))
        with q.shared_output(initial,True) as fd:
            packet=q.frame(image,req,cap,37,137,fd)
            res=q.execute(observer,packet,cwd=a.output,output_fd=fd)
            raw=res.stdout
            assert res.returncode==0 and res.stderr==b'' and raw[:8]==b'HIAOBR02'
            assert len(raw)==24+len(req)+cap+37
            value,elapsed=struct.unpack_from('<2Q',raw,8)
            assert value==returned and raw[24:24+len(req)]==req
            assert raw[24+len(req):24+len(req)+cap]==q.read_capture(fd,cap)==initial
            assert raw[24+len(req)+cap:]==bytes([137])*37
            records.append({'case':name,'request_bytes':len(req),'request_sha256':digest(req),
                            'return_u64':value,'output_bytes':cap,'output_sha256':digest(initial),
                            'workspace_bytes':37,'workspace_sha256':digest(bytes([137])*37),
                            'elapsed_ns':elapsed,'independent_shared_output_equal':True})
    # Original SDK/CLI diagnostics remain the oracle: only its actual known-line
    # fallback is compared, never make a refused fixture executable.
    actual=[]
    for version in (1,2):
        prefix=f'hia-asm.v{version} hepta.hia.program.v9 failed\r\n'.encode()
        for i,suffix in enumerate((b'\x00',b'\xff',b'# '+b'z'*16384,b'ret(\ranswer)\r\n',b'ret(answer)\r\r\n')):
            actual.append((f'legacy-{version}-{i}',prefix+suffix))
        actual.append((f'actual-syntax-{version}',invalid_scalar_source(version,syntax=True)[0]))
    actual.append(('actual-eof',b'hia-asm.v1 hepta.hia.program.v9 failed\r\nfn calculate(x:u8) -> (u8) effects() entry(start)\r\nblock start(x:u8)\r\nret(x)\r\n'))
    diagnostics=[]
    for name,raw in actual:
        path=a.output/(name+'.hia');path.write_bytes(raw)
        outcome=diagnose_assembly(raw,source_name=str(path));assert outcome['accepted'] is False
        diagnostic=outcome['diagnostic'];line=diagnostic['line'];span=diagnostic['span']
        assert diagnostic['source_sha256']==digest(raw)
        if type(line) is int:
            assert span==_line_span(raw,line)
            check(name,raw,line)
        else:assert span is None
        for action in ('check-assembly','import-assembly','verify','build'):
            arguments=[action,str(path)]
            never=a.output/(name+'.never.o')
            if action=='build':arguments+=['--output',str(never)]
            out=io.StringIO()
            with redirect_stdout(out):code=cli._reference_hia_main(arguments)
            doc=json.loads(out.getvalue())
            assert code==(1 if action=='check-assembly' else 2)
            assert (doc['diagnostic'] if action=='check-assembly' else doc['diagnostics'][0])==diagnostic
            assert not never.exists()
        diagnostics.append({'case':name,'source_sha256':digest(raw),'line':line,'span':span,'sdk_and_four_cli_refusals_equal':True,'native_line_compared':type(line) is int})
    assert a.compiler.read_bytes()==compiler and a.observer.read_bytes()==observer and a.source.read_bytes()==source
    report={'schema':'hepta.hia.source-line-span-developer-proof.v1','status':'PASS','source_sha256':digest(source),'compiler_sha256':digest(compiler),'cold_report_sha256':digest(a.cold_report.read_bytes()),'observer_sha256':digest(observer),'candidate_sha256':digest(image),'candidate_bytes':len(image),'admitted_frozen_compiler':admitted,'two_native_compiles_same':True,'native_cases':records,'assembly_diagnostics':diagnostics,'runtime_selection_changed':False,'admission_authority':False,'whole_stack_rewritten_in_hia':False}
    (a.output/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    print(json.dumps({'status':'PASS','native_cases':len(records),'actual_sdk_cli_refusals':len(diagnostics),'candidate_sha256':digest(image)}))
if __name__=='__main__':main()
