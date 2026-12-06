"""Bounded native invocation for the explicitly separate four-MiB profile.

The child is a standard-library loader. This caller retains every actual
request, output, stderr and failure, and never retries an invocation.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import time

from hepta.hia_program_selfhost import _read
from tools.hia_aarch64_host_child import IMAGE_BYTES, WORKSPACE_BYTES, profile_value

CHILD = Path(__file__).with_name('hia_aarch64_host_child.py')


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def digest(raw):
    return sha256(raw).hexdigest()


def write(path, raw):
    with path.open('xb') as stream:
        stream.write(raw)


def invoke(directory, label, image, source, *, pack=False,
           capacity=IMAGE_BYTES, workspace_size=WORKSPACE_BYTES, workspace_fill=0):
    if not re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}', label):
        raise ValueError('private invocation label required')
    if type(source) is not bytes or type(pack) is not bool:
        raise ValueError('exact native input bytes and transport required')
    directory, image = Path(directory), Path(image)
    image_before = _read(image, IMAGE_BYTES)
    child_before = _read(CHILD, 1 << 20)
    source_path = directory / (label + '.input.bin')
    output_path = directory / (label + '.output.bin')
    request_path = directory / (label + '.request.json')
    write(source_path, source)
    request = {'profile': profile_value(), 'format': 'flat-x86-64',
               'transport': 'aarch64-host-pack-4m-v1' if pack else 'aarch64-host-compile-4m-v1',
               'image': str(image.absolute()), 'image_sha256': digest(image_before.raw),
               'source': str(source_path.absolute()), 'source_sha256': digest(source),
               'output': str(output_path.absolute()), 'capacity': capacity,
               'workspace_size': workspace_size, 'workspace_fill': workspace_fill}
    request_raw = canonical(request)
    write(request_path, request_raw)
    began = time.monotonic_ns()
    argv = [sys.executable, '-I', '-S', '-B', str(CHILD), str(request_path.absolute())]
    try:
        process = subprocess.run(argv, cwd=directory, capture_output=True, timeout=20)
    except subprocess.TimeoutExpired as error:
        stdout, stderr = error.stdout or b'', error.stderr or b''
        result = {'status': 'timeout', 'wall_limit_seconds': 20}
    else:
        stdout, stderr = process.stdout, process.stderr
        if process.returncode:
            result = {'status': 'child_failed', 'returncode': process.returncode,
                      'stderr': stderr[-4096:].decode(errors='replace')}
        else:
            try:
                result = json.loads(stdout)
            except (ValueError, UnicodeError) as error:
                result = {'status': 'invalid_child_receipt', 'error': repr(error)}
            if type(result) is not dict:
                result = {'status': 'invalid_child_receipt', 'error': 'object receipt required'}
    write(directory / (label + '.stdout.log'), stdout)
    write(directory / (label + '.stderr.log'), stderr)
    result.update(case=label, input_sha256=digest(source), input_bytes=len(source),
                  artifact_sha256=digest(image_before.raw), format='flat-x86-64',
                  runner_sha256=digest(child_before.raw), argv=argv,
                  wall_elapsed_ns=time.monotonic_ns() - began,
                  request_sha256=digest(request_raw), automatic_retries=0)
    unchanged = (_read(CHILD, 1 << 20) == child_before
                 and _read(image, IMAGE_BYTES) == image_before
                 and _read(source_path, 4 << 20).raw == source
                 and _read(request_path, 1 << 20).raw == request_raw)
    result['invocation_inputs_unchanged'] = unchanged
    if not unchanged:
        result['status'] = 'input_changed'
    output = _read(output_path, IMAGE_BYTES).raw if output_path.exists() else b''
    write(directory / (label + '.receipt.json'), canonical(result))
    return result, output


def checked_output(result, output, *, image, source, capacity=IMAGE_BYTES, pack=False):
    size = result.get('core_u32')
    limits = result.get('limits')
    expected_limits = {'cpu_seconds': 10, 'address_bytes': 256 << 20,
                       'core_dumpable': False, 'stack_bytes': 8 << 20,
                       'output_capacity': capacity, 'workspace_bytes': WORKSPACE_BYTES}
    expected_transport = 'aarch64-host-pack-4m-v1' if pack else 'aarch64-host-compile-4m-v1'
    if (result.get('status') != 'returned' or result.get('invocation_inputs_unchanged') is not True
            or canonical(result.get('profile')) != canonical(profile_value())
            or result.get('transport') != expected_transport
            or result.get('format') != 'flat-x86-64'
            or type(result.get('abi_status')) is not int or result['abi_status'] != 0
            or type(size) is not int or not 0 < size <= capacity
            or type(result.get('result_u64')) is not int or result['result_u64'] != size
            or result.get('return_encoding') != 'zero-extended-u32'
            or result.get('source_unchanged') is not True
            or result.get('forbidden_compiler_modules_loaded') != []
            or result.get('image_sha256') != digest(image)
            or result.get('artifact_sha256') != digest(image)
            or result.get('source_sha256') != digest(source)
            or result.get('input_sha256') != digest(source)
            or type(result.get('input_bytes')) is not int or result['input_bytes'] != len(source)
            or type(output) is not bytes or len(output) != capacity
            or result.get('output_sha256') != digest(output)
            or type(limits) is not dict or canonical(limits) != canonical(expected_limits)):
        raise ValueError({'native_profile_output_rejected': result})
    return output[:size]
