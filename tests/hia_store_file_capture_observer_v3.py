"""Run the unchanged v2 observer, then publish the explicit v3 boundary.

All original collection calls still occur inside the exact v2 oracle.  Its
complete result, including a nonzero comparison return, remains in raw-v2/.
The collector callback observes those calls; it never collects or changes GC
configuration, callbacks owned by others, product objects, or tracebacks.
"""
from __future__ import annotations

import argparse
import gc
from hashlib import sha256
from pathlib import Path
import platform
import shutil
import sys
import types

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from tests import hia_store_file_capture_owned_fd_v2_observer as v2
from tools import read_hia_store_file_capture_observations_v3 as reader


def put(path, value):
    raw = reader.canonical(value) + b'\n'
    with Path(path).open('xb') as stream:
        stream.write(raw)
    return reader.pin_bytes(raw)


def _configuration():
    return {'threshold': list(gc.get_threshold()), 'debug': gc.get_debug(),
            'enabled': gc.isenabled()}


class CollectorWitness:
    """Observe only the original explicit callsite, without touching its locals."""

    def __init__(self, cases, inputs_pin):
        self.ids = [case['id'] for case in cases if case.get('explicit_gc', False)]
        self.inputs_pin = inputs_pin
        self.line = reader.collector_source_line()
        self.code = v2.oracle.observe.__code__
        self.events, self.errors = [], []
        self.pending = None
        self.completed = 0
        self.before = self.after = None
        self.callbacks_before = ()
        self.collect = None
        self.builtin_unchanged = self.callbacks_unchanged = self.removed = False

    def __enter__(self):
        self.collect = gc.collect
        reader.reject(type(self.collect) is types.BuiltinFunctionType
                      and self.collect.__name__ == 'collect'
                      and self.collect.__self__ is gc and v2.oracle.gc is gc,
                      'the exact oracle does not use the actual builtin collector')
        reader.reject(Path(self.code.co_filename).resolve() ==
                      (ROOT / 'tests/hia_store_file_capture_owned_fd_v2_oracle.py').resolve(),
                      'the observed oracle code belongs to another source')
        self.before = _configuration()
        self.callbacks_before = tuple(gc.callbacks)
        gc.callbacks.append(self)
        return self

    def __call__(self, phase, info):
        frame = sys._getframe(1)
        try:
            if frame.f_code is not self.code or frame.f_lineno != self.line:
                return
            if (type(info) is not dict or set(info) != {'generation', 'collected', 'uncollectable'}
                    or any(type(info[key]) is not int or info[key] < 0 for key in info)
                    or info['generation'] != 2):
                self.errors.append('original call has invalid collector event')
                return
            if phase == 'start':
                if self.pending is not None or self.completed >= len(self.ids):
                    self.errors.append('unexpected original collector start')
                    return
                self.pending = self.ids[self.completed]
            elif phase == 'stop':
                if self.pending is None:
                    self.errors.append('original collector stop has no matching start')
                    return
            else:
                self.errors.append('unknown original collector phase')
                return
            self.events.append({'id': self.pending, 'phase': phase, **info})
            if phase == 'stop':
                self.pending = None
                self.completed += 1
        except BaseException as error:
            # Callback exceptions would otherwise become unraisable and could
            # be missed by a child. Retain only a string, never an exception/TB.
            self.errors.append('collector witness callback failed: ' + type(error).__name__)
        finally:
            del frame

    def __exit__(self, kind, error, traceback):
        # Remove this exact observer only; never clear or restore another
        # caller's callbacks or any GC configuration.
        indices = [index for index, callback in enumerate(gc.callbacks) if callback is self]
        for index in reversed(indices):
            del gc.callbacks[index]
        self.removed = len(indices) == 1 and all(callback is not self for callback in gc.callbacks)
        current = tuple(gc.callbacks)
        self.callbacks_unchanged = (len(current) == len(self.callbacks_before)
                                   and all(a is b for a, b in zip(current, self.callbacks_before)))
        self.after = _configuration()
        self.builtin_unchanged = (gc.collect is self.collect
                                  and type(gc.collect) is types.BuiltinFunctionType
                                  and v2.oracle.gc is gc
                                  and v2.oracle.observe.__code__ is self.code)
        if self.pending is not None or self.completed != len(self.ids):
            self.errors.append('not every declared original collector call completed')
        if kind is None:
            reader.witness_counts(self.document(), [
                {'id': identity, 'explicit_gc': True} for identity in self.ids], self.inputs_pin)
        return False

    def document(self):
        return {'schema': reader.WITNESS_SCHEMA, 'inputs': self.inputs_pin,
                'ordered_explicit_ids': self.ids, 'collector_source_line': self.line,
                'oracle_source_sha256':
                    reader.LEGACY_PINS['tests/hia_store_file_capture_owned_fd_v2_oracle.py'],
                'events': self.events, 'errors': self.errors,
                'collector_builtin_unchanged': self.builtin_unchanged,
                'other_callbacks_unchanged': self.callbacks_unchanged,
                'own_callback_removed': self.removed,
                'gc_configuration_before': self.before,
                'gc_configuration_after': self.after}


def run(lane, inputs_path, output, expected_path=None, manifest=None):
    inputs_path, output = Path(inputs_path).absolute(), Path(output).absolute()
    inputs_raw = inputs_path.read_bytes()
    _, cases = reader.input_cases(inputs_raw)
    ids = [case['id'] for case in cases]
    before = reader.source_snapshot()
    authority = None
    if lane != 'original':
        reader.reject(expected_path is not None, 'candidate requires original-only v3 authority')
        expected_path = Path(expected_path).absolute()
        authority = reader.read_original_authority(expected_path)
        reader.reject(authority['inputs_raw'] == inputs_raw,
                      'candidate inputs differ from the frozen original domain')
    else:
        reader.reject(expected_path is None and manifest is None,
                      'original-only lane has candidate arguments')
    output.mkdir(mode=0o700)
    put(output / 'source-before.json', before)
    monitor = CollectorWitness(cases, reader.pin_bytes(inputs_raw))
    try:
        with monitor:
            # This is the original v2 implementation, including its measurement
            # order, complete raw streams, source custody and true return code.
            raw_returncode = v2.run(
                lane, inputs_path, output / 'raw-v2',
                None if authority is None else authority['raw_authority_path'], manifest)
    finally:
        put(output / 'collector-witness.json', monitor.document())
    raw_report_bytes = (output / 'raw-v2/report.json').read_bytes()
    raw_report_pin = reader.pin_bytes(raw_report_bytes)
    raw_report, _ = reader.read_v2_report(
        output / 'raw-v2', raw_report_pin, inputs_raw, lane, raw_returncode, manifest=manifest)
    raw_pins = {name: reader.report_file_pin(raw_report, name) for name in reader.V2_FILES}
    counts = reader.witness_counts(monitor.document(), cases, reader.pin_bytes(inputs_raw))
    raw_rows = reader.iter_rows(output / 'raw-v2/observations.jsonl',
                               raw_pins['observations.jsonl'], ids)
    expected_rows = None
    if authority is not None:
        original = authority['lanes']['complete-first']
        expected_rows = reader.iter_rows(original['directory'] / 'raw-v2/observations.jsonl',
                                         original['raw_files']['observations.jsonl'], ids)
    failures = 0
    with (output / 'observations.jsonl').open('xb') as public, \
         (output / 'differences.jsonl').open('xb') as differences:
        for case in cases:
            observed, _ = next(raw_rows)
            projected = reader.public_record(observed, case)
            if case.get('explicit_gc', False):
                reader.reject(observed[reader.TELEMETRY_FIELD] == counts[case['id']],
                              'raw collector return differs from its actual stop')
            public.write(reader.canonical(projected) + b'\n')
            if expected_rows is not None:
                expected, _ = next(expected_rows)
                compared = reader.difference_row(
                    case['id'], reader.public_record(expected, case), projected)
                failures += int(bool(compared['differences']))
                differences.write(reader.canonical(compared) + b'\n')
    reader.reject(next(raw_rows, None) is None, 'unconsumed raw v2 observation')
    if expected_rows is not None:
        reader.reject(next(expected_rows, None) is None, 'unconsumed original observation')
    shutil.copyfile(output / 'raw-v2/raw-tracebacks.jsonl', output / 'raw-tracebacks.jsonl')
    pins = {name: reader.stream_pin(output / name) for name in reader.PUBLIC_FILES}
    after = reader.source_snapshot()
    put(output / 'source-after.json', after)
    reader.reject(before == after and inputs_path.read_bytes() == inputs_raw,
                  'source or input changed during the complete child')
    if authority is not None:
        reader.reject(expected_path.read_bytes() == authority['authority_raw'],
                      'original authority changed during the complete child')
    report = {
        'schema': reader.LANE_SCHEMA, 'contract': reader.CONTRACT, 'lane': lane,
        'semantic_reference': 'owned-fd-v2',
        'telemetry_field': '/' + reader.TELEMETRY_FIELD,
        'v2_observations_relabelled_as_pass': False,
        'whole_stack_qualified': False,
        'runtime': sys.version, 'runtime_version': list(sys.version_info[:3]),
        'implementation': platform.python_implementation(), 'executable': sys.executable,
        'inputs': reader.pin_bytes(inputs_raw), 'count': len(cases), 'ordered_ids': ids,
        'manifest': None if manifest is None else str(Path(manifest).resolve(strict=True)),
        'differences': failures, 'source_before': before, 'source_after': after,
        'native_or_VM_entries': raw_report['native_or_VM_entries'],
        'actual_image_sha256': raw_report['actual_image_sha256'],
        'candidate_source_manifest_image_pins': raw_report['candidate_source_manifest_image_pins'],
        'raw_v2': {'returncode': raw_returncode, 'report': raw_report_pin,
                   'files': raw_pins, 'differences': raw_report['differences']},
        'original_authority': None if authority is None else
            {'path': str(expected_path), 'pin': authority['authority_pin']},
        'files': {name: pin['sha256'] for name, pin in pins.items()},
        'file_sizes': {name: pin['bytes'] for name, pin in pins.items()},
    }
    report_pin = put(output / 'report.json', report)
    reader.read_lane(output, inputs_raw, report_pin=report_pin, lane=lane,
                     original=None if authority is None else authority['lanes']['complete-first'],
                     manifest=manifest, require_public_pass=False)
    return 0 if failures == 0 else 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--lane', choices=('original', 'vm', 'native'), required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--expected', type=Path)
    parser.add_argument('--manifest', type=Path)
    args = parser.parse_args()
    raise SystemExit(run(args.lane, args.inputs, args.output, args.expected, args.manifest))


if __name__ == '__main__':
    main()
