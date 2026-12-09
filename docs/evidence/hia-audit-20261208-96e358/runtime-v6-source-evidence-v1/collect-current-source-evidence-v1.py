"""Read and archive fixed source evidence without invoking Git or products.

The 553,206,122-byte original object stream and the two tool executables remain
external originals. Each is read completely twice with descriptor/path checks.
Their bodies are deliberately excluded from this archive.
"""
from pathlib import Path, PurePosixPath
import argparse
import hashlib
import io
import json
import os
import signal
import stat
import sys
import tarfile
import time
import traceback

BASE = Path('/home/qian-qi/hia-audit-96e358051fdd-runtime-campaign')
OUT = BASE / 'runtime-current-v6-source-evidence-v1'
DATA_SECONDS = 180
FAILURE_SECONDS = 30
BLOCK = 1 << 20
ORIGINAL_JOB = '1a25c188898-e37d-242a6'
START = None
FAILURE_AT = None


def require(condition, message):
    if not condition:
        raise ValueError(message)


def deadline():
    if FAILURE_AT is None:
        return START + DATA_SECONDS
    return min(START + DATA_SECONDS + FAILURE_SECONDS,
               FAILURE_AT + FAILURE_SECONDS)


def check_time():
    if time.monotonic() >= deadline():
        raise TimeoutError('unique source evidence data/failure deadline expired')


def physical(value):
    return [value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
            value.st_uid, value.st_gid, value.st_size,
            value.st_mtime_ns, value.st_ctime_ns]


def producer_physical(value):
    return [value.st_dev, value.st_ino, value.st_size, value.st_mode,
            value.st_nlink, value.st_mtime_ns, value.st_ctime_ns]


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def read_complete(path, expected=None, *, collect=True, producer=None):
    check_time()
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path,
            'input path is not its exact ordinary absolute path')
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        initial = os.fstat(fd)
        require(stat.S_ISREG(initial.st_mode) and initial.st_nlink == 1
                and not initial.st_mode & 0o7022,
                'input must be a safe single-link ordinary file: ' + str(path))
        require(physical(path.lstat()) == physical(initial),
                'input descriptor differs from path')
        if expected is not None:
            require(initial.st_size == expected['bytes'], 'input extent differs')
        if producer is not None:
            require(producer_physical(initial) == producer,
                    'original source producer physical identity changed')
        digest = hashlib.sha256()
        chunks = [] if collect else None
        size = 0
        while True:
            check_time()
            raw = os.read(fd, min(BLOCK, initial.st_size + 1 - size))
            if not raw:
                break
            digest.update(raw)
            size += len(raw)
            if collect:
                chunks.append(raw)
            require(size <= initial.st_size, 'input grew during read')
        require(size == initial.st_size
                and physical(os.fstat(fd)) == physical(initial)
                and physical(path.lstat()) == physical(initial),
                'input changed across complete read')
        actual = {'bytes': size, 'sha256': digest.hexdigest(),
                  'physical': physical(initial)}
        if expected is not None:
            require({k: actual[k] for k in ('bytes', 'sha256')}
                    == {k: expected[k] for k in ('bytes', 'sha256')},
                    'complete input SHA differs: ' + str(path))
        check_time()
        return actual, b''.join(chunks) if collect else None
    finally:
        os.close(fd)


def publish(path, raw):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC
                 | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return pin(raw)


def owner_empty():
    task = Path('/proc/self/task') / str(os.getpid()) / 'children'
    require(task.read_bytes().strip() == b'', 'data collector has live direct children')
    try:
        os.waitid(os.P_ALL, 0, os.WEXITED | os.WNOHANG | os.WNOWAIT)
    except ChildProcessError:
        return {'complete': True, 'observed_echild': True,
                'remaining_direct_children': [], 'processes_spawned': 0}
    raise RuntimeError('data collector does not have terminal ECHILD')


def archive_member_name(path):
    value = PurePosixPath(path)
    require(value.is_absolute() and '..' not in value.parts
            and str(value) == path, 'archive source path is not canonical')
    return 'originals/' + str(value).lstrip('/')


def main():
    global START, FAILURE_AT
    parser = argparse.ArgumentParser()
    parser.add_argument('--self-sha256', required=True)
    parser.add_argument('--metadata', type=Path, required=True)
    parser.add_argument('--metadata-sha256', required=True)
    args = parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode
            and sys.version_info[:3] == (3, 12, 14),
            'isolated exact source Python 3.12.14 required')
    START = time.monotonic()
    os.umask(0o077)
    require(OUT.parent.resolve(strict=True) == OUT.parent,
            'ordinary private parent required')
    OUT.mkdir(mode=0o700, exist_ok=False)
    report = {
        'schema': 'hia.audit.runtime-current-v6-source-evidence-result.v1',
        'status': 'RUNNING', 'source_job': ORIGINAL_JOB,
        'data_seconds': DATA_SECONDS, 'failure_evidence_seconds': FAILURE_SECONDS,
        'source_code_reexecuted': False, 'git_commands_executed': 0,
        'product_commands_executed': 0, 'original_source_bodies_copied': 0,
        'whole_553MB_stream_body_in_archive': False,
        'whole_553MB_stream_body_downloaded_by_this_job': False,
        'source_qualification_added_by_collector': False,
        'native_or_rust_or_mcp_qualified': False,
        'original_files': {}, 'errors': [], 'signals': [],
    }
    sequence = 0
    saved_handlers = {}
    before = {}
    originals = {}
    fixed_inputs = {}

    def save():
        nonlocal sequence
        path = OUT / ('RESULT.pending-' + str(sequence) + '.json')
        sequence += 1
        publish(path, encoded(report))
        os.replace(path, OUT / 'RESULT.json')

    def failed(error, where):
        global FAILURE_AT
        if FAILURE_AT is None:
            FAILURE_AT = time.monotonic()
        report['errors'].append({'where': where, 'type': type(error).__name__,
                                 'message': str(error), 'traceback': traceback.format_exc()})

    def interrupted(number, _frame):
        report['signals'].append(number)
        raise InterruptedError('data collector received signal ' + str(number))

    try:
        for number in (signal.SIGTERM, signal.SIGINT):
            saved_handlers[number] = signal.signal(number, interrupted)
        report['initial_owner'] = owner_empty()
        own_path = Path(__file__).absolute()
        own, own_raw = read_complete(own_path)
        require(own['sha256'] == args.self_sha256, 'reviewed collector SHA differs')
        meta_record, meta_raw = read_complete(args.metadata)
        require(meta_record['sha256'] == args.metadata_sha256,
                'reviewed metadata SHA differs')
        fixed_inputs[str(own_path)] = own
        fixed_inputs[str(args.metadata)] = meta_record
        metadata = json.loads(meta_raw)
        require(metadata['schema'] == 'hia.audit.runtime-current-v6-source-evidence-inputs.v1'
                and metadata['source_job'] == ORIGINAL_JOB
                and metadata['source_tree'] == 'ecab2a5a4237d5a309cf34b83d80635bdaf8b44a'
                and metadata['source_files'] == 31012
                and metadata['source_bytes'] == 1226423159,
                'fixed actual source scope differs')
        rows = metadata['streams']
        require(len(rows) == 63 and len({r['path'] for r in rows}) == 63
                and sum(r['archive_body'] is True for r in rows) == 60
                and sum(r['archive_body'] is False for r in rows) == 3,
                'complete evidence member domain differs')
        require(sum(r['bytes'] for r in rows if r['archive_body']) == 63709735
                and sum(r['bytes'] for r in rows if not r['archive_body']) == 589167250,
                'complete evidence extent differs')
        report['phase'] = 'first complete read of 63 original evidence files'
        save()
        for row in rows:
            record, raw = read_complete(row['path'], row, collect=row['archive_body'],
                                        producer=row.get('producer_physical7'))
            before[row['path']] = record
            report['original_files'][row['path']] = {
                'first': record, 'archive_body': row['archive_body'],
                'scope': row['scope'],
            }
            if row['archive_body']:
                originals[archive_member_name(row['path'])] = raw
        source_result = json.loads(originals[archive_member_name(str(
            BASE / 'runtime-current-v6-source-materialization-v1/RESULT.json'))])
        source_authority = json.loads(originals[archive_member_name(str(
            BASE / 'runtime-current-v6-source-materialization-AUTHORITY.original.json'))])
        require(source_result['status'] == 'READY_COMPLETE_CURRENT_RUNTIME_SOURCE_ONLY'
                and source_result['complete_source_unchanged'] is True
                and source_result['complete_git_unchanged'] is True
                and source_result['complete_inputs_unchanged'] is True
                and source_result['failures'] == [],
                'original successful source result differs')
        require(source_authority['job_id'] == ORIGINAL_JOB
                and source_authority['state'] == 'succeeded'
                and source_authority['exit_code'] == 0
                and source_authority['output_complete'] is True
                and source_authority['output_durable'] is True
                and source_authority['terminal_publication_confirmed'] is True,
                'original authoritative terminal differs')
        stream_references = {
            'schema': 'hia.audit.complete-external-stream-references.v1',
            'body_in_archive': False,
            'complete_hash_reads_recorded_here': 1,
            'scope': 'Exact remote originals, first complete read. The separate final STREAM-VERIFICATION.json and RESULT.json record the second full read after archive creation and verification. Archive readers have not thereby read these bodies.',
            'files': {p: r for p, r in report['original_files'].items()
                      if not r['archive_body']},
        }
        stream_raw = encoded(stream_references)
        publish(OUT / 'STREAM-REFERENCES.json', stream_raw)
        manifest = {
            'schema': 'hia.audit.runtime-current-v6-source-evidence-manifest.v1',
            'source_job': ORIGINAL_JOB, 'original_file_count': 60,
            'original_bytes': 63709735, 'stream_only_file_count': 3,
            'stream_only_bytes': 589167250, 'originals': report['original_files'],
            'provided': {'collector/SCRIPT.py': pin(own_raw),
                         'collector/METADATA.json': pin(meta_raw)},
            'source_code_reexecuted': False, 'new_source_qualification': False,
        }
        manifest_raw = encoded(manifest)
        publish(OUT / 'MANIFEST.json', manifest_raw)
        archive_bodies = {**originals, 'MANIFEST.json': manifest_raw,
                          'STREAM-REFERENCES.json': stream_raw,
                          'collector/SCRIPT.py': own_raw,
                          'collector/METADATA.json': meta_raw}
        archive = OUT / 'originals.tar.xz'
        report['phase'] = 'archive exact original bytes and read every archive member'
        save()
        with archive.open('xb') as file:
            with tarfile.open(fileobj=file, mode='w:xz', preset=3,
                              format=tarfile.PAX_FORMAT) as target:
                for name, raw in sorted(archive_bodies.items()):
                    check_time()
                    info = tarfile.TarInfo(name)
                    info.size = len(raw)
                    info.mode = 0o600
                    info.uid = info.gid = info.mtime = 0
                    target.addfile(info, io.BytesIO(raw))
            file.flush()
            os.fsync(file.fileno())
        check_time()
        with tarfile.open(archive, 'r:xz') as source:
            members = source.getmembers()
            require(len(members) == len(archive_bodies)
                    and {m.name for m in members} == set(archive_bodies),
                    'archive complete member set differs')
            for member in members:
                check_time()
                require(member.isfile() and not member.issym() and not member.islnk()
                        and member.mode == 0o600, 'archive member type or mode differs')
                raw = source.extractfile(member).read()
                require(raw == archive_bodies[member.name],
                        'complete original archive bytes differ')
        archive_record, _ = read_complete(archive, collect=False)
        report['archive'] = {'path': str(archive), **archive_record,
                             'members': len(archive_bodies),
                             'original_members': 60,
                             'all_archive_members_complete_bytes_checked': True}
        report['manifest'] = pin(manifest_raw)
        report['stream_references'] = pin(stream_raw)
        report['phase'] = 'second complete read after full archive verification'
        save()
        for row in rows:
            record, _ = read_complete(row['path'], row, collect=False,
                                      producer=row.get('producer_physical7'))
            require(record == before[row['path']],
                    'original evidence changed between complete reads')
            report['original_files'][row['path']]['second'] = record
        report['originals_unchanged_after_two_complete_reads'] = True
        final_streams = {
            'schema': 'hia.audit.complete-external-stream-verification.v1',
            'body_in_archive': False,
            'complete_reads_per_file': 2,
            'second_read_after_archive_verification': True,
            'scope': 'Both reads covered every byte and verified identical FD/path physical identities. This is a remote attestation; no archive reader or Root body-read claim is made.',
            'files': {p: r for p, r in report['original_files'].items()
                      if not r['archive_body']},
        }
        report['stream_verification'] = publish(
            OUT / 'STREAM-VERIFICATION.json', encoded(final_streams))
        report['fixed_inputs_before'] = fixed_inputs
        for path, expected in fixed_inputs.items():
            actual, _ = read_complete(path, collect=False)
            require(actual == expected, 'collector input changed')
        report['fixed_inputs_after'] = dict(fixed_inputs)
        report['terminal_owner'] = owner_empty()
        check_time()
    except BaseException as error:
        failed(error, report.get('phase', 'initial admission'))
    finally:
        try:
            report['terminal_owner_final'] = owner_empty()
        except BaseException as error:
            failed(error, 'final owner')
        report['elapsed_seconds'] = time.monotonic() - START
        if not report['errors'] and report['elapsed_seconds'] >= DATA_SECONDS:
            failed(TimeoutError('complete collector exceeded data budget'), 'final budget')
        report['status'] = 'PASS_COMPLETE_DECLARED_EVIDENCE_ONLY' if not report['errors'] else 'FAILED'
        report['first_failure_after_seconds'] = None if FAILURE_AT is None else FAILURE_AT - START
        save()
        for number, handler in saved_handlers.items():
            signal.signal(number, handler)
    print(json.dumps({'status': report['status'], 'output': str(OUT),
                      'elapsed_seconds': report['elapsed_seconds'],
                      'archive': report.get('archive')}, sort_keys=True))
    return 0 if report['status'] == 'PASS_COMPLETE_DECLARED_EVIDENCE_ONLY' else 1


if __name__ == '__main__':
    raise SystemExit(main())
