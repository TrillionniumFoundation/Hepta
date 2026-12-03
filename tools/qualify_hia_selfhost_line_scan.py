"""Native compiler differential for the isolated bounded line-scan candidate.

This preserves the original compiler, observer, cases, and refusal fixtures. It
compares both original and wrapper-mutated compilers, including complete output
and workspace bytes. It grants no whole-cold or installed-package qualification.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys
import time
import zlib

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

from tools import hia_selfhost_names as names
from tools import hia_selfhost_native_observer as observer
from tools import qualify_hia_selfhost as qualification
from tools.hia_selfhost_line_scan import document
from hepta.hia_agent_assembly import render_assembly

LIMIT = 1 << 20
ORIGINAL_SHA256 = 'acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'
MODIFIED_SHA256 = '4d83281194cd33ccfe047576e2475576dc277d7f1b6280f0aca285bfa2368228'
OBSERVER_SHA256 = '830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30'
CANDIDATE_SHA256 = '17beef3141a253321d877ed40af3e6615de1b177afd96e4de165314af444e20b'


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def cases():
    """Keep every existing distinct names/refusal source, plus scan boundaries."""
    rows = []
    for family, factory in (
            ('functions', names.cases), ('values', names.value_cases),
            ('blocks', names.block_cases), ('entries', names.entry_order_cases),
            ('function-refusals', names.refusals), ('value-refusals', names.value_refusals),
            ('block-refusals', names.block_refusals), ('entry-refusals', names.entry_order_refusals)):
        for index, row in enumerate(factory()):
            source = row['source'].encode() if isinstance(row['source'], str) else row['source']
            rows.append((family + '-' + str(index), source))
    sample = qualification.SAMPLE.read_bytes()
    for amount in range(32):
        rows.append(('space-pad-' + str(amount), sample.replace(b'\n', b' ' * amount + b'\n')))
    for removed in range(1, 25):
        rows.append(('short-final-line-' + str(removed), sample[:-removed]))
    for value in (0, 1, 9, 10, 11, 13, 127, 128, 138, 139, 255):
        for position in range(8):
            boundary = b' ' * position + bytes([value]) + b' ' * (15 - position)
            rows.append(('byte-boundary-' + str(value) + '-' + str(position),
                         sample.replace(b'\n', boundary + b'\n', 2)))
    original = qualification.SOURCE.read_bytes()
    candidate = (ROOT / 'examples/hia_bootstrap/selfhost_line_scan.hepta').read_bytes()
    for kind, source in (('original', original), ('candidate', candidate)):
        rows.append((kind + '-selfhost', source))
        rows.append((kind + '-modified-selfhost', qualification.mutate_compiler(source)))
    doc, mapping = document()
    reverse = {value: key for key, value in mapping.items()}
    rows.append(('original-full-renamed-selfhost', names.renamed_compiler(original, reverse)))
    # Repeated fixture execution inputs share compiler source. Preserve every
    # original label on the one complete source; only duplicate compiler calls
    # are coalesced. Runtime execution cases are not claimed by this component.
    unique = {}
    for label, source in rows:
        if not isinstance(source, bytes) or not 0 < len(source) <= LIMIT:
            raise ValueError('registered compiler case exceeds original source domain')
        record = unique.setdefault(source, {'labels': [], 'source': source})
        record['labels'].append(label)
    return list(unique.values())


def retain(path, raw):
    compressed = zlib.compress(raw, 1)
    path.write_bytes(compressed)
    if zlib.decompress(path.read_bytes()) != raw:
        raise AssertionError('complete native observation readback differs')
    return {**pin(raw), 'stored': pin(compressed), 'file': path.name, 'encoding': 'zlib'}


def observe(directory, label, executable, image, source):
    initial = b'\xa5' * LIMIT
    with observer.shared_output(initial, True) as fd:
        request = observer.frame(image, source, LIMIT, LIMIT, 0x5a, fd)
        started = time.monotonic_ns()
        process = observer.execute(executable, request, cwd=directory, timeout=20, output_fd=fd)
        elapsed = time.monotonic_ns() - started
        output = observer.read_capture(fd, LIMIT)
    row = {'label': label, 'image': pin(image), 'source': pin(source),
        'request': pin(request), 'observer': pin(executable), 'returncode': process.returncode,
        'wall_elapsed_ns': elapsed, 'stdout': retain(directory / (label + '.stdout.zlib'), process.stdout),
        'stderr': retain(directory / (label + '.stderr.zlib'), process.stderr),
        'shared_output': retain(directory / (label + '.output.zlib'), output)}
    if process.stderr or process.returncode not in (0, -4):
        raise AssertionError({'unexpected_native_process_failure': row})
    if process.returncode == -4:
        if process.stdout:
            raise AssertionError('trapped observer unexpectedly returned a receipt')
        return row, (-4, output)
    raw = process.stdout
    if len(raw) != 24 + len(source) + 2 * LIMIT or raw[:8] != b'HIAOBR02':
        raise AssertionError('complete actual native observer framing differs')
    result, clock = struct.unpack_from('<2Q', raw, 8)
    returned_source = raw[24:24+len(source)]
    returned_output = raw[24+len(source):24+len(source)+LIMIT]
    workspace = raw[24+len(source)+LIMIT:]
    if returned_source != source or returned_output != output:
        raise AssertionError('actual immutable source or shared output differs')
    row.update(result_u64=result, native_elapsed_ns=clock,
        workspace=pin(workspace), error_u64=struct.unpack_from('<Q', workspace, 40)[0])
    return row, (0, result, returned_source, returned_output, workspace)


def qualify(compiler, observer_path, output):
    directory = Path(output).resolve()
    directory.mkdir(mode=0o700, exist_ok=False)
    compiler, observer_path = Path(compiler).resolve(), Path(observer_path).resolve()
    original_image, native_observer = compiler.read_bytes(), observer_path.read_bytes()
    if (len(original_image) != 641344 or sha256(original_image).hexdigest() != ORIGINAL_SHA256
            or len(native_observer) != 1107 or sha256(native_observer).hexdigest() != OBSERVER_SHA256):
        raise ValueError('fixed original compiler or observer differs')
    source = qualification.SOURCE.read_bytes()
    candidate = (ROOT / 'examples/hia_bootstrap/selfhost_line_scan.hepta').read_bytes()
    if render_assembly(document()[0]).encode() != candidate:
        raise ValueError('checked-in candidate differs from its complete registered author')
    controls = cases()
    if len(controls) != 239:
        raise ValueError('fixed complete native control source inventory differs')
    captured = {p: (ROOT / p).read_bytes() for p in (
        'tools/generate_hia_selfhost.py', 'tools/hia_selfhost_names.py',
        'tools/hia_selfhost_line_scan.py', 'tools/qualify_hia_selfhost_line_scan.py',
        'tools/qualify_hia_selfhost.py', 'tools/hia_selfhost_native_observer.py',
        'examples/hia_bootstrap/selfhost.hepta', 'examples/hia_bootstrap/selfhost_line_scan.hepta')}
    registration = {'schema': 'hepta.hia.selfhost-line-scan-native.v1',
        'qualification_seconds': 120, 'cleanup_seconds': 3,
        'per_call': {'cpu_seconds': 10, 'wall_seconds': 20, 'address_bytes': 256 << 20,
                     'stack_bytes': 8 << 20, 'output_capacity': LIMIT, 'workspace_bytes': LIMIT},
        'source_pins': {p: pin(raw) for p, raw in captured.items()},
        'compiler': pin(original_image), 'observer': pin(native_observer),
        'case_count': len(controls), 'native_differential_calls': len(controls) * 4,
        'cases': [{'labels': c['labels'], 'source': pin(c['source'])} for c in controls],
        'whole_cold_qualified': False, 'performance_qualified': False}
    (directory / 'REGISTRATION.json').write_text(json.dumps(registration, indent=2, sort_keys=True) + '\n')
    qualification.NATIVE_OBSERVER = observer_path
    construction = []

    def build(label, image, raw, fill=0):
        path, receipt = qualification.compile_stage(directory, label, image, raw, workspace_fill=fill)
        construction.append(receipt)
        return path

    original_copy = build('original-original', compiler, source)
    if original_copy.read_bytes() != original_image:
        raise AssertionError('original compiler does not reproduce its complete pinned image')
    changed = build('original-candidate', compiler, candidate)
    if sha256(changed.read_bytes()).hexdigest() != CANDIDATE_SHA256:
        raise AssertionError('candidate native image differs from registered complete image')
    rebuilt_original = build('candidate-original', changed, source)
    rebuilt = build('candidate-candidate', changed, candidate)
    filled = build('candidate-candidate-filled', changed, candidate, 0x5a)
    if (rebuilt_original.read_bytes() != original_image
            or rebuilt.read_bytes() != changed.read_bytes() or filled.read_bytes() != changed.read_bytes()):
        raise AssertionError('cross compilation or filled workspace changes complete output')
    images = []
    for label, image, raw in (('original', compiler, source), ('candidate', changed, candidate)):
        modified = qualification.mutate_compiler(raw)
        stages = []
        for step in ('M1', 'M2', 'M3'):
            image = build(label + '-' + step, image, modified, 0x5a if step == 'M3' else 0)
            stages.append(image.read_bytes())
        if stages[0] == stages[1] or stages[1] != stages[2]:
            raise AssertionError('original wrapper mutation relation differs')
        images.append(stages[-1])
    if sha256(images[0]).hexdigest() != MODIFIED_SHA256:
        raise AssertionError('complete original modified compiler differs')
    pairs = (('original-wrapper', original_image, changed.read_bytes()),
             ('modified-wrapper', images[0], images[1]))
    count = 0
    returned_errors = set()
    log = (directory / 'OBSERVATIONS.jsonl').open('x', buffering=1)
    try:
        for index, case in enumerate(controls):
            (directory / ('case-' + str(index) + '.source')).write_bytes(case['source'])
            for family, before, after in pairs:
                baseline, expected = observe(directory, f'{index}-{family}-original', native_observer, before, case['source'])
                changed_row, actual = observe(directory, f'{index}-{family}-candidate', native_observer, after, case['source'])
                equal = expected == actual
                row = {'case': index, 'labels': case['labels'], 'family': family,
                       'original': baseline, 'candidate': changed_row, 'complete_semantics_equal': equal}
                log.write(json.dumps(row, sort_keys=True) + '\n')
                if not equal:
                    raise AssertionError({'complete_native_differential_failed': index, 'family': family})
                if 'error_u64' in baseline:
                    returned_errors.add(baseline['error_u64'])
                count += 2
    finally:
        log.close()
    if (count != len(controls) * 4 or compiler.read_bytes() != original_image
            or observer_path.read_bytes() != native_observer
            or any((ROOT / p).read_bytes() != raw for p, raw in captured.items())):
        raise AssertionError('final source, native input or observation inventory changed')
    result = {'schema': registration['schema'], 'passed': True,
        'whole_cold_qualified': False, 'performance_qualified': False,
        'case_count': len(controls), 'native_differential_calls': count,
        'construction_calls': construction, 'returned_error_codes': sorted(returned_errors),
        'candidate': pin(changed.read_bytes()), 'candidate_modified': pin(images[1]),
        'complete_output_and_workspace_compared': True,
        'all_original_refusal_sources_retained': True}
    (directory / 'RESULT.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--observer', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--worker', action='store_true')
    args = parser.parse_args()
    if args.worker:
        result = qualify(args.compiler, args.observer, args.output)
        print(json.dumps({k: v for k, v in result.items() if k != 'construction_calls'}, sort_keys=True))
        return 0
    from tools.hia_selfhost_process_owner import run_owned
    out = args.output.resolve()
    out.mkdir(mode=0o700, exist_ok=False)
    result = run_owned([sys.executable, str(Path(__file__).resolve()), '--worker',
        '--compiler', str(args.compiler.resolve()), '--observer', str(args.observer.resolve()),
        '--output', str(out / 'native')], cwd=ROOT,
        env={'PATH': '/usr/local/bin:/usr/bin:/bin', 'PYTHONPATH': str(ROOT),
             'PYTHONDONTWRITEBYTECODE': '1', 'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8',
             'TMPDIR': str(out)}, stdout_path=out / 'stdout.log', stderr_path=out / 'stderr.log',
        receipt_path=out / 'owner.json', qualification_seconds=120, cleanup_seconds=3)
    print(json.dumps(result, sort_keys=True))
    return 0 if result.get('status') == 'OWNED_PROCESS_COMPLETED' and result.get('returncode') == 0 else 1


if __name__ == '__main__':
    raise SystemExit(main())
