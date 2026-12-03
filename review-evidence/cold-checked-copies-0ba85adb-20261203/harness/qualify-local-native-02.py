"""Development component differential; never full-cold or release authority."""
import ctypes
import hashlib
import json
import mmap
import pathlib
import platform
import random
import statistics
import struct
import time

BASE = pathlib.Path(__file__).resolve().parent
OUT = BASE / 'native-controls-02'
OUT.mkdir(mode=0o700, exist_ok=False)
BUILD = json.loads((BASE / 'microbuild-local-02/report.json').read_text())
LIBC = ctypes.CDLL(None, use_errno=True)
LIBC.mprotect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
LIBC.mprotect.restype = ctypes.c_int
LIBC.memcmp.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]
LIBC.memcmp.restype = ctypes.c_int
assert platform.system() == 'Linux' and platform.machine() == 'x86_64'


class Image:
    def __init__(self, name):
        raw = (BASE / 'microbuild-local-02' / (name + '.flat')).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == BUILD['products'][name]['image_sha256']
        self.mapping = mmap.mmap(-1, len(raw), prot=mmap.PROT_READ | mmap.PROT_WRITE)
        self.mapping.write(raw)
        pointer = ctypes.addressof(ctypes.c_char.from_buffer(self.mapping))
        assert LIBC.mprotect(pointer, len(raw), mmap.PROT_READ | mmap.PROT_EXEC) == 0
        self.entry = ctypes.CFUNCTYPE(ctypes.c_uint64, *([ctypes.c_void_p, ctypes.c_uint64] * 3))(pointer)
        self.sha256 = hashlib.sha256(raw).hexdigest()


IMAGES = [Image(name) for name in ('baseline', 'candidate')]
INITIAL = random.Random(0x20261203).randbytes(4194304)
INITIAL_BUFFER = ctypes.create_string_buffer(INITIAL, len(INITIAL))
WORK = [ctypes.create_string_buffer(INITIAL, len(INITIAL)) for _ in IMAGES]
ADDRESS = [ctypes.addressof(w) for w in WORK]
SIZE = ctypes.c_uint64(0)
OUTPUT = [ctypes.create_string_buffer(b'preserve', 8) for _ in IMAGES]
REPORT = {'schema': 'hepta.cold-codec-disjoint-native-controls.v1',
          'scope': 'development component only; full cold remains unqualified',
          'source_head': BUILD['source_head'], 'compiler': BUILD['compiler'],
          'products': BUILD['products'], 'candidate_source_sha256': BUILD['candidate_source_sha256'],
          'host': {'platform': platform.platform(), 'machine': platform.machine()},
          'passed': False, 'full_cold_qualified': False, 'budget_changed': False,
          'journals': [], 'controls': {}}


def invoke(i, raw, *, work_size=4194304, source_size=8):
    SIZE.value = len(raw)
    ctypes.memmove(ADDRESS[i] + 800000, raw, len(raw))
    started = time.perf_counter_ns()
    result = int(IMAGES[i].entry(ctypes.byref(SIZE), source_size, OUTPUT[i], 8, WORK[i], work_size))
    elapsed = time.perf_counter_ns() - started
    assert OUTPUT[i].raw == b'preserve'
    return result, elapsed


def chunk(body, size, mode=2, magic=b'HIAQAZ02'):
    return struct.pack('<8sQQQ', magic, size, len(body), mode) + body


def lz(prefix, amount, distance):
    body = struct.pack('<BH', 0, len(prefix)) + prefix + struct.pack('<BHH', 1, amount, distance)
    return chunk(body, len(prefix) + amount)


def controls():
    valid = []
    for distance in (*range(1, 17), 31, 32, 63, 64, 127, 255, 256, 1023, 4096, 32768, 65496):
        prefix = bytes((i * 131 + 37) & 255 for i in range(distance))
        for amount in sorted({8, min(65504 - distance, max(8, distance - 1)),
                              min(65504 - distance, max(8, distance)),
                              min(65504 - distance, max(8, distance * 2 + 7))}):
            if distance + amount <= 65504:
                valid.append(lz(prefix, amount, distance))
    valid.append(lz(b'x', 65503, 1))
    cases = list(valid)
    for distance in (0, 2, 65535):
        cases.append(lz(b'x', 8, distance))
    cases.extend([chunk(b'', 0), chunk(b'\0\0\0', 1),
                  chunk(b'\1\10\0\0\0', 8),
                  chunk(b'\0\1\0x', 1, magic=b'BADMAGIC'),
                  chunk(b'\0\1\0x', 1, mode=3)])
    rng = random.Random(0x230411)
    for _ in range(2000):
        raw = bytearray(rng.choice(valid))
        action = rng.randrange(4)
        if action == 0:
            raw = raw[:rng.randrange(len(raw) + 1)]
        elif action == 1:
            raw.extend(rng.randbytes(rng.randrange(1, 9)))
        else:
            raw[rng.randrange(len(raw))] ^= rng.randrange(1, 256)
        cases.append(bytes(raw[:65537]))
    refusals = 0
    for index, raw in enumerate(cases):
        results = []
        for i in range(2):
            ctypes.memmove(ADDRESS[i], INITIAL_BUFFER, 4194304)
            results.append(invoke(i, raw)[0])
        assert results[0] == results[1], (index, results)
        assert LIBC.memcmp(WORK[0], WORK[1], 4194304) == 0, ('workspace', index)
        refusals += results[0] == 0
    for work_size, source_size in ((4194303, 8), (4194305, 8), (4194304, 0), (4194304, 7), (4194304, 9)):
        for i in range(2):
            ctypes.memmove(ADDRESS[i], INITIAL_BUFFER, 4194304)
        a = invoke(0, valid[0], work_size=work_size, source_size=source_size)[0]
        b = invoke(1, valid[0], work_size=work_size, source_size=source_size)[0]
        assert a == b == 4294967295
        assert LIBC.memcmp(WORK[0], WORK[1], 4194304) == 0
    import runpy
    boundary_cases = runpy.run_path(str(BASE / 'review-short-literal-boundaries.py'))['short_literal_boundaries']()
    for label, raw, expected in boundary_cases:
        results = []
        for i in range(2):
            ctypes.memmove(ADDRESS[i], INITIAL_BUFFER, 4194304)
            results.append(invoke(i, raw)[0])
        assert results == [expected, expected], (label, results, expected)
        assert LIBC.memcmp(WORK[0], WORK[1], 4194304) == 0, ('tail-workspace', label)
    return {'native_full_workspace_cases': len(cases), 'explicit_short_literal_tail_cases': len(boundary_cases), 'wrapper_domain_refusals': 5,
            'rejected_cases': refusals, 'valid_boundary_cases': len(valid),
            'workspace_compared_bytes_each_case': 4194304, 'output_preserved': True}


class Records:
    def __init__(self):
        self.header = bytearray()
        self.remaining = 0
        self.sequence = 0

    def consume(self, raw):
        at = 0
        while at < len(raw):
            if self.remaining:
                amount = min(len(raw) - at, self.remaining)
                at += amount
                self.remaining -= amount
            else:
                amount = min(len(raw) - at, 64 - len(self.header))
                self.header.extend(raw[at:at + amount])
                at += amount
                if len(self.header) == 64:
                    h = struct.unpack('<8s7Q', self.header)
                    assert h[0] == b'HIAQJL01' and h[1] == self.sequence
                    assert 1 <= h[2] <= 17 and h[3] <= 4096 and h[4] <= 128
                    assert h[5] <= 1048576 and h[6] <= 9223372036853726207 and h[7] == 0
                    self.remaining = h[4] * 8 + h[5] + h[6]
                    self.header.clear()
                    self.sequence += 1


def replay(path):
    raw = path.read_bytes()
    at = 0
    chunks = 0
    refs = 0
    logical = 0
    positions = {}
    native_ns = [0, 0]
    records = Records()
    stream = hashlib.sha256()
    representative = None
    max_payload = -1
    started = time.monotonic()
    for i in range(2):
        ctypes.memmove(ADDRESS[i], INITIAL_BUFFER, 4194304)
    while at < len(raw):
        magic, size, payload, mode = struct.unpack_from('<8sQQQ', raw, at)
        assert 0 < size <= 65504 and 0 < payload <= 65504 and at + 32 + payload <= len(raw)
        if magic == b'HIAQAZ03':
            assert mode == 3 and payload == 8
            prior = struct.unpack_from('<Q', raw, at + 32)[0]
            assert prior < at and at - prior >= 64 and prior in positions
            encoded = positions[prior]
            assert len(encoded) >= 64 and prior + len(encoded) <= at
            assert struct.unpack_from('<Q', encoded, 8)[0] == size
            refs += 1
        else:
            assert magic in (b'HIAQAZ01', b'HIAQAZ02')
            encoded = raw[at:at + 32 + payload]
            positions[at] = encoded
            if mode == 2 and payload > max_payload:
                representative, max_payload = encoded, payload
        result = []
        # Alternate order at every chunk to avoid always warming one candidate first.
        for i in (chunks % 2, 1 - chunks % 2):
            n, elapsed = invoke(i, encoded)
            result.append(n)
            native_ns[i] += elapsed
        assert result == [size, size], (at, result, size)
        assert LIBC.memcmp(WORK[0], WORK[1], 4194304) == 0, ('journal-state', path.name, at)
        decoded = ctypes.string_at(ADDRESS[1] + 940000, size)
        stream.update(decoded)
        records.consume(decoded)
        logical += size
        chunks += 1
        at += 32 + payload
        if chunks % 16384 == 0:
            print(json.dumps({'phase': path.parent.name, 'chunks': chunks, 'physical_offset': at,
                              'native_seconds': [n / 1e9 for n in native_ns],
                              'elapsed_seconds': time.monotonic() - started}), flush=True)
    assert at == len(raw) and not records.header and records.remaining == 0
    assert LIBC.memcmp(WORK[0], WORK[1], 4194304) == 0
    item = {'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'chunks': chunks, 'backrefs_independently_decoded': refs, 'logical_bytes': logical,
            'decoded_stream_sha256': stream.hexdigest(), 'records': records.sequence,
            'complete_record_state': {'partial_header': len(records.header), 'payload_remaining': records.remaining},
            'every_chunk_full_workspace_compared': True,
            'final_workspace_sha256': hashlib.sha256(WORK[1].raw).hexdigest(),
            'native_call_seconds': [n / 1e9 for n in native_ns],
            'elapsed_seconds': time.monotonic() - started}
    if representative is not None:
        samples = [[], []]
        for order in ((0, 1), (1, 0), (0, 1), (1, 0)):
            for i in order:
                total = 0
                for _ in range(500):
                    result, elapsed = invoke(i, representative)
                    assert result == struct.unpack_from('<Q', representative, 8)[0]
                    total += elapsed
                samples[i].append(total / 1e9)
        item['same_chunk_benchmark'] = {
            'encoded_bytes': len(representative), 'encoded_sha256': hashlib.sha256(representative).hexdigest(),
            'iterations_per_sample': 500, 'sample_seconds': samples,
            'median_seconds': [statistics.median(s) for s in samples],
            'candidate_over_baseline': statistics.median(samples[1]) / statistics.median(samples[0])}
    return item


started = time.monotonic()
try:
    REPORT['controls'] = controls()
    print(json.dumps({'phase': 'controls', **REPORT['controls']}), flush=True)
    journals = BASE.parent / 'native-D3-formal-47142578422/journals-01'
    for path in sorted(journals.rglob('*.hiaqj')):
        item = replay(path)
        REPORT['journals'].append(item)
        print(json.dumps({'phase': path.parent.name, **item}), flush=True)
    REPORT['passed'] = True
finally:
    REPORT['elapsed_seconds'] = time.monotonic() - started
    (OUT / 'report.json').write_text(json.dumps(REPORT, indent=2) + '\n')
    print(json.dumps({'passed': REPORT['passed'], 'report': str(OUT / 'report.json'),
                      'elapsed_seconds': REPORT['elapsed_seconds']}), flush=True)
