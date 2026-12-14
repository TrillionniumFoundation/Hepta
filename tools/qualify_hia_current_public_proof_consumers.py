"""Observe native Q2 records and the original factory header phase.

Uses the complete original compiled entry points and native observer under
20-second / 1-MiB bounds. Installed Value lifecycle qualification stays separate.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import time
import traceback
from types import CodeType

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_public_proof_binding as binding
from tools import qualify_hia_selfhost as original
current = binding.compiler
SELF = 'tools/qualify_hia_current_public_proof_consumers.py'


def run(compiler_path, observer_path, output):
    output = Path(output).absolute()
    binding.require(not output.is_relative_to(ROOT), 'consumer output must be outside source')
    output.mkdir(mode=0o700, exist_ok=False)
    captured, calls, execution = {}, [], {}
    compiled_sources, checked_code = {}, set()
    prefix = str(ROOT) + '/'
    started = time.monotonic()
    profile = binding.load_profile(ROOT)
    record = {'schema': 'hepta.hia.current-public-proof-consumers.v1', 'passed': False,
        'scope': 'NATIVE_Q2_AND_FACTORY_HEADER_COMPONENTS_ONLY',
        'profile': {'path': binding.PROFILE, **binding.PROFILE_PIN},
        'original_abi_wall_limit_seconds': 20, 'original_abi_workspace_bytes': 1 << 20,
        'component_limit_seconds': 180, 'native_factory_lifecycle_qualified': False,
        'retained_object_builder_construction_qualified': False,
        **{name: False for name in binding.FALSE_CLAIMS}}

    def take(path):
        path = Path(path).absolute()
        row = current._read(path)
        binding.require(path not in captured or captured[path] == row, 'physical consumer input changed')
        captured[path] = row
        return row[0]

    def save():
        record.update(seconds=time.monotonic() - started, native_calls=len(calls),
            captured_inputs={str(path): binding.pin(row[0]) for path, row in sorted(captured.items())},
            executed_sources={name: dict(row, source=binding.pin(captured[ROOT / name][0]))
                              for name, row in sorted(execution.items())})
        (output / 'report.json').write_bytes(binding.canonical(record))
        (output / 'native-calls.json').write_bytes(binding.canonical(calls))

    compiler_path, observer_path = Path(compiler_path).absolute(), Path(observer_path).absolute()
    compiler, observer = take(compiler_path), take(observer_path)
    binding.require(binding.pin(compiler) == current.CURRENT_COMPILER, 'exact current compiler required')
    observer_receipt = json.loads(take(observer_path.parent / 'native-observer-build.json'))
    binding.require(observer_receipt['compiler_sha256'] == binding.pin(compiler)['sha256']
                    and observer_receipt['executable_sha256'] == binding.pin(observer)['sha256']
                    and observer_receipt['source_sha256'] == binding.pin(take(ROOT / 'examples/hia_bootstrap/native_observer_packer.hepta'))['sha256']
                    and observer_receipt['actual_compile_and_emit_inputs_match'] is True,
                    'complete native observer construction binding differs')
    record.update(compiler=binding.pin(compiler), native_observer=binding.pin(observer),
                  observer=binding.pin(take(ROOT / SELF)))
    for name in (binding.SELF, binding.PROFILE, binding.OBSERVATION, binding.CALLS, binding.DECLARATION):
        take(ROOT / name)

    def call(label, image, source, *, capacity=512, workspace=64, initial=None):
        binding.require(time.monotonic() - started < 180, 'consumer component deadline exhausted')
        image_raw = take(image)
        begin = time.monotonic()
        receipt, raw = original.invoke(output, label, image, source, capacity=capacity,
            workspace_size=workspace, workspace_fill=0, output_initial=initial, flat_observer=observer)
        binding.require(receipt['status'] == 'returned' and receipt['source_unchanged'] is True
                        and receipt['input_sha256'] == binding.pin(source)['sha256']
                        and receipt['image_sha256'] == binding.pin(image_raw)['sha256']
                        and receipt['runner_sha256'] == binding.pin(observer)['sha256']
                        and receipt['output_sha256'] == binding.pin(raw)['sha256']
                        and time.monotonic() - begin <= 20, 'native complete consumer observation differs')
        calls.append({'label': label, 'source': binding.pin(source), 'image': binding.pin(image_raw),
                      'output': binding.pin(raw), 'receipt': receipt})
        save()
        return receipt['core_u32'], raw


    def trace(frame, event, arg):
        if event != 'call' or not frame.f_code.co_filename.startswith(prefix):
            return
        code = frame.f_code
        name = code.co_filename[len(prefix):]
        module_name = frame.f_globals.get('__name__')
        module = sys.modules.get(module_name)
        namespace = module is not None and vars(module) is frame.f_globals
        if module is not None and not namespace:
            allowed = [({'id': 1, 'artifact': binding.FACADE, **profile[key][binding.FACADE]},)
                       for key in ('previous_products', 'current_products')]
            namespace = (name == binding.catalogs.AUTHOR and module is binding.catalogs.proof_author
                and code is module.source_program.__code__
                and set(frame.f_globals) == set(vars(module))
                and frame.f_globals['RESOURCES'] in allowed
                and all(key == 'RESOURCES' or frame.f_globals[key] is value
                        for key, value in vars(module).items()))
        current.require(module is not None and namespace
                        and Path(module.__file__).resolve(strict=True) == ROOT / name,
                        'actual proof execution escaped its physical module')
        row = execution.setdefault(name, {'module': module_name, 'calls': 0, 'definitions': {}})
        row['calls'] += 1
        if code not in checked_code:
            if name not in compiled_sources:
                raw = take(ROOT / name)
                compiled = compile(raw, str(ROOT / name), 'exec', dont_inherit=True, optimize=sys.flags.optimize)
                found = {}
                def visit(item):
                    if type(item) is CodeType:
                        found.setdefault((item.co_qualname, item.co_firstlineno), []).append(current._shape(item))
                        for value in item.co_consts:
                            visit(value)
                visit(compiled)
                compiled_sources[name] = found
            key = (code.co_qualname, code.co_firstlineno)
            current.require(current._shape(code) in compiled_sources[name].get(key, ()),
                            'actual complete proof function differs: ' + name + ':' + str(key))
            checked_code.add(code)
            row['definitions'][str(code.co_firstlineno) + ':' + code.co_qualname] = {
                'bytecode_sha256': sha256(code.co_code).hexdigest(), 'complete_nested_code_shape_checked': True}

    def compile_one(label, source):
        binding.require(time.monotonic() - started < 180, 'component compile deadline exhausted')
        begin = time.monotonic()
        image, receipt = original.compile_stage(output, label, compiler_path, source,
                                                flat_observer=observer)
        binding.require(time.monotonic() - begin <= 20, 'original native compile wall bound exceeded')
        image_raw = take(image)
        binding.require(receipt['input_sha256'] == binding.pin(source)['sha256']
                        and receipt['image_sha256'] == binding.pin(compiler)['sha256']
                        and receipt['produced_sha256'] == binding.pin(image_raw)['sha256'],
                        'complete actual source/compile/image observation differs')
        calls.append({'label': label, 'source': binding.pin(source), 'image': binding.pin(compiler),
                      'produced': binding.pin(image_raw), 'receipt': receipt})
        save()
        return image

    try:
        binding.require(sys.getprofile() is None, 'another execution observer is active')
        sys.setprofile(trace)
        images, rows = {}, {}
        for role, name in (('proof-catalog', binding.PROOF_CATALOG),
                           ('runtime-catalog', binding.RUNTIME_CATALOG), ('factory', binding.FACTORY)):
            raw = take(ROOT / name)
            old = binding.predecessor(name, raw, profile=profile)
            prior = compile_one(role + '-previous', old)
            first = compile_one(role + '-current-1', raw)
            second = compile_one(role + '-current-2', raw)
            binding.require(take(first) == take(second), 'two complete native consumer compilations differ')
            images[role] = prior, first, second
            rows[role] = {'path': name, 'previous_source': binding.pin(old), 'current_source': binding.pin(raw),
                          'previous_image': binding.pin(take(prior)), 'current_image': binding.pin(take(first)),
                          'two_native_compilations_equal': True}
        record['components'] = rows
        record['catalogs'] = {}
        for role, magic, count in (('proof-catalog', b'HIABPCQ2', 1), ('runtime-catalog', b'HIANGCQ2', 4)):
            prior, image, _ = images[role]
            observed = []
            for number in range(1, count + 1):
                wire = magic + struct.pack('<Q', number) + bytes(112)
                old_n, old_raw = call(role + '-old-record-' + str(number), prior, wire)
                new_n, new_raw = call(role + '-current-record-' + str(number), image, wire)
                binding.require(128 < old_n == new_n < 512
                                and struct.unpack_from('<Q', old_raw, 8)[0] == number,
                                'original complete Q2 response domain differs')
                product = (binding.FACADE if role == 'proof-catalog' else
                           binding.NORMALIZER if number == 1 else binding.SCALAR if number == 2 else None)
                expected = bytearray(old_raw)
                if product is not None:
                    before, after = (profile[key][product] for key in ('previous_products', 'current_products'))
                    binding.require(struct.unpack_from('<Q', old_raw, 16)[0] == before['bytes']
                                    and old_raw[64:96].hex() == before['sha256'], 'original Q2 product identity differs')
                    struct.pack_into('<Q', expected, 16, after['bytes'])
                    expected[64:96] = bytes.fromhex(after['sha256'])
                elif number == 3:
                    binding.require(old_raw[64:96].hex() == binding.RETAINED_FACTORY_BUILDER,
                                    'retained independent object builder differs')
                binding.require(new_raw == bytes(expected), 'complete Q2 response changed outside selected identity')
                observed.append({'record': number, 'previous': binding.pin(old_raw[:old_n]),
                                 'current': binding.pin(new_raw[:new_n]), 'complete_buffer_compared': True})
            good = magic + struct.pack('<Q', 1) + bytes(112)
            bad_magic = bytes([good[0] ^ 1]) + good[1:]
            reserved = good[:24] + b'\1' + good[25:]
            unknown = magic + struct.pack('<Q', count + 1) + bytes(112)
            cases = [('short', good[:-1], 512, 64, 0xfffffffd),
                     ('magic', bad_magic, 512, 64, 0xfffffffd),
                     ('reserved', reserved, 512, 64, 0xfffffffd),
                     ('unknown-record', unknown, 512, 64, 0xfffffffd),
                     ('workspace', good, 512, 63, 0xfffffffd),
                     ('output-capacity', good, 1, 64, 0xfffffffe)]
            for label, wire, capacity, workspace, status in cases:
                actual, raw = call(role + '-refuse-' + label, image, wire,
                                   capacity=capacity, workspace=workspace)
                binding.require(actual == status and raw == b'\xa5' * capacity,
                                'original Q2 refusal or no-write guarantee differs: ' + label)
            record['catalogs'][role] = {'records': observed, 'native_refusals': len(cases)}

        record['factory_headers'] = []
        for index, image in enumerate(images['factory']):
            initial = bytearray(b'\xa5' * (1 << 20))
            struct.pack_into('<2Q', initial, 128, 30, 0x100000)
            status, raw = call('factory-header-' + str(index), image, b'', capacity=1 << 20,
                               workspace=1 << 20, initial=bytes(initial))
            expected = bytearray(384)
            expected[:8] = b'HIAMVHC1'
            expected[128:136] = b'HIAMVEX3'
            for offset, value in ((8, 1), (72, 257), (200, (1 << 64) - 1), (216, 1)):
                struct.pack_into('<Q', expected, offset, value)
            hashes = ([binding.OLD_FACTORY_NORMALIZER, profile['previous_products'][binding.SCALAR]['sha256']]
                      if index == 0 else [profile['current_products'][binding.NORMALIZER]['sha256'],
                                          profile['current_products'][binding.SCALAR]['sha256']])
            expected[256:352] = b''.join(bytes.fromhex(value) for value in [*hashes, binding.RETAINED_FACTORY_BUILDER])
            binding.require(status == 7 and struct.unpack_from('<Q', raw, 128)[0] == 31
                            and raw[4096:4480] == bytes(expected), 'complete original factory header phase differs')
            record['factory_headers'].append({'source': 'previous' if index == 0 else 'current',
                'complete_header': binding.pin(raw[4096:4480]), 'complete_384_bytes_compared': True})
        for label, feedback in (('null-map', 0), ('negative-map', (1 << 64) - 4095)):
            initial = bytearray(b'\xa5' * (1 << 20))
            struct.pack_into('<2Q', initial, 128, 30, feedback)
            status, raw = call('factory-refuse-' + label, images['factory'][1], b'', capacity=1 << 20,
                               workspace=1 << 20, initial=bytes(initial))
            binding.require(status == 4 and struct.unpack_from('<Q', raw, 128)[0] == 100
                            and raw[4096:4480] == bytes(initial[4096:4480]),
                            'original invalid mapping refusal changed')
        sys.setprofile(None)
        binding.require(len(calls) == 36 and time.monotonic() - started < 180,
                        'complete original consumer call domain or deadline differs')
        binding.require(all(current._read(path) == row for path, row in captured.items())
                        and binding.load_profile(ROOT) == profile, 'immutable actual consumer inputs changed')
        record.update(passed=True, source_inputs_unchanged=True, actual_executed_function_code_verified=True,
                      original_complete_entry_points_executed=True, refusal_cases=14,
                      captured_inputs={str(path): binding.pin(row[0]) for path, row in sorted(captured.items())})
        save()
        print(json.dumps({'passed': True, 'native_calls': len(calls), 'seconds': record['seconds'],
                          'whole_cold_qualified': False}, sort_keys=True), flush=True)
        return record
    except BaseException as error:
        sys.setprofile(None)
        record.update(error=repr(error), traceback=traceback.format_exc())
        save()
        raise
    finally:
        sys.setprofile(None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--observer', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    run(args.compiler, args.observer, args.output)


if __name__ == '__main__':
    from tools import qualify_hia_current_public_proof_consumers as executing
    executing.main()

