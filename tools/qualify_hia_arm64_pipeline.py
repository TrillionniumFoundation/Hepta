"""Build and execute the complete five-owner HIA ARM64 object pipeline.

The component bootstrap exposes its Python B0 boundary and obtains fresh native
B1, B2 and B3 images. The produced executable uses only Linux syscalls and its
five embedded HIA images. This gate does not qualify ARM target execution or a
new whole cold/installed distribution.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from tools import generate_hia_arm64_pipeline as author


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def save(path, value):
    pending = path.with_suffix('.pending.json')
    pending.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')
    pending.replace(path)


def qualify(output):
    from tools.qualify_hia_current_verified_record_bootstrap import bootstrap, PROFILE as RECORD_SOURCE_PROFILE
    from tools.qualify_hia_selfhost import compile_stage, invoke
    from tools.build_hia_source_build import _check_pack_output
    from tools.run_hia_unittest_gate import load_declared_suite

    if not __debug__:
        raise ValueError('pipeline assertions must remain enabled')
    output = Path(output).absolute()
    if output.exists() or output.is_relative_to(ROOT):
        raise ValueError('select a new evidence directory outside the checkout')
    output.mkdir(mode=0o700)
    names = sorted(set((*author.PART_SOURCES, author.PACKER,
        'tools/generate_hia_arm64_pipeline.py', 'tools/generate_hia_arm64_scalar_packet.py',
        'tools/generate_hia_scalar_workspace_pipeline.py', 'tools/qualify_hia_arm64_pipeline.py',
        'tests/test_hia_arm64_pipeline.py', 'tests/test_hia_arm64_scalar.py',
        'tests/test_hia_arm64_object_container_native.py')))
    before = {name: pin((ROOT / name).read_bytes()) for name in names}
    report = {'schema': 'hepta.hia.current-arm64-pipeline.v1', 'passed': False,
        'scope': 'FIVE_HIA_OWNERS_IN_ONE_SYSCALL_ONLY_EXECUTABLE', 'inputs': before,
        'images': {}, 'whole_cold_qualified': False, 'installed_product_qualified': False,
        'native_worker_qualified': False, 'target_native_execution_qualified': False,
        'whole_native_delivery_qualified': False}
    started = time.monotonic_ns()
    save(output / 'pipeline.json', report)
    try:
        compiler = bootstrap(output / 'compiler', source_profile=RECORD_SOURCE_PROFILE)
        report['compiler'] = {'path': str(compiler), **pin(compiler.read_bytes())}
        images = []
        for role, source in zip(author.ROLES, author.PART_SOURCES, strict=True):
            image, receipt = compile_stage(output, role, compiler, (ROOT / source).read_bytes(),
                                           output_extension='.flat')
            raw = image.read_bytes()
            images.append(raw)
            report['images'][role] = {'path': image.name, 'source': source,
                                     **pin(raw), 'native_compile_receipt': receipt}
            save(output / 'pipeline.json', report)
        packer, receipt = compile_stage(output, 'packer', compiler, (ROOT / author.PACKER).read_bytes(),
                                       output_extension='.flat')
        report['packer'] = {'path': packer.name, **pin(packer.read_bytes()), 'native_compile_receipt': receipt}
        packet = struct.pack('<8Q', author.MAGIC, 5, *map(len, images), 0) + b''.join(images)
        # These concrete five images fit the existing ordinary 1 MiB observer.
        # The author's general bundle bound never enlarges that observer domain.
        if len(packet) > (1 << 20) - 4096:
            raise ValueError('current pipeline images exceed the original observer domain')
        meta, raw = invoke(output, 'pack-pipeline', packer, packet, capacity=1 << 20)
        executable = _check_pack_output(meta, raw, artifact=packer.read_bytes(), source=packet, capacity=1 << 20)
        template, holes = author.template()
        expected = bytearray(template)
        offset = len(template)
        for role, image in zip(author.ROLES, images, strict=True):
            struct.pack_into('<i', expected, holes[role], offset - holes[role] - 4)
            offset += len(image)
        struct.pack_into('<Q', expected, 96, offset)
        struct.pack_into('<Q', expected, 104, offset)
        expected += b''.join(images)
        if executable != expected:
            raise AssertionError('complete native packer bytes differ from independent VM carrier replay')
        path = output / 'hia-arm64-scalar-object'
        path.write_bytes(executable)
        path.chmod(0o500)
        report['executable'] = {'path': path.name, **pin(executable), 'native_pack_receipt': meta,
            'independent_vm_complete_byte_replay': True}
        save(output / 'pipeline.json', report)
        selectors = ('tests.test_hia_arm64_pipeline.Arm64PipelineSourceTests',
                     'tests.test_hia_arm64_pipeline.Arm64PipelineNativeTests')
        _, planned = load_declared_suite(selectors)
        if len(planned) != 6 or len(set(planned)) != 6:
            raise AssertionError('complete ARM64 pipeline control inventory differs')
        run = subprocess.run([sys.executable, '-B', 'tools/run_hia_unittest_gate.py', *selectors],
            cwd=ROOT, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1', HIA_CURRENT_ARM64_PIPELINE=str(output)),
            capture_output=True, timeout=180)
        (output / 'tests.stdout').write_bytes(run.stdout)
        (output / 'tests.stderr').write_bytes(run.stderr)
        report['tests'] = {'planned': list(planned), 'returncode': run.returncode, 'wall_limit_seconds': 180,
                           'stdout': pin(run.stdout), 'stderr': pin(run.stderr)}
        save(output / 'pipeline.json', report)
        if run.returncode:
            raise AssertionError(run.stderr.decode(errors='replace')[-14000:])
        if {name: pin((ROOT / name).read_bytes()) for name in names} != before:
            raise AssertionError('current ARM64 pipeline source changed during qualification')
        for file, row in [(compiler, report['compiler']), (packer, report['packer']),
                          (path, report['executable']),
                          *((output / row['path'], row) for row in report['images'].values())]:
            if pin(file.read_bytes()) != {key: row[key] for key in ('bytes', 'sha256')}:
                raise AssertionError('current ARM64 pipeline input changed: ' + str(file))
        report.update(passed=True, source_inputs_unchanged=True, embedded_inputs_unchanged=True,
                      runtime_hosted_processes=0)
    except BaseException:
        report['error'] = traceback.format_exc()
        raise
    finally:
        report['elapsed_ns'] = time.monotonic_ns() - started
        save(output / 'pipeline.json', report)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    result = qualify(parser.parse_args().output)
    print(json.dumps({key: result[key] for key in ('passed', 'scope', 'compiler',
        'whole_cold_qualified', 'target_native_execution_qualified')}, sort_keys=True))
