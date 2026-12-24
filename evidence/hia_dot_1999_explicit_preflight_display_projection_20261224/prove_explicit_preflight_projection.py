"""Actual #1999 mapped developer display projection, no product edits."""
from pathlib import Path
from hashlib import sha256
from copy import deepcopy
from contextlib import contextmanager,ExitStack,redirect_stdout,redirect_stderr
from unittest.mock import patch
import ctypes,io,json,os,sys
from hepta import hia_diagnostics as diag,hia_native_helpers as helpers,cli
from hepta import hia_program as hp,hia_agent_assembly as asm,hia_source_map as sm
from hepta.hia_local_pure_mapped_cli import run_local_pure_mapped_cli
from hepta.hia_producer_scope_state import LOCAL_PURE_MAPPED_SOURCE_V1,LOCAL_PURE_PARSER_SSA_V2
from tests.test_hia_cli_native import entry_outcome,environment
from hia_display_preflight_reason_explicit import ExplicitPreflightReason,SCHEMA,SOURCE_SHA256,IMAGE_SHA256,COMPILER_SHA256,COLD_SHA256
artifact_paths=json.loads(Path(os.environ['HIA_LINE_SPAN_ARTIFACT_PATHS']).read_text())
W=Path(__file__).resolve().parent.parent; L=W.parent
sys.path.insert(0,str(L/'fallback-prep'))
from hia_source_line_span_explicit import ExplicitSourceLineSpan
from hia_source_line_span_explicit import SCHEMA as LINE_SCHEMA,SOURCE_SHA256 as LINE_SOURCE,IMAGE_SHA256 as LINE_IMAGE,COMPILER_SHA256 as LINE_COMPILER,COLD_SHA256 as LINE_COLD

D=W/'adapter-proof';D.mkdir(exist_ok=False)
def digest(b):return sha256(b).hexdigest()
def file_sha(p):return digest(Path(p).read_bytes())
def req(check,message):
    if not check:raise AssertionError(message)
fixed={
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
for p,pin in fixed.values():req(file_sha(p)==pin,('prior exact mapped pin',p))
def bind_manifest(name,schema,source,source_sha,image,image_sha,compiler,cold,cold_sha,factory):
    p=D/(name+'.json')
    doc=dict(schema=schema,source_path=str(source),source_sha256=source_sha,image_path=str(image),image_sha256=image_sha,compiler_sha256=compiler,cold_report_path=str(cold),cold_report_sha256=cold_sha)
    p.write_text(json.dumps(doc,sort_keys=True)+'\n')
    return factory(str(p),file_sha(p))
reason=bind_manifest('reason',SCHEMA,W/'display_preflight_reason.hepta',SOURCE_SHA256,W/'proof/preflight-reason-first.image.bin',IMAGE_SHA256,COMPILER_SHA256,Path(artifact_paths['cold1999']),COLD_SHA256,ExplicitPreflightReason)
line=bind_manifest('line',LINE_SCHEMA,L/'source_line_span.hepta',LINE_SOURCE,L/'proof/line-span-first.image.bin',LINE_IMAGE,LINE_COMPILER,Path(artifact_paths['cold1953']),LINE_COLD,ExplicitSourceLineSpan)
roles={'renderer':'HEPTA_HIA_ASSEMBLY_RENDERER_MANIFEST','sha256':'HEPTA_HIA_SHA256_MANIFEST','preflight':'HEPTA_HIA_JSON_PREFLIGHT_MANIFEST','decode':'HEPTA_HIA_JSON_DECODE_MANIFEST','canonical':'HEPTA_HIA_JSON_CANONICAL_MANIFEST','positions':'HEPTA_HIA_JSON_SOURCE_POSITIONS_MANIFEST'}
def bundle(profile,keys):
    p=D/(profile+'.json')
    p.write_text(json.dumps({'schema':helpers.SCHEMA,'target':helpers.TARGET,'abi':helpers.ABI,'helpers':[{'selector':roles[k],'manifest_path':fixed[k][0],'manifest_sha256':fixed[k][1]} for k in keys]},sort_keys=True)+'\n')
    return p,file_sha(p)
bundles={'assembly-only':bundle('assembly-only',('renderer','sha256')),'assembly-and-json-positions':bundle('assembly-and-json-positions',tuple(roles))}
def kwargs(profile):
    b,d=bundles[profile]
    result=dict(helper_bundle=str(b),helper_sha256=d,profile=profile)
    for k in ('cli','core','parser','identity','diagnostic'):
        result[k+'_manifest'],result[k+'_sha256']=fixed[k]
    return result
def forbid(*a,**kw):raise AssertionError('hosted original owner entered under selected route')
def capture(fn):
    out,err=io.StringIO(),io.StringIO()
    with redirect_stdout(out),redirect_stderr(err):
        try:answer=('return',fn())
        except SystemExit as e:answer=('exit',e.code)
        except BaseException as e:answer=('error',type(e).__name__,str(e))
    return json.loads(json.dumps((answer,out.getvalue(),err.getvalue())))
@contextmanager
def selected_guards():
    with patch.dict(os.environ,environment({'PATH':''}),clear=True),ExitStack() as stack:
        for mod,names in ((hp,('_primitive_structure','_verify_function','_function_interfaces')),(asm,('_parse_assembly_document','_render_assembly_document')),(sm,('_source_name_reference','_source_map_document_reference','_locate_diagnostic_reference'))):
            for attr in names:stack.enter_context(patch.object(mod,attr,side_effect=forbid))
        stack.enter_context(patch.object(cli,'_reference_hia_main',side_effect=forbid))
        yield stack
counts={'reason':0,'line':0,'baseline_host_line':0}
def observed(obj,key,expected):
    original=obj._native._checked_default_entry
    def call(*args):
        n=obj._native
        req(digest(ctypes.string_at(n._image_address,n._image_size))==expected,'actual live exact mapping')
        matched=[]
        for row in Path('/proc/self/maps').read_text().splitlines():
            a,b=(int(x,16) for x in row.split()[0].split('-'))
            if a<=n._image_address and n._image_address+n._image_size<=b:matched.append(row.split()[1])
        req(len(matched)==1 and matched[0].startswith('r-x'),'actual immutable RX mapping')
        counts[key]+=1
        return original(*args)
    obj._native._checked_default_entry=call
observed(reason,'reason',IMAGE_SHA256);observed(line,'line',LINE_IMAGE)
raw_by_error={};effects=[];line_calls=[]
original_bind=diag.bind_assembly_diagnostic;original_document=diag.program_diagnostic;original_line=diag._line_span
initial_helpers=dict(helpers.HELPERS);initial_views=dict(helpers.FACTORY_VIEWS)
def baseline_line(raw,number):
    req(LOCAL_PURE_MAPPED_SOURCE_V1.get() is not None,'baseline mapped active')
    counts['baseline_host_line']+=1
    return original_line(raw,number)
def explicit_line(raw,number):
    owner=LOCAL_PURE_MAPPED_SOURCE_V1.get();req(owner is not None,'explicit line scope')
    before=counts['line'];span=line.span(owner,raw,number)
    line_calls.append({'number':number,'native_calls':counts['line']-before,'span':span})
    return span
def bind(error,raw,source_name,*,locations=None):
    result=original_bind(error,raw,source_name,locations=locations)
    req(result is error,'original refusal object identity')
    raw_by_error[id(error)]=(error,raw)
    return result
mismatch_control=False
def document(error,*,source_name=None):
    global mismatch_control
    baseline=original_document(error,source_name=source_name)
    owner=LOCAL_PURE_MAPPED_SOURCE_V1.get();req(owner is not None,'explicit refusal display scope')
    captured=raw_by_error.get(id(error))
    if captured is None:
        effects.append({'status':'no_captured_raw_retained'});return baseline
    req(captured[0] is error,'captured actual refusal')
    raw=captured[1]
    before=deepcopy((vars(error),error.args));before_doc=deepcopy(baseline)
    projected,effect=reason.project(owner,error,raw,baseline)
    req((vars(error),error.args)==before and baseline==before_doc,'original admission error or original display mutated')
    if effect['status']=='exact_preflight_display' and not mismatch_control:
        mismatch_control=True
        previous=counts['reason']
        try:reason.project(owner,error,raw+b'X',baseline)
        except ValueError:req(counts['reason']==previous,'wrong source fails before classifier')
        else:raise AssertionError('wrong source accepted')
        req((vars(error),error.args)==before,'mismatched control mutated refusal')
    effects.append({**effect,'actual_upstream_error_unchanged':True,'source_sha256':digest(raw) if type(raw) is bytes else None,'original':baseline,'projected':projected})
    return projected
def check_scope():
    req(not helpers.native_helpers_scope_active() and LOCAL_PURE_MAPPED_SOURCE_V1.get() is None and LOCAL_PURE_PARSER_SSA_V2.get() is None,'scope cleanup')
def three(profile,p,action):
    argv=[action,str(p)]
    with patch.dict(os.environ,environment({'PATH':''}),clear=True):ordinary=entry_outcome(argv)
    ordinary=json.loads(json.dumps(ordinary))
    start=counts['baseline_host_line']
    with selected_guards() as stack:
        stack.enter_context(patch.object(diag,'_line_span',new=baseline_line))
        baseline=capture(lambda:run_local_pure_mapped_cli(argv,**kwargs(profile)))
    baseline_calls=counts['baseline_host_line']-start;check_scope()
    before=dict(counts);first=len(effects);first_line=len(line_calls);raw_by_error.clear()
    with selected_guards() as stack:
        stack.enter_context(patch.object(diag,'_line_span',new=explicit_line))
        stack.enter_context(patch.object(diag,'bind_assembly_diagnostic',new=bind))
        stack.enter_context(patch.object(diag,'program_diagnostic',new=document))
        projected=capture(lambda:run_local_pure_mapped_cli(argv,**kwargs(profile)))
    check_scope();raw_by_error.clear()
    for outcome in (ordinary,baseline,projected):
        req(outcome[0]==['return',1 if action=='check-assembly' else 2],('all actual routes refuse',p.name,action,outcome[0]))
    req(counts['baseline_host_line']==before['baseline_host_line'],'no ordinary fallback under projected route')
    return {'profile':profile,'case':p.stem,'action':action,'ordinary_equals_baseline':ordinary==baseline,
            'ordinary_equals_projected':ordinary==projected,'baseline_equals_projected':baseline==projected,
            'ordinary':ordinary,'baseline':baseline,'projected':projected,'baseline_host_fallback_calls':baseline_calls,
            'projected_host_fallback_calls':counts['baseline_host_line']-before['baseline_host_line'],
            'projected_native_reason_calls':counts['reason']-before['reason'],'projected_native_line_calls':counts['line']-before['line'],
            'projection_effects':effects[first:],'line_calls':line_calls[first_line:]}
original_report=json.loads((L/'proof/REPORT.json').read_bytes())
rows=[]
for profile in bundles:
    for fixture in original_report['assembly_diagnostics']:
        p=L/'proof'/(fixture['case']+'.hia');req(file_sha(p)==fixture['source_sha256'],'exact fixture pin')
        for action in ('check-assembly','import-assembly','verify'):
            row=three(profile,p,action);rows.append(row)
            print(profile,p.stem,action,row['ordinary_equals_baseline'],row['ordinary_equals_projected'],flush=True)
# Adversarial actual selected refusal: original native fused scan may choose a
# different generic code than whole-UTF8 ordinary precedence. Keep that code
# and the real refusal; do not fabricate the ordinary code in display.
extra=[]
for label,raw in [('full-raw-cap-lexical',b'x'*(1<<20)),('mixed-code-conflict',b'x'*16385+b'\n\xff')]:
    p=D/(label+'.hia');p.write_bytes(raw)
    extra.append(three('assembly-only',p,'check-assembly'))
for profile in bundles:
    x=capture(lambda:run_local_pure_mapped_cli(['build',str(L/'proof/actual-eof.hia')],**kwargs(profile)))
    req(x[0][:2]==['error','ValueError'],'selected build still refused')
req(dict(helpers.HELPERS)==initial_helpers and dict(helpers.FACTORY_VIEWS)==initial_views,'no shared roster change')
reason.check_files();line.check_files();check_scope()
req(mismatch_control,'mismatched source control executed')
report={'schema':'hepta.hia.display-preflight-reason-projection.v1','status':'PASS_SCOPED_PROJECTION','exact_1999_current_mapped_rows':rows,'extra_adversarial_rows':extra,
        'baseline_ordinary_exact':sum(r['ordinary_equals_baseline'] for r in rows),
        'projected_ordinary_exact':sum(r['ordinary_equals_projected'] for r in rows),
        'baseline_projected_exact':sum(r['baseline_equals_projected'] for r in rows),
        'counts':counts,'wrong_source_refused_before_classifier':mismatch_control,'original_admission_errors_preserved':True,
        'scope_restored':True,'shared_roster_unchanged':True,'selected_host_line_fallback_calls':0,'product_files_modified':False,
        'unknown_grammar_not_invented':True,'line_span_header_gap_open':True}
(D/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('exact_1999_current_mapped_rows','extra_adversarial_rows')}),flush=True)
