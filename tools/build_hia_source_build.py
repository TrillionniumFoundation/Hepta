"""Bootstrap a standalone HIA assembly source builder from a cold compiler.

This Python command is an explicit bootstrap/custody boundary. Its resulting
ELF owns bundle admission, compilation and self-repacking without Python, libc,
an assembler, a filesystem lookup or another executable at runtime.
"""
from __future__ import annotations

import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.generate_hia_source_build import BUNDLE_MAGIC, PACK_MAGIC, ROLE_NAMES, LAYOUT
from tools.qualify_hia_selfhost import compile_stage, invoke
from tools.hia_selfhost_contract import PROFILE
from tools.qualify_hia_selfhost_cli import inspect_executable

SOURCES = (
    'examples/hia_bootstrap/source_build_policy.hepta',
    'examples/hia_bootstrap/selfhost.hepta',
    'examples/hia_bootstrap/source_build_packer.hepta',
    'tools/generate_hia_source_build.py',
    'tools/hia_source_build_syscalls.S',
    'tools/build_hia_source_build.py',
)


def _check_call_receipt(receipt, *, artifact, source, size):
    expected_artifact, expected_source = sha256(artifact).hexdigest(), sha256(source).hexdigest()
    if (receipt.get('status') != 'returned' or type(receipt.get('abi_status')) is not int or receipt['abi_status'] != 0
            or type(receipt.get('core_u32')) is not int or receipt['core_u32'] != size
            or receipt.get('artifact_sha256') != expected_artifact
            or receipt.get('image_sha256') != expected_artifact
            or receipt.get('input_sha256') != expected_source
            or receipt.get('source_sha256') != expected_source
            or type(receipt.get('input_bytes')) is not int or receipt['input_bytes'] != len(source)
            or receipt.get('source_unchanged') is not True
            or receipt.get('forbidden_compiler_modules_loaded') != []):
        raise ValueError('actual native call identity does not match captured inputs')


def _check_pack_output(receipt, output, *, artifact, source, capacity=1 << 20):
    """Bind an ordinary flat packer's complete return and captured output.

    A returned child can still report a nonzero ABI status or changed input.
    Its low-u32 output length and a parseable ELF do not establish success.
    ``artifact`` and ``source`` are the caller's snapshots taken before invoke,
    not values reconstructed from the returned receipt.
    """
    if (type(receipt) is not dict or type(output) is not bytes
            or type(artifact) is not bytes or type(source) is not bytes
            or type(capacity) is not int or not 0 < capacity <= 2 << 20):
        raise ValueError('native pack output transport differs')
    size = receipt.get('core_u32')
    if (type(size) is not int or not 0 < size <= len(output) <= capacity
            or type(receipt.get('result_u64')) is not int
            or receipt['result_u64'] != size
            or receipt.get('format') != 'flat-x86-64'
            or receipt.get('return_encoding') != 'zero-extended-u32'
            or receipt.get('output_sha256') != sha256(output).hexdigest()):
        raise ValueError('native pack return or output bytes differ')
    _check_call_receipt(receipt, artifact=artifact, source=source, size=size)
    return output[:size]


def _check_compile_receipt(receipt, *, compiler, source, produced):
    _check_call_receipt(receipt, artifact=compiler, source=source, size=len(produced))
    if (not 0 < len(produced) <= 1 << 20
            or type(receipt.get('produced_bytes')) is not int
            or receipt['produced_bytes'] != len(produced)
            or receipt.get('produced_sha256') != sha256(produced).hexdigest()):
        raise ValueError('native compile receipt does not bind actual produced bytes')


def _source_bundle(sources, *, names=ROLE_NAMES):
    """Bootstrap transport only; the native policy independently admits all bytes."""
    wire = bytearray(struct.pack('<3Q', BUNDLE_MAGIC, len(names), 0))
    for name, raw in zip(names, sources, strict=True):
        name = name.encode('ascii')
        wire += struct.pack('<3Q', len(name), 0o400, len(raw)) + name + raw
    return bytes(wire)


def _named_source_request(sources, *, tag=b'HIANAM01'):
    frame = bytearray(struct.pack('<8sQ', tag, len(sources)))
    for name, raw in sources.items():
        encoded = name.encode('ascii')
        frame.extend(struct.pack('<2Q', len(encoded), len(raw)))
        frame.extend(encoded)
        frame.extend(raw)
    return bytes(frame)


def _compiled_sources(raw, sources):
    """Read only the admitted source/image pairs from a successful native build."""
    expected = set(sources) | {name + '.bin' for name in sources}
    if (not 24 <= len(raw) <= 64 << 20
            or struct.unpack_from('<3Q', raw) != (BUNDLE_MAGIC, len(expected), 0)):
        raise ValueError('native batch output does not bind the requested inventory')
    cursor, members = 24, {}
    for _ in expected:
        if len(raw) - cursor < 24:
            raise ValueError('truncated native batch member')
        name_size, mode, size = struct.unpack_from('<3Q', raw, cursor)
        cursor += 24
        stop = cursor + name_size + size
        if not (1 <= name_size <= 127 and 0 < size <= 1 << 20
                and mode == 0o400 and stop <= len(raw)):
            raise ValueError('invalid native batch member extent')
        name = raw[cursor:cursor + name_size].decode('ascii')
        if name not in expected or name in members:
            raise ValueError('unexpected or duplicate native batch member')
        members[name] = raw[cursor + name_size:stop]
        cursor = stop
    if (cursor != len(raw) or set(members) != expected
            or any(members[name] != source for name, source in sources.items())):
        raise ValueError('native batch did not return the exact supplied sources')
    return {name: members[name + '.bin'] for name in sources}


def compile_source_batch(bootstrap, compiler, cold_report, sources, *, package_custody=None):
    """Build all selected source/image pairs in one sealed HIA process."""
    if not 1 <= len(sources) <= 128:
        raise ValueError('native batch source inventory exceeds the builder profile')
    _, executable = _build_captured(bootstrap, compiler, cold_report,
                                    package_custody=package_custody)
    run = _run_captured(executable, 'sources', _named_source_request(sources), bootstrap)
    if run.returncode or run.stderr:
        raise ValueError('HIA refused the complete native batch: ' + str(run.returncode))
    return _compiled_sources(run.stdout, sources)


def _run_captured(executable, operation, wire, directory, *, pass_fds=(), stdin=None, stdout=subprocess.PIPE, timeout=120):
    """Execute a sealed descriptor; a pathname swap cannot select other code."""
    fd = os.memfd_create('hia-source-build-bootstrap', os.MFD_ALLOW_SEALING)
    try:
        at = 0
        while at < len(executable):
            count = os.write(fd, executable[at:])
            if count <= 0:
                raise OSError('short native bootstrap image write')
            at += count
        fcntl.fcntl(fd, getattr(fcntl, 'F_ADD_SEALS', 1033), 15)
        if fcntl.fcntl(fd, getattr(fcntl, 'F_GET_SEALS', 1034)) & 15 != 15:
            raise ValueError('native bootstrap descriptor was not sealed')
        argv = ['/proc/self/fd/' + str(fd)]
        if isinstance(operation, tuple):
            argv.extend(operation)
        elif operation is not None:
            argv.append(operation)
        return subprocess.run(argv, input=wire, stdin=stdin,
                              stdout=stdout, stderr=subprocess.PIPE, env={'PATH': ''}, cwd=directory,
                              timeout=timeout, pass_fds=(fd, *pass_fds))
    finally:
        os.close(fd)


def _publish_captured(directory, executable, report, *, sourcekit=None):
    """Publish captured output bytes from retained anonymous descriptors.

    O_TMPFILE plus /proc/self/fd and an explicit destination dirfd makes Python
    issue linkat(AT_SYMLINK_FOLLOW). The input inode is selected by our retained
    descriptor, and the destination is created without replacement. Success
    metadata is written only after every requested inode and its bytes are
    verified. The optional keyword keeps existing executable-only callers valid.
    """
    if sourcekit is not None and (type(sourcekit) is not bytes or not 0 < len(sourcekit) <= 64 << 20):
        raise ValueError('captured sourcekit must contain bounded exact bytes')
    dfd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    fd = receipt_fd = sourcekit_fd = -1
    linked = sourcekit_linked = False
    directory_stat = os.fstat(dfd)
    def same_inode(left, right):
        return (left.st_dev, left.st_ino) == (right.st_dev, right.st_ino)
    def write_all(target, data):
        at = 0
        while at < len(data):
            count = os.write(target, data[at:])
            if count <= 0:
                raise OSError('short captured publication write')
            at += count
    def verify_current():
        image_stat = os.fstat(fd)
        named_stat = os.stat('hia-source-build', dir_fd=dfd, follow_symlinks=False)
        if (not same_inode(image_stat, named_stat) or not stat.S_ISREG(named_stat.st_mode)
                or image_stat.st_size != len(executable) or stat.S_IMODE(image_stat.st_mode) != 0o500
                or image_stat.st_nlink != 1
                or not same_inode(directory_stat, os.stat(directory, follow_symlinks=False))
                or os.pread(fd, len(executable) + 1, 0) != executable):
            raise ValueError('published executable descriptor or bytes changed')
        return image_stat
    def verify_sourcekit():
        kit_stat = os.fstat(sourcekit_fd)
        named_stat = os.stat('sourcekit.bin', dir_fd=dfd, follow_symlinks=False)
        if (not same_inode(kit_stat, named_stat) or not stat.S_ISREG(named_stat.st_mode)
                or kit_stat.st_size != len(sourcekit) or stat.S_IMODE(kit_stat.st_mode) != 0o400
                or kit_stat.st_nlink != 1
                or not same_inode(directory_stat, os.stat(directory, follow_symlinks=False))
                or os.pread(sourcekit_fd, len(sourcekit) + 1, 0) != sourcekit):
            raise ValueError('published sourcekit descriptor or bytes changed')
        return kit_stat
    def remove_owned(name, owned_fd):
        if owned_fd < 0:
            return
        try:
            current = os.stat(name, dir_fd=dfd, follow_symlinks=False)
            if same_inode(current, os.fstat(owned_fd)):
                os.unlink(name, dir_fd=dfd)
        except FileNotFoundError:
            pass
    try:
        fd = os.open('.', os.O_TMPFILE | os.O_RDWR | os.O_CLOEXEC, 0o600, dir_fd=dfd)
        write_all(fd, executable)
        os.fchmod(fd, 0o500)
        os.fsync(fd)
        if os.pread(fd, len(executable) + 1, 0) != executable or os.fstat(fd).st_nlink != 0:
            raise ValueError('anonymous publication inode differs from captured executable')
        if sourcekit is not None:
            sourcekit_fd = os.open('.', os.O_TMPFILE | os.O_RDWR | os.O_CLOEXEC, 0o600, dir_fd=dfd)
            write_all(sourcekit_fd, sourcekit)
            os.fchmod(sourcekit_fd, 0o400)
            os.fsync(sourcekit_fd)
            if (os.pread(sourcekit_fd, len(sourcekit) + 1, 0) != sourcekit
                    or os.fstat(sourcekit_fd).st_nlink != 0):
                raise ValueError('anonymous publication inode differs from captured sourcekit')
        os.link('/proc/self/fd/' + str(fd), 'hia-source-build',
                dst_dir_fd=dfd, follow_symlinks=True)
        linked = True
        if sourcekit is not None:
            os.link('/proc/self/fd/' + str(sourcekit_fd), 'sourcekit.bin',
                    dst_dir_fd=dfd, follow_symlinks=True)
            sourcekit_linked = True
        image_stat = verify_current()
        binding = {'device': image_stat.st_dev, 'inode': image_stat.st_ino,
                   'mode': stat.S_IMODE(image_stat.st_mode), 'size': image_stat.st_size,
                   'sha256': sha256(executable).hexdigest(),
                   'directory_device': directory_stat.st_dev, 'directory_inode': directory_stat.st_ino,
                   'source': 'O_TMPFILE retained descriptor', 'no_replace': True}
        recorded = {**report, 'publication': binding}
        if sourcekit is not None:
            kit_stat = verify_sourcekit()
            kit_binding = {'device': kit_stat.st_dev, 'inode': kit_stat.st_ino,
                           'mode': stat.S_IMODE(kit_stat.st_mode), 'size': kit_stat.st_size,
                           'sha256': sha256(sourcekit).hexdigest(),
                           'directory_device': directory_stat.st_dev, 'directory_inode': directory_stat.st_ino,
                           'source': 'O_TMPFILE retained descriptor', 'no_replace': True}
            recorded.update(sourcekit_path='sourcekit.bin', sourcekit_sha256=kit_binding['sha256'],
                            sourcekit_publication=kit_binding)
        serialized = (json.dumps(recorded, indent=2, sort_keys=True) + '\n').encode()
        receipt_fd = os.open('build.json', os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                             0o400, dir_fd=dfd)
        write_all(receipt_fd, serialized)
        os.fsync(receipt_fd)
        verify_current()
        if sourcekit is not None:
            verify_sourcekit()
        receipt_stat = os.fstat(receipt_fd)
        if (not same_inode(receipt_stat, os.stat('build.json', dir_fd=dfd, follow_symlinks=False))
                or receipt_stat.st_nlink != 1 or stat.S_IMODE(receipt_stat.st_mode) != 0o400
                or os.pread(receipt_fd, len(serialized) + 1, 0) != serialized):
            raise ValueError('published receipt descriptor or bytes changed')
        os.fsync(dfd)
        return binding
    except BaseException:
        remove_owned('build.json', receipt_fd)
        if sourcekit_linked:
            remove_owned('sourcekit.bin', sourcekit_fd)
        if linked:
            remove_owned('hia-source-build', fd)
        raise
    finally:
        if receipt_fd >= 0:
            os.close(receipt_fd)
        if sourcekit_fd >= 0:
            os.close(sourcekit_fd)
        if fd >= 0:
            os.close(fd)
        os.close(dfd)


def _rebuild_source_seed(bootstrap, wire, sources, images, directory):
    """Use the previous HIA executable to compile and pack each native generation."""
    previous = bootstrap
    prior_kit = None
    generations = []
    for generation in (1, 2):
        built = _run_captured(previous, 'build', wire, directory)
        if built.returncode or built.stderr:
            raise ValueError(f'native source-kit compilation failed in generation {generation}')
        if _compiled_sources(built.stdout, sources) != images:
            raise ValueError(f'native source-kit images differ from cold inputs in generation {generation}')
        if prior_kit is not None and built.stdout != prior_kit:
            raise ValueError('native source-kit bytes changed between generations')
        rebuilt = _run_captured(previous, 'pack', built.stdout, directory)
        if rebuilt.returncode or rebuilt.stderr or rebuilt.stdout != previous:
            raise ValueError(f'native self-repack did not reproduce generation {generation}')
        previous, prior_kit = rebuilt.stdout, built.stdout
        generations.append({'generation': generation, 'executable_sha256': sha256(previous).hexdigest(),
                            'sourcekit_sha256': sha256(prior_kit).hexdigest()})
    return previous, prior_kit, generations


def _build_captured(output: Path, compiler: Path, cold_report: Path, *, package_custody=None):
    compiler_bytes, cold_bytes = compiler.read_bytes(), cold_report.read_bytes()
    from tools.qualify_hia_selfhost import CAPACITY, release_compiler_calls
    source_bytes = {name: (ROOT / name).read_bytes() for name in SOURCES}
    admitted = admit_cold_build(compiler_bytes, cold_bytes)
    package_binding = None
    cold_inputs, component_custody, development_inputs = None, None, {}
    if package_custody is None:
        from tools.hia_native_cold_admission import SCHEMA, read_json
        if read_json(cold_bytes).get('schema') == SCHEMA:
            from tools.hia_cold_compiler import NATIVE_CUSTODY_INPUTS, read_cold_build_inputs
            cold_inputs = read_cold_build_inputs(cold_report)
            if (cold_inputs.compiler_bytes != compiler_bytes or cold_inputs.sources != admitted
                    or cold_inputs.report_bytes != cold_bytes):
                raise ValueError('source builder compiler or source differs from admitted cold inputs')
            development_inputs = {name: (ROOT / name).read_bytes()
                                  for name in NATIVE_CUSTODY_INPUTS}
            component_custody = cold_inputs.capture_custody(
                {**source_bytes, **development_inputs}, root=ROOT)
        elif any(admitted.get(name) != sha256(raw).hexdigest() for name, raw in source_bytes.items()):
            raise ValueError('source builder source missing from matching cold contract')
    else:
        from tools.hia_native_package_custody import verify_package_build_inputs
        package_binding = verify_package_build_inputs(
            package_custody, root=ROOT, compiler_bytes=compiler_bytes,
            cold_bytes=cold_bytes, sources=admitted, captured=source_bytes)
    if not 0 < len(compiler_bytes) <= 1 << 20:
        raise ValueError('compiler image exceeds the retained image limit')
    if any(len(source_bytes[name]) > CAPACITY for name in (SOURCES[0], SOURCES[2])):
        raise ValueError('source builder exceeds the cold compiler input bound')
    with release_compiler_calls(cold_bytes):
        output.mkdir(mode=0o700)
        # The actual compiler path passed to every child contains captured bytes.
        # Per-call receipts bind the bytes actually loaded, catching even a
        # temporary swap restored before the final pathname readback.
        pinned_compiler = output / 'captured-compiler.image.bin'
        pinned_compiler.write_bytes(compiler_bytes)
        pinned_compiler.chmod(0o400)
        images, receipts = {}, {}
        for label, name in (('policy', SOURCES[0]), ('packer', SOURCES[2])):
            path, receipt = compile_stage(output, label, pinned_compiler, source_bytes[name])
            raw = path.read_bytes()
            _check_compile_receipt(receipt, compiler=compiler_bytes, source=source_bytes[name], produced=raw)
            images[label] = (path, raw)
            receipts[label] = receipt
        policy, packer = images['policy'][1], images['packer'][1]
        frame = struct.pack('<4Q', PACK_MAGIC, len(policy), len(compiler_bytes), len(packer)) + policy + compiler_bytes + packer
        if len(frame) > CAPACITY:
            raise ValueError('bootstrap pack exceeds the cold observer input bound')
        receipt, packed = invoke(output, 'bootstrap-pack', images['packer'][0], frame)
    executable_bytes = _check_pack_output(receipt, packed, artifact=packer, source=frame)
    inspection = inspect_executable(executable_bytes)
    compiled = _run_captured(executable_bytes, 'compile', source_bytes[SOURCES[1]], output)
    if compiled.returncode or compiled.stderr or compiled.stdout != compiler_bytes:
        raise ValueError('installed raw-source compiler does not reproduce the qualified compiler image')
    wire = _source_bundle([source_bytes[name] for name in SOURCES[:3]])
    selected_sources = {role: source_bytes[path] for role, path in zip(ROLE_NAMES, SOURCES[:3], strict=True)}
    selected_images = dict(zip(ROLE_NAMES, (policy, compiler_bytes, packer), strict=True))
    native_executable, native_kit, generations = _rebuild_source_seed(
        executable_bytes, wire, selected_sources, selected_images, output)
    if (compiler.read_bytes() != compiler_bytes or cold_report.read_bytes() != cold_bytes
            or pinned_compiler.read_bytes() != compiler_bytes
            or any((ROOT / name).read_bytes() != raw for name, raw in source_bytes.items())
            or any(path.read_bytes() != raw for path, raw in images.values())
            or current_sources() != admitted):
        raise ValueError('source builder inputs changed before publication')
    if package_custody is not None:
        if verify_package_build_inputs(
                package_custody, root=ROOT, compiler_bytes=compiler_bytes,
                cold_bytes=cold_bytes, sources=admitted,
                captured=source_bytes) != package_binding:
            raise ValueError('source builder package custody changed')
    if cold_inputs is not None:
        from tools.hia_component_input_custody import verify_component_custody
        verify_component_custody(component_custody, compiler_bytes, cold_bytes, admitted,
                                 {**source_bytes, **development_inputs}, root=ROOT)
        cold_inputs.unchanged()
    executable = output / 'hia-source-build'
    report = {
        'schema': 'hepta.hia.source-build-bootstrap.v1',
        'status': 'NATIVE_SOURCE_BUILDER_BUILT',
        'source_manifest': admitted,
        'source_sha256': {name: sha256(raw).hexdigest() for name, raw in source_bytes.items()},
        'compiler_sha256': sha256(compiler_bytes).hexdigest(),
        'cold_report_sha256': sha256(cold_bytes).hexdigest(),
        'image_sha256': {name: sha256(raw).hexdigest() for name, (_, raw) in images.items()},
        'compile_receipts': receipts, 'pack_receipt': receipt,
        'executable_path': executable.name, 'executable_sha256': sha256(native_executable).hexdigest(),
        'executable': inspection, 'sourcekit_sha256': sha256(native_kit).hexdigest(),
        'published_native_generation': 2, 'native_generations': generations,
        'native_self_repack_equal': True, 'native_compiler_self_rebuild_equal': True, 'memory_layout': LAYOUT,
        'input_and_output_limit': 64 << 20, 'source_and_image_limit': 1 << 20,
        'runtime_python_or_libc_or_child_required': False,
        'runtime_source_compile_dispatch_owned_by_HIA': True,
        'retained_compiler_profile': PROFILE,
        'input_content': 'HIA assembly accepted by the current qualified selfhost compiler',
        'json_Core_frontend_included': False,
        'host_bootstrap_and_cold_custody_driver': True,
        'all_input_equivalence_proved': False, 'whole_native_delivery_qualified': False,
    }
    if package_binding is not None:
        report['package_input_custody'] = package_binding
    if component_custody is not None:
        report['component_input_custody'] = component_custody
        report['development_inputs'] = {name: sha256(raw).hexdigest()
                                        for name, raw in development_inputs.items()}
    _publish_captured(output, native_executable, report, sourcekit=native_kit)
    if package_custody is not None:
        if verify_package_build_inputs(
                package_custody, root=ROOT, compiler_bytes=compiler_bytes,
                cold_bytes=cold_bytes, sources=admitted,
                captured=source_bytes) != package_binding:
            raise ValueError('source builder package custody changed at publication')
    if cold_inputs is not None:
        verify_component_custody(component_custody, compiler_bytes, cold_bytes, admitted,
                                 {**source_bytes, **development_inputs}, root=ROOT)
        cold_inputs.unchanged()
    return executable, native_executable


def build(output: Path, compiler: Path, cold_report: Path):
    executable, _ = _build_captured(output, compiler, cold_report)
    return executable


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('compiler', 'cold-report', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    print(build(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve()))


if __name__ == '__main__':
    main()
