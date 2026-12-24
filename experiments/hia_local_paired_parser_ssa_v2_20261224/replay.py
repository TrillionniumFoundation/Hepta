"""Actual local paired v2 readonly CLI routes; fixed original helper bundle."""
from pathlib import Path
import os,sys,json,hashlib,collections,types,io
from contextlib import ExitStack,redirect_stdout,redirect_stderr
from unittest.mock import patch
mode=os.environ.get('HIA_EOF_MODE','source')
out=Path(os.environ['HIA_EOF_OUTPUT']);out.mkdir()
frozen=Path('/tmp/hia24d-current/1943-cold.cold/source')
fixture_root=Path('/workspace/scratch/686d2b155c4e/hia-root-1788-convergence')
if mode=='source':
    product=frozen;sys.path.insert(0,str(product))
    import hepta
    candidate=Path(os.environ['HIA_EOF_PACKAGE'])
    assert 'hepta.hia_core_admission_native' not in sys.modules
    hepta.__path__.insert(0,str(candidate/'hepta'))
elif mode=='installed':
    product=Path(os.environ['HIA_EOF_INSTALLED']);sys.path.insert(0,str(product))
    import hepta
    assert Path(hepta.__file__).is_relative_to(product) and sys.flags.isolated and sys.flags.no_site and os.environ['PATH']==''
else:raise ValueError(mode)
fixtures=types.ModuleType('tests');fixtures.__path__=[str(fixture_root/'tests')];sys.modules['tests']=fixtures
from tests.test_hia_cli_native import entry_outcome,environment
from hepta import hia_program as hp,hia_agent_assembly as asm,hia_native_helpers as helpers,hia_core_admission_native as ca
from hepta.hia_local_pure_parser_ssa_v2 import run_local_pure_parser_ssa_cli,LocalPureParserSsaBinding
from hepta.hia_core_ssa_diagnostic_v2 import NativeCoreAdmissionSSA2,run_local_pure_cli
from hepta.hia_assembly_eof_diagnostic_v2 import NativeAssemblyEofDiagnosticV2
from hepta.hia_assembly_renderer_native import NativeAssemblyRenderer
from hepta.hia_sha256_native import NativeSha256
from hepta.hia_json_preflight_native import NativeJsonPreflight
from hepta.hia_json_decode_native import NativeJsonDecoder
from hepta.hia_json_canonical_native import NativeJsonCanonicalizer
from hepta.hia_json_source_positions_native import NativeJsonSourcePositions,installed_source_positions
from hepta.hia_json_source_positions import ReferenceJsonPositions
from hepta.hia_json_preflight import _preflight_hia_json_reference
from hepta import hia_json_preflight as hosted_preflight
from hepta.hia_cli_native import installed_cli
from hepta.hia_producer_scope_state import LOCAL_PURE_PARSER_SSA_V2
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def req(x,m):
    if not x:raise AssertionError(m)
fixed={
 'cli':('/tmp/hia24d-current/1844-cli-full-original-pinned3144-sqlite3461/observations/qualified/manifest.json','1b2a4680387d752633cd5db7195c7f0f93b3a83bb90e8309098db04408b37169'),
 'core':('/tmp/hia-assembly-eof-diagnostic-1943/current-build/core/manifest.json','d37c90d215716c3a9a3db683644f7f145f789dae742892ef352f1b38ac71e208'),
 'parser':('/tmp/hia-assembly-eof-diagnostic-1943/current-build/parser/manifest.json','eedf028b5251bb310d3d89c2dc021cec5321df5abc7ee710143687882bd3c20e'),
 'old-parser':('/tmp/hia1943-native-parser/manifest.json','5b7481c24a0ebdbbb17d8f33fcd5bd31d1e5a093a444cb7225fd10ca942933f3'),
 'renderer':('/tmp/hia1943-native-renderer/manifest.json','15ff791a65268dbf6baa9ba3aacaa65c1db6e09a617fea344c05a6c3b7a96df9'),
 'sha256':('/workspace/scratch/686d2b155c4e/hia-source-map-identity-1860-hash/manifest.json','3b307d35f0789cc3fa8e9a2cce07a3a5ff5ec04c6e86608a1ee41ce06f27d30f'),
 'preflight':('/tmp/hia1943-native-preflight/manifest.json','fa06f81aeb31b0deabc563a8b8af42b2f3ded51c1f6bdfc289428cb5b2953716'),
 'decode':('/tmp/hia1943-native-decode/manifest.json','4b71ef4f787e6f275e6f1826e6f90bca730f78f3a3540a8dadad80b1e0826e4b'),
 'canonical':('/tmp/hia1943-native-canonical/manifest.json','b1617da3773c511378258747f971cb87c27a7259bff594e493cded4291954cb2'),
 'positions':('/tmp/hia-assembly-eof-diagnostic-1943/current-build/positions/manifest.json','2fb8c9e0178ba58c74d73dd32ce951d439ed3e13e7f31414405ebdffe1eab0f8')}
for path,pin in fixed.values():req(sha(path)==pin,path)
roles={'old-parser':'HEPTA_HIA_ASSEMBLY_CORE_MANIFEST','renderer':'HEPTA_HIA_ASSEMBLY_RENDERER_MANIFEST','sha256':'HEPTA_HIA_SHA256_MANIFEST','preflight':'HEPTA_HIA_JSON_PREFLIGHT_MANIFEST','decode':'HEPTA_HIA_JSON_DECODE_MANIFEST','canonical':'HEPTA_HIA_JSON_CANONICAL_MANIFEST','positions':'HEPTA_HIA_JSON_SOURCE_POSITIONS_MANIFEST'}
initial_helpers=dict(helpers.HELPERS);initial_views=dict(helpers.FACTORY_VIEWS)
def bundle(name,keys):
    p=out/(name+'.json')
    p.write_text(json.dumps({'schema':helpers.SCHEMA,'target':helpers.TARGET,'abi':helpers.ABI,'helpers':[{'selector':roles[k],'manifest_path':fixed[k][0],'manifest_sha256':fixed[k][1]} for k in keys]},sort_keys=True)+'\n')
    return p,sha(p)
minimal=bundle('assembly-only',('renderer','sha256'))
complete=bundle('assembly-and-json-positions',('renderer','sha256','preflight','decode','canonical','positions'))
previous=bundle('original-ssa-only',('old-parser','renderer','sha256'))
prior=json.loads(Path('/tmp/hia1888-pure-cli-json-combo/source-rerun/observations/report.json').read_bytes())
previous_paths=Path('/tmp/hia24d-current/1888-pure-cli-pinned-assembly/observations')
extra=Path('/tmp/hia1888-pure-cli-json-combo/inputs')
files={n:previous_paths/n for n in ('valid.hia','valid.hepta','bad.hia','bad.hepta')};files.update({n:extra/n for n in ('duplicate.hia','truncated.hia','syntax.hepta')})
for n,p in files.items():req(sha(p)==prior['inputs'][n]['sha256'],n)
scopes={'assembly-only':minimal,'assembly-and-json-positions':complete}
def kwargs(pair,profile):
    b,d=pair
    return dict(cli_manifest=fixed['cli'][0],cli_sha256=fixed['cli'][1],helper_bundle=str(b),helper_sha256=d,core_manifest=fixed['core'][0],core_sha256=fixed['core'][1],parser_manifest=fixed['parser'][0],parser_sha256=fixed['parser'][1],profile=profile)
def forbid(*a,**kw):raise AssertionError('hosted original owner entered under selected local scope')
def capture(fn):
    output,errors=io.StringIO(),io.StringIO()
    with redirect_stdout(output),redirect_stderr(errors):
        try:answer=('return',fn())
        except SystemExit as error:answer=('exit',error.code)
        except BaseException as error:answer=('error',type(error).__name__,str(error))
    return (answer,output.getvalue(),errors.getvalue())
def normalized(v):return json.loads(json.dumps(v))
methods=((NativeCoreAdmissionSSA2,'admit','core_v2'),(NativeAssemblyEofDiagnosticV2,'render_with_positions','parser_v2'),(NativeAssemblyRenderer,'render','renderer'),(NativeSha256,'digest','sha256'),(NativeJsonPreflight,'status','json_status'),(NativeJsonPreflight,'admit','json_admit'),(NativeJsonDecoder,'decode','json_decode'),(NativeJsonCanonicalizer,'canonicalize','json_canonical'),(NativeJsonSourcePositions,'positions','json_positions'))
def observed(fn,label,counts):
    def f(self,*a,**kw):
        counts[label]['calls']+=1
        try:return fn(self,*a,**kw)
        except BaseException:counts[label]['exceptions']+=1;raise
    return f
rows=[]
for profile,pair in scopes.items():
    for expected in prior['rows']:
        action,name=expected['action'],expected['input']
        if profile=='assembly-only' and name in ('duplicate.hia','truncated.hia'):continue
        argv=[action,str(files[name])]
        with patch.dict(os.environ,environment({'PATH':''}),clear=True):
            ref=entry_outcome(argv);req(normalized(ref)==expected['reference'],('original reference drift',action,name))
        counts=collections.defaultdict(lambda:collections.Counter({'calls':0,'exceptions':0}))
        with patch.dict(os.environ,environment({'PATH':''}),clear=True),ExitStack() as stack:
            for module,names in ((hp,('_primitive_structure','_verify_function','_function_interfaces')),(asm,('_parse_assembly_document','_render_assembly_document'))):
                for attr in names:stack.enter_context(patch.object(module,attr,side_effect=forbid))
            if profile=='assembly-and-json-positions':
                stack.enter_context(patch.object(hosted_preflight,'_preflight_hia_json_reference',side_effect=forbid))
                stack.enter_context(patch.object(ReferenceJsonPositions,'__init__',side_effect=forbid))
            from hepta import cli
            stack.enter_context(patch.object(cli,'_reference_hia_main',side_effect=forbid))
            for cls,attr,label in methods:
                stack.enter_context(patch.object(cls,attr,observed(getattr(cls,attr),label,counts)))
            selected=capture(lambda:run_local_pure_parser_ssa_cli(argv,**kwargs(pair,profile)))
        rows.append({'profile':profile,'action':action,'input':name,'reference_equals_selected':selected==ref,'reference':ref,'selected':selected,'actual_native_calls':{k:dict(v) for k,v in counts.items()}})
        print(profile,action,name,selected==ref,flush=True)
# Old #1943 wrapper retains its separate original historical parser role.
old_rows=[]
for case in prior['rows'][:9]:
    argv=[case['action'],str(files[case['input']])]
    b,d=previous
    with patch.dict(os.environ,environment({'PATH':''}),clear=True):
        got=capture(lambda:run_local_pure_cli(argv,cli_manifest=fixed['cli'][0],cli_sha256=fixed['cli'][1],helper_bundle=str(b),helper_sha256=d,core_manifest=fixed['core'][0],core_sha256=fixed['core'][1]))
    old_rows.append({'action':case['action'],'input':case['input'],'exact':normalized(got)==case['reference']})
# Direct selected legacy positions raw wire comparison outside helper scope.
wire=files['bad.hia'].read_bytes()
spans=['','/functions/0/blocks/0/ops/1','/functions/0/params/0/name','/functions/0/blocks/0/params/0/name']
ref=ReferenceJsonPositions(wire)
native=installed_source_positions(fixed['positions'][0]).positions(wire)
req(native.spans(spans)==ref.spans(spans),'exact original legacy position spans')
controls=[]
validargs=['verify',str(files['valid.hia'])]
def control(label,argv,kw,existing=False):
    with patch.dict(os.environ,environment({'PATH':''}),clear=True):
        with helpers.native_helpers_scope() if existing else ExitStack():
            try:run_local_pure_parser_ssa_cli(argv,**kw)
            except ValueError as exc:controls.append({'label':label,'message':str(exc)})
            else:raise AssertionError(label)
for label,argv,change in [('unallowed',['run','x'],{}),('output',['render-assembly','x','--output','y'],{}),('option',['verify','--help'],{}),('unknown-profile',validargs,{'profile':'arbitrary'}),('old-parser-v1',validargs,{'parser_manifest':fixed['old-parser'][0],'parser_sha256':fixed['old-parser'][1]}),('bad-parser-pin',validargs,{'parser_sha256':'0'*64}),('old-helper-bundle',validargs,{'helper_bundle':str(previous[0]),'helper_sha256':previous[1]}),('wrong-profile-helper',validargs,{'profile':'assembly-and-json-positions'})]:
    k=kwargs(minimal,'assembly-only');k.update(change);control(label,argv,k)
control('existing-helper-scope',validargs,kwargs(minimal,'assembly-only'),True)
# Partial JSON group, unknown Worker selector, duplicate selector reject before construction.
for label,mutate in [('partial-json',lambda d:d['helpers'].pop()),('extra-unregistered',lambda d:d['helpers'].append({'selector':'HEPTA_HIA_UNKNOWN_MANIFEST','manifest_path':'none','manifest_sha256':'0'*64})),('duplicate-role',lambda d:d['helpers'].__setitem__(0,d['helpers'][1]))]:
    record=json.loads(complete[0].read_bytes());mutate(record)
    p=out/(label+'.json');p.write_text(json.dumps(record))
    k=kwargs((p,sha(p)),'assembly-and-json-positions')
    with patch.object(LocalPureParserSsaBinding,'__init__',side_effect=forbid):control(label,validargs,k)
req(not helpers.native_helpers_scope_active() and LOCAL_PURE_PARSER_SSA_V2.get() is None and ca._LOCAL_PURE_SSA_V2.get() is None,'scope restored')
req(helpers.HELPERS==initial_helpers and helpers.FACTORY_VIEWS==initial_views,'original registry unchanged')
for path,pin in fixed.values():req(sha(path)==pin,path)
if mode=='installed':
    req(not any(n=='tools' or n.startswith('tools.') for n in sys.modules),'no tools module')
    for n,m in sys.modules.items():
        f=getattr(m,'__file__',None)
        if f and (n=='hepta' or n.startswith('hepta.')):req(Path(f).is_relative_to(product),('installed package module',n,f))
report={'scope':'fixed explicit readonly local paired v2','mode':mode,'rows':rows,'old_wrapper_rows':old_rows,'controls':controls,'legacy_position_exact_spans':len(spans),'current_candidate_cold_qualified':False,'original_helper_registry_unchanged':True,'default_changed':False}
(out/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print('exact rows',sum(x['reference_equals_selected'] for x in rows),'of',len(rows),'old wrapper',sum(x['exact'] for x in old_rows),'controls',len(controls),flush=True)
req(all(x['reference_equals_selected'] for x in rows) and all(x['exact'] for x in old_rows),'differential mismatch retained')
