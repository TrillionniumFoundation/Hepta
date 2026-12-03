"""Read every retained frame and job byte without executing a workload.

This independent reader does not import the producer or any Hepta module.  It
validates the complete retained custody experiment, not a new MCP campaign.
"""
import argparse
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import struct

RESULT_SHA = '126105befa20f4024ccf185fb3949380a6beccd3efce2145ba8dd28b6dced31f'
CALLER_SHA = '7b32f947d9f0872f7ae7ca01b3b2833ed28afb3d632379cae1a69d989b1efdce'
REQUEST_SHA = '664b919b40e8e2171d97468dc17144861fb7971c7226beddf0b95cb1bf223f2c'
SOURCE_SHA = '7bfcc0c892e6bba2aea81cc8436c8f7a2591de17f5f28acb9b103c0e2130acb8'
PACKAGE_SHA = '6e2de272b8e64dd40e4884652ff5dfe1aab5d85a75faad6ed3bb5e4ab5a7c848'
ROLE_ORDER = ('hia-worker-prepare', 'hia-job-receipt', 'hia-job-supervisor', 'hia-job-launch')
NATIVE_NAMES = ('hia-terminal-encoder', 'hia-terminal-writer', 'hia-terminal-supervisor', 'hia-native-launch')
EXPECTED_FILES = {'child.json', 'exit.json', 'exit.witness.json', 'hia-native-launch',
    'hia-terminal-encoder', 'hia-terminal-supervisor', 'hia-terminal-writer', 'launch.json',
    'launch.lock', 'native-exit.bin', 'owner-intent.json', 'owner.lock', 'request.json',
    'started.json', 'stderr.log', 'stdin.bin', 'stdout.log'}
FLAGS = ('terminal_supervisor', 'owner_publication', 'workdir_authority', 'loop_authority',
    'group_authority', 'child_publication', 'original_child_wait', 'native_output_capture',
    'workload_spawn', 'supervisor_identity', 'owner_lock_admission', 'owner_record_encoding',
    'owner_file_lock', 'owner_marker_observation', 'owner_custody', 'native_job_owner')


def check(value, reason):
    if not value:
        raise AssertionError(reason)


def properties(info):
    return {'device': info.st_dev, 'inode': info.st_ino, 'type': stat.S_IFMT(info.st_mode),
            'mode': stat.S_IMODE(info.st_mode), 'uid': info.st_uid, 'gid': info.st_gid,
            'nlink': info.st_nlink, 'bytes': info.st_size, 'mtime_ns': info.st_mtime_ns,
            'ctime_ns': info.st_ctime_ns}


def complete_file(path, expected=None):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        before = os.fstat(fd)
        check(stat.S_ISREG(before.st_mode), ('not a regular file', str(path)))
        blocks = []
        while True:
            block = os.read(fd, 1 << 20)
            if not block:
                break
            blocks.append(block)
        after = os.fstat(fd)
        check(properties(before) == properties(after) == properties(Path(path).lstat()),
              ('file changed while reading', str(path)))
    finally:
        os.close(fd)
    data = b''.join(blocks)
    observation = {**properties(before), 'sha256': sha256(data).hexdigest()}
    check(len(data) == before.st_size, ('incomplete read', str(path)))
    if expected is not None:
        check(observation == expected, ('physical file differs', str(path), observation, expected))
    return data, observation


def decoded(path):
    return json.loads(complete_file(path)[0])


def read_frame(path, expected):
    data, observed = complete_file(path, expected)
    check(len(data) >= 64, 'short submission frame')
    magic, metadata_size, stdin_size, *tail = struct.unpack_from('<8s7Q', data)
    check(magic == b'HIAJSB01' and tail[-1] == 0, 'submission frame header differs')
    role_sizes = tail[:-1]
    check(len(role_sizes) == 4, 'native image count differs')
    check(0 < metadata_size <= 4194304 and stdin_size == 465, 'submission input bounds differ')
    check(all(64 <= size <= 1048576 for size in role_sizes), 'native role input bounds differ')
    check(len(data) == 64 + metadata_size + sum(role_sizes) + stdin_size, 'submission frame extent differs')
    at = 64
    metadata = json.loads(data[at:at + metadata_size])
    at += metadata_size
    roles = []
    for size in role_sizes:
        roles.append(data[at:at + size])
        at += size
    stdin = data[at:]
    check(sha256(stdin).hexdigest() == REQUEST_SHA, 'original stdin bytes differ')
    return metadata, roles, stdin, observed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    run = args.run.resolve()
    raw_result, result_pin = complete_file(run / 'RESULT.json')
    check(len(raw_result) == 83111 and result_pin['sha256'] == RESULT_SHA, 'retained result identity differs')
    result = json.loads(raw_result)
    check(result['passed'] is True and len(result['rows']) == 5, 'producer did not complete')
    check(result['profile'] == {'allow_detached_fallback': False, 'execution_mode': 'operator',
          'required_backend': 'systemd', 'standalone_additional_caller': True}, 'execution profile differs')
    check(result['limits'] == {'workload_wall_seconds': 20, 'workload_cpu_seconds': 10,
          'workload_address_bytes': 256 << 20, 'native_submit_wall_seconds': 30,
          'terminal_observation_grace_seconds': 3}, 'original workload limits differ')
    caller, _ = complete_file(run.parent / 'qualifier.py', result['caller'])
    check(sha256(caller).hexdigest() == CALLER_SHA, 'executed caller differs')
    check(result['protected_before'] == result['protected_after'], 'producer observed modified inputs')
    protected_bytes = 0
    for name, expected in result['protected_before'].items():
        data, _ = complete_file(Path(name), expected)
        protected_bytes += len(data)
    paths = result['protected_before']
    manifest_path = next(Path(p) for p in paths if p.endswith('/hia-controller.json'))
    controller = manifest_path.parent
    manifest = decoded(manifest_path)
    check(len(manifest['files']) == 19, 'controller has a different role count')
    images = []
    for name in ROLE_ORDER:
        data, observed = complete_file(controller / name, result['installed_controller_roles'][name])
        check(observed['sha256'] == manifest['files'][name] and observed['mode'] == 0o500, 'installed role differs')
        images.append(data)
    pipeline_source = next(Path(p) for p in paths if p.endswith('/tests/test_hia_core_workspace_pipeline.py'))
    source = complete_file(pipeline_source)[0]
    check(sha256(source).hexdigest() == SOURCE_SHA, 'original business source differs')
    original = next(ast.literal_eval(node.value) for node in ast.parse(source).body
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'SHA_REPLAY_CHILD' for t in node.targets))
    check(complete_file(run / 'original-child.py', result['original_child'])[0] == original.encode(),
          'original business child differs')
    admitted = complete_file(run / 'sealed-stdin-child.py', result['sealed_stdin_child'])[0].decode()
    guarded = complete_file(run / 'blocked-file-child.py', result['blocked_file_child'])[0].decode()
    start = admitted.index('    try: request_seals=fcntl.fcntl(0,1034)')
    ending = '    requests=json.loads(request_bytes);results=[]'
    end = admitted.index(ending, start) + len(ending)
    original_input = "    requests=json.loads((root/'requests.json').read_bytes());results=[]"
    check(admitted[:start] + original_input + admitted[end:] == guarded, 'original full guarded body inverse differs')
    check("len(request_bytes)!=465" in admitted[start:end] and REQUEST_SHA in admitted[start:end],
          'full sealed request identity check missing')
    old_request_path = next(Path(p) for p in paths if p.endswith('/installed/requests.json'))
    requests_bytes = complete_file(old_request_path)[0]
    check(len(requests_bytes) == 465 and sha256(requests_bytes).hexdigest() == REQUEST_SHA, 'original request changed')
    requests = json.loads(requests_bytes)
    expected_digests = [{'id': row['id'], 'sha256': sha256(bytes([row['byte']]) * row['size']).hexdigest()}
                        for row in requests]
    check(len(expected_digests) == 11, 'original task count differs')
    original_replay_path = next(Path(p) for p in paths if p.endswith('/sha256-multimodule/actual-replay.json'))
    original_replays = decoded(original_replay_path)['replays']
    check([row['version'] for row in original_replays] == [8, 8, 9, 9, 8], 'version order differs')
    for label, marker in [('old-path-blocked', b'HIA_REQUEST_PATH_READ_DISABLED'),
                          ('unsealed-stdin-refused', b'sealed native request descriptor required')]:
        control = decoded(run / (label + '.json'))
        stdout, _ = complete_file(run / (label + '.stdout'), control['stdout'])
        stderr, _ = complete_file(run / (label + '.stderr'), control['stderr'])
        check(control['returncode'] != 0 and stdout == b'' and marker in stderr, ('missing refusal', label))
    frame_bytes = job_bytes = 0
    verified_jobs = []
    nonces = set()
    for index, row in enumerate(result['rows']):
        area = run / ('case-' + str(index))
        job = area / 'state/jobs' / ('sha-saved-' + str(index))
        check(row['index'] == index and row['version'] == [8, 8, 9, 9, 8][index], 'row order differs')
        metadata, embedded_roles, stdin, frame_pin = read_frame(area / 'submission.frame', row['frame'])
        frame_bytes += frame_pin['bytes']
        check(embedded_roles == images and stdin == requests_bytes, 'frame carries different native inputs')
        check(metadata == decoded(area / 'metadata.json'), 'frame metadata differs')
        identity_bytes, _ = complete_file(area / 'identity.json')
        digest = sha256(identity_bytes).hexdigest()
        identity = json.loads(identity_bytes)
        base_metadata = dict(metadata)
        check(base_metadata.pop('request_digest') == digest and base_metadata.pop('request_fingerprint') == digest,
              'request key is not bound to the original identity')
        check(base_metadata == identity['metadata'] and identity['stdin_sha256'] == REQUEST_SHA
              and identity['original_replay_index'] == index, 'original identity inputs differ')
        check(metadata['execution_mode'] == 'operator' and metadata['allow_detached_fallback'] is False
              and metadata['timeout_seconds'] == 20, 'frame workload profile differs')
        check(metadata['hia_job_entry_path'] == str(controller / 'hia-job-entry'), 'different native entry selected')
        check(metadata['args'] == ['-I', '-S', '-c', admitted, str(run / 'application')], 'business child argv differs')
        check(all(metadata.get('hia_' + flag) is True for flag in FLAGS), 'native ownership flags differ')
        before = decoded(area / 'before-replay.json')
        after = decoded(area / 'after-replay.json')
        check(before == after, 'native replay changed physical inventory')
        check(properties(job.lstat()) == before['directory'] and set(p.name for p in job.iterdir()) == EXPECTED_FILES,
              'job directory or complete file names differ')
        check(set(before['files']) == EXPECTED_FILES, 'retained inventory omitted a job file')
        job_data = {}
        for name in sorted(EXPECTED_FILES):
            data, observed = complete_file(job / name, before['files'][name])
            check(observed['nlink'] == 1 and observed['uid'] == os.getuid(), 'unexpected link or owner')
            job_data[name] = data
            job_bytes += len(data)
        check([job_data[name] for name in NATIVE_NAMES] == images, 'persisted role bytes differ')
        check(job_data['stdin.bin'] == requests_bytes and before['files']['stdin.bin']['mode'] == 0o600,
              'native durable request bytes or mode differ')
        request = json.loads(job_data['request.json'])
        for key, value in metadata.items():
            check(type(request[key]) is type(value) and request[key] == value, ('persisted request field differs', key))
        check(request['stdin_path'] == str(job / 'stdin.bin'), 'native request location differs')
        terminal = json.loads(job_data['exit.json'])
        witness = json.loads(job_data['exit.witness.json'])
        nonce = request['launch_nonce']
        check(isinstance(nonce, str) and re.fullmatch('[0-9a-f]{32}', nonce) and nonce not in nonces, 'bad or reused nonce')
        nonces.add(nonce)
        for document in (request, terminal, witness):
            check(type(document['terminal_publication_protocol']) is int and document['terminal_publication_protocol'] == 1,
                  'invalid terminal protocol')
            check(document['job_id'] == metadata['job_id'] and document['launch_nonce'] == nonce, 'terminal binding differs')
        check(witness['exit_sha256'] == sha256(job_data['exit.json']).hexdigest(), 'full terminal SHA witness differs')
        check(type(terminal['exit_code']) is int and terminal['exit_code'] == 0 and terminal['timed_out'] is False
              and terminal['cancelled'] is False and terminal['output_complete'] is True
              and terminal['output_durable'] is True, 'native business job did not complete')
        actual = json.loads(job_data['stdout.log'])
        check(actual == original_replays[index] and actual['results'] == expected_digests, 'complete original SHA results differ')
        check(job_data['stdout.log'] == (json.dumps(original_replays[index], sort_keys=True) + '\n').encode()
              and job_data['stderr.log'] == b'', 'full business output wire differs')
        for stream in ('stdout', 'stderr'):
            count = len(job_data[stream + '.log'])
            check(terminal['log_bytes'][stream] == {'seen': count, 'stored': count}, 'log extent differs')
            check(all(type(terminal['log_bytes'][stream][k]) is int for k in ('seen', 'stored')), 'log byte count has wrong type')
            check(terminal['log_eof'][stream] is True and terminal['log_synced'][stream] is True
                  and terminal['log_truncated'][stream] is False and terminal['log_errors'][stream] is None,
                  'incomplete log custody')
        launch = json.loads(job_data['launch.json'])
        for phase in ('initial', 'replay'):
            observation = row[phase]
            check(observation['returncode'] == 0, ('submission failed', phase))
            stdout, _ = complete_file(area / (phase + '.stdout'), observation['stdout'])
            stderr, _ = complete_file(area / (phase + '.stderr'), observation['stderr'])
            trace, _ = complete_file(area / (phase + '.trace'), observation['trace'])
            check(stderr == b'', ('submit emitted stderr', phase))
            wanted = dict(ok=True, **launch)
            if phase == 'replay':
                wanted['reused_remote'] = True
                check(trace.count(b'execve(') == 1 and all(x not in trace for x in
                    (b'execveat(', b'clone(', b'clone3(', b'fork(', b'vfork(')), 'replay executed another process')
            else:
                check(b'"/usr/bin/systemd-run"' in trace and b'"--user"' in trace
                      and b'"--launch-base64"' in trace, 'original systemd entry handoff absent')
            check(json.loads(stdout) == wanted and wanted['backend'] == 'systemd', 'submit/replay wire identity differs')
        verified_jobs.append({'index': index, 'version': actual['version'], 'requests': 11,
            'frame_sha256': frame_pin['sha256'], 'terminal_sha256': sha256(job_data['exit.json']).hexdigest(),
            'witness_sha256': sha256(job_data['exit.witness.json']).hexdigest(),
            'stdout_sha256': sha256(job_data['stdout.log']).hexdigest(), 'files_read': 17,
            'exact_physical_inventory_preserved': True, 'same_frame_replay_without_new_process': True})
    changed = result['changed_digest_refusal']
    area = run / 'case-0'
    original_metadata, original_roles, original_stdin, _ = read_frame(area / 'submission.frame', result['rows'][0]['frame'])
    changed_metadata, changed_roles, changed_stdin, _ = read_frame(area / 'changed-digest.frame', changed['frame'])
    check(changed_metadata == dict(original_metadata, request_digest='0' * 64)
          and changed_roles == original_roles and changed_stdin == original_stdin, 'refusal altered more than its digest')
    check(changed['returncode'] == 65, 'changed digest refusal status differs')
    for stream in ('stdout', 'stderr'):
        check(complete_file(area / ('changed-digest.' + stream), changed[stream])[0] == b'', 'refusal emitted bytes')
    trace = complete_file(area / 'changed-digest.trace', changed['trace'])[0]
    check(trace.count(b'execve(') == 1 and all(x not in trace for x in
        (b'execveat(', b'clone(', b'clone3(', b'fork(', b'vfork(')), 'changed digest executed another process')
    report = {'schema': 'hepta.research.b0-sha-native-request-custody-independent-reader.v1',
        'passed': True, 'result_sha256': RESULT_SHA, 'caller_sha256': CALLER_SHA,
        'source_head': result['head'], 'source_tree': result['tree'], 'package_sha256': PACKAGE_SHA,
        'jobs': verified_jobs, 'complete_original_sha_results': 55,
        'complete_frames_read': 6, 'five_original_frame_bytes': frame_bytes,
        'complete_job_files_read': 85, 'complete_job_file_bytes': job_bytes,
        'protected_input_bytes_read': protected_bytes, 'original_request_bytes': 465,
        'no_follow_physical_inventory_and_all_modes_checked': True,
        'strict_user_systemd_without_detached_fallback': True,
        'old_request_path_denied': True, 'unsealed_input_denied': True,
        'changed_digest_refused_without_execution': True,
        'only_additional_runtime_request_custody_qualified': True,
        'whole_host_replacement_complete': False, 'mcp_campaign_qualified': False,
        'open_host_responsibilities': result['open_host_responsibilities']}
    output = args.output.resolve()
    fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    data = (json.dumps(report, indent=2, sort_keys=True) + '\n').encode()
    try:
        with os.fdopen(fd, 'wb') as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
    except BaseException:
        raise
    print(json.dumps({'passed': True, 'output': str(output), 'bytes': len(data),
                      'sha256': sha256(data).hexdigest(), 'jobs': len(verified_jobs), 'full_results': 55}), flush=True)


if __name__ == '__main__':
    main()
