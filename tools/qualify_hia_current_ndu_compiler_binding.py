"""Reconstruct the complete NDU component with the actual current compiler.

The original leaf and rank producer bodies and their complete output checks are
unchanged. A separate declaration names the three current source successors and their
independently reconstructed complete product identities. Each native call keeps the original 120-second ceiling and
each construction phase keeps 180 seconds. This is not a cold or native DAG pass.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import gzip
import json
import os
from pathlib import Path
from types import CodeType
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_compiler_source_successor as current

SELF = 'tools/qualify_hia_current_ndu_compiler_binding.py'
RANK = 'docs/HIA_NATIVE_NDU_RANK_BUILD.json'
CURRENT_SOURCE_ENDPOINTS = {
    current.SOURCE: (current.PREVIOUS_SOURCE['sha256'], current.CURRENT_SOURCE['sha256']),
    'examples/hia_bootstrap/core_admission.hepta': ('4b6ccb348425daa48438c761fd412ada38d9adb191ba75211a4ce0670e5bd3b8', 'f04bd06d91ec335044393f9ca0e15ca4a22d3034ebaa21dde4fcc087d71cfecc'),
    'examples/hia_bootstrap/json_canonical.hepta': ('c224e05b5f57dae96cd7894438a5097f305a1420eccab035b6f4ee7824274064', 'a04967ccb25f17dc90c65b14acf7a9a5d4af812c15375404fe5fb761c271b092'),
}
QUALIFICATION = ('Current compiler component construction only. The complete original NDU '
                 'leaf/rank producer assertions are retained. Historical semantic, whole '
                 'native DAG, cold, release, installation and Worker gates remain separate.')


def pin(raw):
    current.require(type(raw) is bytes, 'complete immutable NDU component bytes required')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def current_contract(previous_raw, builder):
    from tools.hia_ndu_rank_release import checked_contract
    previous = checked_contract(previous_raw)
    current.require(len(previous['source_files']) == 89 and len(previous['rank_roles']) == 21
                    and previous['source_files'][current.SOURCE] == current.PREVIOUS_SOURCE['sha256']
                    and previous['current_construction']['compiler'] == current.PREVIOUS_COMPILER,
                    'complete current NDU predecessor compiler domain differs')
    value = deepcopy(previous)
    value['predecessor_contract_sha256'] = pin(previous_raw)['sha256']
    value['qualification_scope'] = QUALIFICATION
    for name, (before, after) in CURRENT_SOURCE_ENDPOINTS.items():
        current.require(previous['source_files'][name] == before, 'original NDU source endpoint differs: ' + name)
        value['source_files'][name] = after
    value['current_construction']['compiler'] = dict(current.CURRENT_COMPILER)
    value['current_construction']['source_builder'] = dict(builder)
    return canonical(value)


def build(compiler_path, builder_path, output):
    from tools.build_hia_source_build import _run_captured, _compiled_sources, _named_source_request
    from tools.build_hia_native_store_release import NativeReleaseSources
    from tools.build_hia_core_static import source_constructor
    from tools.build_hia_nominal_constructor import TRANSPORT_ROLES
    from tools.hia_ndu_evaluator_release import stage_ndu_evaluator
    from tools.hia_ndu_rank_release import stage_ndu_rank, PUBLIC_PRODUCTS, PUBLIC_CONTRACT_PRODUCT
    from tools.build_hia_ndu_constructor_successor import discover_rank

    output = Path(output).absolute()
    current.require(not output.is_relative_to(ROOT), 'NDU component output must be outside source')
    output.mkdir(mode=0o700, exist_ok=False)
    cas = output / 'native-calls'; cas.mkdir(mode=0o700)
    started = time.monotonic()
    captured, calls = {}, []
    report = {'schema': 'hepta.hia.current-compiler-ndu-component.v1', 'passed': False,
              'scope': 'CURRENT_COMPILER_COMPONENT_CONSTRUCTION_ONLY',
              'whole_cold_qualified': False, 'whole_release_qualified': False,
              'native_dag_qualified': False, 'installed_release_qualified': False,
              'worker_qualified': False, 'historical_qualification_transferred': False,
              'ordinary_cold_admission_called_or_replaced': False,
              'original_per_call_limit_seconds': 120, 'original_component_limit_seconds': 180,
              'phases': [], 'publications': []}
    phase, deadline = 'initial', 0.0
    execution = {}
    checked_code = set()
    compiled_sources = {}
    root_prefix = str(ROOT) + '/'

    def trace(frame, event, arg):
        if event != 'call' or not frame.f_code.co_filename.startswith(root_prefix):
            return
        code = frame.f_code
        name = code.co_filename[len(root_prefix):]
        module_name = frame.f_globals.get('__name__')
        module = sys.modules.get(module_name)
        current.require(module is not None and vars(module) is frame.f_globals
                        and Path(module.__file__).resolve(strict=True) == ROOT / name,
                        'actual NDU execution escaped its physical module: ' + name)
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
                            'actual complete NDU function differs: ' + name + ':' + str(key))
            checked_code.add(code)
            row['definitions'][str(code.co_firstlineno) + ':' + code.co_qualname] = {
                'bytecode_sha256': sha256(code.co_code).hexdigest(),
                'complete_nested_code_shape_checked': True}


    def save():
        report.update(seconds=time.monotonic() - started, native_calls=len(calls),
                      executed_sources={name: dict(row, source=pin(captured[ROOT / name][0]))
                                        for name, row in sorted(execution.items())})
        (output / 'report.json').write_bytes(canonical(report))
        (output / 'native-calls.json').write_bytes(canonical(calls))

    def take(path):
        path = Path(path).absolute()
        row = current._read(path)
        if path in captured:
            current.require(captured[path] == row, 'actual physical NDU input changed: ' + str(path))
        captured[path] = row
        return row[0]

    def source(name):
        if not name.startswith(('examples/', 'docs/', 'tools/', 'hepta/')):
            name = 'examples/hia_bootstrap/' + name
        return take(ROOT / name)

    def snapshot_loaded():
        for module in tuple(sys.modules.values()):
            filename = getattr(module, '__file__', None)
            if filename:
                path = Path(filename).resolve()
                if path.is_relative_to(ROOT) and path.suffix == '.py':
                    take(path)

    def retain(raw):
        identity = pin(raw)
        path = cas / (identity['sha256'] + '.gz')
        if path.exists():
            current.require(gzip.decompress(path.read_bytes()) == raw, 'complete call content differs')
        else:
            path.write_bytes(gzip.compress(raw, compresslevel=1, mtime=0))
        return identity

    def call(program, operation, wire):
        snapshot_loaded()
        remaining = deadline - time.monotonic()
        current.require(remaining > 0, 'original component phase deadline reached')
        begin = time.monotonic()
        row = {'ordinal': len(calls), 'phase': phase, 'operation': operation,
               'program': retain(program), 'input': retain(wire), 'status': 'intent'}
        calls.append(row); save()
        try:
            result = _run_captured(program, operation, wire, output, timeout=min(120, remaining))
            row.update(stdout=retain(result.stdout), stderr=retain(result.stderr),
                       returncode=result.returncode, status='returned')
        except BaseException as error:
            row.update(status='exception', error=type(error).__name__ + ': ' + str(error))
            raise
        finally:
            row['seconds'] = time.monotonic() - begin
            save()
        current.require(result.returncode == 0 and result.stderr == b'' and result.stdout,
                        'actual current NDU native call refused: ' + str(row))
        current.require(time.monotonic() <= deadline, 'original component phase deadline reached')
        return result.stdout

    def begin_phase(name):
        nonlocal phase, deadline
        phase, deadline = name, time.monotonic() + 180
        print('BEGIN_CURRENT_NDU_PHASE', name, flush=True)
        current.require(sys.getprofile() is None, 'another Python execution observer is active')
        sys.setprofile(trace)

    def finish_phase():
        sys.setprofile(None)
        remaining = deadline - time.monotonic()
        current.require(remaining >= 0, 'original component phase deadline reached')
        report['phases'].append({'name': phase, 'passed': True, 'seconds': 180 - remaining,
                                 'original_limit_seconds': 180})
        save()

    def new_builds():
        def capture_sources(named):
            return {alias: take(declaration) if name == RANK else source(name)
                    for alias, name in named.items()}
        def compile_sources(named):
            pinned = capture_sources(named)
            frame = call(seed, 'sources', _named_source_request(pinned))
            return frame, _compiled_sources(frame, pinned), pinned
        return NativeReleaseSources(seed, compile_sources, capture_sources, call)

    try:
        report['observer'] = pin(take(ROOT / SELF))
        current._verify_module(sys.modules[__name__], take(ROOT / SELF))
        report['current_generations'] = current.checked_generations(ROOT)
        original = take(ROOT / RANK)
        compiler, seed = take(compiler_path), take(builder_path)
        construction = json.loads(take(ROOT / current.CONSTRUCTION))
        builder_pin = construction['constructions']['current-first']['builder']
        current.require(pin(compiler) == current.CURRENT_COMPILER and pin(seed) == builder_pin,
                        'actual current NDU compiler/builder prerequisites differ')
        current.checked_current_source(source(current.SOURCE))
        declared = current_contract(original, builder_pin)
        declaration = output / 'current-source-domain.json'
        declaration.write_bytes(declared); declaration.chmod(0o400); take(declaration)
        contract = json.loads(declared)
        current.require(all(pin(source(name))['sha256'] == digest for name, digest in contract['source_files'].items()),
                        'complete current 89-source NDU domain differs')
        report.update(previous_contract=pin(original), discovery_source_domain=pin(declared),
                      compiler=pin(compiler), source_builder=pin(seed),
                      source_domain=89, rank_roles=21)
        admitted = {name: sha256(source(name)).hexdigest() for name in TRANSPORT_ROLES}
        normalizer = None
        for ordinal in (1, 2):
            begin_phase('current-constructor-' + str(ordinal))
            builds = new_builds()
            current.require(call(seed, 'compile', source(current.SOURCE)) == compiler,
                            'current source builder does not reproduce the complete current compiler')
            product = take(source_constructor(output / ('constructor-' + str(ordinal)),
                                              (seed, builds, call), admitted))
            current.require(0 < len(product) <= 16 << 20 and product.startswith(b'\x7fELF'),
                            'current complete constructor exceeds the original native product bound')
            current.require(normalizer is None or normalizer == product,
                            'two independent complete constructor builds differ')
            normalizer = product
            finish_phase()
        begin_phase('current-ndu-discovery')
        products, records, roles = discover_rank(new_builds(), call, compiler, normalizer, declared)
        changed = {role for role, raw in products.items()
                   if pin(raw) != {key: contract['products'][role][key] for key in ('bytes', 'sha256')}}
        current.require(changed <= {'normalizer', 'proof', 'context'} and len(records) == 192
                        and roles == contract['rank_roles'],
                        'current source changed an independent original product, rank role or context extent')
        final_contract = deepcopy(contract)
        for role, product in products.items():
            final_contract['products'][role].update(pin(product))
        final_contract['current_construction']['normalizer'] = pin(normalizer)
        final_contract['context_construction']['context'] = pin(products['context'])
        final_contract['context_construction']['immutable_records'] = pin(records)
        declared = canonical(final_contract)
        declaration = output / 'current-rank-contract.json'
        declaration.write_bytes(declared); declaration.chmod(0o400); take(declaration)
        contract = final_contract
        report.update(current_contract=pin(declared), changed_complete_products=sorted(changed),
                      products={name: pin(raw) for name, raw in sorted(products.items())},
                      unchanged_rank_roles=roles, context_records=pin(records),
                      changed_source_paths=sorted(CURRENT_SOURCE_ENDPOINTS))
        (output / 'context-records.bin').write_bytes(records)
        finish_phase()
        previous_publications = None
        for ordinal in (1, 2):
            begin_phase('original-ndu-producers-' + str(ordinal))
            work = output / ('ndu-' + str(ordinal)); work.mkdir(mode=0o700)
            builds, published = new_builds(), {}
            def publish(path, *, expected):
                path = Path(path)
                raw = take(path)
                current.require(path.parent == work and path.name not in published
                                and sha256(raw).hexdigest() == expected,
                                'original complete native NDU publication differs')
                published[path.name] = raw
            stage_ndu_evaluator(work, seed, builds, call, compiler, publish)
            built = stage_ndu_rank(work, seed, builds, call, compiler, normalizer, publish)
            current.require(built == products and len(published) == 8
                            and published[PUBLIC_CONTRACT_PRODUCT] == declared
                            and set(published) == {path.name for path in work.iterdir()},
                            'original full NDU producer assertions did not reproduce the complete declaration')
            for role, name in PUBLIC_PRODUCTS.items():
                current.require(published[name] == products[role], 'complete NDU publication differs: ' + role)
            current.require(previous_publications is None or published == previous_publications,
                            'two complete eight-product original constructions differ')
            previous_publications = published
            report['publications'].append({name: pin(raw) for name, raw in sorted(published.items())})
            finish_phase()
        snapshot_loaded()
        current.require(all(current._read(path) == row for path, row in captured.items()),
                        'actual physical inputs changed at terminal verification')
        report.update(passed=True, source_and_seed_unchanged=True,
                      independent_constructor_builds=2, independent_ndu_builds=2,
                      all_eight_complete_publications_equal=True,
                      original_leaf_and_rank_producer_assertions_retained=True,
                      native_calls_all_returned=True,
                      actual_executed_function_code_verified=True)
    except BaseException as error:
        report.update(error=type(error).__name__ + ': ' + str(error), traceback=traceback.format_exc())
        raise
    finally:
        sys.setprofile(None)
        report['captured_inputs'] = {str(path): pin(row[0]) for path, row in sorted(captured.items())}
        save()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--source-builder', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = build(args.compiler, args.source_builder, args.output)
    print(json.dumps({key: result[key] for key in ('passed', 'native_calls', 'seconds')}, sort_keys=True))


if __name__ == '__main__':
    from tools.qualify_hia_current_ndu_compiler_binding import main as selected_main
    selected_main()
