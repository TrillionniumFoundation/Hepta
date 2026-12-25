"""Exact native shared-domain line span / static packet filter proof."""
import argparse,ctypes,hashlib,json,random,struct
from pathlib import Path
from tools import qualify_hia_selfhost as build
from tools import qualify_hia_selfhost_cli as cli
from tools.build_hia_json_preflight import admit_cold_build
from hepta.hia_diagnostics import _line_span
from hepta.hia_json_preflight_native import NativeHiaJsonImage

H=lambda b:hashlib.sha256(b).hexdigest()
CAP=1<<20; HEADER=struct.Struct('<8s3Q');RESULT=struct.Struct('<5Q');RAW_CAP=CAP-HEADER.size
INVALID=0xffffffff;LIMIT=0xfffffffe
B3='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
COLD='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
OBSERVER='830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30'
LINE02='a3b2af3034338ec1e9fcd4d56ee623809baf22d393b4e58ae336569e67016790'
def req(x,msg):
    if not x:raise AssertionError(msg)
def oracle(raw,line):
    span=_line_span(raw,line)
    if span is None:return RESULT.pack(0,0,0,0,0)
    req(span['line']==span['end_line']==line and span['column']==1 and span['kind']=='source_line','original independent line fields')
    return RESULT.pack(1,line,span['byte_start'],span['byte_end'],span['end_column'])
def rx(img,data):
    req(ctypes.string_at(img._image_address,img._image_size)==data,'exact mapped image bytes')
    found=[]
    for row in Path('/proc/self/maps').read_text().splitlines():
        lo,hi=(int(v,16) for v in row.split()[0].split('-'))
        if lo<=img._image_address and img._image_address+img._image_size<=hi:found.append(row.split()[1])
    req(len(found)==1 and found[0].startswith('r-x'),'actual exact RX image mapping')
def native(img,raw,workspace,capacity,expected,returned,after_workspace):
    inp=ctypes.create_string_buffer(raw,max(1,len(raw)))
    work=ctypes.create_string_buffer(workspace,max(1,len(workspace)))
    pre=bytes((i*73+29)%256 for i in range(capacity))
    out=ctypes.create_string_buffer(pre,max(1,capacity))
    status=img._entry(inp,len(raw),out,capacity,work,len(workspace))
    result=out.raw[:capacity]
    req(status==returned and inp.raw[:len(raw)]==raw and work.raw[:len(workspace)]==after_workspace
        and result==expected+pre[len(expected):],('actual raw output/workspace/canary mismatch',status,returned))
    return {'return_u64':status,'input_sha256':H(raw),'input_bytes':len(raw),'output_sha256':H(result),'output capacity':capacity,
            'workspace_preimage_sha256':H(workspace),'workspace_after_sha256':H(after_workspace),'workspace_bytes':len(workspace)}
def main():
    p=argparse.ArgumentParser()
    for n in ('compiler','cold','observer','line02','flat-source','exec-source','fixtures','output'):
        p.add_argument('--'+n,type=lambda x:Path(x).resolve(),required=True)
    a=p.parse_args();a.output.mkdir();D=a.output
    for f,digest in [(a.compiler,B3),(a.cold,COLD),(a.observer,OBSERVER),(a.line02,LINE02)]:req(H(f.read_bytes())==digest,'exact admitted historical prerequisites')
    m=admit_cold_build(a.compiler.read_bytes(),a.cold.read_bytes());req(len(m)==5418,'historical complete source admission')
    build.NATIVE_OBSERVER=a.observer
    artifacts={}
    for label,path,ext in [('flat',a.flat_source,'.image.bin'),('exec',a.exec_source,'.elf')]:
        raw=path.read_bytes()
        f,_=build.compile_stage(D,'line03-'+label+'-first',a.compiler,raw,output_extension=ext)
        s,_=build.compile_stage(D,'line03-'+label+'-second',a.compiler,raw,workspace_fill=255,output_extension=ext)
        req(f.read_bytes()==s.read_bytes(),'two native compiles identical')
        artifacts[label]=f
    elf=artifacts['exec'];elf.chmod(0o700)
    eread=elf.read_bytes();inspection=cli.inspect_executable(eread)
    fraw=artifacts['flat'].read_bytes();prior_raw=a.line02.read_bytes()
    flat=NativeHiaJsonImage(fraw,H(fraw));prior=NativeHiaJsonImage(prior_raw,LINE02);rx(flat,fraw);rx(prior,prior_raw)
    prework=bytes((i*11+37)%256 for i in range(64))
    rows=[]
    def standalone(name,packet,expected,status,arguments=()):
        req(H(elf.read_bytes())==inspection['sha256'],'exact purpose-built diagnostic filter')
        receipt,output=cli.execute(D,'exec-'+name,elf,packet,empty_path=True,arguments=arguments)
        req(receipt['returncode']==status and receipt['cleanup']['complete'] and receipt['stderr_hex']=='' and output==expected,('actual static line filter',name,receipt['returncode'],status))
        req(receipt['status']==('OWNED_PROCESS_COMPLETED' if status==0 else 'QUALIFICATION_FAILED'),'owned process result')
        return receipt
    def check(name,raw,line):
        req(len(raw)<=RAW_CAP,'explicit shared packet cap')
        oldheader=HEADER.pack(b'HIALIN02',line,len(raw),0)
        header=HEADER.pack(b'HIALIN03',line,len(raw),0);packet=header+raw
        expected=oracle(raw,line)
        p= native(prior,raw,oldheader,56,expected,40,oldheader)
        f= native(flat,packet,prework,56,expected,40,header+prework[32:])
        e=standalone(name,packet,expected,0)
        rows.append({'case':name,'raw_sha256':H(raw),'raw_bytes':len(raw),'line':line,'shared_domain':True,
                     'expected_result_hex':expected.hex(),'prior_HIALIN02':p,'new_flat':f,'standalone':e})
    fixed=[b'',b'\n',b'\r',b'\r\n',b'\r\r\n',b'a\rb\rc',b'a\r\nb\nc\r',
           b'\x00\x7f\r\t',b'\xff\nA\r\n\xff',b'A\n\xff\nB',b'\xf5\n\r\n',
           '\u0080\u07ff\u0800\ud7ff\ue000\uffff\U00010000\U0010ffff'.encode(),
           'aé😀\t\u2028\u2029\u0085\r\n汉字\r'.encode(),
           b'\xc0\xaf',b'\xc1\xbf',b'\x80',b'\xbf',b'\xc2',b'\xc2A',
           b'\xe0\x9f\xbf',b'\xe0\xa0\x80',b'\xed\xa0\x80',b'\xed\x9f\xbf',
           b'\xef\xbf\xbf',b'\xe2\x82',b'\xe2\x82\nA',b'\xf0\x8f\xbf\xbf',
           b'\xf0\x90\x80\x80',b'\xf4\x8f\xbf\xbf',b'\xf4\x90\x80\x80',
           b'\xf5\x80\x80\x80',b'\xf0\x80\x80\x80',b'\xf0\x90\x80',b'\xff\xfe']
    for i,raw in enumerate(fixed):
        for line in range(1,raw.count(b'\n')+3):check(f'boundary-{i}-{line}',raw,line)
    rng=random.Random(1980)
    for i in range(96):
        parts=[]
        for _ in range(rng.randrange(1,8)):
            row=rng.randbytes(rng.randrange(0,36)) if rng.randrange(4)==0 else ''.join(chr(rng.choice((rng.randrange(128),rng.randrange(128,0xd800),rng.randrange(0xe000,0x110000)))) for _ in range(rng.randrange(0,17))).encode()
            parts.append(row+rng.choice((b'',b'\r',b'\r\r')))
        raw=b'\n'.join(parts);check(f'random-{i}',raw,rng.randrange(1,raw.count(b'\n')+3))
    for fixture in sorted(a.fixtures.glob('*.hia')):
        raw=fixture.read_bytes()
        for line in sorted({1,2,raw.count(b'\n')+1,raw.count(b'\n')+2}):
            check('actual-'+fixture.stem+'-'+str(line),raw,line)
    for name,raw,line in [
        ('rawcap-minus1',b'z'*(RAW_CAP-1),1),('rawcap-exact',b'z'*RAW_CAP,1),
        ('rawcap-empty-final',b'\n'*RAW_CAP,RAW_CAP+1),
        ('rawcap-mixed',b'\xff\n'+b'A'*(RAW_CAP-2),2),
        ('max-u64-line',b'x\ny',(1<<64)-1)]:
        check(name,raw,line)
    valid=HEADER.pack(b'HIALIN03',1,3,0)+b'abc'
    controls=[]
    for name,packet in [
        ('missing-header',b''),('short-header',valid[:31]),('wrong-magic',b'HIALIN02'+valid[8:]),
        ('nonzero-reserved',valid[:24]+struct.pack('<Q',1)+valid[32:]),
        ('zero-line',HEADER.pack(b'HIALIN03',0,3,0)+b'abc'),
        ('declared-short',HEADER.pack(b'HIALIN03',1,2,0)+b'abc'),
        ('declared-long',HEADER.pack(b'HIALIN03',1,4,0)+b'abc'),
        ('declared-u64-overflow',HEADER.pack(b'HIALIN03',1,(1<<64)-1,0)+b'abc')]:
        f=native(flat,packet,prework,56,b'',INVALID,prework);e=standalone(name,packet,b'',2)
        controls.append({'case':name,'new_flat':f,'standalone':e})
    for cap in (0,1,39):
        controls.append({'case':'flat-short-output-'+str(cap),'new_flat':native(flat,valid,prework,cap,b'',LIMIT,prework)})
    for n in (0,1,31):
        controls.append({'case':'flat-short-workspace-'+str(n),'new_flat':native(flat,valid,prework[:n],56,b'',INVALID,prework[:n])})
    h3=valid[:32]
    controls.append({'case':'flat-exact-output','new_flat':native(flat,valid,prework,40,oracle(b'abc',1),40,h3+prework[32:])})
    for n in (RAW_CAP+1,CAP):
        raw=b'x'*n;packet=HEADER.pack(b'HIALIN03',1,n,0)+raw
        # Old ABI has separate 32-byte workspace and truly accepts full raw.
        oldheader=HEADER.pack(b'HIALIN02',1,n,0)
        p=native(prior,raw,oldheader,56,oracle(raw,1),40,oldheader)
        f=native(flat,packet,prework,56,b'',INVALID,prework)
        e=standalone('packet-overcap-'+str(n),packet,b'',3)
        controls.append({'case':'packet-overcap-'+str(n),'prior_HIALIN02':p,'new_flat':f,'standalone':e,'standalone_entry_cap_before_native_packet':True})
    controls.append({'case':'unexpected-argument','standalone':standalone('unexpected-argument',valid,b'',64,arguments=['unexpected'])})
    rx(flat,fraw);rx(prior,prior_raw);req(elf.read_bytes()==eread,'same exact purpose-built executable after all observations')
    out={'status':'PASS_SHARED_PACKET_DOMAIN','admitted_historical_source_pins':len(m),'compiler_sha256':B3,'cold_sha256':COLD,'observer_sha256':OBSERVER,
        'prior_raw_HIALIN02_sha256':LINE02,'prior_raw_HIALIN02_cap_bytes':CAP,
        'new_HIALIN03_raw_packet_cap_bytes':RAW_CAP,'new_total_packet_cap_bytes':CAP,'header_bytes':32,
        'shared_rows':rows,'controls':controls,'flat_sha256':H(fraw),'exec_sha256':H(eread),'flat_source_sha256':H(a.flat_source.read_bytes()),'exec_source_sha256':H(a.exec_source.read_bytes()),
        'two_compiles_each_identical':True,'static_inspection':inspection,'new_entry_or_syscalls':False,'arbitrary_user_generated_programs_executed':False,'default_or_registry_or_admission_changed':False,'current_cold_qualification_inherited':False}
    (D/'REPORT.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
    print(json.dumps({**{k:v for k,v in out.items() if k not in ('shared_rows','controls')},'shared_cases':len(rows),'control_cases':len(controls),'standalone_calls':len(rows)+sum('standalone' in r for r in controls)},sort_keys=True))
if __name__=='__main__':main()
