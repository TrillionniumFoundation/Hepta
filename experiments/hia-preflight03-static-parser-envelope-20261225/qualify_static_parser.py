"""Prospective actual HIAPRE03 proof. NOT run during reference timing."""
import argparse,ctypes,hashlib,importlib.util,json,random,struct
from pathlib import Path
from tools import qualify_hia_selfhost as build
from tools import qualify_hia_selfhost_cli as cli
from tools.build_hia_json_preflight import admit_cold_build
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_agent_assembly import _source,HIAAssemblyRejected
H=lambda b:hashlib.sha256(b).hexdigest()
CAP=1<<20;OLD_OUT=8<<20;OLD_WS=65536;HEADER=struct.Struct('<8s7Q');INVALID=0xffffffff;LIMIT=0xfffffffe
B3='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
COLD='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
OBSERVER='830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30'
OLD_IMAGE='48dd22e8157b6f747875c0c992956ae947849cbd9b6b9642815a1c25f356b032'
def req(x,msg):
    if not x:raise AssertionError(msg)
def rx(img,data):
    req(ctypes.string_at(img._image_address,img._image_size)==data,'exact mapped native image')
    ranges=[]
    for row in Path('/proc/self/maps').read_text().splitlines():
        lo,hi=(int(v,16) for v in row.split()[0].split('-'))
        if lo<=img._image_address and img._image_address+img._image_size<=hi:ranges.append(row.split()[1])
    req(len(ranges)==1 and ranges[0].startswith('r-x'),'actual RX mapping')
def raw_call(img,raw,cap,workspace):
    inp=ctypes.create_string_buffer(raw,max(1,len(raw)));out=ctypes.create_string_buffer(cap);w=ctypes.create_string_buffer(workspace)
    # Distinct nonzero output preimage; original parser may privately emit
    # partial JSON even on syntax refusal. No blanket transactional claim.
    ctypes.memset(out,165,cap)
    rc=img._entry(inp,len(raw),out,cap,w,workspace)
    req(inp.raw[:len(raw)]==raw,'native raw source changed')
    prefix=out.raw[:rc] if 0<rc<=cap else b''
    fields={str(at):struct.unpack_from('<Q',w,at)[0] for at in (0,48,112,136,144,208,240) if workspace>=at+8}
    return {'return_u64':rc,'fields':fields,'full_output_sha256':H(out.raw[:cap]),'workspace_sha256':H(w.raw[:workspace]),
            'output_unchanged':out.raw[:cap]==b'\xa5'*cap,'workspace_unchanged':w.raw[:workspace]==bytes(workspace)},prefix
def old_env(old,raw):
    r,wire=raw_call(old,raw,OLD_OUT,OLD_WS)
    f=r['fields'];status=r['return_u64'];reason=f['240'];line=f['112'];phase=f['48']
    req(f['208']==3 and f['136']==0 and f['144']==0,'original exact render-mode protocol')
    if status in (INVALID,LIMIT):wire=b''
    else:req(status==len(wire) and status>0,'old exact Core output extent')
    envelope=HEADER.pack(b'HIAPRE03',status,3,reason,phase,line,len(raw),len(wire))+wire
    return r,envelope
def ordinary_lex(raw):
    try:_source(raw);return None
    except HIAAssemblyRejected as e:
        for reason,tail in [(2,'source is not valid UTF-8'),(3,'unsupported control character or byte-order mark'),(4,'source exceeds line budget'),(5,'line exceeds byte budget'),(6,'carriage return must be part of CRLF')]:
            if str(e).endswith(tail):return reason,e.line or 0
        raise
def grammar_cases(path):
    from importlib.util import spec_from_file_location,module_from_spec
    spec=spec_from_file_location('exact_grammar_cases',path);m=module_from_spec(spec);spec.loader.exec_module(m);return m
def large_source_family(count):
    # Original compiler capacity fixture as a fixed syntax family; 120 is
    # exact original source, 200 independently gives >1MiB Core output.
    from tools.hia_selfhost_cases import HEADER as BASE
    s=BASE
    for i in range(8):s+=f'  v{i+3}:u64 = const() {{"value":{i}}}\n'
    s+='  v11:u64 = call(v3,v4,v5,v6,v7,v8,v9,v10) {"function":"f1"}\n  v12:u32 = const() {"value":0}\n  ret(v12)\nend\n'
    params=','.join(f'v{i}:u64' for i in range(8));argv=','.join(f'v{i}' for i in range(8))
    for fn in range(1,count+1):
        s+=f'fn f{fn}({params}) -> (u64) effects() entry(b0)\nblock b0({params})\n'
        if fn==count:s+='  ret(v0)\nend\n'
        else:
            for i in range(60):s+=f'  v{i+8}:u64 = call({argv}) {{"function":"f{count}"}}\n'
            s+='  ret(v67)\nend\n'
    return s.encode()

def main():
    p=argparse.ArgumentParser()
    for n in ('compiler','cold','observer','old-parser','flat-source','exec-source','fixtures','grammar-author','output'):
        p.add_argument('--'+n,type=lambda x:Path(x).resolve(),required=True)
    a=p.parse_args();D=a.output;D.mkdir()
    for f,pin in ((a.compiler,B3),(a.cold,COLD),(a.observer,OBSERVER),(a.old_parser,OLD_IMAGE)):req(H(f.read_bytes())==pin,'exact historical/prior image')
    admitted_manifest=admit_cold_build(a.compiler.read_bytes(),a.cold.read_bytes());req(len(admitted_manifest)==5418,'historical source admission')
    build.NATIVE_OBSERVER=a.observer;artifacts={}
    for name,path,ext in [('flat',a.flat_source,'.image.bin'),('exec',a.exec_source,'.elf')]:
        raw=path.read_bytes();f,_=build.compile_stage(D,name+'-first',a.compiler,raw,output_extension=ext)
        s,_=build.compile_stage(D,name+'-second',a.compiler,raw,workspace_fill=255,output_extension=ext)
        req(f.read_bytes()==s.read_bytes(),'two actual native builds identical');artifacts[name]=f
    elf=artifacts['exec'];elf.chmod(0o700);eread=elf.read_bytes();inspection=cli.inspect_executable(eread)
    oldraw=a.old_parser.read_bytes();newraw=artifacts['flat'].read_bytes()
    old=NativeHiaJsonImage(oldraw,OLD_IMAGE);new=NativeHiaJsonImage(newraw,H(newraw));rx(old,oldraw);rx(new,newraw)
    def static(name,raw,expected,status,args=()):
        req(H(elf.read_bytes())==inspection['sha256'],'pin exact purpose-built static parser filter')
        receipt,out=cli.execute(D,'exec-'+name,elf,raw,empty_path=True,arguments=args)
        req(receipt['returncode']==status and receipt['cleanup']['complete'] and receipt['stderr_hex']=='' and out==expected,('actual static envelope',name,receipt['returncode'],status))
        return receipt
    rows=[]
    def compare(name,raw):
        prior,expected=old_env(old,raw)
        if len(expected)>CAP or prior['fields']['0']>=CAP:
            raise AssertionError(('predeclared shared-domain case exceeds transport',name,len(expected)))
        lex=ordinary_lex(raw)
        if lex is not None:req((prior['fields']['240'],prior['fields']['112'])==lex,'independent exact strict lexical reason/line')
        observed,payload=raw_call(new,raw,CAP,CAP)
        req(observed['return_u64']==len(expected) and expected==payload,('actual flat envelope',name))
        run=static(name,raw,expected,0)
        rows.append({'case':name,'input_sha256':H(raw),'input_bytes':len(raw),'original_v3_render':prior,
             'new_flat':observed,'actual_static':run,'expected_envelope_sha256':H(expected),'original_lexical':lex})
    for path in sorted(a.fixtures.glob('*.hia')):compare('raw-'+path.stem,path.read_bytes())
    author=grammar_cases(a.grammar_author)
    for i,(name,raw,_) in enumerate(author.cases(a.fixtures)):
        if len(raw)<=CAP:compare('grammar-'+str(i)+'-'+name,raw)
    for version in (1,2):
        for ops in (False,True):
            compare(f'canonical-v{version}-{ops}',author.source(version=version,ops=ops,target=b'  ret(answer)' if ops else b'  ret(a)'))
    faults={'utf8':b'\xff','control':b'\x00','bom':b'\xef\xbb\xbf','rows':b'\n'*16384,'width':b'x'*16385,'cr':b'a\rb'}
    for n,x in faults.items():
        for m,y in faults.items():
            if n!=m:compare(n+'-before-'+m,x+b'\n'+y)
    compare('raw-exact-cap-valid-padded',cli.padded_source(cli.limit_source()))
    compare('raw-exact-cap-lexical',b'x'*CAP)
    req(large_source_family(120)==cli.output_capacity_source(),'original 120 syntax family exact')
    compare('large-120-original-near-cap',large_source_family(120))
    controls=[]
    valid=author.source(version=1,ops=False,target=b'  ret(a)')
    original,expected=old_env(old,valid);req(len(expected)>64,'valid Core successful')
    for n in (0,1,63,len(expected)-1,len(expected)-64):
        got,out=raw_call(new,valid,n,CAP);req(got['return_u64']==LIMIT and not out,('outer output cap',n))
        if n<64:req(got['output_unchanged'] and got['workspace_unchanged'],'short output preflight canaries')
        controls.append({'case':'flat-output-'+str(n),'actual':got})
    got,out=raw_call(new,valid,len(expected),CAP);req(out==expected,'exact envelope output cap')
    controls.append({'case':'flat-output-exact','actual':got})
    for n in (0,1,65535):
        got,out=raw_call(new,valid,CAP,n);req(got['return_u64']==LIMIT and got['output_unchanged'] and got['workspace_unchanged'],'short workspace preflight canaries')
        controls.append({'case':'flat-workspace-'+str(n),'actual':got})
    # Large original valid representation source; exact actual proof required,
    # not inferred from its machine-code output capacity.
    large=large_source_family(200);req(H(large)=='874b55a77f9966e0efcfe3f5c18f64b8a80e3dbdf8a37796f8b71923cb232994','independently observed 200 source pin');prior,old_output=old_env(old,large)
    req(prior['return_u64'] not in (INVALID,LIMIT) and len(old_output)>CAP,'actual old large Core representation exceeds standalone cap')
    got,out=raw_call(new,large,CAP,CAP);req(got['return_u64']==LIMIT and not out,'transport capacity without invented reason')
    controls.append({'case':'actual-large-original-Core-output','old':prior,'flat':got,'static':static('large-output-cap',large,b'',3)})
    req(large.endswith(b'  ret(v0)\nend\n'),'final deterministic later grammar control')
    late=large[:-len(b'  ret(v0)\nend\n')]+b'  ret v0\nend\n'
    previous,previous_wire=old_env(old,late)
    req(previous['return_u64']==INVALID and previous['fields']['0']>CAP,'old full-cap parser actually reaches later malformed grammar')
    got,out=raw_call(new,late,CAP,CAP);req(got['return_u64']==LIMIT and not out,'saturation transport must not fabricate later parser refusal')
    controls.append({'case':'large-later-grammar-refusal-after-saturation','old':previous,'flat':got,'static':static('large-later-grammar',late,b'',3),'original_native_reason_not_claimed':True})
    over=b'x'*(CAP+1);got,_=raw_call(new,over,CAP,CAP);req(got['return_u64']==LIMIT and got['output_unchanged'] and got['workspace_unchanged'],'outer raw cap preflight')
    controls.append({'case':'raw-overcap','flat':got,'static':static('raw-overcap',over,b'',3)})
    controls.append({'case':'argument','static':static('argument',b'',b'',64,args=['unexpected'])})
    rx(old,oldraw);rx(new,newraw);req(elf.read_bytes()==eread,'same static artifact')
    report={'status':'PASS_SHARED_RENDER_DOMAIN','historical_admitted_sources':len(admitted_manifest),'old_parser_sha256':OLD_IMAGE,'new_flat_sha256':H(newraw),'new_exec_sha256':H(eread),
        'new_flat_source_sha256':H(a.flat_source.read_bytes()),'new_exec_source_sha256':H(a.exec_source.read_bytes()),'static_inspection':inspection,'raw_cap':CAP,'payload_cap':CAP-64,'positions':False,
        'two_native_builds_each_identical':True,'rows':rows,'transport_controls':controls,'generated_Core_or_machine_program_executed':False,'default_or_admission_changed':False}
    (D/'REPORT.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps({**{k:v for k,v in report.items() if k not in ('rows','transport_controls')},'shared_rows':len(rows),'transport_controls':len(controls)},sort_keys=True))
if __name__=='__main__':main()
