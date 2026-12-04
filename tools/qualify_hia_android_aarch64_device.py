#!/usr/bin/env python3
"""One-shot, same-APK physical Android finite/LAN/app-restart observation.

All output is PRIVATE: ADB argv contains the selected serial and LAN recordings
contain private addresses/session identities. Never publish the output directory
without a separate deliberate projection. No daemon, pairing, trust, device
settings, OS reboot, replacement install, host compiler or model call is used.
"""
from __future__ import annotations
import argparse
import ctypes
from hashlib import sha1, sha256
import ipaddress
import json
import os
from pathlib import Path, PurePosixPath
import re
import resource
import signal
import stat
import subprocess
import sys
import time
import traceback
import types

ENTRY_NS = time.monotonic_ns()
WORK_NS = 600000000000
CLEANUP_NS = 3000000000
PACKAGE = 'org.hepta.directarm64.v9'
SOURCE_PATHS = ('tools/hia_android_aarch64_bridge.py', 'tools/hia_android_lan_client.py',
                'tools/hia_android_aarch64_device_receipts.py', 'tools/qualify_hia_android_aarch64_device.py')
FIELDS = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_uid', 'st_gid', 'st_size', 'st_mtime_ns', 'st_ctime_ns')

# One previously observed, fully closed installation prefix. These are hashes of
# PRIVATE original records, not serialized replacements for those records. The
# only accepted continuation reads their complete original bytes again. It never
# reissues install or treats an unknown outcome as a completed installation.
RETAINED_INSTALL_RESULT = {'bytes': 19118,
    'sha256': 'df720f8e5a5c755f44cff4509780b0b9e6f42e55fc6ca5a5a25e8a216259c25a'}
RETAINED_OWNER_FILES = {
    'request.json': (2988, '6c3f8e31e29ffd287bda1693f7841ba3807c5410ae63c2db3d3c3a8b4f360c89'),
    'owner-intent.json': (332, '4ea0a89913cf0e821738e67535d64a5a027982a2368f158e416735bcb5b1e711'),
    'child.json': (118, '044fdb55dbf16bd6ac12e15b59f24dcc1c567b23e9272d025f4887723f3a873d'),
    'started.json': (332, '4ea0a89913cf0e821738e67535d64a5a027982a2368f158e416735bcb5b1e711'),
    'exit.json': (504, '17576407e61b13602ef2280909bfa0c5d34a6ca8d4cde02783f56c2a7c46bab2'),
    'exit.witness.json': (207, '678807abc7cd204453b3377ecf90b3bab6f00a6b3cf0de9aeecae7c927be63f1'),
    'launch.json': (96, 'b5507c4f6cd602f1eff87328ae03203f92325e9b55ba47766bc4c84773b6b765'),
    'stdout.log': (497, '7db9226f9eb9b0c6582c4434e0a59578ff304a79baefbd603191ef8955bd0c1d'),
    'stderr.log': (1206, '3745e4dcaa35db70d255c0aaf106fa769c3584fe96c698baa1c433d3c40a3d55'),
}
INSTALL_LABELS = ('existing-devices', 'property-ro-product-cpu-abi', 'property-ro-product-model',
    'property-ro-product-device', 'property-ro-build-version-sdk', 'property-ro-kernel-qemu',
    'selinux', 'package-absence', 'install-original-apk', 'installed-package-path')
INTENT_FIELDS = ('argv', 'cwd', 'started_ns', 'deadline_ns', 'max_seconds', 'cleanup_seconds',
                 'mutation', 'client_fork_limit')
RETAINED_FINITE_RESULT = {'bytes': 55495,
    'sha256': '1e93edfb711be4b34e339046e418a327e833e923231ffd60d31b42342138a8d0'}
# Complete raw files read from the authoritative original failed finite owner.
# The prior failed result and deadline are preserved; only its completed calls
# may be retained. These pins do not authorize another invocation of --finite.
RETAINED_FINITE_OWNER_FILES = {
    "request.json": (3365, "a048e8ccd8091ddbd73c0a38bd76ac428e55a8d5483042966d44775cd5f2df1b"),
    "owner-intent.json": (332, "557eb169bd90ebfc0f5134d3e6b50882e60af499e53ee8d30286342fafaf50a7"),
    "child.json": (118, "760a075586b52be9ae85d9d10a724017f2d8b9344d582c02acf2f9b239d7dabf"),
    "started.json": (332, "557eb169bd90ebfc0f5134d3e6b50882e60af499e53ee8d30286342fafaf50a7"),
    "exit.json": (504, "97c4b37a5242b9040f057d829db18ac8fab5f2ac42ae1c44580bee2d656ffb01"),
    "exit.witness.json": (207, "5e2aec0a2e3b5c3262db291d72757bde1bfda0543e3f60655e923ab8f991bf74"),
    "launch.json": (96, "aaee83ce4458a25e9917a6d6ad8f567630b9b5c4c67bdf733c08ffa55d89279b"),
    "stdout.log": (508, "c3a823d5cb497f885db9b1c3a91143b7444d92fe9626cdad5368c849bc591a79"),
    "stderr.log": (1447, "9df97a1e94c0096012b57713973d0f92dd4301bef466b7e7c0503e5fbdb0af5c"),
}
FINITE_LABELS = INSTALL_LABELS[:7] + ('installed-package-path', 'read-installed-apk',
                                    'read-installed-elf', 'original-36-finite-cases')


class UnknownOutcome(RuntimeError):
    """An operation may have happened; preserve it and never issue a new key."""


def need(ok, why):
    if not ok:
        raise ValueError(why)


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n').encode()


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def save_new(path, raw):
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    try:
        view = memoryview(raw)
        while view:
            count = os.write(descriptor, view); need(count > 0, 'complete durable write'); view = view[count:]
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def read_file(path, limit, *, retain=True):
    descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        initial = os.fstat(descriptor)
        need(stat.S_ISREG(initial.st_mode) and 0 <= initial.st_size <= limit, 'bounded ordinary complete file')
        digest = sha256(); git = sha1(b'blob ' + str(initial.st_size).encode() + b'\0'); blocks = []; count = 0
        while True:
            data = os.read(descriptor, min(65536, limit + 1 - count))
            if not data:break
            count += len(data); need(count <= limit, 'complete input limit')
            digest.update(data); git.update(data)
            if retain:blocks.append(data)
        final = os.fstat(descriptor); path_final = Path(path).lstat()
        physical = {k: getattr(initial, k) for k in FIELDS}
        need(count == initial.st_size and all(v == getattr(final, k) == getattr(path_final, k)
             for k, v in physical.items()), 'descriptor/path full physical binding')
        return b''.join(blocks) if retain else None, {'bytes': count, 'sha256': digest.hexdigest(),
            'git_blob': git.hexdigest(), 'mode': stat.S_IMODE(initial.st_mode), 'physical': physical}
    finally:
        os.close(descriptor)


def installed_package_paths(raw):
    """The selected package's two ordinary Android data/app components only."""
    need(type(raw) is bytes and 1 <= len(raw) <= 512, 'one bounded installed package path')
    pattern = (rb'package:(/data/app/~~[A-Za-z0-9_-]+={0,2}/'
               + re.escape(PACKAGE.encode()) + rb'-[A-Za-z0-9_-]+={0,2}/base\.apk)\n')
    match = re.fullmatch(pattern, raw)
    need(match is not None, 'exact installed package path components')
    apk = match[1].decode('ascii')
    return apk, str(PurePosixPath(apk).parent / 'lib/arm64/libhia_sha_v9.so')


def retained_installation(args, gate, built, inventory_pin, artifact_pins):
    """Re-read this fixed known installation; no process or device dispatch."""
    root = args.retained_installation
    owner_root = args.retained_installation_owner
    need(root is not None and owner_root is not None and root.is_absolute() and owner_root.is_absolute()
         and root.resolve(strict=True) == root and owner_root.resolve(strict=True) == owner_root,
         'literal original installation and owner directories')
    captures = {}; directories = {}
    def directory(path, names):
        info = path.lstat()
        need(stat.S_ISDIR(info.st_mode) and set(os.listdir(path)) == set(names), 'exact original installation directory members')
        directories[str(path)] = {'physical': {k: getattr(info, k) for k in FIELDS}, 'names': sorted(names)}
    directory(root, ('RESULT.json', 'commands', 'exact-original.apk'))
    directory(root / 'commands', [f'{i:03}-{label}' for i, label in enumerate(INSTALL_LABELS)])
    def capture(path, expected=None):
        data, reference = read_file(path, 2 << 20)
        need(reference['physical']['st_nlink'] == 1, 'one original retained file link')
        if expected is not None:need(pin(data) == expected, 'fixed complete retained original bytes')
        captures[str(path)] = reference
        return data
    encoded = capture(root / 'RESULT.json', RETAINED_INSTALL_RESULT)
    previous = json.loads(encoded)
    need(previous['schema'] == 'hepta.hia.android-aarch64-device-observation.v1'
         and previous['status'] == 'FAIL' and previous['error'] == 'ValueError: installed package path'
         and previous['lan_exchanges'] == [] and previous['checks'] == {}
         and previous['claims'] == gate.report['claims'] and all(v is False for v in previous['claims'].values())
         and len(previous['commands']) == 10, 'only the known pre-execution path refusal may continue')
    need(previous['original_work_ns'] == WORK_NS and previous['cleanup_ns'] == CLEANUP_NS
         and previous['original_deadline_ns'] == previous['entry_ns'] + WORK_NS
         and previous['entry_ns'] <= previous['ended_ns'] <= previous['original_deadline_ns'],
         'preserve original failed observation interval')
    need(previous['adb_server'] == gate.server and previous['adb_binary'] == gate.adb_binary
         and previous['device_inventory'] == inventory_pin and previous['device'] == gate.report['device']
         and previous['input_files'] == artifact_pins and previous['build_binding'] == built['binding'],
         'same original device, ADB owner, APK and complete source artifacts')
    owner_raw = {name: capture(owner_root / name, {'bytes': value[0], 'sha256': value[1]})
                 for name, value in RETAINED_OWNER_FILES.items()}
    request = json.loads(owner_raw['request.json']); ended = json.loads(owner_raw['exit.json'])
    witness = json.loads(owner_raw['exit.witness.json']); started = json.loads(owner_raw['started.json'])
    owner_intent = json.loads(owner_raw['owner-intent.json'])
    need(started == owner_intent and request['job_id'] == ended['job_id'] == witness['job_id'] == started['job_id']
         and request['launch_nonce'] == ended['launch_nonce'] == witness['launch_nonce'] == started['launch_nonce']
         and ended['exit_code'] == 1 and type(ended['exit_code']) is int
         and ended['cancelled'] is False and ended['timed_out'] is False
         and ended['output_complete'] is True and ended['output_durable'] is True
         and witness['exit_sha256'] == sha256(owner_raw['exit.json']).hexdigest(),
         'authoritative original failed owner and complete publication')
    for stream in ('stdout', 'stderr'):
        data = owner_raw[stream + '.log']
        need(ended['log_errors'][stream] is None and ended['log_synced'][stream] is True
             and ended['log_truncated'][stream] is False
             and ended['log_bytes'][stream] == {'seen': len(data), 'stored': len(data)},
             'complete original owner streams')
    outer = json.loads(owner_raw['stdout.log'])
    need(outer['status'] == 'FAIL' and outer['claims'] == previous['claims']
         and outer['command_count'] == 10 and outer['lan_connection_count'] == 0
         and outer['report'] == str(root / 'RESULT.json'), 'original outer report identity')
    arguments = request['args']
    def argument(name):
        need(arguments.count(name) == 1, 'one fixed original argument')
        return arguments[arguments.index(name) + 1]
    need(argument('--output') == str(root) and argument('--episode') == args.episode
         and int(argument('--adb-server-pid')) == args.adb_server_pid
         and int(argument('--adb-server-start')) == args.adb_server_start
         and argument('--device-inventory') == str(args.device_inventory)
         and argument('--build-archive') == str(args.build_archive)
         and argument('--linux-artifact') == str(args.linux_artifact), 'original command and continuation identity')
    old_source = Path(request['cwd']); old_manifest = Path(argument('--source-manifest'))
    need(old_source.resolve(strict=True) == old_source and old_manifest.resolve(strict=True) == old_manifest,
         'literal retained observer source')
    source, _ = source_inputs(old_source, old_manifest, argument('--source-manifest-sha256'))
    need(source == previous['source'], 'complete original failed observer source bytes and physical binding')
    captures[str(old_manifest)] = source['manifest']
    captures.update({str(old_source / name): ref for name, ref in source['files'].items()})
    raw_apk = capture(root / 'exact-original.apk')
    need(raw_apk == built['apk'], 'original successful installation input is the same complete APK')
    prefix = [f'/proc/{args.adb_server_pid}/exe', '-H', 'localhost', '-P', '5037']
    selected = prefix + ['-s', gate.serial]
    expected_args = [prefix + ['devices', '-l']]
    for prop in ('ro.product.cpu.abi', 'ro.product.model', 'ro.product.device', 'ro.build.version.sdk', 'ro.kernel.qemu'):
        expected_args.append(selected + ['exec-out', 'getprop', prop])
    expected_args += [selected + ['exec-out', 'getenforce'], selected + ['exec-out', 'pm', 'path', PACKAGE],
                     selected + ['install', str(root / 'exact-original.apk')],
                     selected + ['exec-out', 'pm', 'path', PACKAGE]]
    outputs = []
    for index, (label, record, argv) in enumerate(zip(INSTALL_LABELS, previous['commands'], expected_args)):
        folder = root / 'commands' / f'{index:03}-{label}'
        directory(folder, ('INTENT.json', 'RESULT.json', 'stdout', 'stderr'))
        current = capture(folder / 'RESULT.json'); intent = capture(folder / 'INTENT.json')
        need(current == canonical(record) and intent == canonical({k: record[k] for k in INTENT_FIELDS}),
             'complete original command result and intent')
        need(record['argv'] == argv and record['cwd'] == str(root)
             and type(record['returncode']) is int and record['returncode'] == 0
             and record['timed_out'] is False and record['error'] is None
             and record['terminal_echild'] is True and record['process_group_empty'] is True
             and record['mutation'] is (index == 8)
             and record['client_fork_limit'] == 0 and record['cleanup_seconds'] == 3
             and record['max_seconds'] == (60 if index == 8 else 15)
             and record['cleanup_started_ns'] is None and record['cleanup_deadline_ns'] is None
             and previous['entry_ns'] <= record['started_ns'] <= record['ended_ns'] <= record['deadline_ns']
             and record['elapsed_ns'] == record['ended_ns'] - record['started_ns'],
             'ten original exact closed ADB operations; no business execution')
        for stream in ('stdout', 'stderr'):
            data = capture(folder / stream)
            need(captures[str(folder / stream)] == record[stream], 'original stream bytes and full physical identity')
            if stream == 'stderr':need(data == b'', 'original empty ADB stderr')
            else:outputs.append(data)
    need(outputs[7] == b'' and outputs[8].splitlines()[-1:] == [b'Success'], 'original absence and actual install Success')
    installed_package_paths(outputs[9])
    # Complete second read seals every captured source/owner/command file. The
    # caller repeats this entire function at the end of the new observation.
    for name, reference in captures.items():
        need(read_file(Path(name), 2 << 20)[1] == reference, 'retained installation changed during complete readback')
    for name, record in directories.items():
        need(all(getattr(Path(name).lstat(), k) == v for k, v in record['physical'].items())
             and sorted(os.listdir(name)) == record['names'], 'retained installation directory changed during readback')
    return {'original_result': pin(encoded), 'owner_request': pin(owner_raw['request.json']),
            'files': captures, 'directories': directories, 'original_source': source, 'installed_path_stdout_hex': outputs[9].hex(),
            'installation_reissued': False, 'prior_business_execution': False,
            'original_failure_preserved': True, 'scope': 'closed installation prefix only; remaining gates unqualified'}


def retained_finite(args, gate, built, reader, installation, inventory_pin, artifact_pins):
    """Read this exact completed finite prefix; never dispatch it a second time."""
    root = args.retained_finite; owner_root = args.retained_finite_owner
    need(installation is not None and root is not None and owner_root is not None
         and root.is_absolute() and owner_root.is_absolute()
         and root.resolve(strict=True) == root and owner_root.resolve(strict=True) == owner_root,
         'finite continuation requires the exact retained installation and literal directories')
    need(set(RETAINED_FINITE_OWNER_FILES) == set(RETAINED_OWNER_FILES),
         'complete fixed original finite owner inventory')
    captures = {}; directories = {}
    def directory(path, names):
        info = path.lstat()
        need(stat.S_ISDIR(info.st_mode) and set(os.listdir(path)) == set(names),
             'exact original finite directory members')
        directories[str(path)] = {'physical': {k: getattr(info, k) for k in FIELDS}, 'names': sorted(names)}
    def capture(path, expected=None):
        data, reference = read_file(path, 2 << 20)
        need(reference['physical']['st_nlink'] == 1, 'one original finite file link')
        if expected is not None:need(pin(data) == expected, 'fixed complete finite original bytes')
        captures[str(path)] = reference
        return data
    directory(root, ('RESULT.json', 'commands'))
    directory(root / 'commands', [f'{i:03}-{label}' for i, label in enumerate(FINITE_LABELS)])
    encoded = capture(root / 'RESULT.json', RETAINED_FINITE_RESULT); previous = reader.document(encoded)
    need(previous['schema'] == 'hepta.hia.android-aarch64-device-observation.v1'
         and previous['status'] == 'FAIL'
         and previous['error'] == 'ValueError: Android device readback: exact child and owner records'
         and previous['lan_exchanges'] == [] and previous['checks'] == {}
         and previous['claims'] == gate.report['claims'] and all(v is False for v in previous['claims'].values())
         and len(previous['commands']) == 11, 'only the original finite framing refusal may continue')
    need(previous['original_work_ns'] == WORK_NS and previous['cleanup_ns'] == CLEANUP_NS
         and previous['original_deadline_ns'] == previous['entry_ns'] + WORK_NS
         and previous['entry_ns'] <= previous['ended_ns'] <= previous['original_deadline_ns'],
         'preserve the entire original failed finite interval')
    need(previous['adb_server'] == gate.server and previous['adb_binary'] == gate.adb_binary
         and previous['device_inventory'] == inventory_pin and previous['device'] == gate.report['device']
         and previous['input_files'] == artifact_pins and previous['build_binding'] == built['binding']
         and previous['installed'] == gate.report['installed']
         and previous['retained_installation'] == installation,
         'same original installation, device, ADB, full APK/ELF and complete source artifacts')
    owner_raw = {name: capture(owner_root / name, {'bytes': value[0], 'sha256': value[1]})
                 for name, value in RETAINED_FINITE_OWNER_FILES.items()}
    request = reader.document(owner_raw['request.json']); ended = reader.document(owner_raw['exit.json'])
    witness = reader.document(owner_raw['exit.witness.json']); started = reader.document(owner_raw['started.json'])
    need(started == reader.document(owner_raw['owner-intent.json'])
         and request['job_id'] == ended['job_id'] == witness['job_id'] == started['job_id']
         and request['launch_nonce'] == ended['launch_nonce'] == witness['launch_nonce'] == started['launch_nonce']
         and type(ended['exit_code']) is int and ended['exit_code'] == 1
         and ended['cancelled'] is False and ended['timed_out'] is False
         and ended['output_complete'] is True and ended['output_durable'] is True
         and witness['exit_sha256'] == sha256(owner_raw['exit.json']).hexdigest(),
         'authoritative original failed finite owner and complete publication')
    for stream in ('stdout', 'stderr'):
        data = owner_raw[stream + '.log']
        need(ended['log_errors'][stream] is None and ended['log_synced'][stream] is True
             and ended['log_truncated'][stream] is False
             and ended['log_bytes'][stream] == {'seen': len(data), 'stored': len(data)},
             'complete original finite owner streams')
    outer = reader.document(owner_raw['stdout.log'])
    need(outer['status'] == 'FAIL' and outer['claims'] == previous['claims']
         and outer['command_count'] == 11 and outer['lan_connection_count'] == 0
         and outer['report'] == str(root / 'RESULT.json'), 'original finite outer report identity')
    arguments = request['args']
    def argument(name):
        need(arguments.count(name) == 1, 'one fixed original finite argument')
        return arguments[arguments.index(name) + 1]
    need(argument('--output') == str(root) and argument('--episode') == args.episode
         and int(argument('--adb-server-pid')) == args.adb_server_pid
         and int(argument('--adb-server-start')) == args.adb_server_start
         and argument('--device-inventory') == str(args.device_inventory)
         and argument('--build-archive') == str(args.build_archive)
         and argument('--linux-artifact') == str(args.linux_artifact)
         and argument('--retained-installation') == str(args.retained_installation)
         and argument('--retained-installation-owner') == str(args.retained_installation_owner)
         and '--retained-finite' not in arguments and '--retained-finite-owner' not in arguments,
         'original finite request identity; no recursive or substituted execution')
    old_source = Path(request['cwd']); old_manifest = Path(argument('--source-manifest'))
    need(old_source.resolve(strict=True) == old_source and old_manifest.resolve(strict=True) == old_manifest,
         'literal original finite observer source')
    source, _ = source_inputs(old_source, old_manifest, argument('--source-manifest-sha256'))
    need(source == previous['source'], 'complete original failed finite source bytes and physical binding')
    captures[str(old_manifest)] = source['manifest']
    captures.update({str(old_source / name): ref for name, ref in source['files'].items()})
    prefix = [f'/proc/{args.adb_server_pid}/exe', '-H', 'localhost', '-P', '5037']
    selected = prefix + ['-s', gate.serial]; expected_args = [prefix + ['devices', '-l']]
    for prop in ('ro.product.cpu.abi', 'ro.product.model', 'ro.product.device', 'ro.build.version.sdk', 'ro.kernel.qemu'):
        expected_args.append(selected + ['exec-out', 'getprop', prop])
    apk_remote, binary_remote = installed_package_paths(bytes.fromhex(installation['installed_path_stdout_hex']))
    expected_args += [selected + ['exec-out', 'getenforce'], selected + ['exec-out', 'pm', 'path', PACKAGE],
        selected + ['exec-out', 'cat', apk_remote],
        selected + ['exec-out', 'run-as', PACKAGE, 'cat', binary_remote],
        selected + ['exec-out', 'run-as', PACKAGE, binary_remote, '--finite']]
    outputs = []
    for index, (label, record, argv) in enumerate(zip(FINITE_LABELS, previous['commands'], expected_args)):
        folder = root / 'commands' / f'{index:03}-{label}'; directory(folder, ('INTENT.json', 'RESULT.json', 'stdout', 'stderr'))
        need(capture(folder / 'RESULT.json') == canonical(record)
             and capture(folder / 'INTENT.json') == canonical({k: record[k] for k in INTENT_FIELDS}),
             'complete original finite command result and intent')
        need(record['argv'] == argv and record['cwd'] == str(root)
             and type(record['returncode']) is int and record['returncode'] == 0
             and record['timed_out'] is False and record['error'] is None
             and record['terminal_echild'] is True and record['process_group_empty'] is True
             and record['mutation'] is (index == 10) and record['client_fork_limit'] == 0
             and record['cleanup_seconds'] == 3 and record['max_seconds'] == 15
             and record['cleanup_started_ns'] is None and record['cleanup_deadline_ns'] is None
             and previous['entry_ns'] <= record['started_ns'] <= record['ended_ns'] <= record['deadline_ns']
             and record['elapsed_ns'] == record['ended_ns'] - record['started_ns'],
             'eleven original closed ADB operations and unchanged budgets')
        for stream in ('stdout', 'stderr'):
            data = capture(folder / stream)
            need(captures[str(folder / stream)] == record[stream], 'original finite stream full physical identity')
            if stream == 'stderr':need(data == b'', 'original finite ADB stderr is empty')
            else:outputs.append(data)
    need(outputs[7].hex() == installation['installed_path_stdout_hex']
         and outputs[8] == built['apk'] and outputs[9] == built['elf'],
         'all original finite installed APK and ELF bytes')
    checked = reader.native_records(outputs[10], built['image'], byte_value=0, size=0, finite=True)
    for name, reference in captures.items():
        need(read_file(Path(name), 2 << 20)[1] == reference, 'original finite bytes changed during complete readback')
    for name, record in directories.items():
        need(all(getattr(Path(name).lstat(), k) == v for k, v in record['physical'].items())
             and sorted(os.listdir(name)) == record['names'], 'original finite directory changed during readback')
    return {'original_result': pin(encoded), 'owner_request': pin(owner_raw['request.json']),
        'files': captures, 'directories': directories, 'original_source': source,
        'original_entry_ns': previous['entry_ns'], 'original_ended_ns': previous['ended_ns'],
        'original_deadline_ns': previous['original_deadline_ns'], 'finite': checked,
        'finite_reexecuted': False, 'original_failure_preserved': True,
        'scope': 'closed original 36-case prefix only; LAN and app recovery remain unqualified'}


def source_inputs(root, path, expected_sha256):
    need(root.is_absolute() and root.resolve(strict=True) == root, 'physical source root')
    raw, reference = read_file(path, 1 << 20)
    need(re.fullmatch('[0-9a-f]{64}', expected_sha256) and sha256(raw).hexdigest() == expected_sha256,
         'explicit observer source manifest')
    manifest = json.loads(raw)
    need(set(manifest) == {'schema', 'apk_product_source', 'files'}
         and manifest['schema'] == 'hepta.hia.android-aarch64-device-source.v1'
         and manifest['apk_product_source'] == 'a0fc5746d7866b01cb0823b2e6aea02f27172a83'
         and set(manifest['files']) == set(SOURCE_PATHS), 'closed observer source closure')
    directories = {str(root): {k: getattr(root.lstat(), k) for k in FIELDS}}
    rows = {}; texts = {}
    for name in SOURCE_PATHS:
        parts = PurePosixPath(name).parts
        cursor = root
        for part in parts[:-1]:
            cursor /= part; need(stat.S_ISDIR(cursor.lstat().st_mode), 'ordinary source ancestor')
            directories.setdefault(str(cursor), {k: getattr(cursor.lstat(), k) for k in FIELDS})
        data, row = read_file(root / name, 1 << 20)
        wanted = manifest['files'][name]
        need(set(wanted) == {'bytes', 'sha256', 'git_blob', 'mode'}
             and type(wanted['bytes']) is int and type(wanted['mode']) is int
             and {k: row[k] for k in wanted} == wanted, 'whole observer source pin')
        rows[name] = row; texts[name] = data
    need(all(all(getattr(Path(p).lstat(), k) == v for k, v in stamp.items())
             for p, stamp in directories.items()), 'source directories changed during capture')
    return {'manifest': reference, 'files': rows, 'directories': directories}, texts


def load_helpers(texts):
    # Execute only captured, fully admitted source; never a .pyc or mutable path.
    name = '_hia_android_frozen_device_' + sha256(texts[SOURCE_PATHS[2]]).hexdigest()[:16]
    package = types.ModuleType(name); package.__path__ = []; sys.modules[name] = package
    modules = []
    for relative in SOURCE_PATHS[:3]:
        leaf = Path(relative).stem; module = types.ModuleType(name + '.' + leaf)
        module.__package__ = name; module.__file__ = relative
        sys.modules[module.__name__] = module; setattr(package, leaf, module)
        exec(compile(texts[relative], relative, 'exec'), module.__dict__)
        modules.append(module)
    return modules


RETAINED_ACTIVITY_RESULT = {'bytes': 420123,
    'sha256': 'b0483f554291cba7f0461013a93515094e34682ab5a3d6dc34d8be8d50e460f4'}
ACTIVITY_EFFECT_RESULT = {'bytes': 11996,
    'sha256': '54d2dfa9bd1a8c52e265b0b770a2110e113cf945b2d3fa819acfd53a2dd9419b'}
RETAINED_ACTIVITY_OWNER_FILES = {
    'request.json': (3571, '8c75f146e35134e9d2035c3925fa4906662e0cbcbbeddd84a8a19212fd36d30e'),
    'owner-intent.json': (332, '688c0b2ba86bf61a0b91a5e6990610c64b804d6bbf60da6c1e51b9ed64dfea76'),
    'child.json': (118, '986b9f9c6daf7d801bfad2193242a0efdb99bae008d4111de34ce33f9bf5546e'),
    'started.json': (332, '688c0b2ba86bf61a0b91a5e6990610c64b804d6bbf60da6c1e51b9ed64dfea76'),
    'exit.json': (504, 'aee82db8c7caa7821a9f7a818d6143fa74be9dc86628c556aedcce25835de1d9'),
    'exit.witness.json': (207, 'ee949db676269f6ea525703c033fcef7c3d6332eb59b351d775b5f49651b2a6a'),
    'launch.json': (96, '82ed3df5692b53a8e6447779810c124943767e6ce642d0f3c74f203bcabe4eb7'),
    'stdout.log': (506, '54efae32c4f94fc1d7e7d68a12e21b2614ceccc3d17b76478206147cc01caf85'),
    'stderr.log': (1779, '552ffb3b2c90cd0c3f483901f895a1efa916cd3a5fed57a0fb5435f80fcca805'),
}
ACTIVITY_EFFECT_OWNER_FILES = {
    'request.json': (4401, '0b228acf9ebab711e91a8176e638ce6ff719354988ea15ae01346467f125d254'),
    'exit.json': (498, '3648c4453c6166a9292e06c956d9b41ee2ea21697cf7d88165c209064bce357a'),
    'started.json': (332, '614bea3a3ba4e0d5f79d2be4b110e2bd144df3e33ebe055922bee6f61d1994eb'),
    'owner-intent.json': (332, '614bea3a3ba4e0d5f79d2be4b110e2bd144df3e33ebe055922bee6f61d1994eb'),
    'child.json': (118, 'a8bdee5b66e0f0700624fd6d5465106bb7b29c122425b215f74cc99f48c2e236'),
    'launch.json': (96, '0be8d33ccfc58de2bb6c708247ee39ba9d99be2bf5d8d9fa6f08f5beee381b09'),
    'exit.witness.json': (207, '1e5ee972a74cf704418a4b39705521e622bc84e724f33deb3c9168bd39636d06'),
    'stdout.log': (183, '5266669be2bedd829105ef458e092b130b0efd2ebcb5fa9e7e5280912125995c'),
    'stderr.log': (0, 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'),
}
ACTIVITY_LABELS = FINITE_LABELS[:10] + ('activity-status',)
EFFECT_LABELS = ('existing-client-version', 'original-package-pid',
    'original-effect-latest.json', 'original-effect-state.json',
    'original-effect-lan-session.json', 'original-effect-lan-session-private.json')


def retained_activity(args, gate, built, reader, installation, finite, inventory_pin, artifact_pins):
    """Read the fixed UNKNOWN launch and its separate read-only READY observation.

    This does not turn the old observer into PASS or extend its deadline. The
    subsequent, separately charged observer may begin only the never-started
    LAN portion, after checking that the current app still has no LAN session.
    """
    root = args.retained_activity; owner_root = args.retained_activity_owner
    effect_root = args.activity_effect; effect_owner = args.activity_effect_owner
    need(installation is not None and finite is not None, 'retained startup requires both completed prefixes')
    for p in (root, owner_root, effect_root, effect_owner):
        need(p is not None and p.is_absolute() and p.resolve(strict=True) == p,
             'literal original activity and read-only effect directories')
    captures = {}; directories = {}
    def directory(path, names):
        st = path.lstat()
        need(stat.S_ISDIR(st.st_mode) and sorted(os.listdir(path)) == sorted(names), 'complete activity directory inventory')
        directories[str(path)] = {'physical': {k: getattr(st, k) for k in FIELDS}, 'names': sorted(names)}
    def capture(path, expected=None):
        data, reference = read_file(path, 2 << 20)
        need(reference['physical']['st_nlink'] == 1, 'one original activity file link')
        if expected is not None:need(pin(data) == expected, 'fixed complete activity original bytes')
        captures[str(path)] = reference
        return data
    def owner(path, pins, code):
        need(set(pins) == set(RETAINED_OWNER_FILES), 'complete original activity owner inventory')
        rows = {name: capture(path / name, {'bytes': size, 'sha256': digest}) for name, (size, digest) in pins.items()}
        req = reader.document(rows['request.json']); end = reader.document(rows['exit.json'])
        start = reader.document(rows['started.json']); witness = reader.document(rows['exit.witness.json'])
        need(start == reader.document(rows['owner-intent.json'])
             and req['job_id'] == start['job_id'] == end['job_id'] == witness['job_id']
             and req['launch_nonce'] == start['launch_nonce'] == end['launch_nonce'] == witness['launch_nonce']
             and type(end['exit_code']) is int and end['exit_code'] == code
             and end['cancelled'] is False and end['timed_out'] is False
             and end['output_complete'] is True and end['output_durable'] is True
             and witness['exit_sha256'] == sha256(rows['exit.json']).hexdigest(),
             'original activity owner terminal and witness')
        for stream in ('stdout', 'stderr'):
            need(end['log_errors'][stream] is None and end['log_synced'][stream] is True
                 and end['log_truncated'][stream] is False
                 and end['log_bytes'][stream] == {'seen': len(rows[stream + '.log']), 'stored': len(rows[stream + '.log'])},
                 'complete original activity owner streams')
        return req, rows, reader.document(rows['stdout.log'])
    directory(root, ('RESULT.json', 'commands')); directory(root / 'commands', [f'{i:03}-{n}' for i, n in enumerate(ACTIVITY_LABELS)])
    old_raw = capture(root / 'RESULT.json', RETAINED_ACTIVITY_RESULT); old = reader.document(old_raw)
    for name in ('entry_ns', 'ended_ns', 'original_deadline_ns', 'original_work_ns', 'cleanup_ns'):
        reader.integer(old[name])
    need(old['status'] == 'UNKNOWN'
         and old['error'] == 'UnknownOutcome: original mutating ADB result unconfirmed: activity-status'
         and old['schema'] == 'hepta.hia.android-aarch64-device-observation.v1'
         and old['lan_exchanges'] == [] and old['checks'] == {'finite': finite['finite']}
         and old['claims'] == gate.report['claims'] and all(v is False for v in old['claims'].values())
         and len(old['commands']) == 11, 'only the fixed startup UNKNOWN with no LAN may continue')
    need(old['original_work_ns'] == WORK_NS and old['cleanup_ns'] == CLEANUP_NS
         and old['original_deadline_ns'] == old['entry_ns'] + WORK_NS
         and old['entry_ns'] <= old['ended_ns'] <= old['original_deadline_ns'], 'preserve original UNKNOWN deadline and cost')
    need(old['adb_server'] == gate.server and old['adb_binary'] == gate.adb_binary
         and old['device_inventory'] == inventory_pin and old['device'] == gate.report['device']
         and old['input_files'] == artifact_pins and old['build_binding'] == built['binding']
         and old['installed'] == gate.report['installed'] and old['retained_installation'] == installation
         and old['retained_finite'] == finite, 'same physical device, sources, installation and completed finite prefix')
    request, owner_raw, outer = owner(owner_root, RETAINED_ACTIVITY_OWNER_FILES, 1)
    need(outer == {'status': 'UNKNOWN', 'claims': old['claims'], 'command_count': 11,
                  'lan_connection_count': 0, 'report': str(root / 'RESULT.json')}, 'original UNKNOWN outer report')
    argv = request['args']
    def argument(name):
        need(argv.count(name) == 1, 'one original activity argument')
        return argv[argv.index(name) + 1]
    for name, value in (('--output', root), ('--episode', args.episode), ('--device-inventory', args.device_inventory),
            ('--adb-server-pid', args.adb_server_pid), ('--adb-server-start', args.adb_server_start),
            ('--build-archive', args.build_archive), ('--linux-artifact', args.linux_artifact),
            ('--retained-installation', args.retained_installation), ('--retained-installation-owner', args.retained_installation_owner),
            ('--retained-finite', args.retained_finite), ('--retained-finite-owner', args.retained_finite_owner)):
        need(argument(name) == str(value), 'original activity exact request identity')
    need('--retained-activity' not in argv and '--activity-effect' not in argv, 'no recursive startup retention')
    old_source = Path(request['cwd']); manifest = Path(argument('--source-manifest'))
    source, _ = source_inputs(old_source, manifest, argument('--source-manifest-sha256'))
    need(source == old['source'], 'complete original startup source readback')
    captures[str(manifest)] = source['manifest']; captures.update({str(old_source / n): r for n, r in source['files'].items()})
    prefix = [f'/proc/{args.adb_server_pid}/exe', '-H', 'localhost', '-P', '5037']; selected = prefix + ['-s', gate.serial]
    expected = [prefix + ['devices', '-l']]
    for prop in ('ro.product.cpu.abi', 'ro.product.model', 'ro.product.device', 'ro.build.version.sdk', 'ro.kernel.qemu'):
        expected.append(selected + ['exec-out', 'getprop', prop])
    apk, elf = installed_package_paths(bytes.fromhex(installation['installed_path_stdout_hex']))
    expected += [selected + ['exec-out', 'getenforce'], selected + ['exec-out', 'pm', 'path', PACKAGE],
        selected + ['exec-out', 'cat', apk], selected + ['exec-out', 'run-as', PACKAGE, 'cat', elf],
        selected + ['shell', 'am', 'start', '-W', '-n', PACKAGE + '/.MainActivity', '--es', 'operation', 'status']]
    def commands(parent, report, labels, argvs, effect=False):
        need(len(report['commands']) == len(labels) == len(argvs), 'complete original command denominator')
        outputs = []
        for index, (label, record, command) in enumerate(zip(labels, report['commands'], argvs)):
            folder = parent / 'commands' / f'{index:03}-{label}'; directory(folder, ('INTENT.json', 'RESULT.json', 'stdout', 'stderr'))
            need(capture(folder / 'RESULT.json') == canonical(record)
                 and capture(folder / 'INTENT.json') == canonical({k: record[k] for k in INTENT_FIELDS}), 'full original activity intent/result')
            expected_code = 0 if effect or index != 10 else -6
            for name in ('started_ns', 'ended_ns', 'deadline_ns', 'elapsed_ns', 'max_seconds',
                         'cleanup_seconds', 'client_fork_limit', 'pid'):
                reader.integer(record[name])
            need(record['argv'] == command and record['cwd'] == str(parent)
                 and type(record['returncode']) is int and record['returncode'] == expected_code
                 and record['timed_out'] is False and record['error'] is None
                 and record['terminal_echild'] is True and record['process_group_empty'] is True
                 and record['mutation'] is (not effect and index == 10) and record['client_fork_limit'] == 0
                 and record['cleanup_seconds'] == 3 and record['max_seconds'] == (3 if effect else 15)
                 and record['cleanup_started_ns'] is None and record['cleanup_deadline_ns'] is None
                 and report['entry_ns'] <= record['started_ns'] <= record['ended_ns'] <= record['deadline_ns'] <= report['original_deadline_ns']
                 and record['elapsed_ns'] == record['ended_ns'] - record['started_ns'], 'original closed command and unchanged limits')
            for stream in ('stdout', 'stderr'):
                data = capture(folder / stream)
                need(captures[str(folder / stream)] == record[stream], 'full original activity stream physical identity')
                if stream == 'stdout':outputs.append(data)
                elif effect or index != 10:need(data == b'', 'empty original command stderr')
                else:need(data == b"terminate called after throwing an instance of 'std::system_error'\n  what():  Resource temporarily unavailable\n", 'preserved original client thread failure')
        return outputs
    original_outputs = commands(root, old, ACTIVITY_LABELS, expected)
    need(original_outputs[7].hex() == installation['installed_path_stdout_hex']
         and original_outputs[8] == built['apk'] and original_outputs[9] == built['elf']
         and original_outputs[10] == b'', 'full old installed bytes and missing original response')
    directory(effect_root, ('RESULT.json', 'commands')); directory(effect_root / 'commands', [f'{i:03}-{n}' for i, n in enumerate(EFFECT_LABELS)])
    effect_raw = capture(effect_root / 'RESULT.json', ACTIVITY_EFFECT_RESULT); effect = reader.document(effect_raw)
    for name in ('entry_ns', 'ended_ns', 'original_deadline_ns', 'original_work_ns', 'cleanup_ns', 'prior_original_deadline_ns'):
        reader.integer(effect[name])
    effect_request, effect_owner_raw, effect_outer = owner(effect_owner, ACTIVITY_EFFECT_OWNER_FILES, 0)
    need(effect['schema'] == 'hepta.android.original-activity-effect-readback.v1'
         and effect['scope'] == 'read_only_original_effect_no_business_replay'
         and effect['status'] == 'PASS_READ_ONLY_EFFECT_CAPTURE'
         and effect['original_unknown_job'] == request['job_id']
         and effect['original_unknown_report'] == captures[str(root / 'RESULT.json')]
         and effect['prior_original_deadline_ns'] == old['original_deadline_ns']
         and effect['source_before'] == source and effect['adb_server'] == gate.server and effect['adb_binary'] == gate.adb_binary
         and effect['claims'] == old['claims'] and effect['checks'] == {} and effect['lan_exchanges'] == []
         and all(type(effect[n]) is int and effect[n] == 0 for n in ('mutation_calls', 'finite_calls', 'lan_calls')),
         'separate read-only observed effect bound to original UNKNOWN')
    need(effect['original_work_ns'] == 12000000000 and effect['cleanup_ns'] == CLEANUP_NS
         and effect['original_deadline_ns'] == effect['entry_ns'] + 12000000000
         and effect['entry_ns'] <= effect['ended_ns'] <= effect['original_deadline_ns']
         and effect['entry_ns'] >= old['ended_ns'], 'original read-only effect interval; no old work renewal')
    need(effect_outer == {'status': effect['status'], 'commands': 6, 'mutations': 0,
        'report_bytes': len(effect_raw), 'report_sha256': sha256(effect_raw).hexdigest()}, 'original read-only owner full report binding')
    files = ('latest.json', 'state.json', 'lan-session.json', 'lan-session-private.json')
    effect_args = [prefix + ['version'], selected + ['exec-out', 'pidof', PACKAGE]]
    effect_args += [selected + ['exec-out', 'run-as', PACKAGE, 'cat', 'files/' + name] for name in files]
    outputs = commands(effect_root, effect, EFFECT_LABELS, effect_args, effect=True)
    need(re.fullmatch(rb'[1-9][0-9]{0,9}\n', outputs[1]) is not None, 'one observed original package process')
    latest = reader.document(outputs[2])
    for name in ('version', 'generation', 'completed_requests'):
        reader.integer(latest[name])
    need(latest == {'operation': 'status', 'status': 'READY', 'bundle_sha256': sha256(built['app_raw']).hexdigest(),
                   'version': 9, 'generation': 0, 'completed_requests': 0}, 'exact original observed READY effect')
    reader.state(outputs[3], built['app_raw'], {}, generation=0)
    for name, data in zip(files[2:], outputs[4:]):
        need(data == ('cat: files/' + name + ': No such file or directory\n').encode(), 'original LAN session explicitly absent')
    for name, reference in captures.items():
        need(read_file(Path(name), 2 << 20)[1] == reference, 'original startup/effect bytes changed during reread')
    for name, record in directories.items():
        need(all(getattr(Path(name).lstat(), k) == v for k, v in record['physical'].items())
             and sorted(os.listdir(name)) == record['names'], 'original startup/effect directory changed during reread')
    for name, stamp in source['directories'].items():
        need(all(getattr(Path(name).lstat(), k) == v for k, v in stamp.items()), 'original startup source directory changed during reread')
    return {'original_result': pin(old_raw), 'owner_request': pin(owner_raw['request.json']),
        'effect_result': pin(effect_raw), 'effect_owner_request': pin(effect_owner_raw['request.json']),
        'files': captures, 'directories': directories, 'original_source': source,
        'original_entry_ns': old['entry_ns'], 'original_ended_ns': old['ended_ns'], 'original_deadline_ns': old['original_deadline_ns'],
        'read_only_entry_ns': effect['entry_ns'], 'read_only_ended_ns': effect['ended_ns'], 'read_only_deadline_ns': effect['original_deadline_ns'],
        'observed_pid_stdout_hex': outputs[1].hex(), 'latest_stdout_hex': outputs[2].hex(), 'state_stdout_hex': outputs[3].hex(),
        'activity_reissued': False, 'original_unknown_preserved': True, 'lan_session_previously_absent': True,
        'scope': 'retained observed READY only; subsequent never-started LAN work is a separate charged observation'}


def current_retained_activity(gate, retained, reader):
    """Before any new LAN effect, recheck the observed app and empty state."""
    pid, err, _ = gate.adb('retained-ready-pid', ['exec-out', 'pidof', PACKAGE])
    need(err == b'' and pid.hex() == retained['observed_pid_stdout_hex'], 'same already-started app process')
    latest_raw = gate.file('latest.json'); state_raw = gate.file('state.json')
    need(latest_raw.hex() == retained['latest_stdout_hex'] and state_raw.hex() == retained['state_stdout_hex'],
         'unchanged observed READY and empty original state')
    for name in ('lan-session.json', 'lan-session-private.json'):
        out, err, _ = gate.adb('retained-absent-' + name,
            ['exec-out', 'run-as', PACKAGE, 'cat', 'files/' + name])
        need(err == b'' and out == ('cat: files/' + name + ': No such file or directory\n').encode(),
             'no prior session may be renewed or replaced')
    return reader.document(latest_raw)


def server_identity(pid, expected_start):
    need(type(pid) is int and pid > 0 and type(expected_start) is int and expected_start > 0, 'registered existing ADB owner')
    proc = Path('/proc') / str(pid); raw = (proc / 'stat').read_bytes(); close = raw.rfind(b')')
    fields = raw[close + 2:].split(); owner = proc.stat().st_uid
    need(raw[raw.index(b'(') + 1:close] == b'adb' and int(fields[19]) == expected_start
         and owner == os.geteuid(), 'same existing ADB PID/start/UID')
    argv = (proc / 'cmdline').read_bytes(); words = argv.rstrip(b'\0').split(b'\0')
    need(b'server' in words and b'nodaemon' in words and b'fork-server' not in words
         and b'tcp:5037' in words, 'existing foreground ADB server endpoint')
    executable = os.readlink(proc / 'exe')
    need(Path(executable).name == 'adb' and not executable.endswith(' (deleted)'), 'existing ADB executable')
    info = (proc / 'exe').stat()
    return {'pid': pid, 'start_ticks': expected_start, 'uid': owner, 'argv': pin(argv),
            'executable': executable, 'executable_identity': {k: getattr(info, k) for k in FIELDS}}


def client_limits():
    # This existing-server client cannot fork a replacement daemon or a thread.
    resource.setrlimit(resource.RLIMIT_NPROC, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (4 << 20, 4 << 20))


def wait_cleanup(process, deadline_ns):
    """Every cleanup attempt consumes the same original absolute allowance."""
    remaining = (deadline_ns - time.monotonic_ns()) / 1e9
    if remaining <= 0:
        raise subprocess.TimeoutExpired('original-ADB-cleanup', 0)
    return process.wait(timeout=remaining)


class Gate:
    def __init__(self, output, deadline_ns, server_pid, server_start):
        self.output = output; self.deadline = deadline_ns
        self.server_pid = server_pid; self.server_start = server_start
        self.server = server_identity(server_pid, server_start)
        _, self.adb_binary = read_file(Path(self.server['executable']), 128 << 20, retain=False)
        self.serial = None; self.sequence = 0
        self.report = {'schema': 'hepta.hia.android-aarch64-device-observation.v1', 'status': 'STARTED',
            'entry_ns': ENTRY_NS, 'original_deadline_ns': deadline_ns, 'original_work_ns': WORK_NS,
            'cleanup_ns': CLEANUP_NS, 'commands': [], 'lan_exchanges': [], 'checks': {},
            'adb_server': self.server, 'adb_binary': self.adb_binary,
            'claims': {'physical_android_execution': False, 'installed_same_apk': False,
                       'original_36_cases': False, 'all_nine_input_sha': False,
                       'lan_disconnect_same_id_recovered': False, 'app_restart_same_id_recovered': False,
                       'device_os_reboot': False, 'whole_runtime_pair': False, 'self_hosted_android_compiler': False}}
        self.save()

    def remaining(self, maximum=15):
        remaining = (self.deadline - time.monotonic_ns()) / 1e9
        if remaining <= 0:raise UnknownOutcome('original whole observation deadline exhausted')
        return min(maximum, remaining)

    def save(self):
        raw = canonical(self.report); temporary = self.output / 'RESULT.next'
        with temporary.open('wb') as stream:stream.write(raw); stream.flush(); os.fsync(stream.fileno())
        os.replace(temporary, self.output / 'RESULT.json')

    def adb(self, label, args, *, seconds=15, allowed=(0,), mutation=False, selected=True):
        need(server_identity(self.server_pid, self.server_start) == self.server, 'existing ADB server changed')
        prefix = [f'/proc/{self.server_pid}/exe', '-H', 'localhost', '-P', '5037']
        if selected:
            need(self.serial is not None, 'selected existing device'); prefix += ['-s', self.serial]
        argv = prefix + list(map(str, args))
        folder = self.output / 'commands' / f'{len(self.report["commands"]):03}-{label}'; folder.mkdir(parents=True)
        started = time.monotonic_ns(); deadline = min(self.deadline, started + int(seconds * 1000000000))
        intent = {'argv': argv, 'cwd': str(self.output), 'started_ns': started, 'deadline_ns': deadline,
            'max_seconds': seconds, 'cleanup_seconds': 3, 'mutation': mutation, 'client_fork_limit': 0}
        save_new(folder / 'INTENT.json', canonical(intent))
        proc = None; error = None; timed_out = False; echild = False; group_empty = False; out = err = b''
        cleanup_started_ns = cleanup_deadline_ns = None
        def cleanup_interval():
            nonlocal cleanup_started_ns, cleanup_deadline_ns
            if cleanup_deadline_ns is None:
                cleanup_started_ns = time.monotonic_ns()
                cleanup_deadline_ns = min(cleanup_started_ns + CLEANUP_NS, self.deadline + CLEANUP_NS)
            return cleanup_deadline_ns
        with (folder / 'stdout').open('xb') as stdout, (folder / 'stderr').open('xb') as stderr:
            try:
                need(deadline > time.monotonic_ns(), 'original command deadline')
                proc = subprocess.Popen(argv, cwd=self.output, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                    start_new_session=True, preexec_fn=client_limits,
                    env={'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C'})
                try:proc.wait(timeout=max(0.001, (deadline - time.monotonic_ns()) / 1e9))
                except subprocess.TimeoutExpired:
                    timed_out = True
                    cleanup_interval()
                    try:os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError:pass
                    wait_cleanup(proc, cleanup_deadline_ns)
                try:os.killpg(proc.pid, 0)
                except ProcessLookupError:group_empty = True
                if not group_empty:
                    os.killpg(proc.pid, signal.SIGKILL)
                    raise UnknownOutcome('ADB client process group not terminal')
                try:os.waitpid(-1, os.WNOHANG)
                except ChildProcessError:echild = True
            except BaseException as failure:
                error = type(failure).__name__ + ': ' + str(failure)
                if proc is not None and proc.poll() is None:
                    cleanup_interval()
                    try:os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError:pass
                    try:wait_cleanup(proc, cleanup_deadline_ns)
                    except subprocess.TimeoutExpired:pass
            finally:
                stdout.flush(); stderr.flush(); os.fsync(stdout.fileno()); os.fsync(stderr.fileno())
        out, out_pin = read_file(folder / 'stdout', 4 << 20); err, err_pin = read_file(folder / 'stderr', 4 << 20)
        ended = time.monotonic_ns()
        record = {**intent, 'ended_ns': ended, 'elapsed_ns': ended - started,
            'returncode': None if proc is None else proc.returncode, 'pid': None if proc is None else proc.pid,
            'timed_out': timed_out, 'terminal_echild': echild, 'process_group_empty': group_empty,
            'cleanup_started_ns': cleanup_started_ns, 'cleanup_deadline_ns': cleanup_deadline_ns,
            'error': error, 'stdout': out_pin, 'stderr': err_pin}
        save_new(folder / 'RESULT.json', canonical(record)); self.report['commands'].append(record); self.save()
        if error or timed_out or not echild or not group_empty:
            raise UnknownOutcome('original ADB command has incomplete/expired terminal: ' + label)
        need(server_identity(self.server_pid, self.server_start) == self.server, 'ADB server changed after original command')
        if record['returncode'] not in allowed:
            if mutation:raise UnknownOutcome('original mutating ADB result unconfirmed: ' + label)
            raise ValueError('ADB command refused: ' + label)
        return out, err, record

    def file(self, name, *, missing=False):
        need(re.fullmatch('[A-Za-z0-9_.-]+', name), 'own app file name')
        out, err, record = self.adb('read-' + name, ['exec-out', 'run-as', PACKAGE, 'cat', 'files/' + name],
                                    allowed=(0, 1) if missing else (0,))
        if record['returncode'] == 1 and missing:
            need(b'No such file' in err or b'No such file' in out, 'only explicit missing app file may be polled')
            return None
        need(err == b'', 'complete own app file stdout'); return out

    def activity(self, operation, extra=()):
        self.adb('activity-' + operation, ['exec-out', 'am', 'start', '-W', '-n', PACKAGE + '/.MainActivity',
                  '--es', 'operation', operation, *extra], mutation=True)

    def latest(self, operation, status, reader):
        deadline = min(self.deadline, time.monotonic_ns() + 15000000000)
        while time.monotonic_ns() < deadline:
            data = self.file('latest.json', missing=True)
            if data is not None:
                row = reader.document(data)
                if row.get('status') == 'FAIL':raise UnknownOutcome('app operation failed; original pending outcome retained')
                if row.get('operation') == operation and row.get('status') == status:return row, data
            time.sleep(0.05)
        raise UnknownOutcome('original app operation has no matched result')

    def exchange(self, lan, session, session_pin, command, *, drop=False, known_conflict=False):
        self.remaining(10)
        need(self.deadline - time.monotonic_ns() >= 10000000000, 'whole connection allowance remains inside original deadline')
        sequence = self.sequence; self.sequence += 1
        folder = self.output / 'lan' / f'{sequence:03}-{command[0]}'
        result = lan.exchange(session, session_pin, sequence, command, folder, discard_result=drop)
        self.report['lan_exchanges'].append({'sequence': sequence, 'command': command, 'path': str(folder),
            'status': result['status'], 'report': pin((folder / 'report.json').read_bytes())}); self.save()
        if drop:
            need(result['status'] == 'PASS_DISCARDED_AFTER_AUTHENTICATED_ACCEPT'
                 and result['business_outcome'] == 'UNKNOWN' and result['final_response_bytes_read'] == 0,
                 'actual authenticated RST preserves unknown until original receipt read')
            return result
        if known_conflict:
            response = result.get('response', {})
            need(result.get('stream_eof_observed') is True and response.get('phase') == 'RESULT'
                 and response.get('result', {}).get('status') == 'FAIL'
                 and response['result'].get('error') == 'IOException: old request conflict',
                 'original authenticated known conflict; transport error is not refusal')
            return response['result']
        if result['status'] != 'PASS_AUTHENTICATED_LAN_EXCHANGE':
            raise UnknownOutcome('original LAN request outcome unconfirmed; do not execute another request ID')
        return result['response']['result']


def run(args):
    need(sys.flags.isolated == 1 and sys.dont_write_bytecode and sys.flags.optimize == 0, 'isolated -I -B source')
    need(re.fullmatch('[a-z0-9][a-z0-9_-]{0,35}', args.episode), 'finite immutable episode identity')
    need((args.retained_installation is None) == (args.retained_installation_owner is None),
         'both original installation and owner are required for continuation')
    need((args.retained_finite is None) == (args.retained_finite_owner is None)
         and (args.retained_finite is None or args.retained_installation is not None),
         'finite continuation requires both original directories and retained installation')
    activity_inputs = (args.retained_activity, args.retained_activity_owner,
                       args.activity_effect, args.activity_effect_owner)
    need(all(p is None for p in activity_inputs) or (all(p is not None for p in activity_inputs)
         and args.retained_finite is not None), 'complete observed-activity continuation inputs')
    root = Path(__file__).resolve().parents[1]
    os.umask(0o077); args.output.mkdir(mode=0o700, parents=False, exist_ok=False)
    # Direct children and any unexpected client descendants remain owned.
    libc = ctypes.CDLL(None, use_errno=True)
    need(libc.prctl(36, 1, 0, 0, 0) == 0, 'whole observer child subreaper')
    gate = None
    try:
        source, texts = source_inputs(root, args.source_manifest, args.source_manifest_sha256)
        bridge, lan, reader = load_helpers(texts)
        gate = Gate(args.output, ENTRY_NS + WORK_NS, args.adb_server_pid, args.adb_server_start)
        gate.report['source'] = source
        archive, archive_pin = read_file(args.build_archive, 2 << 20)
        linux, linux_pin = read_file(args.linux_artifact, 2 << 20)
        built = reader.build_inputs(archive, linux)
        gate.report['input_files'] = {'build_archive': archive_pin, 'linux_artifact': linux_pin}
        gate.report['build_binding'] = built['binding']; gate.save()
        serial_raw, serial_pin = read_file(args.device_inventory, 8192)
        parent = args.device_inventory.parent.stat()
        need(parent.st_uid == os.geteuid() and stat.S_IMODE(parent.st_mode) == 0o700,
             'private original inventory directory')
        rows = json.loads(serial_raw)
        need(type(rows) is list and len(rows) == 1 and type(rows[0]) is list and len(rows[0]) >= 2
             and rows[0][1] == 'device' and not rows[0][0].startswith('emulator-')
             and 'model:XT2551_3' in rows[0] and 'device:leap' in rows[0], 'one selected physical-device candidate')
        gate.serial = rows[0][0]
        need(type(gate.serial) is str and re.fullmatch('[A-Za-z0-9._:-]{1,128}', gate.serial), 'ordinary ADB serial')
        live, err, _ = gate.adb('existing-devices', ['devices', '-l'], selected=False)
        need(err == b'', 'existing ADB stdout only')
        live_rows = [x.split() for x in live.decode().splitlines()[1:] if x.strip()]
        need(live_rows == rows, 'same exact original selected device inventory')
        gate.report['device_inventory'] = serial_pin
        meta = {}
        for prop in ['ro.product.cpu.abi', 'ro.product.model', 'ro.product.device', 'ro.build.version.sdk', 'ro.kernel.qemu']:
            out, err, _ = gate.adb('property-' + prop.replace('.', '-'), ['exec-out', 'getprop', prop])
            need(err == b'', 'device property output'); meta[prop] = out.decode().strip()
        enforcing, err, _ = gate.adb('selinux', ['exec-out', 'getenforce'])
        need(err == b'' and enforcing.strip() == b'Enforcing', 'existing SELinux state retained')
        need(meta['ro.product.cpu.abi'] == 'arm64-v8a' and meta['ro.product.device'] == 'leap'
             and meta['ro.kernel.qemu'] in ('', '0') and re.fullmatch('[0-9]{2,3}', meta['ro.build.version.sdk'])
             and int(meta['ro.build.version.sdk']) >= 26, 'actual AArch64 Android device ABI')
        gate.report['device'] = meta
        retained_installation_receipt = None
        if args.retained_installation is not None:
            retained_installation_receipt = retained_installation(args, gate, built, serial_pin, gate.report['input_files'])
            gate.report['retained_installation'] = retained_installation_receipt; gate.save()
        else:
            absent, err, _ = gate.adb('package-absence', ['exec-out', 'pm', 'path', PACKAGE], allowed=(0, 1))
            need(not absent.strip() and not err.strip(), 'separate package must be absent; never replace an installation')
            apk_path = args.output / 'exact-original.apk'; save_new(apk_path, built['apk'])
            installed, _, _ = gate.adb('install-original-apk', ['install', str(apk_path)], seconds=60, mutation=True)
            need(installed.splitlines()[-1:] == [b'Success'], 'actual original install success')
        installed_path, err, _ = gate.adb('installed-package-path', ['exec-out', 'pm', 'path', PACKAGE])
        need(err == b'' and len(installed_path.splitlines()) == 1, 'one installed base APK')
        if retained_installation_receipt is not None:
            need(installed_path.hex() == retained_installation_receipt['installed_path_stdout_hex'], 'same actual original installed package path')
        apk_remote, binary_remote = installed_package_paths(installed_path)
        installed_apk, err, _ = gate.adb('read-installed-apk', ['exec-out', 'cat', apk_remote])
        need(err == b'' and installed_apk == built['apk'], 'complete installed APK bytes')
        installed_elf, err, _ = gate.adb('read-installed-elf', ['exec-out', 'run-as', PACKAGE, 'cat', binary_remote])
        need(err == b'' and installed_elf == built['elf'], 'complete installed ELF bytes')
        gate.report['installed'] = {'apk_path': apk_remote, 'elf_path': binary_remote,
            'apk': pin(installed_apk), 'elf': pin(installed_elf)}; gate.save()
        retained_finite_receipt = None
        if args.retained_finite is not None:
            retained_finite_receipt = retained_finite(args, gate, built, reader, retained_installation_receipt,
                                                     serial_pin, gate.report['input_files'])
            gate.report['retained_finite'] = retained_finite_receipt
            gate.report['checks']['finite'] = retained_finite_receipt['finite']; gate.save()
        else:
            finite, err, _ = gate.adb('original-36-finite-cases', ['exec-out', 'run-as', PACKAGE, binary_remote, '--finite'], mutation=True)
            need(err == b'', 'finite native stderr')
            gate.report['checks']['finite'] = reader.native_records(finite, built['image'], byte_value=0, size=0, finite=True)
        retained_activity_receipt = None
        if args.retained_activity is not None:
            retained_activity_receipt = retained_activity(args, gate, built, reader,
                retained_installation_receipt, retained_finite_receipt, serial_pin, gate.report['input_files'])
            gate.report['retained_activity'] = retained_activity_receipt; gate.save()
            latest = current_retained_activity(gate, retained_activity_receipt, reader)
        else:
            gate.activity('status'); latest, _ = gate.latest('status', 'READY', reader)
        need(reader.integer(latest['version']) == 9 and reader.integer(latest['generation']) == 0
             and reader.integer(latest['completed_requests']) == 0,
             'fresh app state')
        initial_state = gate.file('state.json'); reader.state(initial_state, built['app_raw'], {}, generation=0)
        address_raw, err, _ = gate.adb('existing-wlan-address', ['exec-out', 'ip', '-4', '-o', 'addr', 'show', 'dev', 'wlan0', 'scope', 'global'])
        addresses = re.findall(rb'\binet ([0-9.]+)/[0-9]+', address_raw)
        need(err == b'' and len(addresses) == 1, 'one existing Wi-Fi address; no settings changes')
        address = str(ipaddress.ip_address(addresses[0].decode()))
        need(ipaddress.ip_address(address).is_private and not ipaddress.ip_address(address).is_loopback, 'actual private LAN interface')
        gate.activity('lan_start', ['--es', 'bind_address', address, '--ei', 'port', '0'])
        lan_started, _ = gate.latest('lan_start', 'LAN_READY', reader)
        first_pid = reader.integer(lan_started['lan']['process_id'], 1)
        private_raw = gate.file('lan-session-private.json'); session_file = args.output / 'lan-session-private.json'
        save_new(session_file, private_raw); session, session_pin = lan.load_session(session_file)
        need(session['address'] == address and session['bundle_sha256'] == sha256(built['app_raw']).hexdigest(), 'same actual LAN session')
        status = gate.exchange(lan, session, session_pin, ['status'])
        need(status['status'] == 'READY' and status['completed_requests'] == 0, 'actual LAN initial state')
        originals = {}; checks = []; ids = [args.episode + f'-{i}' for i in range(9)]
        for index, (byte, size) in enumerate(reader.PAIRS):
            request_id = ids[index]; command = ['run', request_id, str(byte), str(size)]
            executed = gate.exchange(lan, session, session_pin, command, drop=index == 8)
            if index != 8:
                need(executed['status'] == 'EXECUTED' and executed['cached'] is False, 'first actual request execution')
            response = gate.exchange(lan, session, session_pin, ['receipt', request_id])
            original, check = reader.retained(response, built['app_raw'], request_id=request_id, byte_value=byte, size=size)
            if index != 8:need(reader.document(original) == executed, 'delivered result equals original persisted receipt')
            disk = gate.file('request-' + request_id + '.json')
            need(disk == original, 'LAN original bytes equal full device file')
            save_new(args.output / ('original-' + request_id + '.json'), original)
            originals[request_id] = original; checks.append(check)
            gate.report['checks']['originals'] = checks; gate.save()
        state_before = gate.file('state.json'); reader.state(state_before, built['app_raw'], originals, generation=0)
        selected = gate.exchange(lan, session, session_pin, ['select', '9', '0'])
        need(selected['status'] == 'SELECTED' and selected['version'] == 9 and selected['generation'] == 1,
             'same packaged image generation selection')
        stable = gate.file('state.json'); reader.state(stable, built['app_raw'], originals, generation=1)
        gate.exchange(lan, session, session_pin, ['run', ids[0], '1', '0'], known_conflict=True)
        need(gate.file('state.json') == stable, 'old-ID conflicting body does not mutate original state')
        config_before = gate.file('lan-session-private.json')
        gate.adb('stop-own-app', ['exec-out', 'am', 'force-stop', PACKAGE], mutation=True)
        stopped, err, _ = gate.adb('stopped-own-pid', ['exec-out', 'pidof', PACKAGE], allowed=(0, 1))
        need(not stopped.strip() and not err, 'old app process actually stopped')
        gate.activity('status'); gate.latest('status', 'READY', reader)
        resumed = reader.document(gate.file('lan-session.json'), 8192)
        next_pid = reader.integer(resumed['process_id'], 1)
        need(resumed.get('resumed_without_extending_deadline') is True and next_pid != first_pid,
             'new app process resumes the original session')
        actual_pid, err, _ = gate.adb('restarted-own-pid', ['exec-out', 'pidof', PACKAGE])
        need(err == b'' and actual_pid.strip() == str(next_pid).encode(), 'actual new app PID')
        reader.session_recovery(config_before, gate.file('lan-session-private.json'), first_pid=first_pid,
                                next_pid=next_pid, completed_connections=gate.sequence)
        status = gate.exchange(lan, session, session_pin, ['status'])
        need(status['completed_requests'] == 9 and status['generation'] == 1, 'same nine requests after app restart')
        replayed = []
        for request_id, (byte, size) in zip(ids, reader.PAIRS):
            response = gate.exchange(lan, session, session_pin, ['run', request_id, str(byte), str(size)])
            replayed.append(reader.replay(response, originals[request_id], built['app_raw'],
                                          request_id=request_id, byte_value=byte, size=size))
            retained = gate.exchange(lan, session, session_pin, ['receipt', request_id])
            same, _ = reader.retained(retained, built['app_raw'], request_id=request_id, byte_value=byte, size=size)
            need(same == originals[request_id] == gate.file('request-' + request_id + '.json'),
                 'all exact original receipt bytes persist across restart')
        final_status = gate.exchange(lan, session, session_pin, ['status'])
        need(final_status['completed_requests'] == 9 and final_status['generation'] == 1, 'complete final request denominator')
        reader.state(gate.file('state.json'), built['app_raw'], originals, generation=1)
        final_private = gate.file('lan-session-private.json')
        recovery = reader.session_recovery(config_before, final_private, first_pid=first_pid, next_pid=next_pid,
                                           completed_connections=gate.sequence)
        need(gate.sequence == 41, 'complete fixed 41-connection observation denominator')
        event_raw = gate.file('lan-events-' + session['session'] + '.json')
        exchanges = [reader.document((Path(row['path']) / 'report.json').read_bytes()) for row in gate.report['lan_exchanges']]
        events = reader.lan_events(event_raw, exchanges, discarded_sequence=17, conflict_sequence=20)
        gate.report['checks'].update(replayed=replayed, recovery=recovery,
            server_events=events,
            same_image_generation_selection=True, alternative_image_adoption=False,
            original_native_word_calls=36 + 9 * 4, original_native_children=10, replay_native_calls=0,
            native_word_calls_this_observation=9 * 4 if retained_finite_receipt is not None else 36 + 9 * 4,
            native_children_this_observation=9 if retained_finite_receipt is not None else 10)
        gate.activity('lan_stop'); gate.latest('lan_stop', 'LAN_STOPPED', reader)
        final_config = reader.document(gate.file('lan-session-private.json'), 8192)
        need(final_config['enabled'] is False and final_config['deadline_elapsed_ns'] == session['deadline_elapsed_ns'],
             'own LAN session closed without resetting original deadline')
        final_apk, err, _ = gate.adb('terminal-installed-apk', ['exec-out', 'cat', apk_remote])
        need(err == b'' and final_apk == built['apk'], 'terminal complete APK equality')
        final_elf, err, _ = gate.adb('terminal-installed-elf', ['exec-out', 'run-as', PACKAGE, 'cat', binary_remote])
        need(err == b'' and final_elf == built['elf'], 'terminal complete ELF equality')
        need(source_inputs(root, args.source_manifest, args.source_manifest_sha256)[0] == source, 'terminal whole observer sources')
        need(read_file(args.build_archive, 2 << 20)[1] == archive_pin and read_file(args.linux_artifact, 2 << 20)[1] == linux_pin,
             'terminal original artifact identities')
        need(server_identity(args.adb_server_pid, args.adb_server_start) == gate.server
             and read_file(Path(gate.server['executable']), 128 << 20, retain=False)[1] == gate.adb_binary,
             'terminal existing ADB owner and executable')
        if retained_installation_receipt is not None:
            need(retained_installation(args, gate, built, serial_pin, gate.report['input_files']) == retained_installation_receipt,
                 'terminal complete original installation prefix')
        if retained_finite_receipt is not None:
            need(retained_finite(args, gate, built, reader, retained_installation_receipt,
                                 serial_pin, gate.report['input_files']) == retained_finite_receipt,
                 'terminal complete original finite prefix')
        if retained_activity_receipt is not None:
            need(retained_activity(args, gate, built, reader, retained_installation_receipt,
                 retained_finite_receipt, serial_pin, gate.report['input_files']) == retained_activity_receipt,
                 'terminal complete original UNKNOWN and separately observed READY custody')
        gate.remaining()
        gate.report['status'] = 'PASS_ANDROID_FINITE_LAN_APP_RESTART'
        for key in ['physical_android_execution', 'installed_same_apk', 'original_36_cases', 'all_nine_input_sha',
                    'lan_disconnect_same_id_recovered', 'app_restart_same_id_recovered']:
            gate.report['claims'][key] = True
    except BaseException as failure:
        if gate is not None:
            gate.report.update(status='UNKNOWN' if isinstance(failure, UnknownOutcome) else 'FAIL',
                error=type(failure).__name__ + ': ' + str(failure), traceback=traceback.format_exc())
        else:
            save_new(args.output / 'ADMISSION-FAILURE.json', canonical({'status': 'FAIL',
                'error': type(failure).__name__ + ': ' + str(failure), 'traceback': traceback.format_exc()}))
        raise
    finally:
        if gate is not None:
            gate.report['ended_ns'] = time.monotonic_ns(); gate.save()
            # Deliberately no private device IDs, IPs, tokens, raw argv or keys.
            print(json.dumps({'status': gate.report['status'], 'report': str(args.output / 'RESULT.json'),
                'claims': gate.report['claims'], 'command_count': len(gate.report['commands']),
                'lan_connection_count': len(gate.report['lan_exchanges'])}, sort_keys=True))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-manifest', type=Path, required=True)
    parser.add_argument('--source-manifest-sha256', required=True)
    parser.add_argument('--build-archive', type=Path, required=True)
    parser.add_argument('--linux-artifact', type=Path, required=True)
    parser.add_argument('--device-inventory', type=Path, required=True)
    parser.add_argument('--adb-server-pid', type=int, required=True)
    parser.add_argument('--adb-server-start', type=int, required=True)
    parser.add_argument('--episode', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--retained-installation', type=Path)
    parser.add_argument('--retained-installation-owner', type=Path)
    parser.add_argument('--retained-finite', type=Path)
    parser.add_argument('--retained-finite-owner', type=Path)
    parser.add_argument('--retained-activity', type=Path)
    parser.add_argument('--retained-activity-owner', type=Path)
    parser.add_argument('--activity-effect', type=Path)
    parser.add_argument('--activity-effect-owner', type=Path)
    run(parser.parse_args(argv))


if __name__ == '__main__':
    main()
