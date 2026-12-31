"""Opt-in Linux x86-64 source-builder bootstrap from an executable HIA compiler.

Only the reviewed fixed point is admitted. Native code creates every frame,
compiles the original roles and constructs the ELF. The host owns transport
and checks identities without constructing a fallback image.
"""
from hashlib import sha256
import os
from pathlib import Path
import subprocess

from hepta.hia_native_helpers import _read
from hepta.hia_program_selfhost import _sealed_executable
from tools.qualify_hia_selfhost_cli import inspect_executable

ROOT = Path(__file__).resolve().parents[1]
HELPER = 'examples/hia_bootstrap/source_build_bootstrap.hepta'
NATIVE_COMPILER = '763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60'
FRAME = 'c0a21b5083b9a9ee317d0e4a0a5e1b5a704aa423ecff920775b5cd2c14db0c38'
PACK = 'b0edf5144bcb2049f9c88da095ebbbdb63c5a2595db677d49ecfb51e52c2c12c'
BUNDLE = '07029961476915c2a8e58fe0d6fabd517e17e2f5100d295e6051e3c0778f75ca'
BOOTSTRAP = 'b5722876d0ab6240f9bcac3283cc60661d97fc251506276869bbdd225214d9d8'
BUILDER = 'bbe9a3bf75e1ec4f94ed2fba10663b40fa3bbc149d99b6825f60ccda7ccc92b9'
KIT = '66f4ddace0f82bb874dcbb35aa75dddba1517564a77c2c00553d1a8568edd88b'
LIMIT = 1 << 20


def digest(raw):
    return sha256(raw).hexdigest()


class NativeBootstrap:
    def __init__(self, native_compiler, expected_sha256, admitted):
        if type(expected_sha256) is not str or expected_sha256 != NATIVE_COMPILER:
            raise ValueError('an exact reviewed executable HIA compiler SHA256 is required')
        self.seed = _read(Path(native_compiler), LIMIT)
        if digest(self.seed.raw) != expected_sha256:
            raise ValueError('executable HIA compiler pin mismatch')
        inspect_executable(self.seed.raw)
        self.helper = (ROOT / HELPER).read_bytes()
        if admitted.get(HELPER) != digest(self.helper):
            raise ValueError('HIA bootstrap helper differs from the cold source contract')
        self.calls = []

    def check(self):
        if (_read(self.seed.path, LIMIT) != self.seed
                or (ROOT / HELPER).read_bytes() != self.helper):
            raise ValueError('native source-builder bootstrap inputs changed')

    def run(self, output, label, executable, data, expected=None):
        if not 0 < len(data) <= LIMIT:
            raise ValueError('source-builder bootstrap command input exceeds 1 MiB')
        fd, seals = _sealed_executable(executable)
        try:
            process = subprocess.run(['/proc/self/fd/' + str(fd)], cwd=output, input=data,
                                     capture_output=True, env={'PATH': ''}, pass_fds=(fd,), timeout=20)
        finally:
            os.close(fd)
        raw = process.stdout
        if (type(process.returncode) is not int or process.returncode != 0 or process.stderr
                or type(raw) is not bytes or not 0 < len(raw) <= LIMIT
                or (expected is not None and digest(raw) != expected)):
            raise ValueError('native source-builder bootstrap failed at ' + label)
        self.calls.append({
            'schema': 'hepta.hia.source-build-native-command.v1', 'label': label,
            'transport': 'sealed-standalone-hia', 'wall_limit_seconds': 20,
            'kernel_seals': seals, 'artifact_sha256': digest(executable),
            'input_sha256': digest(data), 'input_bytes': len(data),
            'returncode': process.returncode, 'stderr_bytes': len(process.stderr),
            'produced_bytes': len(raw), 'produced_sha256': digest(raw),
        })
        return raw

    def construct(self, output, compiler, sources):
        seed = self.seed.raw
        frame = self.run(output, 'frame', seed, self.helper, FRAME)
        inspect_executable(frame)
        compiler_src = self.run(output, 'compiler-source', frame, b'C' + sources[1])
        successor = self.run(output, 'compiler-successor', seed, compiler_src, NATIVE_COMPILER)
        if successor != seed:
            raise ValueError('HIA compiler successor differs from selected seed')
        packer_src = self.run(output, 'packer-source', frame, b'P' + sources[2])
        packer = self.run(output, 'packer-command', successor, packer_src, PACK)
        inspect_executable(packer)
        source_records, image_records = [], []
        images, receipts = {}, {}
        for label, source in zip(('policy', 'compiler', 'packer'), sources, strict=True):
            image = self.run(output, label, successor, source)
            receipts[label] = self.calls[-1]
            if label == 'compiler':
                if image != compiler:
                    raise ValueError('native compiler did not reproduce the admitted cold compiler')
            else:
                path = output / (label + '.image.bin')
                with path.open('xb') as stream:
                    stream.write(image)
                images[label] = (path, image)
            source_records.append(self.run(output, label + '-source-record', frame, b'L' + source))
            image_records.append(self.run(output, label + '-image-record', frame, b'L' + image))
        wire = self.run(output, 'source-bundle', frame, b'S' + b''.join(source_records), BUNDLE)
        payload = self.run(output, 'pack-frame', frame, b'F' + b''.join(image_records), BOOTSTRAP)
        executable = self.run(output, 'pack', packer, payload, BUILDER)
        self.check()
        return images, receipts, self.calls[-1], executable, wire

    def evidence(self, kit):
        self.check()
        if digest(kit) != KIT:
            raise ValueError('native source builder did not reproduce the exact six-member source kit')
        return {
            'schema': 'hepta.hia.source-build-native-bootstrap.v1',
            'compiler_executable_sha256': digest(self.seed.raw),
            'bootstrap_source_sha256': digest(self.helper), 'commands': self.calls,
            'uses_prior_source_builder': False, 'python_compile_or_pack_children_started': 0,
            'compiler_executable_reproduced': True, 'cold_compiler_reproduced': True,
            'hosted_admission_transport_and_publication': True,
        }
