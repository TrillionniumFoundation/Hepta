"""Actual local paired v2 readonly CLI routes; fixed original helper bundle."""
from pathlib import Path
import os,sys,json,hashlib,collections,types,io,ctypes,zipfile
from contextlib import ExitStack,redirect_stdout,redirect_stderr
from unittest.mock import patch
mode=os.environ.get('HIA_EOF_MODE','source')
out=Path(os.environ['HIA_EOF_OUTPUT']);out.mkdir()
frozen=Path('/tmp/hia24d-current/2017-cold.cold/source')
union=Path(os.environ['HIA_PRETTY_PRODUCT_SOURCE'])
fixture_root=Path('/workspace/scratch/686d2b155c4e/hia-root-1788-convergence')
if mode=='source':
    product=union;sys.path.insert(0,str(product))
    import hepta
elif mode=='installed':
    product=Path(os.environ['HIA_MAP_INSTALLED']);sys.path.insert(0,str(product))
    import hepta
    assert Path(hepta.__file__).is_relative_to(product) and sys.flags.isolated and sys.flags.no_site and os.environ['PATH']==''
else:raise ValueError(mode)
fixtures=types.ModuleType('tests');fixtures.__path__=[str(fixture_root/'tests')];sys.modules['tests']=fixtures
from tests.test_hia_cli_native import entry_outcome,environment
from hepta import hia_program as hp,hia_agent_assembly as asm,hia_native_helpers as helpers,hia_core_admission_native as ca
from hepta.hia_local_pure_parser_ssa_v2 import run_local_pure_parser_ssa_cli,LocalPureParserSsaBinding
from hepta.hia_local_pure_mapped_cli import run_local_pure_mapped_cli,LocalPureMappedSourceBinding
from hepta.hia_local_pure_pretty_cli import run_local_pure_pretty_cli,LocalPurePrettyBinding,_compact_graph_wire
from hepta.hia_json_pretty_native import NativePrettyTransport
from hepta.hia_json_graph_native import NativeGraphSerializer
from hepta.hia_source_line_span_explicit import ExplicitSourceLineSpan
from hepta.hia_bare_return_reason_explicit import ExplicitBareReturnReason
from hepta.hia_display_preflight_reason_explicit import ExplicitPreflightReason
from hepta.hia_local_pure_graph_cli import run_local_pure_graph_cli,LocalPureGraphBinding,_LOCAL_PURE_GRAPH_V1
from hepta.hia_producer_scope_state import LOCAL_PURE_PRETTY_JSON_V1
from hepta import hia_local_pure_pretty_cli as pretty_module
from hepta.hia_source_map_identity_native import NativeSourceMapIdentity
from hepta.hia_source_diagnostic_selection_native import NativeDiagnosticSelection
from hepta import hia_source_map as sm
from hepta.hia_producer_scope_state import LOCAL_PURE_MAPPED_SOURCE_V1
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
 'core':('/tmp/hia-paired-1953-current/current-build/core/manifest.json','d37c90d215716c3a9a3db683644f7f145f789dae742892ef352f1b38ac71e208'),
 'parser':('/tmp/hia-paired-1953-current/current-build/parser/manifest.json','eedf028b5251bb310d3d89c2dc021cec5321df5abc7ee710143687882bd3c20e'),
 'old-parser':('/tmp/hia1943-native-parser/manifest.json','5b7481c24a0ebdbbb17d8f33fcd5bd31d1e5a093a444cb7225fd10ca942933f3'),
 'renderer':('/tmp/hia1943-native-renderer/manifest.json','15ff791a65268dbf6baa9ba3aacaa65c1db6e09a617fea344c05a6c3b7a96df9'),
 'sha256':('/workspace/scratch/686d2b155c4e/hia-source-map-identity-1860-hash/manifest.json','3b307d35f0789cc3fa8e9a2cce07a3a5ff5ec04c6e86608a1ee41ce06f27d30f'),
 'preflight':('/tmp/hia1943-native-preflight/manifest.json','fa06f81aeb31b0deabc563a8b8af42b2f3ded51c1f6bdfc289428cb5b2953716'),
 'decode':('/tmp/hia1943-native-decode/manifest.json','4b71ef4f787e6f275e6f1826e6f90bca730f78f3a3540a8dadad80b1e0826e4b'),
 'canonical':('/tmp/hia1943-native-canonical/manifest.json','b1617da3773c511378258747f971cb87c27a7259bff594e493cded4291954cb2'),
 'positions':('/tmp/hia-paired-1953-current/current-build/positions/manifest.json','2fb8c9e0178ba58c74d73dd32ce951d439ed3e13e7f31414405ebdffe1eab0f8'),
 'identity':('/tmp/hia-paired-source-map-1953/build/identity/manifest.json','d12626f3945bb8fc6c2842c824f2e9a1dff0b052f49d373337c2fe8bc0ffd06b'),
 'diagnostic':('/tmp/hia-paired-source-map-1953/build/diagnostic/manifest.json','1e87ef80a73bd3fbcd3fdea9efc18be1c99c27c955b587836f548f62a9a9bd99')}
fixed.update({'pretty':('/tmp/hia-native-json-pretty-1953/build/manifest.json','655f30a58e13670b6495fb9f219c3bb3ea66b4f448e840cc59dc68d88988d072'),'pretty-canonical':('/tmp/hia-native-json-pretty-1953/build/canonical/manifest.json','b1617da3773c511378258747f971cb87c27a7259bff594e493cded4291954cb2')})
fixed['graph']=('/tmp/hia-native-graph-1999/build/manifest.json','ae4c52a275c3147f53bcdecd09bead775ed4af510be43157bac4b20d0c726d75')
for path,pin in fixed.values():req(sha(path)==pin,path)
cold=Path('/tmp/hia24d-current/1999-cold.json')
req(sha(cold)=='48ab65ab654ec657431b6b583a2bb47bf7c38f059930461d1f2a62d441431eb7','current exact admitted receipt')
current=json.loads(cold.read_bytes())['source_manifest'];req(len(current)==5384,'historical source count')
cold2017=Path('/tmp/hia24d-current/2017-cold.json');req(sha(cold2017)=='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f','exact still-retained #2017 cold source receipt')
current2017=json.loads(cold2017.read_bytes())['source_manifest'];req(len(current2017)==5418,'exact #2017 source count')
wheel=Path(os.environ['HIA_MAP_WHEEL'])
installed=Path(os.environ['HIA_MAP_INSTALLED'])
expected_root=union
support=expected_root/'docs/HIA_SELFHOST_CORE_SUPPORT.json'
expected_pins=json.loads(support.read_bytes())['source_identity']['files']
expected_pins['docs/HIA_SELFHOST_CORE_SUPPORT.json']=sha(support)
support_pin=sha(support)
req(len(expected_pins)==int(os.environ["HIA_GRAPH_SOURCE_COUNT"]),'candidate source closure expected 5378 pins plus support')
req(all(sha(union/p)==v for p,v in expected_pins.items()),'complete exact union source bytes before')
wheel_pin=os.environ['HIA_MAP_WHEEL_SHA'];expected_count=int(os.environ['HIA_MAP_HEPTA_COUNT']);expected_crc=int(os.environ['HIA_MAP_CRC_COUNT'])
def package_readback():
    req(sha(wheel)==wheel_pin,'exact retained wheel')
    pins={}
    with zipfile.ZipFile(wheel) as z:
        req(z.testzip() is None and len(z.namelist())==expected_crc,'exact wheel member CRC')
        for name in z.namelist():
            if not name.startswith('hepta/') or name.endswith('/'):continue
            expected=expected_root/name
            if not expected.is_file() and name.startswith('hepta/_data/'):expected=expected_root/name.removeprefix('hepta/_data/')
            raw=z.read(name);d=hashlib.sha256(raw).hexdigest()
            req(expected.is_file() and sha(expected)==d and sha(installed/name)==d,('source/installed/wheel member',name))
            rel=expected.relative_to(expected_root).as_posix()
            req(expected_pins.get(rel)==d,('exact resource pin',rel))
            pins[name]=d
    req(len(pins)==expected_count,'installed bytes domain')
    return pins
package_pins=package_readback()
# Retain prior helper artifact source and actual image identities without
# treating them as newly built on #1953.
helper_sources={
 'core':'hepta/_core_ssa_v2/core-admission-ssa-v2.hepta',
 'parser':'hepta/_assembly_eof_v2/assembly-eof-diagnostic-v2.hepta',
 'old-parser':'examples/hia_bootstrap/assembly_core_frontend.hepta',
 'renderer':'examples/hia_bootstrap/assembly_renderer.hepta',
 'sha256':'examples/hia_bootstrap/sha256.hepta',
 'preflight':'examples/hia_bootstrap/json_preflight.hepta',
 'decode':'examples/hia_bootstrap/json_decode.hepta',
 'canonical':'examples/hia_bootstrap/json_canonical.hepta',
 'positions':'examples/hia_bootstrap/json_source_positions.hepta','identity':'examples/hia_bootstrap/source_map_identity.hepta','diagnostic':'examples/hia_bootstrap/source_diagnostic_selection.hepta','pretty-canonical':'examples/hia_bootstrap/json_canonical.hepta'}
artifact_pins={}
for k,rel in helper_sources.items():
    p=Path(fixed[k][0]);doc=json.loads(p.read_bytes());image=p.parent/doc['image_path']
    req(sha(frozen/rel)==current2017[rel]==current[rel]==doc['source_sha256'] and sha(union/rel)==expected_pins[rel]==doc['source_sha256'] and sha(image)==doc['image_sha256'],('exact prior/current base and union helper custody',k))
    artifact_pins[k]={'manifest_sha256':fixed[k][1],'source_sha256':doc['source_sha256'],'image_sha256':doc['image_sha256'],'historical_1953_build':k in ('core','parser','positions','identity','diagnostic','pretty-canonical'),'matching_1999_source_bytes_not_rebuilt':True}
pp=Path(fixed['pretty'][0]);pd=json.loads(pp.read_bytes());pretty_rel='hepta/_json_pretty/json-pretty.hepta'
req(sha(union/pretty_rel)==expected_pins[pretty_rel]==pd['source_sha256'] and sha(pp.parent/pd['image_path'])==pd['image_sha256'],'exact new pretty development source/image')
artifact_pins['pretty']={'manifest_sha256':fixed['pretty'][1],'source_sha256':pd['source_sha256'],'image_sha256':pd['image_sha256'],'fresh_1953_build':False,'development_build_using_1953_admitted_B3':True}
gp=Path(fixed['graph'][0]);gd=json.loads(gp.read_bytes());gr='hepta/_json_graph/json-graph-records.hepta'
req(gr not in current and sha(union/gr)==expected_pins[gr]==gd['source_sha256'] and sha(gp.parent/gd['image_path'])==gd['image_sha256'],'exact graph developer source')
artifact_pins['graph']={'manifest_sha256':fixed['graph'][1],'source_sha256':gd['source_sha256'],'image_sha256':gd['image_sha256'],'development_build_using_1999_admitted_B3':True}
from hepta.hia_cli_native import SOURCES as CLI_SOURCES
cli_doc=json.loads(Path(fixed['cli'][0]).read_bytes())
for role in ('control','format'):
    manifest=Path(fixed['cli'][0]).parent/cli_doc[role+'_manifest']
    req(sha(manifest)==cli_doc[role+'_manifest_sha256'],('CLI child manifest',role))
    doc=json.loads(manifest.read_bytes());image=manifest.parent/doc['image_path']
    rel='examples/hia_bootstrap/cli_'+role+'.hepta'
    req(sha(frozen/rel)==current2017[rel]==current[rel]==doc['source_sha256'] and sha(union/rel)==expected_pins[rel]==doc['source_sha256'] and sha(CLI_SOURCES[role])==doc['source_sha256'] and sha(image)==doc['image_sha256'],('base and union CLI exact source',role))
    artifact_pins['cli-'+role]={'manifest_sha256':sha(manifest),'source_sha256':doc['source_sha256'],'image_sha256':doc['image_sha256'],'fresh_1953_build':False}
live_counts=collections.Counter()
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
    return dict(cli_manifest=fixed['cli'][0],cli_sha256=fixed['cli'][1],helper_bundle=str(b),helper_sha256=d,core_manifest=fixed['core'][0],core_sha256=fixed['core'][1],parser_manifest=fixed['parser'][0],parser_sha256=fixed['parser'][1],identity_manifest=fixed['identity'][0],identity_sha256=fixed['identity'][1],diagnostic_manifest=fixed['diagnostic'][0],diagnostic_sha256=fixed['diagnostic'][1],pretty_manifest=fixed['pretty'][0],pretty_sha256=fixed['pretty'][1],canonical_manifest=fixed['pretty-canonical'][0],canonical_sha256=fixed['pretty-canonical'][1],graph_manifest=fixed['graph'][0],graph_sha256=fixed['graph'][1],profile=profile)
def forbid(*a,**kw):raise AssertionError('hosted original owner entered under selected local scope')
# No graph-only/default/prior wrapper call may instantiate or enter display owners.
_display_line_guard=patch.object(ExplicitSourceLineSpan,'span',side_effect=forbid);_display_reason_guard=patch.object(ExplicitPreflightReason,'project',side_effect=forbid)
_display_line_guard.start();_display_reason_guard.start()
_grammar_construct_guard=patch.object(ExplicitBareReturnReason,"__init__",side_effect=forbid);_grammar_project_guard=patch.object(ExplicitBareReturnReason,"project_after_lexical",side_effect=forbid)
_grammar_construct_guard.start();_grammar_project_guard.start()
def capture(fn):
    output,errors=io.StringIO(),io.StringIO()
    with redirect_stdout(output),redirect_stderr(errors):
        try:answer=('return',fn())
        except SystemExit as error:answer=('exit',error.code)
        except BaseException as error:answer=('error',type(error).__name__,str(error))
    return (answer,output.getvalue(),errors.getvalue())
def normalized(v):return json.loads(json.dumps(v))
methods=((NativeCoreAdmissionSSA2,'admit','core_v2'),(NativeAssemblyEofDiagnosticV2,'render_with_positions','parser_v2'),(NativeAssemblyRenderer,'render','renderer'),(NativeSha256,'digest','sha256'),(NativeJsonPreflight,'status','json_status'),(NativeJsonPreflight,'admit','json_admit'),(NativeJsonDecoder,'decode','json_decode'),(NativeJsonCanonicalizer,'canonicalize','json_canonical'),(NativeJsonSourcePositions,'positions','json_positions'),(NativeSourceMapIdentity,'metadata','map_identity'),(NativeDiagnosticSelection,'indices','map_diagnostic'),(NativePrettyTransport,'_format_admitted','pretty'),(NativeGraphSerializer,'serialize_records','graph'))
def observed(fn,label,counts):
    def f(self,*a,**kw):
        observed_label=label
        local=LOCAL_PURE_PRETTY_JSON_V1.get()
        if label=='json_canonical' and local is not None and self is local.canonical:
            observed_label='pretty_canonical'
        counts[observed_label]['calls']+=1
        if observed_label in ('core_v2','parser_v2','json_positions','map_identity','map_diagnostic','pretty','pretty_canonical','graph'):
            key={'core_v2':'core','parser_v2':'parser','json_positions':'positions','map_identity':'identity','map_diagnostic':'diagnostic','pretty':'pretty','pretty_canonical':'pretty-canonical','graph':'graph'}[observed_label]
            pin=artifact_pins[key]
            address=self._image_address;size=self._image_size
            req(self.image_sha256==pin['image_sha256'] and self.admitted_source_sha256==pin['source_sha256']
                and hashlib.sha256(ctypes.string_at(address,size)).hexdigest()==pin['image_sha256'],('actual live exact image',key))
            maps=[]
            for row in Path('/proc/self/maps').read_text().splitlines():
                start,end=row.split()[0].split('-')
                if int(start,16)<=address and address+size<=int(end,16):maps.append(row.split()[1])
            req(len(maps)==1 and maps[0].startswith('r-x'),('actual live RX',key))
            live_counts[key]+=1
        try:return fn(self,*a,**kw)
        except BaseException:counts[observed_label]['exceptions']+=1;raise
    return f

def forbid_indented(fn):
    def guarded(*a,**kw):
        if kw.get('indent') is not None:
            raise AssertionError('host indented JSON encoding entered selected pretty scope')
        return fn(*a,**kw)
    return guarded

def graph_observed(fn,counts):
    def guarded(*a,**kw):
        counts['host_compact_graph_bridge']['calls']+=1
        try:return fn(*a,**kw)
        except BaseException:counts['host_compact_graph_bridge']['exceptions']+=1;raise
    return guarded
rows=[]
for profile,pair in scopes.items():
    for expected in prior['rows']:
        action,name=expected['action'],expected['input']
        if profile=='assembly-only' and name in ('duplicate.hia','truncated.hia'):continue
        argv=[action,str(files[name])]
        with patch.dict(os.environ,environment({'PATH':''}),clear=True), patch.object(NativeSourceMapIdentity,'metadata',side_effect=forbid), patch.object(NativeDiagnosticSelection,'indices',side_effect=forbid),patch.object(NativePrettyTransport,'_format_admitted',side_effect=forbid),patch.object(NativeGraphSerializer,'serialize_records',side_effect=forbid):
            ref=entry_outcome(argv);req(normalized(ref)==expected['reference'],('original reference drift',action,name))
        counts=collections.defaultdict(lambda:collections.Counter({'calls':0,'exceptions':0}))
        with patch.dict(os.environ,environment({'PATH':''}),clear=True),ExitStack() as stack:
            for module,names in ((hp,('_primitive_structure','_verify_function','_function_interfaces')),(asm,('_parse_assembly_document','_render_assembly_document')),(sm,('_source_name_reference','_source_map_document_reference','_locate_diagnostic_reference'))):
                for attr in names:stack.enter_context(patch.object(module,attr,side_effect=forbid))
            if profile=='assembly-and-json-positions':
                stack.enter_context(patch.object(hosted_preflight,'_preflight_hia_json_reference',side_effect=forbid))
                stack.enter_context(patch.object(ReferenceJsonPositions,'__init__',side_effect=forbid))
            from hepta import cli
            stack.enter_context(patch.object(cli,'_reference_hia_main',side_effect=forbid))
            stack.enter_context(patch.object(cli,'output_json',side_effect=forbid))
            stack.enter_context(patch.object(json,'dumps',forbid_indented(json.dumps)))
            stack.enter_context(patch.object(pretty_module,'_compact_graph_wire',side_effect=forbid))
            original_graph=NativeGraphSerializer.serialize
            def selected_graph_no_host(self,value):
                with patch.object(json.JSONEncoder,'iterencode',side_effect=forbid),patch.object(json.JSONEncoder,'encode',side_effect=forbid),patch.object(json,'dumps',side_effect=forbid):
                    return original_graph(self,value)
            stack.enter_context(patch.object(NativeGraphSerializer,'serialize',selected_graph_no_host))
            for cls,attr,label in methods:
                stack.enter_context(patch.object(cls,attr,observed(getattr(cls,attr),label,counts)))
            selected=capture(lambda:run_local_pure_graph_cli(argv,**kwargs(pair,profile)))
        expected_pretty=0 if ref[1].startswith('hia-asm.') else 1
        req(counts.get('pretty',{}).get('calls',0)==expected_pretty and counts.get('pretty_canonical',{}).get('calls',0)==expected_pretty and counts.get('graph',{}).get('calls',0)==expected_pretty,('exact selected pretty path cardinality',profile,action,name,dict(counts)))
        rows.append({'profile':profile,'action':action,'input':name,'reference_equals_selected':selected==ref,'reference':ref,'selected':selected,'actual_native_calls':{k:dict(v) for k,v in counts.items()}})
        print(profile,action,name,selected==ref,flush=True)
# Generic driver errors without enriched language object must still use the
# original native CLI driver formatter, not the new pretty owner.
generic=[]
missing=out/'definitely-absent-input.hia'
req(not missing.exists(),'generic missing-file fixture')
for profile,pair in scopes.items():
    argv=['verify',str(missing)]
    with patch.dict(os.environ,environment({'PATH':''}),clear=True),patch.object(NativePrettyTransport,'_format_admitted',side_effect=forbid),patch.object(NativeGraphSerializer,'serialize_records',side_effect=forbid):
        expected=entry_outcome(argv)
    req(json.loads(expected[1])['diagnostics'][0]['code']=='E_DRIVER','generic driver error reference')
    with patch.dict(os.environ,environment({'PATH':''}),clear=True),patch.object(NativePrettyTransport,'_format_admitted',side_effect=forbid),patch.object(NativeGraphSerializer,'serialize_records',side_effect=forbid),patch.object(pretty_module,'_compact_graph_wire',side_effect=forbid):
        actual=capture(lambda:run_local_pure_graph_cli(argv,**kwargs(pair,profile)))
    req(actual==expected,'generic native driver unchanged')
    generic.append({'profile':profile,'actual':actual,'expected':expected,'new_pretty_calls':0})
prior_pretty=[]
for profile,pair in scopes.items():
    for item in prior['rows']:
        if profile=='assembly-only' and item['input'] in ('duplicate.hia','truncated.hia'):continue
        argv=[item['action'],str(files[item['input']])]
        k=kwargs(pair,profile)
        for key in ('graph_manifest','graph_sha256'):del k[key]
        with patch.dict(os.environ,environment({'PATH':''}),clear=True),patch.object(NativeGraphSerializer,'serialize_records',side_effect=forbid):
            got=capture(lambda:run_local_pure_pretty_cli(argv,**k))
        prior_pretty.append({'profile':profile,'action':item['action'],'input':item['input'],'exact':normalized(got)==item['reference']})
prior_mapped=[]
for profile,pair in scopes.items():
    for item in prior['rows']:
        if profile=='assembly-only' and item['input'] in ('duplicate.hia','truncated.hia'):continue
        argv=[item['action'],str(files[item['input']])]
        k=kwargs(pair,profile)
        for key in ('pretty_manifest','pretty_sha256','canonical_manifest','canonical_sha256','graph_manifest','graph_sha256'):del k[key]
        with patch.dict(os.environ,environment({'PATH':''}),clear=True),patch.object(NativePrettyTransport,'_format_admitted',side_effect=forbid),patch.object(NativeGraphSerializer,'serialize_records',side_effect=forbid):
            got=capture(lambda:run_local_pure_mapped_cli(argv,**k))
        prior_mapped.append({'profile':profile,'action':item['action'],'input':item['input'],'exact':normalized(got)==item['reference']})
# Existing paired wrapper still runs independently, byte-identical source.
prior_paired=[]
for profile,pair in scopes.items():
    for item in prior['rows']:
        if profile=='assembly-only' and item['input'] in ('duplicate.hia','truncated.hia'):continue
        argv=[item['action'],str(files[item['input']])]
        k=kwargs(pair,profile)
        for key in ('identity_manifest','identity_sha256','diagnostic_manifest','diagnostic_sha256','pretty_manifest','pretty_sha256','canonical_manifest','canonical_sha256','graph_manifest','graph_sha256'):del k[key]
        with patch.dict(os.environ,environment({'PATH':''}),clear=True), patch.object(NativeSourceMapIdentity,'metadata',side_effect=forbid), patch.object(NativeDiagnosticSelection,'indices',side_effect=forbid),patch.object(NativePrettyTransport,'_format_admitted',side_effect=forbid),patch.object(NativeGraphSerializer,'serialize_records',side_effect=forbid):
            got=capture(lambda:run_local_pure_parser_ssa_cli(argv,**k))
        prior_paired.append({'profile':profile,'action':item['action'],'input':item['input'],'exact':normalized(got)==item['reference']})
# Old #1943 wrapper retains its separate original historical parser role.
old_rows=[]
for case in prior['rows'][:9]:
    argv=[case['action'],str(files[case['input']])]
    b,d=previous
    with patch.dict(os.environ,environment({'PATH':''}),clear=True), patch.object(NativeSourceMapIdentity,'metadata',side_effect=forbid), patch.object(NativeDiagnosticSelection,'indices',side_effect=forbid),patch.object(NativePrettyTransport,'_format_admitted',side_effect=forbid),patch.object(NativeGraphSerializer,'serialize_records',side_effect=forbid):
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
            try:run_local_pure_graph_cli(argv,**kw)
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
    with patch.object(LocalPureGraphBinding,'__init__',side_effect=forbid):control(label,validargs,k)
req(not helpers.native_helpers_scope_active() and LOCAL_PURE_MAPPED_SOURCE_V1.get() is None and LOCAL_PURE_PARSER_SSA_V2.get() is None and ca._LOCAL_PURE_SSA_V2.get() is None,'scope restored')
for label,change in (
 ('wrong-identity-pin',{'identity_sha256':'0'*64}),
 ('wrong-diagnostic-pin',{'diagnostic_sha256':'0'*64}),
 ('swap-identity-diagnostic',{'identity_manifest':fixed['diagnostic'][0],'identity_sha256':fixed['diagnostic'][1]})):
    k=kwargs(minimal,'assembly-only');k.update(change);control(label,validargs,k)
for selector in ('HEPTA_HIA_SOURCE_MAP_IDENTITY_MANIFEST','HEPTA_HIA_SOURCE_DIAGNOSTIC_SELECTION_MANIFEST'):
    with patch.dict(os.environ,environment({'PATH':'',selector:''}),clear=True):
        with patch.object(LocalPureGraphBinding,'__init__',side_effect=forbid):
            try:run_local_pure_graph_cli(validargs,**kwargs(minimal,'assembly-only'))
            except ValueError as exc:controls.append({'label':'ambient-empty-'+selector,'message':str(exc)})
            else:raise AssertionError(selector)
for k in ('identity','diagnostic'):
    rec=json.loads(minimal[0].read_bytes());rec['helpers'].append({'selector':{'identity':'HEPTA_HIA_SOURCE_MAP_IDENTITY_MANIFEST','diagnostic':'HEPTA_HIA_SOURCE_DIAGNOSTIC_SELECTION_MANIFEST'}[k],'manifest_path':fixed[k][0],'manifest_sha256':fixed[k][1]})
    p=out/('unregistered-'+k+'.json');p.write_text(json.dumps(rec))
    with patch.dict(os.environ,environment({'PATH':''}),clear=True):
        try:
            with helpers.native_helpers_scope(str(p),sha(p)):raise AssertionError(k)
        except ValueError as exc:controls.append({'label':'original-registry-unregistered-'+k,'message':str(exc)})
for label,change in (
 ('wrong-pretty-pin',{'pretty_sha256':'0'*64}),
 ('wrong-pretty-canonical-pin',{'canonical_sha256':'0'*64}),
 ('swap-pretty-canonical',{'pretty_manifest':fixed['pretty-canonical'][0],'pretty_sha256':fixed['pretty-canonical'][1]}),
 ('swap-canonical-pretty',{'canonical_manifest':fixed['pretty'][0],'canonical_sha256':fixed['pretty'][1]})):
    k=kwargs(minimal,'assembly-only');k.update(change);control(label,validargs,k)
for bad in (1.25,{'x':float('nan')},{1:'x'},object()):
    try:_compact_graph_wire(bad)
    except (ValueError,OverflowError):controls.append({'label':'host-graph-profile-'+type(bad).__name__,'refused':True})
    else:raise AssertionError('host graph profile')
cycle=[];cycle.append(cycle)
try:_compact_graph_wire(cycle)
except OverflowError:controls.append({'label':'host-graph-cycle-depth','refused':True})
else:raise AssertionError('host graph cycle')
with patch.dict(os.environ,environment({'PATH':'','HEPTA_HIA_JSON_PRETTY_MANIFEST':'unused'}),clear=True):
    with patch.object(LocalPureGraphBinding,'__init__',side_effect=forbid):
        try:run_local_pure_graph_cli(validargs,**kwargs(minimal,'assembly-only'))
        except ValueError as exc:controls.append({'label':'ambient-pretty-role','message':str(exc)})
        else:raise AssertionError('ambient pretty')
for label,change in [('wrong-graph-pin',{'graph_sha256':'0'*64}),('graph-pretty-swap',{'graph_manifest':fixed['pretty'][0],'graph_sha256':fixed['pretty'][1]})]:
    k=kwargs(minimal,'assembly-only');k.update(change);control(label,validargs,k)
with patch.dict(os.environ,environment({'PATH':'','HEPTA_HIA_JSON_GRAPH_MANIFEST':'unused'}),clear=True):
    with patch.object(LocalPureGraphBinding,'__init__',side_effect=forbid):
        try:run_local_pure_graph_cli(validargs,**kwargs(minimal,'assembly-only'))
        except ValueError as exc:controls.append({'label':'ambient-graph','message':str(exc)})
        else:raise AssertionError('ambient graph')
req(LOCAL_PURE_PRETTY_JSON_V1.get() is None and _LOCAL_PURE_GRAPH_V1.get() is None,'graph and pretty scope restored')
req(helpers.HELPERS==initial_helpers and helpers.FACTORY_VIEWS==initial_views,'original registry unchanged')
for path,pin in fixed.values():req(sha(path)==pin,path)
if mode=='installed':
    req(not any(n=='tools' or n.startswith('tools.') for n in sys.modules),'no tools module')
    for n,m in sys.modules.items():
        f=getattr(m,'__file__',None)
        if f and (n=='hepta' or n.startswith('hepta.')):req(Path(f).is_relative_to(product),('installed package module',n,f))
else:
    for n,m in sys.modules.items():
        f=getattr(m,'__file__',None)
        if f and (n=='hepta' or n.startswith('hepta.')):req(Path(f).is_relative_to(product),('union package module',n,f))
req(package_readback()==package_pins,'actual union wheel/source/installed readback unchanged')
req(sha(support)==support_pin and all(sha(union/p)==v for p,v in expected_pins.items()),'complete actual union source bytes unchanged')
req(sha(cold)=='48ab65ab654ec657431b6b583a2bb47bf7c38f059930461d1f2a62d441431eb7','current exact cold receipt unchanged')
report={'scope':'fixed explicit readonly local mapped native pretty v1, retained host graph serialization' ,'mode':mode,'rows':rows,'old_wrapper_rows':old_rows,'prior_paired_wrapper_rows':prior_paired,'prior_mapped_wrapper_rows':prior_mapped,'prior_pretty_wrapper_rows':prior_pretty,'generic_driver_rows':generic,'controls':controls,'legacy_position_exact_spans':len(spans),'unselected_and_prior_wrappers_map_native_calls_forbidden':True,'unselected_and_prior_wrappers_pretty_native_calls_forbidden':True,'selected_host_indented_dumps_forbidden':True,'base_exact_cold_qualified':True,'changed_candidate_cold_qualified':False,'union_support_sha256':support_pin,'union_source_member_count':len(expected_pins),'candidate_base_commit':os.environ['HIA_GRAPH_BASE_COMMIT'],'candidate_base_tree':os.environ['HIA_GRAPH_BASE_TREE'],'candidate_support_sha256':support_pin,'current_cold_sha256':sha(cold),'current_source_commit':'5dfcb7d51c6300194c097218eff1dd56ec43c9c0','current_source_tree':os.environ['HIA_GRAPH_COLD_TREE'],'actual_predecessor_compiled_roles':['core','parser','positions','identity','diagnostic','pretty-canonical'],'development_graph_source_outside_admitted_base':True,'prior_display_calls_forbidden':True,'unselected_grammar_native_calls_forbidden':True,'retained_host_graph_field_transfer':True,'host_json_encoder_forbidden_in_graph_serializer':True,'whole_native_delivery_qualified':False,'current_source_member_count':len(current),'historical_1999_frozen_raw_reclaimed':True,'actual_matching_2017_frozen_source_cold_sha256':sha(cold2017),'actual_matching_2017_source_count':len(current2017),'package_exact_current_member_count':len(package_pins),'wheel_crc_member_count':expected_crc,'wheel_sha256':sha(wheel),'live_RX_counts':dict(live_counts),'artifact_pins':artifact_pins,'original_helper_registry_unchanged':True,'default_changed':False}
(out/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print('exact rows',sum(x['reference_equals_selected'] for x in rows),'of',len(rows),'old wrapper',sum(x['exact'] for x in old_rows),'controls',len(controls),flush=True)
req(all(x['reference_equals_selected'] for x in rows) and all(x['exact'] for x in old_rows) and all(x['exact'] for x in prior_paired) and all(x['exact'] for x in prior_mapped) and all(x['exact'] for x in prior_pretty),'differential mismatch retained')
