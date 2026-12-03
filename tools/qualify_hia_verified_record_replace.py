"""Independent actual dataclasses replacement versus the compiled HIA owner."""
from pathlib import Path
import argparse, builtins, copy, dataclasses, importlib.util, json, sys, time, types
from tools.qualify_hia_verified_record_objects import reference, pin
from tools.qualify_hia_verified_record_state import snapshot, error_snapshot


def qualify(source, extension, output):
    original = reference(source)
    spec = importlib.util.spec_from_file_location('_hia_verified_record_mechanical', extension)
    native = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(native)
    direct = getattr(dataclasses, '_replace', None)
    reference_call = direct or dataclasses.replace
    output.mkdir(mode=0o700, exist_ok=False)
    report = dict(schema='hepta.verified-record-replacement-objects.v1', passed=False,
                  source=pin(source), extension=pin(extension), python=sys.version,
                  cases=[], public_replace_protocol_present=direct is not None,
                  full_reflection_qualified=False, allocation_failure_qualified=False,
                  default_public_import_activated=False)
    def save():
        (output/'report.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    save()
    forbidden = set()
    def codes(code):
        forbidden.add(code)
        for item in code.co_consts:
            if isinstance(item, types.CodeType): codes(item)
    for fn in (reference_call, dataclasses.fields, dataclasses._dataclass_getstate,
               dataclasses._dataclass_setstate, *vars(original).values()):
        if isinstance(fn, property): fn = fn.fget
        if isinstance(fn, types.FunctionType):
            codes(fn.__code__)
            if hasattr(fn, '__wrapped__'): codes(fn.__wrapped__.__code__)
    calls = []
    def profile(frame, event, arg):
        if event == 'call' and frame.f_code in forbidden:
            calls.append((frame.f_code.co_name, frame.f_code.co_filename))

    values = [None, b'', b'\xff', bytearray(b'ab'), 7, 'abc', [], [1, 2], {}, {'a': 3}, (1, 2)]
    def observe(case, lane):
        V = original if lane == 'original' else native.VerifiedProgram
        invoke = reference_call if lane == 'original' else native._replace
        marker = RuntimeError('replacement-marker')
        events = []
        saved = dict(dataclasses.__dict__)
        kwargs = {}
        obj = None
        field_index = {}
        class Truth:
            def __bool__(self):
                events.append('field-init-truth')
                if case == 'init-truth-error': raise marker
                return case != 'init-false-custom'
        class Name(str):
            def __format__(self, specification):
                events.append(('name-format', specification))
                if case == 'name-format-error': raise marker
                if case == 'name-format-invalid': return 17
                return 'formatted-field'
            def __repr__(self):
                events.append('name-repr')
                if case == 'name-repr-error': raise marker
                if case == 'name-repr-invalid': return 17
                return 'represented-field'
        class Field:
            def __init__(self, name='canonical_bytes', kind=None, init=True, default=None):
                self._name = name
                self._kind = dataclasses._FIELD if kind is None else kind
                self._init, self._default = init, default
            def __getattribute__(self, name):
                if name in ('name', '_field_type', 'init', 'default'):
                    events.append(('field-get', name))
                    if case == 'field-error-'+name: raise marker
                    if case == 'field-stop-'+name: raise StopIteration('field-stop')
                return object.__getattribute__(self, name)
            @property
            def name(self):
                if case == 'dynamic-field-name':
                    n = field_index.get('name', 0); field_index['name'] = n+1
                    return 'structured_bytes' if n == 2 else self._name
                return self._name
            @property
            def _field_type(self): return self._kind
            @property
            def init(self): return self._init
            @property
            def default(self): return self._default
        class Fields:
            def __init__(self, items): self.items = items
            def values(self):
                events.append('fields-values')
                if case == 'values-error': raise marker
                return Iter(self.items)
        class Iter:
            def __init__(self, items): self.items, self.index = items, 0
            def __iter__(self):
                events.append('fields-iter')
                if case == 'iter-error': raise marker
                return self
            def __next__(self):
                events.append(('fields-next', self.index))
                if case == 'next-error' and self.index == 1: raise marker
                if self.index == len(self.items): raise StopIteration
                v = self.items[self.index]; self.index += 1; return v
        def constructor(**changes):
            events.append(('construct', tuple(changes)))
            if case == 'constructor-error': raise marker
            return changes
        class Observed(V):
            def __getattribute__(self, name):
                events.append(('get', name))
                if case == 'self-error-'+name: raise marker
                if name == '__class__' and case in ('constructor-provider', 'constructor-error', 'dynamic-field-name', 'non-string-name'):
                    return constructor
                return object.__getattribute__(self, name)
        Observed.__name__ = Observed.__qualname__ = 'Observed'
        try:
            if case.startswith('basic-'):
                i, j = map(int, case.split('-')[1:]); obj = V(values[i], values[j])
            elif case.startswith('change-'):
                i = int(case.split('-')[1]); obj = V(b'old-a', b'old-b')
                kwargs = {'canonical_bytes': values[i]}
            elif case in ('unknown-keyword', 'self-keyword', 'both-fields'):
                obj = V(b'a', b'b')
                kwargs = ({'extra': 9} if case == 'unknown-keyword' else
                          {'self': 9} if case == 'self-keyword' else
                          {'structured_bytes': b'new-b', 'canonical_bytes': b'new-a'})
            elif case == 'public-presence':
                return {'present': hasattr(V, '__replace__'), 'events': events}
            elif case.startswith('call-'):
                if case == 'call-no-self': result = invoke()
                elif case == 'call-extra-positional': result = invoke(V(1), 2)
                elif case == 'call-self-keyword-only': result = invoke(self=V(1))
                elif case == 'call-non-dataclass': result = invoke(object())
                else: raise AssertionError(case)
                return {'result': snapshot(result), 'events': events}
            elif case.startswith('copy-'):
                obj = V(values[int(case.split('-')[1])], b'b')
                result = copy.replace(obj, structured_bytes=b'new')
                return {'result': [snapshot(result.canonical_bytes), snapshot(result.structured_bytes)],
                        'same_type': type(result) is V, 'new_object': result is not obj, 'events': events}
            else:
                fields = [Field(), Field('structured_bytes')]
                if case == 'classvar': fields.insert(0, Field('ignored', dataclasses._FIELD_CLASSVAR))
                if case in ('init-false', 'init-false-changed', 'init-false-custom'):
                    fields[0]._init = Truth() if case == 'init-false-custom' else False
                    if case == 'init-false-changed': kwargs['canonical_bytes'] = b'x'
                if case in ('init-truth', 'init-truth-error'): fields[0]._init = Truth()
                if case.startswith('initvar-'):
                    fields[0]._kind = dataclasses._FIELD_INITVAR
                    fields[0]._default = dataclasses.MISSING if case != 'initvar-default' else b'default'
                    if case == 'initvar-changed': kwargs['canonical_bytes'] = b'new'
                if case in ('field-error-default', 'field-stop-default') or case.startswith('name-repr'):
                    fields[0]._kind, fields[0]._default = dataclasses._FIELD_INITVAR, dataclasses.MISSING
                if case.startswith('name-'):
                    fields[0]._name = Name('canonical_bytes')
                    if case.startswith('name-format'):
                        fields[0]._init = False; kwargs['canonical_bytes'] = b'new'
                if case == 'missing-field': fields[0]._name = 'missing'
                if case == 'unhashable-name': fields[0]._name = []
                if case == 'non-string-name': fields[0]._name = 7; kwargs['canonical_bytes'] = b'a'
                if case == 'many-fields': fields = [Field() for _ in range(4096)] + [Field('structured_bytes')]
                Observed.__dataclass_fields__ = Fields(fields)
                obj = Observed(b'a', b'b')
                if case.startswith('global-'):
                    name = case.removeprefix('global-')
                    if name == 'getattr':
                        def selected_getattr(value, key):
                            events.append(('global-getattr', key)); return builtins.getattr(value, key)
                        dataclasses.getattr = selected_getattr
                    elif name == 'getattr-rebind':
                        def replacement(value, key):
                            events.append(('rebound-getattr', key)); return builtins.getattr(value, key)
                        def first(value, key):
                            events.append(('first-getattr', key)); dataclasses.getattr = replacement
                            return builtins.getattr(value, key)
                        dataclasses.getattr = first
                    elif name == '_FIELDS':
                        dataclasses._FIELDS = 'alternate_fields'; Observed.alternate_fields = Observed.__dataclass_fields__
                    elif name == 'builtins-rebind': dataclasses.__builtins__ = {}
                    elif name == 'missing': del dataclasses._FIELDS
                    elif name.startswith('TypeError'):
                        fields[0]._init = False; kwargs['canonical_bytes'] = b'new'
                        def replacement_error(text):
                            events.append(('error-provider', text))
                            if name == 'TypeError-marker': return marker
                            if name == 'TypeError-invalid': return 17
                            if name == 'TypeError-class': return RuntimeError
                            raise marker
                        setattr(dataclasses, 'TypeError' if direct is not None else 'ValueError', replacement_error)
                    else: raise AssertionError(case)
            original_kwargs = dict(kwargs)
            result = invoke(obj, **kwargs)
            if kwargs != original_kwargs: raise AssertionError('caller changes mutated')
            if isinstance(result, V):
                fields = [object.__getattribute__(result, n) for n in ('canonical_bytes', 'structured_bytes')]
                outcome = {'fields': [snapshot(x) for x in fields], 'new': result is not obj,
                           'type': type(result).__name__}
            else: outcome = snapshot(result)
            return {'result': outcome, 'events': list(events)}
        except BaseException as error:
            return {'error': error_snapshot(error, marker), 'events': list(events)}
        finally:
            for name in set(dataclasses.__dict__) - set(saved): delattr(dataclasses, name)
            for name, value in saved.items():
                if dataclasses.__dict__.get(name) is not value: setattr(dataclasses, name, value)

    cases = [f'basic-{i}-{j}' for i in range(len(values)) for j in range(len(values))]
    cases += [f'change-{i}' for i in range(len(values))]
    cases += ['unknown-keyword', 'self-keyword', 'both-fields', 'public-presence',
              'observed', 'classvar', 'init-false', 'init-false-changed', 'init-false-custom',
              'init-truth', 'init-truth-error', 'initvar-missing', 'initvar-default', 'initvar-changed',
              'missing-field', 'unhashable-name', 'non-string-name', 'dynamic-field-name',
              'constructor-provider', 'constructor-error', 'values-error', 'iter-error', 'next-error',
              'many-fields', 'global-getattr', 'global-getattr-rebind', 'global-_FIELDS',
              'global-builtins-rebind', 'name-format', 'name-format-error', 'name-format-invalid',
              'name-repr', 'name-repr-error', 'name-repr-invalid',
              'global-TypeError-marker', 'global-TypeError-invalid', 'global-TypeError-class', 'global-TypeError-error']
    cases += ['self-error-'+n for n in ('__dataclass_fields__', 'canonical_bytes', 'structured_bytes', '__class__')]
    cases += ['field-'+kind+'-'+n for kind in ('error', 'stop') for n in ('_field_type', 'init', 'name', 'default')]
    if direct is not None:
        cases += ['global-missing', 'call-no-self', 'call-extra-positional', 'call-self-keyword-only', 'call-non-dataclass']
        cases += [f'copy-{i}' for i in range(len(values))]
    start = time.monotonic_ns()
    try:
        for case in cases:
            expected = observe(case, 'original')
            sys.setprofile(profile)
            try: actual = observe(case, 'native')
            finally: sys.setprofile(None)
            row = {'case': case, 'passed': expected == actual, 'expected': expected, 'actual': actual}
            report['cases'].append(row)
            if expected != actual: save(); raise AssertionError(row)
        if calls: raise AssertionError({'original_body_calls': calls})
        report.update(passed=True, object_pairs=len(cases), old_body_calls=calls,
                      elapsed_ns=time.monotonic_ns()-start)
        save(); print(json.dumps({'passed': True, 'object_pairs': len(cases), 'old_body_calls': len(calls)}))
    except BaseException as error:
        report['error'] = repr(error); report['old_body_calls'] = calls; save(); raise


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    for name in ('source', 'extension', 'output'): p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args(); qualify(a.source, a.extension, a.output)
