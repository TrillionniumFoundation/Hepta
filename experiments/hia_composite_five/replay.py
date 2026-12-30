"""Replay five fixed nominal examples. Only the compiler and HIA tools execute."""
import argparse
from collections import Counter
from contextlib import ExitStack, contextmanager
import gc
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch


PINS_SHA = '2f43425ddcc934339c4de8a8b08850493996caaea34f95f118b7a84a2b60a3b8'
HOST = ('_reference_lower', 'function', '_reference_initialize', '_reference_function',
        '_reference_parameters', '_reference_check_task', 'loan_origins', '_reference_helper',
        'parameters', 'check_task', 'fresh', 'reserve_values', 'flat_parameters', 'constant',
        'zeros', 'drop_padding', 'helper')
FUNCTIONS = ('admit', 'records', 'advanced', 'terms', 'render')
CAP = 1 << 20  # experiment-local wire limit, not the public 8 MiB profile


def check(ok, why):
    if not ok:
        raise RuntimeError(why)


def digest(data):
    return sha256(data).hexdigest()


def checked(path, expected):
    data = path.read_bytes()
    check(digest(data) == expected, 'identity mismatch for ' + str(path))
    return data


def save(path, obj):
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def build(root, seed, scratch, pins):
    # Only run the private copy of the known seed. Request no ambient selectors.
    compiler = scratch / 'seed'
    compiler.write_bytes(checked(seed, pins['seed_sha256']))
    compiler.chmod(0o500)
    kernels = pins['kernels']
    for name, ids in kernels.items():
        source = checked(root / 'examples/hia_bootstrap' / (name + '.hepta'), ids['source_sha256'])
        result = subprocess.run([compiler], cwd=scratch, env={'PATH': '', 'LC_ALL': 'C'},
                                input=source, capture_output=True, check=True, timeout=60)
        check(not result.stderr and digest(result.stdout) == ids['image_sha256'],
              'unexpected image or diagnostics for ' + name)
        (scratch / (name + '.bin')).write_bytes(result.stdout)
        save(scratch / (name + '.json'), {
            **ids, 'schema': 'hepta.hia.' + name.replace('_', '-') + '-native.v1',
            'image_path': name + '.bin', 'compiler_sha256': pins['seed_sha256']})
    for group, prefix, names in [('constructor', 'constructor', ('owner', 'render')),
                                 ('functions', 'function', FUNCTIONS),
                                 ('outer', 'outer', ('owner', 'render'))]:
        bundle = {
            'schema': 'hepta.hia.composite-' + group + '-native.v1',
            'types_source_sha256': kernels['composite_types']['source_sha256'],
            'kernels': {k: f'composite_{prefix}_{k}.json' for k in names}}
        if group != 'constructor':
            bundle['helpers_source_sha256'] = kernels['task_helpers']['source_sha256']
        if group == 'outer':
            bundle['function_sources_sha256'] = {
                k: kernels['composite_function_' + k]['source_sha256'] for k in FUNCTIONS}
        save(scratch / ('composite_' + group + '.json'), bundle)
    return {'HEPTA_HIA_' + key.upper() + '_MANIFEST': str(scratch / (key + '.json'))
            for key in ('composite_types', 'task_helpers', 'composite_constructor',
                        'composite_functions', 'composite_outer')}


def forbidden(*args, **kwargs):
    raise AssertionError('host fallback or unapproved payload codec invoked')


class Codecs:
    """Narrow binding for integer-only JSON and exact descriptor graphs in this corpus."""
    def __init__(self, scratch, program):
        from hepta.hia_json_preflight_native import installed_preflight
        from hepta.hia_json_decode_native import installed_decoder
        from hepta.hia_json_canonical_native import installed_canonicalizer
        from hepta.hia_json_wire_native import installed_json_wire
        from hepta.hia_nominal_json_native import installed_nominal_json

        self.program = program
        self.budget = dict(max_nodes=program.MAX_NODES, max_depth=program.MAX_DEPTH)
        self.pre = installed_preflight(str(scratch / 'json_preflight.json'))
        self.decoder = installed_decoder(str(scratch / 'json_decode.json'))
        self.canon = installed_canonicalizer(str(scratch / 'json_canonical.json'))
        self.wire = installed_json_wire(str(scratch / 'json_wire.json'))
        self.nominal = installed_nominal_json(scratch / 'nominal_json.json')

    def loads(self, payload, *, object_pairs_hook, parse_constant):
        # HIA refuses non-integral numeric tokens before materialization.
        check(callable(parse_constant), 'unexpected nonfinite-value policy')
        return self.decoder.decode(payload, object_pairs_hook=object_pairs_hook, **self.budget)

    def dumps(self, command, *, ensure_ascii, allow_nan, separators):
        check(ensure_ascii is False and allow_nan is False and separators == (',', ':'),
              'unexpected type-service encoding options')
        return self.wire.encode(command, maximum=CAP, sort_keys=False).decode('utf-8')

    def transport(self, graph):
        # Preserve the exact emitted order for typed packet offsets and custody checks.
        encoded = self.wire.encode_ordinary(graph, CAP, ensure_ascii=False, sort_keys=False)
        return self.nominal.packet(encoded)

    def lower(self, raw):
        from hepta import hia_program_composite as composite
        from hepta import hia_composite_constructor_native as constructor

        self.pre.admit(raw, **self.budget)
        decoded = self.decoder.decode(raw, object_pairs_hook=self.program._unique_pairs, **self.budget)
        self.program._structure(decoded)
        source = self.canon.canonicalize(raw, **self.budget)
        detached = self.decoder.decode(source, object_pairs_hook=self.program._unique_pairs, **self.budget)
        packet = self.nominal.constructor_packet(source)
        uses = 0

        def bind(graph):
            nonlocal uses
            # Every custody re-read must re-encode and agree, including after initialization.
            check(self.transport(graph) == packet, 'constructor input changed')
            uses += 1
            return packet

        with patch.object(constructor, 'transport', new=bind):
            graph = composite.elaborate_program(detached)
        check(uses >= 3, 'missing constructor packet checks')
        self.program._structure(graph)
        unsorted = self.wire.encode(graph, maximum=CAP, sort_keys=False)
        canonical = self.canon.canonicalize(unsorted, **self.budget)
        check(canonical == self.wire.encode(graph, maximum=CAP, sort_keys=True),
              'native canonical and sorted wire outputs differ')
        return source, canonical, digest(packet)


@contextmanager
def native(scratch, pins, env, program):
    from hepta import hia_composite_types_native as types, hia_task_helpers_native as helpers
    from hepta import hia_composite_functions_native as functions, hia_composite_outer_native as outer
    from hepta import hia_program_composite as composite, hia_instruction_policy_native as policy
    from hepta.hia_json_preflight_native import NativeHiaJsonImage, _load_manifest

    counts = Counter()
    names = {v['image_sha256']: k for k, v in pins['kernels'].items()}
    init = NativeHiaJsonImage.__init__
    std_loads = json.loads
    metadata = {(scratch / f'composite_{k}.json').read_bytes()
                for k in ('constructor', 'functions', 'outer')}

    def only_metadata(raw, **options):
        check(type(raw) is bytes and raw in metadata, 'host json.loads on a payload')
        return std_loads(raw, **options)

    def traced(image, data, expected_sha256):
        name = names[expected_sha256]
        init(image, data, expected_sha256)
        entry = image._entry

        def counted(*args):
            counts[name] += 1
            return entry(*args)

        image._entry = counted

    _load_manifest.cache_clear()
    with ExitStack() as stack:
        def replace(module, attr, value=forbidden):
            stack.enter_context(patch.object(module, attr, new=value))

        stack.enter_context(patch.dict(os.environ, env, clear=True))
        replace(NativeHiaJsonImage, '__init__', traced)
        codecs = Codecs(scratch, program)
        replace(composite, '_Types')
        for name in HOST:
            replace(composite._Elaborator, name)
        replace(policy, 'transport')
        for module in (functions, helpers, outer):
            replace(module, 'transport', codecs.transport)
        for module in (types, helpers):
            replace(module, 'json', codecs)
        replace(json, 'dumps')
        replace(json, 'loads', only_metadata)
        yield codecs, counts


def negatives(raw, codecs, counts, program):
    rows, controls = [], []
    try:
        codecs.lower(b'{"schema":0,"schema":1}')
    except ValueError as exc:
        check('duplicate' in str(exc), 'wrong duplicate-key rejection')
        rows.append({'case': 'duplicate', 'stage': 'native preflight'})
    else:
        raise RuntimeError('duplicate key accepted')
    for name, token, replacement, stage in (
            ('module', b'"module": "partial_record_example"', b'"module": "!"', 'constructor'),
            ('unknown_type', b'"type": "buffer"', b'"type": "missing"', 'types'),
            ('unknown_field', b'"field": "data"', b'"field": "missing"', 'records'),
            ('u8_range', b'"value": 17', b'"value": 256', 'primitive verifier')):
        check(token in raw, 'missing negative-test marker')
        altered = raw.replace(token, replacement, 1)
        controls.append(altered)
        counts.clear()
        try:
            result = codecs.lower(altered)
        except program.HIAProgramRejected as exc:
            check(stage != 'primitive verifier', 'unexpected early refusal')
            kernel = {'constructor': 'composite_constructor_owner',
                      'types': 'composite_types', 'records': 'composite_function_records'}[stage]
            check(counts[kernel], 'missing refusal path')
            rows.append({'case': name, 'stage': 'nominal lowering', 'code': exc.code,
                         'observed_kernel': kernel})
        else:
            check(stage == 'primitive verifier', 'expected nominal refusal')
            rows.append({'case': name, 'stage': stage, 'core_sha256': digest(result[1])})
            invalid_core = result[1]
        gc.collect()
    return rows, invalid_core, controls


def replay(root, scratch, pins, env, fixtures):
    sys.path.insert(0, str(root))
    from hepta import hia_program as program
    check(Path(program.__file__).resolve() == root / 'hepta/hia_program.py', 'wrong host package')
    rows, outputs = [], {}
    with native(scratch, pins, env, program) as (codecs, counts):
        for path, raw in fixtures.items():
            counts.clear()
            structured, core, packet_sha = codecs.lower(raw)
            required = set(pins['kernels'])
            if Path(path).stem not in {'cooperative_task', 'composite_v2'}:
                required.remove('task_helpers')
            check(set(counts) == required, 'unexpected native call coverage for ' + path)
            outputs[path] = structured, core
            rows.append({'source': path, 'input_sha256': digest(raw),
                         'structured_sha256': digest(structured), 'constructor_sha256': packet_sha,
                         'core_sha256': digest(core), 'core_bytes': len(core), 'entries': dict(counts)})
            gc.collect()
        failures, invalid, controls = negatives(
            fixtures['examples/hia_program/partial_record.hepta'], codecs, counts, program)

    # Host reference is run only after every candidate has returned and the
    # selected tools, observers and patched codecs are out of scope.
    for row in rows:
        path = row['source']
        reference = program.verify_program(json.loads(fixtures[path]))
        structured, core = outputs[path]
        check(structured == reference.structured_bytes and core == reference.canonical_bytes,
              'reference differs for ' + path)
        checked_core = program.verify_program(core)
        check(checked_core.canonical_bytes == core and checked_core.structured_bytes is None,
              'independent primitive check failed')
        row.update(source_schema=json.loads(structured)['schema'], core_schema=json.loads(core)['schema'],
                   canonical_match=True, primitive_verified=True)
    try:
        program.verify_program(invalid)
    except program.HIAProgramRejected as exc:
        check(exc.code == 'E_HIA_TYPE', 'unexpected invalid constant diagnostic')
        failures[-1]['code'] = exc.code
    else:
        raise RuntimeError('invalid primitive constant accepted')
    for raw, refusal in zip(controls, failures[1:], strict=True):
        try:
            program.verify_program(json.loads(raw))
        except program.HIAProgramRejected as exc:
            check(exc.code == refusal['code'], 'reference diagnostic differs')
            refusal['reference_code_match'] = True
        else:
            raise RuntimeError('reference accepted invalid input')
    report = {'schema': 'hepta.hia.composite-five-replay.v1', 'pins_sha256': PINS_SHA,
              'baseline': pins['baseline'], 'seed_sha256': pins['seed_sha256'],
              'wire_capacity': CAP, 'nominal_host_guards': len(HOST) + 1,
              'host_object_and_protocol_bridge': True, 'host_primitive_verification': True,
              'executed_example_machine_code': False, 'cases': rows, 'refusals': failures}
    return report, outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for opt in ('root', 'seed', 'out'):
        parser.add_argument('--' + opt, type=Path, required=True)
    args = parser.parse_args()
    root, out = args.root.resolve(), args.out.absolute()
    check(not out.exists() and not out.is_symlink(), 'use a fresh output directory')
    pins = json.loads(checked(Path(__file__).with_name('pins.json'), PINS_SHA))
    fixtures = {k: checked(root / k, v) for k, v in pins['fixtures'].items()}
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp, patch.dict(os.environ, {}, clear=True):
        scratch = Path(tmp)
        env = build(root, args.seed, scratch, pins)
        report, outputs = replay(root, scratch, pins, env, fixtures)
        out.mkdir(mode=0o700)
        for path, (_, core) in outputs.items():
            (out / (Path(path).stem + '.core.json')).write_bytes(core)
        save(out / 'report.json', report)
    print(f"{len(outputs)} matching cores and {len(report['refusals'])} refusals in {out}")


if __name__ == '__main__':
    main()
