"""Reconstruct current public proof with the complete retained native producer.

The original inner producer code, module checks, wrapper identities, repeated
native pack comparisons and 16 MiB publication bound remain unchanged. This
separate observer records physical source and actual execution identity;
historical clean-commit, cold and release qualifications are not transferred.
"""
from __future__ import annotations
import argparse
from copy import deepcopy
from hashlib import sha256
import gzip
import json
from pathlib import Path
import struct
import sys
import time
from types import CodeType, FunctionType

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_compiler_source_successor as current

SELF = 'tools/qualify_hia_current_public_proof_binding.py'
ORIGINAL = 'tools/build_hia_current_constructor_consumers.py'
ORIGINAL_PIN = {'bytes': 17939, 'sha256': '266232bd30ce52b5687e9d594d053aa8ecc1c41f1fd4314e80c01f3d0dc3b3aa'}


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def build(compiler_path, builder_path, normalizer_path, output):
    from tools import build_hia_current_constructor_consumers as original
    from tools import generate_hia_proof_native_release as proof
    from tools import generate_hia_native_filter as filters
    from tools.build_hia_source_build import _run_captured, _compiled_sources, _named_source_request
    from tools.build_hia_native_store_release import NativeReleaseSources
    from tools import hia_current_ndu_compiler_binding as ndu
    output = Path(output).absolute()
    current.require(not output.is_relative_to(ROOT), 'proof observation must be outside source')
    output.mkdir(mode=0o700, exist_ok=False)
    cas = output / 'native-calls'
    cas.mkdir(mode=0o700)
    start = time.monotonic()
    calls, captured, execution = [], {}, {}
    compiled_sources, checked_code = {}, set()
    prefix = str(ROOT) + '/'
    phase, deadline = 'admission', time.monotonic() + 180
    declaration = None
    report = {'schema': 'hepta.hia.current-public-proof-component.v1', 'passed': False,
              'scope': 'CURRENT_PUBLIC_PROOF_COMPONENT_ONLY',
              'historical_clean_commit_qualification_transferred': False,
              'original_call_limit_seconds': 120, 'original_component_limit_seconds': 180,
              'phases': [], **{name: False for name in ndu.FALSE_CLAIMS}}

    def take(path):
        path = Path(path).absolute()
        value = current._read(path)
        current.require(path not in captured or captured[path] == value, 'physical proof input changed: ' + str(path))
        if path not in captured and path.is_relative_to(ROOT) and path.suffix == '.py':
            retain(value[0])
        captured[path] = value
        return value[0]

    def source(name):
        if name == 'docs/HIA_PROOF_CONSTRUCTOR_SUCCESSOR.json' and declaration is not None:
            return take(declaration)
        return take(ROOT / (name if name.startswith(('examples/', 'docs/', 'tools/', 'hepta/')) else proof.BOOT + name))

    def trace(frame, event, arg):
        if event != 'call' or not frame.f_code.co_filename.startswith(prefix):
            return
        code = frame.f_code
        name = code.co_filename[len(prefix):]
        module_name = frame.f_globals.get('__name__')
        module = sys.modules.get(module_name)
        current.require(module is not None and vars(module) is frame.f_globals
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

    def save():
        report.update(seconds=time.monotonic() - start, native_calls=len(calls),
                      executed_sources={name: dict(row, source=pin(captured[ROOT / name][0]))
                                        for name, row in sorted(execution.items())})
        (output / 'report.json').write_bytes(canonical(report))
        (output / 'native-calls.json').write_bytes(canonical(calls))

    def retain(raw):
        record = pin(raw)
        path = cas / (record['sha256'] + '.gz')
        if path.exists():
            current.require(gzip.decompress(path.read_bytes()) == raw, 'complete native proof call content differs')
        else:
            path.write_bytes(gzip.compress(raw, compresslevel=1, mtime=0))
        return record

    def call(program, operation, wire):
        remaining = deadline - time.monotonic()
        current.require(remaining > 0, 'original proof component deadline exhausted')
        row = {'ordinal': len(calls), 'phase': phase, 'operation': operation,
               'program': retain(program), 'input': retain(wire), 'status': 'intent'}
        calls.append(row)
        save()
        began = time.monotonic()
        try:
            result = _run_captured(program, operation, wire, output, timeout=min(120, remaining))
            row.update(status='returned', returncode=result.returncode, stdout=retain(result.stdout), stderr=retain(result.stderr))
        finally:
            row['seconds'] = time.monotonic() - began
            save()
        current.require(result.returncode == 0 and result.stderr == b'' and result.stdout
                        and time.monotonic() <= deadline, 'original native proof call refused or exceeded deadline')
        return result.stdout

    def new_builds():
        def capture_sources(named):
            return {alias: source(name) for alias, name in named.items()}
        def compile_sources(named):
            pinned = capture_sources(named)
            frame = call(seed, 'sources', _named_source_request(pinned))
            return frame, _compiled_sources(frame, pinned), pinned
        return NativeReleaseSources(seed, compile_sources, capture_sources, call)

    try:
        current._verify_module(sys.modules[__name__], take(ROOT / SELF))
        current._verify_module(original, take(ROOT / ORIGINAL))
        current.require(pin(take(ROOT / ORIGINAL)) == ORIGINAL_PIN, 'complete original proof producer differs')
        profile = ndu.load_profile()
        ndu_record = ndu.checked_observation(lambda name: take(ROOT / name), profile)
        compiler, seed, normalizer = (take(path) for path in (compiler_path, builder_path, normalizer_path))
        current.require(pin(compiler) == current.CURRENT_COMPILER and pin(seed) == ndu_record['source_builder']
                        and pin(normalizer) == ndu_record['products']['normalizer'],
                        'actual current proof compiler/builder/constructor prerequisite differs')
        codes = [code for code in original.build.__code__.co_consts if type(code) is CodeType and code.co_name == 'build_proof']
        current.require(len(codes) == 1 and codes[0].co_freevars == ('call', 'compiler', 'filters', 'proof', 'source', 'take'),
                        'complete original proof producer closure differs')
        bindings = dict(call=call, compiler=compiler, filters=filters, proof=proof, source=source, take=take)
        def cell(value):
            return (lambda: value).__closure__[0]
        producer = FunctionType(codes[0], vars(original), 'build_proof', None,
                                tuple(cell(bindings[name]) for name in codes[0].co_freevars))
        current.require(producer.__code__ is codes[0] and producer.__globals__ is vars(original),
                        'original complete native producer function identity differs')
        report.update(observer=pin(take(ROOT / SELF)), original_producer=ORIGINAL_PIN,
                      compiler=pin(compiler), source_builder=pin(seed), normalizer=pin(normalizer),
                      ndu_component_binding={'path': ndu.PROFILE, **ndu.PROFILE_PIN})
        phase, deadline = 'current-proof-source-identities', time.monotonic() + 180
        current.require(sys.getprofile() is None, 'another execution observer is active')
        sys.setprofile(trace)
        historical = json.loads(source(proof.RECEIPT))
        original_metadata = source('docs/HIA_PROOF_CONSTRUCTOR_SUCCESSOR.json')
        previous_report = json.loads(original_metadata)['native_construction']['report']
        named = {Path(proof.proof_source_path(row['path'])).name: proof.proof_source_path(row['path'])
                 for row in historical['modules']}
        current.require(len(named) == len(historical['modules']), 'complete original proof source aliases differ')
        builds = new_builds()
        first, images, inputs = builds(named)
        second, repeated, repeated_inputs = builds(named)
        current.require(first == second and images == repeated and inputs == repeated_inputs,
                        'two complete native source identity constructions differ')
        values = {key: deepcopy(previous_report[key]) for key in ('source_files', 'images', 'products')}
        changed_sources, changed_images = [], []
        for alias, name in named.items():
            if pin(inputs[alias]) != previous_report['source_files'][name]:
                old_source = ndu.predecessor(name, inputs[alias], profile=profile)
                current.require(pin(old_source) == previous_report['source_files'][name],
                                'complete original proof source inverse differs')
                changed_sources.append(name)
            if pin(images[alias]) != previous_report['images'][name]:
                changed_images.append(name)
            values['source_files'][name] = pin(inputs[alias])
            values['images'][name] = pin(images[alias])
        current.require(set(changed_sources) == set(changed_images) == set(ndu.SOURCES),
                        'current proof compiler changed an independent original source or image')
        small, kit_images, _ = builds.kit_objects(proof.FILTER_POLICY, 'native_filter_packer.hepta')
        current.require(kit_images['selfhost.hepta'] == compiler, 'current scalar/call discovery compiler differs')
        discovered = {}
        for product, packer, magic, roles in (
            (proof.PUBLISHED[0], 'native_scalar_proof_packer', b'HIAMVK02', proof.SCALAR),
            (proof.PUBLISHED[1], 'native_call_proof_packer', b'HIAMCK01', proof.CALL),
        ):
            flat = images[packer + '.hepta']
            wrapper = call(small, 'build', b'HIANPF01' + struct.pack('<QQ', 1, len(flat)) + flat)
            prefix_bytes, sites = filters.template(wire_bytes=8388608, output_bytes=8388608, workspace_bytes=16777216)
            current.require(len(sites) == 1 and prefix_bytes[96:112] == bytes(16), 'original component wrapper template differs')
            expected = bytearray(prefix_bytes)
            struct.pack_into('<I', expected, sites[0], len(prefix_bytes) - sites[0] - 4)
            struct.pack_into('<QQ', expected, 96, len(wrapper), len(wrapper))
            current.require(bytes(expected) + flat == wrapper and pin(wrapper) == historical['wrappers'][packer],
                            'complete original native component wrapper differs')
            parts = [images[Path(proof.proof_source_path(proof.BOOT + name + '.hepta')).name] for name in roles]
            wire = magic + struct.pack('<' + 'Q' * len(parts), *map(len, parts)) + b''.join(parts)
            first_product, second_product = call(wrapper, None, wire), call(wrapper, None, wire)
            current.require(first_product == second_product, 'two complete native component discoveries differ')
            discovered[product] = pin(first_product)
            values['products'][product] = discovered[product]
        report.update(discovered_current_products=discovered,
                      complete_original_discovery_product_pins={name: previous_report['products'][name] for name in discovered})
        selected_declaration = {'schema': 'hepta.hia.current-public-proof-source-identities.v1',
            'scope': 'CURRENT_COMPONENT_SOURCE_IDENTITIES_ONLY',
            'physical_predecessor': {'path': 'docs/HIA_PROOF_CONSTRUCTOR_SUCCESSOR.json', **pin(original_metadata)},
            'native_construction': {'report': values},
            **{name: False for name in ndu.FALSE_CLAIMS}}
        declaration = output / 'current-proof-source-identities.json'
        declaration.write_bytes(canonical(selected_declaration))
        declaration.chmod(0o400)
        report.update(current_proof_source_declaration=pin(take(declaration)),
                      physical_predecessor_declaration=pin(original_metadata),
                      changed_source_paths=sorted(changed_sources), changed_image_paths=sorted(changed_images),
                      current_source_images={name: values['images'][name] for name in sorted(changed_images)},
                      physical_source_capture_rewritten=False)
        sys.setprofile(None)
        current.require(time.monotonic() <= deadline, 'original source identity phase deadline exhausted')
        report['phases'].append({'name': phase, 'passed': True, 'seconds': 180 - (deadline - time.monotonic())})
        save()
        previous = None
        for ordinal in (1, 2):
            phase, deadline = 'current-public-proof-' + str(ordinal), time.monotonic() + 180
            current.require(sys.getprofile() is None, 'another execution observer is active')
            sys.setprofile(trace)
            products = producer(new_builds(), normalizer, output / ('products-' + str(ordinal)))
            sys.setprofile(None)
            current.require(time.monotonic() <= deadline and (previous is None or products == previous),
                            'complete independent current proof construction differs')
            previous = products
            report['phases'].append({'name': phase, 'passed': True, 'seconds': 180 - (deadline - time.monotonic())})
            report['products'] = {name: pin(raw) for name, raw in products.items()}
            save()
        historical = json.loads(source('docs/HIA_CURRENT_CONSTRUCTOR_CONSUMERS_V1.json'))['current_products']
        changed = sorted(name for name in historical if historical[name] != report['products'][name])
        current.require(set(report['products']) == set(historical)
                        and changed == sorted(historical),
                        'current constructor changed an independent proof product')
        current.require(all(current._read(path) == row for path, row in captured.items()), 'physical proof sources changed')
        current._verify_module(original, take(ROOT / ORIGINAL))
        report.update(passed=True, source_inputs_unchanged=True, native_calls_all_returned=True,
                      actual_executed_function_code_verified=True, original_inner_producer_code_unchanged=True,
                      independent_public_proof_builds=2, changed_products=changed)
    finally:
        sys.setprofile(None)
        report['captured_inputs'] = {str(path): pin(row[0]) for path, row in sorted(captured.items())}
        save()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--source-builder', type=Path, required=True)
    parser.add_argument('--normalizer', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = build(args.compiler, args.source_builder, args.normalizer, args.output)
    print(json.dumps({name: report[name] for name in ('passed', 'native_calls', 'seconds')}, sort_keys=True))


if __name__ == '__main__':
    from tools.qualify_hia_current_public_proof_binding import main as selected_main
    selected_main()
