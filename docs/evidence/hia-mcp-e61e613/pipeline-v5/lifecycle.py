"""Consume a private v5 discovery, emit one compile-only object and replay the original owners."""
import base64
import json
import os
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from replay_private import digest, encode, report_for, require


TOOL = '89282be8da6205adedd57012a8625c832c7d595e77a75e67789922885ebbe212'
PROGRAM = '4cc0cd67d7930853772ddacb02b884554fc1bd32deb0b8fd1a39cb33e8f9fda4'
CORE = 'fc8fe31ec3d9079b181d82cbda5e0d2f868faaa61d598a0457c5f8a577c01a7a'
OBJECT = '4ef969e70f73cdab0585e52eb6e93da4b464b6a755e15026d3086bff7272bd24'
PROFILE = 'hepta.hia.agent.complete-pipeline-source-object.v1'
RUNTIME = '38390c14a411840473924fc1e4f115adc921e4ca'
HEPTA = 'e61e6136b1751c7b596dfb9021fe8b3c0c75f43e'


def sha(path):
    return digest(path.read_bytes())


def save(path,obj):
    with path.open('xb') as stream:
        stream.write(encode(obj) + b'\n')
        stream.flush()
        os.fsync(stream.fileno())


def main(d,binary,config_pin,binary_pin,preflight_pin,env=None):
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'Python -IB')
    q = d/'preflight'
    cfg = d/'runtime-config.json'
    require(sha(cfg) == sha(q/'runtime-config.json') == config_pin and sha(binary) == binary_pin and
            sha(q/'preflight.json') == preflight_pin and sha(HERE/'program.json') == PROGRAM and
            sha(HERE/'hia_candidate_cross_host_v5.py') == TOOL and sha(HERE/'hia_agent_native_transport.py') ==
            '86c100d949c1740f040e2aa3759b2709a0e5fb153a6c9860931fc67720e06dc4', 'operator pins')
    from hia_agent_native_transport import MCPStdio
    from hia_candidate_cross_host_v5 import implementation
    evidence,observer,support,payload,identity = implementation()

    def original(name):
        return evidence.decode((q/name).read_bytes())

    candidate = original('candidate.json')
    result = original('preflight.json')
    require(candidate['schema']=='hepta.hia.unified-candidate.v5' and candidate['source_qualified'] is True
            and candidate['qualification_implementation'] == identity
            and candidate['source_pair']['runtime_commit']==RUNTIME and candidate['source_pair']['hepta_commit']==HEPTA
            and result['schema']=='hepta.hia.candidate-preflight.v5' and result['status']=='passed'
            and result['candidate_sha256']==sha(q/'candidate.json') and not result['production_deployed']
            and result['configuration_sha256']==config_pin and candidate['controller']['runtime_binary_sha256']==binary_pin,
            'completed private candidate')
    for name,pin in result['evidence']['captures'].items():
        require(Path(name).name==name and sha(q/name)==pin,'changed discovery capture')

    config = original('runtime-config.json')
    p = config['hia_worker']
    signature = digest(encode(p))
    pins = candidate['source_pair']['installation']
    require(signature==candidate['worker_profile_sha256'] and all(p[k]==v for k,v in pins.items()) and
            p['complete_pipeline_source_profile']==PROFILE and config['state_dir']==str(d/'controller'),
            'profile identity')
    pages = original('manifest-pages.json')
    raw = ''.join(x['response']['result']['content'] for x in pages['pages']).encode()
    manifest = evidence.decode(raw)
    require(digest(raw)==pages['artifact']['sha256'] and manifest['installation']==pins,
            'original Worker manifest')
    prof = manifest['profiles']
    source = json.loads((HERE/'program.json').read_bytes())
    common = dict(catalog_sha256=pins['catalog_sha256'])
    recordings = []
    output = d/'compile'
    output.mkdir(mode=0o700)

    def owners():
        return {x.name:sha(x) for x in (d/'controller/jobs').glob('*.json')}

    def client():
        return MCPStdio([str(binary),'mcp','--runtime-config',str(cfg)],cwd=d,env=env)

    def call(tool,**parameters):
        args = dict(**common,**parameters)
        n = str(len(recordings)+1).zfill(3)
        save(output/(n+'-intent.json'),dict(tool=tool,arguments=args))
        received = server.call(tool,args)
        save(output/(n+'-response.json'),received)
        require(received.get('status')=='completed',tool+' did not complete, preserve the original operation')
        request = dict(schema='hia-agent-worker-request-v1',tool=tool,arguments=args,
                       profile_sha256=signature,**common)
        recordings.append((digest(encode(request)),tool,args,received))
        return received['result']

    old = owners()
    with client() as server:
        require(server.list_tools()==original('native-tools.json')['tools'],'tool catalog')
        inputs = {}
        for name in ('workload','objective','costs','core'):
            value = call('hia_artifact',request_key='compile-'+name,artifact_profile=prof['artifact'],
                         source=dict(kind='utf8',text=source[name]))
            require(value['artifact']['sha256']==digest(source[name].encode())
                    and not value['execution_authority_granted'],'input bytes')
            inputs[name]=value['artifact']
        context = call('hia_context',request_key='compile-context',compiler_profile=prof['compiler'],
                       target_profile=prof['target'],baseline_program=None,workload=inputs['workload'],
                       objective=inputs['objective'],budget=dict(max_candidates=16,max_model_tokens=0,
                       max_total_wall_ms=600000,max_native_wall_ms=20000,max_memory_bytes=str(256<<20),
                       cost_policy=inputs['costs']))['context']
        admitted = call('hia_candidate',request_key='compile-candidate',context=context,
                        change=dict(kind='import',format='core-json',source=inputs['core']))
        core = admitted['candidate']
        require(core['sha256']==CORE and admitted['core_admitted'] and not admitted['adopted']
                and not admitted['behavior_equivalence_proved'],'Core candidate')
        checked = call('hia_verify',request_key='compile-verify',context=context,candidate=core,
                       base_program=None,validation_profile=prof['validation'],subject=dict(kind='core'),
                       claims=['core_admission'])
        proof, = checked['checks']
        require(checked['candidate']==core and proof['claim']=='core_admission' and proof['status']=='proved'
                and not proof['execution_authority_granted'] and proof['checker']['installation']==pins,
                'admission proof')
        built = call('hia_emit',request_key='compile-emit',context=context,candidate=core,
                     backend_profile=prof['backend'],output_kind='object',
                     codegen=dict(kind='canonical',lowering_profile=prof['lowering']),
                     verification_receipts=[checked['verification_receipt']])
        require(built['complete_pipeline_source_profile']==PROFILE and built['object_format']=='elf'
                and built['target_triple']=='x86_64-unknown-linux-gnu' and built['candidate']==core
                and built['codegen_backend']=='hia-native-complete-pipeline-source'
                and all(built[k] is False for k in ('adopted','external_assembler_used','linker_used',
                    'llvm_codegen_used','native_execution_observed')),'compile-only producer')
        artifact = built['native_artifact']
        page = call('hia_read',artifact=artifact,max_bytes=65536)
        require(page['artifact']==artifact and page['next_cursor'] is None and page['encoding']=='base64',
                'binary object read')
        obj = base64.b64decode(page['content'],validate=True)
        require(digest(obj)==artifact['sha256']==OBJECT and len(obj)==936 and obj.startswith(b'\x7fELF')
                and obj[16:20]==b'\x01\x00\x3e\x00','native reference comparison')
        with (output/'core.o').open('xb') as file:
            file.write(obj)
    stable = owners()
    new = set(stable)-set(old)
    expected = {key:(tool,args,result) for key,tool,args,result in recordings}
    require(server.process.returncode==0 and old.items()<=stable.items()
            and len(new)==len(expected)==len(recordings)==9,'owner inventory')
    replays, found = [], {}
    with client() as restarted:
        for key,tool,args,reply in recordings:
            if tool in ('hia_candidate','hia_verify','hia_emit','hia_read'):
                require(restarted.call(tool,args)==reply and owners()==stable,'restart replay')
                replays.append(key)
        for name in sorted(new):
            record = json.loads((d/'controller/jobs'/name).read_bytes())
            require(record['host']==p['host'],'job destination')
            raw = report_for(restarted,dict(host=record['host'],job_id=record['id']))
            receipt = json.loads(raw)
            key = receipt['request_sha256']
            require(key not in found and key in expected and receipt['schema']=='hia-agent-worker-report-v1'
                    and receipt['complete'] is True and receipt['profile_sha256']==signature
                    and receipt['response']==expected[key][2] and receipt['tool']==expected[key][0]
                    and all(receipt[k]==v for k,v in pins.items()),'original terminal response')
            found[key] = digest(raw)
    require(restarted.process.returncode==0 and owners()==stable and set(found)==set(expected) and
            sha(binary)==binary_pin and sha(cfg)==config_pin,'original terminal coverage')
    reports = [found[key] for key,*_ in recordings]
    summary = dict(schema='hepta.audit.pipeline-object-ssh.v1',runtime=RUNTIME,hepta=HEPTA,
                   binary_sha256=binary_pin,config_sha256=config_pin,profile_sha256=signature,
                   preflight_sha256=preflight_pin,pins=pins,program_sha256=PROGRAM,core_sha256=CORE,
                   object_sha256=digest(obj),object_bytes=len(obj),build_receipt_sha256=built['build_receipt']['sha256'],
                   verification_receipt_sha256=checked['verification_receipt']['sha256'],
                   claim=proof['claim'],status=proof['status'],terminal_jobs=len(reports),unchanged_inventory=True,
                   terminal_sha256=reports,replayed_sha256=[found[k] for k in replays],
                   machine_refinement_proved=False,object_executed=False,production=False)
    save(output/'summary.json',summary)
    print(sha(output/'summary.json'))


if __name__ == '__main__':
    os.umask(0o077)
    d,binary,cfg,binsha,preflight = sys.argv[1:]
    main(Path(d).resolve(),Path(binary).resolve(),cfg,binsha,preflight)
