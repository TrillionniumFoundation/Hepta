"""Verify the public v5 evidence, joining original controller and Worker summaries."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parent
HEPTA = '67e4f7714b5761a7d63ad91ecd181858b5827835'
RUNTIME = '38390c14a411840473924fc1e4f115adc921e4ca'
PROGRAM = '4cc0cd67d7930853772ddacb02b884554fc1bd32deb0b8fd1a39cb33e8f9fda4'
CORE = 'fc8fe31ec3d9079b181d82cbda5e0d2f868faaa61d598a0457c5f8a577c01a7a'
OBJECT = '4ef969e70f73cdab0585e52eb6e93da4b464b6a755e15026d3086bff7272bd24'
HIA = 'e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9'
LINUX = 'd261922517ce9639795906e47fa20fcd8ed71ab8e30f25a89a08c449cb9147f7'
MAC = '6cec0b7b23f08c774ece5c25dd6c9a270dfc699ddf4ba61ccc0e2e767eb7a423'
INSTALLATION = dict(worker_sha256='df78dae2c2f286ff3fef921ae98eb0032d14cd85c48fda681b2c9037d8668869',
                    backend_sha256='2df50b159eba789e427514d6feb3f5f95611d9743875578ca44093926e8a3c46',
                    catalog_sha256=HIA)
SUPPORT = {
    'hia_candidate_cross_host.py':'172e202b4a901c36612bd3a7047939d922d52398d514f6206bfae44262772506',
    'hia_candidate_cross_host_v5.py':'89282be8da6205adedd57012a8625c832c7d595e77a75e67789922885ebbe212',
    'hia_candidate_preflight.py':'9e505ef39697fb3f27e05e01e6f363a567c3f0bf90c363e3aaee771741ce709e',
    'hia_worker_source_evidence.py':'5f7ec347aa61c201570c4db254edfd6127da59727940fc71710da576c30d8486',
    'hia_worker_source_observer.py':'72b99f85b23b6bb08b432f5ad7d37a4a4bc01412166b8328c5bbfd92536c587d',
    'hia_agent_native_transport.py':'86c100d949c1740f040e2aa3759b2709a0e5fb153a6c9860931fc67720e06dc4'
}
ROLES = ('discovery','compile','worker','controller-streams','worker-streams')
CASES = ('local','cross')


def require(value, label):
    if not value:
        raise ValueError(label)


def digest(value):
    return sha256(value).hexdigest()


def valid(value):
    return type(value) is str and re.fullmatch('[0-9a-f]{64}',value) and value != '0'*64


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',',':'), allow_nan=False).encode()


def fields(obj, fixed, hashes=()):
    require(type(obj) is dict and set(obj)==set(fixed)|set(hashes),'field inventory')
    require(all(canonical(obj[k])==canonical(v) for k,v in fixed.items()),'changed observation')
    require(all(valid(obj[k]) for k in hashes),'malformed digest')


def traced(n):
    fields(n,dict(schema='hepta.audit.traced-compiler.v1',identities=INSTALLATION,
           status='ACTUAL_NATIVE_AGENT_OBJECT_AND_RESTART_REPLAY_PASS',distinct_workers=13,cold_checks=11,
           compiler_exec_count=1,fresh_worker_replays=3,object_sha256=OBJECT,program_sha256=PROGRAM,
           compiler_sha256='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96',
           executable_sha256='fdfcbd238cb05abef48ae7c0caf184c27c15ce1b0af230fe2d71cacf327d7046',
           generated_object_executed=False,MCP_transport_qualified=False,machine_refinement_proved=False,
           whole_worker_self_hosted=False),
           ('cold_report_sha256','nested_report_sha256','manifest_sha256','native_result_sha256',
            'traces_sha256','receipt_sha256'))


def trial(rows, name, n):
    d,c,w,a,b = [rows[name+'-'+role] for role in ROLES]
    cross = name=='cross'
    binary = MAC if cross else LINUX
    extra = {}
    if cross:
        v = d['v4_rejection']
        fields(v,dict(status='rejected',first_page_bytes=65536,next_cursor_present=True,same_producer=True),
               ('rejected_sha256','source_before_sha256','transcript_sha256'))
        extra['v4_rejection'] = v
    else:
        require(valid(d['cleanup_sha256']),'private fixture cleanup')
        extra['cleanup_sha256'] = d['cleanup_sha256']
    fields(d['captures'],{},('manifest-pages.json','worker-manifest.json','discovery-resources.json',
                             'native-tools.json','stdio-transcript.json'))
    fields(d['source_observations'],{},('source-after-owner.json','source-before-owner.json'))
    require(type(d['transcript_records']) is int and d['transcript_records'] >= 68,'transcript count')
    fields(d,dict(schema='hepta.audit.paged-discovery.v1',preflight_schema='hepta.hia.candidate-preflight.v5',
            hepta=HEPTA,hepta_tree='724b9105f7df9de892b6039b742fe1f320fc2dca',runtime=RUNTIME,
            runtime_tree='bbc319055b711f569106284406e083f36961cca1',binary_sha256=binary,
            architecture='arm64' if cross else 'x86_64',system='Darwin' if cross else 'Linux',
            source_files=dict(hepta=6799,runtime=11667),source_bytes=dict(hepta=225544473,runtime=457553118),
            worker_files=530,installation=INSTALLATION,owner_pages=dict(before=135,after=135),
            implementation={k:v for k,v in SUPPORT.items() if k!='hia_agent_native_transport.py'},
            checks=dict(hia_catalog_sha256=HIA,hia_tool_count=12,tool_count=126,
                 whole_server_catalog_sha256='3e97237b1cecfcee2d9cb512fcbb34cc2b386909772f8dbf90dbfcb40af1932a'),
            completed_calls=dict(hia_describe=1,hia_read=65),manifest_bytes=259797,manifest_pages=4,
            reference_count=39,resource_count=39,total_pages=61,total_bytes=1981314,production=False,
            contract_sha256='2879afddda15215f420ad8085ddfcc5d55d4a8152d2398c6c97b5150d12779f1',
            build_attested=False,captures=d['captures'],source_observations=d['source_observations'],
            transcript_records=d['transcript_records'],**extra),
            ('config_sha256','candidate_sha256','preflight_sha256','manifest_sha256'))
    ids = c['terminal_sha256']
    require(type(ids) is list and all(valid(x) for x in ids) and len(ids)==len(set(ids))==9,'jobs')
    fields(c,dict(schema='hepta.audit.pipeline-object-ssh.v1',hepta=HEPTA,runtime=RUNTIME,binary_sha256=binary,
            config_sha256=d['config_sha256'],preflight_sha256=d['preflight_sha256'],pins=INSTALLATION,
            object_sha256=OBJECT,object_bytes=936,core_sha256=CORE,program_sha256=PROGRAM,claim='core_admission',
            status='proved',machine_refinement_proved=False,object_executed=False,production=False,
            terminal_jobs=9,terminal_sha256=ids,replayed_sha256=ids[-4:],unchanged_inventory=True),
            ('build_receipt_sha256','verification_receipt_sha256','profile_sha256'))
    fields(a,dict(schema='hepta.audit.pipeline-original-streams.v1',original_pairs=75,
            config_sha256=d['config_sha256'],profile_sha256=c['profile_sha256'],source_sha256=a['source_sha256']),
            ('request_response_sha256',))
    fields(a['source_sha256'],{},('before','after'))
    require(canonical(a)==canonical(b),'independent endpoint commitments')
    fields(w,dict(schema='hepta.audit.pipeline-linux.v1',config_sha256=d['config_sha256'],
            profile_sha256=c['profile_sha256'],manifest_sha256=d['manifest_sha256'],source_sha256=a['source_sha256'],
            executable_sha256=n['executable_sha256'],producer_manifest_sha256=n['manifest_sha256'],
            build_receipt_sha256=c['build_receipt_sha256'],verification_receipt_sha256=c['verification_receipt_sha256'],
            object_sha256=OBJECT,terminal_jobs=77,compile_sha256=sorted(ids),target_executed=False,production=False,
            tools=dict(hia_describe=1,hia_read=66,hia_artifact=4,hia_context=1,hia_candidate=1,hia_verify=1,hia_emit=1),
            capture=dict(execution='sealed-memfd-exec',leader_reaped=True,returncode=0,runtime_executable_dependencies=[],
                stderr_bytes=0,stderr_complete=True,stderr_sha256=digest(b''),stdin_bytes=1185,stdin_written_bytes=1185,
                stdin_sha256='805d08271cfa6b14a5e04ccb90b1180be70be68fc05c87da71f894f88e35ffa9',
                stdout_bytes=936,stdout_complete=True,stdout_sha256=OBJECT)),
            ('terminal_inventory_sha256','inner_sha256'))
    return [*ids,*a['source_sha256'].values(),*d['source_observations'].values(),d['config_sha256'],
            c['profile_sha256'],c['build_receipt_sha256'],c['verification_receipt_sha256'],w['inner_sha256'],
            w['terminal_inventory_sha256'],d['preflight_sha256'],d['candidate_sha256'],a['request_response_sha256'],
            d['captures']['stdio-transcript.json']]


def validate(rows):
    n = rows['traced']
    traced(n)
    rejected = rows['v4-controller']
    require(canonical(rejected)==canonical(rows['v4-worker']),'independent v4 observations')
    fields(rejected,dict(schema='hepta.audit.incomplete-manifest-pair.v1',production=False,
            original_jobs=3,first_page_bytes=65536,next_cursor_present=True),
            ('source_sha256','manifest_sha256','profile_sha256','config_sha256',
             'first_page_sha256','request_response_sha256'))
    for lane in CASES:
        require(rows[lane+'-discovery']['config_sha256']!=rejected['config_sha256']
                and rows[lane+'-compile']['profile_sha256']!=rejected['profile_sha256']
                and rows[lane+'-worker-streams']['source_sha256']['before']!=rejected['source_sha256'],
                'independent v4 control')
    all_ids = [key for name in CASES for key in trial(rows,name,n)]
    require(len(all_ids)==len(set(all_ids)),'reused original evidence')
    for key in ('native-tools.json','worker-manifest.json'):
        require(rows['cross-discovery']['captures'][key]==rows['local-discovery']['captures'][key],
                'different catalogs or Worker discovery')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--rerun',type=Path,help='separate redacted results using the same frozen inputs')
    parser.add_argument('--tools',type=Path,help='directory containing original support scripts')
    opts = parser.parse_args()
    if opts.tools:
        for file,pin in SUPPORT.items():
            require(digest((opts.tools/file).read_bytes())==pin,'support digest '+file)
    if not opts.rerun:
        for line in (ROOT/'SHA256SUMS').read_text().splitlines():
            pin,file = line.split()
            require(Path(file).name==file and digest((ROOT/file).read_bytes())==pin,'fixture digest '+file)
    rows = {}
    for key in ['traced','v4-controller','v4-worker']+[a+'-'+b for a in CASES for b in ROLES]:
        raw = ((opts.rerun or ROOT)/(key+'.json')).read_bytes()
        obj = json.loads(raw)
        require(canonical(obj)+b'\n'==raw,'canonical single result')
        rows[key] = obj
    require(digest((ROOT/'program.json').read_bytes())==PROGRAM,'original program')
    validate(rows)
    rejected = 0
    for key,value in rows.items():
        for field in value:
            bad = deepcopy(rows)
            bad[key][field] = None
            try:
                validate(bad)
            except (ValueError, TypeError, KeyError):
                rejected += 1
            else:
                raise AssertionError('accepted missing '+key+' '+field)
    for key,field,value in [('local-worker','production',True),('cross-compile','object_executed',True),
            ('local-discovery','manifest_pages',1),('cross-worker','terminal_jobs',76),
            ('cross-compile','replayed_sha256',rows['cross-compile']['replayed_sha256'][::-1]),
            ('local-worker','source_sha256',rows['cross-worker']['source_sha256']),
            ('cross-worker-streams','request_response_sha256','a'*64),
            ('local-compile','object_bytes',True),('local-compile','machine_refinement_proved',True)]:
        bad = deepcopy(rows)
        bad[key][field] = value
        try:
            validate(bad)
        except ValueError:
            rejected += 1
        else:
            raise AssertionError('accepted mutation '+key+' '+field)
    print('PASS 3 separate v4 control jobs, 2 v5 routes, 154 original jobs, 18 compile-path jobs, 8 restart replays,',
          rejected,'rejected variants')


if __name__=='__main__':
    main()

