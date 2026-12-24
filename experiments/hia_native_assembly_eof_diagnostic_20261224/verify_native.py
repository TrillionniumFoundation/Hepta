"""Direct actual native EOF packet, original parser/reference and exact position bytes."""
from pathlib import Path
import os,json,hashlib,struct,ctypes
from unittest.mock import patch
from hepta import hia_agent_assembly as asm, hia_assembly_core_native as v1
from hepta.hia_diagnostics import program_diagnostic,assembly_rejection
from native_eof_v2 import selected_development_image,NativeAssemblyEofDiagnosticV2
base=Path(os.environ['HIA_EOF_NATIVE_OUTPUT'])
report=Path(os.environ['HIA_EOF_REPORT'])
fixture=Path('/tmp/hia1888-pure-cli-json-combo/inputs/syntax.hepta')
valid=Path('/tmp/hia24d-current/1888-pure-cli-pinned-assembly/observations/valid.hepta')
prior=Path('/tmp/hia1888-historical-assembly-parser/manifest.json')
pin='d87208c7a9e4493dc3d1128ba61b2d9304c9d4aefbce62894053d0623d744835'
def req(x,m):
    if not x:raise AssertionError(m)
def sha(raw):return hashlib.sha256(raw).hexdigest()
req(sha(prior.read_bytes())=='5b7481c24a0ebdbbb17d8f33fcd5bd31d1e5a093a444cb7225fd10ca942933f3','old parser manifest')
old=v1.installed_frontend(str(prior))
new=selected_development_image(base/'manifest.json',base/'assembly-eof-diagnostic-v2.hepta',pin)
def refusal(fn):
    try:fn()
    except asm.HIAAssemblyRejected as e:return e
    return None
def forbid(*a,**kw):raise AssertionError('host syntax parser invoked')
def signature(e):return None if e is None else (e.code,str(e),e.line,e.phase)
cases=[]
raw=valid.read_bytes();lines=raw.splitlines()
req(sha(fixture.read_bytes())=='9fa02d372c64ff4077d13a5af20eca06117053d7f6fa999d1538dba6d80c7961','historical fixture')
cases.append(('exact-historical-syntax',fixture.read_bytes(),True))
for header in (b'hia-asm.v1',b'hia-asm.v2'):
    for last in (2,3,6):
        body=b'\n'.join(lines[:last]).replace(b'hia-asm.v1',header,1)
        for suffix in (b'',b'\n',b'\n\n\n',b'\r\n',b'\r\n\r\n'):
            for mode in ('lf','crlf'):
                buf=body if mode=='lf' else body.replace(b'\n',b'\r\n')
                cases.append((f'{header.decode()}-phase-{last}-{suffix!r}-{mode}',buf+suffix,True))
for b in (b'# comment\nhia-asm.v2 hepta.hia.program.v8 m\nfn f() -> () effects() entry(entry)\n# trailing comment',
          b'hia-asm.v2 hepta.hia.program.v8 m\nfn f() -> () effects() entry(entry)\nblock entry(*)\nret() # no end\n'):
    cases.append(('v2-comment',b,True))
for label,buf in [('valid-original',raw),('valid-no-final-lf',raw.rstrip(b'\n')),('valid-crlf',raw.replace(b'\n',b'\r\n')),('valid-v2',raw.replace(b'hia-asm.v1',b'hia-asm.v2',1)),
 ('malformed-header',b'garbage\n'),('missing-header',b''),('earlier-invalid-operation',b'\n'.join(lines[:3])+b'\n???\n'),('explicit-end-before-block',b'\n'.join(lines[:2])+b'\nend\n'),('bare-cr',raw.rstrip(b'\n')+b'\r'),('invalid-utf8',b'\xff')]:
    cases.append((label,buf,False))
rows=[]
for label,buf,scope in cases:
    ref=refusal(lambda:asm._parse_assembly_document(buf))
    with patch.object(asm,'_parse_assembly_document',side_effect=forbid):
        olderr=refusal(lambda:old.render_with_positions(buf));newerr=refusal(lambda:new.render_with_positions(buf))
        oldplain=refusal(lambda:old.render(buf));newplain=refusal(lambda:new.render(buf))
    if scope:
        req(ref is not None and newerr is not None and olderr is not None,('scope-refusal',label))
        req(signature(ref)==signature(newerr)==signature(newplain),('scope-parity',label,signature(ref),signature(newerr)))
        req(getattr(newerr,'native_diagnostic_reason',None)==1 and getattr(newplain,'native_diagnostic_reason',None)==1,('native-reason',label))
        req(newerr.line==buf.count(b'\n')+1,('line',label))
    else:
        req(signature(olderr)==signature(newerr) and signature(oldplain)==signature(newplain),('unscoped-invariance',label,signature(olderr),signature(newerr)))
        req(getattr(newerr,'native_diagnostic_reason',None) is None,('no-reason',label))
        if olderr is None:
            with patch.object(asm,'_parse_assembly_document',side_effect=forbid):
                before=old.render_with_positions(buf);after=new.render_with_positions(buf)
                req(before==after and old.render(buf)==new.render(buf)==before[0],('exact accepted native bytes',label))
    rows.append({'label':label,'sha256':sha(buf),'reference':signature(ref),'old':signature(olderr),'new':signature(newerr),'native_reason':getattr(newerr,'native_diagnostic_reason',0),'native_phase':getattr(newerr,'native_parser_phase',None)})
# Exact original public serializer for the two actual action outputs using real
# native _assemble_native refusal; no original helper selection is patched.
raw=fixture.read_bytes()
with patch.object(asm,'_parse_assembly_document',side_effect=forbid):
    error=refusal(lambda:asm._assemble_native(raw,str(fixture),new))
req(error is not None,'actual selected native assembly failure')
historical=json.loads(Path('/tmp/hia1888-pure-cli-json-combo/source-rerun/observations/report.json').read_bytes())
action_rows=[]
for row in historical['rows']:
    if row['input']!='syntax.hepta':continue
    if row['action']=='check-assembly':
        document=assembly_rejection(error)
    elif row['action']=='import-assembly':
        document={'diagnostics':[program_diagnostic(error)],'ok':False,'status':'error'}
    else:raise AssertionError(row['action'])
    serialized=json.dumps(document,ensure_ascii=False,indent=2,sort_keys=True)+'\n'
    req(serialized==row['reference'][1],('action exact original diagnostic document',row['action']))
    action_rows.append({'action':row['action'],'prior_reference_exit':row['reference'][0],'serializer_exact':True,'native_assembly_refusal':program_diagnostic(error),'new_stdout_sha256':sha(serialized.encode())})
req(len(action_rows)==2,'both exact actions')
controls=[]
for label,where,value in [('wrong-version',208,1),('unknown-reason',240,2),('reason-no-phase',48,1),('reason-no-line',112,0),('reason-line-overflow',112,(1<<64)-1)]:
    entry=new._entry
    def mutate(src,size,output,output_size,w,ws):
        result=entry(src,size,output,output_size,w,ws);struct.pack_into('<Q',w,where,value);return result
    new._entry=mutate
    try:
        try:new.render_with_positions(raw)
        except RuntimeError:controls.append(label)
        else:raise AssertionError(label)
    finally:new._entry=entry
try:NativeAssemblyEofDiagnosticV2((prior.parent/'assembly-core.image.bin').read_bytes(),old.image_sha256).render_with_positions(raw)
except RuntimeError:controls.append('v2-rejects-v1-packet')
else:raise AssertionError('v2-v1-marker')
try:v1.installed_frontend(str(base/'manifest.json'))
except ValueError:controls.append('v1-contract-refuses-v2-manifest')
else:raise AssertionError('v1-v2-schema')
try:selected_development_image(base/'manifest.json',base/'assembly-eof-diagnostic-v2.hepta','0'*64)
except ValueError:controls.append('wrong-manifest-pin')
else:raise AssertionError('wrong-pin')
for img in (old,new):
    addr=img._image_address;size=img._image_size
    req(sha(ctypes.string_at(addr,size))==img.image_sha256,'actual loaded image')
    maps=[]
    for row in Path('/proc/self/maps').read_text().splitlines():
        start,end=row.split()[0].split('-')
        if int(start,16)<=addr and addr+size<=int(end,16):maps.append(row.split()[1])
    req(len(maps)==1 and maps[0].startswith('r-x'),'RX')
report.write_text(json.dumps({'rows':rows,'action_serializer_rows':action_rows,'controls':controls,'scope':'open function EOF only','actual_full_cli_replay':False,'host_syntax_policy_replayed_in_native':False,'current_cold_qualified':False,'candidate_admitted':False,'default_changed':False},sort_keys=True,indent=2)+'\n')
print('direct cases',len(rows),'exact EOF',sum(x['native_reason'] for x in rows),'unscoped preserved',sum(not x['native_reason'] for x in rows),'action serializer exact',len(action_rows),'controls',len(controls))
