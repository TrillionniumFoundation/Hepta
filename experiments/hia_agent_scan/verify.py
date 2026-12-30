"""Exercise both metrics on exactly the same bytes and check per-document outputs."""
from ctypes import CDLL, c_uint64, c_uint32, c_size_t, c_void_p, c_int, c_uint, create_string_buffer
from hashlib import sha256
import json
from pathlib import Path
import random
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
OLD = ['scan', 'scan_word', 'scan_batch']
NEW = ['p1', 'p2', 'p4', 'p8']
ALL = OLD + NEW + ['cpp', 'rust']
HEAD = bytes(int(i & 192 != 128) for i in range(256))


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(b):
    return sha256(b).hexdigest()


def libraries(folder):
    for line in (HERE/'inputs.sha256').read_text().splitlines():
        h, name = line.split()
        check(digest((folder/name).read_bytes()) == h, name)
    batch = CDLL(str(folder/'batch.so')).batch
    batch.restype = c_int
    batch.argtypes = [c_void_p]*4 + [c_size_t, c_void_p, c_uint]
    functions = {}
    for name in ALL:
        lib = CDLL(str(folder/(name+'.so')))
        fn, other = (lib.count_lf, lib.count_starts) if name in OLD else (lib.both, None)
        for f in (fn, other):
            if f is not None:
                f.argtypes = [c_void_p, c_uint64]
                f.restype = c_uint64
        functions[name] = (fn, other)
    return batch, functions


class Data:
    def __init__(self, docs):
        check(0 < len(docs) < 2**32 and all(len(b) < 2**32 for b in docs), 'shape')
        self.count = len(docs)
        self.lens = (c_uint32*self.count)(*map(len, docs))
        blob = b''.join(docs)
        self.buf = create_string_buffer(blob)
        self.out = (c_uint64*(2*self.count))()
        gold = []
        for d in docs:
            gold.extend((d.count(10), d.translate(HEAD).count(1)))
        self.expected = bytes(type(self.out)(*gold))
        self.details = dict(docs=self.count, bytes=len(blob), oracle=digest(self.expected),
                            shape=digest(bytes(self.lens)), input=digest(blob))

    def run(self, lib, name, repeats=1):
        batch, table = lib
        self.out[0] = 2**64-1
        t = perf_counter_ns()
        if isinstance(name, tuple):
            policy, task = name
            new, accept, old = policy[task]
            name = new if accept else old
        status = batch(*table[name], self.buf, self.lens, self.count, self.out, repeats)
        duration = perf_counter_ns()-t
        check(status == 0 and self.expected == bytes(self.out), name)
        return duration


def main(folder):
    fns = libraries(folder)
    gen = random.Random(65535)
    tests = {}
    def test(label, docs):
        group = Data(docs)
        for key in ALL:
            group.run(fns, key)
        tests[label] = group.details

    test('pairs', [i.to_bytes(2, 'big') for i in range(65536)])
    for width in (8, 16, 32, 64):
        test('lane_'+str(width), [b'\n'*j+bytes([i])+b'\x80'*(width-1-j)
                                 for j in range(width) for i in range(256)])
    test('short', [gen.randbytes(j) for j in range(257)])
    for n in [65535, 131070, 1048576]:
        docs = []
        for k in [-1, 0, 1]:
            docs.extend([bytes([v])*(n+k) for v in [10, 128, 255]])
            docs.append(gen.randbytes(n+k))
        test('boundary_'+str(n), docs)
    for key in NEW+['cpp', 'rust']:
        proc = fns[1][key][0]
        check(proc(None, 0) == 0 and proc(None, 1) == 2 << 32 and proc(None, 65536) == 1 << 32,
              key+' status')
    print(json.dumps(dict(tests=tests, implementations=ALL, pointer_status=18,
                     cases_per_impl=sum(v['docs'] for v in tests.values())), indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
