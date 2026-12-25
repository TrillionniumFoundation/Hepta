"""Prospective native differential proof runner. No invocation yet.
Compile both candidates using exact admitted original compiler/observer before
using explicit paths. Separate from any product route or admission.
"""
import argparse,ctypes,hashlib,importlib.util,json,struct,random
from pathlib import Path
from hepta.hia_agent_assembly import _source,HIAAssemblyRejected
from hepta.hia_diagnostics import _line_span
from hepta.hia_json_preflight_native import NativeHiaJsonImage

H=lambda x:hashlib.sha256(x).hexdigest()
INVALID=0xffffffff;LIMIT=0xfffffffe
CAP=1<<20;OUT=8<<20;WBASE=65536
HEADER=struct.Struct('<8s3Q');SPAN=struct.Struct('<5Q')
def require(v,detail):
    if not v:raise AssertionError(detail)
def load(path):
    raw=path.read_bytes()
    image=NativeHiaJsonImage(raw,H(raw))
    require(ctypes.string_at(image._image_address,len(raw))==raw,'actual RX readback')
    return image,H(raw)
def parser_call(image,raw,positions=False):
    buf=ctypes.create_string_buffer(raw,max(1,len(raw)))
    # Preserve exact original workspace profile. For full-cap physical rejection
    # controls use no records; valid smaller source compare with positions.
    ws=WBASE+(len(raw)+1)*128 if positions else WBASE
    work=ctypes.create_string_buffer(ws)
    struct.pack_into('<Q',work,136,int(positions))
    out=ctypes.create_string_buffer(OUT)
    rc=image._entry(buf,len(raw),out,OUT,work,ws)
    require(buf.raw[:len(raw)]==raw,'parser input changed')
    hdr={k:struct.unpack_from('<Q',work,k)[0] for k in [48,112,144,208,240]}
    ok=0<rc<=OUT
    count=hdr[144] if positions and ok else 0
    require(count<=len(raw)+1,'record count')
    result=out.raw[:rc] if ok else b''
    rec=work.raw[WBASE:WBASE+count*128] if count else b''
    return {'return':rc,'ok':ok,'header':hdr,'output_sha256':H(result),'position_sha256':H(rec),'position_count':count},result,rec
def ordinary_lex(raw):
    try:_source(raw);return 0,None
    except HIAAssemblyRejected as e:
        msg=str(e)
        for reason,code,tail in [(2,'E_HIA_ASSEMBLY','source is not valid UTF-8'),(3,'E_HIA_ASSEMBLY','unsupported control character or byte-order mark'),(4,'E_HIA_ASSEMBLY_LIMIT','source exceeds line budget'),(5,'E_HIA_ASSEMBLY_LIMIT','line exceeds byte budget'),(6,'E_HIA_ASSEMBLY','carriage return must be part of CRLF')]:
            if e.code==code and msg.endswith(tail):return reason,e.line
        if len(raw)>CAP and e.code=='E_HIA_ASSEMBLY_LIMIT':return -1,None
        raise
def mod(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def run_parser(a):
    old,oldhash=load(a.old);new,newhash=load(a.new)
    fixtures=a.fixtures; lane=fixtures.parent
    prior=mod(lane/'preflight-reason-prep/preflight_reason_cases.py','prior')
    grammar=mod(lane/'grammar-reason-prep/bare_return_reason_cases.py','grammar')
    named=list(prior.cases(fixtures))
    named.extend(('grammar-'+name,raw) for name,raw,_ in grammar.cases(fixtures))
    # exact old observed canonical and malformed grammar sources
    for p in sorted(fixtures.glob('*.hia')):named.append(('replay-'+p.name,p.read_bytes()))
    # Add pair combinations both directions, no implicit lexical acceptance.
    faults={'utf8':b'\xff','control':b'\x00','bom':b'\xef\xbb\xbf','rows':b'\n'*16384,'width':b'x'*16385,'cr':b'a\rb'}
    for n,x in faults.items():
        for m,y in faults.items():
            if n!=m:named.append((n+'-before-'+m,x+b'\n'+y))
    # Add previously tested native actual source fixture of valid canonical
    # assembly, independent from classifier; old parser result remains oracle.
    for version in (1,2):
        for newline in (b'\n',b'\r\n'):
            for ops in (False,True):
                raw=grammar.source(version=version,newline=newline,ops=ops,target=b'  ret(answer)' if ops else b'  ret(a)')
                named.append((f'valid-canonical-{version}-{len(newline)}-{ops}',raw))
    named.extend([('valid-minimal-v1',b'hia-asm.v1 hepta.hia.program.v9 example\n'),('comments-only',b'# comment\n'),('source-cap-plus',b'x'*(CAP+1))])
    if a.valid_sources:
        for p in sorted(a.valid_sources.glob('*.hia')):named.append(('valid-source-'+p.name,p.read_bytes()))
    rows=[];success=0;changed=0;lexical=0
    for name,raw in named:
        reason,line=ordinary_lex(raw)
        pos=len(raw)<=8192 and reason==0
        before,bo,br=parser_call(old,raw,pos);after,ao,ar=parser_call(new,raw,pos)
        require(before['ok']==after['ok'],(name,'accept/refuse changed',before,after))
        if before['ok']:
            require(bo==ao and br==ar,(name,'valid output/positions changed'))
            success+=1
        if reason==-1:
            require(before['return']==after['return']==LIMIT,(name,'oversize status'))
        elif reason:
            lexical+=1
            expect=LIMIT if reason in (4,5) else INVALID
            require(after['return']==expect and after['header'][208]==3 and after['header'][48]==0 and after['header'][240]==reason and after['header'][112]==(line or 0),(name,'preflight protocol mismatch',after,reason,line))
        else:
            require(after['return']==before['return'] and after['header'][240]==before['header'][240] and after['header'][48]==before['header'][48] and after['header'][112]==before['header'][112],(name,'unrelated parser result changed'))
        if after['return']!=before['return']:changed+=1
        rows.append({'case':name,'raw_bytes':len(raw),'raw_sha256':H(raw),'ordinary_lex_reason':reason,'ordinary_lex_line':line,'old':before,'new':after})
    require(success>0,'no actual successful parser positive')
    return {'status':'PASS','old_image_sha256':oldhash,'new_image_sha256':newhash,'rows':rows,'success':success,'lexical_refusals':lexical,'status_code_changes_only':changed,'scope':'native syntax representation before unchanged independent Core admission'}
def line_expected(raw,line):
    x=_line_span(raw,line)
    return SPAN.pack(0,0,0,0,0) if x is None else SPAN.pack(1,line,x['byte_start'],x['byte_end'],x['end_column'])
def line_call(img,raw,header,capacity,expected,status,case):
    inp=ctypes.create_string_buffer(raw,max(1,len(raw)));work=ctypes.create_string_buffer(header,max(1,len(header)))
    initial=bytes((73*i+29)%256 for i in range(capacity));out=ctypes.create_string_buffer(initial,max(1,capacity))
    rc=img._entry(inp,len(raw),out,capacity,work,len(header))
    actual=out.raw[:capacity]
    require(rc==status and inp.raw[:len(raw)]==raw and work.raw[:len(header)]==header and actual==expected+initial[len(expected):],(case,'native result/preimage/canary mismatch',rc))
    return {'case':case,'raw_bytes':len(raw),'raw_sha256':H(raw),'header_sha256':H(header),'workspace_bytes':len(header),'returned':rc,'output_bytes':len(actual),'output_sha256':H(actual)}
def run_line(a):
    old,oldhash=load(a.old);new,newhash=load(a.new);rows=[]
    cases=[]
    for p in sorted(a.fixtures.glob('*.hia')):
        raw=p.read_bytes()
        cases.extend((p.name+'-'+str(i),raw,i) for i in [1,min(2,raw.count(b'\n')+1),raw.count(b'\n')+1,raw.count(b'\n')+2])
    fixed=[b'',b'\n',b'\r',b'\r\n',b'\r\r\n',b'\xff\nA\r\n\xff',b'A\n\xff\nB',b'\xf5\n\r\n','\u0080\u07ff\u0800\ud7ff\ue000\uffff\U00010000\U0010ffff'.encode(),'aé😀\t\u2028\u2029\u0085\r\n汉字\r'.encode(),b'\xc0\xaf',b'\xc1\xbf',b'\xbf',b'\xc2',b'\xe0\x9f\xbf',b'\xed\xa0\x80',b'\xf4\x90\x80\x80']
    for i,b in enumerate(fixed):
        for l in range(1,b.count(b'\n')+3):cases.append((f'fixed-{i}-{l}',b,l))
    rng=random.Random(1980)
    for i in range(96):
        parts=[]
        for _ in range(rng.randrange(1,8)):
            row=rng.randbytes(rng.randrange(36)) if rng.randrange(4)==0 else ''.join(chr(rng.choice((rng.randrange(128),rng.randrange(128,0xd800),rng.randrange(0xe000,0x110000)))) for _ in range(rng.randrange(17))).encode()
            parts.append(row+rng.choice((b'',b'\r',b'\r\r')))
        b=b'\n'.join(parts);cases.append((f'random-{i}',b,rng.randrange(1,b.count(b'\n')+3)))
    for n in [CAP-33,CAP-32,CAP-31,CAP-1,CAP]:
        cases.extend([(f'boundary-{n}-single',b'x'*n,1),(f'boundary-{n}-empty-final',b'\n'*n,n+1),(f'boundary-{n}-mixed',b'\xff\n'+b'a'*(n-2),2)])
    cases.append(('max-line',b'a\n',(1<<64)-1))
    for name,raw,l in cases:
        expect=line_expected(raw,l);head=HEADER.pack(b'HIALIN02',l,len(raw),0)
        row=line_call(new,raw,head,56,expect,40,name)
        if len(raw)<=CAP-32:
            oldwire=HEADER.pack(b'HIALIN01',l,len(raw),0)+raw
            row['old']=line_call(old,oldwire,b'\x5a',56,expect,40,name+'-old')
        rows.append(row)
    good=HEADER.pack(b'HIALIN02',1,3,0)
    for name,raw,head in [('bad-magic',b'abc',b'BROKEN!!'+good[8:]),('reserved',b'abc',good[:24]+struct.pack('<Q',1)),('zero-line',b'abc',HEADER.pack(b'HIALIN02',0,3,0)),('short',b'abc',good[:31]),('extra',b'abc',good+b'\x00'),('none',b'abc',b''),('bad-len',b'abc',HEADER.pack(b'HIALIN02',1,2,0)),('overflow-len',b'abc',HEADER.pack(b'HIALIN02',1,(1<<64)-1,0)),('raw-oversize',b'x'*(CAP+1),HEADER.pack(b'HIALIN02',1,CAP+1,0))]:
        rows.append(line_call(new,raw,head,56,b'',INVALID,name))
    for c in (0,1,39):rows.append(line_call(new,b'abc',good,c,b'',LIMIT,'short-output-'+str(c)))
    rows.append(line_call(new,b'abc',good,40,line_expected(b'abc',1),40,'exact-output'))
    return {'status':'PASS','old_image_sha256':oldhash,'new_image_sha256':newhash,'native_calls':len(rows)+sum('old' in r for r in rows),'rows':rows,'scope':'display only, no host fallback or admission'}
def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['parser','line'])
    for x in ['old','new','fixtures','output']:p.add_argument('--'+x,type=Path,required=True)
    p.add_argument('--valid-sources',type=Path)
    a=p.parse_args();result=run_parser(a) if a.mode=='parser' else run_line(a)
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='rows'},sort_keys=True))
if __name__=='__main__':main()
