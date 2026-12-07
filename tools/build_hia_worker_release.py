"""Assemble a relocatable, explicitly selected HIA worker release.

The existing Worker profile uses the Python service bridge. Releases with the
standalone launchers also receive independent pinned read or read-only capsules.
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import errno
from functools import partial
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import struct
from tempfile import TemporaryDirectory

from hepta import hia_native_helpers as authority
from hepta.hia_json_preflight_native import _source_resource_path
from hepta.hia_worker_scheduling_bundle import FAMILIES
from tools.bind_hia_worker_store import bind_worker_store
from tools.build_hia_agent_binary64 import build as build_binary64
from tools.build_hia_agent_binary64_format import build as build_binary64_format
from tools.build_hia_cost_ledger import build as build_cost_ledger
from tools.build_hia_agent_data_json import build as build_agent_data_json
from tools.build_hia_direct_call import build as build_direct_call
from tools.build_hia_evaluation import build as build_evaluation
from tools.build_hia_agent_read_page import VARIANTS as AGENT_STDIO_ROLES, build as build_agent_stdio
from tools.build_hia_json_preflight import CANDIDATES, admit_cold_build, build_batch as build_helper_batch
from tools.qualify_hia_selfhost import release_compiler_calls
from tools.build_hia_native_build_admission import build as build_build_admission
from tools.build_hia_native_continuation import build as build_scheduler
from tools.build_hia_native_filter import (
    build_evaluate_paired_batch, build_evaluate_projector, build_evaluate_reference_batch,
    build_evaluate_run_plan, build_evaluate_publication, build_evaluate_budget_observation, build_evaluate_budget_store, build_evaluate_cost_ledger, build_evaluate_measurements, build_evaluate_native_report, build_evaluate_reference_report, build_evaluate_report_flow, build_evaluate_cost_ledger_flow, build_evaluate_settlement, build_execution_budget_session,
)
from tools.build_hia_release_install import build as build_installer
from tools.build_hia_scalar_reference_cli import build as build_reference_executable
from tools.build_hia_owned_reference_cli import build as build_owned_reference_executable
from tools.build_hia_read_launcher import (
    bind_readonly_release, bind_release as bind_read_release, build as build_read_launcher,
)
from tools.build_hia_sha256 import build as build_sha256
from tools.build_hia_service_context import build as build_service_context
from tools.build_hia_slot_ledger import build as build_slot_ledger
from tools.build_hia_worker_flow import build as build_worker_flow
from tools.build_hia_worker_report import bind_worker_bundle, build as build_report
from tools.build_hia_worker_scheduling_bundle import bind_scheduling_bundle


INSTALLED_HELPERS = (
    'agent-schema', 'agent-response-schema', 'agent-verify-response-schema',
    'agent-discovery', 'agent-inspection', 'agent-identity', 'elf-shared-linker', 'scalar-reference',
)
# These roles are carried by HIAHLM02, never by the original eight-role wire.
EXTENDED_INSTALLED_HELPERS = (
    (9, 'bounded-read'), (10, 'json-pretty'),
    (14, 'artifact-page-policy'), (15, 'json-wire'),
)
# Independent HIAHLM03 roles; protocol-02 inventory remains unchanged.
AGENT_INSTALLED_HELPERS = (
    (20, 'agent-query'), (21, 'cli-inspect'),
    (22, 'agent-native-metadata'), (23, 'agent-json-wire'),
)
CURRENT_INSTALLED_HELPERS = (*INSTALLED_HELPERS, *(kind for _, kind in EXTENDED_INSTALLED_HELPERS))
ADDITIONAL_HELPERS = (
    'worker-request', 'agent-journal', 'execution-budget', 'candidate-budget',
    'agent-read-page', 'agent-read-request', 'inspection-request', 'slot-ledger', 'execution-ledger', 'scalar-symbolic',
    'sha256-stream', 'cnf', 'evaluate-reference-wire',
    'agent-data-json', 'agent-binary64', 'agent-binary64-format',
    'agent-describe-answer', 'agent-payload-schema', 'agent-plan-schema', 'machine-plan',
    'safe-core-x64-decode', 'safe-core-elf-inventory', 'elf-verified-linker', 'service-context', 'cost-ledger', 'evaluation',
    'native-build-admission', 'agent-store-transport', 'core-proof-wire',
)
HELPER_BUILDERS = {
    'slot-ledger': build_slot_ledger,
    'sha256-stream': partial(build_sha256, candidate='sha256_stream'),
    'agent-data-json': build_agent_data_json,
    'agent-binary64': build_binary64,
    'agent-binary64-format': build_binary64_format,
    'service-context': build_service_context,
    'cost-ledger': build_cost_ledger,
    'evaluation': build_evaluation,
    'native-build-admission': build_build_admission,
}
CATALOG_SCHEMA_ROLES = {
    'agent-schema': 'mcp-input-schema',
    'agent-response-schema': 'mcp-response-schema',
    'agent-verify-response-schema': 'mcp-proof-schema',
    'agent-payload-schema': 'context-payload',
}


CONTROLLER_MANIFEST = 'hia-controller.json'
CONTROLLER_JOB_RECEIPT = 'hia-job-receipt'
CONTROLLER_FILES = (
    'HIA_AGENT_NATIVE_TOOL_CATALOG.json', 'hia-worker-prepare',
    'hia-agent-mcp-request', 'hia-agent-mcp-reply', 'hia-agent-mcp-terminal',
    'hia-agent-mcp-negotiation', 'hia-agent-mcp-catalog', 'hia-agent-mcp-uri',
    'hia-agent-mcp-input-schema', 'hia-agent-mcp-response-schema', 'hia-agent-mcp-proof-schema',
)


def _copy_runtime_file(source, destination):
    # The build tree may contain source, proof logs and tool intermediates.
    # Only the explicitly referenced immutable runtime files are reproduced.
    destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with destination.open('xb') as output:
        output.write(source.read_bytes())
    destination.chmod(0o400)
    return destination


def _copy_image_manifest(source, destination):
    image = json.loads(source.read_bytes())['image_path']
    if Path(image).name != image:
        raise ValueError('a release image manifest must name one adjacent image')
    _copy_runtime_file(source.parent / image, destination.parent / image)
    return _copy_runtime_file(source, destination)


def _copy_report(source, destination):
    for name in ('policy', 'wire'):
        child = name + '/manifest.json'
        _copy_image_manifest(source.parent / child, destination / child)
    return _copy_runtime_file(source, destination / 'manifest.json')


def _copy_scheduler(source, destination):
    policy = source.parent / 'policy/manifest.json'
    for name in json.loads(policy.read_bytes())['unit_manifests']:
        child = 'policy/' + name + '/manifest.json'
        _copy_image_manifest(source.parent / child, destination / child)
    _copy_runtime_file(policy, destination / 'policy/manifest.json')
    return _copy_image_manifest(source, destination / 'inprocess-manifest.json')


def _worker_prepare_has_terminal_witness(prepare):
    # v1/v2 deployments are admitted only to their old roles. Recognize the
    # complete v3 protocol by an exact acceptance and a tamper refusal.
    identity = b'controller-package-probe'
    nonce = b'0123456789abcdef' * 2
    raw = b'{"exit_code":0}'
    header = struct.Struct('<8s11Q')
    for decision, digest in ((0, sha256(raw).hexdigest().encode('ascii')), (3, b'0' * 64)):
        fields = (identity, identity, identity, nonce, nonce, nonce, digest, raw)
        frame = header.pack(b'HIAJWC01', 1, 1, 1, *map(len, fields)) + b''.join(fields)
        result = subprocess.run([prepare], input=frame, env={'PATH': ''}, capture_output=True, timeout=5)
        if decision == 0 and (result.returncode, result.stdout, result.stderr) == (2, b'', b''):
            return False
        expected = struct.pack('<8sQ', b'HIAJWR01', decision)
        if (result.returncode, result.stdout, result.stderr) != (0, expected, b''):
            raise ValueError('installed HIA worker preparation has an invalid terminal witness protocol')
    return True


def _worker_prepare_has_live_owner_binding(prepare):
    job = b'controller-owner-probe'
    fields = (job,) + (b'',) * 12
    frame = struct.pack('<8s17Q', b'HIAJOQ01', 0, 1, 0, 1, *map(len, fields)) + job
    result = subprocess.run([prepare], input=frame, env={'PATH': ''}, capture_output=True, timeout=5)
    observed = result.returncode, result.stdout, result.stderr
    if observed == (2, b'', b''):
        return False
    if observed != (0, struct.pack('<8s3Q', b'HIAJOR01', 0, 0, 2), b''):
        raise ValueError('installed HIA worker preparation has an invalid live owner binding protocol')
    return True


def _worker_prepare_has_witness_publisher(prepare):
    job, nonce, raw = b'controller-publisher-probe', b'0' * 32, b'{}\n'
    frame = struct.pack('<8sQ32s', b'HIAJWE01', len(job), nonce) + job + raw
    result = subprocess.run([prepare], input=frame, env={'PATH': ''}, capture_output=True, timeout=5)
    observed = result.returncode, result.stdout, result.stderr
    if observed == (2, b'', b''):
        return False
    body = {'exit_sha256': sha256(raw).hexdigest(), 'job_id': job.decode('ascii'),
            'launch_nonce': nonce.decode('ascii'), 'terminal_publication_protocol': 1}
    expected = (json.dumps(body, sort_keys=True) + '\n').encode('ascii')
    if observed != (0, expected, b''):
        raise ValueError('installed HIA worker preparation has an invalid terminal witness writer')
    return True


@contextmanager
def _sealed_frame(frame):
    import fcntl

    with os.fdopen(os.memfd_create('hia-worker-probe', os.MFD_ALLOW_SEALING), 'w+b') as source:
        source.write(frame)
        source.flush()
        fcntl.fcntl(source, getattr(fcntl, 'F_ADD_SEALS', 1033), getattr(fcntl, 'F_SEAL_SEAL', 1) | getattr(fcntl, 'F_SEAL_SHRINK', 2) |
                    getattr(fcntl, 'F_SEAL_GROW', 4) | getattr(fcntl, 'F_SEAL_WRITE', 8))
        source.seek(0)
        yield source


def _run_job_writer(writer, frame, directory):
    output = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        with _sealed_frame(frame) as source:
            return subprocess.run([writer], stdin=source, stdout=output, stderr=subprocess.PIPE,
                                  env={'PATH': ''}, timeout=5)
    finally:
        os.close(output)


def _verify_terminal_publisher(writer, scratch):
    name, raw = b'exit.witness', b'{}\n'
    frame = struct.pack('<8s3Q', b'HIAJRQ02', len(raw), os.getpid(), len(name)) + name + raw
    with TemporaryDirectory(prefix='terminal-writer-', dir=scratch) as directory:
        result = _run_job_writer(writer, frame, directory)
        if (result.returncode != 0 or result.stderr != struct.pack('<8sQq', b'HIAJRW01', 6, 0)
                or (Path(directory) / 'exit.witness.json').read_bytes() != raw):
            raise ValueError('installed HIA terminal publisher did not preserve the complete witness bytes')


def _job_writer_has_owner_custody(writer, scratch):
    from array import array
    import fcntl
    import socket

    with TemporaryDirectory(prefix='owner-custody-probe-', dir=scratch) as temp:
        directory = Path(temp)
        pin = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
        try:
            state = os.fstat(pin)
            receiver, sender = socket.socketpair(socket.AF_UNIX, socket.SOCK_DGRAM)
            with receiver, sender:
                frame = struct.pack('<8s5Q', b'HIAJLH01', os.getpid(), state.st_dev, state.st_ino, sender.fileno(), 0)
                with _sealed_frame(frame) as source:
                    r = subprocess.run([writer], stdin=source, stdout=pin, stderr=subprocess.PIPE,
                                       pass_fds=(sender.fileno(),), env={'PATH': ''}, timeout=5)
                if (r.returncode, r.stderr) == (65, b'') and not list(directory.iterdir()):
                    return False
                if (r.returncode, r.stderr) != (0, struct.pack('<8sQq', b'HIAJRW01', 12, 0)):
                    raise ValueError('installed HIA custodian did not transfer the lifetime lock')
                receiver.setblocking(False)
                width = array('i').itemsize
                tag, control, flags, _ = receiver.recvmsg(1, socket.CMSG_SPACE(width), socket.MSG_CMSG_CLOEXEC)
                descriptors = array('i')
                for level, kind, data in control:
                    if level == socket.SOL_SOCKET and kind == socket.SCM_RIGHTS:
                        descriptors.frombytes(data[:len(data) - len(data) % width])
                try:
                    if (tag != b'L' or flags & (socket.MSG_TRUNC | socket.MSG_CTRUNC) or
                            len(descriptors) != 1 or os.get_inheritable(descriptors[0])):
                        raise ValueError('installed HIA custodian returned an invalid descriptor')
                    path = directory / 'owner.lock'
                    with path.open('r+b') as other:
                        if not os.path.samestat(os.fstat(other.fileno()), os.fstat(descriptors[0])):
                            raise ValueError('installed HIA custodian returned a different inode')
                        try:
                            fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
                        except BlockingIOError:
                            pass
                        else:
                            raise ValueError('installed HIA custodian lost the original lock')
                finally:
                    for descriptor in descriptors:
                        os.close(descriptor)
                with path.open('r+b') as successor:
                    fcntl.flock(successor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        finally:
            os.close(pin)
    return True


def _job_writer_has_owner_markers(writer, scratch):
    with TemporaryDirectory(prefix='owner-marker-probe-', dir=scratch) as temp:
        directory = Path(temp)
        state = directory.stat()
        frame = struct.pack('<8s4Q', b'HIAJMK01', os.getpid(), state.st_dev, state.st_ino, 0)
        for expected in (0, 5, 21):
            if expected == 5:
                (directory / 'owner-intent.json').touch()
                (directory / 'exit.json').touch()
            elif expected == 21:
                (directory / 'exit.witness.json.tmp').symlink_to('absent-original')
            result = _run_job_writer(writer, frame, directory)
            if expected == 0 and (result.returncode, result.stderr) == (65, b''):
                return False
            if (result.returncode, result.stderr) != (0, struct.pack('<8sQq', b'HIAJRW01', 3, expected)):
                raise ValueError('installed HIA owner marker observation changed the durable entry mask')
    return True


def _job_writer_has_owner_file_lock(writer, scratch):
    import fcntl

    with TemporaryDirectory(prefix='owner-file-lock-', dir=scratch) as temp:
        path = Path(temp) / 'owner.lock'
        with path.open('x+b') as owner, path.open('r+b') as independent:
            path.chmod(0o600)
            state = os.fstat(owner.fileno())
            frame = struct.pack('<8s4Q', b'HIAJLF01', os.getpid(), state.st_dev, state.st_ino, 0)
            with _sealed_frame(frame) as source:
                response = subprocess.run([writer], stdin=source, stdout=owner, stderr=subprocess.PIPE,
                                          env={'PATH': ''}, timeout=5)
            if (response.returncode, response.stderr) == (65, b''):
                return False
            expected = (0, struct.pack('<8sQq', b'HIAJRW01', 2, 0))
            if (response.returncode, response.stderr) != expected:
                raise ValueError('installed HIA lifetime lock has no successful kernel receipt')
            try:
                fcntl.flock(independent, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                pass
            else:
                raise ValueError('installed HIA lifetime lock did not survive writer exit')
        with path.open('r+b') as successor:
            fcntl.flock(successor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    return True


def _job_writer_has_owner_publication(writer, scratch):
    raw = b'{"supervisor_pid": 17}'
    frame = struct.pack('<8s3Q', b'HIAJRO01', len(raw), os.getpid(), 0) + raw
    with TemporaryDirectory(prefix='owner-writer-', dir=scratch) as directory:
        result = _run_job_writer(writer, frame, directory)
        flags = result.returncode, result.stderr
        records = {path.name: path.read_bytes() for path in Path(directory).iterdir()}
        if flags == (65, b'') and not records:
            return False
        if flags != (0, struct.pack('<8sQq', b'HIAJRW01', 6, 0)) or records != {
                'owner-intent.json': raw, 'started.json': raw}:
            raise ValueError('installed HIA owner publisher did not preserve both bound receipts')
        return True


def _job_writer_has_cancellation(writer, scratch):
    name, nonce, now = b'controller-cancel-probe', b'0' * 32, 17
    absent_fd = 2147483647
    frame = struct.pack('<8s5Q32s', b'HIAJRC01', os.getpid(), absent_fd, now, len(name), 0, nonce) + name
    with TemporaryDirectory(prefix='cancel-writer-', dir=scratch) as directory:
        result = _run_job_writer(writer, frame, directory)
        observed = result.returncode, result.stderr
        records = {path.name: path.read_bytes() for path in Path(directory).iterdir()}
        if observed == (65, b'') and not records:
            return False
        expected = (json.dumps({'at_unix_ms': now, 'job_id': name.decode('ascii'),
                                'launch_nonce': nonce.decode('ascii')}, sort_keys=True) + '\n').encode('ascii')
        if (observed != (0, struct.pack('<8sQq', b'HIAJRW01', 7, -errno.EBADF))
                or records != {'cancel-request.json': expected}):
            raise ValueError('installed HIA cancellation writer did not preserve the durable intent and signal boundary')
        return True


def _job_writer_has_group_authority(writer, scratch):
    frame = struct.pack('<8s4Q', b'HIASGQ01', os.getpid(), 0, 0, 0)
    with TemporaryDirectory(prefix='group-signal-writer-', dir=scratch) as directory:
        result = _run_job_writer(writer, frame, directory)
        observed = result.returncode, result.stderr
        if list(Path(directory).iterdir()):
            raise ValueError('HIA group authority probe created unexpected durable state')
        if observed == (65, b''):
            return False
        if observed != (0, struct.pack('<8sQq', b'HIAJRW01', 0, 0)):
            raise ValueError('installed HIA job writer has an invalid group authority protocol')
        return True


def _worker_prepare_has_supervisor_outcome(prepare):
    frame = struct.pack('<8s6Q', b'HIAJSQ01', 15, 3, 3, 0, 0, 3)
    expected = struct.pack('<8s2q3Q', b'HIAJSO01', -15, 125, 125, 0, 0)
    result = subprocess.run([prepare], input=frame, env={'PATH': ''}, capture_output=True, timeout=5)
    observed = result.returncode, result.stdout, result.stderr
    if observed == (2, b'', b''):
        return False
    if observed != (0, expected, b''):
        raise ValueError('installed HIA worker preparation has an invalid raw supervisor outcome protocol')
    return True


def _job_writer_has_child_publication(writer, scratch):
    name, raw = b'child', b'{"identity": null, "pid": 17}\n'
    probe = struct.pack('<8s3Q', b'HIAJCH01', 3, os.getpid(), 0) + b'{}\n'
    frame = struct.pack('<8s3Q', b'HIAJCH01', len(raw), os.getpid(), len(name)) + name + raw
    with TemporaryDirectory(prefix='child-writer-', dir=scratch) as directory:
        result = _run_job_writer(writer, probe, directory)
        observed = result.returncode, result.stderr
        if list(Path(directory).iterdir()):
            raise ValueError('HIA child publication probe created unexpected durable state')
        if observed == (65, b''):
            return False
        if observed != (0, struct.pack('<8sQq', b'HIAJRW01', 0, 0)):
            raise ValueError('installed HIA job writer has an invalid child publication protocol')
        result = _run_job_writer(writer, frame, directory)
        records = {path.name: path.read_bytes() for path in Path(directory).iterdir()}
        if ((result.returncode, result.stderr) != (0, struct.pack('<8sQq', b'HIAJRW01', 6, 0))
                or records != {'child.json': raw}):
            raise ValueError('installed HIA job writer changed the original child receipt')
        return True


def _job_writer_has_original_wait(writer):
    raw = writer.read_bytes()
    entry, end = b'HIAWABI1', b'HIAWEND1'
    occurrences = raw.count(entry), raw.count(end)
    if occurrences == (0, 0):
        return False
    if occurrences != (1, 1) or not 32 <= raw.index(end) - raw.index(entry) - len(entry) <= 256:
        raise ValueError('installed HIA job writer has an invalid original-child wait entry')
    return True


def _job_writer_has_output_capture(writer):
    raw = writer.read_bytes()
    begin, end, policy = b'HIAKABI1', b'HIAKEND1', b'HIAJPOL1'
    occurrences = tuple(raw.count(marker) for marker in (begin, end, policy))
    if occurrences == (0, 0, 0):
        return False
    if occurrences != (1, 1, 1):
        raise ValueError('installed HIA job writer has an invalid output capture entry')
    first, last, linked = (raw.index(marker) for marker in (begin, end, policy))
    if (not 32 <= last - first - len(begin) <= 256 or linked != last + len(end)
            or not 32 <= len(raw) - linked - len(policy) <= 1 << 20):
        raise ValueError('installed HIA job writer has an invalid output capture extent')
    return True


def _job_writer_has_spawn_plan(writer):
    raw = writer.read_bytes()
    marker = b'HIASPAWN'
    count = raw.count(marker)
    if not count:
        return False
    if count != 1 or b'HIAWEND1' + marker + b'HIAKABI1' not in raw:
        raise ValueError('installed HIA job writer has an invalid workload spawn entry')
    return True


def _job_writer_has_supervisor_identity(writer):
    raw = writer.read_bytes()
    marker = b'HIAOWNID'
    count = raw.count(marker)
    if not count:
        return False
    if count != 1 or marker + b'HIAWABI1' not in raw:
        raise ValueError('installed HIA job writer has an invalid supervisor identity entry')
    return True


def _worker_prepare_has_owner_record(prepare):
    job = b'job-42'
    nonce = b'0123456789abcdef' * 2
    ticks = b'12345678-1234-4abc-9def-123456789abc:42'
    observed = {'at_unix_ms': 123456789, 'job_id': job.decode(), 'launch_nonce': nonce.decode(),
                'supervisor_identity': {'kind': 'proc_start_ticks', 'value': ticks.decode()},
                'supervisor_pid': 42, 'supervisor_uid': 1000}
    for index, invocation in enumerate((None, '', 'unit"\N{SNOWMAN}')):
        count = (1 << 64) - 1 if invocation is None else len(invocation)
        units = b'' if invocation is None else invocation.encode('utf-32le')
        request = (struct.pack('<8s6Q', b'HIAJBE01', 123456789, 42, 1000, len(job), len(ticks), count)
                   + job + nonce + ticks + units)
        result = subprocess.run([prepare], input=request, env={'PATH': ''}, capture_output=True, timeout=5)
        probe = result.returncode, result.stdout, result.stderr
        if index == 0 and probe == (2, b'', b''):
            return False
        expected = dict(observed, invocation_id=invocation)
        if probe != (0, json.dumps(expected, sort_keys=True).encode('ascii'), b''):
            raise ValueError('installed HIA owner record changed durable bytes')
    result = subprocess.run([prepare], input=request[:-1], env={'PATH': ''}, capture_output=True, timeout=5)
    if (result.returncode, result.stdout, result.stderr) != (2, b'', b''):
        raise ValueError('installed HIA owner record admitted an incomplete observation')
    return True


def _worker_prepare_has_owner_lock_admission(prepare):
    for index, (phase, mode, uid, links, existing, expected) in enumerate((
            (0, 0o100600, 1000, 1, 0, 1), (0, 0o100640, 1000, 1, 0, 0),
            (0, 0o100600, 1001, 1, 0, 0), (0, 0o100600, 1000, 2, 0, 0),
            (1, 0o100600, 1000, 1, 0, 1), (1, 0o100600, 1000, 1, 16, 0))):
        frame = struct.pack('<8s6Q', b'HIAJLK01', phase, mode, uid, 1000, links, existing)
        result = subprocess.run([prepare], input=frame, env={'PATH': ''}, capture_output=True, timeout=5)
        observed = result.returncode, result.stdout, result.stderr
        if index == 0 and observed == (2, b'', b''):
            return False
        if observed != (0, struct.pack('<8sQ', b'HIAJLR01', expected), b''):
            raise ValueError('installed HIA owner lifetime lock admission is invalid')
    return True


def _worker_prepare_has_workdir_authority(prepare):
    root = b'/workdir/probe'
    for path, allowed in ((root + b'/nested', True), (root + b'-sibling', False)):
        frame = (struct.pack('<8s4Q', b'HIAJCQ01', len(path), 1, 0, 0) + path +
                 struct.pack('<Q', len(root)) + root)
        result = subprocess.run([prepare], input=frame, env={'PATH': ''}, capture_output=True, timeout=5)
        observed = result.returncode, result.stdout, result.stderr
        if allowed and observed == (2, b'', b''):
            return False
        if observed != (0, struct.pack('<8sQ', b'HIAJCO01', allowed), b''):
            raise ValueError('installed HIA workdir authority does not preserve the workspace boundary')
    return True


def _worker_prepare_has_cancel_authority(prepare):
    job = b'cancel-probe'
    nonce = b'0123456789abcdef' * 2
    kind = b'proc_start_ticks'
    identity = b'boot:123'
    for phase, uid, sample, decision in ((0, 0, b'', 1), (1, 1000, identity, 4),
                                         (1, 1001, identity, 2), (1, 1000, b'boot:124', 2)):
        fields = (job, job, job, nonce, nonce, kind, identity, nonce, kind if phase else b'', sample)
        frame = (struct.pack('<8s16Q', b'HIAJCX01', phase, 1000, 1000, 42, uid, 1,
                             *map(len, fields)) + b''.join(fields))
        result = subprocess.run([prepare], input=frame, env={'PATH': ''}, capture_output=True, timeout=5)
        observed = result.returncode, result.stdout, result.stderr
        if phase == 0 and observed == (2, b'', b''):
            return False
        if observed != (0, struct.pack('<8sQ', b'HIAJCY01', decision), b''):
            raise ValueError('installed HIA cancellation authority does not preserve frozen process identity')
    return True


def _worker_prepare_has_supervision_loop(prepare):
    # Timeout arms TERM, an existing drain keeps its budget, and the last
    # reader's expiry permits one group KILL before final completion.
    for index, (stage, facts, decision) in enumerate(((0, 8, 9), (0, 21, 2),
                                                      (1, 11, 2), (2, 104, 7), (2, 5, 4))):
        frame = struct.pack('<8s2Q', b'HIAJLQ01', stage, facts)
        result = subprocess.run([prepare], input=frame, env={'PATH': ''}, capture_output=True, timeout=5)
        observed = result.returncode, result.stdout, result.stderr
        if index == 0 and observed == (2, b'', b''):
            return False
        if observed != (0, struct.pack('<8sQ', b'HIAJLO01', decision), b''):
            raise ValueError('installed HIA supervision loop changed the original timeout or drain boundary')
    return True


def _request_classifier_has_resource_uri(classifier):
    uri = rb'"hia:\/\/artifact\/controller-\u0072ead"'
    request_id = rb'"session\u0031"'
    params = b'{"uri":' + uri + b'}'
    frame = b'{"jsonrpc":"2.0","method":"resources/read","id":' + request_id + b',"params":' + params + b'}'
    with _sealed_frame(frame) as source:
        run = subprocess.run([classifier], stdin=source, capture_output=True, timeout=5, env={'PATH': ''})
    if run.returncode or run.stderr or len(run.stdout) != 96:
        raise ValueError('invalid installed HIA MCP resource request probe')
    fields = struct.unpack('<Q8s10Q', run.stdout)
    if fields[:4] != (88, b'HIAMCP01', 8, 4) or fields[8] or fields[11]:
        raise ValueError('installed HIA MCP request classifier cannot identify the resource route')
    for start, size, expected in ((fields[4], fields[5], request_id), (fields[6], fields[7], params)):
        if frame[start:start + size] != expected:
            raise ValueError('installed HIA MCP request classifier changed the request identity')
    if fields[9:11] == (0, 0):
        return False
    if frame[fields[9]:fields[9] + fields[10]] != uri:
        raise ValueError('installed HIA MCP request classifier changed the resource URI')
    return True


def _verify_native_job_owner(supervisor, prepare, scratch):
    """Require an actual native child, synchronized logs and a bound witness."""
    from contextlib import ExitStack
    import fcntl
    import os
    import struct
    import tempfile
    import time

    executable = prepare.read_bytes()
    sample = b'native-job-owner-admission-probe'
    reference = subprocess.run([prepare], input=sample, env={}, capture_output=True, timeout=5)
    if reference.returncode < 0:
        raise ValueError('native owner reference workload failed before admission')
    with ExitStack() as stack:
        folder = Path(stack.enter_context(tempfile.TemporaryDirectory(dir=scratch, prefix='job-owner-')))
        directory = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        stack.callback(os.close, directory)
        def sealed(name, raw, mode=0o400):
            fd = os.memfd_create(name, os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
            stack.callback(os.close, fd)
            offset = 0
            while offset < len(raw):
                size = os.write(fd, raw[offset:])
                if size <= 0:
                    raise OSError('native owner probe input write made no progress')
                offset += size
            os.fchmod(fd, mode)
            fcntl.fcntl(fd, getattr(fcntl, 'F_ADD_SEALS', 1033), 15)
            os.lseek(fd, 0, os.SEEK_SET)
            return fd
        def output(name):
            fd = os.open(folder/name, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC, 0o600)
            stack.callback(os.close, fd)
            return fd
        workload = sealed('native-owner-workload', executable, 0o500)
        source = sealed('native-owner-input', sample)
        stdout, stderr, receipt = [output(name) for name in ('stdout.log','stderr.log','native-exit.bin')]
        job_id, nonce, argv = b'native-owner-admission', b'5'*32, b'hia-worker-prepare'
        frame = struct.pack('<8s15Q', b'HIAJOB01', 0, time.monotonic_ns()+3_000_000_000,
                            workload, source, stdout, stderr, directory, receipt, 1, 0,
                            1 << 20, 1 << 20, 100_000_000, 0, 0)
        frame += struct.pack('<QQ32sQ32s', directory, len(job_id), nonce, 0, bytes(32)) + job_id
        frame += struct.pack('<Q', len(argv)) + argv + b'\0'
        request = sealed('native-owner-request', frame)
        observed = subprocess.run([supervisor], stdin=request, env={}, capture_output=True,
                                  pass_fds=(workload,source,stdout,stderr,directory,receipt), timeout=5)
        if observed.returncode != reference.returncode or observed.stdout or observed.stderr:
            raise ValueError('native job owner did not preserve the reference workload terminal')
        encoded = (folder/'exit.json').read_bytes()
        terminal = json.loads(encoded)
        witness = json.loads((folder/'exit.witness.json').read_bytes())
        owner = json.loads((folder/'started.json').read_bytes())
        child = json.loads((folder/'child.json').read_bytes())
        expected = {'exit_sha256':sha256(encoded).hexdigest(), 'job_id':job_id.decode(),
                    'launch_nonce':nonce.decode(), 'terminal_publication_protocol':1}
        if (witness != expected or terminal['exit_code'] != reference.returncode or
                not terminal['output_complete'] or not terminal['output_durable'] or
                (folder/'owner-intent.json').read_bytes() != (folder/'started.json').read_bytes() or
                owner['job_id'] != job_id.decode() or owner['launch_nonce'] != nonce.decode() or
                child['pid'] <= 1 or child['pid'] == owner['supervisor_pid'] or
                os.pread(stdout, 1 << 20, 0) != reference.stdout or
                os.pread(stderr, 1 << 20, 0) != reference.stderr or
                len(os.pread(receipt, 129, 0)) != 128):
            raise ValueError('native job owner did not publish its exact durable observation')
        if prepare.read_bytes() != executable:
            raise ValueError('native owner reference workload changed during admission')


def _install_controller(output, scratch, release, installer):
    # The earlier verified packages without a complete controller keep their
    # original Worker-only contract. Never create a partially bound controller.
    files = [release / name for name in CONTROLLER_FILES]
    builder = release / 'hia-directory-package-build'
    if not all(path.is_file() for path in (*files, builder)):
        return
    receipt_writer = release / CONTROLLER_JOB_RECEIPT
    terminal_receipt = release / 'hia-agent-job-terminal-receipt'
    schema = 'hepta.hia.mcp.controller.v1'
    if receipt_writer.is_file():
        files.append(receipt_writer)
        if _worker_prepare_has_terminal_witness(release / 'hia-worker-prepare'):
            schema = 'hepta.hia.mcp.controller.v3'
        else:
            schema = 'hepta.hia.mcp.controller.v2'
    if terminal_receipt.is_file():
        if schema != 'hepta.hia.mcp.controller.v3':
            raise ValueError('native terminal receipt requires the pinned witness controller')
        files.append(terminal_receipt)
        schema = 'hepta.hia.mcp.controller.v4'
        if _worker_prepare_has_live_owner_binding(release / 'hia-worker-prepare'):
            schema = 'hepta.hia.mcp.controller.v5'
            if _worker_prepare_has_witness_publisher(release / 'hia-worker-prepare'):
                _verify_terminal_publisher(receipt_writer, scratch)
                schema = 'hepta.hia.mcp.controller.v6'
                if _worker_prepare_has_supervisor_outcome(release / 'hia-worker-prepare'):
                    schema = 'hepta.hia.mcp.controller.v7'
                    if _job_writer_has_owner_publication(receipt_writer, scratch):
                        schema = 'hepta.hia.mcp.controller.v8'
                        if _worker_prepare_has_workdir_authority(release / 'hia-worker-prepare'):
                            schema = 'hepta.hia.mcp.controller.v9'
    if schema == 'hepta.hia.mcp.controller.v9':
        if _worker_prepare_has_cancel_authority(release / 'hia-worker-prepare'):
            schema = 'hepta.hia.mcp.controller.v10'
    if schema == 'hepta.hia.mcp.controller.v10':
        if _worker_prepare_has_supervision_loop(release / 'hia-worker-prepare'):
            schema = 'hepta.hia.mcp.controller.v11'
    if schema == 'hepta.hia.mcp.controller.v11' and _job_writer_has_cancellation(receipt_writer, scratch):
        schema = 'hepta.hia.mcp.controller.v12'
    if schema == 'hepta.hia.mcp.controller.v12' and _request_classifier_has_resource_uri(release / 'hia-agent-mcp-request'):
        schema = 'hepta.hia.mcp.controller.v13'
    if schema == 'hepta.hia.mcp.controller.v13' and _job_writer_has_group_authority(receipt_writer, scratch):
        schema = 'hepta.hia.mcp.controller.v14'
    if schema == 'hepta.hia.mcp.controller.v14' and _job_writer_has_child_publication(receipt_writer, scratch):
        schema = 'hepta.hia.mcp.controller.v15'
    if schema == 'hepta.hia.mcp.controller.v15' and _job_writer_has_original_wait(receipt_writer):
        schema = 'hepta.hia.mcp.controller.v16'
    if schema == 'hepta.hia.mcp.controller.v16' and _job_writer_has_output_capture(receipt_writer):
        schema = 'hepta.hia.mcp.controller.v17'
    if schema == 'hepta.hia.mcp.controller.v17' and _job_writer_has_spawn_plan(receipt_writer):
        schema = 'hepta.hia.mcp.controller.v18'
    if schema == 'hepta.hia.mcp.controller.v18' and _job_writer_has_supervisor_identity(receipt_writer):
        schema = 'hepta.hia.mcp.controller.v19'
    if schema == 'hepta.hia.mcp.controller.v19' and _worker_prepare_has_owner_lock_admission(release / 'hia-worker-prepare'):
        schema = 'hepta.hia.mcp.controller.v20'
    if schema == 'hepta.hia.mcp.controller.v20' and _worker_prepare_has_owner_record(release / 'hia-worker-prepare'):
        schema = 'hepta.hia.mcp.controller.v21'
    if schema == 'hepta.hia.mcp.controller.v21' and _job_writer_has_owner_file_lock(receipt_writer, scratch):
        schema = 'hepta.hia.mcp.controller.v22'
    if schema == 'hepta.hia.mcp.controller.v22' and _job_writer_has_owner_markers(receipt_writer, scratch):
        schema = 'hepta.hia.mcp.controller.v23'
    if schema == 'hepta.hia.mcp.controller.v23' and _job_writer_has_owner_custody(receipt_writer, scratch):
        schema = 'hepta.hia.mcp.controller.v24'
    native_job_owner = release / 'hia-job-supervisor'
    if native_job_owner.exists():
        if schema != 'hepta.hia.mcp.controller.v24':
            raise ValueError('native job owner requires the complete bound controller')
        _verify_native_job_owner(native_job_owner, release / 'hia-worker-prepare', scratch)
        files.append(native_job_owner)
        schema = 'hepta.hia.mcp.controller.v25'
    native_job_roles = ('hia-job-entry', 'hia-job-submit', 'hia-job-observation', 'hia-job-cancel', 'hia-job-launch')
    native_job_paths = tuple(release / name for name in native_job_roles)
    if any(path.exists() for path in native_job_paths):
        if schema != 'hepta.hia.mcp.controller.v25' or not all(path.is_file() for path in native_job_paths):
            raise ValueError('native job transport requires every v26 controller role')
        limits = (2097152, 4194304, 2097152, 1048576, 1048576)
        for path, limit in zip(native_job_paths, limits):
            if path.is_symlink() or not 64 <= path.stat().st_size <= limit:
                raise ValueError('native job transport role extent is outside its contract: ' + path.name)
            with path.open('rb') as stream:
                if stream.read(8) != b'\x7fELF\x02\x01\x01\x00':
                    raise ValueError('native job transport role is not a supported ELF: ' + path.name)
        files.extend(native_job_paths)
        schema = 'hepta.hia.mcp.controller.v26'
    stage = scratch / 'controller-stage'
    stage.mkdir(mode=0o700)
    pins = {}
    for source in files:
        dest = _copy_runtime_file(source, stage / source.name)
        if source.name.startswith('hia-'):
            dest.chmod(0o500)
        pins[source.name] = sha256(dest.read_bytes()).hexdigest()
    manifest = stage / CONTROLLER_MANIFEST
    with manifest.open('x') as stream:
        json.dump({'schema':schema, 'files':pins}, stream,
                  sort_keys=True, separators=(',', ':'))
        stream.write('\n')
    manifest.chmod(0o400)
    environment = {'PATH': ''}
    package = subprocess.run([builder, stage], env=environment, check=True,
                             capture_output=True, timeout=60)
    digest = package.stderr.decode('ascii').strip()
    if not authority._digest(digest):
        raise ValueError('HIA controller packer did not publish an exact package digest')
    depot = output / 'controller'
    depot.mkdir(mode=0o700)
    for action in ('install', 'verify'):
        result = subprocess.run([installer, action, depot, digest], input=package.stdout,
                                env=environment, check=True, capture_output=True, timeout=60)
        receipt = json.loads(result.stdout)
        if receipt['sha256'] != digest or receipt['files'] != len(files) + 1:
            raise ValueError('HIA controller package receipt differs from its fixed role inventory')
    if (depot / digest / CONTROLLER_MANIFEST).read_bytes() != manifest.read_bytes():
        raise ValueError('installed HIA controller manifest differs from its verified role pins')


def build_packaged_stdio_roles(output, compiler, cold_report, kinds, *, images=None):
    """Rebuild the named packaged Worker programs using their checked-in HIA sources."""
    output.mkdir(mode=0o700)
    images = dict(images or {})
    by_source = {symbol: candidate for candidate, (symbol, _protocol) in CANDIDATES.items()}
    owners = {kind: by_source[AGENT_STDIO_ROLES[kind][0]] for kind in kinds}
    missing = sorted(set(owners.values()) - images.keys())
    # Bound each compiler invocation without limiting the release inventory.
    for start in range(0, len(missing), 16):
        group = missing[start:start + 16]
        images.update(build_helper_batch(output / f'images-{start}', compiler, cold_report, candidates=group))
    for kind, candidate in owners.items():
        yield kind, build_agent_stdio(output / kind, compiler, cold_report, images[candidate], kind=kind)


def build(output, compiler, cold_report, package, package_sha256, *, readonly_artifact_roots=()):
    if not authority._digest(package_sha256):
        raise ValueError('an exact Store release SHA-256 is required')
    output = Path(output).absolute()
    output.mkdir(mode=0o700)
    depot = output / 'store'
    depot.mkdir(mode=0o700)
    release = depot / package_sha256
    cold_bytes = Path(cold_report).read_bytes()
    admit_cold_build(Path(compiler).read_bytes(), cold_bytes)
    with release_compiler_calls(cold_bytes), TemporaryDirectory(prefix='hia-worker-release-tools-', dir=output.parent) as temp:
        scratch = Path(temp)
        installer = build_installer(scratch / 'installer', compiler, cold_report)
        for action in ('install', 'verify'):
            with Path(package).open('rb') as source:
                subprocess.run([installer, action, depot, package_sha256], stdin=source,
                               env={'PATH': ''}, check=True, capture_output=True, timeout=60)
        contract = 'HIA_SELFHOST_CORE_SUPPORT.json'
        if (release / contract).read_bytes() != _source_resource_path('docs/' + contract).read_bytes():
            raise ValueError('Store release source contract differs from the worker build')
        _install_controller(output, scratch, release, installer)
        batched = build_helper_batch(scratch / 'generic-helpers', compiler, cold_report,
                                     candidates=tuple(candidate for candidate in ADDITIONAL_HELPERS
                                                      if candidate not in HELPER_BUILDERS))
        helpers = []
        for candidate in (*INSTALLED_HELPERS, *ADDITIONAL_HELPERS,
                          *(kind for _, kind in EXTENDED_INSTALLED_HELPERS)):
            if candidate in CURRENT_INSTALLED_HELPERS:
                manifest = release / (candidate + '-manifest.json')
            else:
                builder = HELPER_BUILDERS.get(candidate)
                source = (batched[candidate] if builder is None
                          else builder(scratch / candidate, compiler, cold_report))
                manifest = _copy_image_manifest(source, output / candidate / 'manifest.json')
            selector = 'HEPTA_HIA_' + candidate.replace('-', '_').upper() + '_MANIFEST'
            helpers.append({'selector': selector, 'manifest_path': manifest.relative_to(output).as_posix(),
                            'manifest_sha256': sha256(manifest.read_bytes()).hexdigest()})
            kind = CATALOG_SCHEMA_ROLES.get(candidate)
            if kind is not None:
                packaged = release / ('hia-agent-' + kind)
                if packaged.is_file():
                    expected = build_agent_stdio(scratch / kind, compiler, cold_report, manifest, kind=kind)
                    if packaged.read_bytes() != expected.read_bytes():
                        raise ValueError(f'Store release {kind} differs from the cold-built catalog-bound schema')
        base = output / 'helpers.json'
        base.write_bytes((json.dumps({'schema': authority.SCHEMA, 'target': authority.TARGET,
            'abi': authority.ABI, 'helpers': helpers}, indent=2, sort_keys=True) + '\n').encode())
        base.chmod(0o400)
        report = _copy_report(build_report(scratch / 'report', compiler, cold_report), output / 'report')
        wrapped, _ = bind_worker_bundle(output / 'report.json', base, report, portable=True)
        schedulers = {}
        for kind in FAMILIES:
            source = build_scheduler(scratch / kind, compiler, cold_report, kind=kind, in_process=True)
            schedulers[kind] = _copy_scheduler(source, output / kind)
        scheduled, _ = bind_scheduling_bundle(output / 'schedulers.json', wrapped, schedulers, portable=True)
        from tools.build_hia_artifact_page_worker import stage_installed as stage_page
        scheduled = stage_page(output, scratch, release, compiler, cold_report, scheduled)
        from tools.build_hia_core_companion_worker import stage_installed as stage_core
        scheduled = stage_core(output, scratch, release, compiler, cold_report, scheduled)
        reference = _copy_runtime_file(
            build_reference_executable(scratch / 'reference-cli', compiler, cold_report),
            output / 'reference' / 'hia-reference-wire')
        reference.chmod(0o500)
        owned_reference = _copy_runtime_file(
            build_owned_reference_executable(scratch / 'owned-reference-cli', compiler, cold_report),
            output / 'reference' / 'hia-owned-reference-wire')
        owned_reference.chmod(0o500)
        for executable in (reference, owned_reference):
            packaged = release / executable.name
            if packaged.is_file() and packaged.read_bytes() != executable.read_bytes():
                raise ValueError(f'Store release {executable.name} differs from the cold-built reference executor')
        direct_call = _copy_runtime_file(
            build_direct_call(scratch / 'direct-call', compiler, cold_report),
            output / 'reference' / 'hia-direct-call')
        direct_call.chmod(0o500)
        read_page = _copy_runtime_file(
            build_agent_stdio(scratch / 'read-page', compiler, cold_report,
                              output / 'agent-read-page' / 'manifest.json'),
            output / 'agent-read-page' / 'hia-agent-read-page')
        read_page.chmod(0o500)
        journal = _copy_runtime_file(
            build_agent_stdio(scratch / 'journal-stdio', compiler, cold_report,
                              output / 'agent-journal' / 'manifest.json', kind='journal'),
            output / 'agent-journal' / 'hia-agent-journal')
        journal.chmod(0o500)
        packaged_journal = release / journal.name
        if packaged_journal.is_file() and packaged_journal.read_bytes() != journal.read_bytes():
            raise ValueError('Store release Journal differs from the cold-built catalog-bound Journal')
        store_unique = _copy_runtime_file(
            build_agent_stdio(scratch / 'store-unique', compiler, cold_report,
                              output / 'agent-store-transport' / 'manifest.json', kind='store-unique'),
            output / 'agent-store-transport' / 'hia-agent-store-unique')
        store_unique.chmod(0o500)
        worker_data = (release / 'hia-worker-data').is_file()
        cost_role = release / 'hia-agent-journal-cost'
        journal_cost = cost_role if cost_role.is_file() else None
        packaged_roles = {kind: release / ('hia-agent-' + kind) for kind in AGENT_STDIO_ROLES
                          if (release / ('hia-agent-' + kind)).is_file()}
        for kind, expected in build_packaged_stdio_roles(scratch / 'packaged-stdio', compiler, cold_report,
                                                         packaged_roles, images=batched):
            if packaged_roles[kind].read_bytes() != expected.read_bytes():
                raise ValueError(f'Store release {kind} differs from the cold-built HIA role')
        budget_observation = release / 'hia-evaluate-budget-observation'
        if budget_observation.is_file():
            expected = build_evaluate_budget_observation(scratch / 'evaluate-budget-observation', compiler, cold_report)
            if budget_observation.read_bytes() != expected.read_bytes():
                raise ValueError('Store release Evaluate budget observation differs from its cold-built HIA role')
        run_plan = release / 'hia-evaluate-run-plan'
        if run_plan.is_file():
            expected = build_evaluate_run_plan(scratch / 'evaluate-run-plan', compiler, cold_report)
            if run_plan.read_bytes() != expected.read_bytes():
                raise ValueError('Store release Evaluate run plan differs from the cold-built HIA role')
        publication = release / 'hia-evaluate-publication'
        if publication.is_file():
            expected = build_evaluate_publication(scratch / 'evaluate-publication', compiler, cold_report)
            if publication.read_bytes() != expected.read_bytes():
                raise ValueError('Store release Evaluate publication differs from its cold-built HIA role')
        budget_store = release / 'hia-evaluate-budget-store'
        if budget_store.is_file():
            expected = build_evaluate_budget_store(scratch / 'evaluate-budget-store', compiler, cold_report)
            if budget_store.read_bytes() != expected.read_bytes():
                raise ValueError('Store release Evaluate budget command differs from its cold-built HIA role')
        budget_session = release / 'hia-execution-budget-session'
        if budget_session.is_file():
            expected = build_execution_budget_session(scratch / 'execution-budget-session', compiler, cold_report)
            if budget_session.read_bytes() != expected.read_bytes():
                raise ValueError('Store release execution budget session differs from its cold-built HIA role')
        projector = release / 'hia-evaluate-projector'
        if projector.is_file():
            expected = build_evaluate_projector(scratch / 'evaluate-projector', compiler, cold_report)
            if projector.read_bytes() != expected.read_bytes():
                raise ValueError('Store release Evaluate projector differs from the cold-built HIA role')
        paired = release / 'hia-evaluate-paired-batch'
        if paired.is_file():
            expected = build_evaluate_paired_batch(scratch / 'evaluate-paired-batch', compiler, cold_report)
            if paired.read_bytes() != expected.read_bytes():
                raise ValueError('Store release Evaluate paired batch differs from the cold-built HIA role')
        reference_batch = release / 'hia-evaluate-reference-batch'
        if reference_batch.is_file():
            expected = build_evaluate_reference_batch(scratch / 'evaluate-reference-batch', compiler, cold_report)
            if reference_batch.read_bytes() != expected.read_bytes():
                raise ValueError('Store release Evaluate reference batch differs from the cold-built HIA role')
        reference_report = release / 'hia-evaluate-reference-report'
        if reference_report.is_file():
            expected = build_evaluate_reference_report(scratch / 'evaluate-reference-report', compiler, cold_report)
            if reference_report.read_bytes() != expected.read_bytes():
                raise ValueError('Store release Evaluate public reference report differs from the cold-built HIA role')
        native_report = release / 'hia-evaluate-native-report'
        if native_report.is_file():
            expected = build_evaluate_native_report(scratch / 'evaluate-native-report', compiler, cold_report)
            if native_report.read_bytes() != expected.read_bytes():
                raise ValueError('Store release Evaluate native execution report differs from the cold-built HIA role')
        cost_ledger = release / 'hia-evaluate-cost-ledger'
        if cost_ledger.is_file():
            expected = build_evaluate_cost_ledger(scratch / 'evaluate-cost-ledger', compiler, cold_report)
            if cost_ledger.read_bytes() != expected.read_bytes():
                raise ValueError('Store release Evaluate cost ledger differs from the cold-built HIA role')
        measurements = release / 'hia-evaluate-measurements'
        if measurements.is_file():
            expected = build_evaluate_measurements(scratch / 'evaluate-measurements', compiler, cold_report)
            if measurements.read_bytes() != expected.read_bytes():
                raise ValueError('Store release Evaluate measurement document differs from the cold-built HIA role')
        report_flow = release / 'hia-evaluate-report-flow'
        if report_flow.is_file():
            expected = build_evaluate_report_flow(scratch / 'evaluate-report-flow', compiler, cold_report)
            if report_flow.read_bytes() != expected.read_bytes():
                raise ValueError('Store release Evaluate paid report continuation differs from the cold-built HIA role')
        cost_ledger_flow = release / 'hia-evaluate-cost-ledger-flow'
        if cost_ledger_flow.is_file():
            expected = build_evaluate_cost_ledger_flow(scratch / 'evaluate-cost-ledger-flow', compiler, cold_report)
            if cost_ledger_flow.read_bytes() != expected.read_bytes():
                raise ValueError('Store release Evaluate paid cost ledger continuation differs from the cold-built HIA role')
        settlement = release / 'hia-evaluate-settlement'
        if settlement.is_file():
            expected = build_evaluate_settlement(scratch / 'evaluate-settlement', compiler, cold_report)
            if settlement.read_bytes() != expected.read_bytes():
                raise ValueError('Store release Evaluate settlement differs from the cold-built HIA role')
        profile = output / 'worker.json'
        for kind in ('evaluate-replay', 'evaluate-intake'):
            launcher = release / f'hia-agent-{kind}-launcher'
            carrier = release / f'hia-agent-{kind}-worker-carrier'
            if launcher.is_file() != carrier.is_file():
                raise ValueError(f'Store release {kind} requires its launcher and carrier together')
            if carrier.is_file():
                expected = build_worker_flow(scratch / (kind + '-carrier'), compiler, cold_report, kind=kind)
                if carrier.read_bytes() != expected.read_bytes():
                    raise ValueError(f'Store release {kind} carrier differs from the cold-built HIA role')
        pin = bind_worker_store(profile, scheduled, release, candidate_import=True, portable=True,
                                reference_executable=reference, owned_reference_executable=owned_reference,
                                direct_call_executable=direct_call, direct_call_protocol=5,
                                read_page_executable=read_page, initialize_fresh=True,
                                journal_executable=journal, store_unique_executable=store_unique,
                                standalone_worker_data=worker_data, journal_cost_executable=journal_cost,
                                standalone_evaluate_case='worker-evaluate-case' in packaged_roles,
                                standalone_evaluate_request='worker-evaluate-request' in packaged_roles,
                                standalone_evaluate_authority='worker-evaluate-request' in packaged_roles)
        profile.chmod(0o400)
        release_launchers = {}
        binders = {
            'read': bind_read_release,
            'readonly': partial(bind_readonly_release, artifact_roots=readonly_artifact_roots),
            'native': partial(bind_readonly_release, artifact_roots=readonly_artifact_roots, kind='native'),
            'evaluate-replay': partial(bind_readonly_release, artifact_roots=readonly_artifact_roots,
                                       kind='evaluate-replay'),
            'evaluate-intake': partial(bind_readonly_release, artifact_roots=readonly_artifact_roots,
                                       kind='evaluate-intake'),
            'evaluate-full': partial(bind_readonly_release, artifact_roots=readonly_artifact_roots,
                                     kind='evaluate-full'),
        }
        for kind in binders:
            launcher = release / ('hia-agent-' + kind + '-launcher')
            if launcher.is_file():
                expected = build_read_launcher(scratch / (kind + '-launcher'), compiler, cold_report, kind=kind)
                release_launchers[kind] = (launcher, expected)
        with authority.native_helpers_scope(str(profile), pin) as binding:
            for kind, (launcher, expected) in release_launchers.items():
                capsule = output / (kind + '-worker-capsule.bin')
                capsule_pin = binders[kind](capsule, release, expected, pin)
                manifest = output / (kind + '-worker.json')
                with manifest.open('x') as stream:
                    manifest.chmod(0o400)
                    json.dump({
                        'schema': 'hepta.hia.' + kind + '-worker.v1',
                        'launcher': launcher.relative_to(output).as_posix(),
                        'launcher_sha256': sha256(expected.read_bytes()).hexdigest(),
                        'release': release.relative_to(output).as_posix(),
                        'capsule': capsule.name,
                        'capsule_sha256': capsule_pin,
                    }, stream, sort_keys=True, separators=(',', ':'))
                    stream.write('\n')
            if 'evaluate-full' in release_launchers:
                from hepta.hia_agent_contract import installation_manifest
                from tools.build_hia_installed_worker_entry import build as build_public_entry
                _, expected = release_launchers['evaluate-full']
                public_capsule = output / 'evaluate-full-worker-capsule.bin'
                build_public_entry(output / 'hia-agent-worker', scratch / 'installed-public-entry', compiler,
                    cold_report, profile=profile, release=release, capsule=public_capsule,
                    capsule_pin=sha256(public_capsule.read_bytes()).hexdigest(), expected_launcher=expected,
                    identities=installation_manifest(), artifact_roots=readonly_artifact_roots)
            binding.check()
    return profile, pin


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('output', 'compiler', 'cold-report', 'package'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--package-sha256', required=True)
    parser.add_argument('--readonly-artifact-root', '--artifact-root', action='append', type=Path, default=[])
    parser.add_argument('--runtime-config', type=Path,
                        help='existing MCP runtime configuration to bind as runtime-config.json in the new installation')
    args = parser.parse_args()
    if args.runtime_config is not None:
        from tools.bind_hia_installed_worker_provider import read_runtime, artifact_roots
        configured = artifact_roots(read_runtime(args.runtime_config))
        if args.readonly_artifact_root and tuple(args.readonly_artifact_root)!=configured:
            parser.error('requested artifact roots differ from the existing runtime configuration')
        args.readonly_artifact_root = configured
    profile, pin = build(args.output, args.compiler, args.cold_report, args.package, args.package_sha256,
                         readonly_artifact_roots=args.readonly_artifact_root)
    result = {'native_helpers_manifest': str(profile), 'native_helpers_sha256': pin,
              'package_sha256': args.package_sha256, 'production_activated': False}
    executable = profile.parent / 'hia-agent-worker'
    if executable.is_file():
        result.update(python_executable=str(executable),
                      native_worker_executable_sha256=sha256(executable.read_bytes()).hexdigest())
    if args.runtime_config is not None:
        from tools.bind_hia_installed_worker_provider import bind
        config = bind(profile.parent,args.runtime_config,profile.parent/'runtime-config.json')
        result['runtime_config'] = str(config)
    for kind in ('read', 'readonly', 'native', 'evaluate-replay', 'evaluate-intake', 'evaluate-full'):
        manifest = profile.parent / (kind + '-worker.json')
        if manifest.is_file():
            label = kind.replace('-', '_')
            result[f'native_{label}_worker_manifest'] = str(manifest)
            result[f'native_{label}_worker_sha256'] = sha256(manifest.read_bytes()).hexdigest()
    controller = list(profile.parent.glob('controller/*/' + CONTROLLER_MANIFEST))
    if controller:
        manifest, = controller
        result.update(hia_controller_manifest=str(manifest),
                      hia_controller_sha256=sha256(manifest.read_bytes()).hexdigest())
    print(json.dumps(result))


if __name__ == '__main__':
    main()
