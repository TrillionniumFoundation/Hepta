"""Execute the complete current 99-input NDU policy and original eight-member reader.

The old host module and its contract pins remain exact. A private namespace
selects the explicitly frozen current contract; every original function code
object and complete native member comparison is retained. This is a component
qualification, not a wheel, cold build, installed runtime or native DAG pass.
"""
from __future__ import annotations

import argparse
import ctypes
from hashlib import sha256
import io
import json
from pathlib import Path
import stat
import struct
import sys
import time
from types import FunctionType
import zipfile

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_ndu_compiler_binding as current

SELF = 'tools/qualify_hia_current_ndu_package_policy.py'
HOST = 'tools/hia_ndu_package.py'


def build(compiler_path, products_path, output):
    from tools import hia_ndu_package as original
    from tools import qualify_hia_selfhost as compilation
    from tools.build_hia_source_build import _check_compile_receipt
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    selected = current.load_profile()
    current.prepare()
    output = Path(output).absolute()
    current.require(not output.is_relative_to(ROOT), 'native package observation must be outside source')
    output.mkdir(mode=0o700, exist_ok=False)
    started = time.monotonic()
    held, calls = {}, []
    report = {'schema': 'hepta.hia.current-ndu-native-package-policy.v1', 'passed': False,
              'scope': 'CURRENT_COMPONENT_PACKAGE_POLICY_ONLY',
              'input_limit': original.INPUT_LIMIT, 'output_limit': original.OUTPUT_LIMIT,
              'work_bytes': original.WORK_BYTES, 'abi_calls': calls,
              **{name: False for name in current.FALSE_CLAIMS}}

    def save():
        report['seconds'] = time.monotonic() - started
        (output / 'report.json').write_bytes(current.canonical(report))

    def take(path):
        path = Path(path).absolute()
        value = current.compiler._read(path)
        if path in held:
            current.require(held[path] == value, 'physical NDU package input changed: ' + str(path))
        held[path] = value
        return value[0]

    class Capture:
        def verify_unchanged(self):
            current.require(all(current.compiler._read(path) == row for path, row in held.items()),
                            'complete actual NDU package input changed')

    class ObservedImage:
        def __init__(self, native):
            self.native = native

        def _entry(self, source, size, target, capacity, work, work_size):
            wire = ctypes.string_at(source, size)
            row = {'ordinal': len(calls), 'input': current.pin(wire),
                   'output_capacity': capacity, 'work_bytes': work_size, 'status': 'intent'}
            calls.append(row)
            save()
            begin = time.monotonic()
            used = self.native._entry(source, size, target, capacity, work, work_size)
            result = ctypes.string_at(target, used) if 0 <= used <= capacity else b''
            (output / ('abi-' + str(row['ordinal']) + '.output.bin')).write_bytes(result)
            row.update(status='returned', result=used, output=current.pin(result), seconds=time.monotonic() - begin)
            save()
            return used

    try:
        compiler_raw = take(compiler_path)
        current.require(current.pin(compiler_raw) == current.compiler.CURRENT_COMPILER,
                        'complete current native compiler differs')
        raw = take(ROOT / HOST)
        current.compiler._verify_module(original, raw)
        current.compiler._verify_module(compilation, take(ROOT / 'tools/qualify_hia_selfhost.py'))
        current.compiler._verify_module(sys.modules[__name__], take(ROOT / SELF))
        report.update(observer=current.pin(take(ROOT / SELF)), original_host=current.pin(raw),
                      profile={'path': current.PROFILE, **current.PROFILE_PIN}, compiler=current.pin(compiler_raw))
        rank = take(ROOT / current.RANK)
        current.require(current.pin(rank) == selected['relations'][current.RANK]['after'],
                        'explicit complete current NDU rank contract required')
        contracts = (original.CONTRACTS[0], (current.RANK, sha256(rank).hexdigest()))
        scope = current._scope(original, raw, {'CONTRACTS': contracts})
        for name, value in vars(original).items():
            if type(value) is FunctionType and value.__globals__ is vars(original):
                current.require(scope[name].__code__ is value.__code__, 'original complete host function code changed')
        policy = take(ROOT / current.POLICY)
        current.require(current.pin(policy) == selected['relations'][current.POLICY]['after'],
                        'complete current native package policy differs')
        previous = current.predecessor(current.POLICY, policy, profile=selected)
        current.require(current.select_policy(previous) == policy, 'original complete package author replay differs')
        images, receipts = [], []
        for ordinal in (1, 2):
            directory = output / ('compilation-' + str(ordinal))
            directory.mkdir(mode=0o700)
            path, receipt = compilation.compile_stage(directory, 'ndu-policy', compiler_path, policy)
            image_raw = take(path)
            _check_compile_receipt(receipt, compiler=compiler_raw, source=policy, produced=image_raw)
            images.append(image_raw)
            receipts.append(receipt)
        current.require(images[0] == images[1], 'two complete native policy compilations differ')
        image = ObservedImage(NativeHiaJsonImage(images[0], sha256(images[0]).hexdigest()))
        products = {row[1]: take(Path(products_path) / row[1]) for row in original.MEMBERS}
        construction = current.checked_observation(current.default_read, selected)
        current.require({name: current.pin(value) for name, value in products.items()} == construction['publications'][0],
                        'complete actual component products differ from observation')
        files, captured_sources = {}, {}
        for name, _ in contracts:
            captured_sources[name] = take(ROOT / name)
        for contract in tuple(captured_sources.values()):
            for name in json.loads(contract)['source_files']:
                captured_sources[name] = take(ROOT / name)
        files = scope['source_members'](captured_sources, {})
        current.require(len(files) == 91, 'complete original source-member domain differs')
        wire = scope['package_input'](products, files)
        (output / 'valid-input.bin').write_bytes(wire)
        capture = Capture()
        members = object.__new__(original.NativePackageMembers)
        initialize = original.NativePackageMembers.__init__
        private_initialize = FunctionType(initialize.__code__, scope, initialize.__name__,
                                           initialize.__defaults__, initialize.__closure__)
        private_initialize.__kwdefaults__ = initialize.__kwdefaults__
        current.require(private_initialize.__code__ is initialize.__code__, 'complete original native member gate changed')
        private_initialize(members, image, products, files, capture,
                           source={'path': current.POLICY, **current.pin(policy)}, receipt=receipts[0])
        current.require(type(members) is original.NativePackageMembers and len(members.members) == 8,
                        'original complete native member reader did not execute')
        capacity = members.report['output_bytes']
        entries, at = [], 32
        for ordinal in range(99):
            index, namesize, size = struct.unpack_from('<3Q', wire, at)
            start = at + 24 + namesize
            entries.append((wire[at + 24:start].decode(), start, size))
            at = start + size
            current.require(index == ordinal, 'original package input ordinal differs')
        current.require(at == len(wire), 'complete original 99-entry frame differs')
        cases = []
        for label, index in (('changed-native-product', 0), ('changed-rank-contract', 9),
                             ('changed-current-core-source', next(i for i, row in enumerate(entries)
                                 if row[0].endswith('/core_admission.hepta')))):
            damaged = bytearray(wire)
            start, size = entries[index][1:]
            damaged[start + size - 1] ^= 1
            cases.append((label, bytes(damaged), 17))
        damaged = bytearray(wire)
        struct.pack_into('<Q', damaged, 16, 98)
        cases.extend((('wrong-inventory-count', bytes(damaged), 16), ('truncated-frame', wire[:-1], 16)))
        report['refusals'] = []
        for label, damaged, expected in cases:
            source, target = ctypes.create_string_buffer(damaged, len(damaged)), ctypes.create_string_buffer(capacity)
            work = ctypes.create_string_buffer(original.WORK_BYTES)
            status = image._entry(source, len(damaged), target, capacity, work, original.WORK_BYTES)
            current.require(status == expected and target.raw == bytes(capacity),
                            'native policy did not refuse before publication: ' + label)
            report['refusals'].append({'case': label, 'status': status, 'no_publication': True})
        zipped = io.BytesIO()
        with zipfile.ZipFile(zipped, 'w', compression=zipfile.ZIP_STORED) as archive:
            for name in members.members:
                info = zipfile.ZipInfo(name)
                info.create_system = 3
                info.external_attr = (stat.S_IFREG | 0o644) << 16
                archive.writestr(info, b'component mode observation')
        zipped = zipped.getvalue()
        at = zipped.index(b'PK\x01\x02')
        checked_modes = []
        for name in members.members:
            namesize, extrasize, commentsize = struct.unpack_from('<3H', zipped, at + 28)
            size = 46 + namesize + extrasize + commentsize
            central = zipped[at:at + size]
            current.require(central[46:46 + namesize].decode() == name, 'actual central entry name differs')
            changed = members.patch_central(name, central)
            checked_modes.append({'name': name, 'before': current.pin(central), 'after': current.pin(changed)})
            at += size
        capture.verify_unchanged()
        current.compiler._verify_module(original, raw)
        current.require(original.CONTRACTS[1][1] == current.OLD_RANK['sha256'], 'original host contract pins changed')
        report.update(passed=True, native_gate_original_code_object=True, original_host_pins_unchanged=True,
                      original_99_input_8_publication_comparisons_retained=True,
                      independent_policy_compilations=2, policy=current.pin(policy), image=current.pin(images[0]),
                      compile_receipts=receipts, input=current.pin(wire), package=members.report,
                      checked_central_modes=checked_modes, source_inputs_unchanged=True)
    finally:
        report['captured_inputs'] = {str(path): current.pin(row[0]) for path, row in sorted(held.items())}
        save()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--products', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = build(args.compiler, args.products, args.output)
    print(json.dumps({'passed': report['passed'], 'abi_calls': len(report['abi_calls']),
                      'seconds': report['seconds']}, sort_keys=True))


if __name__ == '__main__':
    from tools.qualify_hia_current_ndu_package_policy import main as selected_main
    selected_main()
