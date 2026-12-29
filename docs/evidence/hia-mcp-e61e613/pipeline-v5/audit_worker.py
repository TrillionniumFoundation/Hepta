"""Recheck the Linux original closed native traces and all SSH owners without execution."""
import argparse
import base64
from collections import Counter
import json
import os
from pathlib import Path
import re
import sys


HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from replay_private import require, digest, encode
from lifecycle import CORE, OBJECT, PROGRAM, sha, save


SOURCE = '72b99f85b23b6bb08b432f5ad7d37a4a4bc01412166b8328c5bbfd92536c587d'


def read(path):
    require(path.is_file() and not path.is_symlink(),'ordinary retained file')
    return json.loads(path.read_bytes())


def native(root,expected):
    p = root/'native'
    require(sha(p/'native-result.json')==expected,'native result pin')
    result = read(p/'native-result.json')
    require(result['status']=='ACTUAL_NATIVE_AGENT_OBJECT_AND_RESTART_REPLAY_PASS'
            and not any(result[k] for k in ('generated_object_executed','MCP_transport_qualified',
                                            'machine_refinement_proved','whole_worker_self_hosted'))
            and result['compiler_exec_count']==1 and result['fresh_worker_replays']==3,'native controls')
    observations = result['worker_observations']
    require(len(observations)==len({v['pid'] for v in observations})==13,'distinct native workers')
    for i,obs in enumerate(observations):
        prefix = p/(str(i).zfill(2)+'-'+obs['label'])
        for key,suffix in (('request','.request.json'),('stdout','.stdout'),('stderr','.stderr'),('trace','.execve')):
            require(sha(prefix.with_suffix(suffix))==obs[key+'_sha256'],'original '+key)
        entries = [line for line in prefix.with_suffix('.execve').read_text().splitlines()
                   if re.search(r'execve\("/proc/self/fd/[0-9]+"',line)]
        require(len(entries)==obs['native_compiler_exec_count']==int(i==9) and
                all(line.rstrip().endswith('= 0') for line in entries) and obs['returncode']==0
                and obs['stderr_sha256']==digest(b''),'only one traced compilation')
    for i,name in enumerate(('candidate','verify','emit'),start=7):
        for suffix in ('.request.json','.stdout'):
            require((p/(str(i).zfill(2)+'-'+name+suffix)).read_bytes()==
                    (p/(str(i+3)+'-'+name+'-replay'+suffix)).read_bytes(),'exact fresh replay')
    for key,name in (('cold_report','cold-report.json'),('nested_report','nested-report.json'),
                     ('manifest','pipeline/build.json'),('executable','pipeline/hia-workspace-compile'),
                     ('object','core.o'),('receipt','workspace.receipt.json')):
        require(sha(p/name)==result[key+'_sha256'],'native '+key)
    cold = read(p/'cold-report.json')
    require(cold['status']=='COLD_SELFHOST_REPLAY_PASS' and cold['source_manifest']==result['source_manifest']
            and cold['generation_sha256']==[result['compiler_sha256']]*3 and len(cold['checks'])==11 and
            all(v is True for v in cold['checks'].values()),'cold identity')
    program = {name:read(p/(str(i).zfill(2)+'-'+name+'.request.json'))['arguments']['source']['text']
               for i,name in enumerate(('workload','objective','costs','core'),start=2)}
    require(digest(encode(program))==PROGRAM,'native program')
    if not (root/'program.json').exists():
        with (root/'program.json').open('xb') as out:
            out.write(encode(program))
    require(sha(root/'program.json')==PROGRAM,'selected program')
    return result,dict(schema='hepta.audit.traced-compiler.v1',native_result_sha256=expected,
        traces_sha256=digest(encode([row['trace_sha256'] for row in observations])),
        distinct_workers=len(observations),program_sha256=PROGRAM,cold_checks=11,
        **{key:result[key] for key in ('status','cold_report_sha256','nested_report_sha256','compiler_sha256',
            'manifest_sha256','executable_sha256','receipt_sha256','object_sha256','compiler_exec_count',
            'fresh_worker_replays','generated_object_executed','machine_refinement_proved',
            'whole_worker_self_hosted','MCP_transport_qualified','identities')})


def inspect(root,d,n):
    profile = read(d/'prepared/runtime-config.json')['hia_worker']
    signature = digest(encode(profile))
    installation = n['identities']
    require(all(profile[k]==v for k,v in installation.items()),'same native implementation')
    observed,sources,closed = {},{},[]
    for folder in sorted((d/'owner/jobs').iterdir()):
        require(folder.is_dir() and not folder.is_symlink(),'owner root')
        terminal = read(folder/'exit.json')
        inp,raw = (folder/'stdin.bin').read_bytes(),(folder/'stdout.log').read_bytes()
        require(terminal['job_id']==folder.name and terminal['terminal_publication_protocol']==1
                and type(terminal['exit_code']) is int and terminal['exit_code']==0 and terminal['output_durable']
                and terminal['output_complete'] and not terminal['timed_out'] and not terminal['cancelled']
                and not (folder/'stderr.log').read_bytes(),'Worker terminal')
        for key,size in (('stdout',len(raw)),('stderr',0)):
            require(terminal['log_bytes'][key]=={'seen':size,'stored':size} and terminal['log_synced'][key]
                    and not terminal['log_truncated'][key] and terminal['log_errors'][key] is None,
                    'complete immutable terminal')
        closed.append(sha(folder/'exit.json'))
        r = json.loads(raw)
        if digest(inp)==SOURCE:
            binding = r['binding']
            phase = binding['phase']
            require(phase in ('before','after') and phase not in sources and
                    binding['source_pair']['installation']==r['installation']==installation
                    and not r['source_files_changed'] and not r['production_deployed'],'source owners')
            sources[phase]=digest(raw)
            continue
        request = json.loads(inp)
        key = request.pop('request_sha256')
        require(key==digest(encode(request))==r['request_sha256'] and r['complete'] is True
                and r['profile_sha256']==request['profile_sha256']==signature and key not in observed
                and all(r[k]==v for k,v in installation.items()) and request['tool']==r['tool']
                and r['response']['status']=='completed','ordered original job')
        observed[key] = (request['tool'],request['arguments'],r['response']['result'],digest(raw))
    tools = Counter(item[0] for item in observed.values())
    require(len(closed)==len(set(closed))==77 and set(sources)=={'before','after'} and
            tools==dict(hia_artifact=4,hia_describe=1,hia_read=66,hia_context=1,hia_candidate=1,
                        hia_verify=1,hia_emit=1),'all controller jobs')
    artifacts = {p.name:p for p in (d/'state/artifacts').rglob('*') if p.is_file()}

    def artifact(ref):
        file = artifacts[ref['sha256']]
        require(not file.is_symlink() and sha(file)==file.name,'original retained bytes')
        return file.read_bytes()

    def one(name):
        row, = [item for item in observed.values() if item[0]==name]
        return row

    manifest = artifact(one('hia_describe')[2]['manifest'])
    obj = one('hia_emit')[2]['native_artifact']
    generated = artifact(obj)
    require(generated==(root/'native/core.o').read_bytes() and digest(generated)==OBJECT,'native ELF bytes')
    verification = one('hia_verify')[2]['verification_receipt']
    artifact(verification)
    outer_ref = one('hia_emit')[2]['build_receipt']
    outer = json.loads(artifact(outer_ref))
    require(outer['verification_receipts']==[verification] and outer['core_sha256']==CORE
            and outer['installation']==installation and outer['native_artifact']==obj
            and not any(outer[k] for k in ('adopted','target_executed','native_execution_observed',
                'linker_used','llvm_codegen_used','external_assembler_used','machine_refinement_proved')),
            'compile-only outer verification binding')
    inner = json.loads(artifact(outer['producer_receipt_artifact']))
    require(inner==outer['producer_receipt'] and inner['operator_manifest']==read(root/'native/pipeline/build.json')
            and inner['manifest_sha256']==n['manifest_sha256'] and inner['executable_sha256']==n['executable_sha256']
            and inner['output_sha256']==OBJECT and inner['binary_inventory']=={'defined':['main'],'undefined':[]}
            and inner['sealed_code_descriptor'] is True and not inner['production_activated'],'producer custody')
    capture = inner['capture']
    require(capture['execution']=='sealed-memfd-exec' and capture['returncode']==0
            and capture['stdin_bytes']==capture['stdin_written_bytes']>0 and capture['stderr_bytes']==0
            and capture['stdout_bytes']==len(generated) and capture['stdout_sha256']==OBJECT
            and capture['runtime_executable_dependencies']==[]
            and all(capture[k] is True for k in ('stdout_complete','stderr_complete','leader_reaped')),
            'sealed producer evidence')
    reads = [x for x in observed.values() if x[0]=='hia_read' and x[1]['artifact']==obj]
    reply, = reads
    require(base64.b64decode(reply[2]['content'],validate=True)==generated,'complete MCP object read')
    compile_rows = [item[3] for item in observed.values() if item[0] not in ('hia_read','hia_describe')]
    compile_rows.append(reply[3])
    return dict(schema='hepta.audit.pipeline-linux.v1',terminal_jobs=len(closed),tools=tools,source_sha256=sources,
        config_sha256=sha(d/'prepared/runtime-config.json'),profile_sha256=signature,manifest_sha256=digest(manifest),
        terminal_inventory_sha256=digest(encode(sorted(closed))),compile_sha256=sorted(compile_rows),
        object_sha256=OBJECT,verification_receipt_sha256=verification['sha256'],build_receipt_sha256=outer_ref['sha256'],
        inner_sha256=outer['producer_receipt_artifact']['sha256'],producer_manifest_sha256=inner['manifest_sha256'],
        executable_sha256=inner['executable_sha256'],capture={k:v for k,v in capture.items() if k!='wall_seconds'},
        target_executed=False,production=False)


if __name__ == '__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument('root',type=Path)
    parser.add_argument('native_sha256')
    parser.add_argument('--trial',type=Path)
    opts = parser.parse_args()
    n,summary = native(opts.root,opts.native_sha256)
    if opts.trial is None:
        result = opts.root/'traced.json'
    else:
        result,summary = opts.trial/'worker-summary.json',inspect(opts.root,opts.trial,n)
    save(result,summary)
    print(sha(result))
