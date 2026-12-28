"""Build the selected HIA machine-encoding owner from current cold-qualified code."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

from tools.build_hia_json_preflight import admit_cold_build, build as build_candidate, current_sources

SOURCE = 'examples/hia_bootstrap/machine_encoding.hepta'
NAME = b'machine_encoding.hepta'
IMAGE = 'machine-encoding.image.bin'
TRANSPORT = 'sealed-native-source-cli'


def _json(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def _bundle(source):
    """One original assembly member with the existing 1 MiB compiler limit."""
    if type(source) is not bytes or not 0 < len(source) <= 1 << 20:
        raise ValueError('machine encoding source exceeds compiler member bound')
    return (b'HIAREL01' + struct.pack('<5Q', 1, 0, len(NAME), 0o400, len(source))
            + NAME + source)


def _result(stdout, source):
    """Require exactly the input echoed verbatim and one bounded image."""
    label = NAME + b'.bin'
    if type(source) is not bytes or not 0 < len(source) <= 1 << 20:
        raise ValueError('machine encoding source exceeds compiler member bound')
    at = 48 + len(NAME) + len(source)
    if (type(stdout) is not bytes or not at + 24 + len(label) < len(stdout) <= 64 << 20
            or struct.unpack_from('<8s5Q', stdout) != (b'HIAREL01', 2, 0, len(NAME), 0o400, len(source))
            or not stdout.startswith(NAME, 48) or not stdout.startswith(source, 48 + len(NAME))):
        raise ValueError('native machine encoding result envelope or echoed source differs')
    size = len(stdout) - at - 24 - len(label)
    if (size > 1 << 20 or struct.unpack_from('<3Q', stdout, at) != (len(label), 0o400, size)
            or not stdout.startswith(label, at + 24)):
        raise ValueError('native machine encoding result image differs')
    return stdout[-size:]


def _compile(output, selection, source, compiler_sha):
    from hepta.hia_program_selfhost import _sealed_executable
    from tools.build_hia_cli_native import _recheck_native_selection

    directory = output / 'native-source-builder'
    directory.mkdir(mode=0o700)
    envelope = None
    if 'source_envelope' in selection:
        from tools.hia_source_envelope import form
        wire, envelope = form(selection, directory, 'E', {'machine_encoding': source})
    else:
        wire = _bundle(source)
    captures = {'manifest.json': selection['manifest'], 'execution.elf': selection['image'],
                'input.hiapack': wire}
    receipt = {
        **({'source_envelope': envelope} if envelope is not None else {}),
        'schema': 'hepta.hia.machine-encoding-native-source-batch.v1', 'status': 'FAILED',
        'compiler_sha256': compiler_sha, 'transport': TRANSPORT, 'argv_operation': 'build',
        'selected_manifest_sha256': sha256(selection['manifest']).hexdigest(),
        'execution_image_sha256': sha256(selection['image']).hexdigest(),
        'input_sha256': sha256(wire).hexdigest(), 'input_bytes': len(wire),
        'source_sha256': sha256(source).hexdigest(), 'source_bytes': len(source),
        'wall_limit_seconds': 20, 'environment': {'PATH': ''},
        'python_child_started': False, 'no_python_compile_fallback': True,
    }
    stdout, stderr = b'', b''
    try:
        fd, receipt['kernel_seals'] = _sealed_executable(selection['image'])
        try:
            process = subprocess.run(['/proc/self/fd/' + str(fd), 'build'], input=wire,
                                     env={'PATH': ''}, pass_fds=(fd,), timeout=20,
                                     cwd=directory, capture_output=True)
        finally:
            os.close(fd)
        stdout, stderr = process.stdout, process.stderr
        receipt['returncode'] = process.returncode
        if type(process.returncode) is not int or process.returncode != 0 or stderr:
            raise ValueError('native machine encoding source build failed')
        image = _result(stdout, source)
        _recheck_native_selection(selection)
        receipt.update(status='COMPILED_ORIGINAL_MACHINE_ENCODING_SOURCE',
                       selected_inputs_unchanged=True, produced_bytes=len(image),
                       produced_sha256=sha256(image).hexdigest())
    except BaseException as error:
        if isinstance(error, subprocess.TimeoutExpired):
            stdout, stderr = error.stdout or b'', error.stderr or b''
            receipt['timed_out'] = True
        receipt['error_type'] = type(error).__name__
        raise
    finally:
        receipt.update(stdout={'bytes': len(stdout), 'sha256': sha256(stdout).hexdigest()},
                       stderr={'bytes': len(stderr), 'sha256': sha256(stderr).hexdigest()})
        captures.update({'stdout.hiapack': stdout, 'stderr.bin': stderr, 'receipt.json': _json(receipt)})
        for name, data in captures.items():
            with (directory / name).open('xb') as stream:
                stream.write(data)
    return image, receipt


def _publish(output, files, recheck, *, executable=None):
    """Keep the consumable manifest last and withdraw only our links on drift."""
    from hepta.artifact_publication import publish_verified, verify_published, withdraw_own_link

    with tempfile.TemporaryDirectory(prefix='.encoding-', dir=output) as temp:
        pairs = []
        try:
            recheck()
            for name, raw in files.items():
                stage, dest = Path(temp) / name, output / name
                if stage.parent != Path(temp):
                    stage.parent.mkdir(mode=0o700, exist_ok=True)
                stage.write_bytes(raw)
                if executable is not None and name == executable:
                    stage.chmod(0o700)
                publish_verified(stage, dest, raw)
                pairs.append((stage, dest, raw))
            recheck()
            for pair in pairs:
                verify_published(*pair)
        except BaseException:
            for stage, dest, _ in reversed(pairs):
                withdraw_own_link(stage, dest)
            raise


def build(output, compiler, cold_report, *,
          source_builder_manifest=None, source_builder_manifest_sha256=None):
    if (source_builder_manifest is None) != (source_builder_manifest_sha256 is None):
        raise ValueError('native source-builder manifest and SHA256 must be selected together')
    if source_builder_manifest is None:
        return build_candidate(output, compiler, cold_report, candidate='machine-encoding')

    from tools.build_hia_cli_native import _native_selection, _recheck_native_selection
    from tools.hia_selfhost_contract import PROFILE
    output, compiler, cold_report = map(Path, (output, compiler, cold_report))
    compiler_raw, cold = compiler.read_bytes(), cold_report.read_bytes()
    sources = admit_cold_build(compiler_raw, cold)
    source = (ROOT / SOURCE).read_bytes()
    if sources.get(SOURCE) != sha256(source).hexdigest():
        raise ValueError('machine encoding source differs from cold admission')
    selection = _native_selection(source_builder_manifest, source_builder_manifest_sha256,
                                  compiler_raw, cold, sources)
    if os.environ.get('HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST'):
        raise ValueError('native encoder bootstrap requires unselected artifact publication')
    output.mkdir(mode=0o700)
    compiler_sha = sha256(compiler_raw).hexdigest()
    image, receipt = _compile(output, selection, source, compiler_sha)
    manifest = {'schema': 'hepta.hia.machine-encoding-native.v2',
                'source_sha256': sha256(source).hexdigest(), 'image_path': IMAGE,
                'image_sha256': sha256(image).hexdigest(), 'compiler_sha256': compiler_sha}
    runtime = None
    if 'runtime_manifest' in selection:
        from tools.hia_runtime_manifest import RuntimeManifest
        with RuntimeManifest(output, selection) as runtime:
            compiler_key = runtime.digest('compiler', compiler_raw)
            wire = runtime.member(b'E', 'encoder', compiler_key, source, image, manifest)
    else:
        wire = _json(manifest)
    report = {
        **({'runtime_manifest_receipt': runtime.receipt} if runtime is not None else {}),
        'schema': 'hepta.hia.machine-encoding-build.v2', 'status': 'NATIVE_CANDIDATE_BUILT',
        'profile': PROFILE, 'source_manifest': sources, 'manifest': manifest,
        'cold_report_sha256': sha256(cold).hexdigest(), 'native_compile_receipt': receipt,
        'bootstrap_compile_transport': TRANSPORT, 'python_compiler_children_started': 0,
        'source_builder_manifest_sha256': source_builder_manifest_sha256,
        'source_builder_image_sha256': receipt['execution_image_sha256'],
        'source_builder_receipt_sha256': sha256(_json(receipt)).hexdigest(),
        'host_bootstrap_admission_custody_and_publication': True, 'production_activated': False,
        'all_input_equivalence_proved': False, 'whole_stack_rewritten_in_hia': False,
    }

    def recheck():
        _recheck_native_selection(selection)
        if runtime is not None:
            runtime.recheck()
        if (os.environ.get('HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST')
                or compiler.read_bytes() != compiler_raw or cold_report.read_bytes() != cold
                or (ROOT / SOURCE).read_bytes() != source or current_sources() != sources
                or (output / 'native-source-builder' / 'receipt.json').read_bytes() != _json(receipt)):
            raise ValueError('native machine encoding build inputs changed')

    _publish(output, {IMAGE: image, 'build.json': _json(report), 'manifest.json': wire}, recheck)
    return output / 'manifest.json'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--cold-report', type=Path, required=True)
    parser.add_argument('--source-builder-manifest', type=Path)
    parser.add_argument('--source-builder-manifest-sha256')
    args = parser.parse_args()
    if (args.source_builder_manifest is None) != (args.source_builder_manifest_sha256 is None):
        parser.error('native source-builder manifest and SHA256 must be selected together')
    print(build(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve(),
                source_builder_manifest=args.source_builder_manifest,
                source_builder_manifest_sha256=args.source_builder_manifest_sha256))


if __name__ == '__main__':
    main()
