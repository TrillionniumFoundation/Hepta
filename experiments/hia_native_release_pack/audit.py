"""Re-observe the original and opt-in release producers with sealed child identity checks."""
from contextlib import ExitStack
import fcntl
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from tools import build_hia_release_install as installer
from tools import build_hia_release_selection as selector
from tools.hia_release_native_pack import PACKERS
from tools.hia_source_build_bootstrap import BUILDER


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def need(result, explanation):
    if not result:
        raise ValueError(explanation)


def main(work):
    cold = work / 'cold1.json'
    qualification = read(cold)
    need(qualification['status'] == 'COLD_SELFHOST_REPLAY_PASS'
         and len(qualification['checks']) == 11 and all(qualification['checks'].values()), 'cold gate')
    compiler = Path(read(Path(qualification['nested_report']))['generations'][-1]['produced_image'])
    record = work / 'builder/build.json'
    deploy = read(record)
    need(deploy['cold_report_sha256'] == digest(cold) and deploy['executable_sha256'] == BUILDER
         and deploy['native_bootstrap']['python_compile_or_pack_children_started'] == 0
         and deploy['native_bootstrap']['uses_prior_source_builder'] is False, 'bootstrap provenance')
    observation_root = work / 'audit'
    observation_root.mkdir(mode=0o700)
    observed = []

    def hook(event, info):
        if event != 'subprocess.Popen':
            return
        path, argv, _, env = info
        need(path.startswith('/proc/self/fd/') and env == {'PATH': ''}, 'unexpected process')
        fd = int(path.split('/')[-1])
        seals = fcntl.fcntl(fd, getattr(fcntl, 'F_GET_SEALS', 1034))
        need(seals & 15 == 15 and argv in ([path], [path, 'build']), 'unsealed child or wrong operation')
        observed.append((digest(Path(path)), 'build' if len(argv) == 2 else 'standalone'))

    sys.addaudithook(hook)
    details = {}
    for kind, tool, name in (('install', installer, 'hia-release'), ('selection', selector, 'hia-select')):
        run = observation_root / kind
        run.mkdir(mode=0o700)
        count = 8 if kind == 'install' else 9
        target = work / kind
        ordinary = work / (kind + '-original')
        actual = read(target / 'build.json')
        old = read(ordinary / 'build.json')
        for field in ('source_manifest', 'source_sha256', 'image_sha256', 'compiler_sha256',
                      'cold_report_sha256', 'executable_sha256', 'executable'):
            need(actual[field] == old[field], 'mismatched primary identity ' + field)
        need(actual['host_pack_child_retained'] is False and actual['python_compiler_children_started'] == 0,
             'unexpected hosted command')
        need(actual['source_builder_manifest_sha256'] == digest(record)
             and actual['source_builder_image_sha256'] == BUILDER
             and actual['executable_sha256'] == PACKERS[kind][-1], 'product identity')
        for role, pin in actual['image_sha256'].items():
            member = role + '.image.bin'
            need(digest(target / member) == digest(ordinary / member) == pin, 'original roles differ')
        if kind == 'install':
            original_pinned = read(work / 'install-core/build.json')
            need(original_pinned['host_pack_child_retained'] is True
                 and original_pinned['schema'].endswith('.v2')
                 and original_pinned['executable_sha256'] == actual['executable_sha256'], 'v2 changed')
        options = {'source_builder_manifest': record, 'source_builder_manifest_sha256': digest(record)}
        if kind == 'install':
            options['native_pack'] = True
        with ExitStack() as stack:
            for attribute in ('compile_stage', 'invoke'):
                stack.enter_context(patch.object(tool, attribute, side_effect=AssertionError('host fallback')))
            before = len(observed)
            result = tool.build(run / 'positive', compiler, cold, **options)
            need(result.read_bytes() == (ordinary / name).read_bytes() == (target / name).read_bytes(),
                 'executable bytes changed')
            proof = read(result.parent / 'native-pack/receipt.json')
            need(actual['pack_receipt'] == proof and read(result.parent / 'build.json')['pack_receipt'] == proof,
                 'pack observation drift')
            commands = proof['commands']
            expected = [(BUILDER, 'build')] if kind == 'install' else []
            expected += [(c['executable_sha256'], c['operation']) for c in commands]
            need(len(expected) == count and observed[before:] == expected, 'observed process sequence')
            for row in commands:
                directory = result.parent / 'native-pack' / row['label']
                need(row['wall_limit_seconds'] == 20 and row['returncode'] == 0
                     and row['kernel_seals'] & 15 == 15
                     and digest(directory / 'stdout.bin') == row['output_sha256']
                     and (directory / 'stderr.bin').stat().st_size == 0, 'process evidence differs')
            need((result.parent / 'native-pack/frame/stdout.bin').read_bytes()
                 == (ordinary / ('release-pack.input.bin' if kind == 'install'
                                 else 'selection-pack.input.bin')).read_bytes(), 'frame bytes differ')
            negatives = []

            def reject(label, *, flat=compiler, report=cold, calls=0, **extra):
                output = run / label
                start = len(observed)
                try:
                    tool.build(output, flat, report, **{**options, **extra})
                except ValueError:
                    pass
                else:
                    raise ValueError('accepted ' + label)
                need(len(observed) == start + calls and not (output / name).exists()
                     and not (output / 'build.json').exists(), 'failed build published ' + label)
                if calls == 0:
                    need(not output.exists(), 'created directory before admission')
                negatives.append(label)

            reject('missing-pin', source_builder_manifest_sha256=None)
            reject('missing-manifest', source_builder_manifest=None)
            reject('wrong-pin', source_builder_manifest_sha256='0' * 64)
            reject('wrong-compiler', flat=record)
            altered = run / 'changed-cold.json'
            altered.write_bytes(cold.read_bytes() + b' ')
            reject('changed-cold', report=altered)
            isolated = run / 'inputs'
            isolated.mkdir()
            mirrored = isolated / 'build.json'
            shutil.copyfile(record, mirrored)
            image = isolated / 'hia-source-build'
            image.write_bytes((record.parent / image.name).read_bytes() + b'!')
            reject('changed-builder', source_builder_manifest=mirrored)
            shutil.copyfile(record.parent / image.name, image)
            run_child = subprocess.run
            for failure in ('stale-manifest', 'stale-image', 'wrong-product'):
                shutil.copyfile(record, mirrored)
                start = len(observed)
                def drift(*args, **kwargs):
                    result = run_child(*args, **kwargs)
                    if len(observed) - start == count:
                        if failure == 'stale-manifest':
                            mirrored.write_bytes(mirrored.read_bytes() + b' ')
                        elif failure == 'stale-image':
                            (run / failure / 'policy.image.bin').write_bytes(b'changed')
                        else:
                            result.stdout = result.stdout[:-1] + bytes([result.stdout[-1] ^ 1])
                    return result
                with patch('subprocess.run', drift):
                    reject(failure, calls=count, source_builder_manifest=mirrored)
        details[kind] = {
            'schema': actual['schema'], 'executable_sha256': digest(result), 'identical_to_original': True,
            'original_roles_sha256': actual['image_sha256'], 'sealed_children': count,
            'python_compiler_or_pack_children': 0, 'frame_matches_original': True,
            'pack_receipt_sha256': digest(result.parent / 'native-pack/receipt.json'), 'refusals': negatives,
        }
    return {'schema': 'hia.native-release-pack-observations.v1', 'status': 'PASS',
            'cold_checks': len(qualification['checks']), 'cold_sha256': digest(cold),
            'cold_elapsed_ns': qualification['wall_elapsed_ns'], 'source_builder_sha256': BUILDER,
            'source_builder_record_sha256': digest(record), 'products': details,
            'trusted_host_admission_transport_and_publication': True,
            'default_changed': False, 'whole_toolchain_selfhost_claimed': False}


if __name__ == '__main__':
    print(json.dumps(main(Path(sys.argv[1]).resolve(strict=True)), indent=2, sort_keys=True))
