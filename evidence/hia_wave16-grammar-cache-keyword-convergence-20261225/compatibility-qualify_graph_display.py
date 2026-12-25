"""Actual source/installed explicit readonly package routes, never activate default."""
from pathlib import Path
from hashlib import sha256
from copy import deepcopy
from contextlib import contextmanager,ExitStack,redirect_stdout,redirect_stderr
from unittest.mock import patch
import argparse,ctypes,io,json,os,sys,zipfile
if "HIA_COMPOSITION_PRODUCT" in os.environ:sys.path.insert(0,os.environ["HIA_COMPOSITION_PRODUCT"])
from hepta import hia_diagnostics as diag,hia_native_helpers as helpers,cli
from hepta import hia_program as hp,hia_agent_assembly as asm,hia_source_map as sm
from hepta.hia_local_pure_mapped_cli import run_local_pure_mapped_cli
from hepta.hia_local_pure_pretty_cli import run_local_pure_pretty_cli
from hepta.hia_local_pure_display_cli import run_local_pure_pretty_display_cli,LocalPureDisplayBinding
from hepta.hia_local_pure_graph_cli import run_local_pure_graph_cli,_LOCAL_PURE_GRAPH_V1
from hepta.hia_local_pure_graph_display_cli import run_local_pure_graph_display_cli
from hepta.hia_bare_return_reason_explicit import ExplicitBareReturnReason
from hepta.hia_json_graph_native import NativeGraphSerializer,SOURCE as GRAPH_SOURCE,SOURCE_SHA256 as GRAPH_SOURCE_SHA,IMAGE_SHA256 as GRAPH_IMAGE_SHA
from hepta.hia_json_pretty_native import NativePrettyTransport
from hepta.hia_json_canonical_native import NativeJsonCanonicalizer
from hepta import hia_local_pure_pretty_cli as pretty_module
from hepta.hia_producer_scope_state import LOCAL_PURE_MAPPED_SOURCE_V1,LOCAL_PURE_PARSER_SSA_V2,LOCAL_PURE_PRETTY_JSON_V1
from hepta import hia_display_preflight_reason_explicit as reason,hia_source_line_span_explicit as line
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
def forbid(*a,**k):raise AssertionError('retained hosted owner or unselected grammar under explicit package route')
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
        stack.enter_context(patch.object(ExplicitBareReturnReason,'__init__',side_effect=forbid))
        stack.enter_context(patch.object(ExplicitBareReturnReason,'project_after_lexical',side_effect=forbid))
        yield stack

def main():
    parser=argparse.ArgumentParser()
    for name in ('artifacts','fixtures','prior-report','output'):
        parser.add_argument('--'+name,type=lambda x:Path(x).resolve(),required=True)
    parser.add_argument('--source-root',type=lambda x:Path(x).resolve(),required=True)
    parser.add_argument('--installed-root',type=lambda x:Path(x).resolve(),required=True)
    parser.add_argument('--wheel',type=lambda x:Path(x).resolve(),required=True)
    parser.add_argument('--support-sha256',required=True)
    parser.add_argument('--wheel-sha256',required=True)
    parser.add_argument('--source-tree',required=True)
    parser.add_argument('--source-commit',required=True)
    parser.add_argument('--product-mode',choices=('source','installed'),required=True)
    parser.add_argument('--cli-prior-report',type=lambda x:Path(x).resolve(),required=True)
    parser.add_argument('--cli-fixtures',type=lambda x:Path(x).resolve(),required=True)
    parser.add_argument('--cli-extra-fixtures',type=lambda x:Path(x).resolve(),required=True)
    a=parser.parse_args();artifacts=json.loads(a.artifacts.read_text());D=a.output;D.mkdir(exist_ok=False)
    product=a.source_root if a.product_mode=='source' else a.installed_root
    req(Path(os.environ['HIA_COMPOSITION_PRODUCT'])==product,'exact product root')
    if a.product_mode=='installed':
        req(sys.flags.isolated and sys.flags.no_site and os.environ['PATH']=='','exact isolated installed runtime')
    support=a.source_root/'docs/HIA_SELFHOST_CORE_SUPPORT.json'
    req(file_sha(support)==a.support_sha256,'exact verified union support')
    pins=json.loads(support.read_bytes())['source_identity']['files']
    pins['docs/HIA_SELFHOST_CORE_SUPPORT.json']=a.support_sha256
    def custody():
        req(file_sha(a.wheel)==a.wheel_sha256,'same exact wheel')
        req(all(file_sha(a.source_root/p)==h for p,h in pins.items()),'all exact union source pins')
        package={}
        with zipfile.ZipFile(a.wheel) as archive:
            names=archive.namelist();req(len(names)==len(set(names)) and archive.testzip() is None,'closed actual CRC wheel')
            for name in names:
                if not name.startswith('hepta/') or name.endswith('/'):continue
                path=a.source_root/name
                if not path.is_file() and name.startswith('hepta/_data/'):path=a.source_root/name.removeprefix('hepta/_data/')
                h=digest(archive.read(name))
                req(path.is_file() and file_sha(path)==h==file_sha(a.installed_root/name) and pins[path.relative_to(a.source_root).as_posix()]==h,('exact source+wheel+installed package member',name))
                package[name]=h
        return package,len(names)
    package,crc_count=custody()
    for k,pin in PIN.items():req(file_sha(artifacts[k])==pin,('exact original local component pin',k))
    req(file_sha(line.SOURCE)==line.SOURCE_SHA256 and file_sha(reason.SOURCE)==reason.SOURCE_SHA256 and file_sha(GRAPH_SOURCE)==GRAPH_SOURCE_SHA,'direct package resources')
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
            for k in ('pretty','canonical','graph'):result[k+'_manifest'],result[k+'_sha256']=artifacts[k],PIN[k]
        if display:
            result.update(line_manifest=line_path,line_sha256=line_pin,reason_manifest=reason_path,reason_sha256=reason_pin)
        return result
    native_counts={'reason':0,'line':0,'graph':0,'pretty':0,'pretty-canonical':0};effects=[];closed=[];control_checks=[]
    original_project=reason.ExplicitPreflightReason.project
    def observe_project(self,owner,error,raw,diagnostic):
        before=deepcopy((vars(error),error.args));baseline=deepcopy(diagnostic)
        projected,effect=original_project(self,owner,error,raw,diagnostic)
        req((vars(error),error.args)==before and diagnostic==baseline,'display changed actual original refusal')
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
        effects.append({**effect,'original_error_unchanged':True,'source_sha256':digest(raw) if type(raw) is bytes else None})
        return projected,effect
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
                selected=_LOCAL_PURE_GRAPH_V1.get()
                mapped=LOCAL_PURE_MAPPED_SOURCE_V1.get()
                req(selected is not None and mapped is not None and selected.display_companion is mapped.display_companion
                    and self is getattr(selected.display_companion,key) and selected.display_companion.grammar is None,'display and graph in same mapped invocation with grammar absent')
                native_counts[key]+=1
                result=entry(*args)
                req(digest(ctypes.string_at(native._image_address,native._image_size))==image_sha,'exact live image bytes after')
                return result
            native._checked_default_entry=checked
        return wrapped
    def verify_rx(native,expected):
        req(digest(ctypes.string_at(native._image_address,native._image_size))==expected,'exact live image bytes')
        rows=[]
        for r in Path('/proc/self/maps').read_text().splitlines():
            start,end=(int(x,16) for x in r.split()[0].split('-'))
            if start<=native._image_address and native._image_address+native._image_size<=end:rows.append(r.split()[1])
        req(len(rows)==1 and rows[0].startswith('r-x'),'actual RX mapping')
    orig_graph=NativeGraphSerializer.serialize
    orig_records=NativeGraphSerializer.serialize_records
    def graph_call(self,document):
        with patch.object(json,'dumps',side_effect=forbid),patch.object(json.JSONEncoder,'encode',side_effect=forbid),patch.object(json.JSONEncoder,'iterencode',side_effect=forbid):
            return orig_graph(self,document)
    def graph_records(self,*args,**kwargs):
        selected=_LOCAL_PURE_GRAPH_V1.get()
        mapped=LOCAL_PURE_MAPPED_SOURCE_V1.get()
        req(selected is not None and self is selected.native and selected.display_companion is not None
            and mapped is not None and mapped.display_companion is selected.display_companion and selected.display_companion.grammar is None,'graph and display in same mapped invocation with grammar absent')
        req(self.admitted_source_sha256==GRAPH_SOURCE_SHA and self.image_sha256==GRAPH_IMAGE_SHA,'graph immutable selected identity')
        verify_rx(self,GRAPH_IMAGE_SHA);native_counts['graph']+=1
        result=orig_records(self,*args,**kwargs)
        verify_rx(self,GRAPH_IMAGE_SHA);return result
    orig_pretty=NativePrettyTransport._format_admitted
    orig_canonical=NativeJsonCanonicalizer.canonicalize
    pretty_pin=json.loads(Path(artifacts['pretty']).read_bytes())['image_sha256']
    canonical_pin=json.loads(Path(artifacts['canonical']).read_bytes())['image_sha256']
    def observe_pretty(self,*args,**kwargs):
        req(self is LOCAL_PURE_PRETTY_JSON_V1.get().pretty,'same selected pretty owner')
        verify_rx(self,pretty_pin);native_counts['pretty']+=1
        result=orig_pretty(self,*args,**kwargs)
        verify_rx(self,pretty_pin);return result
    def observe_canonical(self,*args,**kwargs):
        selected=LOCAL_PURE_PRETTY_JSON_V1.get()
        relevant=selected is not None and self is selected.canonical
        if relevant:verify_rx(self,canonical_pin);native_counts['pretty-canonical']+=1
        result=orig_canonical(self,*args,**kwargs)
        if relevant:verify_rx(self,canonical_pin)
        return result
    orig_close=LocalPureDisplayBinding.close
    def close(self):
        try:return orig_close(self)
        finally:
            req(self._closed and not self._raw and self.grammar is None,'explicit source display closure; grammar absent')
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
    def execute(profile,p,action,require_refusal=True):
        argv=[action,str(p)]
        with patch.dict(os.environ,environment(),clear=True):ordinary=capture(lambda:cli.hia_main(argv))
        with selected_guards():
            baseline=capture(lambda:run_local_pure_graph_cli(argv,**kwargs(profile,True)))
        check_scope()
        prior_display_kw=kwargs(profile,True,True)
        for key in ('graph_manifest','graph_sha256'):del prior_display_kw[key]
        with selected_guards() as stack:
            stack.enter_context(patch.object(NativeGraphSerializer,'serialize_records',side_effect=forbid))
            existing_display=capture(lambda:run_local_pure_pretty_display_cli(argv,**prior_display_kw))
        check_scope();first=len(effects);before=dict(native_counts)
        with selected_guards() as stack:
            stack.enter_context(patch.object(diag,'_line_span',side_effect=forbid))
            stack.enter_context(patch.object(reason.ExplicitPreflightReason,'project',new=observe_project))
            stack.enter_context(patch.object(reason.ExplicitPreflightReason,'__init__',new=observe_init(reason.ExplicitPreflightReason,'reason',reason.IMAGE_SHA256)))
            stack.enter_context(patch.object(line.ExplicitSourceLineSpan,'__init__',new=observe_init(line.ExplicitSourceLineSpan,'line',line.IMAGE_SHA256)))
            stack.enter_context(patch.object(LocalPureDisplayBinding,'close',new=close))
            stack.enter_context(patch.object(pretty_module,'_compact_graph_wire',side_effect=forbid))
            stack.enter_context(patch.object(NativeGraphSerializer,'serialize',new=graph_call))
            stack.enter_context(patch.object(NativeGraphSerializer,'serialize_records',new=graph_records))
            stack.enter_context(patch.object(NativePrettyTransport,'_format_admitted',new=observe_pretty))
            stack.enter_context(patch.object(NativeJsonCanonicalizer,'canonicalize',new=observe_canonical))
            projected=capture(lambda:run_local_pure_graph_display_cli(argv,**kwargs(profile,True,True)))
        check_scope()
        if require_refusal:
            for outcome in (ordinary,baseline,projected,existing_display):
                req(outcome[0]==['return',1 if action=='check-assembly' else 2],('all actual refusals',p.name,action,outcome[0]))
        expected_graph=0 if ordinary[1].startswith('hia-asm.') else 1
        req(all(native_counts[k]-before[k]==expected_graph for k in ('graph','pretty','pretty-canonical')),('actual same invocation graph/canonical/pretty',p.name,action,{k:native_counts[k]-before[k] for k in before}))
        req(existing_display==projected,('prior display and joint graph differ',p.name,action))
        return {'case':p.stem,'route':'graph-display','profile':profile,'action':action,
          'ordinary':ordinary,'baseline':baseline,'projected':projected,'existing_display':existing_display,
          'ordinary_equals_baseline':ordinary==baseline,'ordinary_equals_projected':ordinary==projected,
          'baseline_equals_projected':baseline==projected,'effects':effects[first:],
          'native_calls':{k:native_counts[k]-before[k] for k in before}}
    rows=[];extra=[];cli_rows=[]
    for profile in bundles:
        for p in fixtures:
            for action in ('check-assembly','import-assembly','verify'):
                row=execute(profile,p,action)
                rows.append(row);print(row['route'],profile,p.stem,action,row['ordinary_equals_projected'],flush=True)
    for name,raw in [('full-raw-cap-lexical',b'x'*(1<<20)),('mixed-code-conflict',b'x'*16385+b'\n\xff')]:
        p=D/(name+'.hia');p.write_bytes(raw);extra.append(execute('assembly-only',p,'check-assembly'))
    req(len(rows)==78,'complete original CLI matrix')
    req(sum(r['ordinary_equals_baseline'] for r in rows)==6 and sum(r['ordinary_equals_projected'] for r in rows)==66,'exact original parity count')
    req({r['case'] for r in rows if not r['ordinary_equals_projected']}=={'actual-syntax-1','actual-syntax-2'},'residual grammar preserved')
    for r in extra:
        req(r['ordinary_equals_projected']==(r['case']=='full-raw-cap-lexical'),'extra control display result')
        if r['case']=='mixed-code-conflict':req(r['baseline_equals_projected'],'original code conflict retained')
    cli_prior=json.loads(a.cli_prior_report.read_bytes())
    files={name:a.cli_fixtures/name for name in ('valid.hia','valid.hepta','bad.hia','bad.hepta')}
    files.update({name:a.cli_extra_fixtures/name for name in ('duplicate.hia','truncated.hia','syntax.hepta')})
    for name,path in files.items():req(file_sha(path)==cli_prior['inputs'][name]['sha256'],'exact original CLI fixture')
    for profile in bundles:
        for old in cli_prior['rows']:
            name=old['input']
            if profile=='assembly-only' and name in ('duplicate.hia','truncated.hia'):continue
            row=execute(profile,files[name],old['action'],False)
            req(row['ordinary']==old['reference'] and row['ordinary_equals_projected'] and row['ordinary_equals_baseline'],('exact original CLI graph/display',profile,name,old['action']))
            cli_rows.append(row);print('ordinary CLI',profile,name,old['action'],True,flush=True)
    req(len(cli_rows)==26,'complete 26 ordinary CLI fixture rows')
    req(len(closed)==len(rows)+len(extra)+len(cli_rows) and dict(helpers.HELPERS)==initial_helpers and dict(helpers.FACTORY_VIEWS)==initial_views,'closed scope and rosters')
    req(control_checks==['wrong-source-refused-before-classifier','line-header-gap-and-u64-refused-before-native'],'two actual selected controls')
    for name,argv,change in [
        ('unallowed-build',['build',str(fixtures[0])],{}),('option',['verify','--help'],{}),
        ('wrong-graph-pin',['verify',str(fixtures[0])],{'graph_sha256':'0'*64}),
        ('wrong-line-pin',['verify',str(fixtures[0])],{'line_sha256':'0'*64}),
        ('wrong-reason-pin',['verify',str(fixtures[0])],{'reason_sha256':'0'*64}),
        ('graph-display-swap',['verify',str(fixtures[0])],{'graph_manifest':line_path,'graph_sha256':line_pin}),
        ('wrong-profile',['verify',str(fixtures[0])],{'profile':'unsupported'})]:
        k=kwargs('assembly-only',True,True);k.update(change)
        v=capture(lambda:run_local_pure_graph_display_cli(argv,**k))
        req(v[0][:2]==['error','ValueError'],('selected refusal control',name,v[0]))
        check_scope();control_checks.append(name)
    req(custody()==(package,crc_count),'source+installed+wheel unchanged after all actual invocations')
    req(all(not getattr(module,'__file__',None) or Path(module.__file__).is_relative_to(product)
            for name,module in sys.modules.items() if name=='hepta' or name.startswith('hepta.')),'actual selected package import roots')
    if a.product_mode=='installed':
        req(not any(n=='tools' or n.startswith('tools.') for n in sys.modules),'no tools or source fallback in installed child')
    report={'schema':'hepta.hia.local-graph-display-composition-proof.v1','status':'PASS','product_mode':a.product_mode,'source_tree':a.source_tree,'source_commit':a.source_commit,'support_sha256':a.support_sha256,'source_member_count':len(pins),'wheel_sha256':a.wheel_sha256,'wheel_crc_members':crc_count,'package_exact_members':len(package),'route_rows':rows,'ordinary_cli_rows':cli_rows,'extra_controls':extra,'native_calls':native_counts,
       'line_source_sha256':file_sha(line.SOURCE),'reason_source_sha256':file_sha(reason.SOURCE),
       'selected_host_line_fallback_calls':0,'unselected_grammar_native_calls_forbidden':True,'selected_host_graph_fallback_calls':0,'actual_same_mapped_graph_display_identity':True,'original_admission_errors_preserved':True,
       'closed_bindings':len(closed),'scope_restored':True,'original_roster_unchanged':True,
       'line_header_capacity_gap_open':True,'unknown_grammar_reason_not_invented':True,'actual_selected_controls':control_checks,
       'ordinary_default_changed':False,'production_admission_changed':False}
    (D/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('route_rows','ordinary_cli_rows','extra_controls')},sort_keys=True))
if __name__=='__main__':main()
