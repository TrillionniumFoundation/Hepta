"""New deterministic local helper builds on recovered historical #2017 admission.
Original package selection bytes are checked against published prior exact pins.
No reconstruction of missing historical build logs, no current cold claim.
"""
from pathlib import Path
from hashlib import sha256
import sys,json,gzip
D=Path('/workspace/scratch/686d2b155c4e/hia-wave17-recovered')
root=D/'historical-source';current=D/'repo';out=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from tools.build_hia_json_preflight import admit_cold_build,build as common_build
from tools.build_hia_sha256 import build as sha_build
from tools.build_hia_cli_native import build as cli_build
from tools.qualify_hia_selfhost import compile_stage
from tools.hia_selfhost_native_observer import independent_reference,build as observer_build
sha=lambda b:sha256(b).hexdigest()
def need(x,m):
    if not x:raise ValueError(m)
def dump(p,d):
    with p.open('x') as f:json.dump(d,f,sort_keys=True,indent=2);f.write('\n')
b3=D/'recovered-historical-B3.image.bin';cold=D/'2017-cold.json'
raw=cold.read_bytes();comp=b3.read_bytes()
need(sha(raw)=='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
     and sha(comp)=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96','exact historical recovered admission inputs')
sources=admit_cold_build(comp,raw);need(len(sources)==5418,'exact full historical source admission')
pins_path=current/'evidence/hia_wave16-grammar-cache-keyword-convergence-20261225/compatibility-source-prior-report.json.gz'
pins_report_raw=gzip.decompress(pins_path.read_bytes())
need(sha(pins_report_raw)=='027545d0c0024097981ef196c9512e98bf470163da66cfd5b46fa0b246353e56','exact original published compatibility prior raw report')
pins=json.loads(pins_report_raw)['artifact_pins']
roles={'canonical':'examples/hia_bootstrap/json_canonical.hepta','cli-control':'examples/hia_bootstrap/cli_control.hepta',
 'cli-format':'examples/hia_bootstrap/cli_format.hepta','core':'hepta/_core_ssa_v2/core-admission-ssa-v2.hepta',
 'decode':'examples/hia_bootstrap/json_decode.hepta','diagnostic':'examples/hia_bootstrap/source_diagnostic_selection.hepta',
 'graph':'hepta/_json_graph/json-graph-records.hepta','identity':'examples/hia_bootstrap/source_map_identity.hepta',
 'old-parser':'examples/hia_bootstrap/assembly_core_frontend.hepta','parser':'hepta/_assembly_eof_v2/assembly-eof-diagnostic-v2.hepta',
 'positions':'examples/hia_bootstrap/json_source_positions.hepta','preflight':'examples/hia_bootstrap/json_preflight.hepta',
 'pretty':'hepta/_json_pretty/json-pretty.hepta','renderer':'examples/hia_bootstrap/assembly_renderer.hepta',
 'sha256':'examples/hia_bootstrap/sha256.hepta'}
for role,path in roles.items():
    need(sha((root/path).read_bytes())==sources[path]==sha((current/path).read_bytes())==pins[role]['source_sha256'],
         'exact historical admitted and current source bytes '+role)
published={
 'core':'experiments/hia_local_paired_parser_ssa_v2_20261224/core-manifest.json',
 'parser':'experiments/hia_local_paired_parser_ssa_v2_20261224/parser-manifest.json',
 'positions':'experiments/hia_local_paired_parser_ssa_v2_20261224/positions-manifest.json',
 'identity':'experiments/hia_local_mapped_source_cli_20261224/identity-manifest.json',
 'diagnostic':'experiments/hia_local_mapped_source_cli_20261224/diagnostic-manifest.json',
 'graph':'experiments/hia_native_json_graph_cli_20261224/graph-development-manifest.json',
 'pretty':'experiments/hia_native_json_pretty_cli_20261224/pretty-development-manifest.json',
 'canonical':'experiments/hia_native_json_pretty_cli_20261224/canonical-matching-1953-manifest.json'}
for k,rel in published.items():
    m=(current/rel).read_bytes();need(sha(m)==pins[k]['manifest_sha256'],'published exact original manifest '+k)
records=[]
def check(role,manifest,provenance):
    m=manifest.read_bytes();v=json.loads(m)
    image=manifest.parent/v['image_path'];img=image.read_bytes()
    need(sha(m)==pins[role]['manifest_sha256'] and sha(img)==pins[role]['image_sha256'] and v['image_sha256']==sha(img)
         and v['source_sha256']==pins[role]['source_sha256'] and v['compiler_sha256']==sha(comp),'exact previous selected static bytes '+role)
    if role in published:need(m==(current/published[role]).read_bytes(),'exact original published manifest bytes '+role)
    records.append({'role':role,'manifest':str(manifest),'manifest_sha256':sha(m),'image':str(image),'image_sha256':sha(img),
                    'image_bytes':len(img),'source_sha256':v['source_sha256'],'provenance':provenance})
    print('EXACT',role,sha(m),sha(img),flush=True)

# Original display selector dependencies recovered byte-for-byte, not rebuilt.
check('positions',out/'positions/manifest.json','PUBLISHED_ORIGINAL_MANIFEST_AND_IMAGE_RECOVERED')
# Matching-source original builders produce actual fresh build logs and static manifests.
for role,kind in (
    ('canonical','canonical'),('decode','decode'),('preflight','preflight'),('renderer','assembly-renderer'),
    ('identity','source-map-identity'),('diagnostic','source-diagnostic-selection'),('old-parser','assembly-core')):
    p=common_build(out/role,b3,cold,candidate=kind)
    check(role,p,'NEW_ORIGINAL_HISTORICAL_2017_MATCHING_SOURCE_BUILD_PRIOR_BYTES_EQUAL')
check('sha256',sha_build(out/'sha256',b3,cold),'NEW_ORIGINAL_HISTORICAL_2017_MATCHING_SOURCE_BUILD_PRIOR_BYTES_EQUAL')
cli=cli_build(out/'cli',b3,cold)
need(sha(cli.read_bytes())=='1b2a4680387d752633cd5db7195c7f0f93b3a83bb90e8309098db04408b37169','exact previous CLI bundle static manifest')
for role in ('control','format'):check('cli-'+role,cli.parent/role/'manifest.json','NEW_ORIGINAL_HISTORICAL_2017_MATCHING_SOURCE_BUILD_PRIOR_BYTES_EQUAL')
# Prior exact experimental manifests are published; compile actual original
# admitted source bytes first, require exact image identity, then copy original
# immutable manifest bytes. New compile receipt is explicitly separate.
for role in ('core','parser','graph','pretty'):
    m=(current/published[role]).read_bytes();v=json.loads(m);folder=out/role
    folder.mkdir();name=v['image_path'];need(name.endswith('.image.bin') and '/' not in name,'exact published image name')
    image,receipt=compile_stage(folder,name.removesuffix('.image.bin'),b3,(root/roles[role]).read_bytes())
    need(image.name==name and sha(image.read_bytes())==v['image_sha256'],'actual new original B3 image exact published pin '+role)
    (folder/'manifest.json').write_bytes(m)
    dump(folder/'new-build-provenance.json',{'actual_recovered_historical_cold_sha256':sha(raw),'actual_historical_source_members':len(sources),
        'actual_B3_sha256':sha(comp),'source_path':roles[role],'source_sha256':v['source_sha256'],'native_compile_receipt':receipt,
        'original_manifest_bytes_recovered':True,'new_image_equal_published_original_sha256':True,'old_raw_receipt_reconstructed':False,
        'current_matching_cold_qualified':False,'default_changed':False})
    check(role,folder/'manifest.json','NEW_HISTORICAL_ADMITTED_B3_BUILD_PUBLISHED_MANIFEST_RECOVERED')
need(len(records)==15,'complete static helper artifact inventory')
need(b3.read_bytes()==comp and cold.read_bytes()==raw and admit_cold_build(comp,raw)==sources,'historical admitted source custody after')
line=Path('/workspace/scratch/686d2b155c4e/hia-diagnostic-v3-recovered-2032/prior-1993/line-span-first.image.bin')
reason=Path('/workspace/scratch/686d2b155c4e/hia-diagnostic-v3-recovered-2032/reason-old.image.bin')
need(sha(line.read_bytes())=='4751d23be93c95230cf3663f0927c2a4fa21ea409da19cdc1c585be7c5acad69'
     and sha(reason.read_bytes())=='3d2b5c49aed3c22896b46b01587e31d86fd43b5341b5e0a5b87b387c9492a4d5','exact already recovered original display images')
need(sha((out/'cold1953.json').read_bytes())=='2dc1f9c63613afbaec21dbb18c008bc94c93a324e754cbf1a4086b9d4533631b'
     and sha((out/'cold1999.json').read_bytes())=='48ab65ab654ec657431b6b583a2bb47bf7c38f059930461d1f2a62d441431eb7','exact recovered display cold reports')
mapping={r['role']:r['manifest'] for r in records if not r['role'].startswith('cli-')}
mapping['cli']=str(cli);mapping['cold1953']=str(out/'cold1953.json');mapping['cold1999']=str(out/'cold1999.json')
mapping['line_image']=str(line);mapping['reason_image']=str(reason)
dump(out/'compatibility-artifacts-recovered.json',mapping)
dump(out/'actual-recovery-build-report.json',{'status':'ALL_EXACT_PRIOR_STATIC_SELECTIONS_RESTORED','actual_historical_2017_source_members':len(sources),
 'actual_historical_cold_sha256':sha(raw),'actual_historical_B3_sha256':sha(comp),'actual_prior_report_sha256':sha(pins_report_raw),
 'artifacts':records,'cli_bundle_sha256':sha(cli.read_bytes()),'mapping':mapping,
 'prior_raw_build_receipts_not_reconstructed':True,'current_cold_qualified':False,'default_changed':False,'runtime_authority':False})
