"""Current immutable-input lazy controls, separate from the pinned R12 domain.

The twelve actions and their complete exception/generator observations are the
unchanged original exercise. Only its world is replaced by admitted current
Core providers. Two executions of the complete current reference are sealed
before importing the optional native owner. No historical expected value is
relabelled as a current-input observation.
"""
from __future__ import annotations

import argparse
import ast
import builtins
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import textwrap
import types
import weakref

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tests import hia_service_verification_lazy as original_lazy
from tests import hia_service_verification_oracle as oracle

ABSENT = object()
OPTIONAL = 'hepta.hia_service_verification_native'
SELECTOR = 'HEPTA_HIA_SERVICE_VERIFICATION_MANIFEST'
# Current source adds immutable-source validation and calls the real signature
# helper (two all() expressions per one-function program). The old R12 world
# supplied its own signature provider. Preserve these extra current generators.
GENERATOR_ROLES = (
    ('immutable-source-types', 'any'),
    ('original-signature-parameters', 'all'), ('original-signature-returns', 'all'),
    ('revised-signature-parameters', 'all'), ('revised-signature-returns', 'all'),
    ('original-block-sizes', 'sum'), ('original-pure-operations', 'any'),
    ('original-acyclic-targets', 'all'), ('revised-block-sizes', 'sum'),
    ('revised-pure-operations', 'any'), ('revised-acyclic-targets', 'all'),
    ('finite-input-bits', 'sum'))


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def write(path, value):
    raw = oracle.canonical(value) + b'\n'
    with Path(path).open('xb') as stream:
        stream.write(raw)
    return pin(raw)


def extract(raw, name, class_name=None):
    tree = ast.parse(raw)
    body = tree.body if class_name is None else next(
        item.body for item in tree.body
        if isinstance(item, ast.ClassDef) and item.name == class_name)
    node = next(item for item in body
                if isinstance(item, ast.FunctionDef) and item.name == name)
    first = min([node.lineno] + [item.lineno for item in node.decorator_list])
    return b''.join(raw.splitlines(keepends=True)[first - 1:node.end_lineno])


def exercise_source():
    raw = Path(original_lazy.__file__).read_bytes()
    old = extract(raw, 'exercise')
    before = (
        "def exercise(spec,factory=oracle.original_factory):\n"
        "    base=json.loads((oracle.ORIGINALS/'cases.json').read_bytes())['base_cases']\n"
        "    case=dict(next(x for x in base if x['id']=='behavior.finite.outer0'))\n"
        "    case['outer']=spec['outer'];world=oracle.World(case,factory)\n")
    after = "def exercise(spec,factory):\n    world=CurrentWorld(spec,factory)\n"
    assert old.decode().count(before) == 1 and after not in old.decode()
    source = old.decode().replace(before, after).encode()
    assert source.decode().replace(after, before).encode() == old
    scope = dict(vars(original_lazy), CurrentWorld=CurrentWorld)
    exec(compile(source, 'current_identity_lazy_exercise.py', 'exec', dont_inherit=True), scope)
    return scope['exercise'], source, {
        'original_file': pin(raw), 'original_complete_exercise': pin(old),
        'current_exercise': pin(source), 'before': before, 'after': after,
        'complete_original_exercise_inverse_exact': True,
        'all_twelve_actions_outer_contexts_and_observation_fields_unchanged': True}


def code_shape(code):
    return (code.co_code, code.co_names, code.co_varnames, code.co_cellvars,
            code.co_freevars, code.co_flags, code.co_exceptiontable,
            tuple(code_shape(x) if isinstance(x, types.CodeType)
                                   else x for x in code.co_consts))


def current_reference(raw, api):
    source = extract(raw, '_behavior_equivalence', 'HIAAgentService')
    retained = api._SERVICE_VERIFICATION_REFERENCE_1
    assert retained.__globals__ is vars(api)
    # Compile the complete physical source without executing it. Keeping its
    # module future flags, class scope and original line positions preserves
    # CPython's exact instructions and exception table, not just the AST body.
    complete = compile(raw, str(ROOT / 'hepta/hia_agent_service.py'), 'exec', dont_inherit=True)
    service = next(item for item in complete.co_consts
                   if isinstance(item, types.CodeType) and item.co_name == 'HIAAgentService')
    code = next(item for item in service.co_consts
                if isinstance(item, types.CodeType) and item.co_name == '_behavior_equivalence')
    assert code_shape(code) == code_shape(retained.__code__)
    reference = types.FunctionType(code, vars(api), code.co_name, retained.__defaults__)
    return reference, source


def program_document(module):
    params = [{'name': 'x', 'type': 'bool'}]
    return {'schema': 'hepta.hia.program.v1', 'module': module,
            'functions': [{'name': 'identity', 'params': params,
                           'returns': ['bool'], 'effects': [], 'entry': 'entry',
                           'blocks': [{'id': 'entry', 'params': params, 'ops': [],
                                       'term': {'op': 'ret', 'values': ['x']}}]}]}


class CurrentWorld:
    def __init__(self, spec, factory):
        self.spec, self.factory = spec, factory
        self.events, self.refs = [], []
        self.fault = self.outer = None
        self.clock_calls = self.executions = 0
        self.originals = self.sources = None
        self.runtime = self.original_execute = None
        self.namespace = {'__builtins__': dict(vars(builtins)),
                          'time': types.SimpleNamespace(monotonic_ns=self.clock)}
        factory.world_created(self)

    def active(self):
        value = sys.exception()
        if value is None:
            return None
        if value is self.fault:
            return 'injected'
        if value is self.outer:
            return 'outer'
        return type(value).__module__ + '.' + type(value).__qualname__

    def event(self, name, value=None):
        self.events.append({'event': name, 'values': oracle.role(value),
                            'active': self.active()})

    def clock(self):
        self.clock_calls += 1
        self.event('clock', self.clock_calls)
        return 1_000_000_000 + self.clock_calls * 10_000

    def arguments(self):
        from hepta import hia_agent_service as api, hia_program as program
        owner = object.__new__(api.HIAAgentService)
        self.refs.append(('service', weakref.ref(owner)))
        first = program.verify_program(program_document('current_lazy_original'))
        second = program.verify_program(program_document('current_lazy_revised'))
        assert type(first) is program.VerifiedProgram and type(second) is program.VerifiedProgram
        assert first.canonical_bytes != second.canonical_bytes
        self.originals = (first, second)
        self.sources = tuple((item.canonical_bytes, item.structured_bytes) for item in self.originals)
        self.event('admitted-current-inputs', [
            {'canonical': pin(raw), 'structured': None if structured is None else pin(structured)}
            for raw, structured in self.sources])
        return owner, first, second, 200

    def install(self):
        from hepta import hia_program_runtime as runtime
        assert self.original_execute is None
        self.runtime, self.original_execute = runtime, runtime._execute_verified_program
        original = self.original_execute

        def execute(checked, function, arguments, **limits):
            result = original(checked, function, arguments, **limits)
            self.executions += 1
            self.event('actual-current-vm-execution', {
                'function': function, 'arguments': arguments, 'limits': limits, 'result': result})
            return result
        runtime._execute_verified_program = execute

    def alive(self):
        assert self.executions == 4, self.executions
        assert tuple((item.canonical_bytes, item.structured_bytes)
                     for item in self.originals) == self.sources
        self.event('complete-current-input-readback', {'actual_vm_calls': self.executions,
                                                     'source_bytes_unchanged': True})
        return [name for name, ref in self.refs if ref() is not None]

    def restore(self):
        if self.original_execute is not None:
            self.runtime._execute_verified_program = self.original_execute
            self.original_execute = None


class Factory:
    def __init__(self, reference, api, public=None):
        self.reference, self.api, self.public = reference, api, public
        self.world = None
        self.saved = []

    def world_created(self, world):
        assert self.world is None
        self.world = world

    def __call__(self, world, mode, arguments):
        assert world is self.world and mode == 'behavior'
        world.install()
        if self.public is not None:
            return self.public(world, mode, arguments)
        for name, value in world.namespace.items():
            if not name.startswith('__'):
                self.saved.append((name, vars(self.api).get(name, ABSENT)))
                setattr(self.api, name, value)
        world.namespace = vars(self.api)
        call = {'callee': self.reference, 'arguments': arguments}
        del arguments, world
        return call.pop('callee')(*call.pop('arguments'))

    def restore_case(self):
        if self.public is not None:
            self.public.restore_case()
        while self.saved:
            name, previous = self.saved.pop()
            if previous is ABSENT:
                delattr(self.api, name)
            else:
                setattr(self.api, name, previous)
        if self.world is not None:
            self.world.restore()
        self.world = None


def observe(exercise, factory):
    rows, errors = [], []
    for spec in original_lazy.CASES:
        try:
            row, raw = exercise(spec, factory)
            assert row['result']['status'] == 'returned', row['result']
            assert row['result']['value'][0] == 'proved', row['result']
            assert [step['provider'] for step in row['steps']] == [
                provider for _, provider in GENERATOR_ROLES], row['steps']
            rows.append(row)
            errors.append({'id': spec['id'], 'tracebacks': raw})
        finally:
            factory.restore_case()
    assert len(rows) == 12
    return rows, errors


def run_selected(manifest, output):
    output = Path(output); output.mkdir(mode=0o700)
    assert OPTIONAL not in sys.modules, 'current reference must precede optional native owner import'
    assert [(key, value) for key, value in os.environ.items()
            if key.startswith('HEPTA_HIA_')] == [(SELECTOR, str(manifest))]
    manifest_before = Path(manifest).read_bytes()
    source_names = (
        'tests/hia_service_verification_lazy_current.py',
        'tests/hia_service_verification_lazy.py', 'tests/hia_service_verification_oracle.py',
        'tests/hia_service_verification_observer.py',
        'hepta/hia_agent_service.py', 'hepta/hia_behavior_inputs.py',
        'hepta/hia_program.py', 'hepta/hia_program_runtime.py',
        'hepta/hia_program_runtime_batch.py', 'hepta/hia_service_verification_native.py',
        'hepta/hia_service_verification_protocol.py', 'hepta/hia_native_delivery.py',
        'examples/hia_bootstrap/service_verification.hepta')
    before = {name: (ROOT / name).read_bytes() for name in source_names}
    historical = {name: (oracle.ORIGINALS / name).read_bytes() for name in oracle.PINNED}
    assert all(sha256(raw).hexdigest() == oracle.PINNED[name]
               for name, raw in historical.items())
    from hepta import hia_agent_service as api
    reference, reference_raw = current_reference(before['hepta/hia_agent_service.py'], api)
    exercise, exercise_raw, relation = exercise_source()
    write(output / 'exercise-source-relation.json', relation)
    (output / 'current-reference-method.py.txt').write_bytes(reference_raw)
    (output / 'current-exercise.py.txt').write_bytes(exercise_raw)
    write(output / 'inputs.json', list(original_lazy.CASES))
    factory = Factory(reference, api)
    first, first_errors = observe(exercise, factory)
    first_pin = write(output / 'current-reference-first.json', first)
    write(output / 'current-reference-first-tracebacks.json', first_errors)
    second, second_errors = observe(exercise, factory)
    second_pin = write(output / 'current-reference-second.json', second)
    write(output / 'current-reference-second-tracebacks.json', second_errors)
    assert first_pin == second_pin and first == second
    assert OPTIONAL not in sys.modules
    authority = {'schema': 'hepta.service-verification.current-lazy-reference.v1',
                 'status': 'CURRENT_REFERENCE_ONLY', 'count': 12,
                 'ordered_ids': [case['id'] for case in original_lazy.CASES],
                 'method': pin(reference_raw), 'first': first_pin, 'second': second_pin,
                 'same_selector_environment': {SELECTOR: str(manifest)},
                 'manifest': pin(manifest_before),
                 'native_owner_imported': False, 'historical_R12_qualification': False,
                 'source_pins': {name: pin(raw) for name, raw in before.items()}}
    authority_pin = write(output / 'current-reference-authority.json', authority)
    # Both complete current reference observations now exist on disk.
    from tests.hia_service_verification_observer import PublicFactory, differences
    from hepta import hia_native_delivery as delivery
    public = PublicFactory('native', manifest)
    assert public.native.SELECTOR == SELECTOR
    candidate = Factory(reference, api, public)
    try:
        actual, actual_errors = observe(exercise, candidate)
        entries = public.image._entry.calls
        assert entries > 0 and public.retained_calls == 0
        assert not delivery.custody_snapshot()
    finally:
        candidate.restore_case()
        public.close()
    actual_pin = write(output / 'candidate-observations.json', actual)
    write(output / 'candidate-tracebacks.json', actual_errors)
    diffs = differences(first, actual)
    write(output / 'differences.json', diffs)
    assert all((ROOT / name).read_bytes() == raw for name, raw in before.items())
    assert all((oracle.ORIGINALS / name).read_bytes() == raw for name, raw in historical.items())
    assert pin((output / 'current-reference-first.json').read_bytes()) == first_pin
    assert pin((output / 'current-reference-authority.json').read_bytes()) == authority_pin
    assert Path(manifest).read_bytes() == manifest_before
    report = {'schema': 'hepta.service-verification.current-lazy-controls.v1',
              'status': 'PASS' if not diffs else 'HOLD', 'count': 12,
              'ordered_ids': [case['id'] for case in original_lazy.CASES],
              'generators_per_case': len(GENERATOR_ROLES),
              'generator_roles': list(GENERATOR_ROLES), 'actual_vm_calls_per_case': 4,
              'current_reference': first_pin, 'candidate': actual_pin,
              'reference_authority': authority_pin, 'differences': len(diffs),
              'actual_entries': entries, 'retained_calls': 0,
              'all_original_exercise_observations_preserved': True,
              'current_immutable_snapshots_and_real_admission_preserved': True,
              'historical_R12_qualification': False, 'whole_native': False,
              'source_pins': authority['source_pins']}
    write(output / 'report.json', report)
    if diffs:
        raise AssertionError('current lazy behavior differs from the complete current reference')
    return report


def run(manifest, output):
    assert not any(key.startswith('HEPTA_HIA_') for key in os.environ)
    manifest = Path(manifest).resolve(strict=True)
    # The actual selector is part of BehaviorInputs' frozen identity. Give
    # both lanes the same selection state. The separately compiled reference
    # executes directly, and the absent-optional-import assertions prove that
    # this selector cannot run the candidate before both references are sealed.
    os.environ[SELECTOR] = str(manifest)
    try:
        return run_selected(manifest, output)
    finally:
        os.environ.pop(SELECTOR, None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.manifest, args.output), sort_keys=True), flush=True)
