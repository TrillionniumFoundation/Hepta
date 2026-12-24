"""Unmodified actual mapped owner readback against explicit adapter projection."""
from pathlib import Path
from hashlib import sha256
from contextlib import ExitStack,redirect_stdout,redirect_stderr
from unittest.mock import patch
import io,json,os
from hepta import hia_native_helpers as helpers,hia_diagnostics as diag,cli
from hepta import hia_program as hp,hia_agent_assembly as asm,hia_source_map as sm
from hepta.hia_local_pure_mapped_cli import run_local_pure_mapped_cli
from hepta.hia_producer_scope_state import LOCAL_PURE_MAPPED_SOURCE_V1,LOCAL_PURE_PARSER_SSA_V2
from tests.test_hia_cli_native import environment,entry_outcome
artifact_paths=json.loads(Path(os.environ['HIA_LINE_SPAN_ARTIFACT_PATHS']).read_text())
W=Path(__file__).resolve().parent.parent;D=W/'fallback-proof'
def sha(p):return sha256(Path(p).read_bytes()).hexdigest()
report=json.loads((D/'REPORT.json').read_bytes())
data={
'cli':artifact_paths['cli'],
'core':artifact_paths['core'],
'parser':artifact_paths['parser'],
'identity':artifact_paths['identity'],
'diagnostic':artifact_paths['diagnostic']}
pins={
'cli':'1b2a4680387d752633cd5db7195c7f0f93b3a83bb90e8309098db04408b37169',
'core':'d37c90d215716c3a9a3db683644f7f145f789dae742892ef352f1b38ac71e208',
'parser':'eedf028b5251bb310d3d89c2dc021cec5321df5abc7ee710143687882bd3c20e',
'identity':'d12626f3945bb8fc6c2842c824f2e9a1dff0b052f49d373337c2fe8bc0ffd06b',
'diagnostic':'1e87ef80a73bd3fbcd3fdea9efc18be1c99c27c955b587836f548f62a9a9bd99'}
assert all(sha(p)==pins[k] for k,p in data.items())
def kwargs(profile):
    b=D/(profile+'.json')
    result=dict(helper_bundle=str(b),helper_sha256=sha(b),profile=profile)
    for k,p in data.items():result[k+'_manifest'],result[k+'_sha256']=p,pins[k]
    return result
def forbid(*a,**kw):raise AssertionError('original hosted owner entered under mapped baseline')
def capture(fn):
    out,err=io.StringIO(),io.StringIO()
    with redirect_stdout(out),redirect_stderr(err):
        try:answer=('return',fn())
        except SystemExit as exc:answer=('exit',exc.code)
        except BaseException as exc:answer=('error',type(exc).__name__,str(exc))
    return json.loads(json.dumps((answer,out.getvalue(),err.getvalue())))
base=[];calls=[];ordinary=diag._line_span
def observed(raw,line):
    assert LOCAL_PURE_MAPPED_SOURCE_V1.get() is not None
    result=ordinary(raw,line)
    calls.append({'line':line,'raw_sha256':sha256(raw).hexdigest() if type(raw) is bytes else None,'span':result})
    return result
for row in report['cli_rows']:
    p=W/'proof'/(row['case']+'.hia');argv=[row['action'],str(p)]
    with patch.dict(os.environ,environment({'PATH':''}),clear=True),ExitStack() as stack:
        for mod,names in ((hp,('_primitive_structure','_verify_function','_function_interfaces')),(asm,('_parse_assembly_document','_render_assembly_document')),(sm,('_source_name_reference','_source_map_document_reference','_locate_diagnostic_reference'))):
            for attr in names:stack.enter_context(patch.object(mod,attr,side_effect=forbid))
        stack.enter_context(patch.object(cli,'_reference_hia_main',side_effect=forbid))
        stack.enter_context(patch.object(diag,'_line_span',new=observed))
        start=len(calls);baseline=capture(lambda:run_local_pure_mapped_cli(argv,**kwargs(row['profile'])))
    actual=calls[start:];projected=[{k:v for k,v in item.items() if k!='native_calls'} for item in row['fallback_calls']]
    base.append({'profile':row['profile'],'case':row['case'],'action':row['action'],
                 'mapped_baseline_equals_projected':baseline==row['selected'],
                 'fallback_calls_equal':actual==projected,
                 'ordinary_equals_mapped_baseline':baseline==row['reference'],
                 'baseline':baseline,'fallback':actual})
    assert not helpers.native_helpers_scope_active() and LOCAL_PURE_MAPPED_SOURCE_V1.get() is None and LOCAL_PURE_PARSER_SSA_V2.get() is None
# Unchanged SDK/4 CLI ordinary refusal documents remain in #1993 raw fixture proof.
assert len(base)==78 and all(x['mapped_baseline_equals_projected'] and x['fallback_calls_equal'] for x in base)
r={'status':'PASS_EXACT_MAPPED_BASELINE','rows':base,'all_scoped_adapter_diagnostics_equal_unmodified_mapped_baseline':True,'ordinary_reference_parity_count':sum(x['ordinary_equals_mapped_baseline'] for x in base),'upstream_ordinary_difference_count':sum(not x['ordinary_equals_mapped_baseline'] for x in base),'baseline_actual_host_fallback_calls':len(calls),'selected_adapter_host_fallback_calls':0,'default_changed':False}
(D/'BASELINE.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:v for k,v in r.items() if k!='rows'}))
