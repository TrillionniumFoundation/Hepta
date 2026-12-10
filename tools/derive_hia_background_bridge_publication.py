"""Execute the current thirteen-product chain once, retaining every actual gate.

Run with Python -I -B from a clean complete Git checkout. Fetch the frozen root
carrier first: git fetch --no-tags --depth=2 origin
10d5d035788cf61cad9db5cb83063d4d0e777fa7. Supply the exact current --expected-head
and a new --output outside the source tree. --root-git-source may name a separate
read-only transport repository containing those same frozen Git objects.

The output is development evidence and thirteen freshly derived products, not
cold or installed qualification. No remote ref, committed source byte, budget,
assertion, trace mechanism or original reader is changed. Failure terminates
publication and retains the available original logs. Portable projection uses the original reader in
a separate sibling directory. These observers are complete-checkout CI support;
they are outside the installed, sdist and native source authorities.
"""
from __future__ import annotations

import argparse
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tarfile
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import export_hia_native_cold_bootstrap as original
from tools import project_hia_native_delivery as portable
from tools import hia_background_bridge_source_derivation as selected
from tools.build_hia_native_distribution import _wait_process_group, _cleanup_process_group

SELF = 'tools/derive_hia_background_bridge_publication.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
ROOT_CARRIER = '10d5d035788cf61cad9db5cb83063d4d0e777fa7'
ROOT_CARRIER_TREE = 'c4f2d17e55d1aba5a76bd28d264382873a704843'
ROOT_SOURCE = {'repository': 'TrillionniumFoundation/Hepta',
               'commit': '5622dafbcfa10ad0c6f99214994ee7dcf71523e0',
               'tree': '3987d656b5baf0138abe2ad8500f798a72bd45f5'}
ROOT_MANIFEST = 'native/bootstrap/linux-x86_64/manifest.json'
ROOT_MANIFEST_PIN = {'bytes': 3577, 'sha256': 'd1c78fa1aa7181b60dfa578ccbf9ec645045b4124ad0893a957fed5a9c648263'}
NATIVE_MANIFEST_PIN = {'bytes': 191657, 'sha256': '1d99f910aa4692064a34eaee3ab938c852cf59a4596e926c5e41a2993d244e4c'}
NATIVE_CONTRACT_PIN = {'bytes': 374601, 'sha256': 'a05c6df99378c44a1d28cd2601f2a4bc0eb4e824cbbcd34ee125a7473ec6e849'}
AUTHORITY_PROFILE = 'current-package-rank-status-1912-v1'
BORROWED_PROFILE = 'inline-read-guarded-word-c2-service-borrowed-u64-v1'
GENERATION_PROFILE = 'generation-borrowed-composites-v1'
OUTER_STAGE_SECONDS = 1800
REPORTS = ('preseed/report.json', 'preparation/report.json', 'authoring/report.json',
           'build/qualification.json', 'bootstrap.export.json', 'frontend/qualification.json')
need, pin, encoded = original.need, original.pin, original.json_bytes


def git(source, *arguments):
    return original.git(source, *arguments)


def object_hash(kind, raw):
    return sha1(kind.encode('ascii') + b' ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest()


def git_object(source, kind, expected):
    need(re.fullmatch('[0-9a-f]{40}', expected) is not None, 'exact Git object identity required')
    raw = git(source, 'cat-file', kind, expected)
    need(object_hash(kind, raw) == expected, 'complete historical Git object differs')
    return raw


def historical_file(source, name):
    listing = git(source, 'ls-tree', '-z', ROOT_CARRIER, '--', name).split(b'\0')
    need(len(listing) == 2 and not listing[1], 'one historical tree member required')
    meta, actual = listing[0].split(b'\t', 1)
    mode, kind, blob = meta.decode('ascii').split()
    need(actual.decode('ascii') == name and kind == 'blob'
         and mode == ('100755' if '/bin/' in name else '100644'),
         'historical root member kind/mode/path differs')
    raw = git_object(source, kind, blob)
    return raw, {'path': name, 'git_mode': mode, 'git_blob': blob, **pin(raw)}


def restore_original_roots(git_source, output):
    """Recover fixed original inputs, not an old qualification result."""
    git_source = original.physical(git_source, True)
    carrier = git_object(git_source, 'commit', ROOT_CARRIER)
    header = carrier.split(b'\n\n', 1)[0].decode('utf-8').splitlines()
    need([line[7:] for line in header if line.startswith('parent ')] == [ROOT_SOURCE['commit']]
         and [line[5:] for line in header if line.startswith('tree ')] == [ROOT_CARRIER_TREE],
         'original root carrier parent/tree differs')
    parent = git_object(git_source, 'commit', ROOT_SOURCE['commit'])
    parent_header = parent.split(b'\n\n', 1)[0].decode('utf-8').splitlines()
    need([line[5:] for line in parent_header if line.startswith('tree ')] == [ROOT_SOURCE['tree']],
         'original root source tree differs')
    manifest_raw, manifest_row = historical_file(git_source, ROOT_MANIFEST)
    need(pin(manifest_raw) == ROOT_MANIFEST_PIN, 'complete original bootstrap manifest differs')
    manifest = original.unique(manifest_raw)
    need(manifest['schema'] == 'hepta.hia.native-bootstrap-distribution.v1'
         and manifest['source'] == ROOT_SOURCE and manifest['target'] == 'linux-x86_64'
         and set(manifest['executables']) == set(original.BOOTSTRAP_NAMES),
         'original bootstrap manifest source/domain differs')
    output.mkdir(mode=0o700)
    rows, custody = [], []
    for name in original.ROOT_NAMES:
        expected = original.ORIGINAL_ROOT_PINS[name]
        need(manifest['executables'][name] == {'path': 'bin/' + name, **expected},
             'original seven-root manifest member differs')
        raw, row = historical_file(git_source, 'native/bootstrap/linux-x86_64/bin/' + name)
        need(pin(raw) == expected, 'original trusted root bytes differ: ' + name)
        path = output / name
        original.create(path, raw, 0o500)
        rows.append({'name': name, 'path': str(path), **pin(raw)})
        custody.append({'name': name, **row})
    original.create(output / 'original-manifest.json', manifest_raw, 0o400)
    receipt = {'schema': 'hepta.hia.native-cold-bootstrap-inputs.v1',
               'historical_qualification_reused': False, 'bootstrap': rows}
    original.create(output / 'original-roots.json', encoded(receipt), 0o400)
    record = {'schema': 'hepta.hia.background-bridge-original-root-custody.v1',
              'transport_repository': str(git_source), 'carrier_commit': ROOT_CARRIER,
              'carrier_commit_object': pin(carrier), 'carrier_tree': ROOT_CARRIER_TREE,
              'original_source': ROOT_SOURCE, 'parent_commit_object': pin(parent),
              'manifest': manifest_row, 'bootstrap': custody, 'root_count': 7,
              'historical_qualification_reused': False, 'whole_cold_qualified': False,
              'whole_native_delivery_qualified': False}
    original.create(output / 'custody.json', encoded(record), 0o400)
    return output / 'original-roots.json'


def hardware():
    result = {'cpu_count': os.cpu_count(), 'affinity': sorted(os.sched_getaffinity(0)),
              'load_average': os.getloadavg(), 'platform': sys.platform,
              'machine': os.uname().machine}
    for name in ('/proc/meminfo', '/proc/pressure/cpu', '/proc/pressure/memory',
                 '/proc/pressure/io', '/sys/fs/cgroup/cpu.max', '/sys/fs/cgroup/cpu.stat',
                 '/sys/fs/cgroup/memory.max'):
        path = Path(name)
        if path.is_file():
            result[name] = path.read_text()
    return result


class Observation:
    def __init__(self, source, expected_head, output, root_git_source):
        self.source, self.output = source, output
        self.capture = original.Capture()
        self.identity = original.git_identity(source)
        need(self.identity['head'] == expected_head and not self.identity['tracked_status'],
             'selected source is not the exact clean Git commit')
        self.inputs = original.Source(source, expected_head, self.capture)
        need(self.inputs.read(SELF) == EXECUTED_SOURCE, 'executing observer differs from selected Git source')
        self.inputs.read(selected.SELF)
        for name, module in sorted(tuple(sys.modules.items())):
            if name in ('tools', 'hepta') or name.startswith(('tools.', 'hepta.')):
                filename = getattr(module, '__file__', None)
                if filename is None:
                    continue
                path = Path(filename).absolute()
                need(path.is_relative_to(source), 'repository observer import escaped the selected source: ' + name)
                self.inputs.read(path.relative_to(source).as_posix())
        self.report = {'schema': 'hepta.hia.background-bridge-publication-observation.v1',
            'passed': False, 'status': 'started', 'source': str(source),
            'source_before': self.identity, 'source_after': None, 'output': str(output),
            'root_git_source': str(root_git_source), 'original_root_source': ROOT_SOURCE,
            'started_monotonic_ns': time.monotonic_ns(), 'commands': [],
            'native_source_count': 1912, 'native_manifest': NATIVE_MANIFEST_PIN,
            'native_contract': NATIVE_CONTRACT_PIN, 'native_root_count': 7,
            'bootstrap_publication_count': 9, 'frontend_publication_count': 4,
            'original_native_budget_seconds': 180, 'original_native_cleanup_seconds': 3,
            'original_construction_outer_seconds': 360, 'native_budget_override': False,
            'source_publication_performed': False, 'remote_references_changed': False,
            'target_or_successor_compiler_used_for_compilation': False,
            'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
            'installed_worker_qualified': False, 'retirement_qualified': False,
            'historical_qualification_reused': False,
            'source_inputs': self.inputs.inputs, 'capture': self.capture.rows}
        self.save()

    def save(self):
        # A failed filesystem write must retain the last complete observation.
        # This does not repair or relabel an original child observer's output.
        pending = self.output / 'observation.pending.json'
        try:
            with pending.open('xb') as stream:
                os.fchmod(stream.fileno(), 0o600)
                stream.write(encoded(self.report))
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(pending, self.output / 'observation.json')
        except BaseException:
            if pending.exists():
                pending.unlink()
            raise

    def run(self, label, program, arguments):
        need(re.fullmatch('[a-z][a-z0-9-]*', label), 'invalid stage label')
        raw = self.inputs.read(program)
        argv = [sys.executable, '-I', '-B', str(self.source / program), *map(str, arguments)]
        row = {'label': label, 'argv': argv, 'program': {'path': program, **pin(raw)},
               'started_monotonic_ns': time.monotonic_ns(), 'terminal': False,
               'outer_development_observer_seconds': OUTER_STAGE_SECONDS,
               'native_budget_override': False}
        self.report['commands'].append(row)
        self.report['status'] = label
        self.save()
        print('START_BRIDGE_PUBLICATION_STAGE', label, flush=True)
        child, terminal = None, False
        try:
            with (self.output / (label + '.stdout')).open('xb') as out, \
                 (self.output / (label + '.stderr')).open('xb') as err:
                child = subprocess.Popen(argv, cwd=self.source, stdout=out, stderr=err,
                                         start_new_session=True)
                row['pid'] = child.pid
                self.save()
                _wait_process_group(child, argv, row['started_monotonic_ns'] +
                                    OUTER_STAGE_SECONDS * 1000000000, OUTER_STAGE_SECONDS)
                terminal = True
        except BaseException as error:
            row['error'] = repr(error)
            if child is not None and not terminal:
                terminal = _cleanup_process_group(child, row)
            raise
        finally:
            row.update(returncode=None if child is None else child.returncode,
                       elapsed_ns=time.monotonic_ns() - row['started_monotonic_ns'],
                       process_group_terminal=terminal,
                       terminal=terminal and child is not None and child.returncode is not None)
            if row['terminal']:
                for stream in ('stdout', 'stderr'):
                    path = self.output / (label + '.' + stream)
                    row[stream] = pin(self.capture.read(path, maximum=67108864))
            self.save()
        need(row['terminal'] and row['returncode'] == 0, 'actual publication stage failed: ' + label)
        print('PASS_BRIDGE_PUBLICATION_STAGE', label, round(row['elapsed_ns'] / 1e9, 3), flush=True)

    def document(self, name):
        return original.unique(self.capture.read(self.output / name, maximum=8388608))

    def check_preparation(self):
        seeds = self.document('preseed/report.json')
        prep = self.document('preparation/report.json')
        captured = self.document('source-input/report.json')
        need(seeds['passed'] is True and len(seeds['sources']) == 16 and len(seeds['invocations']) == 61,
             'complete normal preseed invocation domain differs')
        need(selected.validate_preparation_selection(prep, self.source)
             and prep['base_commit'] == self.identity['head'] and prep['changed_sources'] == []
             and prep['changed_development_artifacts'] == [],
             'current native preparation changed committed inputs')
        need(captured['source_before'] == captured['source_after'] == self.identity
             and captured['all_git_blob_and_descriptor_bytes_verified'] is True,
             'native source capture is not bound to the selected Git source')
        before = self.capture.read(self.output / 'source-input/source-manifest.hiasxm', NATIVE_MANIFEST_PIN)
        after = self.capture.read(self.output / 'preparation/source-manifest.hiasxm', NATIVE_MANIFEST_PIN)
        need(before == after and prep['source_manifest'] == captured['manifest'] == NATIVE_MANIFEST_PIN,
             'complete prepared 1912-source manifest differs')
        need(original.manifest(before)['docs/HIA_SELFHOST_CORE_SUPPORT.json'] == NATIVE_CONTRACT_PIN,
             'committed pre-preparation contract differs')
        # The unchanged normal producer rewrites this output even when its bytes
        # are equal. Its before/after identities belong to separate real stages;
        # start terminal descriptor custody only after that authorized write.
        self.inputs.read('docs/HIA_SELFHOST_CORE_SUPPORT.json', NATIVE_CONTRACT_PIN)
        need(original.git_identity(self.source) == self.identity, 'source changed during preparation')

    def bind_delivery(self):
        for name in REPORTS:
            need(self.document(name)['passed'] is True, 'original stage did not pass: ' + name)
        frontend = self.document('frontend/qualification.json')
        need(frontend['source_before'] == frontend['source_after'] == self.identity
             and frontend['independent_rebuilds'] == 2 and frontend['complete_product_bytes_equal'] is True,
             'frontend is not an actual independent double construction')
        delivery = self.output / 'delivery'
        delivery.mkdir(mode=0o700)
        files = {}
        for source, prefix in ((self.output / 'bootstrap', 'native/bootstrap/linux-x86_64'),
                               (self.output / 'frontend/frontend', 'native/frontend/linux-x86_64')):
            for path in sorted(source.rglob('*')):
                info = path.lstat()
                if stat.S_ISDIR(info.st_mode):
                    continue
                need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, 'public product is not a single regular file')
                name = prefix + '/' + path.relative_to(source).as_posix()
                need(name in portable.MEMBERS and name not in files, 'public product domain or uniqueness differs')
                raw = self.capture.read(path)
                target = delivery / name
                target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                mode = 0o500 if '/bin/' in name else 0o400
                need(stat.S_IMODE(info.st_mode) == mode, 'original public product mode differs')
                original.create(target, raw, mode)
                need(self.capture.read(target, pin(raw)) == raw, 'delivered byte readback differs')
                files[name] = {**pin(raw), 'mode': mode,
                               'git_mode': '100755' if '/bin/' in name else '100644',
                               'git_blob': object_hash('blob', raw)}
        need(set(files) == set(portable.MEMBERS) and len(files) == 13, 'complete thirteen-product domain differs')
        archive = self.output / 'delivery.tar'
        archive_members(delivery, files, archive)
        result = {'schema': 'hepta.hia.native-source-derivation-delivery.v1', 'passed': True,
            'source': self.identity, 'source_derivation_only': True, 'whole_cold_qualified': False,
            'whole_native_delivery_qualified': False, 'historical_qualification_reused': False,
            'production_authority_changed': False, 'files': files,
            'archive': pin(self.capture.read(archive)),
            'reports': {name: pin(self.capture.read(self.output / name)) for name in REPORTS},
            'github_run_id': os.environ.get('GITHUB_RUN_ID'),
            'github_run_attempt': os.environ.get('GITHUB_RUN_ATTEMPT')}
        original.create(self.output / 'delivery-manifest.json', encoded(result), 0o400)
        self.report['delivery'] = {'manifest': pin(encoded(result)), 'files': files, 'archive': result['archive']}


def archive_members(root, files, archive):
    with tarfile.open(archive, 'x', format=tarfile.USTAR_FORMAT) as tar:
        for name in sorted(files):
            tar.add(root / name, arcname=name, recursive=False)
    with tarfile.open(archive, 'r:') as tar:
        members = tar.getmembers()
        need(len(members) == 13 and {m.name for m in members} == set(files), 'delivery archive domain differs')
        for member in members:
            need(member.isfile() and member.mode == files[member.name]['mode'], 'archived product kind/mode differs')
            raw = tar.extractfile(member).read()
            need(pin(raw) == {k: files[member.name][k] for k in ('bytes', 'sha256')}, 'archived product bytes differ')


def capture_portable_delivery(capture, root, projection):
    """Keep all projected files and their archive in terminal descriptor custody."""
    files = projection['files']
    need(type(files) is dict and set(files) == set(portable.MEMBERS),
         'portable thirteen-member inventory differs')
    delivery = root / 'delivery'
    names, directories = set(), set()
    expected_directories = {p.as_posix() for name in portable.MEMBERS
                            for p in Path(name).parents if p != Path('.')}
    for path in delivery.rglob('*'):
        info = path.lstat()
        name = path.relative_to(delivery).as_posix()
        if stat.S_ISDIR(info.st_mode):
            directories.add(name)
        else:
            need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1,
                 'portable member is not a single regular file')
            names.add(name)
    need(names == set(files) and directories == expected_directories,
         'actual portable member/directory inventory differs')
    for name, row in files.items():
        path = delivery / name
        raw = capture.read(path, row)
        mode = 0o500 if '/bin/' in name else 0o400
        need(stat.S_IMODE(path.lstat().st_mode) == row['mode'] == mode
             and row['git_mode'] == ('100755' if '/bin/' in name else '100644')
             and object_hash('blob', raw) == row['git_blob'],
             'portable product byte/mode/Git binding differs')
    archive = root / 'delivery.tar'
    archive_members(delivery, files, archive)
    archive_pin = pin(capture.read(archive))
    capture.verify()
    return {'path': str(root), 'files': files, 'archive': archive_pin}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--expected-head', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--root-git-source', type=Path)
    args = parser.parse_args()
    need(sys.flags.isolated == 1 and sys.dont_write_bytecode and sys.flags.optimize == 0,
         'run the complete observer with Python -I -B and assertions enabled')
    need(sys.platform == 'linux' and os.uname().machine == 'x86_64', 'original Linux x86-64 domain required')
    source = original.physical(args.source, True)
    need(source == ROOT and re.fullmatch('[0-9a-f]{40}', args.expected_head), 'exact executing source/head required')
    output = original.physical(args.output)
    projected = original.physical(output.with_name(output.name + '-portable'))
    for path in (output, projected):
        need(not path.exists() and not path.is_symlink()
             and not path.is_relative_to(source) and not source.is_relative_to(path),
             'new development output must not overlap the source')
    root_git = source if args.root_git_source is None else original.physical(args.root_git_source, True)
    need(not output.is_relative_to(root_git) and not root_git.is_relative_to(output),
         'root transport and development output overlap')
    output.mkdir(mode=0o700)
    observation = None
    started = time.monotonic_ns()
    try:
        observation = Observation(source, args.expected_head, output, root_git)
        original.create(output / 'hardware-before.json', encoded(hardware()), 0o400)
        receipt = restore_original_roots(root_git, output / 'original-roots')
        observation.report['original_root_receipt'] = {'path': str(receipt), **pin(receipt.read_bytes())}
        observation.save()
        common = ['--source', source]
        fixed = [*common, '--expected-head', args.expected_head,
                 '--expected-tree', observation.identity['tree']]
        run = observation.run
        run('source-input', 'tools/hia_current_source_derivation.py',
            ['capture-inputs', '--authority-profile', AUTHORITY_PROFILE, *fixed,
             '--output', output / 'source-input'])
        observation.capture.read(output / 'source-input/source-manifest.hiasxm', NATIVE_MANIFEST_PIN)
        run('preseed', 'tools/hia_native_cold_preseed.py',
            [*common, '--output', output / 'preseed', '--root-receipt', receipt])
        run('preparation', 'tools/hia_background_bridge_native_prepare.py',
            [*common, '--base', args.expected_head, '--preseed', output / 'preseed',
             '--output', output / 'preparation', '--frontend-vm-profile', BORROWED_PROFILE,
             '--native-source-profile', AUTHORITY_PROFILE,
             '--generation-composite-profile', GENERATION_PROFILE,
             '--background-bridge-profile', selected.PROFILE])
        observation.check_preparation()
        run('preparation-products', selected.SELF,
            ['capture-products', '--background-bridge-profile', selected.PROFILE,
             *common, '--expected-head', args.expected_head, '--preparation', output / 'preparation',
             '--source-input', output / 'source-input', '--output', output / 'preparation-products'])
        run('authoring', 'tools/author_hia_native_distribution_frontend.py',
            [*fixed, '--output', output / 'authoring'])
        run('construction', 'tools/hia_native_cold_construct.py',
            [*common, '--head', args.expected_head, '--preparation', output / 'preparation',
             '--preseed', output / 'preseed', '--output', output / 'build'])
        # Authenticate the extra bridge choice immediately before and after the
        # unchanged original export. Its complete old checks remain mandatory.
        observation.check_preparation()
        run('bootstrap-export', 'tools/export_hia_borrowed_u64_bootstrap.py',
            [*fixed, '--source-profile', BORROWED_PROFILE,
             '--preseed', output / 'preseed', '--preseed-sha256', pin((output / 'preseed/report.json').read_bytes())['sha256'],
             '--preparation', output / 'preparation', '--preparation-sha256', pin((output / 'preparation/report.json').read_bytes())['sha256'],
             '--build', output / 'build', '--build-sha256', pin((output / 'build/qualification.json').read_bytes())['sha256'],
             '--output', output / 'bootstrap'])
        observation.check_preparation()
        run('frontend', 'tools/construct_hia_native_distribution_frontend.py',
            [*fixed, '--bootstrap', output / 'bootstrap/bin',
             '--bootstrap-manifest', output / 'bootstrap/manifest.json',
             '--bootstrap-manifest-sha256', pin((output / 'bootstrap/manifest.json').read_bytes())['sha256'],
             '--initial-root-receipt', receipt, '--initial-root-receipt-sha256', pin(receipt.read_bytes())['sha256'],
             '--authoring-report', output / 'authoring/report.json',
             '--authoring-report-sha256', pin((output / 'authoring/report.json').read_bytes())['sha256'],
             '--output', output / 'frontend'])
        observation.bind_delivery()
        run('portable-projection', 'tools/project_hia_native_delivery.py',
            [*common, '--derivation', output, '--delivery', output / 'delivery',
             '--delivery-manifest', output / 'delivery-manifest.json',
             '--delivery-manifest-sha256', pin((output / 'delivery-manifest.json').read_bytes())['sha256'],
             '--output', projected])
        projection = original.unique(observation.capture.read(projected / 'projection-report.private.json'))
        need(projection['passed'] is True and projection['complete_inverse_bytes_equal'] is True
             and projection['all_eleven_other_members_bytes_modes_equal'] is True
             and projection['native_execution_performed'] is False
             and projection['qualification_transferred'] is False
             and projection['source'] == observation.identity, 'portable inverse/scope/source differs')
        published = capture_portable_delivery(observation.capture, projected, projection)
        observation.report.update(portable_projection_report=pin(encoded(projection)),
                                  portable_publication=published)
        observation.capture.verify()
        need(original.git_identity(source) == observation.identity, 'terminal selected source changed')
        observation.report.update(passed=True, status='thirteen-current-products-derived',
                                  full_source_bytes_preserved=True)
    except BaseException:
        if observation is not None:
            observation.report['error'] = traceback.format_exc()
        else:
            original.create(output / 'startup-failure.json', encoded({
                'passed': False, 'expected_head': args.expected_head, 'error': traceback.format_exc(),
                'whole_cold_qualified': False, 'whole_native_delivery_qualified': False}), 0o400)
        raise
    finally:
        if observation is not None:
            observation.report['elapsed_ns'] = time.monotonic_ns() - started
            observation.report['source_after'] = original.git_identity(source)
            observation.save()
    print('CURRENT_BRIDGE_THIRTEEN_PRODUCTS_PASS', args.expected_head,
          pin((output / 'observation.json').read_bytes())['sha256'], flush=True)


if __name__ == '__main__':
    main()
