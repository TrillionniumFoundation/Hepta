"""Execute the finite borrowed ABI through independently built native owners.

This component gate retains raw owned-process receipts and actual full native
bytes. Its Python controller and isolated ABI observer are development tools;
the delivered five-owner compiler and its release DAG are HIA products.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import signal
import struct
import subprocess
import sys
import time

from tools.hia_native_cold_preseed import Builder, ROOT_NAMES, pin
from tools.hia_native_prepare_process import capture as execute
from tools import generate_hia_borrowed_pipeline as author
from tools import generate_hia_borrowed_release as release
from tools import hia_borrowed_pipeline_cases as cases
from tools.generate_hia_borrowed_history import FIXTURE
from tests.hia_borrowed_pipeline_observer import capture, require

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/qualify_hia_borrowed_native.py'
OBSERVER = 'tests/hia_borrowed_pipeline_observer.py'
ENV = {'PATH': '', 'LANG': 'C', 'LC_ALL': 'C'}


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n').encode()


class Custody:
    def __init__(self):
        self.records = {}

    def read(self, path):
        path = Path(path).absolute()
        held = capture(path, 16 << 20)
        if path in self.records:
            require(held == self.records[path], 'complete component source or artifact changed: ' + str(path))
        else:
            self.records[path] = held
        return held[0]

    def verify(self):
        for path in tuple(self.records):
            self.read(path)

    def report(self):
        return {str(path): {**pin(row[0]), 'file_stat': row[1], 'parent_identities': row[2]}
                for path, row in self.records.items()}


def completed(child, owner):
    expected = 'OWNED_PROCESS_COMPLETED' if child.returncode == 0 else 'QUALIFICATION_FAILED'
    require(type(child.returncode) is int and owner.get('status') == expected
            and owner.get('supervisor_returncode') == (0 if child.returncode == 0 else 1)
            and owner.get('returncode') == child.returncode
            and owner.get('timed_out') is False
            and owner.get('exit_observed_before_deadline') is True
            and owner.get('cleanup', {}).get('complete') is True
            and owner.get('cleanup', {}).get('observed_echild') is True
            and owner.get('terminated_descendants') == 0,
            'actual process did not close inside its original work and cleanup budgets')


class NativeBuild(Builder):
    def __init__(self, root, output, receipt, custody):
        self.custody = custody
        super().__init__(root, output, receipt)

    def source_bytes(self, role):
        name = 'examples/hia_bootstrap/' + role + '.hepta'
        raw = self.custody.read(self.source / name)
        identity = pin(raw)
        require(name not in self.record['sources'] or self.record['sources'][name] == identity,
                'native component source identity changed')
        self.record['sources'][name] = identity
        return raw

    def invoke(self, label, executable, raw, arguments=(), timeout=30):
        key = '%03d-' % len(self.record['invocations']) + label
        executable_bytes = self.custody.read(executable)
        started = time.monotonic_ns()
        child, owner = execute([str(executable), *arguments], cwd=self.output, env=ENV,
                              output=self.calls, label=key, raw=raw, timeout=timeout)
        self.record['invocations'].append({'label': label, 'executable': str(executable),
            'executable_pin': pin(executable_bytes), 'input': pin(raw), 'stdout': pin(child.stdout),
            'stderr': pin(child.stderr), 'arguments': list(arguments), 'returncode': child.returncode,
            'elapsed_ns': time.monotonic_ns() - started, 'process_owner': owner})
        self.save()
        self.custody.read(executable)
        completed(child, owner)
        require(child.returncode == 0 and not child.stderr and owner['preparation_completed'],
                'actual native construction failed: ' + label)
        print('NATIVE_BORROWED', self.output.name, label, len(child.stdout), flush=True)
        return child.stdout

    def construct_borrowed(self, prefix, holes):
        names = (*author.SOURCES, author.PACKER, *release.ADDITIONAL)
        flats = {name: self.flat(Path(name).stem) for name in names}
        images = [flats[name] for name in author.SOURCES]
        packer = flats[author.PACKER]
        wide = self.tool('native_controller_filter_packer', 'v1')
        packed = self.invoke('wide-borrowed-packer', wide,
                             b'HIAFLT01' + struct.pack('<Q', len(packer)) + packer)
        native_packer = self.publish('borrowed-packer', packed, True)
        frame = struct.pack('<8Q', author.MAGIC, len(images), *map(len, images), 0) + b''.join(images)
        actual = self.invoke('native-borrowed-workspace', native_packer, frame)
        expected, offset = bytearray(prefix), len(prefix)
        for role, raw in zip(author.ROLES, images, strict=True):
            struct.pack_into('<i', expected, holes[role], offset - holes[role] - 4)
            offset += len(raw)
        struct.pack_into('<2Q', expected, 96, offset, offset)
        expected += b''.join(images)
        require(actual == expected, 'complete independently assembled native product differs')
        path = self.publish(release.OUTPUTS[0], actual, True)
        self.record.update(passed=True, complete_independent_elf_equal=True,
                           complete_flat_images={name: pin(raw) for name, raw in flats.items()})
        self.save()
        return path, flats


def qualify(output):
    root = ROOT.resolve(strict=True)
    output = Path(output).absolute()
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    calls = output / 'calls'
    calls.mkdir(mode=0o700)
    custody = Custody()
    report = {'schema': 'hepta.hia.borrowed-native-component.v1', 'passed': False,
              'source': str(root), 'native_builds': [], 'compilations': [], 'observations': [],
              'refusals': [], 'historical_qualification_transferred': False,
              'whole_cold_qualified': False, 'installation_qualified': False,
              'whole_native_delivery_qualified': False}
    def save():
        (output / 'REPORT.json').write_bytes(canonical(report))
    save()
    try:
        for name in (*release.SOURCES, release.RECIPE, FIXTURE, SELF, OBSERVER):
            custody.read(root / name)
        require(custody.read(root / release.RECIPE) == release.build_recipe(root).binary(),
                'actual borrowed native release DAG differs from its author')
        prefix, holes = author.template(root)
        positive, slot_values = cases.positives(root)
        negatives, observations = cases.refusals(root), cases.observations(slot_values)
        require(len(positive) == 5 and len(observations) == 13 and len(negatives) == 13,
                'complete finite borrowed fixture inventory differs')
        for module in tuple(sys.modules.values()):
            filename = getattr(module, '__file__', None)
            if filename is not None:
                path = Path(filename).absolute()
                if path.is_relative_to(root) and path.suffix == '.py':
                    custody.read(path)
        head = subprocess.check_output(['git', '--no-replace-objects', '-C', str(root),
                                        'rev-parse', 'HEAD'], timeout=30).decode().strip()
        roots = []
        for name in ROOT_NAMES:
            relative = 'native/bootstrap/linux-x86_64/bin/' + name
            path = root / relative
            raw = custody.read(path)
            actual = subprocess.check_output(['git', '--no-replace-objects', '-C', str(root),
                                              'cat-file', 'blob', head + ':' + relative], timeout=30)
            require(raw == actual, 'complete current committed native root differs')
            roots.append({'name': name, 'path': str(path), **pin(raw)})
        receipt = output / 'roots.json'
        receipt.write_bytes(canonical({'bootstrap': roots, 'source_head': head}))
        custody.read(receipt)
        products, image_sets = [], []
        for index in range(2):
            builder = NativeBuild(root, output / ('build-' + str(index + 1)), receipt, custody)
            product, images = builder.construct_borrowed(prefix, holes)
            products.append(product)
            image_sets.append(images)
            report['native_builds'].append({'directory': str(builder.output),
                'native_calls': len(builder.record['invocations']), 'product': pin(custody.read(product)),
                'complete_flat_images': {name: pin(raw) for name, raw in images.items()}})
            save()
        require(image_sets[0] == image_sets[1] and custody.read(products[0]) == custody.read(products[1]),
                'two actual independent native construction results differ')
        payloads = {}
        for label, (workspace, entry, index) in positive.items():
            raw = canonical(workspace)
            child, owner = execute([str(products[0]), entry], cwd=output, env=ENV, output=calls,
                                  label='compile-' + label, raw=raw, timeout=30)
            row = {'label': label, 'input': pin(raw), 'entry': entry, 'entry_module_index': index,
                   'stdout': pin(child.stdout), 'stderr': pin(child.stderr), 'returncode': child.returncode,
                   'process_owner': owner}
            report['compilations'].append(row)
            save()
            completed(child, owner)
            require(owner['preparation_completed'] and child.returncode == 0 and not child.stderr
                    and len(child.stdout) >= 4352, 'native borrowed workspace compilation failed: ' + label)
            path = output / ('payload-' + label + '.bin')
            path.write_bytes(child.stdout)
            custody.read(path)
            payloads[label] = path, index
        for label, source, buffer, scalars, expected, trap in observations:
            directory = output / label
            directory.mkdir(mode=0o700)
            buffer_path = directory / 'owned-input.bin'
            buffer_path.write_bytes(buffer)
            payload, index = payloads[source]
            def binding(path):
                return {'path': str(path), **pin(custody.read(path))}
            request = {'schema': 'hepta.hia.borrowed-pipeline-owned-observation.v1',
                       'payload': binding(payload), 'buffer': binding(buffer_path),
                       'producer': binding(products[0]), 'scalars_u64': scalars,
                       'expected_u64': expected, 'entry_module_index': index, 'expected_sigill': trap}
            raw = canonical(request)
            request_path = directory / 'REQUEST.json'
            request_path.write_bytes(raw)
            custody.read(request_path)
            child, owner = execute([sys.executable, '-I', '-S', '-B', str(root / OBSERVER),
                                   str(request_path), sha256(raw).hexdigest()], cwd=directory,
                                  env=ENV, output=calls, label='observe-' + label, timeout=5)
            row = {'label': label, 'returncode': child.returncode, 'stdout': pin(child.stdout),
                   'stderr': pin(child.stderr), 'process_owner': owner, 'expected_sigill': trap}
            report['observations'].append(row)
            save()
            completed(child, owner)
            if trap:
                require(child.returncode == -signal.SIGILL and not child.stdout and not child.stderr,
                        'actual borrowed bounds/shift trap differs: ' + label)
                row['status'] = 'EXPECTED_SIGILL'
            else:
                require(owner['preparation_completed'] and child.returncode == 0 and not child.stderr,
                        'actual borrowed callable failed: ' + label)
                value = json.loads(child.stdout)
                require(value['status'] == 'MATCH' and value['actual_u64'] == expected
                        and value['logical_arguments'] == len(scalars) + 1
                        and value['payload_sha256'] == request['payload']['sha256']
                        and value['producer_sha256'] == request['producer']['sha256']
                        and value['whole_native_delivery_qualified'] is False,
                        'complete actual borrowed observation differs')
                row.update(status='MATCH', observation=value)
            custody.verify()
        os_entry = output / 'os-entry-trap.elf'
        os_entry.write_bytes(custody.read(payloads['f15'][0]))
        os_entry.chmod(0o500)
        custody.read(os_entry)
        adapter = ('import os,resource;resource.setrlimit(resource.RLIMIT_CORE,(0,0));'
                   'os.execve(' + repr(str(os_entry)) + ',[' + repr(str(os_entry)) + '],{})')
        child, owner = execute([sys.executable, '-I', '-S', '-B', '-c', adapter],
                               cwd=output, env=ENV, output=calls, label='os-entry-trap', timeout=5)
        report['os_entry'] = {'returncode': child.returncode, 'stdout': pin(child.stdout),
                              'stderr': pin(child.stderr), 'process_owner': owner}
        save()
        completed(child, owner)
        require(child.returncode == -signal.SIGILL and not child.stdout and not child.stderr,
                'borrowed ELF OS entry did not remain the independent trap entry')
        for label, workspace, entry in negatives:
            raw = canonical(workspace)
            child, owner = execute([str(products[0]), entry], cwd=output, env=ENV, output=calls,
                                  label='refuse-' + label, raw=raw, timeout=30)
            report['refusals'].append({'label': label, 'input': pin(raw), 'entry': entry,
                'returncode': child.returncode, 'stdout': pin(child.stdout), 'stderr': pin(child.stderr),
                'process_owner': owner})
            save()
            completed(child, owner)
            require(type(child.returncode) is int and child.returncode != 0 and not child.stdout,
                    'native borrowed finite profile accepted an undeclared input: ' + label)
        custody.verify()
        require(subprocess.check_output(['git', '--no-replace-objects', '-C', str(root),
                                         'rev-parse', 'HEAD'], timeout=30).decode().strip() == head,
                'source HEAD changed during native component qualification')
        report.update(passed=True, product=pin(custody.read(products[0])), source_head=head,
                      independent_builds_equal=True, complete_source_recapture_equal=True,
                      actual_native_calls=sum(row['native_calls'] for row in report['native_builds'])
                          + len(positive) + len(observations) + len(negatives) + 1,
                      source_and_artifact_custody=custody.report())
        save()
        return report
    except BaseException as error:
        report['error'] = {'type': type(error).__name__, 'message': str(error)}
        save()
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = qualify(args.output)
    print(json.dumps({key: result[key] for key in ('passed', 'product', 'actual_native_calls',
                     'independent_builds_equal', 'complete_source_recapture_equal',
                     'whole_native_delivery_qualified')}, sort_keys=True))
