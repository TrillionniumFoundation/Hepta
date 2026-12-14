"""Execute the complete original sidecar graph with current compiler identities.

All 392 original comparisons, the publication, native budgets, and all original
Graph/Registry method code are retained. Five complete downstream identity
roles may select observed bytes during discovery; both subsequent executions
require every original comparison to pass without an identity exception.
"""
from __future__ import annotations
import argparse
from hashlib import sha1, sha256
import gzip
import json
from pathlib import Path
import sys
import time
import traceback
from types import CodeType, FunctionType

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import build_hia_current_generation_depots as original
from tools import hia_current_public_proof_binding as proof
current = proof.compiler
SELF = 'tools/qualify_hia_current_generation_sidecar.py'
ORIGINAL = 'tools/build_hia_current_generation_depots.py'
ORIGINAL_PIN = {'bytes': 30108, 'sha256': '26d3b0a1284acf06daf266d7c311d486b7da602aabeec797c5d4f836679685e7'}
STAGE = 'generation_sidecar'
GRAPH = original.BOOT + 'release_stage_generation_sidecar.hiastd'
ARTIFACT = 'hia-generation-sidecar-component.so'
TARGETS = {'callable_packet': 687, 'callable_object': 692,
           'sidecar_packet': 831, 'sidecar_object': 836, 'library_product': 841}


def private_scope(raw, updates):
    current._verify_module(original, raw)
    proof.require(proof.pin(raw) == ORIGINAL_PIN, 'complete original generation producer differs')
    namespace = dict(vars(original), **updates)
    clones = {}
    def clone(value):
        function = FunctionType(value.__code__, namespace, value.__name__, value.__defaults__, value.__closure__)
        function.__kwdefaults__ = value.__kwdefaults__
        function.__qualname__ = value.__qualname__
        proof.require(function.__code__ is value.__code__ and function.__defaults__ is value.__defaults__
                      and function.__closure__ is value.__closure__, 'original method code or closure changed')
        clones[value.__qualname__] = (value, function)
        return function
    for name, value in vars(original).items():
        if type(value) is FunctionType and value.__globals__ is vars(original):
            namespace[name] = clone(value)
        elif name in ('Graph', 'Registry'):
            members = {key: clone(member) if type(member) is FunctionType else member
                       for key, member in vars(value).items() if key not in ('__dict__', '__weakref__')}
            namespace[name] = type(value.__name__, value.__bases__, members)
    proof.require(set(namespace) == set(vars(original)) and len(clones) == 27,
                  'complete original construction definition inventory differs')
    return namespace, clones


def compact_streams(output, record):
    """Remove only redundant files after byte comparison against full native CAS."""
    rows = record.setdefault('stream_compaction', [])
    seen = {row['path'] for row in rows}
    for call in record['native_calls']:
        folder = output / 'calls' / ('%04d' % call['ordinal'])
        proof.require(json.loads((folder / 'call.json').read_bytes()) == call,
                      'native call receipt changed before stream compaction')
        for channel in ('stdout', 'stderr'):
            relative = str((folder / (channel + '.bin')).relative_to(output))
            if relative in seen:
                continue
            path = output / relative
            raw = path.read_bytes()
            pin = call[channel]
            cas = output / 'native-cas' / (pin['sha256'] + '.gz')
            proof.require(proof.pin(raw) == pin and gzip.decompress(cas.read_bytes()) == raw,
                          'complete native stream differs from retained CAS')
            rows.append({'path': relative, 'cas': str(cas.relative_to(output)), **pin})
            (output / 'NATIVE_STREAM_COMPACTION.json').write_bytes(proof.canonical({
                'schema': 'hepta.hia.complete-native-stream-compaction.v1',
                'complete_original_bytes_retained': True, 'streams': rows}))
            path.unlink()


def build(compiler_path, builder_path, output):
    output = Path(output).absolute()
    proof.require(not output.is_relative_to(ROOT), 'sidecar output must be outside source')
    output.mkdir(mode=0o700, exist_ok=False)
    for name in ('calls', 'candidate', 'native-cas', 'dependency-products', 'products'):
        (output / name).mkdir()
    started = time.monotonic()
    record = {'schema': 'hepta.hia.current-generation-sidecar-component.v1', 'passed': False,
        'scope': 'CURRENT_GENERATION_SIDECAR_COMPONENT_ONLY',
        'historical_clean_commit_qualification_transferred': False,
        'native_recipe_qualification_claimed': False, 'source_modified': False,
        'physical_source_substitutions': False, 'executing_source_root': str(ROOT),
        'budget_seconds': original.LIMIT, 'per_native_call_seconds': original.PER_CALL,
        'native_calls': [], 'dependencies': {}, **{name: False for name in proof.FALSE_CLAIMS}}
    captured, execution, checked_code, compiled_sources = {}, {}, set(), {}
    original_globals = dict(vars(original))
    raw = current._read(ROOT / ORIGINAL)[0]
    namespace, clones = private_scope(raw, {'OUT': output, 'started': started, 'compiler': None,
        'builder': None, 'captured': captured, 'report': record, 'PINS': {}, 'TARGETS': {STAGE: TARGETS}})
    take, save, retain = (namespace[name] for name in ('read', 'save', 'retain'))
    prefix = str(ROOT) + '/'

    def trace(frame, event, arg):
        if event != 'call' or not frame.f_code.co_filename.startswith(prefix):
            return
        code = frame.f_code
        name = code.co_filename[len(prefix):]
        module_name = frame.f_globals.get('__name__')
        module = sys.modules.get(module_name)
        selected_namespace = (name == ORIGINAL and module is original and frame.f_globals is namespace)
        proof.require(module is not None and (vars(module) is frame.f_globals or selected_namespace)
                      and Path(module.__file__).resolve(strict=True) == ROOT / name,
                      'actual sidecar execution escaped its physical module')
        row = execution.setdefault(name, {'module': module_name, 'calls': 0, 'definitions': {}})
        row['calls'] += 1
        if code not in checked_code:
            if name not in compiled_sources:
                source = take(ROOT / name)
                compiled = compile(source, str(ROOT / name), 'exec', dont_inherit=True, optimize=sys.flags.optimize)
                found = {}
                def visit(item):
                    if type(item) is CodeType:
                        found.setdefault((item.co_qualname, item.co_firstlineno), []).append(current._shape(item))
                        for value in item.co_consts:
                            visit(value)
                visit(compiled)
                compiled_sources[name] = found
            key = (code.co_qualname, code.co_firstlineno)
            proof.require(current._shape(code) in compiled_sources[name].get(key, ()),
                          'actual complete sidecar function differs: ' + name + ':' + str(key))
            checked_code.add(code)
            row['definitions'][str(code.co_firstlineno) + ':' + code.co_qualname] = {
                'bytecode_sha256': sha256(code.co_code).hexdigest(), 'complete_nested_code_shape_checked': True}

    def finalize():
        for name, (source, identity) in tuple(captured.items()):
            proof.require(take(name) == source, 'complete sidecar input drifted')
        current._verify_module(original, take(ROOT / ORIGINAL))
        proof.require(set(vars(original)) == set(original_globals)
                      and all(vars(original)[name] is value for name, value in original_globals.items()),
                      'original generation module namespace was modified')
        proof.require(all(old.__code__ is new.__code__ and new.__globals__ is namespace
                          for old, new in clones.values()), 'complete original producer methods were replaced')
        record.update(input_captures={name: dict(proof.pin(source), physical_stamp=list(identity))
                                      for name, (source, identity) in sorted(captured.items())},
            executed_sources={name: dict(row, source=proof.pin(captured[str(ROOT / name)][0]))
                              for name, row in sorted(execution.items())},
            original_complete_producer_code_unchanged=True, source_inputs_unchanged=True,
            actual_executed_function_code_verified=True)

    try:
        source = take(ROOT / SELF)
        current._verify_module(sys.modules[__name__], source)
        (output / 'executed-observer-source.py').write_bytes(source)
        proof.require(original.LIMIT == 1830 and original.PER_CALL == 120,
                      'original sidecar native limits changed')
        toolchain = proof.previous.load_profile(ROOT)
        namespace['compiler'], namespace['builder'] = take(compiler_path), take(builder_path)
        proof.require(proof.pin(namespace['compiler']) == current.CURRENT_COMPILER
                      and proof.pin(namespace['builder']) == toolchain['current_builder'],
                      'exact current sidecar compiler/source builder required')
        physical = take(ROOT / GRAPH)
        proof.require(proof.previous.bind_graph(physical, STAGE, profile=toolchain) == physical,
                      'explicit current sidecar compiler profile was not selected')
        before = proof.previous.retained_graph(physical, STAGE, profile=toolchain)
        frozen = original.git('show', proof.BASE + ':' + GRAPH)
        proof.require(before == frozen, 'complete Git sidecar predecessor differs')
        published, nodes = original.parse_graph(physical)
        proof.require(original.encode_graph(published, nodes) == physical and published == 1
                      and len(nodes) == 1250 and sum(node[0] == 8 for node in nodes) == 392
                      and [(i, h, p) for i, (op, h, a, p) in enumerate(nodes) if op == 11]
                          == [(287, 198, b'hia-source-build'), (294, 203, b'selfhost.image.bin')],
                      'complete original sidecar graph or import inventory differs')
        namespace['PINS'][STAGE] = len(physical), sha256(physical).hexdigest(), len(nodes), published
        record.update(observer=proof.pin(source), original_producer=ORIGINAL_PIN,
            compiler=proof.pin(namespace['compiler']), source_builder=proof.pin(namespace['builder']),
            original_definition_inventory=sorted(clones), explicit_identity_targets=TARGETS,
            previous_graph=proof.pin(physical), git_previous_graph=proof.pin(before),
            git_previous_blob=sha1(b'blob ' + str(len(before)).encode() + b'\0' + before).hexdigest(),
            compiler_profile={'path': proof.previous.PROFILE, **proof.previous.PROFILE_PIN},
            compiler_equality={'import_handle': 203, 'compiled_handle': 96,
                'shared_sha256_literal': 205, 'shared_size_literal': 207,
                'unchanged_comparison_nodes': [297, 300, 416, 418]})
        retain(namespace['compiler'])
        retain(namespace['builder'])
        proof.require(sys.getprofile() is None, 'another execution observer is active')
        sys.setprofile(trace)
        registry = namespace['Registry']({STAGE: physical})
        discovery = namespace['Graph'](STAGE, physical, {}, registry, 'sidecar:discovery', discover=True)
        products = discovery.execute()
        candidate = discovery.proposed()
        proof.require(set(products) == {ARTIFACT} and len(discovery.comparisons) == 392
                      and discovery.changes, 'complete sidecar discovery domain differs')
        restored = list(original.parse_graph(candidate)[1])
        for row in discovery.changes.values():
            index = row['node']
            op, handle, args, payload = restored[index]
            proof.require(op == 12 and handle == row['handle'] and args == ()
                          and payload.hex() == row['after_hex'], 'complete sidecar inverse preimage differs')
            restored[index] = op, handle, args, bytes.fromhex(row['before_hex'])
        proof.require(original.encode_graph(1, restored) == physical,
                      'complete predecessor sidecar inverse differs')
        record.update(discovery=discovery.observation(), candidate_graph=retain(candidate),
            complete_graph_inverse_verified=True)
        (output / 'candidate' / Path(GRAPH).name).write_bytes(candidate)
        compact_streams(output, record)
        save()
        replays = []
        for ordinal in (1, 2):
            graph = namespace['Graph'](STAGE, candidate, {}, registry, 'sidecar:strict-' + str(ordinal))
            actual = graph.execute()
            proof.require(len(graph.comparisons) == 392 and all(row['matched'] for row in graph.comparisons)
                          and not graph.changes and actual == products,
                          'complete strict sidecar replay differs')
            replays.append(graph.observation())
            for name, raw in actual.items():
                path = output / 'products' / (str(ordinal) + '-' + name)
                path.write_bytes(raw)
                proof.require(path.read_bytes() == raw, 'actual sidecar publication readback differs')
                path.chmod(0o400)
            record['strict_replays'] = replays
            compact_streams(output, record)
            save()
        record.update(products={name: retain(raw) for name, raw in products.items()},
            original_comparison_count=392, original_node_count=1250, original_publication_count=1,
            complete_comparison_order_retained=True, two_current_constructions_identical=True)
        sys.setprofile(None)
        finalize()
        record['passed'] = True
        save()
        print(json.dumps({key: record[key] for key in ('passed', 'candidate_graph', 'products',
              'elapsed_seconds', 'whole_cold_qualified')}, sort_keys=True), flush=True)
        return record
    except BaseException as error:
        sys.setprofile(None)
        record['failure'] = {'type': type(error).__name__, 'message': str(error), 'traceback': traceback.format_exc()}
        try:
            record['input_captures'] = {name: dict(proof.pin(source), physical_stamp=list(identity))
                                        for name, (source, identity) in sorted(captured.items())}
            record['executed_sources'] = {name: dict(row, source=proof.pin(captured[str(ROOT / name)][0]))
                                         for name, row in sorted(execution.items())}
            save()
        except BaseException:
            pass
        raise
    finally:
        sys.setprofile(None)


def main():
    import resource
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--source-builder', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    proof.require(__debug__ and sys.flags.optimize == 0, 'enabled original assertions required')
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    build(args.compiler, args.source_builder, args.output)


if __name__ == '__main__':
    from tools import qualify_hia_current_generation_sidecar as executing
    executing.main()
