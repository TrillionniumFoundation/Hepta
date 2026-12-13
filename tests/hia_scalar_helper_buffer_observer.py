"""Isolated actual three-buffer invocation for current helper component controls."""
from __future__ import annotations
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import resource
import struct
import sys


def main():
    if len(sys.argv) != 4 or not sys.flags.isolated or not sys.dont_write_bytecode:
        raise ValueError('isolated complete helper-buffer request required')
    root, directory = (Path(name) for name in sys.argv[1:3])
    request_raw = (directory / 'REQUEST.json').read_bytes()
    if sha256(request_raw).hexdigest() != sys.argv[3]:
        raise ValueError('complete helper-buffer request differs')
    request = json.loads(request_raw)
    if set(request) != {'image', 'input', 'capacity', 'scratch', 'initial_words', 'fill'}:
        raise ValueError('closed helper-buffer fields required')
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (20, 20))
    sys.path.insert(0, str(root))
    from tests.hia_borrowed_pipeline_observer import capture, require
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    captured = {}
    for name in ('image', 'input'):
        row = request[name]
        require(set(row) == {'path', 'bytes', 'sha256'}, 'closed physical artifact binding required')
        held = capture(row['path'], 16 << 20)
        require(len(held[0]) == row['bytes'] and sha256(held[0]).hexdigest() == row['sha256'],
                'complete helper artifact differs')
        captured[name] = held
    capacity, scratch, fill = (request[name] for name in ('capacity', 'scratch', 'fill'))
    require(type(capacity) is int and 0 <= capacity <= 32 << 20 and type(scratch) is int
            and 0 <= scratch <= 512 << 20 and type(fill) is int and 0 <= fill <= 255,
            'original bounded helper regions required')
    image, payload = captured['image'][0], captured['input'][0]
    native = NativeHiaJsonImage(image, request['image']['sha256'])
    source = ctypes.create_string_buffer(payload, max(1, len(payload)))
    output = ctypes.create_string_buffer(capacity + 64)
    ctypes.memset(output, fill, capacity)
    ctypes.memset(ctypes.addressof(output) + capacity, 0xa5, 64)
    state = ctypes.create_string_buffer(scratch + 64)
    ctypes.memset(ctypes.addressof(state) + scratch, 0x5a, 64)
    for offset, value in request['initial_words']:
        require(type(offset) is int and 0 <= offset <= scratch - 8 and type(value) is int
                and 0 <= value < 1 << 64, 'declared whole initial word required')
        struct.pack_into('<Q', state, offset, value)
    status = native._entry(source, len(payload), output, capacity, state, scratch)
    require(source.raw[:len(payload)] == payload
            and ctypes.string_at(ctypes.addressof(output) + capacity, 64) == b'\xa5' * 64
            and ctypes.string_at(ctypes.addressof(state) + scratch, 64) == b'\x5a' * 64,
            'complete input or supplied buffer canaries changed')
    actual = ctypes.string_at(output, capacity)
    with (directory / 'output.bin').open('xb') as stream:
        stream.write(actual)
    for name, held in captured.items():
        require(capture(request[name]['path'], 16 << 20) == held, 'helper artifact physical identity changed')
    require((directory / 'REQUEST.json').read_bytes() == request_raw, 'helper request changed')
    native._mapping.close()
    print(json.dumps({'status_u32': status, 'output_bytes': len(actual),
                      'output_sha256': sha256(actual).hexdigest(), 'native_entries': 1,
                      'input_unchanged': True, 'all_canaries_unchanged': True,
                      'whole_native_delivery_qualified': False}, sort_keys=True), flush=True)


if __name__ == '__main__':
    main()
