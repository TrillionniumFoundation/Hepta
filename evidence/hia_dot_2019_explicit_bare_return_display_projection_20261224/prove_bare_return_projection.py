"""Current actual mapped/pretty package routes with separate grammar display projection."""
from pathlib import Path
from hashlib import sha256
from copy import deepcopy
from contextlib import contextmanager,ExitStack,redirect_stdout,redirect_stderr
from unittest.mock import patch
import argparse,ctypes,io,json,os
from hepta import hia_diagnostics as diag,hia_native_helpers as helpers,cli
from hepta import hia_program as hp,hia_agent_assembly as asm,hia_source_map as sm
from hepta.hia_local_pure_mapped_cli import run_local_pure_mapped_cli
from hepta.hia_local_pure_pretty_cli import run_local_pure_pretty_cli
from hepta.hia_local_pure_display_cli import run_local_pure_mapped_display_cli,run_local_pure_pretty_display_cli,LocalPureDisplayBinding
from hepta.hia_producer_scope_state import LOCAL_PURE_MAPPED_SOURCE_V1,LOCAL_PURE_PARSER_SSA_V2,LOCAL_PURE_PRETTY_JSON_V1
from hepta import hia_display_preflight_reason_explicit as reason,hia_source_line_span_explicit as line
import hia_bare_return_reason_explicit as grammar
from bare_return_reason_cases import cases
PIN={
'cli':'1b2a4680387d752633cd5db7195c7f0f93b3a83bb90e8309098db04408b37169',
'core':'d37c90d215716c3a9a3db683644f7f145f789dae742892ef352f1b38ac71e208',
'parser':'eedf028b5251bb310d3d89c2dc021cec5321df5abc7ee710143687882bd3c20e',
'renderer':'15ff791a65268dbf6baa9ba3aacaa65c1db6e09a617fea344c05a6c3b7a96df9',
'sha256':'3b307d35f0789cc3fa8e9a2cce07a3a5ff5ec04c6e86608a1ee41ce06f27d30f',
'preflight':'fa06f81aeb31b0deabc563a8b8af42b2f3ded51c1f6bdfc289428cb5b2953716',
'decode':'4b71ef4f787e6f275e6f1826e6f90bca730f78f3a3540a8dadad80b1e0826e4b',
'canonical':'b1617da3773c511378258747f971cb87c27a7259bff594e493cded4291954cb2',
'positions':'2fb8c9e0178ba58c74d73dd32ce951d439ed3e13e7f31414405ebdffe1eab0f8',
'identity':'d12626f3945bb8fc6c2842c824f2e9a1dff0b052f49d373337c2fe8bc0ffd06b',
'diagnostic':'1e87ef80a73bd3fbcd3fdea9efc18be1c99c27c955b587836f548f62a9a9bd99',
'pretty':'655f30a58e13670b6495fb9f219c3bb3ea66b4f448e840cc59dc68d88988d072'}
ROLES={'renderer':'HEPTA_HIA_ASSEMBLY_RENDERER_MANIFEST','sha256':'HEPTA_HIA_SHA256_MANIFEST','preflight':'HEPTA_HIA_JSON_PREFLIGHT_MANIFEST','decode':'HEPTA_HIA_JSON_DECODE_MANIFEST','canonical':'HEPTA_HIA_JSON_CANONICAL_MANIFEST','positions':'HEPTA_HIA_JSON_SOURCE_POSITIONS_MANIFEST'}

def digest(b):return sha256(b).hexdigest()
def file_sha(p):return digest(Path(p).read_bytes())
def req(check,message):
    if not check:raise AssertionError(message)
def forbid(*a,**k):raise AssertionError('retained hosted owner under explicit package route')
def capture(fn):
    out,err=io.StringIO(),io.StringIO()
    with redirect_stdout(out),redirect_stderr(err):
        try:answer=('return',fn())
        except SystemExit as e:answer=('exit',e.code)
        except BaseException as e:answer=('error',type(e).__name__,str(e))
    return json.loads(json.dumps((answer,out.getvalue(),err.getvalue())))
def environment():
    return {**{k:v for k,v in os.environ.items() if not k.startswith('HEPTA_HIA_')},
        'COLUMNS':'80','LINES':'24','TERM':'dumb','PYTHON_COLORS':'0','NO_COLOR':'','FORCE_COLOR':'','PATH':''}
@contextmanager
def selected_guards():
    with patch.dict(os.environ,environment(),clear=True),ExitStack() as stack:
        for mod,names in ((hp,('_primitive_structure','_verify_function','_function_interfaces')),(asm,('_parse_assembly_document','_render_assembly_document')),(sm,('_source_name_reference','_source_map_document_reference','_locate_diagnostic_reference'))):
            for attr in names:stack.enter_context(patch.object(mod,attr,side_effect=forbid))
        stack.enter_context(patch.object(cli,'_reference_hia_main',side_effect=forbid))
        yield stack

def main():
    parser=argparse.ArgumentParser()
    for name in ('artifacts','fixtures','prior-report','output'):
        parser.add_argument('--'+name,type=lambda x:Path(x).resolve(),required=True)
    parser.add_argument('--mode',choices=('mapped','pretty','both'),default='both')
    a=parser.parse_args();artifacts=json.loads(a.artifacts.read_text());D=a.output;D.mkdir(exist_ok=False)
    for k,pin in PIN.items():req(file_sha(artifacts[k])==pin,('exact original local component pin',k))
    req(file_sha(line.SOURCE)==line.SOURCE_SHA256 and file_sha(reason.SOURCE)==reason.SOURCE_SHA256,'direct package resources')
    def manifest(name,module,image,cold):
        p=D/(name+'.json')
        doc=dict(schema=module.SCHEMA,source_sha256=module.SOURCE_SHA256,image_path=artifacts[image],
             image_sha256=module.IMAGE_SHA256,compiler_sha256=module.COMPILER_SHA256,
             cold_report_path=artifacts[cold],cold_report_sha256=module.COLD_SHA256)
        p.write_text(json.dumps(doc,sort_keys=True)+'\n');return str(p),file_sha(p)
    line_path,line_pin=manifest('line',line,'line_image','cold1953')
    reason_path,reason_pin=manifest('reason',reason,'reason_image','cold1999')
    bundles={}
    for profile,keys in [('assembly-only',('renderer','sha256')),('assembly-and-json-positions',tuple(ROLES))]:
        p=D/(profile+'.json');p.write_text(json.dumps({'schema':helpers.SCHEMA,'target':helpers.TARGET,'abi':helpers.ABI,
          'helpers':[{'selector':ROLES[k],'manifest_path':artifacts[k],'manifest_sha256':PIN[k]} for k in keys]},sort_keys=True)+'\n')
        bundles[profile]=str(p),file_sha(p)
    def kwargs(profile,pretty=False,display=False):
        b,d=bundles[profile];result=dict(helper_bundle=b,helper_sha256=d,profile=profile)
        for k in ('cli','core','parser','identity','diagnostic'):
            result[k+'_manifest'],result[k+'_sha256']=artifacts[k],PIN[k]
        if pretty:
            for k in ('pretty','canonical'):result[k+'_manifest'],result[k+'_sha256']=artifacts[k],PIN[k]
        if display:
            result.update(line_manifest=line_path,line_sha256=line_pin,reason_manifest=reason_path,reason_sha256=reason_pin)
        return result
    grammar_path=D/'grammar.json'
    grammar_path.write_text(json.dumps(dict(schema=grammar.SCHEMA,source_path=artifacts['grammar_source'],source_sha256=grammar.SOURCE_SHA256,
        image_path=artifacts['grammar_image'],image_sha256=grammar.IMAGE_SHA256,compiler_sha256=grammar.COMPILER_SHA256,
        cold_report_path=artifacts['cold2017'],cold_report_sha256=grammar.COLD_SHA256),sort_keys=True)+'\n')
    grammar_binding=grammar.ExplicitBareReturnReason(str(grammar_path),file_sha(grammar_path))
    native_counts={'reason':0,'line':0,'grammar':0};effects=[];closed=[];control_checks=[]
    grammar_native=grammar_binding._native;grammar_entry=grammar_native._checked_default_entry
    def observe_grammar(*args):
        n=grammar_native
        req(digest(ctypes.string_at(n._image_address,n._image_size))==grammar.IMAGE_SHA256,'exact live grammar image')
        rows=[]
        for r in Path('/proc/self/maps').read_text().splitlines():
            start,end=(int(x,16) for x in r.split()[0].split('-'))
            if start<=n._image_address and n._image_address+n._image_size<=end:rows.append(r.split()[1])
        req(len(rows)==1 and rows[0].startswith('r-x'),'actual grammar RX mapping')
        native_counts['grammar']+=1
        return grammar_entry(*args)
    grammar_native._checked_default_entry=observe_grammar
    original_project=reason.ExplicitPreflightReason.project
    def observe_project(self,owner,error,raw,diagnostic):
        before=deepcopy((vars(error),error.args));baseline=deepcopy(diagnostic)
        lexical_before=native_counts['reason']
        projected,effect=original_project(self,owner,error,raw,diagnostic)
        req((vars(error),error.args)==before and diagnostic==baseline,'display changed actual original refusal')
        if effect['status']=='unknown_grammar_retained':
            req(effect.get('reason')==0 and native_counts['reason']==lexical_before+1,'actual selected lexical native reason0 required')
        if effect['status']=='exact_preflight_display' and not control_checks:
            previous=dict(native_counts)
            try:original_project(self,owner,error,raw+b'X',diagnostic)
            except ValueError:req(native_counts==previous,'wrong raw source refused before classifier')
            else:raise AssertionError('wrong source passed explicit display')
            req((vars(error),error.args)==before and diagnostic==baseline,'wrong-source control altered original')
            control_checks.append('wrong-source-refused-before-classifier')
            companion=owner.display_companion
            for raw_control,line_control in ((b'x'*(line.MAX_SOURCE+1),1),(b'x'*(1<<20),1),(b'x',line.MAX_LINE+1)):
                try:companion.line_span(owner,raw_control,line_control)
                except line.ExplicitSourceLineSpanUnsupported:req(native_counts==previous,'line cap refusal executed candidate')
                else:raise AssertionError('line capacity control unexpectedly admitted')
            control_checks.append('line-header-gap-and-u64-refused-before-native')
        unchanged_lexical=deepcopy(projected)
        result,grammar_effect=grammar_binding.project_after_lexical(owner,error,raw,projected,effect)
        req((vars(error),error.args)==before and diagnostic==baseline and projected==unchanged_lexical,'grammar display mutated original refusal or lexical display')
        if grammar_effect['status']=='exact_bare_return_display':
            req(effect['status']=='unknown_grammar_retained' and effect['reason']==0 and error.code=='E_HIA_ASSEMBLY'
                and grammar_effect['line']==error.line and result['code']==error.code,'exact generic original code/line')
        effects.append({'lexical':effect,'grammar':grammar_effect,'original_error_unchanged':True,'source_sha256':digest(raw) if type(raw) is bytes else None})
        return result,effect
    def observe_init(cls,key,image_sha):
        original=cls.__init__
        def wrapped(self,*args,**kwargs):
            original(self,*args,**kwargs)
            native=self._native;entry=native._checked_default_entry
            def checked(*args):
                req(digest(ctypes.string_at(native._image_address,native._image_size))==image_sha,'exact live image bytes')
                rows=[]
                for r in Path('/proc/self/maps').read_text().splitlines():
                    start,end=(int(x,16) for x in r.split()[0].split('-'))
                    if start<=native._image_address and native._image_address+native._image_size<=end:rows.append(r.split()[1])
                req(len(rows)==1 and rows[0].startswith('r-x'),'actual RX mapping')
                native_counts[key]+=1
                return entry(*args)
            native._checked_default_entry=checked
        return wrapped
    orig_close=LocalPureDisplayBinding.close
    def close(self):
        try:return orig_close(self)
        finally:
            req(self._closed and not self._raw,'explicit source display closure')
            closed.append(True)
    initial_helpers=dict(helpers.HELPERS);initial_views=dict(helpers.FACTORY_VIEWS)
    prior=json.loads(a.prior_report.read_bytes())
    fixtures=[]
    for r in prior['assembly_diagnostics']:
        p=a.fixtures/(r['case']+'.hia')
        req(file_sha(p)==r['source_sha256'],'exact original fixture pin')
        fixtures.append(p)
    req(len(fixtures)==13,'prior original fixtures')
    def check_scope():
        req(not helpers.native_helpers_scope_active() and LOCAL_PURE_MAPPED_SOURCE_V1.get() is None
            and LOCAL_PURE_PARSER_SSA_V2.get() is None and LOCAL_PURE_PRETTY_JSON_V1.get() is None,'scope restoration')
    def execute(profile,p,action,pretty):
        argv=[action,str(p)]
        with patch.dict(os.environ,environment(),clear=True):ordinary=capture(lambda:cli.hia_main(argv))
        with selected_guards() as stack:
            stack.enter_context(patch.object(diag,'_line_span',side_effect=forbid))
            run=run_local_pure_pretty_display_cli if pretty else run_local_pure_mapped_display_cli
            baseline=capture(lambda:run(argv,**kwargs(profile,pretty,True)))
        check_scope();first=len(effects);before=dict(native_counts)
        with selected_guards() as stack:
            stack.enter_context(patch.object(diag,'_line_span',side_effect=forbid))
            stack.enter_context(patch.object(reason.ExplicitPreflightReason,'project',new=observe_project))
            stack.enter_context(patch.object(reason.ExplicitPreflightReason,'__init__',new=observe_init(reason.ExplicitPreflightReason,'reason',reason.IMAGE_SHA256)))
            stack.enter_context(patch.object(line.ExplicitSourceLineSpan,'__init__',new=observe_init(line.ExplicitSourceLineSpan,'line',line.IMAGE_SHA256)))
            stack.enter_context(patch.object(LocalPureDisplayBinding,'close',new=close))
            run=run_local_pure_pretty_display_cli if pretty else run_local_pure_mapped_display_cli
            projected=capture(lambda:run(argv,**kwargs(profile,pretty,True)))
        check_scope()
        for outcome in (ordinary,baseline,projected):
            req(outcome[0]==['return',1 if action=='check-assembly' else 2],('all actual refusals',p.name,action,outcome[0]))
        return {'case':p.stem,'route':'pretty' if pretty else 'mapped','profile':profile,'action':action,
          'ordinary':ordinary,'baseline':baseline,'projected':projected,
          'ordinary_equals_baseline':ordinary==baseline,'ordinary_equals_projected':ordinary==projected,
          'baseline_equals_projected':baseline==projected,'effects':effects[first:],
          'native_calls':{k:native_counts[k]-before[k] for k in before}}
    rows=[];extra=[]
    for pretty in ([False,True] if a.mode=='both' else [a.mode=='pretty']):
        for profile in bundles:
            for p in fixtures:
                for action in ('check-assembly','import-assembly','verify'):
                    row=execute(profile,p,action,pretty)
                    rows.append(row);print(row['route'],profile,p.stem,action,row['ordinary_equals_projected'],flush=True)
        unknown_names={'ret-tab-separator','ret-inline-comment-v2','ret-open-paren','earlier-invalid-op-operand','earlier-bad-const-json','prior-block-terminated','v1-comment-lead'}
        unknown_controls=[(name,raw) for name,raw,pos in cases(a.fixtures) if name in unknown_names and not pos]
        req(len(unknown_controls)==len(unknown_names),'exact adversarial unknown control count')
        for name,raw in [('full-raw-cap-lexical',b'x'*(1<<20)),('mixed-code-conflict',b'x'*16385+b'\n\xff'),*unknown_controls]:
            p=D/(name+'.hia')
            if not p.exists():p.write_bytes(raw)
            extra.append(execute('assembly-only',p,'check-assembly',pretty))
    for mode in {r['route'] for r in rows}:
        selected=[r for r in rows if r['route']==mode]
        req(len(selected)==78,'complete original CLI matrix')
        req(sum(r['ordinary_equals_baseline'] for r in selected)==66,'exact existing lexical baseline')
        req({r['case'] for r in selected if not r['ordinary_equals_baseline']}=={'actual-syntax-1','actual-syntax-2'},'exact prior grammar residuals')
        req(sum(r['ordinary_equals_projected'] for r in selected)==78,'all original actual grammar display rows match')
        req(sum(r['baseline_equals_projected'] for r in selected)==66,'only actual 12 grammar rows changed')
    for r in extra:
        req(r['baseline_equals_projected'],'all bounded unknown/lexical/code conflict controls preserve package display')
        if r['case']=='full-raw-cap-lexical':req(r['ordinary_equals_projected'],'full raw preflight exact')
        if r['case']=='mixed-code-conflict':req(not r['ordinary_equals_projected'],'original code conflict remains')
    req(len(closed)==len(rows)+len(extra) and dict(helpers.HELPERS)==initial_helpers and dict(helpers.FACTORY_VIEWS)==initial_views,'closed scope and rosters')
    req(control_checks==['wrong-source-refused-before-classifier','line-header-gap-and-u64-refused-before-native'],'two actual selected controls')
    for pretty in ([False,True] if a.mode=='both' else [a.mode=='pretty']):
        run=run_local_pure_pretty_display_cli if pretty else run_local_pure_mapped_display_cli
        v=capture(lambda:run(['build',str(fixtures[0])],**kwargs('assembly-only',pretty,True)))
        req(v[0][:2]==['error','ValueError'],'selected build still refused')
    report={'schema':'hepta.hia.explicit-bare-return-display-projection.v1','status':'PASS','route_rows':rows,'extra_controls':extra,'native_calls':native_counts,
       'line_source_sha256':file_sha(line.SOURCE),'reason_source_sha256':file_sha(reason.SOURCE),
       'selected_host_line_fallback_calls':0,'original_admission_errors_preserved':True,
       'closed_bindings':len(closed),'scope_restored':True,'original_roster_unchanged':True,
       'line_header_capacity_gap_open':True,'unknown_grammar_reason_not_invented':True,'actual_selected_controls':control_checks,
       'ordinary_default_changed':False,'production_admission_changed':False,'root_product_files_modified':False,'grammar_source_sha256':grammar.SOURCE_SHA256,'grammar_image_sha256':grammar.IMAGE_SHA256,'grammar_generic_parity_claimed':False}
    grammar_binding.check_files()
    (D/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('route_rows','extra_controls')},sort_keys=True))
if __name__=='__main__':main()
