"""Observe unselected and checked Core objects, then compare development-only renderers."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import permutations
import json
import os
from pathlib import Path
from statistics import median
from struct import pack
import sys
import time
from unittest.mock import patch

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_api import build_core, verify_core
from hepta.hia_machine_encoding_native import (
    COMMANDS, COMMAND_IDS, MAGIC, MASK, NativeMachineEncoding, SOURCE, selected_code_class)
from hepta.hia_machine_x64 import Code
from hepta.hia_program_native import _Emitter
from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.qualify_hia_machine_encoding_release import digest, package, require, wire, worker_selection
from tools.qualify_hia_selfhost import compile_stage

SOURCES = {
    'control': 'd2ee6b8ac33d22e1439d31f880878e0d0f6109bfb732e2b2104907bb05e36a1e',
    'word':    '41764045ab004d9214e4a30143086bbb6b814d76b9326171735ea197d0142809',
    'inline':  'd8957e09bd683c394c6c9ef30386aa47946a7221b4290c15017827edefbaff9e',
}
IMAGES = {
    'control': '3771c6f4674d24348bf135a631deadd49554cbca755d11d0a052f2585246ad20',
    'word':    '1350a241637237a6ddf20bf0a709a7a1906c19efe8ac601f02803744ac2f0bf1',
    'inline':  'd1e943d8176010dabf0df1f42b10b6a2060f9f1925a3125bb89eb735e0f025ed',
}
CASES = (['hia_safe_core/' + name + '.core.hepta' for name in
          ('scalar_calls_repeated', 'scalar_calls_depth4')]
         + ['hia_bootstrap/' + name + '.hepta' for name in
            ('machine_encoding', 'scalar_leaf_native', 'core_json_frontend', 'assembly_renderer', 'selfhost')])
ORDERS = tuple(permutations(IMAGES))


def pinned(manifest):
    return dict(encoding_manifest=str(manifest), encoding_manifest_sha256=digest(manifest.read_bytes()))


def variants(path, directory, b3, core, manifest):
    owners = {}
    refusals = {}
    for label, expected in IMAGES.items():
        src = (path / (label + '.hepta')).read_bytes()
        require(digest(src) == SOURCES[label], 'candidate source differs')
        instance, _ = compile_stage(directory, label, b3, src)
        raw = instance.read_bytes()
        require(digest(raw) == expected and raw == (path / (label + '.flat')).read_bytes(),
                'candidate differs from pin or B3 result')
        # Bind the real candidate source, even for the byte-identical v9 control.
        value = dict(json.loads(manifest.read_bytes()), source_sha256=digest(src),
                     image_sha256=digest(raw), image_path=instance.name)
        candidate = directory / (label + '.json')
        candidate.write_bytes(wire(value))
        target = directory / (label + '.o')
        try:
            build_core(core, target, **pinned(candidate))
        except ValueError as exc:
            require(str(exc) == 'machine encoding source identity mismatch'
                    and not os.path.lexists(target), 'unexpected refusal or published object')
            refusals[label] = {'manifest_sha256': digest(candidate.read_bytes()),
                               'reason': str(exc), 'object_published': False}
        else:
            raise AssertionError('the installed v8 policy accepted a v9 source')
        owners[label] = NativeMachineEncoding(raw, expected)
    return owners, refusals


def trace(core, directory, selected):
    """One untimed public build per path. Audit actual request order and returned bytes."""
    records = []
    original = NativeMachineEncoding.encode

    def record(owner, command, **values):
        result = original(owner, command, **values)
        records.append((command, values, result))
        return result

    reference = directory / 'default.o'
    actual = directory / 'selected.o'
    with patch.object(NativeMachineEncoding, 'encode', record):
        baseline = build_core(core, reference)
        require(not records and type(Code()) is Code, 'default uses an external encoder')
        result = build_core(core, actual, **selected)
    data = reference.read_bytes()
    require(data.startswith(b'\x7fELF') and data == actual.read_bytes()
            and digest(data) == baseline['object_sha256'] == result['object_sha256']
            and result['machine_encoding']['image_sha256'] == IMAGES['control'],
            'observed public objects differ')
    n = len(records) // 2
    require(n and records[:n] == records[n:], 'two complete identical emits required')
    del records[n:]
    counts = Counter(name for name, _, _ in records)
    require({k: 2 * v for k, v in counts.items()} == result['encoding_calls'],
            'release counter differs from recorded commands')
    transcript = sha256()
    for command, values, result_bytes in records:
        transcript.update(pack('<8QB', MAGIC, COMMAND_IDS[command],
                               values.get('r', 0), values.get('m', 0), values.get('value', 0) & MASK,
                               values.get('auxiliary', 0), values.get('mode', 0), values.get('offset', 0),
                               len(result_bytes)) + result_bytes)
    return data, records, counts, transcript.hexdigest()


def measure(fn, *args, **kwargs):
    start = time.perf_counter_ns()
    cpu = time.process_time_ns()
    value = fn(*args, **kwargs)
    return value, [time.process_time_ns() - cpu, time.perf_counter_ns() - start]


def replay(records, owner):
    for command, values, _ in records:
        owner.encode(command, **values)


def development_render(core, owner):
    emitter = _Emitter(core.as_dict(), core.scalar_entrypoints)
    require(type(emitter.c) is Code and not emitter.c.data, 'nonempty or selected emitter')
    # This in-memory comparison has no release identity or filesystem publication path.
    emitter.c = selected_code_class(owner)()
    return emitter.render()[1]


def run_case(directory, name, owners, selected, timed):
    directory.mkdir()
    src = (ROOT / 'examples' / name).read_bytes()

    def parse():
        return verify_core(src) if name.endswith('.core.hepta') else assemble_program(src)

    core = parse()
    data, records, counts, transcript = trace(core, directory, selected)
    for owner in owners.values():
        owner.calls.clear()
        for command, values, expected in records:
            require(owner.encode(command, **values) == expected, 'development packet differs')
        require(owner.calls == counts, 'packet counts differ')
        owner.calls.clear()
        require(development_render(core, owner) == data and owner.calls == counts,
                'development object or counts differ')

    def build(target, options):
        return build_core(parse(), target, **options)

    samples = []
    for index, order in enumerate(ORDERS if timed else ()):
        sample = {'build': {}, 'render': {}, 'transport': {}}
        modes = [('default', {}), ('checked', selected)]
        for label, options in modes[::(-1 if index % 2 else 1)]:
            target = directory / (label + str(index) + '.o')
            result, sample['build'][label] = measure(build, target, options)
            require(target.read_bytes() == data and result['object_sha256'] == digest(data)
                    and (not options or result['encoding_calls'] == {k: v * 2 for k, v in counts.items()}),
                    'timed object or counts differ')
        for label in order:
            owner = owners[label]
            owner.calls.clear()
            image, sample['render'][label] = measure(development_render, core, owner)
            require(image == data and owner.calls == counts, 'timed render differs')
        for label in reversed(order):
            owner = owners[label]
            owner.calls.clear()
            _, sample['transport'][label] = measure(replay, records, owner)
            require(owner.calls == counts, 'timed replay counts differ')
        samples.append(sample)
    require((ROOT / 'examples' / name).read_bytes() == src, 'source changed')
    return {'file': 'examples/' + name, 'source_sha256': digest(src), 'core_sha256': core.sha256,
            'object_sha256': digest(data), 'object_bytes': len(data), 'trace_sha256_one_emit': transcript,
            'default_packet_calls': 0, 'checked_packet_calls': len(records) * 2,
            'checked_commands_per_emit': counts, 'distinct_commands': len(counts),
            'development_packets_and_elf_identical': True, 'samples_ns_cpu_wall': samples}


def summarize(rows):
    counts = sum((Counter(row['checked_commands_per_emit']) for row in rows), Counter())
    timings = {}
    if rows[0]['samples_ns_cpu_wall']:
        for axis, label in enumerate(('cpu', 'wall')):
            totals = {}
            for phase, arms in [('build', ('default', 'checked')), ('render', IMAGES), ('transport', IMAGES)]:
                passes = 1 if phase == 'build' else 2
                totals[phase] = {arm: [passes * sum(r['samples_ns_cpu_wall'][i][phase][arm][axis]
                                      for r in rows) for i in range(len(ORDERS))] for arm in arms}
            medians = {phase: {name: median(series) for name, series in arms.items()}
                       for phase, arms in totals.items()}
            checked = totals['build']['checked']
            estimates = {}
            for phase in ('render', 'transport'):
                control = totals[phase]['control']
                estimates[phase] = {'fraction_of_checked': median(t / b for t, b in zip(control, checked))}
                for arm in ('word', 'inline'):
                    saved = [a - b for a, b in zip(control, totals[phase][arm])]
                    estimates[phase][arm] = {'positive_rounds': sum(s > 0 for s in saved),
                                            'estimated_fraction_saved': median(s / b for s, b in zip(saved, checked))}
            timings[label] = {'median_ns_two_emits': medians, 'estimates': estimates}
    return {'default_packets': 0, 'checked_packets': counts.total() * 2,
            'distinct_commands': len(counts), 'absent': sorted(set(COMMANDS) - set(counts)),
            'checked_counts': {k: 2 * v for k, v in counts.items()}, 'timings': timings}


def observe(args):
    cold, pin, build, release, out = args.cold, args.cold_pin, args.variants, args.release, args.output
    require(not any(out.is_relative_to(p) for p in (ROOT, build, release, Path(__file__).parent)),
            'use a new external output')
    require(not any(k.startswith('HEPTA_HIA_') for k in os.environ), 'unselected environment required')
    raw = cold.read_bytes()
    require(digest(raw) == pin, 'cold pin differs')
    outer = json.loads(raw)
    nested_path = Path(outer['nested_report'])
    nested = nested_path.read_bytes()
    require(digest(nested) == outer['nested_report_sha256'], 'nested pin differs')
    last = json.loads(nested)['generations'][-1]
    b3 = Path(last['produced_image'])
    compiler = b3.read_bytes()
    require(last['case'] == 'B3' and digest(compiler) == last['produced_sha256'], 'B3 differs')
    admitted = admit_cold_build(compiler, raw)
    source_pin = digest(wire(admitted))
    blob = (release / 'package-1.hiapack').read_bytes()
    root = release / 'releases' / digest(blob)
    files = {p: (root / p).read_bytes() for p in
             ('profile.json', 'manifest.json', 'machine-encoding.image.bin')}
    require(package(files) == blob, 'installed encoder package differs')
    selected = worker_selection(root, files, source_pin)
    manifest = root / 'manifest.json'
    value = json.loads(files['manifest.json'])
    require(value['compiler_sha256'] == digest(compiler)
            and value['source_sha256'] == digest(SOURCE.read_bytes())
            and value['image_sha256'] == digest(files['machine-encoding.image.bin']) == IMAGES['control'],
            'release identity differs')
    out.mkdir(mode=0o700)
    owners, refusals = variants(build, out, b3, verify_core((ROOT / 'examples' / CASES[0]).read_bytes()),
                                manifest)
    rows = []
    for i, name in enumerate(CASES):
        row = run_case(out / str(i), name, owners, selected, args.timing)
        rows.append(row)
        print(row['file'], row['checked_packet_calls'], row['distinct_commands'], file=sys.stderr, flush=True)
    require(current_sources() == admitted and cold.read_bytes() == raw and b3.read_bytes() == compiler
            and nested_path.read_bytes() == nested and (release / 'package-1.hiapack').read_bytes() == blob
            and worker_selection(root, files, source_pin) == selected, 'inputs changed')
    return {'schema': 'hepta.hia.machine-mixed-observation.v1', 'script_sha256': digest(Path(__file__).read_bytes()),
            'cold_report_sha256': pin, 'nested_report_sha256': digest(nested), 'compiler_sha256': digest(compiler),
            'source_manifest_sha256': source_pin, 'encoding_manifest_sha256': selected['encoding_manifest_sha256'],
            'package_sha256': digest(blob), 'python': sys.version.split()[0],
            'candidate_source_sha256': SOURCES, 'candidate_flat_sha256': IMAGES,
            'v9_checked_refusals': refusals, 'timing_orders': ORDERS if args.timing else (),
            'development_render_only': True, 'measured_end_to_end_v9_build': False,
            'cases': rows, 'summary': summarize(rows)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('cold', 'release', 'variants', 'output'):
        parser.add_argument('--' + name, required=True, type=lambda p: Path(p).resolve())
    parser.add_argument('--cold-pin', required=True)
    parser.add_argument('--timing', action='store_true')
    sys.stdout.buffer.write(wire(observe(parser.parse_args())))
