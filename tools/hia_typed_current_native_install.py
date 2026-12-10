"""Observe the unchanged native protocol-03 Worker installer for a typed build.

The operator supplies an independently pinned, bound native release entry.
Its HIA policy owns package/source/cold admission and all installation stages.
This development observer owns only immutable executable bytes, arguments,
complete process-group lifetime, and readback of the native result envelope.
It never constructs an ordinary Worker or writes a success result for it.
"""
from __future__ import annotations

from hashlib import sha256
import os
from pathlib import Path
import stat
import subprocess
import time

from hepta import hia_native_helpers as authority
from hepta.hia_typed_workspace_worker_bundle import _take
from tools.build_hia_typed_native_coordinator import write_new

ENTRY_NAME = 'hia-worker-install'
ENTRY_LIMIT = 2 << 20
# The original emitted protocol-03 entry defaults to 3600 seconds. Keep that
# work deadline and the existing at-most-three-second process-group cleanup.
WORK_SECONDS = 3600
OBSERVER_SECONDS = WORK_SECONDS + 3
KINDS = ('read', 'readonly', 'native', 'evaluate-replay', 'evaluate-intake', 'evaluate-full')
RESULT_SCHEMA = 'hepta.hia.native-worker-install.v1'


def _json(value):
    import json
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()


def run_captured_entry(captured, command, evidence):
    """Execute the held ELF, preserving argv0 for its pinned companion lookup."""
    from hepta.hia_program_selfhost import _sealed_executable
    from tools.build_hia_native_distribution import _wait_process_group, _cleanup_process_group
    from tools.hia_native_cold_chain import retained_evidence_pin, regular

    if (not command or command[0] != str(captured.path)
            or captured.raw[:7] != b'\x7fELF\x02\x01\x01'):
        raise ValueError('native installation requires a captured ELF and its exact argv0')
    evidence.mkdir(mode=0o700)
    stdout_path, stderr_path = evidence / 'stdout.bin', evidence / 'stderr.bin'
    started = time.monotonic_ns()
    row = {'schema': 'hepta.hia.typed-current-native-install-observation.v1',
           'command': list(command), 'entry_sha256': sha256(captured.raw).hexdigest(),
           'work_timeout_seconds': WORK_SECONDS, 'observer_timeout_seconds': OBSERVER_SECONDS,
           'cleanup_limit_seconds': 3, 'started_ns': started,
           'production_activated': False}
    descriptor, child, primary = None, None, None
    terminal = False
    try:
        descriptor, seals = _sealed_executable(captured.raw)
        row['executable_memfd_seals'] = seals
        with stdout_path.open('xb') as stdout, stderr_path.open('xb') as stderr:
            child = subprocess.Popen(command, executable='/proc/self/fd/' + str(descriptor),
                stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                env={'PATH': '', 'LANG': 'C', 'LC_ALL': 'C', 'TZ': 'UTC'},
                close_fds=True, pass_fds=(descriptor,), start_new_session=True)
            row['pid'] = child.pid
            _wait_process_group(child, command, started + OBSERVER_SECONDS * 1_000_000_000,
                                OBSERVER_SECONDS)
            terminal = True
    except BaseException as error:
        primary = error
        row['error'] = type(error).__name__ + ': ' + str(error)
        if child is not None and not terminal:
            terminal = _cleanup_process_group(child, row)
        raise
    finally:
        if descriptor is not None:
            os.close(descriptor)
        row.update(returncode=None if child is None else child.returncode,
                   leader_terminal=child is not None and child.returncode is not None,
                   process_group_terminal=terminal,
                   terminal=terminal and child is not None and child.returncode is not None,
                   elapsed_ns=time.monotonic_ns() - started)
        try:
            # Incomplete cleanup leaves these streams mutable; never seal them
            # as terminal evidence merely because the entry process exited.
            if row['terminal']:
                row['stdout'] = retained_evidence_pin(stdout_path)
                row['stderr'] = retained_evidence_pin(stderr_path)
            write_new(evidence / 'process.json', _json(row))
        except BaseException as error:
            if primary is None:
                raise
            primary.add_note('retaining installation observation failed: ' + repr(error))
    if child.returncode != 0:
        raise ValueError('native protocol-03 installation failed: ' + str(child.returncode))
    stdout = _take(stdout_path, 65536)
    # The generic compiler-input reader intentionally forbids zero bytes; a
    # successful native install must have an empty (still captured) error file.
    stderr = regular(stderr_path, maximum=65536)
    if stderr:
        raise ValueError('native protocol-03 installation produced an error stream')
    if _take(captured.path, ENTRY_LIMIT) != captured:
        raise ValueError('native installation entry changed during the owned execution')
    return stdout.raw, row


def verify_native_result(raw, output, package_sha256):
    """Read every pinned result member; the ordinary constructor checks its roles."""
    output = Path(output).resolve(strict=True)
    value = authority._decode(raw)
    fields = {'schema', 'installed', 'source_attested', 'native_helpers_manifest',
        'native_helpers_sha256', 'package_sha256', 'production_activated', 'python_executable',
        'native_worker_executable_sha256', 'hia_controller_manifest', 'hia_controller_sha256'}
    for kind in KINDS:
        stem = 'native_' + kind.replace('-', '_') + '_worker'
        fields.update((stem + '_manifest', stem + '_sha256'))
    if (type(value) is not dict or set(value) != fields or value['schema'] != RESULT_SCHEMA
            or value['installed'] is not True or value['source_attested'] is not True
            or value['production_activated'] is not False or value['package_sha256'] != package_sha256
            or not authority._digest(package_sha256)):
        raise ValueError('native protocol-03 installation result is not its complete pinned envelope')
    held = []

    def capture(path_key, pin_key, path, limit):
        if value[path_key] != str(path) or not authority._digest(value[pin_key]):
            raise ValueError('native installation result member path or pin differs: ' + path_key)
        item = _take(path, limit)
        if sha256(item.raw).hexdigest() != value[pin_key]:
            raise ValueError('native installation result member changed: ' + path_key)
        held.append((item, limit))
        return item

    ordinary = capture('native_helpers_manifest', 'native_helpers_sha256',
                       output / 'worker.json', authority.MAX_BUNDLE_BYTES)
    executable = capture('python_executable', 'native_worker_executable_sha256',
                         output / 'hia-agent-worker', 2 << 20)
    if executable.raw[:7] != b'\x7fELF\x02\x01\x01':
        raise ValueError('native result Worker entry is not an ELF64 executable')
    for kind in KINDS:
        stem = 'native_' + kind.replace('-', '_') + '_worker'
        capture(stem + '_manifest', stem + '_sha256',
                output / (kind + '-worker.json'), authority.MAX_BUNDLE_BYTES)
    controller = Path(value['hia_controller_manifest'])
    if (controller.parent.parent != output / 'controller'
            or controller.name != 'hia-controller.json'
            or not authority._digest(controller.parent.name)):
        raise ValueError('native installation controller is outside this new installation')
    capture('hia_controller_manifest', 'hia_controller_sha256', controller, 4 << 20)
    for item, maximum in held:
        if _take(item.path, maximum) != item:
            raise ValueError('native installation result changed during complete readback')
    return ordinary.path, value['native_helpers_sha256']


def install_worker(output, compiler, cold_report, package, package_sha256, *,
                   installer, installer_sha256, source, readonly_artifact_roots=()):
    """Run the exact externally selected bound entry, with no host builder fallback."""
    from tools.hia_native_cold_chain import retained_evidence_pin

    if (installer is None or not authority._digest(installer_sha256)
            or not authority._digest(package_sha256)):
        raise ValueError('an explicit native Worker installer and external SHA256 are required')
    captured = _take(Path(installer), ENTRY_LIMIT)
    if (captured.path.name != ENTRY_NAME or sha256(captured.raw).hexdigest() != installer_sha256
            or stat.S_IMODE(captured.identity[5]) not in (0o500, 0o555, 0o700, 0o755)):
        raise ValueError('native Worker installer name, mode or external identity differs')
    output, source = Path(output).absolute(), Path(source).resolve(strict=True)
    if output.exists() or output.is_symlink():
        raise ValueError('native Worker installation output must be new')
    package_before = retained_evidence_pin(Path(package))
    if (package_before['sha256'] != package_sha256
            or not 24 <= package_before['bytes'] <= 536870912):
        raise ValueError('native Worker package differs from its exact admitted extent or pin')
    command = [str(captured.path), '--output', str(output), '--compiler', str(compiler),
        '--cold-report', str(cold_report), '--package', str(package),
        '--package-sha256', package_sha256, '--source', str(source),
        '--timeout-seconds', str(WORK_SECONDS)]
    for path in readonly_artifact_roots:
        command.extend(('--readonly-artifact-root', str(Path(path).resolve(strict=True))))
    evidence = output.with_name(output.name + '.native-install-evidence')
    raw, row = run_captured_entry(captured, command, evidence)
    if retained_evidence_pin(Path(package)) != package_before:
        raise ValueError('native Worker package changed during the owned installation')
    ordinary, pin = verify_native_result(raw, output, package_sha256)
    row['package'] = package_before
    row['result_all_pinned_members_read_back'] = True
    write_new(evidence / 'verified-result.json', _json(row))
    return ordinary, pin, row
