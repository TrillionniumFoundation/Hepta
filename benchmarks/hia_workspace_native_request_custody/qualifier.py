"""Additional, explicit caller for b0's already-built real SHA workspace.

It moves durable request-file capture into the same installed native submit and
launch roles.  It does not rebuild, patch or requalify b0 or Runtime, and does not
claim that Python's selection, JSON, dynamic loading or input authoring is gone.
All former evidence and installed inputs are opened read-only.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import re
import stat
import struct
import subprocess
import sys
import time
import traceback

HEAD = 'b0dd70ffeb9faf3190257f13b1ecac966e357c10'
TREE = '8039ff62c9faa32389578313c3dedf38d4759100'
PACKAGE = '6e2de272b8e64dd40e4884652ff5dfe1aab5d85a75faad6ed3bb5e4ab5a7c848'
CONTROLLER = '53ee019dc9ea2c78cde2ca5371e67384729cbd35a4dacfeecbbef708f70ab3d3'
MANIFEST_SHA = '6d5d04b5281f7c9bb51126dd22665a65b93fc8fab6ee9ab01482086ba74d4150'
REQUEST_SHA = '664b919b40e8e2171d97468dc17144861fb7971c7226beddf0b95cb1bf223f2c'
PREVIOUS_RESULT_SHA = 'ea2c333a4fcf254a86560ac82955c5068eb901ec7127a735f9ad7b72960ae568'
PREVIOUS_REPLAY_SHA = '39c786b231de0a4de7a46fd0fff7280bcc43bcc61985eaa9904a313f72546d6d'
PIPELINE_SOURCE_SHA = '7bfcc0c892e6bba2aea81cc8436c8f7a2591de17f5f28acb9b103c0e2130acb8'
SUBMIT_CALLER_SHA = '5c5ace12652e92ad34a2007dd0385535999482d94b80affa813f685473dbddd4'
ROLE_NAMES = {'encoder': 'hia-worker-prepare', 'writer': 'hia-job-receipt',
              'supervisor': 'hia-job-supervisor', 'launcher': 'hia-job-launch'}
FLAGS = ('terminal_supervisor', 'owner_publication', 'workdir_authority', 'loop_authority',
         'group_authority', 'child_publication', 'original_child_wait', 'native_output_capture',
         'workload_spawn', 'supervisor_identity', 'owner_lock_admission', 'owner_record_encoding',
         'owner_file_lock', 'owner_marker_observation', 'owner_custody', 'native_job_owner')
OLD_REQUEST_LINE = "    requests=json.loads((root/'requests.json').read_bytes());results=[]"
STDIN_REQUEST_LINES = '''    try: request_seals=fcntl.fcntl(0,1034)
    except OSError as exc: raise ValueError('sealed native request descriptor required') from exc
    if request_seals&15!=15:raise ValueError('sealed native request descriptor required')
    request_bytes=sys.stdin.buffer.read()
    if len(request_bytes)!=465 or hashlib.sha256(request_bytes).hexdigest()!=''' + repr(REQUEST_SHA) + ''':
        raise ValueError('original complete saved request bytes differ')
    requests=json.loads(request_bytes);results=[]'''
LIMIT_PREFIX = '''import resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_CPU,(10,10))
resource.setrlimit(resource.RLIMIT_AS,(256<<20,256<<20))
'''
TRACE_SET = 'execve,execveat,clone,clone3,fork,vfork'


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def stamp(st):
    return {'device': st.st_dev, 'inode': st.st_ino, 'type': stat.S_IFMT(st.st_mode),
            'mode': stat.S_IMODE(st.st_mode), 'uid': st.st_uid, 'gid': st.st_gid,
            'nlink': st.st_nlink, 'bytes': st.st_size, 'mtime_ns': st.st_mtime_ns,
            'ctime_ns': st.st_ctime_ns}


def pin(path, expected_sha=None, expected_size=None):
    """No-follow full read, with the same physical object before and after."""
    path = Path(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode), ('non-regular input', str(path)))
        digest = sha256()
        size = 0
        while True:
            raw = os.read(fd, 1 << 20)
            if not raw:
                break
            digest.update(raw)
            size += len(raw)
        after = os.fstat(fd)
        require(stamp(before) == stamp(after) == stamp(path.lstat()), ('changed input', str(path)))
        record = {**stamp(before), 'sha256': digest.hexdigest()}
        require(size == before.st_size, ('short full read', str(path)))
        if expected_sha is not None:
            require(record['sha256'] == expected_sha, ('SHA mismatch', str(path), record))
        if expected_size is not None:
            require(size == expected_size, ('size mismatch', str(path), record))
        return record
    finally:
        os.close(fd)


def raw(path, wanted=None, size=None):
    path = Path(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode), ('non-regular input', str(path)))
        chunks = []
        while True:
            part = os.read(fd, 1 << 20)
            if not part:
                break
            chunks.append(part)
        after = os.fstat(fd)
        require(stamp(before) == stamp(after) == stamp(path.lstat()), ('changed full input', str(path)))
    finally:
        os.close(fd)
    data = b''.join(chunks)
    require(len(data) == before.st_size, ('short full read', str(path)))
    if wanted is not None:
        require(sha256(data).hexdigest() == wanted, ('SHA mismatch', str(path)))
    if size is not None:
        require(len(data) == size, ('size mismatch', str(path)))
    return data


def write(path, data, mode=0o600):
    path = Path(path)
    if isinstance(data, str):
        data = data.encode()
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
    try:
        view = memoryview(data)
        while view:
            view = view[os.write(fd, view):]
        os.fsync(fd)
    finally:
        os.close(fd)
    os.chmod(path, mode)
    return pin(path, sha256(data).hexdigest(), len(data))


def save_json(path, value):
    return write(path, json.dumps(value, indent=2, sort_keys=True) + '\n')


def git(source, *args):
    return subprocess.run(['/usr/bin/git', '--no-replace-objects', '-C', str(source), *args],
                          check=True, capture_output=True, timeout=30).stdout


def verify_tree(source):
    require(git(source, 'rev-parse', 'HEAD').decode().strip() == HEAD, 'source HEAD differs')
    require(git(source, 'rev-parse', 'HEAD^{tree}').decode().strip() == TREE, 'source tree differs')
    require(not git(source, 'status', '--porcelain=v1', '--untracked-files=all').strip(), 'source is not clean')
    inventory = git(source, 'ls-tree', '-rz', 'HEAD')
    count = total = 0
    for row in inventory.split(b'\0'):
        if not row:
            continue
        meta, name = row.split(b'\t', 1)
        mode, kind, wanted = meta.split()
        require(kind == b'blob', ('non-blob tree entry', name))
        path = source / os.fsdecode(name)
        data = os.readlink(path).encode() if mode == b'120000' else raw(path)
        actual = sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest().encode()
        require(actual == wanted, ('Git blob mismatch', name))
        if mode != b'120000':
            require(bool(path.stat().st_mode & 0o111) == (mode == b'100755'), ('Git mode mismatch', name))
        count += 1
        total += len(data)
    require((count, total) == (8642, 563769335), ('tree shape differs', count, total))
    return {'files': count, 'bytes': total, 'ls_tree_sha256': sha256(inventory).hexdigest()}


def literal(source_bytes, name, kind=str):
    matches = [ast.literal_eval(node.value) for node in ast.parse(source_bytes).body
               if isinstance(node, ast.Assign)
               and any(isinstance(t, ast.Name) and t.id == name for t in node.targets)]
    require(len(matches) == 1 and type(matches[0]) is kind, ('ambiguous original literal', name))
    return matches[0]


def children(original, original_request_path):
    """Keep the whole original body, except one explicit input-source line."""
    guard = '''
_forbidden_request_paths={os.path.abspath(os.path.join(sys.argv[1],'requests.json')),
                          ORIGINAL_REQUEST_PATH}
def deny_request_file(event,args):
    if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
        if os.path.abspath(os.fsdecode(args[0])) in _forbidden_request_paths:
            raise PermissionError('HIA_REQUEST_PATH_READ_DISABLED')
sys.addaudithook(deny_request_file)
'''.replace('ORIGINAL_REQUEST_PATH', repr(str(original_request_path)))
    anchor = 'import ctypes,fcntl,hashlib,json,os,pathlib,sys\n'
    require(original.count(anchor) == 1 and original.count(OLD_REQUEST_LINE) == 1,
            'original child structure changed')
    guarded = LIMIT_PREFIX + original.replace(anchor, anchor + guard, 1)
    admitted = guarded.replace(OLD_REQUEST_LINE, STDIN_REQUEST_LINES, 1)
    require(admitted.replace(STDIN_REQUEST_LINES, OLD_REQUEST_LINE, 1) == guarded,
            'input-source transformation is not completely reversible')
    require(guarded[len(LIMIT_PREFIX):].replace(anchor + guard, anchor, 1) == original,
            'guard altered the original business body')
    for label, body in [('original', original), ('guarded-original', guarded), ('sealed-stdin', admitted)]:
        compile(body, label, 'exec')
    return guarded, admitted


def job_snapshot(job):
    require(stat.S_ISDIR(job.lstat().st_mode) and stat.S_IMODE(job.lstat().st_mode) == 0o700,
            'job directory is not private')
    result = {'directory': stamp(job.lstat()), 'files': {}}
    for path in sorted(job.iterdir()):
        row = pin(path)
        require(row['nlink'] == 1 and row['uid'] == os.getuid(), ('foreign or linked job file', str(path)))
        result['files'][path.name] = row
    return result


def frame(metadata, images, request_bytes):
    encoded = json.dumps(metadata, sort_keys=True).encode()
    header = struct.pack('<8s7Q', b'HIAJSB01', len(encoded), len(request_bytes),
                         *(len(images[key]) for key in ROLE_NAMES), 0)
    return header + encoded + b''.join(images[key] for key in ROLE_NAMES) + request_bytes


def invoke(submit, frame_path, expected_frame_sha, area, label):
    data = raw(frame_path, expected_frame_sha)
    trace = area / (label + '.trace')
    command = ['/usr/bin/strace', '-f', '-qq', '-s', '160', '-e', 'trace=' + TRACE_SET,
               '-o', str(trace), str(submit)]
    started = time.monotonic_ns()
    run = subprocess.run(command, input=data, cwd=area,
                         env={'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8'},
                         capture_output=True, timeout=30)
    result = {'returncode': run.returncode, 'elapsed_ns': time.monotonic_ns() - started,
              'frame': pin(frame_path), 'stdout': write(area / (label + '.stdout'), run.stdout),
              'stderr': write(area / (label + '.stderr'), run.stderr), 'trace': pin(trace)}
    if run.stdout:
        result['wire'] = json.loads(run.stdout)
    result['trace_text'] = raw(trace).decode()
    save_json(area / (label + '.json'), {k: v for k, v in result.items() if k != 'trace_text'})
    return result


def no_reexecution(trace):
    require(trace.count('execve(') == 1, ('unexpected replay executable count', trace))
    for forbidden in ('execveat(', 'clone(', 'clone3(', 'fork(', 'vfork('):
        require(forbidden not in trace, ('replay launched a process', forbidden, trace))


def bound_terminal(job, metadata, original_request_bytes, expected_stdout):
    request_bytes = raw(job / 'request.json')
    terminal_bytes = raw(job / 'exit.json')
    witness_bytes = raw(job / 'exit.witness.json')
    request = json.loads(request_bytes)
    terminal = json.loads(terminal_bytes)
    witness = json.loads(witness_bytes)
    for key, value in metadata.items():
        require(key in request and request[key] == value and type(request[key]) is type(value),
                ('persisted request field differs', key))
    require(request['stdin_path'] == str(job / 'stdin.bin'), 'native stdin path differs')
    require(raw(job / 'stdin.bin') == original_request_bytes, 'native durable stdin bytes differ')
    require(pin(job / 'stdin.bin')['mode'] == 0o600, 'native stdin file mode differs')
    nonce = request['launch_nonce']
    require(isinstance(nonce, str) and re.fullmatch('[0-9a-f]{32}', nonce), 'invalid launch nonce')
    for item in (request, terminal, witness):
        require(type(item.get('terminal_publication_protocol')) is int
                and item['terminal_publication_protocol'] == 1, 'terminal protocol differs')
        require(item.get('job_id') == metadata['job_id'] and item.get('launch_nonce') == nonce,
                'terminal binding differs')
    require(witness['exit_sha256'] == sha256(terminal_bytes).hexdigest(), 'terminal witness SHA differs')
    require(type(terminal.get('exit_code')) is int and terminal['exit_code'] == 0, ('child failed', terminal))
    for key in ('output_complete', 'output_durable'):
        require(terminal.get(key) is True, ('incomplete native terminal', key))
    require(terminal.get('timed_out') is False and terminal.get('cancelled') is False,
            'workload timed out or was cancelled')
    streams = {}
    for stream, wanted in (('stdout', expected_stdout), ('stderr', b'')):
        data = raw(job / (stream + '.log'))
        require(data == wanted, ('actual full workload output differs', stream))
        counts = terminal['log_bytes'][stream]
        for key in ('seen', 'stored'):
            require(type(counts.get(key)) is int and counts[key] == len(data), ('log byte accounting differs', stream, key))
        require(terminal['log_eof'][stream] is True and terminal['log_synced'][stream] is True,
                ('log was not completed and synced', stream))
        require(terminal['log_truncated'][stream] is False and terminal['log_errors'][stream] is None,
                ('truncated or failed log', stream))
        streams[stream] = pin(job / (stream + '.log'))
    return {'request': pin(job / 'request.json'), 'terminal': pin(job / 'exit.json'),
            'witness': pin(job / 'exit.witness.json'), 'stdin': pin(job / 'stdin.bin'),
            'launch_nonce': nonce, 'streams': streams}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'installation', 'package', 'previous-gate', 'python', 'output'):
        parser.add_argument('--' + name, required=True, type=Path)
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(mode=0o700, exist_ok=False)
    (out / 'tmp').mkdir(mode=0o700)
    source = args.source.resolve()
    installed = args.installation.resolve()
    previous = args.previous_gate.resolve()
    controller = installed / 'controller' / CONTROLLER
    store = installed / 'store' / PACKAGE
    old_app = previous / 'pipeline/sha256-multimodule/installed'
    app = out / 'application'
    app.mkdir(mode=0o700)
    started = time.monotonic_ns()
    result = {'schema': 'hepta.research.b0-sha-native-request-custody.v1', 'passed': False,
              'head': HEAD, 'tree': TREE, 'package_sha256': PACKAGE, 'rows': [],
              'whole_native_delivery_qualified': False, 'mcp_campaign_qualified': False,
              'open_host_responsibilities': ['application selection files', 'request JSON decoding',
                 'DSO hash/loading through ctypes', 'initial input authoring and submission client'],
              'limits': {'workload_wall_seconds': 20, 'workload_cpu_seconds': 10,
                         'workload_address_bytes': 256 << 20, 'native_submit_wall_seconds': 30,
                         'terminal_observation_grace_seconds': 3},
              'profile': {'execution_mode': 'operator', 'allow_detached_fallback': False,
                          'required_backend': 'systemd', 'standalone_additional_caller': True}}
    protected = {}
    try:
        result['caller'] = pin(Path(__file__).resolve())
        result['source_before'] = verify_tree(source)
        def protect(path, wanted=None, size=None):
            row = pin(path, wanted, size)
            protected[str(path)] = row
            return row
        protect(args.package, PACKAGE, 314619862)
        protect(previous / 'RESULT.json', PREVIOUS_RESULT_SHA, 2281)
        protect(previous / 'stderr.log', 'e0cbe181575263f9dd5ebebc128f744b047a145e88951e8fc6ed84d9b114d8a4', 9465)
        protect(previous / 'pipeline/sha256-multimodule/actual-replay.json', PREVIOUS_REPLAY_SHA, 9493)
        original_evidence = json.loads(raw(previous / 'RESULT.json'))
        require(original_evidence['original_gate_complete'] is True and original_evidence['original_inputs_unchanged'] is True,
                'original workspace gate is incomplete')
        require(original_evidence['rebuilt_exact_installed_workspace_bytes_equal'] is True, 'original installed compiler comparison is missing')
        protect(store / 'hia-workspace-compile', '19e4c81c614115fccfacd88e0fd1737b16fbc68f1f1ebff81232dd2b138528f5', 1835668)
        protect(store / 'hia-source-build', 'd3f6ad17b19c179fa799e80d0220e2c20cfe17af2a007b40dd04c16219818073', 814475)
        require(raw(store / 'hia-workspace-compile') == raw(previous / 'pipeline/hia-workspace-compile'),
                'previous real workspace compiler differs from this installation')
        protect(source / 'tests/test_hia_core_workspace_pipeline.py', PIPELINE_SOURCE_SHA, 46933)
        protect(source / 'tools/qualify_hia_job_submit.py', SUBMIT_CALLER_SHA, 18872)
        protect(controller / 'hia-controller.json', MANIFEST_SHA, 1777)
        manifest = json.loads(raw(controller / 'hia-controller.json'))
        require(manifest['schema'] == 'hepta.hia.mcp.controller.v26' and len(manifest['files']) == 19,
                'installed controller scope changed')
        role_records = {}
        for name, wanted in manifest['files'].items():
            row = protect(controller / name, wanted)
            require(row['nlink'] == 1 and not row['mode'] & 0o022, ('untrusted installed role object', name))
            if name.startswith('hia-'):
                require(row['mode'] & 0o111, ('role not executable', name))
            role_records[name] = row
        result['installed_controller_roles'] = role_records
        require(literal(raw(source / 'tools/qualify_hia_job_submit.py'), 'FLAGS', tuple) == FLAGS,
                'original native submit feature flags differ')
        original_child = literal(raw(source / 'tests/test_hia_core_workspace_pipeline.py'), 'SHA_REPLAY_CHILD')
        original_replay = json.loads(raw(previous / 'pipeline/sha256-multimodule/actual-replay.json'))
        require([row['version'] for row in original_replay['replays']] == [8, 8, 9, 9, 8], 'original sequence changed')
        request_bytes = raw(old_app / 'requests.json', REQUEST_SHA, 465)
        protect(old_app / 'requests.json', REQUEST_SHA, 465)
        require(len(json.loads(request_bytes)) == 11, 'original request count differs')
        write(app / 'requests.json', request_bytes, pin(old_app / 'requests.json')['mode'])
        for build in original_replay['builds']:
            old_path = old_app / build['library']
            record = protect(old_path, build['sha256'])
            write(app / build['library'], raw(old_path), record['mode'])
        python = args.python.absolute()
        result['python_spelling'] = str(python)
        protect(python.resolve())
        guarded, admitted = children(original_child, old_app / 'requests.json')
        result['original_child'] = write(out / 'original-child.py', original_child)
        result['blocked_file_child'] = write(out / 'blocked-file-child.py', guarded)
        result['sealed_stdin_child'] = write(out / 'sealed-stdin-child.py', admitted)
        result['complete_original_business_body_inverse'] = True
        images = {key: raw(controller / name) for key, name in ROLE_NAMES.items()}
        pins = {key: sha256(data).hexdigest() for key, data in images.items()}
        result['role_mapping'] = ROLE_NAMES
        result['original_request'] = pin(old_app / 'requests.json')
        result['protected_before'] = protected
        save_json(out / 'REGISTRATION.json', {**result, 'planned_versions': [8, 8, 9, 9, 8],
            'planned_original_requests_per_version': 11, 'planned_fresh_jobs': 5,
            'planned_identical_frame_replays': 5, 'planned_changed_digest_refusals': 1})
        active = app / 'active.json'
        active.write_text(json.dumps(original_replay['builds'][0], sort_keys=True))
        os.chmod(active, 0o600)
        negative_rows = []
        for label, program, expected_message in [
            ('old-path-blocked', guarded, b'HIA_REQUEST_PATH_READ_DISABLED'),
            ('unsealed-stdin-refused', admitted, b'sealed native request descriptor required')]:
            negative_start = time.monotonic_ns()
            call = subprocess.run([str(python), '-I', '-S', '-c', program, str(app)],
                                  input=request_bytes, cwd=app, env={'PATH': ''}, capture_output=True, timeout=20)
            row = {'label': label, 'returncode': call.returncode, 'elapsed_ns': time.monotonic_ns() - negative_start,
                   'stdout': write(out / (label + '.stdout'), call.stdout),
                   'stderr': write(out / (label + '.stderr'), call.stderr)}
            negative_rows.append(row)
            save_json(out / (label + '.json'), row)
            require(call.returncode != 0 and not call.stdout and expected_message in call.stderr,
                    ('request custody negative control failed', label, call.returncode))
        result['negative_controls'] = negative_rows
        frames = []
        for index, expected in enumerate(original_replay['replays']):
            build = next(item for item in original_replay['builds'] if item['version'] == expected['version'])
            active.write_text(json.dumps(build, sort_keys=True))
            os.chmod(active, 0o600)
            area = out / ('case-' + str(index))
            area.mkdir(mode=0o700)
            job_id = 'sha-saved-' + str(index)
            job = area / 'state/jobs' / job_id
            metadata = dict(job_id=job_id, job_dir=str(job),
                unit='hepta-sha-custody-' + sha256(str(out).encode()).hexdigest()[:16] + '-' + str(index),
                executable=str(python), args=['-I', '-S', '-c', admitted, str(app)], cwd=str(app),
                allowed_cwd_prefixes=[str(app)], env={'PATH': ''}, timeout_seconds=20, nice=0,
                allow_detached_fallback=False, platform='linux', execution_mode='operator', allow_job_network=True,
                hia_job_entry_path=str(controller / 'hia-job-entry'),
                hia_terminal_publisher={key: pins[key] for key in ('encoder', 'writer', 'supervisor')},
                hia_job_launcher_sha256=pins['launcher'], **{'hia_' + key: True for key in FLAGS})
            identity = json.dumps({'metadata': metadata, 'stdin_sha256': REQUEST_SHA,
                                   'selected_library': build, 'original_replay_index': index}, sort_keys=True).encode()
            digest = sha256(identity).hexdigest()
            metadata.update(request_fingerprint=digest, request_digest=digest)
            write(area / 'identity.json', identity)
            save_json(area / 'metadata.json', metadata)
            payload = frame(metadata, images, request_bytes)
            frame_path = area / 'submission.frame'
            frame_record = write(frame_path, payload)
            del payload
            initial = invoke(controller / 'hia-job-submit', frame_path, frame_record['sha256'], area, 'initial')
            row = {'index': index, 'version': build['version'], 'job': str(job), 'request_digest': digest,
                   'frame': frame_record, 'initial': {k: v for k, v in initial.items() if k != 'trace_text'}}
            result['rows'].append(row)
            require(initial['returncode'] == 0 and initial.get('wire', {}).get('ok') is True
                    and initial['wire'].get('backend') == 'systemd'
                    and initial['wire'].get('reused_remote', False) is False, ('fresh native submit refused', row))
            deadline = time.monotonic() + 23
            while not (job / 'exit.witness.json').is_file() and time.monotonic() < deadline:
                time.sleep(0.01)
            require((job / 'exit.witness.json').is_file(), ('native terminal unavailable', str(job)))
            expected_stdout = (json.dumps(expected, sort_keys=True) + '\n').encode()
            row['terminal_binding'] = bound_terminal(job, metadata, request_bytes, expected_stdout)
            for key, name in [('encoder', 'hia-terminal-encoder'), ('writer', 'hia-terminal-writer'),
                              ('supervisor', 'hia-terminal-supervisor'), ('launcher', 'hia-native-launch')]:
                if (job / name).exists():
                    require(raw(job / name) == images[key], ('durable native role differs', key))
                    require(pin(job / name)['mode'] == 0o600, ('durable role mode differs', key))
            before = job_snapshot(job)
            save_json(area / 'before-replay.json', before)
            replay = invoke(controller / 'hia-job-submit', frame_path, frame_record['sha256'], area, 'replay')
            after = job_snapshot(job)
            save_json(area / 'after-replay.json', after)
            row['replay'] = {k: v for k, v in replay.items() if k != 'trace_text'}
            require(replay['returncode'] == 0 and replay.get('wire', {}).get('reused_remote') is True,
                    ('same frame did not reuse original job', row))
            launch = json.loads(raw(job / 'launch.json'))
            require(replay['wire'] == dict(ok=True, reused_remote=True, **launch), 'replay launch identity differs')
            require(before == after, ('replay changed original physical job inventory', str(job)))
            no_reexecution(replay['trace_text'])
            require(bound_terminal(job, metadata, request_bytes, expected_stdout) == row['terminal_binding'],
                    'replay changed bound terminal')
            row['complete_original_11_request_results_equal'] = True
            row['original_job_physical_inventory_unchanged'] = True
            row['fresh_native_replay_no_reexecution'] = True
            frames.append((metadata, area, job, before))
            save_json(area / 'RESULT.json', row)
            print('PASS SHA original version', build['version'], 'requests 11; native durable replay', index, flush=True)
        metadata, area, job, wanted_inventory = frames[0]
        changed = dict(metadata, request_digest='0' * 64)
        require(changed['request_digest'] != metadata['request_digest'], 'degenerate changed digest')
        changed_path = area / 'changed-digest.frame'
        changed_pin = write(changed_path, frame(changed, images, request_bytes))
        refused = invoke(controller / 'hia-job-submit', changed_path, changed_pin['sha256'], area, 'changed-digest')
        result['changed_digest_refusal'] = {k: v for k, v in refused.items() if k != 'trace_text'}
        require(refused['returncode'] != 0 and 'wire' not in refused, 'changed digest was accepted')
        no_reexecution(refused['trace_text'])
        require(job_snapshot(job) == wanted_inventory, 'changed digest mutated original job')
        require(raw(app / 'requests.json') == request_bytes, 'application request copy changed')
        result['source_after'] = verify_tree(source)
        require(result['source_after'] == result['source_before'], 'whole original source changed')
        after = {name: pin(Path(name)) for name in protected}
        require(after == protected, 'original installation or evidence changed')
        result['protected_after'] = after
        result['source_and_installed_inputs_unchanged'] = True
        result['original_complete_request_results'] = 55
        result['cold_native_submit_process_replays'] = 5
        result['runtime_request_file_capture_by_installed_native_roles'] = True
        result['whole_host_replacement_complete'] = False
        result['passed'] = True
    except BaseException:
        result['exception'] = traceback.format_exc()
    finally:
        result['observer_elapsed_ns'] = time.monotonic_ns() - started
        save_json(out / 'RESULT.json', result)
        print(json.dumps({'passed': result['passed'], 'rows': len(result['rows']),
                          'result': str(out / 'RESULT.json'),
                          'observer_elapsed_ns': result['observer_elapsed_ns'],
                          'exception': result.get('exception')}, indent=2), flush=True)
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
