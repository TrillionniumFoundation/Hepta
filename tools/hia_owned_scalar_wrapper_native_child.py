"""One bounded exact-commit owned scalar-wrapper native group.

Only committed fixture/oracle records are parsed on the host. Submitted Core
bytes reach the actual selected HIA entry with host parsers and wrapper
instruction callbacks forbidden. Produced Core objects are never executed.
"""
from __future__ import annotations
import contextlib
import ctypes
from dataclasses import asdict, replace
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import secrets
import struct
import sys
import time
import traceback
from unittest.mock import patch

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.qualify_hia_owned_scalar_wrappers import native_child_context
from tools import hia_owned_scalar_wrapper_native_cases as cases

def digest(raw):
    return sha256(raw).hexdigest()

def require(ok, message):
    if not ok:
        raise ValueError(message)

def write(path, raw):
    with path.open('xb') as handle:
        handle.write(raw)
        handle.flush()
    return {'path': path.name, 'bytes': len(raw), 'sha256': digest(raw)}

def record_binding(value):
    return {**asdict(value), 'challenge': value.challenge.hex()}

def observables(batch):
    from hepta import hia_owned_scalar_wrappers as owned
    symbols, relocations, exports, failure, calls = [], [], [], None, []
    base = batch.binding.base_offset
    for row in batch.rows:
        if row.relocation_offset is not None:
            relocations.append({'offset': row.relocation_offset, 'symbol': row.internal_symbol,
                                'type': 4, 'addend': -4})
        if row.state == owned.ADMITTED:
            symbols.append({'name': row.export_name, 'offset': base + row.begin,
                            'size': row.end - row.begin, 'global': True})
            exports.append(row.export_name)
        elif row.state == owned.REFUSED:
            failure = cases.exception_record(row.exception())
        calls.append({'name': row.export_name, 'begin': base + row.begin,
                      'end': base + row.end, 'exception': failure})
    return {'text_hex': batch.text.hex(), 'symbols': symbols, 'relocations': relocations,
            'exports': exports, 'exception': failure, 'wrapper_calls': calls}

def forbidden(*args, **kwargs):
    raise AssertionError('host submitted parser/wrapper/encoder fallback was invoked')

@contextlib.contextmanager
def no_host(*, parsers=True):
    from hepta import hia_program_native as native
    from hepta import hia_machine_x64 as x64
    with contextlib.ExitStack() as stack:
        for owner, name in ((native._Emitter, 'wrapper'), (native, '_normalize'),
                            (native, '_prologue')):
            stack.enter_context(patch.object(owner, name, forbidden))
        for name in ('emit', 'mov_rr', 'load', 'store', 'lea', 'call', 'push',
                     'alu_imm', 'shift_imm', 'leave', 'ret'):
            stack.enter_context(patch.object(x64.Code, name, forbidden))
        if parsers:
            for owner, name in ((json, 'loads'), (json, 'load'),
                                (json.JSONDecoder, 'decode'), (json.JSONDecoder, 'raw_decode')):
                stack.enter_context(patch.object(owner, name, forbidden))
        yield

class Harness:
    def __init__(self, context, group):
        from hepta import hia_owned_scalar_wrappers as owned
        self.owned = owned
        self.context, self.group = context, group
        self.base, self.artifacts = context['base'], context['artifacts']
        self.output = self.base / 'groups' / group
        require(self.output.is_dir(), 'the parent group output is absent')
        self.plan = json.loads((self.base / 'plan.json').read_bytes())
        self.group_plan = next(row for row in self.plan['groups'] if row['group'] == group)
        self.source = owned.source_path().read_bytes()
        require(owned.source_path() == ROOT / 'examples/hia_bootstrap/owned_scalar_wrappers.hepta',
                'module resource is not the actual committed HIA source')
        manifest = self.artifacts / 'build/manifest.json'
        self.manifest_raw = manifest.read_bytes()
        self.manifest = json.loads(self.manifest_raw)
        self.image_raw = (manifest.parent / self.manifest['image_path']).read_bytes()
        self.selection = owned.OwnedScalarWrapperSelection(str(manifest), digest(self.manifest_raw))
        self.image = self.selection.image
        self.allowed = []
        self.register(self.image)
        self.loaded_before = self.image_identity(self.image)
        self.actual_ffi = owned._invoke_native_entry
        self.calls, self.attempts, self.unchanged_checks = [], [], 0
        self.call_tags = set()
        self.observations, self.tags = [], set()
        self.active = None
        self.after_call = None
        self.journal = (self.output / 'native-calls.jsonl').open('x')
        self.observation_log = (self.output / 'observations.jsonl').open('x')
        (self.output / 'calls').mkdir(mode=0o700)

    def register(self, image):
        item = (image._entry, image._image_address, image)
        require(all(entry is not item[0] for entry, _, _ in self.allowed),
                'duplicate registered FFI pointer')
        self.allowed.append(item)

    def image_identity(self, image):
        value = self.owned._loaded_image_observation(image)
        actual = ctypes.string_at(image._image_address, image._image_size)
        require(actual == self.image_raw, 'loaded complete image differs from built bytes')
        require(value['identity']['source_sha256'] == digest(self.source)
                and value['identity']['image_sha256'] == digest(self.image_raw),
                'loaded image/source identity differs')
        return {**value, 'pointer_bits': ctypes.sizeof(ctypes.c_void_p) * 8,
                'size_t_bits': ctypes.sizeof(ctypes.c_size_t) * 8, 'byteorder': sys.byteorder,
                'entry_address_equals_mapping':
                    ctypes.cast(image._entry, ctypes.c_void_p).value == image._image_address}

    def activate(self, label, raw, base_offset=0):
        require(type(label) is str and type(raw) is bytes and self.active is None,
                'one explicit immutable native invocation is required')
        self.active = {'label': label, 'raw': raw, 'base_offset': base_offset}

    def ffi(self, entry, source, size, state, state_size, arena, arena_size):
        require(self.active is not None, 'unplanned native invocation')
        matches = [(address, image) for owned, address, image in self.allowed
                   if entry is owned and ctypes.cast(entry, ctypes.c_void_p).value == address]
        require(len(matches) == 1, 'FFI pointer is not an admitted loaded entry')
        _address, image = matches[0]
        active = self.active
        original = ctypes.string_at(source, size)
        require(size == len(active['raw']) and original == active['raw'],
                'actual FFI input does not equal planned immutable bytes')
        before = self.image_identity(image)
        index = len(self.attempts)
        folder = self.output / 'calls' / ('call-' + str(index).zfill(4))
        folder.mkdir(mode=0o700)
        input_record = write(folder / 'input.raw', original)
        start = {
            'index': index, 'label': active['label'], 'state_bytes': state_size,
            'arena_bytes': arena_size, 'base_offset': active['base_offset'],
            'input': input_record, 'loaded_before': before, 'entry_attempted': False,
            'return_observed': False,
            'state_before_sha256': digest(ctypes.string_at(state, state_size)),
            'arena_before_sha256': digest(ctypes.string_at(arena, arena_size)),
        }
        if state_size >= self.owned.RESULT_BYTES:
            tag = ctypes.string_at(state, state_size)[-152:-136].hex()
            require(tag not in self.call_tags, 'same-call native tag was reused')
            self.call_tags.add(tag)
            start['same_call_tag'] = tag
        write(folder / 'entry-start.json', cases.wire(start))
        start['entry_attempted'] = True
        self.attempts.append(start)
        try:
            returned = self.actual_ffi(entry, source, size, state, state_size, arena, arena_size)
            start['return_observed'] = True
            start['returned_u64'] = returned
            self.calls.append(start)
            require(type(returned) is int and 0 <= returned <= 0xffffffff,
                    'actual return is not zero-extended u32')
            require(ctypes.string_at(source, size) == original, 'native image changed immutable input')
            self.unchanged_checks += 1
            start['input_unchanged'] = True
            start['loaded_after_before_test_mutation'] = self.image_identity(image)
            require(start['loaded_after_before_test_mutation'] == before,
                    'loaded mapping changed during the native invocation')
            start['state'] = write(folder / 'state.raw', ctypes.string_at(state, state_size))
            start['arena'] = write(folder / 'arena.raw', ctypes.string_at(arena, arena_size))
            if self.after_call is not None:
                self.after_call()
            return returned
        finally:
            write(folder / 'entry-result.json', cases.wire(start))
            self.journal.write(cases.wire(start).decode('ascii'))
            self.journal.flush()

    def observe(self, value):
        require(type(value['label']) is str, 'named observation required')
        self.observations.append(value)
        self.observation_log.write(cases.wire(value).decode('ascii'))
        self.observation_log.flush()

    def call(self, label, raw, base_offset=0, *, selection=True, chosen=None):
        self.activate(label, raw, base_offset)
        before = len(self.calls)
        try:
            with no_host():
                if selection:
                    result = (self.selection if chosen is None else chosen).batch(
                        raw, base_offset=base_offset)
                else:
                    result = self.image.batch(raw, base_offset=base_offset, source_bytes=self.source)
            require(len(self.calls) == before + 1, 'one batch must make one actual FFI call')
            binding = result.binding
            binding.check_bytes(raw, self.source, self.image_raw)
            require(binding.challenge not in self.tags, 'same-call challenge was reused')
            self.tags.add(binding.challenge)
            return result
        finally:
            self.active = None

    def refusal(self, label, callback, expected):
        before = len(self.calls)
        try:
            callback()
        except expected as error:
            require(type(error) is expected, 'unexpected exception subclass')
            self.observe({'label': label, 'expected_rejection': cases.exception_record(error),
                          'native_entries': len(self.calls) - before})
            return error
        raise AssertionError('expected rejection missing: ' + label)

    def close(self):
        self.journal.close()
        self.observation_log.close()

def fixture_rows(harness):
    row = harness.group_plan
    raw = (harness.base / row['path']).read_bytes()
    require(len(raw) == row['bytes'] and digest(raw) == row['sha256'], 'frozen group changed')
    return json.loads(raw)

def run_raw(harness):
    for fixture in fixture_rows(harness):
        raw = bytes.fromhex(fixture['input_hex'])
        require(len(raw) == fixture['input_bytes'] and digest(raw) == fixture['input_sha256'],
                'frozen raw input changed')
        for mode in ('direct', 'selection'):
            label = fixture['label'] + '/' + mode
            batch = harness.call(label, raw, fixture['base_offset'], selection=(mode == 'selection'))
            actual = observables(batch)
            require(actual == fixture['reference'], 'actual complete wrapper effects differ: ' + label)
            harness.observe({'label': label, 'kind': 'raw', 'mode': mode,
                             'binding': record_binding(batch.binding),
                             'observables': actual, 'native_call_index': len(harness.calls) - 1,
                             'reference_sha256': fixture['reference_sha256']})

def run_whole(harness):
    from hepta import hia_program_native as native
    from hepta import hia_owned_scalar_wrapper_selection as selected
    from hepta.hia_program import verify_program
    original = selected._BoundBatch.invoke
    def guarded(binding, emitter, fn):
        with no_host():
            return original(binding, emitter, fn)
    for fixture in fixture_rows(harness):
        raw = bytes.fromhex(fixture['input_hex'])
        checked = verify_program(raw)
        require(checked.canonical_bytes == raw and checked.sha256 == fixture['core_sha256'],
                'complete admitted caller differs from its frozen input')
        label = 'whole/' + fixture['label']
        before = len(harness.calls)
        emitted = None
        failure = None
        published = None
        with (patch.object(selected._BoundBatch, 'invoke', guarded),
              patch.object(native._Emitter, 'wrapper', forbidden),
              selected.owned_scalar_wrapper_scope(harness.selection)):
            harness.activate(label + '/emit', raw, fixture['wrapper_base'])
            try:
                emitted = native.emit_program_machine(checked)
            except Exception as error:
                failure = cases.exception_record(error)
            finally:
                harness.active = None
            require(failure == fixture['exception'], 'whole-emitter first exception differs')
            if failure is None:
                expected_object = (harness.base / fixture['original_object']['path']).read_bytes()
                require(emitted.object_bytes == expected_object
                        and emitted.text_bytes.hex() == fixture['text_hex']
                        and emitted.sha256 == fixture['object_sha256']
                        and emitted.core_sha256 == fixture['core_sha256']
                        and emitted.input_sha256 == fixture['input_sha256']
                        and list(emitted.exports) == fixture['exports']
                        and emitted.profile == fixture['profile'] and emitted.target == fixture['target']
                        and [list(pair) for pair in emitted.function_frames] == fixture['function_frames']
                        and emitted.machine_plan_sha256 == fixture['machine_plan_sha256']
                        and [list(pair) for pair in emitted.foreign_buffer_exports] == fixture['foreign_buffer_exports'],
                        'whole-emitter bytes, ordered metadata or profile differ')
                require(emitted.implementation_sha256 != fixture['original_implementation_sha256'],
                        'selected implementation was not separately identified')
                output = harness.output / (fixture['label'] + '.o')
                harness.activate(label + '/reemit', raw, fixture['wrapper_base'])
                try:
                    native.compile_program_machine(emitted, program=checked, output=output, kind='object')
                finally:
                    harness.active = None
                require(output.read_bytes() == expected_object, 'original re-emission/publication differs')
                published = {'file': output.name, 'bytes': len(expected_object),
                             'sha256': digest(expected_object)}
        require(selected._ACTIVE.get() is None, 'explicit wrapper scope leaked')
        require(len(harness.calls) - before == fixture['native_entries'], 'whole-caller native count differs')
        harness.observe({'label': label, 'kind': 'whole', 'exception': failure,
                         'native_call_indices': list(range(before, len(harness.calls))),
                         'published': published, 'core_sha256': checked.sha256,
                         'implementation_sha256': None if emitted is None else emitted.implementation_sha256,
                         'original_whole_emitter_behavior_equal': True,
                         're_emission_performed': failure is None,
                         're_emission_publication_equal': failure is None})

def raw_abi(harness, label, raw, *, state_delta=0, arena_delta=0,
            state_size=None, arena_size=None, invalid_base=False, invalid_budget=False):
    owned = harness.owned
    binding = owned.Binding.create(raw, harness.source, secrets.token_bytes(16),
                                   image=harness.image_raw, observation='native-image')
    ns = binding.state_bytes + state_delta if state_size is None else state_size
    na = binding.arena_bytes + arena_delta if arena_size is None else arena_size
    prefix, suffix = b'\xa7' * 16, b'\x7a' * 16
    state = bytearray(ns)
    if ns >= owned.RESULT_BYTES:
        struct.pack_into('<QQ', state, ns - owned.RESULT_BYTES + 32,
                         owned.MAX_CODE_BYTES + 1 if invalid_base else 0,
                         owned.MAX_CODE_BYTES - 1 if invalid_budget else owned.MAX_CODE_BYTES)
        state[ns - 152:ns - 136] = binding.challenge
    source_owner = ctypes.create_string_buffer(prefix + raw + suffix, len(raw) + 32)
    state_owner = ctypes.create_string_buffer(prefix + bytes(state) + suffix, ns + 32)
    arena_owner = ctypes.create_string_buffer(prefix + bytes(na) + suffix, na + 32)
    pointers = [ctypes.cast(ctypes.byref(owner, 16), ctypes.c_void_p)
                for owner in (source_owner, state_owner, arena_owner)]
    before = (source_owner.raw, state_owner.raw, arena_owner.raw)
    harness.activate(label, raw)
    try:
        with no_host():
            returned = owned._invoke_native_entry(
                harness.image._entry, pointers[0], len(raw), pointers[1], ns, pointers[2], na)
    finally:
        harness.active = None
    after = (source_owner.raw, state_owner.raw, arena_owner.raw)
    require(returned == owned.ABI, 'raw resource boundary did not return ABI refusal')
    require(all(value[:16] == prefix and value[-16:] == suffix for value in after),
            'native short-buffer call changed its guards')
    require(after[0] == before[0] and after[2] == before[2], 'ABI refusal changed input or arena')
    early = ns < owned.RESULT_BYTES or na < 128 or invalid_base or invalid_budget
    if early:
        require(after == before, 'early ABI refusal changed an allocation')
    else:
        require(after[1][16:16 + ns - owned.RESULT_BYTES]
                == before[1][16:16 + ns - owned.RESULT_BYTES],
                'late ABI refusal changed bytes outside its declared trailer')
        words = owned.HEADER.unpack_from(after[1], 16 + ns - owned.RESULT_BYTES)
        require(words[0] == owned.MAGIC and words[1] == 1 and words[3] == len(raw)
                and words[4] == 0 and words[5] == owned.MAX_CODE_BYTES
                and after[1][16 + ns - 152:16 + ns - 136] == binding.challenge,
                'late ABI refusal did not preserve its initialized handoff')
    try:
        owned.decode_batch(after[1][16:-16], returned, binding)
    except owned.WrapperProtocolError:
        pass
    else:
        raise AssertionError('ABI refusal produced a consumable batch')
    folder = harness.output / 'calls' / ('call-' + str(len(harness.calls) - 1).zfill(4))
    guards = {name: write(folder / (name + '.guarded.raw'), value)
              for name, value in zip(('input', 'state', 'arena'), after, strict=True)}
    harness.observe({'label': label, 'kind': 'raw-abi', 'returned_u32': returned,
                     'guarded_allocations': guards,
                     'native_entries': 1, 'native_call_index': len(harness.calls) - 1,
                     'all_guards_unchanged': True, 'input_and_arena_unchanged': True,
                     'early_all_allocations_unchanged': early,
                     'late_prefix_outside_trailer_unchanged': not early})

@contextlib.contextmanager
def installation_copy(harness, label, *, before_selection=None):
    owned = harness.owned
    folder = harness.output / 'installation-copies' / label.replace('/', '__')
    folder.mkdir(mode=0o700, parents=True)
    paths = {'source': folder / 'source.hepta', 'image': folder / 'image.bin',
             'manifest': folder / 'manifest.json'}
    write(paths['source'], harness.source)
    write(paths['image'], harness.image_raw)
    value = {**harness.manifest, 'image_path': 'image.bin'}
    raw = cases.wire(value)
    write(paths['manifest'], raw)
    pin = digest(raw)
    if before_selection is not None:
        pin = before_selection(paths, pin, value)
    chosen = None
    original_mapping = None
    try:
        with patch.object(owned, 'source_path', return_value=paths['source']):
            chosen = owned.OwnedScalarWrapperSelection(str(paths['manifest']), pin)
        original_mapping = chosen.image._mapping
        harness.register(chosen.image)
        yield paths, chosen
    finally:
        if original_mapping is not None and not original_mapping.closed:
            original_mapping.close()

def mutate_file(path, change):
    raw = path.read_bytes()
    if change == 'bytes':
        path.write_bytes(raw + b' ')
    elif change == 'replacement':
        other = path.with_suffix('.replacement')
        write(other, raw)
        os.replace(other, path)
    elif change == 'mode':
        path.chmod(path.stat().st_mode ^ 0o100)
    elif change == 'symlink':
        other = path.with_suffix('.target')
        write(other, raw)
        path.unlink()
        path.symlink_to(other)
    else:
        raise AssertionError('unplanned file mutation')

def run_protocol(harness):
    from hepta import hia_owned_scalar_wrapper_selection as selected
    owned = harness.owned
    fixture = json.loads((harness.base / 'fixtures/ordinary.json').read_bytes())[0]
    raw, base = bytes.fromhex(fixture['input_hex']), fixture['base_offset']
    batch = harness.call('protocol/valid-frame', raw, base, selection=False)
    require(observables(batch) == fixture['reference'], 'protocol positive baseline differs')
    packet = (harness.output / 'calls/call-0000/state.raw').read_bytes()
    binding = batch.binding
    harness.observe({'label': 'protocol/valid-frame', 'kind': 'protocol-positive',
                     'binding': record_binding(binding), 'observables': observables(batch),
                     'native_call_index': 0, 'native_entries': 1})
    words = owned.HEADER.unpack_from(packet, len(packet) - owned.RESULT_BYTES)
    header_changes = {
        0: 0, 1: 2, 2: 1, 3: len(raw) + 1, 4: base + 1, 5: words[5] - 1,
        6: words[6] + 1, 7: words[7] + 1, 8: 0, 9: 0, 10: words[10] - 1,
        11: words[11] + 1, 12: 2, 13: words[13] ^ 1, 14: words[14] ^ 1,
        15: 0, 16: 0, 17: 0, 18: 1, **{i: 1 for i in range(19, 32)},
    }
    def decode(value, returned=0, bound=binding):
        with no_host():
            return owned.decode_batch(value, returned, bound)
    for index, value in header_changes.items():
        mutated = bytearray(packet)
        struct.pack_into('<Q', mutated, len(packet) - owned.RESULT_BYTES + index * 8, value)
        harness.refusal('protocol/header/' + str(index),
                        lambda p=bytes(mutated): decode(p), owned.WrapperProtocolError)
    row = owned.ROW.unpack_from(packet)
    row_changes = {0: 1, 1: 7, 2: 1, 3: 1, 4: row[4] + 1, 5: 0,
                   6: row[6] + 1, 7: row[7] + 1, 8: row[8] + 1, 9: 0,
                   10: 8, 11: row[11] + 1, 12: 0, 13: 1, 14: 1, 15: 1}
    for index, value in row_changes.items():
        mutated = bytearray(packet)
        struct.pack_into('<Q', mutated, index * 8, value)
        harness.refusal('protocol/row/' + str(index),
                        lambda p=bytes(mutated): decode(p), owned.WrapperProtocolError)
    locations = (('call-opcode', owned.TEXT_START + row[5] - base - 1),
                 ('call-placeholder', owned.TEXT_START + row[5] - base),
                 ('export-name', row[6]), ('internal-symbol', row[8]))
    for label, offset in locations:
        mutated = bytearray(packet)
        mutated[offset] = 255
        harness.refusal('protocol/byte/' + label,
                        lambda p=bytes(mutated): decode(p), owned.WrapperProtocolError)
    for label, value in (('empty', b''), ('truncated', packet[:-1]),
                         ('appended', packet + b'\0'), ('mutable', bytearray(packet))):
        harness.refusal('protocol/state/' + label,
                        lambda p=value: decode(p), owned.WrapperProtocolError)
    for label, value in (('boolean', True), ('refusal', 1), ('abi', owned.ABI),
                         ('negative', -1), ('overflow', 1 << 32)):
        harness.refusal('protocol/status/' + label,
                        lambda returned=value: decode(packet, returned), owned.WrapperProtocolError)
    bindings = (
        ('input-size', replace(binding, input_size=len(raw) + 1)),
        ('input-hash', replace(binding, input_sha256='invalid')),
        ('source-hash', replace(binding, source_sha256='invalid')),
        ('challenge', replace(binding, challenge=bytes(v ^ 1 for v in binding.challenge))),
        ('state-size', replace(binding, state_bytes=binding.state_bytes + 1)),
        ('arena-size', replace(binding, arena_bytes=binding.arena_bytes + 1)),
        ('image-hash', replace(binding, image_sha256='invalid')),
        ('observation', replace(binding, observation='other')),
    )
    for label, invalid in bindings:
        harness.refusal('protocol/binding/' + label,
                        lambda b=invalid: decode(packet, bound=b), owned.WrapperProtocolError)
    for label, args in (('input', (raw + b' ', harness.source, harness.image_raw)),
                        ('source', (raw, harness.source + b' ', harness.image_raw)),
                        ('image', (raw, harness.source, harness.image_raw + b' '))):
        harness.refusal('protocol/custody/' + label,
                        lambda values=args: binding.check_bytes(*values), owned.WrapperProtocolError)
    opaque = replace(binding, input_sha256='0' * 64)
    require(observables(decode(packet, bound=opaque)) == fixture['reference'],
            'structural frame consumer was incorrectly treated as an external hash proof')
    harness.refusal('protocol/opaque-hashes-require-caller-custody',
                    lambda: opaque.check_bytes(raw, harness.source, harness.image_raw),
                    owned.WrapperProtocolError)
    for label, changes in (
            ('short-state-one', {'state_delta': -1}), ('short-arena-one', {'arena_delta': -1}),
            ('short-state-255', {'state_size': 255}), ('short-arena-127', {'arena_size': 127}),
            ('invalid-base', {'invalid_base': True}), ('invalid-budget', {'invalid_budget': True})):
        raw_abi(harness, 'protocol/abi/' + label, raw, **changes)
    for name in ('source', 'image', 'manifest'):
        for change in ('bytes', 'replacement', 'mode', 'symlink'):
            label = 'protocol/file/' + name + '/' + change
            with installation_copy(harness, label) as (paths, chosen):
                harness.after_call = lambda p=paths[name], k=change: mutate_file(p, k)
                try:
                    harness.refusal(label, lambda: harness.call(label, raw, base, chosen=chosen),
                                    OSError if change == 'symlink' else owned.WrapperProtocolError)
                finally:
                    harness.after_call = None
    for name in ('source', 'image', 'manifest'):
        label = 'protocol/file-error/' + name
        with installation_copy(harness, label) as (paths, chosen):
            def drift_and_raise(path=paths[name]):
                mutate_file(path, 'bytes')
                raise RuntimeError('original test invocation failure after actual FFI return')
            harness.after_call = drift_and_raise
            try:
                harness.refusal(label, lambda: harness.call(label, raw, base, chosen=chosen),
                                owned.WrapperProtocolError)
            finally:
                harness.after_call = None
    for change in ('owner', 'mapping', 'address', 'size', 'entry', 'identity', 'closed'):
        label = 'protocol/loaded/' + change
        with installation_copy(harness, label) as (_paths, chosen):
            image = chosen.image
            def drift_loaded(kind=change, selected_image=image, selection=chosen):
                if kind == 'owner':
                    selection._image = object()
                elif kind == 'mapping':
                    selected_image._mapping = object()
                elif kind == 'address':
                    selected_image._image_address += 1
                elif kind == 'size':
                    selected_image._image_size += 1
                elif kind == 'entry':
                    entry_type = ctypes.CFUNCTYPE(ctypes.c_uint64,
                                                  *([ctypes.c_void_p, ctypes.c_uint64] * 3))
                    selected_image._entry = entry_type(selected_image._image_address + 1)
                elif kind == 'identity':
                    selected_image.image_sha256 = '0' * 64
                else:
                    selected_image._mapping.close()
            harness.after_call = drift_loaded
            try:
                harness.refusal(label, lambda: harness.call(label, raw, base, chosen=chosen),
                                owned.WrapperProtocolError)
            finally:
                harness.after_call = None
    label = 'protocol/clean-exception'
    original_error = RuntimeError('unchanged test invocation failure after actual FFI return')
    def honest_failure():
        raise original_error
    harness.after_call = honest_failure
    try:
        error = harness.refusal(label, lambda: harness.call(label, raw, base), RuntimeError)
        require(error is original_error, 'unchanged invocation exception was replaced')
    finally:
        harness.after_call = None
    harness.selection.check()
    bad_inputs = (
        ('mutable-input', bytearray(raw), base), ('text-input', raw.decode(), base),
        ('over-byte-input', b' ' * (owned.MAX_BYTES + 1), base),
        ('boolean-base', raw, True), ('negative-base', raw, -1),
        ('over-base', raw, owned.MAX_CODE_BYTES + 1), ('text-base', raw, '0'),
    )
    for label, value, offset in bad_inputs:
        before = len(harness.attempts)
        harness.refusal('protocol/before-entry/' + label,
                        lambda v=value, b=offset: harness.selection.batch(v, base_offset=b),
                        owned.WrapperProtocolError)
        require(len(harness.attempts) == before, 'public pre-entry refusal reached an FFI pointer')
    for change in ('pin', 'schema', 'source', 'image'):
        label = 'protocol/before-mapping/' + change
        def mutate_before(paths, pin, value, kind=change):
            if kind == 'pin':
                return '0' * 64
            if kind == 'schema':
                paths['manifest'].write_bytes(cases.wire({**value, 'schema': 'invalid'}))
                return digest(paths['manifest'].read_bytes())
            mutate_file(paths[kind], 'bytes')
            return pin
        def attempt_mapping():
            with installation_copy(harness, label, before_selection=mutate_before):
                raise AssertionError('bad installation was accepted')
        import hepta.hia_json_preflight_native as loader
        with patch.object(loader, '_installed_json_image', side_effect=AssertionError('bad preflight reached mapping')) as called:
            harness.refusal(label, attempt_mapping, owned.WrapperProtocolError)
            require(called.call_count == 0, 'pre-mapping rejection loaded executable bytes')
    good = {'machine_plan': None, 'foreign_buffer_exports': (), 'scan_simd': None, 'binary64_sse2': None}
    with selected.owned_scalar_wrapper_scope(harness.selection):
        for label, key, value in (
                ('machine-plan', 'machine_plan', {}), ('foreign-exports', 'foreign_buffer_exports', []),
                ('scan-simd', 'scan_simd', {}), ('binary64', 'binary64_sse2', {})):
            harness.refusal('protocol/profile/' + label,
                            lambda k=key, v=value: selected.require_selected_profile(**{**good, k: v}),
                            selected.WrapperProfileRejected)
        def wrong_selection():
            with selected.owned_scalar_wrapper_scope(object()):
                raise AssertionError('invalid selection scope was accepted')
        def overlap():
            with selected.owned_scalar_wrapper_scope(harness.selection):
                raise AssertionError('overlapping selection scope was accepted')
        harness.refusal('protocol/profile/wrong-selection', wrong_selection, selected.WrapperProfileRejected)
        harness.refusal('protocol/profile/overlap', overlap, selected.WrapperProfileRejected)
    require(selected._ACTIVE.get() is None, 'protocol scope leaked')

def main():
    context = native_child_context()
    os.umask(0o077)
    for kind, limit in (
            (resource.RLIMIT_CORE, 0), (resource.RLIMIT_CPU, 10),
            (resource.RLIMIT_AS, 256 << 20), (resource.RLIMIT_STACK, 8 << 20),
            (resource.RLIMIT_FSIZE, 16 << 20), (resource.RLIMIT_NOFILE, 32)):
        resource.setrlimit(kind, (limit, limit))
    libc = ctypes.CDLL(None, use_errno=True)
    libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]
    libc.prctl.restype = ctypes.c_int
    require(libc.prctl(4, 0, 0, 0, 0) == 0 and libc.prctl(3, 0, 0, 0, 0) == 0,
            'native group core-dump controls failed')
    group = sys.argv[1]
    harness = Harness(context, group)
    started = time.monotonic()
    record = {
        'schema': 'hepta.hia.owned-wrapper-native-group.v1', 'status': 'STARTED',
        'group': group, 'source_root': str(ROOT), 'expected_commit': context['expected_commit'],
        'source_sha256': digest(harness.source), 'image_sha256': digest(harness.image_raw),
        'manifest_sha256': digest(harness.manifest_raw),
        'runner_sha256': digest(Path(__file__).read_bytes()),
        'plan_sha256': digest((harness.base / 'plan.json').read_bytes()),
        'real_source_resource': str(harness.owned.source_path()),
        'loaded_before': harness.loaded_before,
        'limits': dict(cases.LIMITS), 'target_object_entries': 0,
        'new_default_selection': False,
    }
    require(harness.plan['protocol'] == cases.protocol_plan(), 'fixed protocol declaration changed')
    try:
        with patch.object(harness.owned, '_invoke_native_entry', harness.ffi):
            if harness.group_plan['kind'] == 'raw':
                run_raw(harness)
            elif harness.group_plan['kind'] == 'whole':
                run_whole(harness)
            elif group == 'protocol-and-custody':
                run_protocol(harness)
            else:
                raise ValueError('unknown native group')
        require([row['label'] for row in harness.calls] == harness.group_plan['native_entry_labels'],
                'actual returned FFI entry labels differ from the full fixed plan')
        require([row['label'] for row in harness.attempts] == harness.group_plan['native_entry_labels'],
                'actual attempted FFI entry labels differ from the full fixed plan')
        require([row['label'] for row in harness.observations] == harness.group_plan['observation_labels'],
                'complete observation labels differ from the fixed plan')
        require(len(harness.calls) == len(harness.attempts) == harness.unchanged_checks
                == harness.group_plan['native_entries'], 'actual completed native count differs')
        require(len(harness.observations) == harness.group_plan['observations'],
                'actual complete observation count differs')
        harness.selection.check()
        record['loaded_after'] = harness.image_identity(harness.image)
        require(record['loaded_after'] == record['loaded_before'], 'original selected image changed')
        from hepta import hia_owned_scalar_wrapper_selection as selected
        require(selected._ACTIVE.get() is None, 'explicit selection leaked beyond its scope')
        record['status'] = 'NATIVE_OWNED_WRAPPER_GROUP_PASS'
    except BaseException as error:
        record.update(status='HOLD', error=cases.exception_record(error), traceback=traceback.format_exc())
        traceback.print_exc()
    finally:
        harness.close()
        record.update(
            elapsed_seconds=time.monotonic() - started,
            native_entry_attempts=len(harness.attempts), native_entry_returns=len(harness.calls),
            immutable_input_unchanged_checks=harness.unchanged_checks,
            native_entry_labels=[row['label'] for row in harness.calls],
            observations=len(harness.observations),
            observation_labels=[row['label'] for row in harness.observations],
            complete_success_denominator=harness.group_plan['native_entries'],
            partial_counts_are_only_observed_not_inferred=True,
        )
        for key, name in (('native_calls', 'native-calls.jsonl'), ('observation_log', 'observations.jsonl')):
            raw = (harness.output / name).read_bytes()
            record[key] = {'path': name, 'bytes': len(raw), 'sha256': digest(raw)}
        try:
            harness.selection.check()
            final = harness.image_identity(harness.image)
            require(final == record['loaded_before'], 'image changed during final recording')
            record['loaded_after'] = final
        except BaseException as error:
            record.update(status='HOLD', final_custody_error=cases.exception_record(error))
        write(harness.output / 'result.json', cases.wire(record))
        print(json.dumps({key: record[key] for key in (
            'status', 'group', 'native_entry_attempts', 'native_entry_returns',
            'observations', 'target_object_entries')}, sort_keys=True), flush=True)
    return 0 if record['status'] == 'NATIVE_OWNED_WRAPPER_GROUP_PASS' else 1

if __name__ == '__main__':
    raise SystemExit(main())
