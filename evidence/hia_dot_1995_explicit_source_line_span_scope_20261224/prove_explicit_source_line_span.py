"""Developer projection: exact #1990 mapped owner, no product file mutation."""
from pathlib import Path
from hashlib import sha256
from contextlib import ExitStack,redirect_stdout,redirect_stderr
from unittest.mock import patch
import ctypes,io,json,os,random,struct,sys
from hepta import hia_diagnostics as diag,hia_native_helpers as helpers,cli
from hepta import hia_program as hp,hia_agent_assembly as asm,hia_source_map as sm
from hepta.hia_local_pure_mapped_cli import run_local_pure_mapped_cli
from hepta.hia_producer_scope_state import LOCAL_PURE_MAPPED_SOURCE_V1,LOCAL_PURE_PARSER_SSA_V2
from tests.test_hia_cli_native import entry_outcome,environment
from hia_source_line_span_explicit import ExplicitSourceLineSpan,ExplicitSourceLineSpanUnsupported,explicit_fallback,FRAME,RESULT,MAX_SOURCE,MAX_LINE,SCHEMA,SOURCE_SHA256,IMAGE_SHA256,COMPILER_SHA256,COLD_SHA256

artifact_paths=json.loads(Path(os.environ['HIA_LINE_SPAN_ARTIFACT_PATHS']).read_text())
W=Path(__file__).resolve().parent.parent
D=W/'fallback-proof'
D.mkdir(exist_ok=False)
original=json.loads((W/'proof/REPORT.json').read_bytes())
orig_cases={r['case']:r for r in original['native_cases']}
oracle=diag._line_span
def digest(data):return sha256(data).hexdigest()
def file_sha(p):return digest(Path(p).read_bytes())
def require(condition,message):
    if not condition:raise AssertionError(message)
data={
'cli':(artifact_paths['cli'],'1b2a4680387d752633cd5db7195c7f0f93b3a83bb90e8309098db04408b37169'),
'core':(artifact_paths['core'],'d37c90d215716c3a9a3db683644f7f145f789dae742892ef352f1b38ac71e208'),
'parser':(artifact_paths['parser'],'eedf028b5251bb310d3d89c2dc021cec5321df5abc7ee710143687882bd3c20e'),
'renderer':(artifact_paths['renderer'],'15ff791a65268dbf6baa9ba3aacaa65c1db6e09a617fea344c05a6c3b7a96df9'),
'sha256':(artifact_paths['sha256'],'3b307d35f0789cc3fa8e9a2cce07a3a5ff5ec04c6e86608a1ee41ce06f27d30f'),
'preflight':(artifact_paths['preflight'],'fa06f81aeb31b0deabc563a8b8af42b2f3ded51c1f6bdfc289428cb5b2953716'),
'decode':(artifact_paths['decode'],'4b71ef4f787e6f275e6f1826e6f90bca730f78f3a3540a8dadad80b1e0826e4b'),
'canonical':(artifact_paths['canonical'],'b1617da3773c511378258747f971cb87c27a7259bff594e493cded4291954cb2'),
'positions':(artifact_paths['positions'],'2fb8c9e0178ba58c74d73dd32ce951d439ed3e13e7f31414405ebdffe1eab0f8'),
'identity':(artifact_paths['identity'],'d12626f3945bb8fc6c2842c824f2e9a1dff0b052f49d373337c2fe8bc0ffd06b'),
'diagnostic':(artifact_paths['diagnostic'],'1e87ef80a73bd3fbcd3fdea9efc18be1c99c27c955b587836f548f62a9a9bd99')}
for p,pin in data.values():require(file_sha(p)==pin,('exact retained mapped pin',p))
source=W/'source_line_span.hepta';image=W/'proof/line-span-first.image.bin';cold=Path(artifact_paths['cold'])
manifest=D/'line-span-manifest.json'
manifest.write_text(json.dumps(dict(schema=SCHEMA,source_path=str(source),source_sha256=SOURCE_SHA256,image_path=str(image),image_sha256=IMAGE_SHA256,compiler_sha256=COMPILER_SHA256,cold_report_path=str(cold),cold_report_sha256=COLD_SHA256),sort_keys=True)+'\n')
binding=ExplicitSourceLineSpan(str(manifest),file_sha(manifest))
roles={'renderer':'HEPTA_HIA_ASSEMBLY_RENDERER_MANIFEST','sha256':'HEPTA_HIA_SHA256_MANIFEST','preflight':'HEPTA_HIA_JSON_PREFLIGHT_MANIFEST','decode':'HEPTA_HIA_JSON_DECODE_MANIFEST','canonical':'HEPTA_HIA_JSON_CANONICAL_MANIFEST','positions':'HEPTA_HIA_JSON_SOURCE_POSITIONS_MANIFEST'}
def bundle(profile,keys):
    p=D/(profile+'.json')
    p.write_text(json.dumps({'schema':helpers.SCHEMA,'target':helpers.TARGET,'abi':helpers.ABI,'helpers':[{'selector':roles[k],'manifest_path':data[k][0],'manifest_sha256':data[k][1]} for k in keys]},sort_keys=True)+'\n')
    return p,file_sha(p)
bundles={'assembly-only':bundle('assembly-only',('renderer','sha256')),'assembly-and-json-positions':bundle('assembly-and-json-positions',tuple(roles))}
def kwargs(profile):
    b,d=bundles[profile]
    result=dict(helper_bundle=str(b),helper_sha256=d,profile=profile)
    for k in ('cli','core','parser','identity','diagnostic'):
        result[k+'_manifest'],result[k+'_sha256']=data[k]
    return result
def forbid(*a,**kw):raise AssertionError('hosted original owner entered under selected local scope')
def capture(fn):
    stdout,stderr=io.StringIO(),io.StringIO()
    with redirect_stdout(stdout),redirect_stderr(stderr):
        try:answer=('return',fn())
        except SystemExit as exc:answer=('exit',exc.code)
        except BaseException as exc:answer=('error',type(exc).__name__,str(exc))
    return answer,stdout.getvalue(),stderr.getvalue()
def frame(raw,line):return FRAME.pack(b'HIALIN01',line,len(raw),0)+raw
def expected(raw,line):
    span=oracle(raw,line)
    if span is None:return RESULT.pack(0,0,0,0,0)
    return RESULT.pack(1,line,span['byte_start'],span['byte_end'],span['end_column'])
cases=[]
def check(name,raw,line):
    cases.append((name,frame(raw,line),raw,line,56,64,91,40,None))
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
    ('max-single',b'z'*MAX_SOURCE,1),('max-empty-final',b'\n'*MAX_SOURCE,MAX_SOURCE+1),
    ('maximum-line-id',b'x\ny',MAX_LINE),
    ('exact-limit-mixed',b'\xff'+b'\n'+b'A'*(MAX_SOURCE-3)+b'\n',2)]:
    check(name,raw,line)
valid=frame(b'abc',1)
for name,req in [
    ('short-header',valid[:31]),('bad-magic',b'BROKEN!!'+valid[8:]),
    ('reserved-word',valid[:24]+struct.pack('<Q',1)+valid[32:]),
    ('zero-line',frame(b'abc',0)),('declared-wrong-small',FRAME.pack(b'HIALIN01',1,2,0)+b'abc'),
    ('declared-wrong-large',FRAME.pack(b'HIALIN01',1,4,0)+b'abc'),
    ('declared-overflow',FRAME.pack(b'HIALIN01',1,MAX_LINE,0)+b'abc')]:
    cases.append((name,req,None,None,56,64,91,0xffffffff,None))
for cap in (0,1,39):cases.append((f'insufficient-capacity-{cap}',valid,None,None,cap,64,91,0xfffffffe,None))
cases.append(('exact-capacity',valid,b'abc',1,40,0,91,40,None))
for name,req,cap,returned in [('custom-malformed',valid[:31],48,0xffffffff),('custom-capacity',valid,39,0xfffffffe)]:
    cases.append((name,req,None,None,cap,37,137,returned,bytes((i*73+29)%256 for i in range(cap))))
for row in original['assembly_diagnostics']:
    raw=(W/'proof'/(row['case']+'.hia')).read_bytes()
    require(digest(raw)==row['source_sha256'],row['case'])
    if row['native_line_compared']:check(row['case'],raw,row['line'])
require(len(cases)==203 and {x[0] for x in cases}==set(orig_cases),'exact original 203 identities')
# Oracle answers are computed outside all selected scopes; the selected proof
# below never calls oracle, even for invalid selected UTF-8.
answers={name:oracle(raw,line) for name,req,raw,line,cap,ws,fill,code,initial in cases if raw is not None}
expected_bytes={name:expected(raw,line) for name,req,raw,line,cap,ws,fill,code,initial in cases if raw is not None}
records=[];native_calls=0;scope_controls=[];fallback_calls=[]
def verify_mapping():
    n=binding._native;require(digest(ctypes.string_at(n._image_address,n._image_size))==IMAGE_SHA256,'live native bytes')
    rows=[]
    for x in Path('/proc/self/maps').read_text().splitlines():
        a,b=(int(y,16) for y in x.split()[0].split('-'))
        if a<=n._image_address and n._image_address+n._image_size<=b:rows.append(x.split()[1])
    require(len(rows)==1 and rows[0].startswith('r-x'),'live native RX')
original_entry=binding._native._checked_default_entry
def observed(*args):
    global native_calls
    native_calls+=1
    verify_mapping()
    return original_entry(*args)
binding._native._checked_default_entry=observed

def controls(owner):
    for name,req,raw,line,cap,ws,fill,code,initial in cases:
        orig=orig_cases[name]
        require(digest(req)==orig['request_sha256'] and len(req)==orig['request_bytes'],name)
        initial=bytes([165])*cap if initial is None else initial
        inp=ctypes.create_string_buffer(req)
        out=ctypes.create_string_buffer(initial,max(1,cap))
        work=ctypes.create_string_buffer(bytes([fill])*ws,max(1,ws))
        binding._check(owner)
        ret=binding._native._checked_default_entry(inp,len(req),out,cap,work,ws)
        binding._check(owner)
        current=out.raw[:cap];workspace=work.raw[:ws]
        require(ret==code==orig['return_u64'] and inp.raw[:len(req)]==req and workspace==bytes([fill])*ws,name)
        output=expected_bytes[name]+initial[40:] if raw is not None else initial
        require(current==output and digest(current)==orig['output_sha256'] and digest(workspace)==orig['workspace_sha256'],name)
        if raw is not None:
            actual=binding.span(owner,raw,line)
            require(actual==answers[name],('adapter',name))
        records.append(dict(case=name,request_sha256=digest(req),return_u64=ret,output_sha256=digest(current),workspace_sha256=digest(workspace),adapter_compared=raw is not None))
    for label,raw,line in [('full-source-cap',b'x'*(1<<20),1),('one-over-native-domain',b'x'*(MAX_SOURCE+1),1),('line-u64-overflow',b'x',MAX_LINE+1)]:
        before=native_calls
        try:binding.span(owner,raw,line)
        except ExplicitSourceLineSpanUnsupported:require(native_calls==before,label);scope_controls.append(label)
        else:raise AssertionError(label)
    before=native_calls
    require(explicit_fallback(binding,owner,b'raw',1,{'kind':'token'},7)==({'kind':'token'},7) and native_calls==before,'existing structural span')
    scope_controls.append('existing-structural-span')
    for raw,line in ((None,1),(b'x',None),('x',1),(b'x',0),(b'x',True)):
        before=native_calls
        require(binding.span(owner,raw,line) is None and native_calls==before,'no known valid line')
    scope_controls.append('no-known-line-api-boundary')
ran=False
def selected_line_span(raw,line):
    global ran
    owner=LOCAL_PURE_MAPPED_SOURCE_V1.get()
    require(owner is not None,'no ambient/hosted fallback')
    if not ran:
        ran=True;controls(owner)
    before=native_calls
    span=binding.span(owner,raw,line)
    fallback_calls.append({'line':line,'raw_sha256':digest(raw) if type(raw) is bytes else None,'native_calls':native_calls-before,'span':span})
    return span

# Negative selection tests before any scope.
try:binding.span(None,b'x',1)
except ValueError:scope_controls.append('out-of-scope-refused')
else:raise AssertionError('out-of-scope')
initial_helpers=dict(helpers.HELPERS);initial_views=dict(helpers.FACTORY_VIEWS)
cli_rows=[]
for profile in bundles:
    for row in original['assembly_diagnostics']:
        p=W/'proof'/(row['case']+'.hia')
        for action in ('check-assembly','import-assembly','verify'):
            argv=[action,str(p)]
            with patch.dict(os.environ,environment({'PATH':''}),clear=True):
                ref=entry_outcome(argv)
            with patch.dict(os.environ,environment({'PATH':''}),clear=True),ExitStack() as stack:
                for mod,names in ((hp,('_primitive_structure','_verify_function','_function_interfaces')),(asm,('_parse_assembly_document','_render_assembly_document')),(sm,('_source_name_reference','_source_map_document_reference','_locate_diagnostic_reference'))):
                    for attr in names:stack.enter_context(patch.object(mod,attr,side_effect=forbid))
                stack.enter_context(patch.object(cli,'_reference_hia_main',side_effect=forbid))
                stack.enter_context(patch.object(diag,'_line_span',new=selected_line_span))
                start=len(fallback_calls)
                selected=capture(lambda:run_local_pure_mapped_cli(argv,**kwargs(profile)))
            exact=selected==ref
            cli_rows.append(dict(profile=profile,case=row['case'],action=action,exact=exact,reference=ref,selected=selected,fallback_calls=fallback_calls[start:]))
            require(not helpers.native_helpers_scope_active() and LOCAL_PURE_MAPPED_SOURCE_V1.get() is None and LOCAL_PURE_PARSER_SSA_V2.get() is None,'scope cleanup')
            if not exact: print('DIFFERENCE',profile,row['case'],action,repr(ref)[:350],repr(selected)[:350],flush=True)
# No fixture admitted; build excluded from selected readonly API.
for profile in bundles:
    r=capture(lambda:run_local_pure_mapped_cli(['build',str(W/'proof/actual-eof.hia')],**kwargs(profile)))
    require(r[0][:2]==('error','ValueError'),'selected build must remain refused')
scope_controls.append('selected-build-remains-refused')
require(ran and len(records)==203 and dict(helpers.HELPERS)==initial_helpers and dict(helpers.FACTORY_VIEWS)==initial_views,'scope and exact native matrix')
binding.check_files()
report={'schema':'hepta.hia.source-line-span-explicit-developer-proof.v1','status':'PASS' if all(r['exact'] for r in cli_rows) else 'SCOPED_CLI_DIFFERENCES','source_sha256':SOURCE_SHA256,'image_sha256':IMAGE_SHA256,'compiler_sha256':COMPILER_SHA256,'cold_report_sha256':COLD_SHA256,'exact_203_original_native_cases':records,'native_calls':native_calls,'cli_rows':cli_rows,'scope_controls':scope_controls,'selected_fallback_calls':fallback_calls,'ordinary_retry':False,'product_files_modified':False,'default_changed':False,'scope_capacity_gap_open':True}
(D/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(json.dumps({'status':report['status'],'native_cases':len(records),'native_calls':native_calls,'cli_rows':len(cli_rows),'exact_cli':sum(r['exact'] for r in cli_rows),'fallback_calls':len(fallback_calls),'controls':scope_controls}),flush=True)
if report['status']!='PASS':sys.exit(1)
