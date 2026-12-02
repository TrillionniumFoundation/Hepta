"""Record complete existing snapshot-v3 raw observations and actual GC evidence.

No product method, fake provider, input, lifetime event or GC setting is changed.
The callback observes only the original explicit collect call.  The old raw
report is retained byte for byte; this wrapper publishes a separate contract.
"""
from __future__ import annotations
import argparse
import ast
import gc
from pathlib import Path
import sys
import types

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tests import hia_slot_operations_observer as base
from tools import read_hia_slot_public_observations_v4 as reader
from tests.hia_slot_operations_qualification_support import (
    admit_cases, admit_product, canonical, regular_bytes, write_json,
)


def configuration():
    return {'enabled': gc.isenabled(), 'threshold': list(gc.get_threshold()), 'debug': gc.get_debug()}


def frozen_observe_code(oracle_root):
    """Compile the exact admitted revision without executing its input code."""
    path = Path(oracle_root) / 'observe_originals.py'
    raw = regular_bytes(path)
    reader.require(reader.sha(raw) == reader.ORACLE_SHA256, 'original observer bytes differ')
    tree = ast.parse(raw, filename=str(path))
    final = tree.body[-1]
    reader.require(isinstance(final, ast.If) and ast.unparse(final.test) == "__name__ == '__main__'",
                   'original observer entry guard differs')
    admitted = ast.Module(body=tree.body[:-1], type_ignores=tree.type_ignores)
    from tests.hia_slot_observer_capture import rewrite_snapshot_calls
    rewrite_snapshot_calls(admitted)
    module = compile(admitted, str(path), 'exec', dont_inherit=True, optimize=sys.flags.optimize)
    worlds = [value for value in module.co_consts if type(value) is types.CodeType and value.co_name == 'World']
    reader.require(len(worlds) == 1, 'frozen World code differs')
    observed = [value for value in worlds[0].co_consts
                if type(value) is types.CodeType and value.co_name == 'observe']
    reader.require(len(observed) == 1, 'frozen observe code differs')
    return observed[0]


class CollectorWitness:
    def __init__(self, namespace, cases, input_pin, oracle_root):
        self.namespace, self.cases, self.input_pin = namespace, cases, input_pin
        self.oracle_root = Path(oracle_root)
        self.ids = reader.declared_collections(cases)
        self.function = namespace['World'].observe
        self.code = self.function.__code__
        reader.require(self.code == frozen_observe_code(oracle_root)
                       and self.function.__globals__ is namespace,
                       'actual World method is not the exact admitted capture revision')
        self.line = reader.collector_line(oracle_root)
        self.events, self.errors = [], []
        self.pending, self.completed = None, 0
        self.before = self.after = None
        self.callbacks_before, self.collect = (), None
        self.builtin_unchanged = self.callbacks_unchanged = self.removed = False

    def __enter__(self):
        self.collect = gc.collect
        reader.require(type(self.collect) is types.BuiltinFunctionType
            and self.collect.__name__ == 'collect' and self.collect.__self__ is gc
            and self.namespace['gc'] is gc,
            'original explicit call does not use the actual builtin collector')
        reader.require(Path(self.code.co_filename).resolve() ==
            (self.oracle_root / 'observe_originals.py').resolve(),
            'observed World code belongs to another source')
        self.before, self.callbacks_before = configuration(), tuple(gc.callbacks)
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
                self.errors.append('invalid actual collector event')
                return
            if phase == 'start':
                if self.pending is not None or self.completed >= len(self.ids):
                    self.errors.append('unexpected explicit collector start')
                    return
                self.pending = self.ids[self.completed]
            elif phase == 'stop':
                if self.pending is None:
                    self.errors.append('explicit collector stop lacks a start')
                    return
            else:
                self.errors.append('unknown collector phase')
                return
            self.events.append({'id': self.pending, 'phase': phase, **info})
            if phase == 'stop':
                self.pending = None
                self.completed += 1
        except BaseException as error:
            self.errors.append('collector callback failed: ' + type(error).__name__)
        finally:
            del frame

    def __exit__(self, kind, error, traceback):
        indices = [i for i, callback in enumerate(gc.callbacks) if callback is self]
        for index in reversed(indices):
            del gc.callbacks[index]
        self.removed = len(indices) == 1 and all(callback is not self for callback in gc.callbacks)
        current = tuple(gc.callbacks)
        self.callbacks_unchanged = (len(current) == len(self.callbacks_before)
            and all(a is b for a, b in zip(current, self.callbacks_before)))
        self.after = configuration()
        self.builtin_unchanged = (gc.collect is self.collect
            and type(gc.collect) is types.BuiltinFunctionType
            and self.namespace['gc'] is gc
            and self.namespace['World'].observe is self.function
            and self.function.__code__ is self.code)
        if self.pending is not None or self.completed != len(self.ids):
            self.errors.append('not every declared original collection completed')
        if kind is None:
            reader.witness_counts(self.document(), self.cases, self.input_pin, self.oracle_root)
        return False

    def document(self):
        return {'schema': reader.WITNESS_SCHEMA, 'contract': reader.CONTRACT,
            'input': self.input_pin, 'ordered_explicit_ids': self.ids,
            'oracle_sha256': reader.ORACLE_SHA256, 'function': 'World.observe',
            'collector_line': self.line, 'events': self.events, 'errors': self.errors,
            'builtin_unchanged': self.builtin_unchanged,
            'original_method_code_verified': True,
            'other_callbacks_unchanged': self.callbacks_unchanged,
            'own_callback_removed': self.removed,
            'gc_before': self.before, 'gc_after': self.after}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('root', 'oracle-root', 'derived-inputs', 'product-freeze', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--product-freeze-sha256', required=True)
    parser.add_argument('--group', choices=('original248', 'derived7574'), required=True)
    parser.add_argument('--backend', choices=('original', 'vm', 'native'), required=True)
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--capture-version', choices=(reader.CAPTURE_VERSION,), required=True)
    args = parser.parse_args()
    cases, input_pin = admit_cases(args.oracle_root, args.derived_inputs, args.group)
    product = admit_product(args.root, args.product_freeze, args.product_freeze_sha256)
    reader.require(all(name in product for name in reader.V4_SOURCES),
                   'public-v4 implementation is not in the component freeze')
    actual_observe_all = base.observe_all
    witnesses = []

    def witnessed(namespace, actual_cases, output):
        reader.require(canonical(actual_cases) == canonical(cases), 'actual frozen case list differs')
        monitor = CollectorWitness(namespace, cases, input_pin, args.oracle_root)
        witnesses.append(monitor)
        try:
            with monitor:
                return actual_observe_all(namespace, actual_cases, output)
        finally:
            write_json(Path(output) / 'collector-witness.json', monitor.document())

    base.observe_all = witnessed
    try:
        code = base.main()
    finally:
        intact = base.observe_all is witnessed
        base.observe_all = actual_observe_all
        reader.require(intact, 'actual observer interception changed during execution')
    reader.require(type(code) is int and code == 0 and len(witnesses) == 1,
                   'complete existing observer did not naturally succeed')
    counts = reader.witness_counts(witnesses[0].document(), cases, input_pin, args.oracle_root)
    captures = reader.Captures()
    names = [*reader.ORIGINAL_RAW_FILES, 'collector-witness.json']
    if args.backend != 'original':
        names.append('controller.json')
    for name in names:
        captures.capture(args.output / name)
    rows = captures.rows(args.output / 'observations.jsonl')
    with (args.output / 'public-observations.jsonl').open('xb') as stream:
        for case in cases:
            row = next(rows, None)
            reader.require(row is not None, 'complete raw observer stream ended early')
            public, _ = reader.public_record(row, case, counts)
            stream.write(canonical(public) + b'\n')
    reader.require(next(rows, None) is None, 'unconsumed complete raw observations')
    names.append('public-observations.jsonl')
    files = {name: captures.capture(args.output / name) for name in names}
    reader.require(admit_product(args.root, args.product_freeze, args.product_freeze_sha256) == product,
                   'component source changed during public projection')
    captures.stable()
    write_json(args.output / 'contract.json', {
        'schema': reader.CONTRACT, 'kind': 'complete-child',
        'observer_capture_version': reader.CAPTURE_VERSION,
        'original_v1_relabelled_as_pass': False,
        'telemetry_path': '/events/<original-index>/values/collected',
        'input': input_pin, 'backend': args.backend, 'group': args.group,
        'base_observer_returncode': code, 'files': files})
    captures.stable()
    reader.require(admit_product(args.root, args.product_freeze, args.product_freeze_sha256) == product,
                   'component source changed at the public observer terminal boundary')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
