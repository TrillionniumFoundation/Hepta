"""Qualify the explicit host-binding wheel, real pip install and public API.

Every existing record assertion runs against the extension read from the pip
installation. The reference lane remains the unchanged independent source.
Strict cold construction and explicitly labeled development construction use
the same wheel/install/record gates; development never grants cold authority.
"""
from __future__ import annotations

import argparse
import base64
import csv
from email.parser import BytesParser
import gzip
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import stat
import subprocess
import sys
import time
import traceback
import zipfile

from tools import build_hia_native_host_binding as builder
from tools.qualify_hia_verified_record_components import SOURCE_INPUTS as COMPONENT_INPUTS
from tools.qualify_hia_verified_record_public import stage_package
from tools.hia_verified_record_reference import resolve_reference, require_current_record

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_SHA = '9ecd0fbdec86f5245d0dd7afeee94bfc1e7c55c2596f3bb7bea1077a2f5ba82d'


def pin(path):
    return builder.pin(Path(path).read_bytes())


def save(path, value):
    path.write_bytes(builder.encoded(value))


def snapshot(root):
    result = {}
    for path in sorted(root.rglob('*')):
        if path.is_symlink():
            raise ValueError('installed host binding contains a symlink')
        if path.is_file():
            result[path.relative_to(root).as_posix()] = {**pin(path), 'mode': stat.S_IMODE(path.stat().st_mode)}
    return result


def verify_installed_record(site, distribution, archive):
    record = site / distribution / 'RECORD'
    rows = list(csv.reader(io.StringIO(record.read_text(), newline='')))
    by_name = {}
    for row in rows:
        if len(row) != 3 or row[0] in by_name:
            raise ValueError('invalid installed RECORD rows')
        name, digest, size = row
        path = PurePosixPath(name)
        if path.is_absolute() or '..' in path.parts or path.as_posix() != name or '\\' in name:
            raise ValueError('installed RECORD escapes the installation')
        raw = (site / path).read_bytes()
        if name == distribution + '/RECORD':
            if digest or size:
                raise ValueError('installed RECORD self row is not empty')
        else:
            expected = 'sha256=' + base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).rstrip(b'=').decode()
            if digest != expected or size != str(len(raw)):
                raise ValueError('installed RECORD hash or size differs: ' + name)
        by_name[name] = row
    installed = snapshot(site)
    if set(installed) != set(by_name):
        raise ValueError('installed files differ from the complete RECORD')
    for name, expected in archive['members'].items():
        if name == distribution + '/RECORD':
            continue
        if {key: installed[name][key] for key in ('bytes', 'sha256')} != expected:
            raise ValueError('pip changed a wheel payload member: ' + name)
        if installed[name]['mode'] != archive['modes'][name]:
            raise ValueError('pip changed a wheel payload mode: ' + name)
    extra = set(installed) - set(archive['members'])
    allowed = {distribution + '/' + name for name in ('INSTALLER', 'REQUESTED', 'direct_url.json')}
    if extra != allowed or (site / distribution / 'INSTALLER').read_text() != 'pip\n':
        raise ValueError('unexpected pip installation provenance members')
    return {'passed': True, 'rows': len(rows), 'files': installed, 'pip_added_members': sorted(extra)}


def qualify(output, compiler, cold_report=None, *, development=False, reference_source=None, cc='cc'):
    if not __debug__:
        raise ValueError('host-binding qualification requires enabled assertions')
    compiler = Path(compiler).resolve(strict=True)
    reference_source = resolve_reference(ROOT, reference_source)
    require_current_record((ROOT / builder.MODULE).read_bytes(), reference_source.read_bytes())
    if pin(reference_source)['sha256'] != ORIGINAL_SHA:
        raise ValueError('the independent, unchanged original record oracle is required')
    output = Path(output).absolute()
    if output == ROOT or output.is_relative_to(ROOT):
        raise ValueError('qualification output must be outside the source tree')
    source_names = set(COMPONENT_INPUTS) | set(builder.source_inputs()) | {
        'tools/qualify_hia_native_host_binding.py', 'tools/qualify_hia_verified_record_bootstrap.py',
        '.github/workflows/hia-native-record.yml'}
    sources = {name: pin(ROOT / name) for name in sorted(source_names)}
    compiler_pin, reference_pin = pin(compiler), pin(reference_source)
    output.mkdir(mode=0o700, exist_ok=False)
    report = {'schema': 'hepta.native-record-host-binding-qualification.v1', 'passed': False,
              'scope': 'INSTALLED_NATIVE_RECORD_WITH_RETAINED_HOST_PROVIDERS', 'python': sys.version,
              'source_inputs': sources, 'compiler': compiler_pin, 'reference_source': reference_pin,
              'development_candidate': development, 'commands': [], 'gate_reports': {}, 'controls': [],
              'strict_matching_cold_construction_qualified': False,
              'default_command_distribution_qualified': False, 'whole_native_delivery_qualified': False}
    report_path = output / 'report.json'
    environment = {key: value for key, value in os.environ.items()
                   if key not in ('PYTHONPATH', 'PYTHONHOME', 'PYTHONOPTIMIZE') and not key.startswith('HEPTA_HIA_')}
    environment.update(PYTHONPATH=str(ROOT), PYTHONDONTWRITEBYTECODE='1', PIP_DISABLE_PIP_VERSION_CHECK='1')
    started = time.monotonic_ns()

    def unchanged():
        if sources != {name: pin(ROOT / name) for name in sources} or pin(compiler) != compiler_pin or pin(reference_source) != reference_pin:
            raise AssertionError('host-binding qualification inputs changed')

    def run(label, args, *, isolated=False, check=True, timeout=180):
        unchanged()
        argv = [sys.executable, *(['-I'] if isolated else []), '-B', *map(str, args)]
        row = {'label': label, 'argv': argv, 'returncode': None}
        report['commands'].append(row)
        save(report_path, report)
        with (output / (label + '.stdout')).open('xb') as out, (output / (label + '.stderr')).open('xb') as err:
            child = subprocess.run(argv, cwd=output, env=environment, stdin=subprocess.DEVNULL,
                                   stdout=out, stderr=err, timeout=timeout)
        row.update(returncode=child.returncode, stdout=pin(output / (label + '.stdout')), stderr=pin(output / (label + '.stderr')))
        save(report_path, report)
        unchanged()
        if check and child.returncode:
            raise AssertionError('host-binding command failed: ' + label)
        return row

    def gate(label, module, args):
        run(label, ['-m', module, *args, '--output', output / label])
        result = json.loads((output / label / 'report.json').read_text())
        if result.get('passed') is not True:
            raise AssertionError('installed component gate failed: ' + label)
        report['gate_reports'][label] = result
        save(report_path, report)

    save(report_path, report)
    try:
        wheel = builder.build(output / 'build', compiler, cold_report, development=development, cc=cc)
        report['build'] = json.loads((output / 'build/report.json').read_text())
        archive = builder.verify_wheel(wheel, captured=builder.source_inputs(), expected_profile=report['build']['profile'])
        _, distribution, _, _ = builder.metadata()
        with zipfile.ZipFile(wheel) as package:
            metadata = BytesParser().parsebytes(package.read(distribution + '/METADATA'))
        if (metadata['Name'] != 'hia-core' or metadata['Version'] != '0.3.0'
                or metadata['Requires-Python'] != '>=3.11'
                or set(metadata.get_all('Provides-Extra', [])) != {'verification', 'optimization'}
                or set(metadata.get_all('Requires-Dist', [])) != {
                    'z3-solver==4.15.4.0; extra == "verification"',
                    'z3-solver==4.15.4.0; extra == "optimization"'}):
            raise AssertionError('host-binding wheel lost the published product dependency contract')
        report['product_metadata'] = {key: metadata.get_all(key) for key in
                                      ('Name', 'Version', 'Requires-Python', 'Provides-Extra', 'Requires-Dist')}
        site = output / 'installed-site-packages'
        run('pip-install', ['-m', 'pip', 'install', '--no-deps', '--no-index', '--no-compile', '--target', site, wheel], isolated=True)
        installed = verify_installed_record(site, distribution, archive)
        report['installed_record'] = installed
        baseline = installed['files']
        profile = archive['profile']
        extension = site / profile['artifacts']['extension']['name']
        image = site / profile['artifacts']['image']['name']
        for label, module, args in (
            ('objects', 'tools.qualify_hia_verified_record_objects', ['--source', reference_source, '--extension', extension]),
            ('abi', 'tools.qualify_hia_verified_record_policy', ['--image', image]),
            ('private', 'tools.qualify_hia_verified_record_private', ['--extension', extension]),
            ('state-objects', 'tools.qualify_hia_verified_record_state', ['--source', reference_source, '--extension', extension]),
            ('state-abi', 'tools.qualify_hia_verified_record_state_policy', ['--image', image]),
            ('report-objects', 'tools.qualify_hia_verified_record_reports', ['--source', reference_source, '--extension', extension]),
            ('report-abi', 'tools.qualify_hia_verified_record_report_policy', ['--image', image]),
            ('generator-abi', 'tools.qualify_hia_verified_record_generator_policy', ['--image', image]),
            ('replace-objects', 'tools.qualify_hia_verified_record_replace', ['--source', reference_source, '--extension', extension]),
            ('replace-abi', 'tools.qualify_hia_verified_record_replace_policy', ['--image', image]),
        ):
            gate(label, module, args)
        sha_output = output / 'sha-build'
        code = ('from pathlib import Path; from tools.qualify_hia_selfhost import compile_stage; '
                + 'p=Path(' + repr(str(sha_output)) + '); p.mkdir(); '
                + "compile_stage(p,'sha256',Path(" + repr(str(compiler)) + '),Path('
                + repr(str(ROOT / 'examples/hia_bootstrap/sha256.hepta')) + ').read_bytes())')
        run('sha-build', ['-c', code])
        gate('payload', 'tools.qualify_hia_verified_record_payload', ['--source', reference_source,
             '--extension', extension, '--image', image, '--sha-image', sha_output / 'sha256.image.bin'])
        children = {}
        for lane in ('reference', 'native'):
            stage = site
            if lane == 'reference':
                stage = output / 'reference-site-packages'
                stage_package(ROOT, stage, reference_source=reference_source)
            destination = output / ('public-' + lane + '.json')
            run('public-' + lane, [ROOT / 'tools/qualify_hia_verified_record_public.py', '--child', stage,
                '--lane', lane, '--test-source', ROOT / 'tests/test_hia_program.py',
                '--image-sha', profile['artifacts']['image']['pin']['sha256'], '--child-output', destination], isolated=True)
            children[lane] = json.loads(destination.read_text())
            if children[lane].get('passed') is not True:
                raise AssertionError('installed public child did not pass')
        if children['reference']['observations'] != children['native']['observations']:
            raise AssertionError('normal installed public API differs from the unchanged reference')
        for name in ('test_ids', 'run', 'skipped', 'failures', 'errors', 'expected_failures', 'unexpected_successes', 'successful'):
            if children['reference']['unittest'][name] != children['native']['unittest'][name]:
                raise AssertionError('original public tests differ in installed profile: ' + name)
        report['public_import'] = children
        if snapshot(site) != baseline:
            raise AssertionError('pip installation changed during component/public gates')

        def refused(label, action):
            try:
                action()
            except (ValueError, AssertionError, KeyError) as error:
                report['controls'].append({'label': label, 'refused': True, 'error': repr(error)})
            else:
                raise AssertionError('host-binding negative control was accepted: ' + label)

        refused('strict-without-cold', lambda: builder.build(output / 'missing-cold', compiler))
        fake_cold = output / 'forged-cold.json'
        save(fake_cold, {'schema': 'forged', 'status': 'COLD_SELFHOST_REPLAY_PASS'})
        refused('unmatched-cold', lambda: builder.build(output / 'unmatched-cold', compiler, fake_cold))
        if (output / 'missing-cold').exists() or (output / 'unmatched-cold').exists():
            raise AssertionError('cold refusals published build outputs')
        changed_class = (ROOT / builder.MODULE).read_bytes().replace(b'Immutable bytes, not an unforgeable receipt', b'Modified bytes, not an unforgeable receipt', 1)
        refused('changed-reference-class', lambda: builder.transform_record_source(changed_class))
        for settings in ({'hia.host-binding': True}, {'hia.host-binding': 'yes'},
                         {'hia.host-binding': ['true', 'false']}, {'hia.host-binding': 'true', 'hia.reference-wheel': 'true'}):
            refused('invalid-or-conflicting-selection:' + repr(settings), lambda s=settings: builder.selected(s))
        from tools import hia_wheel_backend
        metadata_root = output / 'prepared-metadata'; metadata_root.mkdir()
        prepared = hia_wheel_backend.prepare_metadata_for_build_wheel(str(metadata_root), {'hia.host-binding': 'true'})
        builder.validate_metadata(metadata_root / prepared)
        metadata_file = metadata_root / prepared / 'METADATA'
        extra_directory = metadata_root / prepared / 'unexpected'
        extra_directory.mkdir()
        refused('prepared-metadata-extra-directory', lambda: builder.validate_metadata(metadata_root / prepared))
        extra_directory.rmdir()
        metadata_file.write_bytes(metadata_file.read_bytes() + b'Unbound: metadata\n')
        refused('prepared-metadata-changed', lambda: builder.validate_metadata(metadata_root / prepared))
        refused('host-binding-editable', lambda: hia_wheel_backend.build_editable(str(output), {'hia.host-binding': 'true'}))

        with zipfile.ZipFile(wheel) as original:
            entries = [(entry, original.read(entry)) for entry in original.infolist()]
        for label, victim in (('archive-provider', builder.MODULE), ('archive-owner', extension.relative_to(site).as_posix()),
                              ('archive-record', distribution + '/RECORD')):
            directory = output / label; directory.mkdir()
            damaged = directory / wheel.name
            with zipfile.ZipFile(damaged, 'x') as archive_out:
                for entry, raw in entries:
                    archive_out.writestr(entry, raw + (b'!' if entry.filename == victim else b''))
            refused(label, lambda path=damaged: builder.verify_wheel(path, expected_profile=profile))

        duplicate_members = {entry.filename: raw for entry, raw in entries}
        duplicate_members[builder.PROFILE_MEMBER] = (
            b'{"schema":' + json.dumps(profile['schema']).encode() + b','
            + duplicate_members[builder.PROFILE_MEMBER].lstrip()[1:])
        if json.loads(duplicate_members[builder.PROFILE_MEMBER]) != profile:
            raise AssertionError('duplicate-key control changed the decoded expected profile')
        del duplicate_members[distribution + '/RECORD']
        duplicate_members[distribution + '/RECORD'] = builder.record_bytes(duplicate_members, distribution)
        duplicate_root = output / 'duplicate-profile-key'; duplicate_root.mkdir()
        duplicate_wheel = duplicate_root / wheel.name
        with zipfile.ZipFile(duplicate_wheel, 'x') as archive_out:
            for entry, _ in entries:
                archive_out.writestr(entry, duplicate_members[entry.filename])
        refused('archive-duplicate-profile-key-valid-record',
                lambda: builder.verify_wheel(duplicate_wheel, expected_profile=profile))

        def import_refusal(label, path, replacement):
            original = path.read_bytes()
            held = output / ('held-' + path.name)
            try:
                if replacement is None:
                    path.rename(held)
                else:
                    path.write_bytes(replacement)
                code = 'import sys; sys.path.insert(0, ' + repr(str(site)) + '); from hepta.hia_program import VerifiedProgram'
                command = run(label, ['-c', code], isolated=True, check=False, timeout=30)
                stderr = (output / (label + '.stderr')).read_text(errors='backslashreplace')
                if command['returncode'] == 0 or 'ImportError' not in stderr or 'host binding refused' not in stderr:
                    raise AssertionError('normal import did not refuse damaged native profile: ' + label)
                report['controls'].append({'label': label, 'refused': True, 'returncode': command['returncode'], 'stderr': stderr})
            finally:
                if replacement is None:
                    held.rename(path)
                else:
                    path.write_bytes(original)
            if snapshot(site) != baseline:
                raise AssertionError('installation was not exactly restored after refusal control')
        import_refusal('missing-installed-owner', extension, None)
        import_refusal('changed-installed-provider', site / builder.MODULE, (site / builder.MODULE).read_bytes() + b'\n# changed provider\n')
        changed_runtime = json.loads(builder.encoded(profile)); changed_runtime['runtime']['version'] = 'unmatched-runtime'
        import_refusal('changed-runtime-pin', site / builder.PROFILE_MEMBER, builder.encoded(changed_runtime))
        import_refusal('changed-installed-owner', extension, extension.read_bytes() + b'!')
        import_refusal('duplicate-installed-profile-key', site / builder.PROFILE_MEMBER,
                       duplicate_members[builder.PROFILE_MEMBER])
        verify_installed_record(site, distribution, builder.verify_wheel(wheel, expected_profile=profile))
        unchanged()
        report.update(passed=True, image=profile['artifacts']['image']['pin'],
                      installed_public_observation_pairs=len(children['native']['observations']),
                      original_public_tests_per_lane=children['native']['unittest']['run'],
                      native_old_record_body_calls=0, installed_payload_unchanged=True,
                      source_and_compiler_unchanged=True, strict_matching_cold_construction_qualified=not development,
                      elapsed_ns=time.monotonic_ns() - started)
        save(report_path, report)
        bundle = {'qualification': report, 'logs': {path.name: path.read_text(errors='backslashreplace')
                                                   for path in sorted(output.glob('*.std*'))}}
        with (output / 'evidence.json.gz').open('xb') as target:
            with gzip.GzipFile(filename='', mode='wb', fileobj=target, mtime=0) as stream:
                stream.write(builder.encoded(bundle))
        print(json.dumps({'passed': True, 'development_candidate': development, 'wheel': report['build']['wheel'],
                          'installed_record_rows': installed['rows'], 'gates': len(report['gate_reports']),
                          'public_pairs': report['installed_public_observation_pairs'], 'controls': len(report['controls'])}), flush=True)
        return report
    except BaseException as error:
        report.update(error=repr(error), traceback=traceback.format_exc())
        save(report_path, report)
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--reference-source', type=Path)
    parser.add_argument('--cc', default='cc')
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument('--cold-report', type=Path)
    choice.add_argument('--development', action='store_true')
    args = parser.parse_args()
    qualify(args.output, args.compiler, args.cold_report, development=args.development,
            reference_source=args.reference_source, cc=args.cc)
