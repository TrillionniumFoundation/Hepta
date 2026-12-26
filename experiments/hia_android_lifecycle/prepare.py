#!/usr/bin/env python3
"""Validate retained public inputs and prepare commands; never run SDK or ADB."""
import argparse
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import re
import secrets
import stat
import zipfile

HERE = Path(__file__).resolve().parent
PACKAGE = 'org.trillionnium.hia.audit.cd368ef5a249'
BUILD_DRIVER = (55396, '031a082513d3327bc652e4b55f472c0f3bbcaecace2ecfa7b4ee55302c443f5d')
DEVICE_DRIVER = (32228, '6b9dff2a9cf51598082e35f861f25ec94d345e2dbd231f4d16eb648a3a5a0a20')
FREEZE = (3862, '374fc44fd3a6df66ac85f53477b285cfba70d0160b03bf1e51b4d5ee7143c75c')
JNI_ARCHIVE = (712973, '78e4b46374eba410b98a211df72e55d617c93e93cf8eb551c429c2b2e90932b5')
PUBLIC_BUILD_ARCHIVE = (223594, '9add504cea3a7e2863ac0176927af6dc6d671fac8186855697d514b2255f3d82')
BUILD_RESULT = (123843, '0734789154753c9ca2093cf81433145c11150ae2b6caa42a55f1592003a32945')
BUILD_JOB = '1a2b300f86e-d253-30b3a'
CERTIFICATE = 'a2f195df3433bd46f0e5004d228be277bfa9d326037f317175135e5290cec527'
LIBRARIES = {
    'arm64-v8a': ('aarch64-linux-android', 49152, 'ddfd5dd8bd4ab6e4a53153d6cb9c5d1474bdfa9e12c53e2751b72402f9e962a8'),
    'x86_64': ('x86_64-linux-android', 49152, 'c622b71eb42c186f3cfafe0e9f2d9496cde0e92e4032e31ac93cdffce2dac9c0'),
}
APKS = {
    1: (168283, '9e4c27e0c2ff815925ade7f2e2567e5622cb19eac3dbd2d941544e9ff49151eb'),
    2: (168283, 'c88420ebfbc45885e06e5a065503863237d8247e6ef595adbab83bd7f614052e'),
}
HOSTS = {'ai395': '/home/qq', 'pocket4': '/home/alex'}
HISTORICAL_NONCES = {'005211f6b820a54167b962ba9b295b52', 'f63d93ea21d4d7082cde2adc279560e0',
                     '1094af7248d6eb5dcf55c98f5e077959', '7713f12841346576847ba048be94c727'}


def need(value, message):
    if not value:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def decode(raw):
    def pairs(rows):
        value = {}
        for key, item in rows:
            need(key not in value, 'duplicate JSON key')
            value[key] = item
        return value
    def invalid(value):
        raise ValueError('nonfinite JSON value: ' + value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)


def identity(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid,
            s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def read_file(path, expected, maximum=2 * 1024 * 1024):
    path = Path(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
             and before.st_uid in (0, os.getuid()) and not before.st_mode & 0o022
             and 0 <= before.st_size <= maximum, 'bounded owned regular input required')
        data = bytearray()
        while True:
            block = os.read(fd, min(65536, maximum + 1 - len(data)))
            if not block:
                break
            data.extend(block)
            need(len(data) <= maximum, 'input grew beyond bound')
        need(identity(before) == identity(os.fstat(fd)) == identity(path.lstat())
             and len(data) == before.st_size, 'input changed while reading')
        raw = bytes(data)
        need((len(raw), sha(raw)) == expected, 'fixed input bytes differ: ' + str(path))
        return raw
    finally:
        os.close(fd)


def member(archive, name, expected):
    entries = [info for info in archive.infolist() if info.filename == name]
    need(len(entries) == 1 and entries[0].file_size == expected[0]
         and not entries[0].is_dir(), 'exact bounded ZIP member required: ' + name)
    raw = archive.read(entries[0])
    need((len(raw), sha(raw)) == expected, 'member identity differs: ' + name)
    return raw


def source_inputs():
    freeze_raw = read_file(HERE / 'SOURCE_FREEZE.json', FREEZE)
    freeze = decode(freeze_raw)
    need(freeze['application_id'] == PACKAGE and freeze['versions'] == [1, 2]
         and freeze['state'] == 'FROZEN_UNBUILT_DIAGNOSTIC_CANDIDATE', 'original freeze scope')
    rows = freeze['files']
    need(len(rows) == len({row['path'] for row in rows}) == 11, 'original source closure')
    bodies = {}
    for row in rows:
        name = row['path']
        need(name in ('lib/arm64-v8a/libhialeaf.so', 'lib/x86_64/libhialeaf.so')
             or ('..' not in Path(name).parts and not Path(name).is_absolute()), 'source path')
        if not name.startswith('lib/'):
            bodies[name] = read_file(HERE / 'app-source-v3' / name, (row['bytes'], row['sha256']))
    need(len(bodies) == 9, 'exact source-only closure')
    return freeze_raw, freeze, bodies


def native_inputs(archive_path):
    raw = read_file(archive_path, JNI_ARCHIVE)
    result = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        for abi, (target, size, digest) in LIBRARIES.items():
            name = 'primary/direct/' + target + '/libhialeaf.so'
            result['lib/' + abi + '/libhialeaf.so'] = member(archive, name, (size, digest))
    return result


def nonce(value):
    value = secrets.token_hex(16) if value is None else value
    need(re.fullmatch('[0-9a-f]{32}', value) is not None and value not in HISTORICAL_NONCES,
         'new 32-hex nonce required; historical task identities are refused')
    return value


def trusted_parent(path):
    need(path.is_absolute() and path.resolve(strict=True) == path, 'canonical absolute parent required')
    for parent in (path, *path.parents):
        s = parent.lstat()
        need(stat.S_ISDIR(s.st_mode) and s.st_uid in (0, os.getuid()) and not s.st_mode & 0o022,
             'untrusted output directory ancestor')
    need(path.stat().st_uid == os.getuid(), 'output parent must belong to current user')


def fresh_root(path):
    path = Path(path)
    trusted_parent(path.parent)
    path.mkdir(mode=0o700, exist_ok=False)
    return path


def write(root, relative, raw):
    path = root / relative
    need(not Path(relative).is_absolute() and '..' not in Path(relative).parts, 'relative output path')
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    trusted_parent(path.parent)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, 'wb', closefd=False) as stream:
            need(stream.write(raw) == len(raw), 'short write')
            stream.flush()
            os.fsync(fd)
    finally:
        os.close(fd)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return {'path': str(path), 'bytes': len(raw), 'sha256': sha(raw)}


def prepare_build(args):
    freeze_raw, freeze, bodies = source_inputs()
    bodies.update(native_inputs(args.jni_archive))
    build = read_file(HERE / 'build_apks.py', BUILD_DRIVER)
    for row in freeze['files']:
        need((len(bodies[row['path']]), sha(bodies[row['path']])) == (row['bytes'], row['sha256']),
             'exact staged source/native closure')
    token = nonce(args.nonce)
    task = Path('/home/qian-qi/hia-audit-cd368e-android-lifecycle-build-' + token)
    need(args.task_root == task, 'frozen build requires the recorded private host layout')
    task = fresh_root(task)
    records = []
    for name, raw in bodies.items():
        records.append(write(task, 'input/app-source-v3/' + name, raw))
    records.append(write(task, 'input/SOURCE_FREEZE.json', freeze_raw))
    records.append(write(task, 'build_apks.py', build))
    plan = {'schema': 'hia.audit.android-lifecycle-build-plan.v1', 'ready': True,
            'task_root': str(task), 'source_root': str(task / 'input/app-source-v3'),
            'output_root': str(task / 'build'), 'nonce': token, 'driver_sha256': BUILD_DRIVER[1],
            'source_freeze': {'path': str(task / 'input/SOURCE_FREEZE.json'),
                              'bytes': FREEZE[0], 'sha256': FREEZE[1]}}
    records.append(write(task, 'BUILD_PLAN.json', encode(plan)))
    command = {'host': 'desktop', 'executable': '/usr/bin/python3',
               'args': ['-I', '-B', str(task / 'build_apks.py'), str(task / 'BUILD_PLAN.json')],
               'cwd': '/home/qian-qi', 'env': {}, 'timeout_seconds': 360,
               'cpu_quota_percent': 200, 'memory_max_bytes': 2147483648, 'nice': 10,
               'idempotency_key': 'hia-cd368e-android-build-' + token}
    write(task, 'BUILD_REQUEST_NOT_DISPATCHED.json', encode(command))
    receipt = {'schema': 'hia.android.lifecycle.local-build-preparation.v1',
               'status': 'PREPARED_NOT_EXECUTED', 'nonce': token, 'files': records,
               'sdk_executed': False, 'device_executed': False,
               'native_code_generated': False, 'native_inputs': 'Exact retained direct libraries',
               'command': command,
               'note': 'The immutable builder enforces the recorded 10 tools/13 ancestors and 300-second inner window. Its fresh test signing key makes a new APK byte identity; the key is not a production credential.'}
    write(task, 'PREPARATION.json', encode(receipt))
    print(json.dumps(receipt, indent=2, sort_keys=True))


def prepare_device(args):
    _, freeze, _ = source_inputs()
    driver = read_file(HERE / 'device_lifecycle.py', DEVICE_DRIVER)
    raw_archive = read_file(args.public_build, PUBLIC_BUILD_ARCHIVE)
    with zipfile.ZipFile(io.BytesIO(raw_archive)) as archive:
        result = member(archive, 'RESULT.json', BUILD_RESULT)
        need(decode(result)['status'] == 'PASS_BUILD_ONLY', 'actual admitted build result')
        cert_info = archive.getinfo('signing-certificate.der')
        need(0 < cert_info.file_size <= 16384, 'bounded public certificate')
        cert = archive.read(cert_info)
        need(sha(cert) == CERTIFICATE, 'actual public certificate identity')
        apks = []
        for version, expected in APKS.items():
            raw = member(archive, 'version-' + str(version) + '/hia-lifecycle-v' + str(version) + '.apk', expected)
            apks.append({'version': version, 'bytes': len(raw), 'sha256': sha(raw),
                         'base64': base64.b64encode(raw).decode('ascii')})
    token = nonce(args.nonce)
    packet = {'host': args.host, 'package': PACKAGE, 'nonce': token,
              'source_freeze': {'bytes': FREEZE[0], 'sha256': FREEZE[1]},
              'build_result': {'bytes': BUILD_RESULT[0], 'sha256': BUILD_RESULT[1], 'job_id': BUILD_JOB},
              'apks': apks}
    packet_raw = json.dumps(packet, separators=(',', ':')).encode()
    need(len(packet_raw) <= 1048576, 'original device packet bound')
    request = {'host': args.host, 'executable': '/usr/bin/python3', 'cwd': HOSTS[args.host],
               'args': ['-I', '-B', '-c', driver.decode(), args.host],
               'stdin': packet_raw.decode(), 'timeout_seconds': 1020,
               'cpu_quota_percent': 100, 'memory_max_bytes': 536870912, 'nice': 10,
               'idempotency_key': 'hia-audit-cd368e-android-lifecycle-' + args.host + '-' + token}
    out = fresh_root(args.output)
    packet_ref = write(out, 'INPUT_PACKET.json', packet_raw)
    request_ref = write(out, 'DEVICE_REQUEST_NOT_DISPATCHED.json', encode(request))
    receipt = {'schema': 'hia.android.lifecycle.local-device-preparation.v1',
               'status': 'PREPARED_NOT_EXECUTED', 'host': args.host, 'nonce': token,
               'request': request_ref, 'packet': packet_ref,
               'certificate_sha256': CERTIFICATE, 'sdk_executed': False, 'device_executed': False,
               'budgets_seconds': freeze['host_deadlines_seconds'],
               'note': 'Uses only the already admitted v3 build. Other builds require a separately reviewed binding. A prepared request is not a successful device result. Pocket4 v3 is not an observed result.'}
    write(out, 'PREPARATION.json', encode(receipt))
    print(json.dumps(receipt, indent=2, sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    verify = sub.add_parser('verify-inputs', help='Read-only exact source and retained native input check')
    verify.add_argument('--jni-archive', type=Path, required=True)
    build = sub.add_parser('prepare-build', help='Stage a fresh private build directory without running tools')
    build.add_argument('--jni-archive', type=Path, required=True)
    build.add_argument('--task-root', type=Path, required=True)
    build.add_argument('--nonce', required=True)
    device = sub.add_parser('prepare-device', help='Write a request for explicit review; never contact a device')
    device.add_argument('--public-build', type=Path, required=True)
    device.add_argument('--host', choices=tuple(HOSTS), required=True)
    device.add_argument('--output', type=Path, required=True)
    device.add_argument('--nonce')
    args = parser.parse_args()
    if args.action == 'verify-inputs':
        freeze_raw, freeze, bodies = source_inputs()
        bodies.update(native_inputs(args.jni_archive))
        read_file(HERE / 'build_apks.py', BUILD_DRIVER)
        read_file(HERE / 'device_lifecycle.py', DEVICE_DRIVER)
        for row in freeze['files']:
            need((len(bodies[row['path']]), sha(bodies[row['path']])) == (row['bytes'], row['sha256']), 'exact complete source closure')
        print(json.dumps({'status': 'EXACT_INPUT_BYTES_VERIFIED_ONLY', 'source_files': 9,
                          'retained_native_inputs': 2, 'freeze_sha256': sha(freeze_raw),
                          'sdk_executed': False, 'device_executed': False}))
    elif args.action == 'prepare-build':
        prepare_build(args)
    else:
        prepare_device(args)


if __name__ == '__main__':
    main()
