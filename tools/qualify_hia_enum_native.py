"""Qualify the current single native enum entry and complete finite consumers.

The seven runtime stages and subject object emission are actual native HIA.
This component gate preserves original controls but issues no whole-source
cold, historical-suite, package or delivery qualification.
"""
from __future__ import annotations
import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys
from tools.qualify_hia_borrowed_native import Custody, completed, execute, ENV, canonical, pin
from tools.hia_enum_component_inputs import PathBuild
from tools import generate_hia_enum_release as release
from tools.generate_hia_enum_history import COMMIT, FIXTURE, PATHS
from tools.hia_retained_git_sources import read
from tools.hia_native_cold_preseed import ROOT_NAMES
from tools.generate_hia_typed_native_coordinator import author_adapter, elf_header
from tools.qualify_hia_scalar_helper_native import definitions
from tests.hia_enum_workspace_cases import positive_cases, negative_cases

ROOT = Path(__file__).resolve().parents[1]
CONTROL = 'tests/hia_enum_native_controls.py'
CONSUMER = 'tests/fixtures/hia_enum_workspace_consumer.c'
OLD = ('core_chain_workspace_json', 'core_chain_workspace', 'core_chain_workspace_materializer')


class Qualification:
    def __init__(self, output, inputs):
        self.root = ROOT.resolve(strict=True)
        self.output = Path(output).absolute()
        self.output.mkdir(mode=0o700, parents=True, exist_ok=False)
        self.calls = self.output / 'calls'
        self.calls.mkdir(mode=0o700)
        self.inputs = Path(inputs).resolve(strict=True)
        self.custody = Custody()
        self.report = {'schema': 'hepta.hia.enum-native-component.v1', 'passed': False,
            'builds': [], 'calls': [], 'positive_cases': [], 'negative_cases': [],
            'complete_original_suite_qualified': False, 'historical_qualification_transferred': False,
            'whole_cold_qualified': False, 'installation_qualified': False,
            'whole_native_delivery_qualified': False}
        self.save()

    def save(self):
        (self.output / 'REPORT.json').write_bytes(canonical(self.report))

    def owned(self, label, command, *, raw=None, cwd=None, timeout=30):
        child, owner = execute(command, cwd=cwd or self.output, env=ENV, output=self.calls,
                               label=label, raw=raw, timeout=timeout)
        self.report['calls'].append({'label': label, 'argv': command,
            'input': None if raw is None else pin(raw), 'stdout': pin(child.stdout),
            'stderr': pin(child.stderr), 'returncode': child.returncode, 'process_owner': owner})
        self.save()
        completed(child, owner)
        return child, owner

    def admitted_inputs(self):
        original = self.custody.read(self.inputs / 'report.json')
        value = json.loads(original)
        if (value.get('passed') is not True or value.get('terminal_custody_equal') is not True
                or value.get('complete_current_source_capture') is not True
                or value.get('whole_cold_qualified') is not False
                or value.get('whole_native_delivery_qualified') is not False
                or value.get('historical_qualification_reused') is not False):
            raise ValueError('explicit unqualified current component input report required')
        for path, expected in value['sources'].items():
            if pin(self.custody.read(self.root / path)) != expected:
                raise ValueError('actual nominal/public component source differs: ' + path)
        for row in value['invocations']:
            if row['returncode'] != 0 or row['stderr']['bytes'] != 0:
                raise ValueError('input construction contains a failed native call')
            completed(type('Child', (), {'returncode': row['returncode']})(), row['process_owner'])
            if pin(self.custody.read(row['executable'])) != row['executable_pin']:
                raise ValueError('actual input construction executable changed')
        self.nominal = self.inputs / 'products/hia-nominal-constructor'
        self.public = self.inputs / 'products/hia-public-selfhost'
        for name, path in (('nominal_component', self.nominal), ('public_component', self.public)):
            if pin(self.custody.read(path)) != value[name]['product']:
                raise ValueError('current component ELF differs')
        self.report['input_components'] = {'report': pin(original), 'report_path': str(self.inputs / 'report.json'),
            'nominal': value['nominal_component'], 'public': value['public_component'],
            'native_construction_invocations': len(value['invocations']),
            'same_current_complete_sources_checked': True,
            'complete_current_source_capture': True,
            'whole_cold_qualified': False, 'historical_qualification_transferred': False}
        self.save()

    def build(self):
        self.admitted_inputs()
        for path in (*release.SOURCES, release.RECIPE, FIXTURE, CONTROL, CONSUMER,
                     'tools/qualify_hia_enum_native.py', 'tools/hia_enum_component_inputs.py'):
            self.custody.read(self.root / path)
        self.retained = read(self.custody.read(self.root / FIXTURE), commit=COMMIT, paths=PATHS)
        for path in ('tests/hia_enum_workspace_cases.py', CONSUMER,
                     'examples/hia_bootstrap/core_enum_workspace.hepta',
                     'examples/hia_bootstrap/core_enum_workspace_json.hepta',
                     'examples/hia_bootstrap/core_enum_workspace_materializer.hepta'):
            if self.custody.read(self.root / path) != self.retained[path]:
                raise ValueError('complete original enum owner or case changed')
        author_dir = self.output / 'recipe-author'
        recipe = release.build_recipe(self.root, authoring_directory=author_dir)
        if recipe.binary() != self.custody.read(self.root / release.RECIPE):
            raise ValueError('complete current enum release DAG differs')
        adapter, holes, observations = author_adapter(self.output / 'product-author',
                                                     self.custody.read(self.root / release.ADAPTER))
        self.prefix, self.holes = elf_header() + adapter, holes
        self.report['independent_prefix_authoring'] = observations
        for module in tuple(sys.modules.values()):
            file = getattr(module, '__file__', None)
            if file is not None:
                path = Path(file).absolute()
                if path.is_relative_to(self.root) and path.suffix == '.py':
                    self.custody.read(path)
        self.head = subprocess.check_output(['git', '--no-replace-objects', '-C', str(self.root),
                                             'rev-parse', 'HEAD'], timeout=30).decode().strip()
        roots = []
        for name in ROOT_NAMES:
            path = self.root / 'native/bootstrap/linux-x86_64/bin' / name
            raw = self.custody.read(path)
            committed = subprocess.check_output(['git', '--no-replace-objects', '-C', str(self.root),
                'cat-file', 'blob', self.head + ':' + path.relative_to(self.root).as_posix()], timeout=30)
            if raw != committed:
                raise ValueError('current committed native root differs')
            roots.append({'name': name, 'path': str(path), **pin(raw)})
        root_receipt = self.output / 'roots.json'
        root_receipt.write_bytes(canonical({'source_head': self.head, 'bootstrap': roots}))
        self.custody.read(root_receipt)
        self.builders, products = [], []
        nominal = self.custody.read(self.nominal)
        for index in range(2):
            b = PathBuild(self.root, self.output / ('build-' + str(index + 1)), root_receipt, self.custody)
            images = [b.flat_path(path) for _, path in release.ROLES]
            for name in OLD:
                b.flat(name)
            packer = b.wide(b.flat_path(release.PACKER), 'enum-packer')
            frame = struct.pack('<8s15Q', release.CONTAINER_MAGIC, 6, 7, 4,
                                *map(len, images), len(nominal), 0, 0, 0, 0, 0)
            frame += b''.join(images) + nominal
            actual = b.invoke('complete-native-enum', packer, frame)
            expected = bytearray(self.prefix)
            cursor = len(expected)
            for index2, image in enumerate((*images, nominal)):
                at = 176 + holes[index2]
                struct.pack_into('<i', expected, at, cursor - at - 4)
                cursor += len(image)
            struct.pack_into('<I', expected, 176 + holes[7], len(nominal))
            struct.pack_into('<2Q', expected, 96, cursor, cursor)
            expected += b''.join(images) + nominal
            if actual != expected:
                raise ValueError('complete independent current enum ELF bytes differ')
            products.append(b.publish(release.OUTPUTS[0], actual, True))
            b.record.update(passed=True, complete_independent_elf_equal=True)
            b.save()
            self.builders.append(b)
            self.report['builds'].append({'path': str(b.output), 'product': pin(actual),
                'native_invocations': len(b.record['invocations']),
                'flats': {name + ':' + profile: pin(raw) for (name, profile), raw in b.flats.items()}})
            self.save()
        if (self.custody.read(products[0]) != self.custody.read(products[1])
                or self.builders[0].flats != self.builders[1].flats):
            raise ValueError('independent complete enum constructions differ')
        self.product = products[0]

    def controls(self):
        directory = self.output / 'retained-controls'
        directory.mkdir(mode=0o700)
        b = self.builders[0]
        names = {Path(path).stem for _, path in release.ROLES} | set(OLD)
        rows = {}
        for name in names:
            path = b.products_dir / (name + '-v1.flat')
            rows[name] = {'path': str(path), **pin(self.custody.read(path))}
        request = canonical({'schema': 'hepta.hia.enum-control-request.v1', 'images': rows})
        (directory / 'REQUEST.json').write_bytes(request)
        self.custody.read(directory / 'REQUEST.json')
        child, owner = self.owned('retained-original-controls',
            [sys.executable, '-I', '-S', '-B', str(self.root / CONTROL), str(self.root), str(directory),
             sha256(request).hexdigest()], cwd=directory, timeout=120)
        if child.returncode or child.stderr or not owner['preparation_completed']:
            raise ValueError('complete original finite enum controls failed')
        raw = self.custody.read(directory / 'REPORT.json')
        report = json.loads(raw)
        if (report['passed'] is not True or len(report['methods']) != 4 or len(report['entries']) != 38
                or report['source_commit'] != COMMIT
                or report['whole_original_suite_qualified'] is not False):
            raise ValueError('actual retained native control inventory differs')
        for row in report['entries']:
            if pin(self.custody.read(directory / row['output_path'])) != row['output_zlib']:
                raise ValueError('complete retained native output buffer changed')
        self.report['retained_controls'] = {'report': pin(raw), 'report_path': str(directory / 'REPORT.json'),
            'complete_original_methods': report['methods'], 'actual_native_entries': 38,
            'observations': report['observations'], 'whole_original_suite_qualified': False}
        self.save()

    def semantic_cases(self):
        from hepta.hia_public_program_selfhost import decode_packet
        self.custody.read(self.root / 'hepta/hia_public_program_selfhost.py')
        self.custody.read(self.root / 'tools/generate_hia_public_selfhost_cli.py')
        old = self.retained['tests/test_hia_enum_workspace_native.py']
        namespace = definitions(old, ('text_section',), {'struct': struct})
        consumer = self.output / 'independent-consumer'
        child, owner = self.owned('consumer-build', ['/usr/bin/gcc', '-B/usr/bin/', '-std=c11', '-O2', '-Wall',
            '-Wextra', '-Werror', str(self.root / CONSUMER), '-ldl', '-o', str(consumer)])
        if child.returncode or child.stderr:
            raise ValueError('complete original independent consumer did not build')
        self.custody.read(consumer)
        for label, document, profile in positive_cases():
            directory = self.output / ('case-' + label)
            directory.mkdir(mode=0o700)
            raw = json.dumps(document, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()
            child, owner = self.owned(label + '-native-workspace', [str(self.product)], raw=raw)
            if child.returncode or child.stderr or not child.stdout:
                raise ValueError('actual complete enum entry refused original positive: ' + label)
            core = child.stdout
            (directory / 'workspace.json').write_bytes(raw)
            (directory / 'core.json').write_bytes(core)
            child, owner = self.owned(label + '-native-object', [str(self.public)], raw=core)
            if child.returncode or child.stderr:
                raise ValueError('actual public HIA object owner refused enum Core: ' + label)
            (directory / 'public.receipt.bin').write_bytes(child.stdout)
            packet = decode_packet(child.stdout, {'returncode': child.returncode})
            obj = packet['object']
            if packet['action'] != 0 or packet['exports'] != ['main'] or struct.unpack_from('<HH', obj, 16) != (1, 62):
                raise ValueError('complete native object/export receipt differs')
            object_path, shared = directory / 'subject.o', directory / 'subject.so'
            object_path.write_bytes(obj)
            self.custody.read(object_path)
            child, owner = self.owned(label + '-oracle-link', ['/usr/bin/ld', '-shared', '-z', 'noexecstack',
                '-o', str(shared), str(object_path)])
            if child.returncode or child.stderr:
                raise ValueError('independent observer link failed')
            linked = self.custody.read(shared)
            text = namespace['text_section'](linked)
            child, owner = self.owned(label + '-original-C-consumer', [str(consumer), str(shared), profile])
            if child.returncode or child.stderr:
                raise ValueError('complete original independent C observations failed')
            observation = json.loads(child.stdout)
            if (observation['passed'] is not True or observation['calls'] != 1024
                    or len(observation['observations']) != 1024
                    or {r['low_u8'] for r in observation['observations']} != set(range(256))
                    or len({r['argument_u64'] for r in observation['observations']}) != 1024
                    or any(r['full_rax_u64'] != r['expected_u64'] for r in observation['observations'])
                    or bytes.fromhex(observation['loaded_text_before_hex']) != text
                    or bytes.fromhex(observation['loaded_text_after_hex']) != text
                    or not observation['loaded_rx_before'] or not observation['loaded_rx_after']):
                raise ValueError('complete actual 1024-call C observation differs')
            (directory / 'consumer.json').write_bytes(child.stdout)
            for path in directory.iterdir():
                self.custody.read(path)
            self.report['positive_cases'].append({'label': label, 'profile': profile,
                'input': pin(raw), 'core': pin(core), 'object': pin(obj), 'shared': pin(linked),
                'loaded_text': pin(text), 'consumer': pin(child.stdout), 'native_subject_calls': 1024,
                'whole_loaded_text_before_after_equal': True, 'original_consumer_unchanged': True})
            self.save()
        stages = {'framing': 1, 'types': 2, 'functions': 3, 'materializer': 4,
                  'nominal': 5, 'exports': 6, 'primitive': 7}
        for label, document, failed in negative_cases():
            raw = json.dumps(document, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()
            child, owner = self.owned(label + '-native-refusal', [str(self.product)], raw=raw)
            if child.returncode not in (2, 3) or child.stdout or len(child.stderr) < 32:
                raise ValueError('native enum entry failed to refuse without output: ' + label)
            magic, stage, status, diagnostic_size = struct.unpack_from('<8s3Q', child.stderr)
            if magic != b'HIATERR1' or stage != stages[failed] or len(child.stderr) != 32 + diagnostic_size:
                raise ValueError('complete native enum refusal boundary differs: ' + label)
            if failed == 'nominal':
                diagnostic = json.loads(child.stderr[32:])
                if (status not in (2, 3) or diagnostic.get('ok') is not False
                        or diagnostic.get('status') != 'error' or len(diagnostic.get('diagnostics', [])) != 1):
                    raise ValueError('actual complete nominal refusal omitted original diagnostic')
            elif diagnostic_size != 0:
                raise ValueError('earlier owner borrowed nominal diagnostic authority')
            self.report['negative_cases'].append({'label': label, 'input': pin(raw),
                'failed_stage': failed, 'stage': stage, 'status_u64': status,
                'returncode': child.returncode, 'stderr': pin(child.stderr), 'no_output_published': True})
            self.save()

    def finish(self):
        self.custody.verify()
        actual = subprocess.check_output(['git', '--no-replace-objects', '-C', str(self.root),
                                          'rev-parse', 'HEAD'], timeout=30).decode().strip()
        if actual != self.head:
            raise ValueError('current source HEAD changed during enum qualification')
        self.report.update(passed=True, source_base=self.head, product=pin(self.custody.read(self.product)),
            independent_constructions_equal=True, complete_terminal_custody_equal=True,
            native_construction_invocations=sum(row['native_invocations'] for row in self.report['builds']),
            owned_control_invocations=len(self.report['calls']),
            independent_C_native_subject_calls=sum(row['native_subject_calls'] for row in self.report['positive_cases']),
            custody=self.custody.report())
        self.save()
        return self.report


def qualify(output, inputs):
    current = Qualification(output, inputs)
    try:
        current.build()
        current.controls()
        current.semantic_cases()
        return current.finish()
    except BaseException as error:
        current.report['error'] = {'type': type(error).__name__, 'message': str(error)}
        current.save()
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    args = parser.parse_args()
    result = qualify(args.output, args.inputs)
    print(json.dumps({key: result[key] for key in ('passed', 'product', 'native_construction_invocations',
        'owned_control_invocations', 'independent_C_native_subject_calls', 'whole_native_delivery_qualified')}, sort_keys=True))
