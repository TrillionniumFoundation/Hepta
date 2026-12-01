"""Compare actual original payload properties with the HIA object owner.

This executes the unchanged original class as the independent oracle, compares
observable object effects and failures, and rejects calls into its property
bodies in the native lane. An additional native-SHA lane uses the actual HIA
hash image. Reports distinguish property control from the supplied hash
dependency and from complete public-library activation.
"""
from pathlib import Path
import argparse
import builtins
import ctypes as C
import hashlib
import importlib.util
import json
import mmap
import struct
import sys
import time
import traceback
import types

from tools.qualify_hia_verified_record_objects import reference, pin, snapshot


def load_extension(path):
    spec = importlib.util.spec_from_file_location('_hia_verified_record_mechanical', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def qualify(source, extension, image, output, sha_image=None):
    output.mkdir(mode=0o700, exist_ok=False)
    original = reference(source)
    native = load_extension(extension)
    namespace = original.sha256.fget.__globals__
    captured_builtins = original.sha256.fget.__builtins__
    old_codes = {original.sha256.fget.__code__, original.input_sha256.fget.__code__}
    rows, abi_rows, calls = [], [], []
    started = time.monotonic_ns()
    report = dict(schema='hepta.verified-record-payload-properties.v1', passed=False,
                  source=pin(source), extension=pin(extension), image=pin(image),
                  python=sys.version, cases=rows, abi=abi_rows,
                  default_public_import_activated=False,
                  whole_program_verification_qualified=False,
                  arbitrary_provider_implementation_replaced=False)

    def save():
        (output / 'report.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')

    def profile(frame, event, arg):
        if event == 'call' and frame.f_code in old_codes:
            calls.append(frame.f_code.co_name)

    inputs = [None, True, False, 0, 1, -1, 1 << 160, '', 'abc', '\ud800',
              b'', b'abc', b'\0\xff', bytearray(b'abc'), memoryview(b'abc'), [], {}, (), [1]]

    def observe(case, prop, lane):
        V = original if lane == 'original' else native.VerifiedProgram
        events = []
        marker = RuntimeError('payload-marker')
        base_marker = KeyboardInterrupt('payload-base-marker')
        box = {'reads': 0}
        builtin_before = captured_builtins.get('payload_sha256', ...)

        class Result:
            def __getattribute__(self, name):
                if name == 'hex':
                    events.append('lookup-hex')
                    if case == 'hex-lookup-error':
                        raise marker
                return object.__getattribute__(self, name)

            def hex(self, *args):
                events.append(('hex', snapshot(args)))
                if case == 'hex-error':
                    raise marker
                if case == 'hex-base-error':
                    raise base_marker
                if case == 'hex-reentry' and not box.get('inside'):
                    box['inside'] = True
                    events.append(('reentry', V(b'nested').sha256))
                return ['arbitrary', 'hex-result'] if case == 'hex-arbitrary' else 'digest-result'

            def __del__(self):
                events.append('drop-result')

        class Value:
            def __init__(self, role):
                self.role = role

            def __bool__(self):
                events.append(('unexpected-truth', self.role))
                raise marker

            def __del__(self):
                events.append(('drop-value', self.role))

        class Provider:
            def __init__(self, role='primary'):
                self.role = role

            def __call__(self, value):
                events.append(('hash', self.role, snapshot(value)))
                if case == 'hash-error':
                    raise marker
                if case == 'hash-base-error':
                    raise base_marker
                if case == 'hash-mutates-record':
                    object.__setattr__(box['record'], 'canonical_bytes', b'changed')
                if case == 'hash-rebinds-global':
                    namespace['payload_sha256'] = Provider('replacement')
                if case == 'missing-hex':
                    return 42
                if case == 'noncallable-hex':
                    return types.SimpleNamespace(hex=7)
                return Result()

            def __del__(self):
                events.append(('drop-provider', self.role))

        class Observed(V):
            def __getattribute__(self, name):
                if name in ('canonical_bytes', 'structured_bytes'):
                    events.append(('get', name))
                    if case == 'field-error':
                        raise marker
                    if case == 'field-base-error':
                        raise base_marker
                    if case == 'field-rebinds-global':
                        namespace['payload_sha256'] = Provider('replacement')
                    if name == 'structured_bytes':
                        box['reads'] += 1
                        if case == 'structured-read-changes':
                            return Value('first' if box['reads'] == 1 else 'second')
                        if case == 'structured-none-then-value':
                            return None if box['reads'] == 1 else Value('unused-second')
                        if case == 'structured-second-error' and box['reads'] == 2:
                            raise marker
                    if case == 'ephemeral-field':
                        return Value(name)
                return object.__getattribute__(self, name)

        Observed.__name__ = Observed.__qualname__ = 'Observed'
        namespace['payload_sha256'] = Provider()
        try:
            if case.startswith('actual-'):
                value = inputs[int(case.split('-')[1])]
                namespace['payload_sha256'] = lambda wire: hashlib.sha256(wire).digest()
                obj = V(value, value if prop == 'input_sha256' else None)
            else:
                structured = Value('structured') if case.startswith('structured-') or case == 'no-truth' else None
                obj = Observed(Value('canonical'), structured)
            box['record'] = obj
            if case == 'missing-global':
                del namespace['payload_sha256']
            elif case == 'builtin-global':
                captured_builtins['payload_sha256'] = namespace.pop('payload_sha256')
            elif case == 'noncallable-global':
                namespace['payload_sha256'] = 17
            if case == 'uninitialized':
                obj = object.__new__(V)
            native.bind_payload_globals(namespace, captured_builtins)
            try:
                value = getattr(V, prop).fget(obj)
                result = {'value': snapshot(value)}
            except BaseException as error:
                result = {'error': type(error).__name__, 'args': snapshot(error.args),
                          'name': snapshot(getattr(error, 'name', None)),
                          'marker': error is marker, 'base_marker': error is base_marker}
            return dict(result=result, events=list(events))
        finally:
            if builtin_before is ...:
                captured_builtins.pop('payload_sha256', None)
            else:
                captured_builtins['payload_sha256'] = builtin_before
            namespace.pop('payload_sha256', None)

    def pair(case, prop):
        expected = observe(case, prop, 'original')
        before = len(calls)
        old = sys.getprofile()
        sys.setprofile(profile)
        try:
            actual = observe(case, prop, 'native')
        finally:
            sys.setprofile(old)
        row = dict(case=case, property=prop, expected=expected, actual=actual,
                   passed=expected == actual and len(calls) == before)
        rows.append(row)
        if not row['passed']:
            save()
            raise AssertionError(row)

    raw = image.read_bytes()
    mapping = mmap.mmap(-1, len(raw), prot=mmap.PROT_READ | mmap.PROT_WRITE)
    mapping.write(raw)
    view = (C.c_ubyte * len(raw)).from_buffer(mapping)
    address = C.addressof(view)
    libc = C.CDLL(None, use_errno=True)
    libc.mprotect.argtypes = [C.c_void_p, C.c_size_t, C.c_int]
    if libc.mprotect(address, len(raw), mmap.PROT_READ | mmap.PROT_EXEC):
        raise OSError(C.get_errno(), 'mprotect')
    entry = C.CFUNCTYPE(C.c_uint32, C.c_void_p, C.c_uint64, C.c_void_p, C.c_uint64,
                       C.c_void_p, C.c_uint64)(address)
    count = 0

    def invoke(request, work=bytes(48), output_length=64, work_length=None):
        nonlocal count
        count += 1
        s = C.create_string_buffer(b'a' * 16 + request + b'b' * 16)
        o = C.create_string_buffer(b'c' * 16 + b'\xa5' * 64 + b'd' * 16)
        w = C.create_string_buffer(b'e' * 16 + work + b'f' * 16)
        result = entry(C.addressof(s) + 16, len(request), C.addressof(o) + 16,
                       output_length, C.addressof(w) + 16,
                       len(work) if work_length is None else work_length)
        assert s.raw[:16 + len(request) + 16] == b'a' * 16 + request + b'b' * 16
        assert o.raw[:16] == b'c' * 16 and o.raw[80:96] == b'd' * 16
        assert w.raw[:16] == b'e' * 16 and w.raw[16 + len(work):32 + len(work)] == b'f' * 16
        return int(result), o.raw[16:80], w.raw[16:16 + len(work)]

    def request(mode=0, feedback=0, value=0, version=14, query=0):
        return struct.pack('<8s5Q', b'HIAVHQ01', mode, feedback, value, version, query)

    save()
    try:
        kinds = ['ordinary', 'missing-global', 'builtin-global', 'noncallable-global',
                 'field-error', 'field-base-error', 'hash-error', 'hash-base-error',
                 'hex-lookup-error', 'hex-error', 'hex-base-error', 'hex-arbitrary',
                 'hex-reentry', 'missing-hex', 'noncallable-hex', 'field-rebinds-global',
                 'hash-rebinds-global', 'hash-mutates-record', 'structured-read-changes',
                 'structured-none-then-value', 'structured-second-error', 'no-truth',
                 'ephemeral-field', 'uninitialized']
        kinds += [f'actual-{i}' for i in range(len(inputs))]
        for prop in ('sha256', 'input_sha256'):
            for case in kinds:
                pair(case, prop)
        for version in (12, 14):
            for mode in (0, 1):
                for choice in (0, 1):
                    state, feedback, scalar, ops = bytes(48), 0, 0, []
                    for _ in range(32):
                        rc, out, state = invoke(request(mode, feedback, scalar, version), state)
                        if rc == 0:
                            break
                        assert rc == 1 and out[:8] == b'HIAVHE01'
                        op = struct.unpack_from('<Q', out, 8)[0]
                        ops.append(op)
                        rejected, untouched, failed = invoke(request(mode, 2, 0, version), state)
                        assert rejected == 2 and untouched == b'\xa5' * 64
                        assert failed[:32] == state[:32] and failed[40:] == state[40:]
                        assert struct.unpack_from('<Q', failed, 32)[0] == 3
                        feedback, scalar = 1, choice if op == 34 else 0
                    else:
                        raise AssertionError('unbounded property protocol')
                    expected = [33, 1, 35, 10, 10, 36, 10, 11] if mode == 0 else [33, 1, 34, 10, 1, 35, 10, 10, 36, 10, 11]
                    assert ops == expected
                    rc, out, after = invoke(request(mode, 1, 0, version), state)
                    assert rc == 0xffffffff and out == b'\xa5' * 64 and after == state
                    abi_rows.append(dict(mode=mode, version=version, none_branch=choice,
                                         effects=ops, error_continuations=len(ops)))
        invalid = []
        for offset, value in ((0, 0), (8, 3), (16, 3), (24, 2), (32, 13), (40, 1)):
            data = bytearray(request())
            struct.pack_into('<Q', data, offset, value)
            invalid.append((bytes(data), bytes(48), 64, None))
        invalid += [(request()[:n], bytes(48), 64, None) for n in (0, 1, 8, 40, 47)]
        invalid += [(request() + b'\0', bytes(48), 64, None)]
        invalid += [(request(), bytes(48), n, None) for n in (0, 1, 32, 63)]
        invalid += [(request(), bytes(48), 64, n) for n in (0, 1, 47, 49)]
        for offset in range(0, 48, 8):
            state = bytearray(48)
            struct.pack_into('<Q', state, offset, 1)
            invalid.append((request(), bytes(state), 64, None))
        _, _, pending = invoke(request())
        for offset, value in ((0, 0), (8, 0), (8, 1000), (16, 1), (24, 12), (32, 2), (40, 1)):
            state = bytearray(pending)
            struct.pack_into('<Q', state, offset, value)
            invalid.append((request(feedback=1), bytes(state), 64, None))
        for req, state, on, wn in invalid:
            rc, out, after = invoke(req, state, on, wn)
            assert rc == 0xffffffff and out == b'\xa5' * 64 and after == state
        for i, name in enumerate(('payload_sha256', 'hex')):
            rc, out, state = invoke(request(2, version=0, query=i))
            assert rc == 3 and out[:8] == b'HIAVHL01' and state == bytes(48)
            assert out[16:16 + len(name)] == name.encode()
        native_hash_cases = []
        if sha_image is not None:
            from hepta.hia_sha256_native import NativeSha256
            hash_bytes = sha_image.read_bytes()
            hasher = NativeSha256(hash_bytes, hashlib.sha256(hash_bytes).hexdigest())
            namespace['payload_sha256'] = hasher.digest
            native.bind_payload_globals(namespace, captured_builtins)
            for size in (0, 1, 31, 55, 56, 63, 64, 65, 127, 128, 129, 1024, 65536, 1048576):
                wire = bytes(range(256)) * (size // 256) + bytes(range(size % 256))
                expected = hashlib.sha256(wire).hexdigest()
                record = native.VerifiedProgram(wire)
                assert record.sha256 == expected and record.input_sha256 == expected
                changed = native.VerifiedProgram(b'different', wire)
                assert changed.input_sha256 == expected
                native_hash_cases.append(dict(bytes=size, sha256=expected))
            report['native_sha256_image'] = pin(sha_image)
            report['native_sha256_cases'] = native_hash_cases
        report.update(passed=True, object_pairs=len(rows), old_property_body_calls=calls,
                      actual_native_abi_calls=count, refusal_controls=len(invalid),
                      original_abi_extended=False, canaries_preserved=True,
                      elapsed_ns=time.monotonic_ns() - started)
        save()
        print(json.dumps(dict(passed=True, pairs=len(rows), abi_calls=count,
                              native_sha_cases=len(native_hash_cases))), flush=True)
    except BaseException as error:
        report.update(error=repr(error), traceback=traceback.format_exc())
        save()
        raise
    finally:
        del entry, view
        mapping.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for name in ('source', 'extension', 'image', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--sha-image', type=Path)
    args = parser.parse_args()
    qualify(args.source, args.extension, args.image, args.output, args.sha_image)
