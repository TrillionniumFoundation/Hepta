"""Native qualification of the explicit direct-edge/private-literal composition.

The original direct-edge CLI executes the actual combined artifact.  The
complete original private-literal qualifier then executes actual A and A+B
images, retaining its fallback byte equality, all 93 controls, graph oracle,
mutants, refusals, traps and native seed timeouts.  Only its author context and
fixed transform entry receive a caller-local, completely verified projection.
No module globals, original qualifier source, admission limit or cold budget
is changed.  This component result is not a complete cold qualification.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time
import traceback
from types import FunctionType, SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_worker_config_json import document
from tools import generate_hia_seed_cold_endian_shift_backend as author
from tools import qualify_hia_seed_private_literals as original_private
from tools.hia_seed_endian_composition import composition_program, inverse_outputs

ENTRY = 'seed_cold_endian_shift_backend'
ORIGINAL_QUALIFIERS = {
    'tools/qualify_hia_seed_direct_edges.py':
        '2412b57a7f8b3dfbf016dea48eededd60e6c73d81f7e7bde5a034d20e75ea15e',
    'tools/qualify_hia_seed_private_literals.py':
        'e440063496df4668ff03c03ee41c842593ce9345c6ac74eea3d11b1c0e5acbc8',
}


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _capture():
    paths = tuple(ORIGINAL_QUALIFIERS) + (
        'tools/qualify_hia_seed_endian_composition.py',
        'tools/hia_seed_endian_composition.py',
        'tools/hia_seed_direct_edges.py',
        'tools/hia_seed_private_literals.py',
        'tools/hia_seed_private_literal_controls.py',
        'tools/generate_hia_seed_cold_endian_shift_backend.py',
        'tools/generate_hia_seed_cold_bulk_word_backend.py',
        'examples/hia_bootstrap/' + ENTRY + '.hepta',
        'examples/hia_bootstrap/seed_cold_bulk_word_backend.hepta',
    )
    captured = {path: (ROOT / path).read_bytes() for path in paths}
    for path, expected in ORIGINAL_QUALIFIERS.items():
        if sha256(captured[path]).hexdigest() != expected:
            raise ValueError('complete original native qualifier differs: ' + path)
    return captured


def qualify_private_from_direct(bootstrap, output, parent, current):
    if current != composition_program(parent):
        raise ValueError('native composition differs from its complete author')
    projections = inverse_outputs(parent, current)
    direct = projections['direct-edge']
    actual = (ROOT / 'examples/hia_bootstrap' / (ENTRY + '.hepta')).read_bytes()
    if actual != render_assembly(document(current, ENTRY)).encode():
        raise ValueError('actual native source differs from the complete composition')

    original_author = original_private.author
    original_transform = original_private.source_program
    original = original_private.qualify
    calls = []

    def add_private_to_direct(source):
        accepted = source == direct
        calls.append({'input': pin(source.encode()), 'accepted': accepted})
        if not accepted:
            raise ValueError('fixed complete direct-edge source differs')
        # Authenticate the whole combined source before returning a transform
        # result.  Reapplication and all changed-parent controls still refuse.
        if inverse_outputs(parent, current)['direct-edge'] != source:
            raise ValueError('native direct-edge projection inverse differs')
        return current

    scope = dict(original.__globals__)
    scope['author'] = SimpleNamespace(word_read_program=lambda: direct,
                                     program=lambda: current)
    scope['source_program'] = add_private_to_direct
    retained = FunctionType(original.__code__, scope, original.__name__,
                            original.__defaults__, original.__closure__)
    retained.__kwdefaults__ = original.__kwdefaults__
    retained(bootstrap, output)
    if original_private.author is not original_author or original_private.source_program is not original_transform:
        raise ValueError('original private native qualifier globals changed')
    if original_private.qualify is not original:
        raise ValueError('original private native qualifier method changed')
    if [call['accepted'] for call in calls] != [True, False, False, False]:
        raise ValueError('original private native parent controls differ')
    if author.word_read_program() != parent or author.program() != current:
        raise ValueError('production native source author changed')
    if (ROOT / 'examples/hia_bootstrap' / (ENTRY + '.hepta')).read_bytes() != actual:
        raise ValueError('actual native composition artifact changed')
    return calls


def qualify(bootstrap, output):
    output = Path(output).resolve()
    output.mkdir(mode=0o700, exist_ok=False)
    captured = _capture()
    parent, current = author.word_read_program(), author.program()
    projections = inverse_outputs(parent, current)
    report = {
        'schema': 'hepta.hia.endian-composition-native-qualification.v1',
        'passed': False,
        'whole_cold_qualified': False,
        'source_pins': {path: pin(raw) for path, raw in captured.items()},
        'complete_sources': {name: pin(raw.encode()) for name, raw in
                             {**projections, 'composition': current}.items()},
        'original_native_qualifiers_unchanged': True,
        'original_native_seed_call_timeout_seconds': 30,
        'original_cold_budget_changed': False,
    }
    started = time.monotonic_ns()
    try:
        direct_output = output / 'direct-edge-original'
        command = [sys.executable, '-I', '-S', '-B',
                   str(ROOT / 'tools/qualify_hia_seed_direct_edges.py'),
                   '--bootstrap', str(Path(bootstrap).resolve()),
                   '--output', str(direct_output)]
        with (output / 'direct.stdout').open('xb') as stdout, (
                output / 'direct.stderr').open('xb') as stderr:
            direct = subprocess.run(command, cwd=ROOT, stdout=stdout, stderr=stderr)
        report['direct_returncode'] = direct.returncode
        if direct.returncode != 0:
            raise ValueError('original direct-edge native CLI failed')
        direct_report = json.loads((direct_output / 'qualification.json').read_text())
        if not direct_report['passed'] or direct_report['whole_cold_qualified']:
            raise ValueError('original direct-edge native report differs')
        report['direct_profiles'] = {
            name: {key: row[key] for key in
                   ('cases', 'rejection_controls', 'trap_controls',
                    'parent_source', 'candidate_source', 'B1', 'B2', 'B3')}
            for name, row in direct_report['profiles'].items()
        }

        private_output = output / 'private-from-direct-original'
        report['private_parent_controls'] = qualify_private_from_direct(
            bootstrap, private_output, parent, current)
        private_report = json.loads((private_output / 'qualification.json').read_text())
        if not private_report['passed'] or private_report['whole_cold_qualified']:
            raise ValueError('original private-literal native report differs')
        if (private_report['exhaustive_graphs'] != 3461
                or len(private_report['controls']) != 93
                or len(private_report['mutants']) != 6
                or private_report['rejections'] != 14):
            raise ValueError('original private-literal native control inventory differs')
        report['private_from_direct'] = {
            'parent': private_report['parent'],
            'B1': private_report['B1'], 'B2': private_report['B2'],
            'B3': private_report['B3'],
            'exhaustive_graphs': private_report['exhaustive_graphs'],
            'controls': len(private_report['controls']),
            'mutants': len(private_report['mutants']),
            'rejections': private_report['rejections'],
            'fallback_byte_equality_retained': True,
            'full_buffers_and_canaries_retained': True,
        }
        if any((ROOT / path).read_bytes() != raw for path, raw in captured.items()):
            raise ValueError('native composition source changed during qualification')
        report['source_unchanged'] = True
        report['passed'] = True
        print('ENDIAN_COMPOSITION_NATIVE_PASS', json.dumps(report, sort_keys=True), flush=True)
    except BaseException:
        report['error'] = traceback.format_exc()
        raise
    finally:
        report['elapsed_ns'] = time.monotonic_ns() - started
        (output / 'REPORT.json').write_text(json.dumps(report, indent=2) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bootstrap', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    qualify(args.bootstrap, args.output)


if __name__ == '__main__':
    main()
