"""Independent original/native state, copy, and pickle observations.

The reference is the unchanged, SHA-pinned public dataclass.  The native lane
must never execute its methods or CPython's Python dataclass field/state bodies.
The gate deliberately includes dynamic metadata and iterator side effects.
"""
from pathlib import Path
import argparse, copy, dataclasses, hashlib, importlib.util, json, pickle
import sys, time, traceback, types
from tools.qualify_hia_verified_record_objects import reference, pin


def snapshot(value, seen=None):
    if seen is None:
        seen = {}
    if value is None or type(value) in (str, int, bool):
        return value
    if type(value) is bytes:
        return {'bytes': value.hex()}
    if type(value) is bytearray:
        return {'bytearray': value.hex()}
    if type(value) in (list, tuple, dict):
        if id(value) in seen:
            return {'alias': seen[id(value)]}
        seen[id(value)] = len(seen)
        if type(value) is dict:
            return {'dict': [[snapshot(k, seen), snapshot(v, seen)] for k,v in value.items()]}
        return {type(value).__name__: [snapshot(x, seen) for x in value]}
    return {'class': type(value).__name__, 'role': getattr(value, 'role', None)}


def error_snapshot(error, marker, depth=0):
    if error is None or depth > 2:
        return None
    return dict(type=type(error).__name__, args=snapshot(error.args), marker=error is marker,
                suppress=error.__suppress_context__,
                context=error_snapshot(error.__context__, marker, depth+1),
                cause=error_snapshot(error.__cause__, marker, depth+1))


def qualify(source, extension, output):
    original = reference(source)
    spec = importlib.util.spec_from_file_location('_hia_verified_record_mechanical', extension)
    native = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(native)
    output.mkdir(mode=0o700, exist_ok=False)
    report = dict(schema='hepta.verified-record-state-objects.v1', passed=False,
                  source=pin(source), extension=pin(extension), python=sys.version,
                  python_binary=pin(Path(sys.executable).resolve()), cases=[],
                  complete_gc_schedule_qualified=False, allocation_failure_qualified=False,
                  full_traceback_reflection_qualified=False,
                  public_import_replacement=False)
    def save():
        (output/'report.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    save()
    forbidden = set()
    def code_tree(code):
        forbidden.add(code)
        for item in code.co_consts:
            if isinstance(item, types.CodeType):
                code_tree(item)
    for f in (dataclasses.fields, dataclasses._dataclass_getstate, dataclasses._dataclass_setstate):
        code_tree(f.__code__)
    for f in vars(original).values():
        if isinstance(f, property):
            f = f.fget
        if isinstance(f, types.FunctionType):
            code_tree(f.__code__)
            if hasattr(f, '__wrapped__'):
                code_tree(f.__wrapped__.__code__)
    old_calls = []
    def profile(frame, event, arg):
        if event == 'call' and frame.f_code in forbidden:
            old_calls.append((frame.f_code.co_name, frame.f_code.co_filename))

    baseline_fields = dataclasses.fields
    values = [None, b'', b'\x00\xff', bytearray(b'ab'), 7, 'abc', [], [1, 2], {}, {'a': [3]}, (1,2)]

    def observe(case, lane):
        V = original if lane == 'original' else native.VerifiedProgram
        events = []
        marker = RuntimeError('state-marker')
        obj = None
        saved_fields = dataclasses.fields
        saved_module = sys.modules.get('hepta.hia_program')
        module = types.ModuleType('hepta.hia_program')
        module.VerifiedProgram = V
        sys.modules[module.__name__] = module

        class Observed(V):
            def __getattribute__(self, name):
                events.append(('get', name))
                if case == 'fields-attribute-error' and name == '__dataclass_fields__':
                    raise AttributeError('metadata-marker')
                if case == 'fields-baseexception' and name == '__dataclass_fields__':
                    raise KeyboardInterrupt('metadata-marker')
                if case == 'get-second-error' and name == 'structured_bytes':
                    raise marker
                return object.__getattribute__(self, name)
        Observed.__name__ = Observed.__qualname__ = 'Observed'
        Observed.__module__ = module.__name__
        module.Observed = Observed

        class StateIterator:
            def __init__(self, items, fail=None):
                self.items = items
                self.at = 0
                self.fail = fail
            def __iter__(self):
                events.append(('state-iter', self.at))
                if self.fail == 'iter':
                    raise marker
                return self
            def __next__(self):
                events.append(('state-next', self.at))
                if self.fail == self.at:
                    raise marker
                if self.at == len(self.items):
                    raise StopIteration
                value = self.items[self.at]
                self.at += 1
                return value

        class Field:
            def __init__(self, name, kind=dataclasses._FIELD):
                self._name = name
                self._kind = kind
            @property
            def name(self):
                events.append(('field-name', snapshot(self._name)))
                if case == 'field-name-error':
                    raise marker
                return self._name
            @property
            def _field_type(self):
                events.append(('field-type', snapshot(self._name)))
                if case == 'field-type-error':
                    raise marker
                if case == 'field-type-stopiteration':
                    raise StopIteration('field-stop')
                return self._kind

        class FieldMap:
            def __init__(self, fields):
                self.items = fields
            def values(self):
                events.append('metadata-values')
                if case == 'values-error':
                    raise marker
                return iter(self.items)

        try:
            if case.startswith('basic-'):
                i, j = map(int, case.split('-')[1:])
                obj = V(values[i], values[j])
                result = V.__getstate__(obj)
                result = (result, result[0] is values[i], result[1] is values[j])
            elif case.startswith('set-value-'):
                v = values[int(case.rsplit('-',1)[1])]
                obj = V(b'old-a', b'old-b')
                result = V.__setstate__(obj, v)
            elif case.startswith('set-length-'):
                n = int(case.rsplit('-',1)[1])
                obj = Observed(b'old-a', b'old-b')
                state = StateIterator(list(range(n)))
                result = (V.__setstate__(obj, state), state.at)
            elif case in ('state-iter-error', 'state-first-error', 'state-second-error'):
                obj = Observed(b'old-a', b'old-b')
                fail = {'state-iter-error':'iter', 'state-first-error':0, 'state-second-error':1}[case]
                result = V.__setstate__(obj, StateIterator([11,22,33], fail))
            elif case in ('empty-fields-set', 'custom-fields', 'pseudo-fields', 'reordered-fields',
                          'field-name-error', 'field-type-error', 'field-type-stopiteration', 'values-error', 'invalid-field-name'):
                fs = [Field('canonical_bytes'), Field('structured_bytes')]
                if case == 'pseudo-fields':
                    fs.insert(1, Field('ignored', dataclasses._FIELD_CLASSVAR))
                if case == 'reordered-fields':
                    fs.reverse()
                if case == 'empty-fields-set':
                    fs = []
                if case == 'invalid-field-name':
                    fs[0] = Field(42)
                Observed.__dataclass_fields__ = FieldMap(fs)
                obj = Observed(b'a', b'b')
                result = (V.__setstate__(obj, StateIterator([1,2,3])) if case == 'empty-fields-set'
                          else V.__getstate__(obj))
            elif case in ('fields-attribute-error', 'fields-baseexception', 'get-second-error'):
                obj = Observed(b'a', b'b')
                result = V.__getstate__(obj)
            elif case in ('get-uninitialized', 'set-uninitialized-short'):
                obj = object.__new__(V)
                result = (V.__getstate__(obj) if case == 'get-uninitialized'
                          else V.__setstate__(obj, [11]))
            elif case in ('get-nonrecord', 'set-nonrecord'):
                obj = object()
                result = (V.__getstate__(obj) if case == 'get-nonrecord'
                          else V.__setstate__(obj, [1,2]))
            elif case == 'setter-partial-error':
                class Setter(V):
                    @property
                    def structured_bytes(self):
                        return 23
                    @structured_bytes.setter
                    def structured_bytes(self, value):
                        events.append(('second-set', value))
                        raise marker
                obj = object.__new__(Setter)
                result = V.__setstate__(obj, [11,22])
            elif case == 'subclass-extra-field':
                obj = Observed(b'a', b'b')
                object.__setattr__(obj, 'extra', 99)
                fs = dict(V.__dataclass_fields__)
                fs['extra'] = Field('extra')
                Observed.__dataclass_fields__ = fs
                result = V.__getstate__(obj)
            elif case.startswith('many-fields-'):
                n = int(case.rsplit('-',1)[1])
                Observed.__dataclass_fields__ = {str(i): Field('canonical_bytes') for i in range(n)}
                obj = Observed(b'x', None)
                result = V.__getstate__(obj)
            elif case.startswith('replacement-fields-'):
                suffix = case.removeprefix('replacement-fields-')
                def fields(value):
                    events.append('replacement-fields')
                    if suffix == 'error':
                        raise marker
                    if suffix == 'iterator':
                        return iter([Field('structured_bytes'), Field('canonical_bytes')])
                    return [Field('structured_bytes'), Field('canonical_bytes')]
                dataclasses.fields = fields
                obj = Observed(b'a', b'b')
                result = V.__getstate__(obj)
            elif case.startswith('bind-'):
                obj = V(b'a', b'b')
                calls = [lambda: V.__getstate__(), lambda: V.__getstate__(obj,1),
                         lambda: V.__getstate__(bad=obj), lambda: V.__getstate__(self=obj),
                         lambda: V.__setstate__(), lambda: V.__setstate__(obj),
                         lambda: V.__setstate__(obj, [], []), lambda: V.__setstate__(obj, [], state=[]),
                         lambda: V.__setstate__(obj, bad=[]), lambda: V.__setstate__(state=[],self=obj)]
                result = calls[int(case.rsplit('-',1)[1])]()
            elif case.startswith('pickle-'):
                _, protocol, shape = case.split('-')
                shared = [1, {'x':2}]
                if shape == 'bytes':
                    obj = V(b'a', b'b')
                elif shape == 'alias':
                    obj = V(shared, shared)
                elif shape == 'cycle':
                    obj = V(shared, None)
                    shared.append(obj)
                else:
                    obj = Observed(b'a', b'b')
                blob = pickle.dumps(obj, protocol=int(protocol))
                restored = pickle.loads(blob)
                first = object.__getattribute__(restored, 'canonical_bytes')
                second = object.__getattribute__(restored, 'structured_bytes')
                if shape == 'cycle':
                    result = (blob.hex(), type(restored).__name__, first[-1] is restored)
                else:
                    result = (blob.hex(), type(restored).__name__, snapshot((first,second)), first is second)
            elif case in ('copy', 'deepcopy'):
                shared = [1,2]
                obj = V(shared, shared)
                restored = getattr(copy,case)(obj)
                result = (restored is obj, restored.canonical_bytes is shared,
                          restored.canonical_bytes is restored.structured_bytes,
                          snapshot(restored.canonical_bytes))
            else:
                raise AssertionError(case)
            observation = {'value': snapshot(result)}
        except BaseException as error:
            observation = {'error': error_snapshot(error, marker)}
        finally:
            dataclasses.fields = saved_fields
            if saved_module is None:
                sys.modules.pop(module.__name__, None)
            else:
                sys.modules[module.__name__] = saved_module
        if obj is not None:
            fields = {}
            for name in ('canonical_bytes','structured_bytes'):
                try:
                    fields[name] = snapshot(object.__getattribute__(obj,name))
                except BaseException as error:
                    fields[name] = {'error': type(error).__name__}
            observation['fields'] = fields
        observation['events'] = list(events)
        return observation

    cases = [f'basic-{i}-{j}' for i in range(len(values)) for j in range(len(values))]
    cases += [f'set-value-{i}' for i in range(len(values))]
    cases += [f'set-length-{i}' for i in (0,1,2,3,17)]
    cases += ['state-iter-error', 'state-first-error', 'state-second-error', 'empty-fields-set',
              'custom-fields', 'pseudo-fields', 'reordered-fields', 'field-name-error',
              'field-type-error', 'field-type-stopiteration', 'values-error', 'invalid-field-name', 'fields-attribute-error',
              'fields-baseexception', 'get-second-error', 'get-uninitialized',
              'set-uninitialized-short', 'get-nonrecord', 'set-nonrecord', 'setter-partial-error',
              'subclass-extra-field', 'many-fields-257', 'many-fields-4096',
              'replacement-fields-list', 'replacement-fields-iterator', 'replacement-fields-error',
              'copy', 'deepcopy']
    cases += [f'bind-{i}' for i in range(10)]
    cases += [f'pickle-{p}-{shape}' for p in range(pickle.HIGHEST_PROTOCOL+1)
              for shape in ('bytes','alias','cycle','subclass')]
    start = time.monotonic_ns()
    try:
        for case in cases:
            expected = observe(case,'original')
            before = len(old_calls)
            previous = sys.getprofile()
            sys.setprofile(profile)
            try:
                actual = observe(case,'native')
            finally:
                sys.setprofile(previous)
            row = dict(case=case, passed=expected==actual, expected=expected, actual=actual)
            report['cases'].append(row)
            if len(old_calls) != before:
                raise AssertionError(('retained Python body executed', old_calls[before:]))
            if expected != actual:
                raise AssertionError(row)
        assert dataclasses.fields is baseline_fields
        report.update(passed=True, pairs=len(cases), old_body_calls=old_calls,
                      wall_ns=time.monotonic_ns()-start)
        save()
        print(json.dumps(dict(passed=True,pairs=len(cases),old_body_calls=0)),flush=True)
    except BaseException as error:
        report.update(error=repr(error), traceback=traceback.format_exc(), old_body_calls=old_calls)
        save()
        raise


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    for key in ('source','extension','output'):
        p.add_argument('--'+key,type=Path,required=True)
    args=p.parse_args()
    qualify(args.source,args.extension,args.output)
