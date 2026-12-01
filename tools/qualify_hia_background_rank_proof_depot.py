"""Actual depot-FD admission, sealed proof custody and native retry gates."""
from pathlib import Path
import argparse
import ctypes as C
import errno
import fcntl
import hashlib
import json
import os
import shutil
import signal
import stat
import struct
import sys
import threading

parser = argparse.ArgumentParser()
parser.add_argument('--component', type=Path, required=True)
parser.add_argument('--proof', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--reference-root', type=Path, required=True)
args = parser.parse_args()
B = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(B), str(args.reference_root)]
from tools.qualify_hia_multiversion_components import Image
from tools.qualify_hia_native_callable_code_owner import deny_native
from tools import generate_hia_background_rank_proof_depot_packer as pack
from tools import generate_hia_background_rank_proof_depot_catalog as catalog

D = args.output
D.mkdir(exist_ok=False, parents=True)
signal.alarm(400)
word = lambda b, p: struct.unpack_from('<Q', b, p)[0]
triple = lambda b: struct.unpack_from('<3Q', b, 24)
digest = lambda b: hashlib.sha256(b).hexdigest()
pin = lambda p: dict(path=str(p), bytes=p.stat().st_size, sha256=digest(p.read_bytes()))
image = Image(args.component)
report = dict(passed=False, whole_background_closed=False, component=pin(args.component),
              proof=pin(args.proof), cases=[], calls=[])
proof = args.proof.read_bytes()
assert len(proof) == catalog.RESOURCES[0]['bytes']
assert digest(proof) == catalog.RESOURCES[0]['sha256']
depot = D / 'depot'
depot.mkdir()
image_path = depot / catalog.RESOURCES[0]['artifact']
image_path.write_bytes(proof)
image_path.chmod(0o500)


def save():
    (D / 'report.json').write_text(json.dumps(report, indent=2) + '\n')


def fds():
    return set(os.listdir('/proc/self/fd'))


class Resource:
    def __init__(self):
        self.context = C.create_string_buffer(8 << 20)

    def call(self, op, *, fd=0, cap=(0, 0, 0), status=0):
        raw = bytearray(128)
        raw[:8] = b'HIABPRQ2'
        struct.pack_into('<QQ3Q', raw, 8, op, fd, *cap)
        source = C.create_string_buffer(bytes(raw), 128)
        out = C.create_string_buffer(b'\xa5' * 131104, 131104)
        rc = image.entry(source, 128, out, 131072, self.context, len(self.context))
        row = dict(op=op, rc=rc, head=[word(out.raw, p) for p in range(0, 168, 8)])
        report['calls'].append(row)
        save()
        print('ACTUAL_DEPOT_RESOURCE_CALL', json.dumps(row), flush=True)
        assert source.raw == bytes(raw) and out.raw[131072:] == b'\xa5' * 32
        assert rc == 0 and out.raw[:8] == b'HIABPRR2', row
        if status is not None:
            assert word(out.raw, 8) == status, row
        assert word(out.raw, 72) == 0, 'Q2 does not fabricate a source FD'
        assert all(word(out.raw, p) <= 1 for p in (80, 88, 96, 104))
        return out.raw[:131072]


def check(name, **facts):
    report['cases'].append(dict(case=name, passed=True, **facts))
    save()
    print('ACTUAL_DEPOT_RESOURCE_CASE', name, flush=True)


def denied(ip, syscall, error, operation):
    rows = []
    failures = []

    def worker():
        try:
            deny_native(ip, syscall, error)
            rows.append(operation())
        except BaseException as failure:
            failures.append(repr(failure))

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    thread.join(30)
    assert not thread.is_alive() and not failures, (failures, thread.is_alive())
    assert len(rows) == 1
    return rows[0]


try:
    original_fds = fds()
    directory = os.open(depot, os.O_DIRECTORY | os.O_CLOEXEC)
    r = Resource()
    reply = r.call(0, fd=directory)
    assert word(reply, 16) == 2 and word(reply, 80) == 0 and word(reply, 120) == 0
    os.close(directory)
    a = r.call(2)
    b = r.call(2)
    assert word(a, 88) == word(a, 96) == word(b, 88) == word(b, 96) == 1
    assert triple(a) != triple(b) and all(triple(a)) and all(triple(b))
    assert word(b, 120) == 2 and word(a, 48) == word(b, 48)
    fd = word(a, 48)
    st = os.fstat(fd)
    assert fd >= 3 and stat.S_ISREG(st.st_mode) and st.st_nlink == 0
    assert st.st_size == len(proof) and stat.S_IMODE(st.st_mode) == 0o500
    assert fcntl.fcntl(fd, fcntl.F_GET_SEALS) == 15
    sealed = os.pread(fd, len(proof), 0)
    assert sealed == proof
    check('native-dup-actual-depot-fixed-basename-sealed-rehash',
          captured_sha256=digest(sealed), source_directory_owned=False)
    busy = r.call(1, status=6)
    assert word(busy, 16) == 2 and word(busy, 96) == 0 and word(busy, 120) == 2
    wrong = (triple(a)[0], triple(a)[1] ^ 1, triple(a)[2])
    bad = r.call(3, cap=wrong, status=7)
    assert word(bad, 96) == 0 and word(bad, 120) == 2
    first = r.call(3, cap=triple(a))
    assert word(first, 96) == 1 and word(first, 120) == 1
    stale = r.call(3, cap=triple(a), status=7)
    assert word(stale, 96) == 0 and word(stale, 120) == 1
    second = r.call(3, cap=triple(b))
    assert word(second, 96) == 1 and word(second, 120) == 0
    check('actual-two-borrows-busy-close-and-stale-rejection')

    entry = C.cast(image.entry, C.c_void_p).value
    actual = bytearray(C.string_at(entry, len(pack.BRIDGE)))
    for holes in pack.HOLES.values():
        for at in holes:
            actual[at:at + 4] = bytes(4)
    assert bytes(actual) == pack.BRIDGE
    sites = [i + 2 for i in range(len(pack.OUTER) - 1) if pack.OUTER[i:i + 2] == b'\x0f\x05']
    assert len(sites) == 2
    ip = entry + sites[-1]
    before = fds()
    failure = denied(ip, 318, errno.EIO, lambda: r.call(2, status=1))
    assert triple(failure) == (0, 0, 0) and word(failure, 96) == 0
    assert word(failure, 80) == 0 and word(failure, 120) == 0 and fds() == before
    check('actual-getrandom-EIO-no-published-borrow')
    pending_cap = r.call(2)
    failure = denied(ip, 11, errno.EIO, lambda: r.call(3, cap=triple(pending_cap), status=1))
    assert word(failure, 88) == word(failure, 96) == word(failure, 80) == 1
    assert word(failure, 120) == 0
    retry = r.call(4)
    assert word(retry, 88) == 1 and word(retry, 96) == word(retry, 80) == 0
    assert word(retry, 120) == 0
    check('actual-munmap-EIO-consumed-borrow-native-retry')
    failure = denied(ip, 436, errno.EIO, lambda: r.call(1, status=1))
    assert word(failure, 16) == 3 and word(failure, 80) == 1 and word(failure, 96) == 0
    retry = r.call(4)
    assert word(retry, 16) == 4 and word(retry, 104) == 1
    assert word(retry, 80) == 0 and word(retry, 96) == 0
    assert fds() == original_fds
    check('actual-close-range-EIO-retains-FD-then-native-retirement')

    for name, fd_value, close in [
        ('closed-directory-fd', 2147483647, False),
        ('regular-file-is-not-depot', os.open(image_path, os.O_RDONLY | os.O_CLOEXEC), True)]:
        before = fds()
        resource = Resource()
        result = resource.call(0, fd=fd_value, status=1)
        assert word(result, 16) == 4 and word(result, 80) == 0 and word(result, 120) == 0
        assert fds() == before
        if close:
            os.close(fd_value)
        check(name)
    bad_depot = D / 'wrong-digest'
    bad_depot.mkdir()
    corrupted = bytearray(proof)
    corrupted[-1] ^= 1
    (bad_depot / image_path.name).write_bytes(corrupted)
    directory = os.open(bad_depot, os.O_DIRECTORY | os.O_CLOEXEC)
    before = fds()
    resource = Resource()
    result = resource.call(0, fd=directory, status=2)
    assert word(result, 16) == 4 and word(result, 80) == 0 and word(result, 120) == 0
    assert fds() == before
    os.close(directory)
    check('compiled-size-and-digest-admission-rejects-altered-image')

    before = fds()
    controls = []
    for magic, op, at, value in [
        (b'HIABPRQ1', 0, 16, 0), (b'HIABPRQ2', 5, 16, 0),
        (b'HIABPRQ2', 0, 16, 2147483648), (b'HIABPRQ2', 0, 24, 1),
        (b'HIABPRQ2', 1, 16, 1), (b'HIABPRQ2', 2, 24, 1),
        (b'HIABPRQ2', 3, 48, 1), (b'HIABPRQ2', 4, 16, 1)]:
        raw = bytearray(128)
        raw[:8] = magic
        struct.pack_into('<Q', raw, 8, op)
        struct.pack_into('<Q', raw, at, value)
        source = C.create_string_buffer(bytes(raw), 128)
        out = C.create_string_buffer(b'\xa5' * 131104, 131104)
        context = C.create_string_buffer(8 << 20)
        rc = image.entry(source, 128, out, 131072, context, len(context))
        assert rc == 0xfffffffd and out.raw == b'\xa5' * 131104
        assert context.raw == bytes(8 << 20) and source.raw == bytes(raw)
        controls.append(dict(magic=magic.decode(), op=op, at=at, value=value, rc=rc))
    assert fds() == before == original_fds
    check('new-private-domain-grammar-no-write', controls=controls)
    report['passed'] = True
except BaseException as failure:
    import traceback
    report['error'] = repr(failure)
    report['traceback'] = traceback.format_exc()
    raise
finally:
    save()
signal.alarm(0)
print('ACTUAL_PROOF_DEPOT_PASS', len(report['cases']), flush=True)
