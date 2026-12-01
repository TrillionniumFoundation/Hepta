"""Original/native report observations over real, dynamic CPython objects.

The unchanged SHA-pinned class is the oracle.  Dependency callables are supplied
identically in each lane; their order, arguments, repeated loads, exceptions,
lazy consumption, and rebindings are observable.  This component gate does not
claim that a supplied verifier or decoder implementation has been retired.
"""
from pathlib import Path
import argparse, builtins, hashlib, importlib.util, json, subprocess, sys, time, traceback, types, warnings
from tools.qualify_hia_verified_record_objects import reference, pin


def snapshot(value, depth=0):
    if value is None or type(value) in (str, int, bool):
        return value
    if type(value) is bytes:
        return {'bytes': value.hex()}
    if type(value) is bytearray:
        return {'bytearray': value.hex()}
    if type(value) is memoryview:
        return {'memoryview': bytes(value).hex()}
    if depth > 8:
        return '<nested>'
    if type(value) in (list, tuple):
        return {type(value).__name__: [snapshot(v, depth+1) for v in value]}
    if type(value) in (set, frozenset):
        items = [snapshot(v, depth+1) for v in value]
        return {type(value).__name__: sorted(items, key=repr)}
    if type(value) is dict:
        return {'dict': [[snapshot(k, depth+1), snapshot(v, depth+1)] for k,v in value.items()]}
    return {'class': type(value).__name__, 'role': getattr(value, 'role', None)}


def error_snapshot(error, marker, depth=0):
    if error is None or depth > 3:
        return None
    return dict(type=type(error).__name__, args=snapshot(error.args),
                name=snapshot(getattr(error, 'name', None)), marker=error is marker,
                suppress=error.__suppress_context__,
                context=error_snapshot(error.__context__, marker, depth+1),
                cause=error_snapshot(error.__cause__, marker, depth+1))


def qualify(source, extension, output):
    output.mkdir(mode=0o700, exist_ok=False)
    original = reference(source)
    spec = importlib.util.spec_from_file_location('_hia_verified_record_mechanical', extension)
    native = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(native)
    methods = ('as_dict', 'scalar_entrypoints', 'normalization_report', 'report')
    templates = {name: (getattr(original, name).fget if isinstance(getattr(original, name), property)
                        else getattr(original, name)) for name in methods}
    forbidden = set()
    def code_tree(code):
        forbidden.add(code)
        for value in code.co_consts:
            if isinstance(value, types.CodeType):
                code_tree(value)
    for item in vars(original).values():
        if isinstance(item, property):
            item = item.fget
        if isinstance(item, types.FunctionType):
            code_tree(item.__code__)
    calls, rows = [], []
    started = time.monotonic_ns()
    report = dict(schema='hepta.verified-record-reports.v1', passed=False,
                  source=pin(source), extension=pin(extension), python=sys.version,
                  python_binary=pin(Path(sys.executable).resolve()), cases=rows,
                  default_public_import_activated=False,
                  supplied_verifier_implementation_qualified=False,
                  supplied_decoder_implementation_qualified=False,
                  complete_generator_reflection_qualified=False,
                  full_traceback_reflection_qualified=False,
                  complete_gc_schedule_qualified=False,
                  allocation_failure_qualified=False)
    def save():
        (output/'report.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    def profile(frame, event, arg):
        if event == 'call' and frame.f_code in forbidden:
            calls.append((frame.f_code.co_name, frame.f_code.co_filename))
    save()

    def observe(method, case, lane, fault=None, fault_kind='RuntimeError'):
        events, counts = [], {}
        error_type = {'RuntimeError': RuntimeError, 'KeyboardInterrupt': KeyboardInterrupt,
                      'StopIteration': StopIteration}[fault_kind]
        marker = error_type('report-marker')
        namespace = {'__builtins__': dict(vars(builtins))}
        box = {}
        def event(*parts):
            events.append(snapshot(parts))
            if fault is not None and len(events)-1 == fault:
                raise marker
        def bump(key):
            counts[key] = counts.get(key, 0)+1
            return counts[key]

        class Value:
            def __init__(self, role):
                self.role = role
            def __bool__(self):
                event('truth-value', self.role)
                if case == 'no-field-truth':
                    raise marker
                return True

        class Sequence:
            def __init__(self, role, values):
                self.role, self.values = role, values
            def __len__(self):
                event('length', self.role)
                return len(self.values)
            def __iter__(self):
                event('iter', self.role)
                if case == 'iter-rebinds-type':
                    namespace['type'] = lambda value: str
                if ((case == 'builtins-iter-rebind' and self.role == 'functions')
                        or (case == 'builtins-nested-iter-rebind' and self.role == 'params')):
                    namespace['__builtins__'] = {}
                return Iterator(self.role, self.values)

        class Iterator:
            def __del__(self):
                if case.startswith('consumer-close-reentry') and self.role == 'functions':
                    active = box.get('active_generator')
                    if active is not None:
                        try:
                            value = active.send(None)
                            event('destructor-send', 'value', snapshot(value))
                        except BaseException as error:
                            event('destructor-send', 'error', error_snapshot(error, marker))
                        try:
                            event('destructor-close', active.close())
                        except BaseException as error:
                            event('destructor-close-error', error_snapshot(error, marker))
            def __init__(self, role, values):
                self.role, self.values, self.at = role, values, 0
            def __iter__(self):
                event('iterator-iter', self.role, self.at)
                return self
            def __next__(self):
                event('next', self.role, self.at)
                if self.at == len(self.values):
                    raise StopIteration
                value = self.values[self.at]
                self.at += 1
                return value

        class Mapping:
            def __init__(self, role, values):
                self.role, self.values = role, values
            def __contains__(self, key):
                event('contains', self.role, key)
                return key in self.values
            def __getitem__(self, key):
                number = bump((self.role, key))
                event('item', self.role, key, number)
                if ((case == 'builtins-item-rebind' and key == 'functions')
                        or (case == 'builtins-nested-item-rebind' and key == 'params')):
                    namespace['__builtins__'] = {}
                if case == 'schema-changes' and key == 'schema':
                    return self.role+'-schema-'+str(number)
                if case == 'param-type-changes' and key == 'type':
                    return 'u64' if number == 1 else 'aggregate'
                if case == 'field-rebinds-provider' and key == 'schema':
                    namespace['profile_for_schema'] = alternate_profile
                    namespace['supports_feature'] = alternate_supports
                if case == 'functions-change' and key == 'functions' and number > 1:
                    return Sequence('changed-functions', [])
                return self.values[key]

        class Receiver:
            role = 'receiver'
            def __init__(self, role):
                object.__setattr__(self, 'role', role)
            def __getattribute__(self, name):
                if name in ('canonical_bytes', 'structured_bytes', 'as_dict', 'sha256',
                            'input_sha256', 'normalization_report', 'scalar_entrypoints'):
                    role = object.__getattribute__(self, 'role')
                    number = bump((role, name))
                    event('get', role, name, number)
                    if case == 'field-rebinds-provider':
                        namespace['decode_internal_canonical'] = alternate_decode
                        namespace['verify_program'] = alternate_verify
                    if name == 'canonical_bytes':
                        return box.get('wire', b'core')
                    if name == 'structured_bytes':
                        if case == 'structured-changes':
                            return (b'first', b'second', None, b'fourth')[min(number-1, 3)]
                        if case == 'structured-none-first':
                            return None if number == 1 else b'late'
                        if case == 'no-field-truth':
                            return Value('structured')
                        return b'structured' if case.startswith('structured') else None
                    if name == 'sha256':
                        return Value('core-digest') if case == 'arbitrary-properties' else 'core-hash'
                    if name == 'input_sha256':
                        return Value('input-digest') if case == 'arbitrary-properties' else 'input-hash'
                    if name == 'normalization_report':
                        return Value('normalization') if case == 'arbitrary-properties' else {'normalization': 1}
                    if name == 'scalar_entrypoints':
                        return Sequence('public-scalars', ['z', 'a', 'z'])
                return object.__getattribute__(self, name)
            def as_dict(self):
                event('as-dict', self.role)
                return box['document']

        def decode(wire, **kwargs):
            event('decode', snapshot(wire), list(kwargs.items()))
            if case == 'decoder-error':
                raise marker
            if case == 'decoder-rebinds-constants':
                namespace['MAX_NODES'] = Value('changed-nodes')
                namespace['MAX_DEPTH'] = Value('changed-depth')
            return box['original'] if wire in (b'structured', b'second') else box['document']
        def alternate_decode(wire, **kwargs):
            event('alternate-decode', snapshot(wire), list(kwargs.items()))
            return box['original']
        def verify(obj):
            event('verify', obj.role)
            if case == 'verify-error':
                raise marker
            if case == 'verify-arbitrary':
                return None
            if case == 'verify-rebinds-profile':
                namespace['profile_for_schema'] = alternate_profile
            return box['checked']
        def alternate_verify(obj):
            event('alternate-verify', obj.role)
            return box['checked']
        def profile_schema(schema):
            event('profile', snapshot(schema))
            if case == 'profile-error':
                raise marker
            return ('profile', schema)
        def alternate_profile(schema):
            event('alternate-profile', snapshot(schema))
            return ('alternate-profile', schema)
        def supports(schema, feature):
            event('supports', snapshot(schema), feature)
            if case == 'supports-rebinds':
                namespace['supports_feature'] = alternate_supports
            return Value(feature) if case == 'arbitrary-supports' else feature == 'recursive_chain'
        def alternate_supports(schema, feature):
            event('alternate-supports', snapshot(schema), feature)
            return False
        def collect(values):
            event('frozenset-call')
            if case == 'builtins-consumer-rebind':
                namespace['__builtins__'] = {}
            if case == 'consumer-before-error':
                raise marker
            if case == 'lazy-return':
                return values
            if case == 'partial-consumer':
                return ('partial', next(iter(values), 'empty'))
            if case.startswith('consumer-throw-'):
                started = case.endswith('-started')
                first = next(values) if started else 'unstarted'
                kind = StopIteration('throw-stop') if '-stop-' in case else marker
                arguments = (kind,)
                if '-class-' in case:
                    arguments = (ValueError,)
                elif '-invalid-' in case:
                    arguments = (7,)
                elif '-traceback-' in case:
                    arguments = (ValueError, 'throw-value', 7)
                elif '-twoargs-' in case:
                    arguments = (ValueError, 'throw-value')
                with warnings.catch_warnings(record=True) as seen_warnings:
                    warnings.simplefilter('always')
                    try:
                        values.throw(*arguments)
                        thrown = {'returned': True}
                    except BaseException as error:
                        thrown = error_snapshot(error, marker)
                return ('throw-result', first, thrown,
                        [str(w.message) for w in seen_warnings], list(values))
            if case in ('consumer-send-new', 'consumer-send-started'):
                first = next(values) if case.endswith('-started') else 'unstarted'
                try:
                    sent = ('value', values.send(19))
                except BaseException as error:
                    sent = ('error', error_snapshot(error, marker))
                return ('send-result', first, sent, list(values))
            if case.startswith('consumer-close-reentry'):
                box['active_generator'] = values
                first = next(values) if case.endswith('-started') else 'unstarted'
                values.close()
                return ('closed-reentry', first, list(values))
            if case == 'consumer-close-send':
                values.close()
                try:
                    sent = ('value', values.send(19))
                except BaseException as error:
                    sent = ('error', error_snapshot(error, marker))
                return ('closed-send', sent, list(values))
            if case == 'consumer-close-new':
                return ('closed', values.close(), values.close(), list(values))
            if case == 'consumer-reentry':
                box['active_generator'] = values
            if case == 'consumer-send':
                first = values.send(None)
                values.close()
                return ('sent', first, list(values))
            return frozenset(values)
        def every(values):
            event('all-call')
            if case == 'all-ignores':
                return Value('all-result')
            if case == 'all-partial':
                return next(values, True)
            if case == 'all-rebinds':
                namespace['all'] = lambda remaining: True
                namespace['SCALARS'] = {'aggregate'}
            return all(values)
        def total(values):
            event('sum-call')
            if case == 'consumer-before-error':
                raise marker
            if case == 'lazy-return':
                return values
            if case == 'partial-consumer':
                return ('partial-sum', next(values, 'empty'))
            return sum(values)
        def typename(value):
            event('type-call', snapshot(value))
            if case == 'consumer-reentry':
                try:
                    box['active_generator'].send(None)
                except BaseException as error:
                    event('reentry-error', error_snapshot(error, marker))
            return type(value)
        def length(value):
            event('len-call', snapshot(value))
            if case == 'len-arbitrary':
                return Value('length-result')
            return len(value)
        def ordered(values):
            event('sorted-call')
            return ('sorted-override', list(values)) if case == 'sorted-arbitrary' else sorted(values)

        p1 = Mapping('p1', {'name': 'x', 'type': 'u64'})
        p2 = Mapping('p2', {'name': 'y', 'type': 'bool'})
        f1 = Mapping('fn1', {'name': 'first', 'params': Sequence('params1', [p1, p2]),
                            'returns': Sequence('returns1', ['u64']),
                            'blocks': Sequence('blocks1', [1, 2])})
        f2 = Mapping('fn2', {'name': 'second', 'params': Sequence('params2', []),
                            'returns': Sequence('returns2', []),
                            'blocks': Sequence('blocks2', [1])})
        f3 = Mapping('fn3', {'name': 'non-scalar', 'params': Sequence('params3', [Mapping('p3', {'type': 7})]),
                            'returns': Sequence('returns3', ['u64']),
                            'blocks': Sequence('blocks3', [])})
        functions = Sequence('functions', [f1, f2, f3])
        document_values = {'schema': 'core-schema', 'functions': functions}
        if case.startswith('exports'):
            document_values['exports'] = Sequence('exports', ['second', 'first', 'first'])
        if case == 'exports-unhashable':
            document_values['exports'] = Sequence('exports', [[]])
        if case == 'empty-functions':
            document_values['functions'] = Sequence('functions', [])
        if case == 'missing-functions':
            del document_values['functions']
        if case == 'functions-not-iterable':
            document_values['functions'] = 7
        if case == 'returns-nonscalar':
            f1.values['returns'] = Sequence('returns1', [7])
        if case == 'params-not-iterable':
            f1.values['params'] = None
        if case == 'missing-name':
            del f1.values['name']
        if case == 'missing-schema':
            del document_values['schema']
        if case == 'missing-blocks':
            del f1.values['blocks']
        if case == 'string-subclass':
            class Text(str):
                pass
            p1.values['type'] = Text('u64')
        box.update(document=Mapping('document', document_values),
                   original=Mapping('original', {'schema': 'original-schema'}),
                   checked=Receiver('checked'))
        if case == 'document-none':
            box['document'] = None
        namespace.update(decode_internal_canonical=decode, verify_program=verify,
                         profile_for_schema=profile_schema, supports_feature=supports,
                         MAX_NODES=Value('nodes'), MAX_DEPTH=Value('depth'),
                         SCALARS={'u64', 'bool'}, WORD_BITS=64, frozenset=collect,
                         all=every, sum=total, type=typename, str=str, len=length, sorted=ordered)
        if case.startswith('builtins-'):
            for name in ('all', 'type', 'str', 'len'):
                namespace['__builtins__'][name] = namespace.pop(name)
        if case.startswith('missing-global:'):
            namespace.pop(case.split(':', 1)[1], None)
        if case.startswith('noncallable:'):
            namespace[case.split(':', 1)[1]] = 19
        if case.startswith('builtin-fallback:'):
            name = case.split(':', 1)[1]
            namespace['__builtins__'][name] = namespace.pop(name)
        if case == 'globals-str-replaced':
            namespace['str'] = int
        if case == 'scalars-arbitrary':
            namespace['SCALARS'] = Sequence('scalars', ['u64', 'bool'])
        if case == 'scalars-missing':
            namespace.pop('SCALARS')
        if case == 'canonical-none':
            box['wire'] = None
        if case == 'canonical-view':
            box['wire'] = memoryview(b'core')
        original_fn = types.FunctionType(templates[method].__code__, namespace, templates[method].__name__)
        native.bind_payload_globals(namespace, original_fn.__builtins__)
        if case == 'builtins-rebound-before-call': namespace['__builtins__'] = {}
        if case == 'builtins-module': namespace['__builtins__'] = builtins
        if case == 'builtins-missing': del namespace['__builtins__']
        if case == 'builtins-invalid': namespace['__builtins__'] = None
        target = original_fn if lane == 'original' else getattr(native.VerifiedProgram, method)
        if isinstance(target, property):
            target = target.fget
        obj = Receiver('receiver')
        try:
            value = target(obj)
            if case == 'lazy-return':
                if method == 'scalar_entrypoints':
                    value = ('late', list(value))
                elif method == 'report':
                    value['blocks_checked'] = ('late-blocks', list(value['blocks_checked']))
            result = {'value': snapshot(value)}
        except BaseException as error:
            result = {'error': error_snapshot(error, marker)}
        return dict(result=result, events=list(events))

    def pair(method, case, fault=None, fault_kind='RuntimeError'):
        expected = observe(method, case, 'original', fault, fault_kind)
        # An oracle generator can remain in an exception/namespace cycle.
        # CPython 3.11 profiles its later GC finalization as a Python call.
        # Retire that completed lane before measuring native body calls;
        # the native-call prohibition and all differential assertions remain.
        import gc
        native.bind_payload_globals({}, {})
        gc.collect()
        old = sys.getprofile()
        before = len(calls)
        sys.setprofile(profile)
        try:
            actual = observe(method, case, 'native', fault, fault_kind)
        finally:
            sys.setprofile(old)
        row = dict(method=method, case=case, fault=fault, fault_kind=fault_kind,
                   expected=expected, actual=actual,
                   passed=expected == actual and len(calls) == before)
        rows.append(row)
        if not row['passed']:
            save()
            raise AssertionError(row)
        return len(expected['events'])

    common = ('ordinary', 'structured', 'structured-changes', 'structured-none-first',
              'no-field-truth', 'field-rebinds-provider', 'arbitrary-properties',
              'schema-changes', 'functions-change', 'missing-schema', 'document-none',
              'verify-error', 'verify-arbitrary', 'verify-rebinds-profile',
              'profile-error', 'supports-rebinds', 'arbitrary-supports',
              'decoder-error', 'decoder-rebinds-constants',
              'canonical-none', 'canonical-view', 'sorted-arbitrary')
    extra = {
        'as_dict': ('missing-global:decode_internal_canonical', 'missing-global:MAX_NODES',
                    'missing-global:MAX_DEPTH', 'builtin-fallback:decode_internal_canonical',
                    'builtin-fallback:MAX_NODES', 'noncallable:decode_internal_canonical'),
        'scalar_entrypoints': ('exports', 'exports-unhashable', 'empty-functions',
                    'missing-functions', 'functions-not-iterable', 'params-not-iterable',
                    'returns-nonscalar', 'missing-name', 'string-subclass',
                    'param-type-changes', 'iter-rebinds-type', 'globals-str-replaced',
                    'scalars-arbitrary', 'scalars-missing', 'all-ignores', 'all-partial',
                    'all-rebinds', 'partial-consumer', 'lazy-return', 'consumer-send',
                    'consumer-throw-error-new', 'consumer-throw-error-started',
                    'consumer-throw-stop-new', 'consumer-throw-stop-started',
                    'consumer-throw-class-new', 'consumer-throw-class-started',
                    'consumer-throw-invalid-new', 'consumer-throw-invalid-started',
                    'consumer-throw-traceback-new', 'consumer-throw-traceback-started',
                    'consumer-throw-twoargs-new', 'consumer-throw-twoargs-started',
                    'consumer-send-new', 'consumer-send-started', 'consumer-close-new', 'consumer-close-send', 'consumer-reentry',
                    'consumer-close-reentry-new', 'consumer-close-reentry-started',
                    'consumer-before-error', 'noncallable:frozenset', 'noncallable:all',
                    'noncallable:type', 'builtin-fallback:frozenset', 'builtin-fallback:SCALARS'),
        'normalization_report': ('missing-global:verify_program', 'missing-global:profile_for_schema',
                    'builtin-fallback:verify_program', 'builtin-fallback:profile_for_schema',
                    'noncallable:verify_program', 'noncallable:profile_for_schema',
                    'noncallable:sorted'),
        'report': ('missing-functions', 'functions-not-iterable', 'missing-blocks',
                    'len-arbitrary', 'lazy-return', 'partial-consumer', 'consumer-before-error',
                    'missing-global:WORD_BITS', 'missing-global:supports_feature',
                    'noncallable:sum', 'noncallable:len', 'noncallable:supports_feature',
                    'builtin-fallback:WORD_BITS', 'builtin-fallback:supports_feature'),
    }
    try:
        for method in methods:
            for case in common + extra[method]:
                pair(method, case)
            if method in ('scalar_entrypoints', 'report'):
                for case in ('builtins-rebound-before-call', 'builtins-module', 'builtins-missing',
                             'builtins-invalid', 'builtins-item-rebind', 'builtins-iter-rebind',
                             'builtins-nested-item-rebind', 'builtins-nested-iter-rebind',
                             'builtins-consumer-rebind'):
                    pair(method, case)
            count = pair(method, 'ordinary')
            for fault in range(count):
                pair(method, 'ordinary', fault)
            for fault in sorted(set((0, count//3, count//2, max(0, count-1)))):
                for kind in ('KeyboardInterrupt', 'StopIteration'):
                    pair(method, 'ordinary', fault, kind)
        # Coupled actual public methods execute together with actual JSON and SHA.
        namespace = templates['as_dict'].__globals__
        namespace.update(MAX_NODES=100000, MAX_DEPTH=128, SCALARS={'u64', 'bool'},
                         WORD_BITS=64, decode_internal_canonical=lambda wire, **kw: json.loads(wire),
                         verify_program=lambda value: value, profile_for_schema=lambda value: ('profile', value),
                         supports_feature=lambda schema, feature: feature == 'recursive_chain',
                         payload_sha256=lambda wire: hashlib.sha256(wire).digest())
        native.bind_payload_globals(namespace, templates['as_dict'].__builtins__)
        fixture = dict(schema='hepta.hia.program.v8', functions=[
            dict(name='one', params=[dict(name='x', type='u64')], returns=['u64'], blocks=[{}, {}]),
            dict(name='two', params=[], returns=[], blocks=[{}]),
            dict(name='aggregate', params=[dict(name='x', type={'product': []})], returns=[], blocks=[])])
        fixtures = [fixture, dict(fixture, exports=['two']), dict(fixture, functions=[])]
        coupled = []
        for document in fixtures:
            wire = json.dumps(document).encode()
            for structured in (None, json.dumps(dict(document, schema='structured-schema')).encode()):
                expected_object, actual_object = original(wire, structured), native.VerifiedProgram(wire, structured)
                for method in methods:
                    expected = getattr(expected_object, method)
                    if callable(expected):
                        expected = expected()
                    before = len(calls)
                    old = sys.getprofile();sys.setprofile(profile)
                    try:
                        actual = getattr(actual_object, method)
                        if callable(actual):
                            actual = actual()
                    finally:
                        sys.setprofile(old)
                    row = dict(method=method, structured=structured is not None,
                               expected=snapshot(expected), actual=snapshot(actual),
                               passed=expected == actual and len(calls) == before)
                    coupled.append(row)
                    if not row['passed']:
                        report['coupled_methods'] = coupled;save();raise AssertionError(row)
        interrupt_controls = []
        for operation in ('scalar', 'state'):
            for lane in ('original', 'native'):
                command = [sys.executable, '-B', '-m', 'tools.qualify_hia_verified_record_reports',
                           '--source', str(source.resolve()), '--extension', str(extension.resolve()),
                           '--interrupt-child', operation, '--lane', lane]
                process = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True,
                                         text=True, timeout=4)
                row = dict(operation=operation, lane=lane, returncode=process.returncode,
                           stdout=process.stdout, stderr=process.stderr)
                interrupt_controls.append(row)
                report['interrupt_controls'] = interrupt_controls
                save()
                if process.returncode != 0:
                    raise AssertionError(row)
                child_report = json.loads(process.stdout)
                if child_report.get('passed') is not True:
                    raise AssertionError(row)
                row['observation'] = child_report
        report.update(passed=True, object_pairs=len(rows), old_body_calls=calls,
                      coupled_methods=coupled, coupled_pairs=len(coupled),
                      elapsed_ns=time.monotonic_ns()-started)
        save()
        print(json.dumps(dict(passed=True, pairs=len(rows), coupled_pairs=len(coupled),
                              old_body_calls=len(calls))), flush=True)
    except BaseException as error:
        report.update(error=repr(error), traceback=traceback.format_exc())
        save()
        raise



def interrupt_child(source, extension, operation, lane):
    """A CPU-bounded separate process proves C-only loops remain interruptible."""
    import dataclasses, itertools, resource, signal
    resource.setrlimit(resource.RLIMIT_CPU, (2, 2))
    original = reference(source)
    spec = importlib.util.spec_from_file_location('_hia_verified_record_mechanical', extension)
    native = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(native)
    namespace = original.scalar_entrypoints.fget.__globals__
    namespace.update(SCALARS={'u64'}, frozenset=frozenset, all=all, type=type, str=str)
    native.bind_payload_globals(namespace, original.scalar_entrypoints.fget.__builtins__)
    V = original if lane == 'original' else native.VerifiedProgram
    forbidden, calls = set(), []
    def code_tree(code):
        forbidden.add(code)
        for value in code.co_consts:
            if isinstance(value, types.CodeType):
                code_tree(value)
    for item in vars(original).values():
        if isinstance(item, property):
            item = item.fget
        if isinstance(item, types.FunctionType):
            code_tree(item.__code__)
    for function in (dataclasses.fields, dataclasses._dataclass_getstate, dataclasses._dataclass_setstate):
        code_tree(function.__code__)
    def profile(frame, event, arg):
        if event == 'call' and frame.f_code in forbidden:
            calls.append(frame.f_code.co_name)
    marker = RuntimeError('native-loop-interrupt')
    def alarm(signum, frame):
        raise marker
    if operation == 'scalar':
        class Receiver:
            def as_dict(self):
                fn = {'name': 'never-exported', 'params': [{'type': 7}], 'returns': []}
                return {'functions': itertools.repeat(fn)}
        obj = Receiver()
        invoke = lambda: V.scalar_entrypoints.fget(obj)
    else:
        field = dataclasses.fields(original)[0]
        dataclasses.fields = lambda obj: itertools.repeat(field)
        obj = V(b'initial')
        state_values = itertools.repeat(b'value')
        invoke = lambda: V.__setstate__(obj, state_values)
    signal.signal(signal.SIGALRM, alarm)
    started = time.monotonic_ns()
    interrupted = False
    if lane == 'native':
        sys.setprofile(profile)
    signal.setitimer(signal.ITIMER_REAL, 0.05)
    try:
        invoke()
    except BaseException as error:
        interrupted = error is marker
        if not interrupted:
            raise
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        sys.setprofile(None)
    if not interrupted or calls:
        raise AssertionError(dict(interrupted=interrupted, old_body_calls=calls))
    print(json.dumps(dict(passed=True, operation=operation, lane=lane,
                          interrupted=True, old_body_calls=calls,
                          elapsed_ns=time.monotonic_ns()-started)), flush=True)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for name in ('source', 'extension'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--interrupt-child', choices=('scalar', 'state'))
    parser.add_argument('--lane', choices=('original', 'native'), default='native')
    args = parser.parse_args()
    if args.interrupt_child:
        interrupt_child(args.source, args.extension, args.interrupt_child, args.lane)
    elif args.output is not None:
        qualify(args.source, args.extension, args.output)
    else:
        parser.error('--output is required for the complete qualification')
