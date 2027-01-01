"""Explicit value/flow and six call-interface diagnostics; other failures stay unprojected.

HIA chooses the reason at the original branch. Host code validates the same-call
buffers and renders spans; it does not parse input JSON, resolve SSA or reverify.
No default path, execute/adopt permission or transferable proof is provided.
"""
from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
import struct
from .hia_core_admission_result import InvocationBinding, ResultProtocolError

PROTOCOL = 'hepta.hia.core-admission-result.v1'
IMAGE_SCHEMA = 'hepta.hia.core-call-result-native.v1'
SCOPE_ID, VERSION = 7, 1
MAGIC = 0x3152534143494148
FRAME_BYTES, CONTEXT_BYTES, TRAILER_BYTES = 256, 64, 320
MAX_BYTES, MAX_NODES, MAX_DEPTH, MAX_BLOCKS = 8 << 20, 262144, 64, 4096
NONE, ABI = (1 << 64) - 1, 0xfffffffd
ARENA_MAGIC = 5208772604367785521
SSA, RESOURCE = 0xfffffff5, 0xffffffef
CFG, TYPE, LOAN = 0xfffffff6, 0xfffffff9, 0xfffffff8
NAME, CALL = 0xfffffffa, 0xfffffff3
REASONS = {1: 'VALUE_UNDEFINED', 2: 'VALUE_NONLOCAL', 3: 'VALUE_CONSUMED',
    4: 'BRANCH_CONDITION_BOOL', 5: 'RETURN_TYPE_OR_ARITY',
    6: 'RETURN_DUPLICATE_LOAN', 7: 'RETURN_DUPLICATE_OWNER',
    8: 'EDGE_TYPE_MISMATCH', 9: 'EDGE_DUPLICATE_RESOURCE',
    10: 'INVALID_CALLEE_NAME', 11: 'CALLEE_NOT_FOUND', 12: 'CALL_ARITY',
    13: 'CALL_ARGUMENT_TYPE', 14: 'CALL_DUPLICATE_OWNER', 15: 'CALL_EXCLUSIVE_ALIAS'}
REASON_STATUS = {1: SSA, 2: SSA, 3: RESOURCE, 4: CFG, 5: TYPE, 6: LOAN,
                 7: RESOURCE, 8: CFG, 9: RESOURCE, 10: NAME, 11: CALL,
                 12: CALL, 13: CALL, 14: RESOURCE, 15: LOAN}
FLOW_MESSAGES = {
    4: ('E_HIA_CFG', 'branch condition is not bool'),
    5: ('E_HIA_TYPE', 'return type/arity mismatch'),
    6: ('E_HIA_LOAN', 'same loan capability returned twice'),
    7: ('E_HIA_RESOURCE', 'same owner returned twice'),
    8: ('E_HIA_CFG', 'edge values do not match block parameter types'),
    9: ('E_HIA_RESOURCE', 'linear capability duplicated across an edge'),
}

CALL_MESSAGES = {
    10: ('E_HIA_NAME', 'callee: invalid/reserved ASCII identifier'),
    11: ('E_HIA_CALL', 'unknown callee'),
    12: ('E_HIA_CALL', 'call arity mismatch'),
    13: ('E_HIA_CALL', 'call argument type mismatch'),
    14: ('E_HIA_RESOURCE', 'owner supplied twice to call'),
    15: ('E_HIA_LOAN', 'aliased exclusive call arguments'),
}

class UnprojectedCoreRefusal(RuntimeError):
    """A real refusal outside this component's complete diagnostic scope."""
    def __init__(self, status):
        self.status = status
        super().__init__('Core refusal is outside the selected diagnostic scope: ' + hex(status))

@dataclass(frozen=True, slots=True)
class CoreCallDiagnostic:
    binding: InvocationBinding
    status: int
    disposition: str
    reason: str | None
    code: str | None
    message: str | None
    location: tuple[tuple[str, str | int], ...] | None
    related_values: tuple[str, ...]
    message_parameters: tuple[tuple[str, str | int], ...]
    @property
    def core_status_accepted(self):
        return self.status == 0
    def exception(self):
        if self.status == 0:
            return None
        if self.disposition not in ('VALUE_DIAGNOSTIC', 'TERMINATOR_DIAGNOSTIC', 'CALL_DIAGNOSTIC'):
            return UnprojectedCoreRefusal(self.status)
        from .hia_program import HIAProgramRejected
        return HIAProgramRejected(self.message, self.code,
            location=dict(self.location), related_values=self.related_values)
    def raise_if_rejected(self):
        error = self.exception()
        if error is not None:
            raise error

def _protocol(condition, message):
    if not condition:
        raise ResultProtocolError(message)

def scratch_sizes(size):
    from .hia_core_admission_native import scratch_sizes as original_sizes
    state, arena = original_sizes(size)
    bound = min(MAX_NODES, (size + 1) // 2 + 1)
    return state + bound * 16 + TRAILER_BYTES, arena

def source_path():
    from .hia_native_admission_io import source_resource_path
    return source_resource_path(__file__, 'examples/hia_bootstrap/core_call_result.hepta')

def decode_result(state: bytes, arena: bytes, returned: int, binding: InvocationBinding):
    """Validate every selected span before any diagnostic text is projected.

    Caller owns input/source/image identity. Challenge is a same-call label.
    A packet never authorizes a later check or supplied verification receipt.
    """
    _protocol(type(binding) is InvocationBinding and binding.flags == 0,
              'exact Core call invocation binding required')
    _protocol(binding.input_bytes <= MAX_BYTES, 'outside explicit Core call result profile')
    state_size, arena_size = scratch_sizes(binding.input_bytes)
    _protocol(type(state) is bytes and len(state) == state_size
              and type(arena) is bytes and len(arena) == arena_size
              and type(returned) is int, 'invalid Core call result buffers')
    _protocol(returned != ABI, 'Core call result scratch/ABI refusal')
    words = struct.unpack('<32Q', state[-TRAILER_BYTES:-CONTEXT_BYTES])
    nonce = struct.unpack('<QQ', binding.challenge)
    _protocol(words[:2] == nonce and words[9:11] == nonce, 'result invocation tag mismatch')
    _protocol(words[2:5] == (MAGIC, VERSION, SCOPE_ID), 'unsupported call result version/scope')
    _protocol(words[5] == returned and words[7] == binding.input_bytes,
              'call result status/input mismatch')
    _protocol(not any(words[22:]), 'nonzero call result reserved fields')
    from .hia_core_admission_native import ERROR_CODES
    _protocol(returned == 0 or returned in ERROR_CODES, 'unknown original Core status')
    reason, disposition = words[6], words[8]
    if returned == 0:
        _protocol(reason == disposition == 0 and not any(words[11:22]),
                  'nonempty accepted Core call result')
        return CoreCallDiagnostic(binding, 0, 'CORE_STATUS_ACCEPTED', None, None, None, None, (), ())
    if disposition == 2:
        _protocol(reason == 0 and not any(words[11:22]), 'invented unprojected diagnostic')
        return CoreCallDiagnostic(binding, returned, 'UNPROJECTED_CORE_REFUSAL',
                                   None, None, None, None, (), ())
    _protocol(disposition == 1 and reason in REASON_STATUS
              and REASON_STATUS[reason] == returned, 'inconsistent value diagnostic reason')
    location_kind = words[11]
    if reason in FLOW_MESSAGES:
        _protocol(location_kind == 2 and words[16:18] == (0, 0),
                  'invented flow context or message-name span')
    if reason in CALL_MESSAGES:
        _protocol(location_kind == 1 and words[16:18] == (0, 0),
                  'invented call context or message-name span')
    _protocol(location_kind in (1, 2), 'invalid value diagnostic context')
    operation, offset, count, size = words[18:22]
    bound = min(MAX_NODES, (binding.input_bytes + 1) // 2 + 1)
    table_base = state_size - TRAILER_BYTES - bound * 16
    if location_kind == 1:
        minimum_count = 0 if reason in CALL_MESSAGES else 1
        _protocol(operation < MAX_NODES and minimum_count <= count <= bound and size == count * 16
                  and offset == table_base and size <= state_size - TRAILER_BYTES - offset,
                  'invalid ordered instruction related-values region')
    else:
        _protocol(operation == NONE and offset == count == size == 0,
                  'invented terminator related values or operation')
    _protocol(len(arena) >= 64, 'missing value diagnostic arena')
    magic, nodes, base, used, end, input_bytes, version, reserved = struct.unpack_from('<8Q', arena)
    _protocol(magic == ARENA_MAGIC and 1 <= nodes <= MAX_NODES
              and base == 64 + nodes * 56 and used == end
              and base <= used <= len(arena) and input_bytes == binding.input_bytes
              and version == 1 and reserved == 0, 'invalid value diagnostic arena header')
    spans = [words[12:14], words[14:16]]
    if reason not in FLOW_MESSAGES and reason not in CALL_MESSAGES:
        spans.append(words[16:18])
    if count:
        spans.extend(struct.unpack_from('<QQ', state, offset + index * 16) for index in range(count))
    for start, length in spans:
        _protocol(1 <= length <= 128 and base <= start <= used and length <= used - start,
                  'value diagnostic text span is out of bounds')
    try:
        strings = tuple(arena[start:start + length].decode('ascii') for start, length in spans)
    except UnicodeError as error:
        raise ResultProtocolError('value diagnostic identifier span is not ASCII') from error
    function, block = strings[:2]
    name = None if reason in FLOW_MESSAGES or reason in CALL_MESSAGES else strings[2]
    location = {'function': function, 'block': block}
    if location_kind == 1:
        location.update(operation=operation, kind='instruction')
    else:
        location['kind'] = 'terminator'
    if reason in FLOW_MESSAGES:
        code, message = FLOW_MESSAGES[reason]
        return CoreCallDiagnostic(binding, returned, 'TERMINATOR_DIAGNOSTIC', REASONS[reason],
            code, message, tuple(location.items()), (), ())
    if reason in CALL_MESSAGES:
        code, message = CALL_MESSAGES[reason]
        return CoreCallDiagnostic(binding, returned, 'CALL_DIAGNOSTIC', REASONS[reason],
            code, message, tuple(location.items()), strings[2:], ())
    if reason in (1, 2):
        message = function + '/' + block + ': undefined/nonlocal value ' + name
        code = 'E_HIA_SSA'
        parameters = (('function', function), ('block', block), ('name', name))
    else:
        message = 'use of consumed resource ' + name
        code = 'E_HIA_RESOURCE'
        parameters = (('name', name),)
    return CoreCallDiagnostic(binding, returned, 'VALUE_DIAGNOSTIC', REASONS[reason],
        code, message, tuple(location.items()), strings[3:], parameters)


def _loaded_image_observation(image):
    """Observe the admitted mapping, not a pathname substituted for past code."""
    import ctypes
    from pathlib import Path
    if type(image) is not NativeCoreCallResult or image._mapping.closed:
        raise ValueError('Core call result mapping owner is unavailable')
    identity = image._observation_identity()
    address, size = image._image_address, image._image_size
    if type(address) is not int or type(size) is not int or address <= 0 or size <= 0:
        raise ValueError('Core call result mapping extent differs')
    entry_type = ctypes.CFUNCTYPE(ctypes.c_uint64, *([ctypes.c_void_p, ctypes.c_uint64] * 3))
    if (type(image._entry) is not entry_type or image._entry.restype is not ctypes.c_uint64
            or image._entry.argtypes != tuple([ctypes.c_void_p, ctypes.c_uint64] * 3)):
        raise ValueError('Core call result entry ABI differs')
    try:
        entry_address = ctypes.cast(image._entry, ctypes.c_void_p).value
    except (TypeError, ValueError, ctypes.ArgumentError) as error:
        raise ValueError('Core call result entry is not an FFI pointer') from error
    if entry_address != address:
        raise ValueError('Core call result entry does not name its admitted mapping')
    matches = []
    for line in Path('/proc/self/maps').read_text().splitlines():
        fields = line.split()
        lower, upper = (int(word, 16) for word in fields[0].split('-'))
        if lower <= address and address + size <= upper:
            matches.append(fields[1])
    if len(matches) != 1 or not matches[0].startswith('r-x') or 'w' in matches[0]:
        raise ValueError('Core call result mapping is not one readable executable nonwritable range')
    raw = ctypes.string_at(address, size)
    loaded_sha256 = sha256(raw).hexdigest()
    if loaded_sha256 != identity['image_sha256']:
        raise ValueError('Core call result loaded bytes differ')
    return {'loaded_bytes': size, 'loaded_sha256': loaded_sha256,
            'mapping_permissions': matches[0], 'identity': identity}


def _invoke_native_entry(entry, source, source_size, state, state_size, arena, arena_size):
    """One FFI entry; the qualifier can observe it without replacing the pointer."""
    return entry(source, source_size, state, state_size, arena, arena_size)



def native_image_type():
    """Define an explicit loader; importing this module maps no executable."""
    from .hia_json_preflight_native import NativeHiaJsonImage
    class NativeCoreCallResult(NativeHiaJsonImage):
        def diagnose(self, wire):
            if type(wire) is not bytes:
                raise TypeError('exact Core call JSON bytes required')
            if len(wire) > MAX_BYTES:
                raise ValueError('outside explicit Core call result byte profile')
            import ctypes
            import secrets
            mapping,address,size,entry=(self._mapping,self._image_address,self._image_size,self._entry)
            before=_loaded_image_observation(self)
            identity=before['identity']
            binding=InvocationBinding(len(wire),sha256(wire).hexdigest(),0,
                secrets.token_bytes(16),identity['source_sha256'],identity['image_sha256'],'native')
            state_size,arena_size=scratch_sizes(len(wire))
            source=ctypes.create_string_buffer(wire,max(1,len(wire)))
            state=ctypes.create_string_buffer(state_size)
            arena=ctypes.create_string_buffer(arena_size)
            state[state_size-TRAILER_BYTES:state_size-TRAILER_BYTES+16]=binding.challenge
            try:
                returned=_invoke_native_entry(entry,source,len(wire),state,state_size,arena,arena_size)
                if ctypes.string_at(source,len(wire))!=wire:
                    raise ResultProtocolError('native Core call image changed immutable input')
                return decode_result(state.raw,arena.raw,returned,binding)
            finally:
                if (self._mapping is not mapping or self._mapping.closed
                        or self._image_address!=address or self._image_size!=size
                        or self._entry is not entry or _loaded_image_observation(self)!=before):
                    raise ValueError('Core call result mapping owner changed during the call')
    return NativeCoreCallResult

NativeCoreCallResult=native_image_type()

class CoreCallResultSelection:
    """Explicit same-call custody. There is no default selector or adoption API.

    The mapped code and operator-selected source remain trusted. File/mapping
    checks and finite qualification do not prove correctness for every input,
    protect against arbitrary same-process mutation, or authorize Core execution.
    """
    def __init__(self, path, expected_sha256):
        from .hia_native_helpers import _path, _decode, _digest
        from .hia_native_helpers import MAX_MANIFEST_BYTES, MAX_SOURCE_BYTES, MAX_IMAGE_BYTES
        from .hia_program_selfhost import _read
        from .hia_json_preflight_native import _installed_json_image
        if not _digest(expected_sha256):
            raise ValueError('exact Core call result manifest SHA256 required')
        manifest = _read(_path(path), MAX_MANIFEST_BYTES)
        if sha256(manifest.raw).hexdigest() != expected_sha256:
            raise ValueError('Core call result manifest identity mismatch')
        value = _decode(manifest.raw)
        if (type(value) is not dict or set(value) != {
                'schema', 'source_sha256', 'image_path', 'image_sha256', 'compiler_sha256'}
                or value['schema'] != IMAGE_SCHEMA
                or any(not _digest(value[key]) for key in
                       ('source_sha256', 'image_sha256', 'compiler_sha256'))):
            raise ValueError('invalid Core call result manifest')
        selected_source = source_path()
        source = _read(selected_source, MAX_SOURCE_BYTES)
        image = _read(_path(value['image_path'], manifest.path.parent), MAX_IMAGE_BYTES)
        if (sha256(source.raw).hexdigest() != value['source_sha256']
                or sha256(image.raw).hexdigest() != value['image_sha256']):
            raise ValueError('Core call result source/image mismatch')
        self._snapshots = ((manifest, MAX_MANIFEST_BYTES), (source, MAX_SOURCE_BYTES),
                           (image, MAX_IMAGE_BYTES))
        self._identity = tuple(sorted(value.items())) + (('manifest_sha256', expected_sha256),)
        loaded = _installed_json_image(str(manifest.path), selected_source, IMAGE_SCHEMA,
                                       NativeCoreCallResult)
        expected = {'manifest_sha256': expected_sha256, 'source_sha256': value['source_sha256'],
                    'image_sha256': value['image_sha256']}
        if (type(loaded) is not NativeCoreCallResult
                or loaded._observation_identity() != expected):
            raise ValueError('Core call result loaded identity mismatch')
        self._image = loaded
        self._bound_image = loaded
        self._bound_mapping = loaded._mapping
        self._bound_address = loaded._image_address
        self._bound_size = loaded._image_size
        self._bound_entry = loaded._entry
        self._bound_identity = expected
        self._loaded_before = _loaded_image_observation(loaded)
        if self._loaded_before['loaded_bytes'] != len(image.raw):
            raise ValueError('Core call result loaded extent differs')
        self.check()

    @property
    def image(self):
        return self._image

    @property
    def identity(self):
        return self._identity

    def check(self):
        from .hia_program_selfhost import _read
        for before, limit in self._snapshots:
            if _read(before.path, limit) != before:
                raise ValueError('Core call result selected file changed')
        if (self._image is not self._bound_image or type(self._image) is not NativeCoreCallResult
                or self._image._mapping is not self._bound_mapping
                or self._image._mapping.closed
                or self._image._image_address != self._bound_address
                or self._image._image_size != self._bound_size
                or self._image._entry is not self._bound_entry
                or self._image._observation_identity() != self._bound_identity):
            raise ValueError('Core call result loaded owner changed')
        if _loaded_image_observation(self._image) != self._loaded_before:
            raise ValueError('Core call result loaded bytes or mapping changed')

    def diagnose(self, wire):
        self.check()
        try:
            diagnostic = self._image.diagnose(wire)
        finally:
            self.check()
        if (type(diagnostic) is not CoreCallDiagnostic or type(diagnostic.binding) is not InvocationBinding
                or diagnostic.binding.execution != 'native'
                or diagnostic.binding.source_sha256 != self._bound_identity['source_sha256']
                or diagnostic.binding.image_sha256 != self._bound_identity['image_sha256']
                or type(wire) is not bytes or diagnostic.binding.input_bytes != len(wire)
                or diagnostic.binding.input_sha256 != sha256(wire).hexdigest()):
            raise ResultProtocolError('Core call result belongs to a different selected invocation')
        return diagnostic
