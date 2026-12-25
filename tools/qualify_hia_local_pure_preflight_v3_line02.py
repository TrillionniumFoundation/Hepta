"""Actual old/new mapped/pretty/graph-display v3 plus HIALIN02 package proof."""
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
from hepta import hia_bare_return_reason_explicit as grammar
from hepta.hia_local_pure_graph_display_cli import run_local_pure_graph_display_cli
from hepta.hia_local_pure_graph_cli import _LOCAL_PURE_GRAPH_V1
from hepta.hia_json_graph_native import NativeGraphSerializer,IMAGE_SHA256 as GRAPH_IMAGE
from hia_bare_return_reason_cases import cases,source
from hepta import hia_assembly_preflight_diagnostic_v3 as parser3,hia_source_line_span_v2_explicit as line02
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
'pretty':'655f30a58e13670b6495fb9f219c3bb3ea66b4f448e840cc59dc68d88988d072',
'graph':'ae4c52a275c3147f53bcdecd09bead775ed4af510be43157bac4b20d0c726d75'}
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
    parser.add_argument('--mode',choices=('mapped','pretty','graph','both','all'),default='all')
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
    line2_path,line2_pin=manifest('line02',line02,'line02_image','cold2017')
    parser3_path,parser3_pin=manifest('parser-v3',parser3,'parser_v3_image','cold2017')
    reason_path,reason_pin=manifest('reason',reason,'reason_image','cold1999')
    req(file_sha(grammar.SOURCE)==grammar.SOURCE_SHA256,'direct grammar package resource')
    grammar_path,grammar_pin=manifest('grammar',grammar,'grammar_image','cold2017')
    bundles={}
    for profile,keys in [('assembly-only',('renderer','sha256')),('assembly-and-json-positions',tuple(ROLES))]:
        p=D/(profile+'.json');p.write_text(json.dumps({'schema':helpers.SCHEMA,'target':helpers.TARGET,'abi':helpers.ABI,
          'helpers':[{'selector':ROLES[k],'manifest_path':artifacts[k],'manifest_sha256':PIN[k]} for k in keys]},sort_keys=True)+'\n')
        bundles[profile]=str(p),file_sha(p)
    def kwargs(profile,route,selected=False):
        b,d=bundles[profile];result=dict(helper_bundle=b,helper_sha256=d,profile=profile)
        for k in ('cli','core','parser','identity','diagnostic'):
            result[k+'_manifest'],result[k+'_sha256']=artifacts[k],PIN[k]
        if route in ('pretty','graph'):
            for k in ('pretty','canonical'):result[k+'_manifest'],result[k+'_sha256']=artifacts[k],PIN[k]
        if route=='graph':result.update(graph_manifest=artifacts['graph'],graph_sha256=PIN['graph'])
        result.update(line_manifest=line_path,line_sha256=line_pin,reason_manifest=reason_path,reason_sha256=reason_pin)
        result.update(grammar_manifest=grammar_path,grammar_sha256=grammar_pin)
        if selected:result.update(parser_manifest=parser3_path,parser_sha256=parser3_pin,
                    line_manifest=line2_path,line_sha256=line2_pin,diagnostic_version=3)
        return result
    actions={'mapped':run_local_pure_mapped_display_cli,'pretty':run_local_pure_pretty_display_cli,'graph':run_local_pure_graph_display_cli}
    native_counts={'reason':0,'line':0,'grammar':0,'graph':0,'parser_v3':0};effects=[];closed=[];control_checks=[];lexical_witness={};native_refusals=[]
    original_project=reason.ExplicitPreflightReason.project
    def observe_project(self,owner,error,raw,diagnostic):
        before=deepcopy((vars(error),error.args));baseline=deepcopy(diagnostic)
        lexical_before=native_counts['reason']
        projected,effect=original_project(self,owner,error,raw,diagnostic)
        req((vars(error),error.args)==before and diagnostic==baseline,'display changed actual original refusal')
        if effect['status']=='unknown_grammar_retained':
            req(effect.get('reason')==0 and native_counts['reason']==lexical_before+1,'actual selected lexical native reason0 required')
        native_reason=getattr(error,'native_diagnostic_reason',None)
        if native_reason in range(2,7):
            req(effect['status']=='retain_specific_native_reason' and diagnostic==projected,
                'specific native v3 refusal must not be posthoc projected')
            witnesses=[x for x in native_refusals if x['source_sha256']==digest(raw)]
            req(witnesses and witnesses[-1]['reason']==native_reason and witnesses[-1]['line']==(error.line or 0),
                'actual native preflight reason/source/line witness')
            if not control_checks:
                prev=native_counts['line']
                for b,num in ((b'x'*(1<<20),1),(b'\n'*(1<<20),(1<<20)+1)):
                    span=owner.display_companion.line_span(owner,b,num)
                    req(span is not None and span['line']==num,'actual complete raw cap span')
                req(native_counts['line']==prev+2,'actual HIALIN02 full cap calls')
                prev=native_counts['line']
                for b,num in ((b'x'*((1<<20)+1),1),(b'x',1<<64)):
                    try:owner.display_companion.line_span(owner,b,num)
                    except line.ExplicitSourceLineSpanUnsupported:req(native_counts['line']==prev,'unsupported before invocation')
                    else:raise AssertionError('new full cap/u64 unsupported was admitted')
                control_checks.append('full-raw-cap-and-empty-final-actual-then-oversize-refusal')
        lexical_witness[id(error)]=(error,raw,projected,effect,native_counts['reason']-lexical_before)
        return projected,effect
    original_grammar=grammar.ExplicitBareReturnReason.project_after_lexical
    def observe_grammar(self,owner,error,raw,diagnostic,effect):
        before=deepcopy((vars(error),error.args));before_doc=deepcopy(diagnostic)
        witness=lexical_witness.pop(id(error))
        req(witness[0] is error and witness[1]==raw and witness[2] is diagnostic and witness[3] is effect,'actual exact preceding lexical witness')
        if effect['status']=='unknown_grammar_retained':req(witness[4]==1 and effect['reason']==0,'actual native lexical reason0')
        result,grammar_effect=original_grammar(self,owner,error,raw,diagnostic,effect)
        req((vars(error),error.args)==before and diagnostic==before_doc,'grammar display mutated original refusal')
        if grammar_effect['status']=='exact_bare_return_display':
            req(effect['status']=='unknown_grammar_retained' and effect['reason']==0 and error.code=='E_HIA_ASSEMBLY'
                and grammar_effect['line']==error.line and result['code']==error.code,'exact generic original code/line')
        effects.append({'lexical':effect,'grammar':grammar_effect,'original_error_unchanged':True,'source_sha256':digest(raw) if type(raw) is bytes else None})
        return result,grammar_effect
    original_graph=NativeGraphSerializer.serialize
    def observe_graph(self,*args,**kwargs):
        req(digest(ctypes.string_at(self._image_address,self._image_size))==GRAPH_IMAGE,'live exact graph bytes')
        ranges=[]
        for r in Path('/proc/self/maps').read_text().splitlines():
            start,end=(int(x,16) for x in r.split()[0].split('-'))
            if start<=self._image_address and self._image_address+self._image_size<=end:ranges.append(r.split()[1])
        req(len(ranges)==1 and ranges[0].startswith('r-x'),'actual graph RX')
        native_counts['graph']+=1
        return original_graph(self,*args,**kwargs)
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
    parser_init=parser3.NativeAssemblyPreflightDiagnosticV3.__init__
    def observe_parser(self,*args,**kwargs):
        parser_init(self,*args,**kwargs)
        original=self._entry
        def invoke(inp,size,out,cap,work,ws):
            req(digest(ctypes.string_at(self._image_address,self._image_size))==parser3.IMAGE_SHA256,'actual parser RX bytes')
            ranges=[]
            for row in Path('/proc/self/maps').read_text().splitlines():
                lo,hi=(int(x,16) for x in row.split()[0].split('-'))
                if lo<=self._image_address and self._image_address+self._image_size<=hi:ranges.append(row.split()[1])
            req(len(ranges)==1 and ranges[0].startswith('r-x'),'actual parser RX')
            raw=ctypes.string_at(inp,size)
            returned=original(inp,size,out,cap,work,ws)
            req(ctypes.string_at(inp,size)==raw,'actual parser raw preimage')
            import struct
            phase,line_at,version,reason_at=(struct.unpack_from('<Q',work,offset)[0] for offset in (48,112,208,240))
            native_counts['parser_v3']+=1
            native_refusals.append(dict(source_sha256=digest(raw),source_bytes=size,status=returned,
                reason=reason_at,line=line_at,version=version,phase=phase))
            return returned
        self._entry=invoke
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
            and LOCAL_PURE_PARSER_SSA_V2.get() is None and LOCAL_PURE_PRETTY_JSON_V1.get() is None and _LOCAL_PURE_GRAPH_V1.get() is None,'scope restoration')
    def execute(profile,p,action,route,positive=False):
        argv=[action,str(p)]
        with patch.dict(os.environ,environment(),clear=True):ordinary=capture(lambda:cli.hia_main(argv))
        with selected_guards() as stack:
            stack.enter_context(patch.object(diag,'_line_span',side_effect=forbid))
            if route=='graph':
                stack.enter_context(patch('hepta.hia_local_pure_pretty_cli._compact_graph_wire',side_effect=forbid))
            baseline=capture(lambda:actions[route](argv,**kwargs(profile,route)))
        check_scope();first=len(effects);before=dict(native_counts);lexical_witness.clear()
        with selected_guards() as stack:
            stack.enter_context(patch.object(diag,'_line_span',side_effect=forbid))
            stack.enter_context(patch.object(reason.ExplicitPreflightReason,'project',new=observe_project))
            stack.enter_context(patch.object(reason.ExplicitPreflightReason,'__init__',new=observe_init(reason.ExplicitPreflightReason,'reason',reason.IMAGE_SHA256)))
            stack.enter_context(patch.object(line02.ExplicitSourceLineSpanV2,'__init__',new=observe_init(line02.ExplicitSourceLineSpanV2,'line',line02.IMAGE_SHA256)))
            stack.enter_context(patch.object(parser3.NativeAssemblyPreflightDiagnosticV3,'__init__',new=observe_parser))
            stack.enter_context(patch.object(grammar.ExplicitBareReturnReason,'__init__',new=observe_init(grammar.ExplicitBareReturnReason,'grammar',grammar.IMAGE_SHA256)))
            stack.enter_context(patch.object(grammar.ExplicitBareReturnReason,'project_after_lexical',new=observe_grammar))
            stack.enter_context(patch.object(LocalPureDisplayBinding,'close',new=close))
            if route=='graph':
                stack.enter_context(patch('hepta.hia_local_pure_pretty_cli._compact_graph_wire',side_effect=forbid))
                stack.enter_context(patch.object(NativeGraphSerializer,'serialize',new=observe_graph))
            projected=capture(lambda:actions[route](argv,**kwargs(profile,route,True)))
        check_scope();req(not lexical_witness,'each actual lexical effect consumed by grammar owner')
        for outcome in (ordinary,baseline,projected):
            req(outcome[0]==['return',0 if positive else (1 if action=='check-assembly' else 2)],('actual status preserved',p.name,action,outcome[0]))
        return {'case':p.stem,'route':route,'profile':profile,'action':action,
          'ordinary':ordinary,'baseline':baseline,'projected':projected,
          'ordinary_equals_baseline':ordinary==baseline,'ordinary_equals_projected':ordinary==projected,
          'baseline_equals_projected':baseline==projected,'effects':effects[first:],
          'native_calls':{k:native_counts[k]-before[k] for k in before}}
    rows=[];extra=[];positives=[]
    selected_routes=['mapped','pretty','graph'] if a.mode=='all' else (['mapped','pretty'] if a.mode=='both' else [a.mode])
    for route in selected_routes:
        for profile in bundles:
            for p in fixtures:
                for action in ('check-assembly','import-assembly','verify'):
                    row=execute(profile,p,action,route)
                    rows.append(row);print(row['route'],profile,p.stem,action,row['ordinary_equals_projected'],flush=True)
        unknown_names={'ret-tab-separator','ret-inline-comment-v2','ret-open-paren','earlier-invalid-op-operand','earlier-bad-const-json','prior-block-terminated','v1-comment-lead'}
        unknown_controls=[(name,raw) for name,raw,pos in cases(a.fixtures) if name in unknown_names and not pos]
        req(len(unknown_controls)==len(unknown_names),'exact adversarial unknown control count')
        for name,raw in [('full-raw-cap-lexical',b'x'*(1<<20)),('mixed-code-conflict',b'x'*16385+b'\n\xff'),('mixed-control',b'x'*16385+b'\n\x00'),('mixed-bom',b'x'*16385+b'\n\xef\xbb\xbf'),('mixed-cr-rows',b'a\rb'+b'\n'*16384),('mixed-rows-utf8',b'\n'*16384+b'\xff'),*unknown_controls]:
            p=D/(name+'.hia')
            if not p.exists():p.write_bytes(raw)
            extra.append(execute('assembly-only',p,'check-assembly',route))
        for profile in bundles:
            for version in (1,2):
                p=D/('valid-canonical-v'+str(version)+'.hia')
                if not p.exists():p.write_bytes(source(version=version,ops=False,target=b'  ret(a)'))
                for action in ('check-assembly','import-assembly','verify'):
                    positives.append(execute(profile,p,action,route,True))
    for mode in selected_routes:
        selected=[r for r in rows if r['route']==mode]
        req(len(selected)==78,'complete original CLI matrix')
        req(all(r['ordinary_equals_baseline'] and r['ordinary_equals_projected'] for r in selected),'all original actual grammar display rows match')
    for row in extra:
        if row['case'] in unknown_names:req(row['baseline_equals_projected'],'unknown grammar unchanged')
        else:req(row['ordinary_equals_projected'],('native lexical precedence exact',row['case']))
    req(all(r['baseline_equals_projected'] for r in positives),'valid actual independent Core routes exact old/new')
    if 'graph' in selected_routes:
        req(all(r['native_calls']['graph']>0 for r in rows+extra+positives if r['route']=='graph'),'actual graph same selected invocation')
    req(len(closed)==len(rows)+len(extra)+len(positives) and dict(helpers.HELPERS)==initial_helpers and dict(helpers.FACTORY_VIEWS)==initial_views,'closed scope and rosters')
    req(control_checks==['full-raw-cap-and-empty-final-actual-then-oversize-refusal'],'actual selected controls')
    for route in selected_routes:
        v=capture(lambda:actions[route](['build',str(fixtures[0])],**kwargs('assembly-only',route,True)))
        req(v[0][:2]==['error','ValueError'],'selected build still refused')
    report={'schema':'hepta.hia.local-preflight-v3-line02-package-proof.v1','status':'PASS','route_rows':rows,'extra_controls':extra,'positive_rows':positives,'actual_v3_records':native_refusals,'native_calls':native_counts,
       'line_source_sha256':file_sha(line.SOURCE),'reason_source_sha256':file_sha(reason.SOURCE),
       'selected_host_line_fallback_calls':0,'original_admission_errors_preserved':True,
       'closed_bindings':len(closed),'scope_restored':True,'original_roster_unchanged':True,
       'line_header_capacity_gap_open_for_v2_only':True,'line02_full_raw_cap':1048576,'unknown_grammar_reason_not_invented':True,'actual_selected_controls':control_checks,
       'ordinary_default_changed':False,'production_admission_changed':False,'root_product_files_modified':False,'grammar_source_sha256':grammar.SOURCE_SHA256,'grammar_image_sha256':grammar.IMAGE_SHA256,'grammar_generic_parity_claimed':False}
    (D/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('route_rows','extra_controls','positive_rows','actual_v3_records')},sort_keys=True))
if __name__=='__main__':main()
